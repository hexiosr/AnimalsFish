use image::{imageops::FilterType, DynamicImage, GrayImage, RgbImage, RgbaImage};
use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::sync::Mutex;

use windows::Win32::Foundation::{HWND, POINT, RECT};
use windows::Win32::Graphics::Gdi::{
    BitBlt, ClientToScreen, CreateCompatibleBitmap, CreateCompatibleDC, DeleteDC, DeleteObject,
    GetDC, GetDIBits, HBITMAP, HDC, ReleaseDC, SelectObject, BITMAPINFO, BITMAPINFOHEADER, BI_RGB,
    CAPTUREBLT, DIB_RGB_COLORS, HGDIOBJ, ROP_CODE, SRCCOPY,
};
use windows::Win32::UI::WindowsAndMessaging::{
    FindWindowW, GetClientRect, GetCursorPos, GetSystemMetrics, GetTopWindow, GetWindow,
    GetWindowRect, IsIconic, IsWindowVisible, GW_HWNDNEXT, SM_CXSCREEN, SM_CYSCREEN,
};
use windows::core::PCWSTR;

#[link(name = "user32")]
extern "system" {
    fn PrintWindow(hwnd: *mut std::ffi::c_void, hdc: *mut std::ffi::c_void, flags: u32) -> i32;
}

pub const BASE_W: f64 = 2560.0;
pub const BASE_H: f64 = 1440.0;
pub const GAME_TITLES: [&str; 3] = ["猛兽派对", "猛獸派對", "Party Animals"];

#[derive(Clone, Copy, Debug, Default, Serialize, Deserialize)]
#[allow(dead_code)]
pub struct Rect {
    pub x: i32,
    pub y: i32,
    pub w: i32,
    pub h: i32,
}

use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug)]
pub struct WindowMetrics {
    pub hwnd: isize,
    pub offset_x: i32,
    pub offset_y: i32,
    pub width: i32,
    pub height: i32,
    pub screen_w: i32,
    pub screen_h: i32,
    pub scale_x: f64,
    pub scale_y: f64,
}

impl Default for WindowMetrics {
    fn default() -> Self {
        Self {
            hwnd: 0,
            offset_x: 0,
            offset_y: 0,
            width: 1920,
            height: 1080,
            screen_w: 1920,
            screen_h: 1080,
            scale_x: 0.75,
            scale_y: 0.75,
        }
    }
}

impl WindowMetrics {
    pub fn scale_h(&self) -> f64 {
        let aspect = self.width as f64 / self.height.max(1) as f64;
        if aspect > 16.0 / 9.0 + 0.01 {
            self.scale_x
        } else {
            self.scale_y
        }
    }

    pub fn popup_scale(&self) -> f64 {
        self.scale_x.min(self.scale_y)
    }
}

#[derive(Clone)]
pub struct RawTemplate {
    pub rgba: RgbaImage,
}

#[derive(Clone)]
struct ScaledTemplate {
    gray: GrayImage,
    mask: Option<Vec<u8>>,
}

pub struct Vision {
    pub metrics: Mutex<WindowMetrics>,
    raw: HashMap<String, RawTemplate>,
    scaled: Mutex<HashMap<String, ScaledTemplate>>,
    pub resource_root: PathBuf,
}

fn wide(s: &str) -> Vec<u16> {
    s.encode_utf16().chain(std::iter::once(0)).collect()
}

unsafe fn bitmap_to_rgb(mem_dc: HDC, bmp: HBITMAP, w: i32, h: i32) -> Option<RgbImage> {
    let mut bmi = BITMAPINFO {
        bmiHeader: BITMAPINFOHEADER {
            biSize: std::mem::size_of::<BITMAPINFOHEADER>() as u32,
            biWidth: w,
            biHeight: -h,
            biPlanes: 1,
            biBitCount: 32,
            biCompression: BI_RGB.0,
            ..Default::default()
        },
        ..Default::default()
    };
    let mut buf = vec![0u8; (w * h * 4) as usize];
    let lines = GetDIBits(
        mem_dc,
        bmp,
        0,
        h as u32,
        Some(buf.as_mut_ptr() as *mut _),
        &mut bmi,
        DIB_RGB_COLORS,
    );
    if lines == 0 {
        return None;
    }
    let mut out = RgbImage::new(w as u32, h as u32);
    for (i, px) in out.pixels_mut().enumerate() {
        let b = buf[i * 4];
        let g = buf[i * 4 + 1];
        let r = buf[i * 4 + 2];
        *px = image::Rgb([r, g, b]);
    }
    Some(out)
}

/// 检查游戏窗口表面指定区域上方是否有其他可见窗口遮挡（按 Z 序遍历顶层窗口）。
unsafe fn region_is_occluded(hwnd: HWND, x: i32, y: i32, w: i32, h: i32) -> bool {
    let mut cur = match GetTopWindow(HWND(std::ptr::null_mut())) {
        Ok(h) => h,
        Err(_) => return true,
    };
    let mut guard = 0;
    loop {
        if cur.0.is_null() {
            return true;
        }
        if cur == hwnd {
            return false;
        }
        if guard > 4096 {
            return true;
        }
        guard += 1;
        if IsWindowVisible(cur).as_bool() && !IsIconic(cur).as_bool() {
            let mut r = RECT::default();
            if GetWindowRect(cur, &mut r).is_ok()
                && r.right > x
                && r.left < x + w
                && r.bottom > y
                && r.top < y + h
            {
                return true;
            }
        }
        cur = match GetWindow(cur, GW_HWNDNEXT) {
            Ok(n) => n,
            Err(_) => return true,
        };
    }
}

/// 通过 PrintWindow 捕获窗口客户区内容，不受其他通知/窗口遮挡影响。
unsafe fn capture_window_region(
    hwnd: HWND,
    cw: i32,
    ch: i32,
    rx: i32,
    ry: i32,
    w: i32,
    h: i32,
) -> Option<RgbImage> {
    if cw <= 0 || ch <= 0 || w <= 0 || h <= 0 || rx < 0 || ry < 0 || rx + w > cw || ry + h > ch {
        return None;
    }
    let screen_dc = GetDC(HWND(std::ptr::null_mut()));
    if screen_dc.0.is_null() {
        return None;
    }
    let full_dc = CreateCompatibleDC(screen_dc);
    if full_dc.0.is_null() {
        ReleaseDC(HWND(std::ptr::null_mut()), screen_dc);
        return None;
    }
    let full_bmp = CreateCompatibleBitmap(screen_dc, cw, ch);
    if full_bmp.0.is_null() {
        DeleteDC(full_dc);
        ReleaseDC(HWND(std::ptr::null_mut()), screen_dc);
        return None;
    }
    let old_full = SelectObject(full_dc, HGDIOBJ(full_bmp.0));
    let mut out: Option<RgbImage> = None;
    // PW_CLIENTONLY (1) | PW_RENDERFULLCONTENT (2)
    if PrintWindow(hwnd.0, full_dc.0, 3) != 0 {
        let crop_dc = CreateCompatibleDC(screen_dc);
        if !crop_dc.0.is_null() {
            let crop_bmp = CreateCompatibleBitmap(screen_dc, w, h);
            if !crop_bmp.0.is_null() {
                let old_crop = SelectObject(crop_dc, HGDIOBJ(crop_bmp.0));
                if BitBlt(crop_dc, 0, 0, w, h, full_dc, rx, ry, SRCCOPY).is_ok() {
                    if let Some(img) = bitmap_to_rgb(crop_dc, crop_bmp, w, h) {
                        if img.pixels().any(|p| p[0] != 0 || p[1] != 0 || p[2] != 0) {
                            out = Some(img);
                        }
                    }
                }
                SelectObject(crop_dc, old_crop);
                let _ = DeleteObject(crop_bmp);
            }
            let _ = DeleteDC(crop_dc);
        }
    }
    SelectObject(full_dc, old_full);
    let _ = DeleteObject(full_bmp);
    let _ = DeleteDC(full_dc);
    let _ = ReleaseDC(HWND(std::ptr::null_mut()), screen_dc);
    out
}

pub fn find_game_window() -> HWND {
    unsafe {
        for title in GAME_TITLES {
            let w = wide(title);
            if let Ok(h) = FindWindowW(None, PCWSTR(w.as_ptr())) {
                if !h.0.is_null() {
                    return h;
                }
            }
        }
    }
    HWND(std::ptr::null_mut())
}

/// 返回当前鼠标是否位于游戏窗口客户区内；未找到游戏窗口时返回 None。
pub fn cursor_in_game_window(m: &WindowMetrics) -> Option<bool> {
    if m.hwnd == 0 || m.width <= 0 || m.height <= 0 {
        return None;
    }
    unsafe {
        let mut pt = POINT::default();
        if GetCursorPos(&mut pt).is_ok() {
            return Some(
                pt.x >= m.offset_x
                    && pt.x < m.offset_x + m.width
                    && pt.y >= m.offset_y
                    && pt.y < m.offset_y + m.height,
            );
        }
    }
    None
}

impl Vision {
    pub fn new(resource_dir: Option<PathBuf>) -> Self {
        let mut candidates: Vec<PathBuf> = Vec::new();
        if let Some(d) = resource_dir {
            candidates.push(d.join("resources"));
            candidates.push(d.clone());
        }
        if cfg!(debug_assertions) {
            candidates.push(PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("..").join("resources"));
        }
        if let Ok(exe) = std::env::current_exe() {
            if let Some(dir) = exe.parent() {
                candidates.push(dir.join("resources"));
                candidates.push(dir.join("_up_").join("resources"));
            }
        }
        let mut root = candidates
            .into_iter()
            .find(|p| p.join("images").join("F1_grayscale.png").exists());
        if root.is_none() {
            let embedded_root = crate::embedded::prepare_runtime_resources();
            if embedded_root.join("images").join("F1_grayscale.png").exists() {
                root = Some(embedded_root);
            }
        }
        let root = root.unwrap_or_else(|| PathBuf::from("resources"));
        let templates_dir = root.join("images");
        let mut raw = HashMap::new();
        if let Ok(rd) = std::fs::read_dir(&templates_dir) {
            for ent in rd.flatten() {
                let path = ent.path();
                if path.extension().and_then(|e| e.to_str()).map(|e| e.eq_ignore_ascii_case("png")) != Some(true) {
                    continue;
                }
                if let Some(name) = path.file_stem().and_then(|s| s.to_str()) {
                    if let Ok(img) = image::open(&path) {
                        raw.insert(name.to_string(), RawTemplate { rgba: img.to_rgba8() });
                    }
                }
            }
        }
        let vision = Self {
            metrics: Mutex::new(WindowMetrics::default()),
            raw,
            scaled: Mutex::new(HashMap::new()),
            resource_root: root,
        };
        vision.refresh_window();
        vision
    }

    pub fn refresh_window(&self) -> WindowMetrics {
        let m = unsafe {
            let hwnd = find_game_window();
            let screen_w = GetSystemMetrics(SM_CXSCREEN);
            let screen_h = GetSystemMetrics(SM_CYSCREEN);
            if !hwnd.0.is_null() {
                let mut rc = RECT::default();
                if GetClientRect(hwnd, &mut rc).is_ok() {
                    let w = (rc.right - rc.left).max(1);
                    let h = (rc.bottom - rc.top).max(1);
                    let mut pt = POINT { x: 0, y: 0 };
                    let _ = ClientToScreen(hwnd, &mut pt);
                    WindowMetrics {
                        hwnd: hwnd.0 as isize,
                        offset_x: pt.x,
                        offset_y: pt.y,
                        width: w,
                        height: h,
                        screen_w,
                        screen_h,
                        scale_x: w as f64 / BASE_W,
                        scale_y: h as f64 / BASE_H,
                    }
                } else {
                    Self::fullscreen_metrics(screen_w, screen_h)
                }
            } else {
                Self::fullscreen_metrics(screen_w, screen_h)
            }
        };
        if let Ok(mut g) = self.metrics.lock() {
            *g = m;
        }
        let sc = (m.scale_h(), m.scale_y, m.popup_scale());
        let mut cache = self.scaled.lock().unwrap();
        let key_scale = (sc.0 * 10000.0).round() as i64;
        let key_y = (sc.1 * 10000.0).round() as i64;
        let _ = (key_scale, key_y);
        cache.clear();
        m
    }

    fn fullscreen_metrics(w: i32, h: i32) -> WindowMetrics {
        WindowMetrics {
            hwnd: 0,
            offset_x: 0,
            offset_y: 0,
            width: w.max(1),
            height: h.max(1),
            screen_w: w,
            screen_h: h,
            scale_x: w as f64 / BASE_W,
            scale_y: h as f64 / BASE_H,
        }
    }

    pub fn metrics(&self) -> WindowMetrics {
        *self.metrics.lock().unwrap()
    }

    /// Capture rectangle in game-window coordinate space (unscaled 2560x1440 coords not needed here).
    pub fn capture_abs(&self, x: i32, y: i32, w: i32, h: i32) -> Option<RgbImage> {
        let w = w.max(1);
        let h = h.max(1);
        let m = self.metrics();
        let hwnd = HWND(m.hwnd as *mut std::ffi::c_void);
        if !hwnd.0.is_null() && m.width > 0 && m.height > 0 {
            let rx = x - m.offset_x;
            let ry = y - m.offset_y;
            if rx >= 0 && ry >= 0 && rx + w <= m.width && ry + h <= m.height {
                if unsafe { region_is_occluded(hwnd, x, y, w, h) } {
                    if let Some(img) = unsafe { capture_window_region(hwnd, m.width, m.height, rx, ry, w, h) } {
                        return Some(img);
                    }
                }
            }
        }
        self.capture_screen_abs(x, y, w, h)
    }

    fn capture_screen_abs(&self, x: i32, y: i32, w: i32, h: i32) -> Option<RgbImage> {
        let w = w.max(1);
        let h = h.max(1);
        unsafe {
            let screen_dc = GetDC(HWND(std::ptr::null_mut()));
            if screen_dc.0.is_null() {
                return None;
            }
            let mem_dc = CreateCompatibleDC(screen_dc);
            if mem_dc.0.is_null() {
                ReleaseDC(HWND(std::ptr::null_mut()), screen_dc);
                return None;
            }
            let bmp = CreateCompatibleBitmap(screen_dc, w, h);
            if bmp.0.is_null() {
                DeleteDC(mem_dc);
                ReleaseDC(HWND(std::ptr::null_mut()), screen_dc);
                return None;
            }
            let old = SelectObject(mem_dc, HGDIOBJ(bmp.0));
            let rop = ROP_CODE(SRCCOPY.0 | CAPTUREBLT.0);
            let _ = BitBlt(mem_dc, 0, 0, w, h, screen_dc, x, y, rop);
            let out = bitmap_to_rgb(mem_dc, bmp, w, h);
            SelectObject(mem_dc, old);
            let _ = DeleteObject(bmp);
            let _ = DeleteDC(mem_dc);
            let _ = ReleaseDC(HWND(std::ptr::null_mut()), screen_dc);
            out
        }
    }

    pub fn capture_region_abs(&self, x: i32, y: i32, w: i32, h: i32) -> Option<RgbImage> {
        let m = self.metrics();
        self.capture_abs(m.offset_x + x, m.offset_y + y, w, h)
    }

    pub fn full_screenshot(&self) -> Option<RgbImage> {
        let m = self.metrics();
        self.capture_abs(m.offset_x, m.offset_y, m.width, m.height)
    }

    fn region_rect_with(&self, name: &str, m: &WindowMetrics, hs: f64, vs: f64) -> Option<Rect> {
        let (bx, by, bw, bh, anchor) = match name {
            "cast_rod" => (1087.0, 1318.0, 35.0, 42.0, "bc"),
            "cast_rod_ice" => (1198.0, 1318.0, 35.0, 42.0, "bc"),
            "wait_bite" => (975.0, 1318.0, 35.0, 42.0, "bc"),
            "shangyu" => (1143.0, 1313.0, 25.0, 28.0, "bc"),
            "reel_in_star" => (1167.0, 160.0, 44.0, 44.0, "tc"),
            "bait_count" => {
                if m.width == 1280 && m.height == 800 {
                    (2316.0, 1294.0, 55.0, 26.0, "br")
                } else {
                    (2316.0, 1294.0, 32.0, 26.0, "br")
                }
            }
            "bait_icon" => (2252.0, 1291.0, 91.0, 90.0, "br"),
            "jiashi_popup" => (1237.0, 669.0, 40.0, 40.0, "c"),
            "afk_popup" => (1147.0, 678.0, 40.0, 40.0, "c"),
            "popup_exclamation" => (1250.0, 420.0, 60.0, 110.0, "c"),
            "ocr_area" => (915.0, 75.0, 725.0, 150.0, "tc"),
            "tension_bar" => (1009.0, 1167.0, 542.0, 227.0, "bc"),
            "fish_name_tooltip" => (1819.0, 400.0, 235.0, 132.0, "br"),
            _ => return None,
        };
        let r = match anchor {
            "tc" => {
                let cx0 = bx + bw / 2.0 - BASE_W / 2.0;
                let nw = bw * hs;
                let nh = bh * vs;
                Rect {
                    x: (m.width as f64 / 2.0 + cx0 * hs - nw / 2.0) as i32,
                    y: (by * vs) as i32,
                    w: nw as i32,
                    h: nh as i32,
                }
            }
            "bc" => {
                let cx0 = bx + bw / 2.0 - BASE_W / 2.0;
                let off_b = BASE_H - by;
                let nw = bw * hs;
                let nh = bh * vs;
                Rect {
                    x: (m.width as f64 / 2.0 + cx0 * hs - nw / 2.0) as i32,
                    y: (m.height as f64 - off_b * vs) as i32,
                    w: nw as i32,
                    h: nh as i32,
                }
            }
            "br" => {
                let off_r = BASE_W - bx;
                let off_b = BASE_H - by;
                Rect {
                    x: (m.width as f64 - off_r * hs) as i32,
                    y: (m.height as f64 - off_b * vs) as i32,
                    w: (bw * hs) as i32,
                    h: (bh * vs) as i32,
                }
            }
            "c" => {
                let ps = hs.min(vs);
                let cx0 = bx + bw / 2.0 - BASE_W / 2.0;
                let cy0 = by + bh / 2.0 - BASE_H / 2.0;
                let nw = bw * ps;
                let nh = bh * ps;
                Rect {
                    x: (m.width as f64 / 2.0 + cx0 * ps - nw / 2.0) as i32,
                    y: (m.height as f64 / 2.0 + cy0 * ps - nh / 2.0) as i32,
                    w: nw as i32,
                    h: nh as i32,
                }
            }
            _ => return None,
        };
        Some(r)
    }

    pub fn rect(&self, name: &str) -> Option<Rect> {
        let m = self.metrics();
        self.region_rect_with(name, &m, m.scale_h(), m.scale_y)
    }

    pub fn capture_region(&self, name: &str) -> Option<RgbImage> {
        let r = self.rect(name)?;
        self.capture_region_abs(r.x, r.y, r.w, r.h)
    }

    pub fn center_anchored_pos(&self, coords: (f64, f64)) -> (i32, i32) {
        let m = self.metrics();
        let ps = m.popup_scale();
        let rx0 = coords.0 - BASE_W / 2.0;
        let ry0 = coords.1 - BASE_H / 2.0;
        (
            (m.width as f64 / 2.0 + rx0 * ps) as i32,
            (m.height as f64 / 2.0 + ry0 * ps) as i32,
        )
    }

    pub fn release_pos(&self) -> (i32, i32) {
        self.center_anchored_pos((1390.0, 778.0))
    }

    pub fn no_pos(&self) -> (i32, i32) {
        self.center_anchored_pos((1175.0, 778.0))
    }

    fn scaled_template(&self, name: &str, target_w: u32, target_h: u32) -> Option<ScaledTemplate> {
        let key = format!("{name}:{target_w}x{target_h}");
        if let Some(t) = self.scaled.lock().unwrap().get(&key).cloned() {
            return Some(t);
        }
        let raw = self.raw.get(name)?;
        let w = target_w.max(1);
        let h = target_h.max(1);
        let resized: RgbaImage = if raw.rgba.width() == w && raw.rgba.height() == h {
            raw.rgba.clone()
        } else {
            DynamicImage::ImageRgba8(raw.rgba.clone())
                .resize_exact(w, h, FilterType::Triangle)
                .to_rgba8()
        };
        let mut gray = GrayImage::new(w, h);
        let mut mask = Vec::with_capacity((w * h) as usize);
        let mut any_transparent = false;
        for (x, y, p) in resized.enumerate_pixels() {
            let a = p[3];
            if a < 250 {
                any_transparent = true;
            }
            let lum = ((p[0] as u32 * 299 + p[1] as u32 * 587 + p[2] as u32 * 114) / 1000) as u8;
            gray.put_pixel(x, y, image::Luma([lum]));
            mask.push(if a > 110 { 1 } else { 0 });
        }
        // For opaque templates, or templates where alpha doesn't indicate a meaningful mask, don't use mask.
        let use_mask = if any_transparent { Some(mask) } else { None };
        let st = ScaledTemplate { gray, mask: use_mask };
        self.scaled.lock().unwrap().insert(key, st.clone());
        Some(st)
    }

    fn match_score(region: &GrayImage, tpl: &ScaledTemplate) -> (f64, i32, i32) {
        let rw = region.width() as i32;
        let rh = region.height() as i32;
        let tw = tpl.gray.width() as i32;
        let th = tpl.gray.height() as i32;
        if tw > rw || th > rh {
            return (-1.0, 0, 0);
        }
        let mut best = -1.0f64;
        let mut best_x = 0;
        let mut best_y = 0;
        let tr = region.as_raw();
        let tt = tpl.gray.as_raw();
        let mask = tpl.mask.as_deref();
        for y in 0..=(rh - th) {
            for x in 0..=(rw - tw) {
                let mut n = 0.0;
                let mut sum_i = 0.0;
                let mut sum_t = 0.0;
                let mut sum_ii = 0.0;
                let mut sum_tt = 0.0;
                let mut sum_it = 0.0;
                for ty in 0..th {
                    let rrow = ((y + ty) * rw + x) as usize;
                    let trow = (ty * tw) as usize;
                    for tx in 0..tw {
                        let ti = trow + tx as usize;
                        if let Some(m) = mask {
                            if m[ti] == 0 {
                                continue;
                            }
                        }
                        let iv = tr[rrow + tx as usize] as f64;
                        let tv = tt[ti] as f64;
                        n += 1.0;
                        sum_i += iv;
                        sum_t += tv;
                        sum_ii += iv * iv;
                        sum_tt += tv * tv;
                        sum_it += iv * tv;
                    }
                }
                if n < 4.0 {
                    continue;
                }
                let num = sum_it - sum_i * sum_t / n;
                let den_a = sum_ii - sum_i * sum_i / n;
                let den_b = sum_tt - sum_t * sum_t / n;
                let score = if den_a > 1e-6 && den_b > 1e-6 {
                    num / (den_a.sqrt() * den_b.sqrt())
                } else {
                    0.0
                };
                if score > best {
                    best = score;
                    best_x = x;
                    best_y = y;
                }
            }
        }
        (best, best_x, best_y)
    }

    pub fn find_template_with_score(
        &self,
        name: &str,
        region: Option<Rect>,
        popup: bool,
        threshold: f64,
    ) -> Option<(f64, i32, i32)> {
        let r = region?;
        let img = self.capture_region_abs(r.x, r.y, r.w, r.h)?;
        let gray = image::imageops::grayscale(&img);
        let raw = self.raw.get(name)?;
        let (ms, hs, vs) = {
            let m = self.metrics();
            if popup {
                let ps = m.popup_scale();
                (ps, ps, ps)
            } else {
                (m.scale_h(), m.scale_h(), m.scale_y)
            }
        };
        let _ = ms;
        let tw = (raw.rgba.width() as f64 * hs).round().max(1.0) as u32;
        let th = (raw.rgba.height() as f64 * vs).round().max(1.0) as u32;
        let tpl = self.scaled_template(name, tw, th)?;
        let (score, x, y) = Self::match_score(&gray, &tpl);
        if score >= threshold {
            Some((score, r.x + x + tw as i32 / 2, r.y + y + th as i32 / 2))
        } else {
            None
        }
    }

    pub fn score_template_at_region(
        &self,
        name: &str,
        region_name: &str,
        popup: bool,
    ) -> Option<f64> {
        let r = self.rect(region_name)?;
        let raw = self.raw.get(name)?;
        let img = self.capture_region_abs(r.x, r.y, r.w, r.h)?;
        let gray = image::imageops::grayscale(&img);
        let (hs, vs) = {
            let m = self.metrics();
            if popup {
                (m.popup_scale(), m.popup_scale())
            } else {
                (m.scale_h(), m.scale_y)
            }
        };
        let tw = (raw.rgba.width() as f64 * hs).round().max(1.0) as u32;
        let th = (raw.rgba.height() as f64 * vs).round().max(1.0) as u32;
        let tpl = self.scaled_template(name, tw, th)?;
        let (score, _, _) = Self::match_score(&gray, &tpl);
        Some(score)
    }

    pub fn find_template_region(&self, name: &str, region_name: &str, threshold: f64) -> Option<(i32, i32)> {
        let r = self.rect(region_name)?;
        self.find_template_with_score(name, Some(r), false, threshold)
            .map(|(_, x, y)| (x, y))
    }

    pub fn find_any_cast_icon(&self, region_name: &str, threshold: f64) -> Option<(i32, i32)> {
        self.find_template_region("F1_grayscale", region_name, threshold)
            .or_else(|| self.find_template_region("F2_grayscale", region_name, threshold))
    }

    pub fn find_popup_exclamation(&self, threshold: f64) -> Option<(i32, i32)> {
        let r = self.rect("popup_exclamation")?;
        self.find_template_with_score("exclamation_grayscale", Some(r), true, threshold)
            .map(|(_, x, y)| (x, y))
    }

    pub fn find_jia_shi_popup(&self, threshold: f64) -> bool {
        self.find_template_with_score(
            "exclamation_grayscale",
            self.rect("jiashi_popup"),
            true,
            threshold,
        )
        .is_some()
    }

    pub fn find_afk_popup(&self, threshold: f64) -> bool {
        self.find_template_with_score(
            "exclamation_grayscale",
            self.rect("afk_popup"),
            true,
            threshold,
        )
        .is_some()
    }

    pub fn detect_any_popup(&self, threshold: f64) -> bool {
        self.find_jia_shi_popup(threshold) || self.find_afk_popup(threshold)
    }

    pub fn get_bait_amount(&self) -> Option<i32> {
        let r = self.rect("bait_count")?;
        let img = self.capture_region_abs(r.x, r.y, r.w, r.h)?;
        let gray = image::imageops::grayscale(&img);
        let m = self.metrics();
        let mut scales: Vec<f64> = vec![1.0, m.scale_y, m.scale_h(), m.scale_x];
        let mut s: f64 = 0.5;
        while s <= 3.0 + 1e-6 {
            scales.push((s * 100.0).round() / 100.0);
            s += 0.25;
        }
        scales.sort_by(|a, b| a.partial_cmp(b).unwrap());
        scales.dedup_by(|a, b| (*a - *b).abs() < 0.001);
        #[derive(Clone)]
        struct Cand {
            digit: i32,
            x: i32,
            score: f64,
            width: i32,
            scale: f64,
        }
        let mut cands: Vec<Cand> = Vec::new();
        let threshold = 0.75f64;
        for digit in 0..10 {
            let name = format!("{digit}_grayscale");
            let Some(raw) = self.raw.get(&name).cloned() else { continue };
            for sc in &scales {
                let tw = (raw.rgba.width() as f64 * sc).round().max(1.0) as i32;
                let th = (raw.rgba.height() as f64 * sc).round().max(1.0) as i32;
                if tw > r.w || th > r.h {
                    continue;
                }
                let Some(tpl) = self.scaled_template(&name, tw as u32, th as u32) else { continue };
                // scan positions and collect all above threshold
                let rw = gray.width() as i32;
                let rh = gray.height() as i32;
                let tr = gray.as_raw();
                let tt = tpl.gray.as_raw();
                let mask = tpl.mask.as_deref();
                for y in 0..=(rh - th) {
                    for x in 0..=(rw - tw) {
                        let mut n = 0.0;
                        let mut si = 0.0;
                        let mut st = 0.0;
                        let mut sii = 0.0;
                        let mut stt = 0.0;
                        let mut sit = 0.0;
                        for ty in 0..th {
                            let rrow = ((y + ty) * rw + x) as usize;
                            let trow = (ty * tw) as usize;
                            for tx in 0..tw {
                                let ti = trow + tx as usize;
                                if let Some(mm) = mask {
                                    if mm[ti] == 0 {
                                        continue;
                                    }
                                }
                                let iv = tr[rrow + tx as usize] as f64;
                                let tv = tt[ti] as f64;
                                n += 1.0;
                                si += iv;
                                st += tv;
                                sii += iv * iv;
                                stt += tv * tv;
                                sit += iv * tv;
                            }
                        }
                        if n < 4.0 {
                            continue;
                        }
                        let num = sit - si * st / n;
                        let da = sii - si * si / n;
                        let db = stt - st * st / n;
                        let score = if da > 1e-6 && db > 1e-6 {
                            num / (da.sqrt() * db.sqrt())
                        } else {
                            0.0
                        };
                        if score >= threshold {
                            cands.push(Cand { digit, x, score, width: tw, scale: *sc });
                        }
                    }
                }
            }
        }
        if cands.is_empty() {
            return None;
        }
        let ref_scale = cands.iter().max_by(|a, b| a.score.partial_cmp(&b.score).unwrap())?.scale;
        cands.retain(|c| (c.scale - ref_scale).abs() <= 0.25 + 1e-6);
        cands.sort_by(|a, b| b.score.partial_cmp(&a.score).unwrap());
        let mut kept: Vec<Cand> = Vec::new();
        for c in cands {
            let mut dup = false;
            for k in &kept {
                let c1 = c.x as f64 + c.width as f64 / 2.0;
                let c2 = k.x as f64 + k.width as f64 / 2.0;
                let min_d = (c.width + k.width) as f64 / 2.0 * 0.85;
                if (c1 - c2).abs() < min_d {
                    dup = true;
                    break;
                }
            }
            if !dup {
                kept.push(c);
            }
        }
        kept.sort_by_key(|c| c.x);
        let mut s = String::new();
        for k in kept {
            s.push_str(&k.digit.to_string());
        }
        s.parse::<i32>().ok()
    }

    pub fn get_bait_count_region_raw(&self) -> Option<GrayImage> {
        let r = self.rect("bait_count")?;
        let img = self.capture_region_abs(r.x, r.y, r.w, r.h)?;
        Some(image::imageops::grayscale(&img))
    }

    pub fn get_tension_status(&self) -> (String, f64, f64) {
        let Some(r) = self.rect("tension_bar") else {
            return ("unknown".into(), -999.0, -999.0);
        };
        let Some(img) = self.capture_region_abs(r.x, r.y, r.w, r.h) else {
            return ("unknown".into(), -999.0, -999.0);
        };
        let rw = r.w;
        let cx = (rw as f64 * 0.5) as i32;
        let cy = (rw as f64 * 0.53) as i32;
        let min_r = 0.35 * rw as f64;
        let max_r = 0.48 * rw as f64;
        let min_d2 = min_r * min_r;
        let max_d2 = max_r * max_r;
        let mut red_min_angle = 360.0f64;
        let mut ptr_count = 0usize;
        let mut ptr_sum_x = 0.0f64;
        let mut ptr_sum_y = 0.0f64;
        // fallback pointer scan if first range gives too few pixels
        let mut fallback_count = 0usize;
        let mut fb_sx = 0.0; let mut fb_sy = 0.0;
        for (x, y, px) in img.enumerate_pixels() {
            let dx = x as i32 - cx;
            let dy = y as i32 - cy;
            let d2 = (dx * dx + dy * dy) as f64;
            if d2 < min_d2 || d2 > max_d2 {
                continue;
            }
            let (h, s, v) = rgb_to_hsv_u8(px[0], px[1], px[2]);
            let is_red = (h <= 10.0 && s >= 100.0 && v >= 100.0) || (h >= 160.0 && s >= 100.0 && v >= 100.0);
            if is_red && x as i32 >= (rw as f64 * 0.45) as i32 {
                let mut ang = (dy as f64).atan2(dx as f64).to_degrees();
                if ang < 0.0 {
                    ang += 360.0;
                }
                if ang >= 270.0 && ang < red_min_angle {
                    red_min_angle = ang;
                }
            }
            // primary pointer HSV range [10,190,230]-[30,255,255]
            if h >= 10.0 && h <= 30.0 && s >= 190.0 && v >= 230.0 {
                ptr_count += 1;
                ptr_sum_x += x as f64;
                ptr_sum_y += y as f64;
            }
            if h >= 10.0 && h <= 40.0 && s >= 80.0 && v >= 180.0 {
                fallback_count += 1;
                fb_sx += x as f64; fb_sy += y as f64;
            }
        }
        let (cnt, sx, sy) = if ptr_count > 5 {
            (ptr_count, ptr_sum_x, ptr_sum_y)
        } else {
            (fallback_count, fb_sx, fb_sy)
        };
        if cnt <= 5 {
            return ("unknown".into(), -999.0, -999.0);
        }
        let px = sx / cnt as f64;
        let py = sy / cnt as f64;
        let mut ptr_angle = (py - cy as f64).atan2(px - cx as f64).to_degrees();
        if ptr_angle < 0.0 {
            ptr_angle += 360.0;
        }
        if red_min_angle < 360.0 {
            let dist = red_min_angle - ptr_angle;
            let status = if dist < 16.0 { "critical" } else { "safe" };
            (status.to_string(), dist, ptr_angle)
        } else {
            ("unknown".into(), -999.0, ptr_angle)
        }
    }
}

/// OpenCV-style HSV (H 0..180, S/V 0..255)
pub fn rgb_to_hsv_u8(r: u8, g: u8, b: u8) -> (f64, f64, f64) {
    let rf = r as f64 / 255.0;
    let gf = g as f64 / 255.0;
    let bf = b as f64 / 255.0;
    let max = rf.max(gf).max(bf);
    let min = rf.min(gf).min(bf);
    let d = max - min;
    let mut h = 0.0;
    if d > 1e-9 {
        if (max - rf).abs() < 1e-9 {
            h = 60.0 * (((gf - bf) / d) % 6.0);
        } else if (max - gf).abs() < 1e-9 {
            h = 60.0 * ((bf - rf) / d + 2.0);
        } else {
            h = 60.0 * ((rf - gf) / d + 4.0);
        }
    }
    if h < 0.0 {
        h += 360.0;
    }
    let s = if max > 1e-9 { d / max } else { 0.0 };
    (h / 2.0, s * 255.0, max * 255.0)
}

/// Save debug screenshot with region rectangles. Simple but useful; Chinese labels are omitted in the PNG.
pub fn save_debug_overlay(vision: &Vision) -> Option<PathBuf> {
    let mut img = vision.full_screenshot()?;
    let regions = [
        "cast_rod", "cast_rod_ice", "wait_bite", "shangyu", "reel_in_star", "bait_count",
        "bait_icon", "jiashi_popup", "afk_popup", "popup_exclamation", "ocr_area",
        "tension_bar", "fish_name_tooltip",
    ];
    let colors: [image::Rgb<u8>; 4] = [
        image::Rgb([0, 255, 0]),
        image::Rgb([0, 200, 255]),
        image::Rgb([255, 80, 80]),
        image::Rgb([255, 220, 0]),
    ];
    for (i, name) in regions.iter().enumerate() {
        if let Some(r) = vision.rect(name) {
            draw_rect(&mut img, r.x, r.y, r.w, r.h, colors[i % 4], 2);
        }
    }
    for ((x, y), col) in [
        (vision.release_pos(), image::Rgb([0, 255, 0])),
        (vision.no_pos(), image::Rgb([255, 0, 0])),
    ] {
        draw_rect(&mut img, x - 12, y - 12, 24, 24, col, 2);
    }
    let dir = crate::model::data_dir().join("debug_screenshots");
    let _ = std::fs::create_dir_all(&dir);
    let ts = chrono_like_timestamp();
    let path = dir.join(format!("visual_debug_{ts}.png"));
    let _ = img.save(&path);
    Some(path)
}

fn draw_rect(img: &mut RgbImage, x: i32, y: i32, w: i32, h: i32, color: image::Rgb<u8>, thick: i32) {
    let iw = img.width() as i32;
    let ih = img.height() as i32;
    for t in 0..thick {
        for xx in x.max(0)..(x + w).min(iw) {
            for yy in [y + t, y + h - 1 - t] {
                if yy >= 0 && yy < ih {
                    img.put_pixel(xx as u32, yy as u32, color);
                }
            }
        }
        for yy in y.max(0)..(y + h).min(ih) {
            for xx in [x + t, x + w - 1 - t] {
                if xx >= 0 && xx < iw {
                    img.put_pixel(xx as u32, yy as u32, color);
                }
            }
        }
    }
}

pub fn chrono_like_timestamp() -> String {
    use std::time::{SystemTime, UNIX_EPOCH};
    let secs = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0);
    // convert unix UTC to local +8 for CN
    let local = secs + 8 * 3600;
    let days = local / 86400;
    let rem = local % 86400;
    let (h, m, s) = (rem / 3600, (rem % 3600) / 60, rem % 60);
    // civil_from_days (Howard Hinnant)
    let z = days as i64 + 719468;
    let era = if z >= 0 { z } else { z - 146096 } / 146097;
    let doe = (z - era * 146097) as u64;
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    let y = yoe as i64 + era * 400;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let d = doy - (153 * mp + 2) / 5 + 1;
    let mo = if mp < 10 { mp + 3 } else { mp - 9 };
    let y = y + if mo <= 2 { 1 } else { 0 };
    format!("{y:04}{mo:02}{d:02}_{h:02}{m:02}{s:02}")
}

pub fn resource_path(root: &Path, name: &str) -> PathBuf {
    root.join(name)
}