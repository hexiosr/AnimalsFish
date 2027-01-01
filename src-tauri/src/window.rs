use crate::model;
use serde::{Deserialize, Serialize};
use std::sync::atomic::Ordering;
use tauri::{Manager, WebviewWindow};

#[cfg(windows)]
use std::sync::atomic::AtomicIsize;
#[cfg(windows)]
use windows::Win32::Foundation::{HWND, LPARAM, LRESULT, RECT, WPARAM};
#[cfg(windows)]
use windows::Win32::UI::WindowsAndMessaging::{
    CallWindowProcW, DefWindowProcW, GetClientRect, GetWindowLongPtrW, GetWindowRect,
    SetWindowLongPtrW, GWLP_WNDPROC, WMSZ_BOTTOM, WMSZ_BOTTOMLEFT, WMSZ_BOTTOMRIGHT, WMSZ_LEFT,
    WMSZ_RIGHT, WMSZ_TOP, WMSZ_TOPLEFT, WMSZ_TOPRIGHT, WM_SIZING, WNDPROC,
};

const MAIN_WINDOW_WIDTH: f64 = 1440.0;
const MAIN_WINDOW_HEIGHT: f64 = 810.0;
const MAIN_WINDOW_ASPECT: f64 = MAIN_WINDOW_WIDTH / MAIN_WINDOW_HEIGHT;
const MAIN_WINDOW_MAX_ZOOM: f64 = 5.0;

static MAIN_WINDOW_LAST_SIZE: std::sync::Mutex<(f64, f64)> =
    std::sync::Mutex::new((MAIN_WINDOW_WIDTH, MAIN_WINDOW_HEIGHT));

#[derive(Serialize, Deserialize)]
struct MainWindowState {
    width: f64,
    height: f64,
}

fn main_window_state_path() -> std::path::PathBuf {
    model::data_dir().join("window_state.json")
}

fn load_main_window_size() -> Option<(f64, f64)> {
    let txt = std::fs::read_to_string(main_window_state_path()).ok()?;
    let state: MainWindowState = serde_json::from_str(&txt).ok()?;
    if !state.width.is_finite() || !state.height.is_finite() || state.width <= 0.0 || state.height <= 0.0 {
        return None;
    }
    Some((state.width, state.height))
}

pub(crate) fn save_main_window_size() {
    let (w, h) = *MAIN_WINDOW_LAST_SIZE
        .lock()
        .unwrap_or_else(|e| e.into_inner());
    if !w.is_finite() || !h.is_finite() || w <= 0.0 || h <= 0.0 {
        return;
    }
    let state = MainWindowState { width: w, height: h };
    if let Ok(txt) = serde_json::to_string_pretty(&state) {
        let _ = std::fs::write(main_window_state_path(), txt);
    }
}

/// 统一规整为 16:9 且不小于 1440×810。
fn normalize_main_window_size(w: f64, _h: f64) -> (f64, f64) {
    let mut w = if w.is_finite() && w > 0.0 { w } else { MAIN_WINDOW_WIDTH };
    let mut h = w / MAIN_WINDOW_ASPECT;
    if w < MAIN_WINDOW_WIDTH || h < MAIN_WINDOW_HEIGHT {
        w = w.max(MAIN_WINDOW_WIDTH);
        h = w / MAIN_WINDOW_ASPECT;
        if h < MAIN_WINDOW_HEIGHT {
            h = MAIN_WINDOW_HEIGHT;
            w = h * MAIN_WINDOW_ASPECT;
        }
    }
    (w, h)
}

fn apply_main_window_zoom(window: &tauri::Window, scale: f64) {
    if let Some(win) = window.app_handle().get_webview_window("main") {
        let _ = win.set_zoom(scale.clamp(0.25, MAIN_WINDOW_MAX_ZOOM));
    }
}

/// 启动时恢复上次窗口大小（限制在当前屏幕可用范围内）。
pub(crate) fn restore_main_window_size(window: &WebviewWindow) {
    let saved = load_main_window_size().unwrap_or((MAIN_WINDOW_WIDTH, MAIN_WINDOW_HEIGHT));
    let (mut w, mut h) = normalize_main_window_size(saved.0, saved.1);
    let factor = window
        .scale_factor()
        .ok()
        .filter(|v| v.is_finite() && *v > 0.0)
        .unwrap_or(1.0);
    let monitor = window
        .current_monitor()
        .ok()
        .flatten()
        .or_else(|| window.primary_monitor().ok().flatten());
    if let Some(monitor) = monitor {
        let max_w = (monitor.size().width as f64 / factor - 80.0).max(MAIN_WINDOW_WIDTH);
        let max_h = (monitor.size().height as f64 / factor - 80.0).max(MAIN_WINDOW_HEIGHT);
        if w > max_w {
            w = max_w;
            h = w / MAIN_WINDOW_ASPECT;
        }
        if h > max_h {
            h = max_h;
            w = h * MAIN_WINDOW_ASPECT;
        }
        let (nw, nh) = normalize_main_window_size(w, h);
        w = nw;
        h = nh;
    }
    if let Ok(mut last) = MAIN_WINDOW_LAST_SIZE.lock() {
        *last = (w, h);
    }
    let _ = window.set_size(tauri::LogicalSize::new(w, h));
    let _ = window.set_zoom((w / MAIN_WINDOW_WIDTH).clamp(1.0, MAIN_WINDOW_MAX_ZOOM));
    // 窗口创建时按默认尺寸居中，恢复为更大的已保存尺寸后左上角不变会把窗口推向屏幕右下；
    // 调整尺寸后重新按当前屏幕工作区居中，保证启动时完整落在屏幕中央。
    let _ = window.center();
}

/// 主窗口等比缩放：窗口最小 1440×810，放大时保持 16:9 并同步 WebView 缩放；
/// 最大化时按窗口宽高比取较小缩放，避免内容被裁切。
pub(crate) fn apply_main_window_aspect(window: &tauri::Window, size: &tauri::PhysicalSize<u32>) {
    if size.width == 0 || size.height == 0 {
        return;
    }
    if window.is_minimized().unwrap_or(false) {
        return;
    }
    let factor = window
        .scale_factor()
        .ok()
        .filter(|v| v.is_finite() && *v > 0.0)
        .unwrap_or(1.0);
    let w = size.width as f64 / factor;
    let h = size.height as f64 / factor;
    if w <= 0.0 || h <= 0.0 {
        return;
    }
    if window.is_maximized().unwrap_or(false) || window.is_fullscreen().unwrap_or(false) {
        let scale = (w / MAIN_WINDOW_WIDTH)
            .min(h / MAIN_WINDOW_HEIGHT)
            .clamp(0.25, MAIN_WINDOW_MAX_ZOOM);
        apply_main_window_zoom(window, scale);
        return;
    }
    if let Ok(mut last) = MAIN_WINDOW_LAST_SIZE.lock() {
        *last = (w, h);
    }
    let scale = (w / MAIN_WINDOW_WIDTH)
        .min(h / MAIN_WINDOW_HEIGHT)
        .clamp(1.0, MAIN_WINDOW_MAX_ZOOM);
    apply_main_window_zoom(window, scale);
}

#[cfg(windows)]
static MAIN_WNDPROC: AtomicIsize = AtomicIsize::new(0);

/// 拖动窗口边框时在 Windows 的 WM_SIZING 阶段直接约束为 16:9（最小 1440×810），
/// 由系统原生平滑缩放，不再在 Resized 回调里反复 set_size 造成窗口抖动/回弹。
#[cfg(windows)]
unsafe extern "system" fn main_aspect_wndproc(
    hwnd: HWND,
    msg: u32,
    wparam: WPARAM,
    lparam: LPARAM,
) -> LRESULT {
    if msg == WM_SIZING {
        constrain_window_aspect(hwnd, wparam.0 as u32, lparam);
        return LRESULT(1);
    }
    let orig = MAIN_WNDPROC.load(Ordering::SeqCst);
    if orig != 0 {
        let proc: WNDPROC = std::mem::transmute(orig);
        return CallWindowProcW(proc, hwnd, msg, wparam, lparam);
    }
    DefWindowProcW(hwnd, msg, wparam, lparam)
}

#[cfg(windows)]
unsafe fn constrain_window_aspect(hwnd: HWND, edge: u32, lparam: LPARAM) {
    let ptr = lparam.0 as *mut RECT;
    if ptr.is_null() {
        return;
    }
    let rc = &mut *ptr;
    let mut outer = RECT::default();
    let mut client = RECT::default();
    if GetWindowRect(hwnd, &mut outer).is_err() || GetClientRect(hwnd, &mut client).is_err() {
        return;
    }
    let frame_w = ((outer.right - outer.left) - (client.right - client.left)).max(0);
    let frame_h = ((outer.bottom - outer.top) - (client.bottom - client.top)).max(0);
    let cur_cw = ((outer.right - outer.left) - frame_w).max(1) as f64;
    let cur_ch = ((outer.bottom - outer.top) - frame_h).max(1) as f64;
    let proposed_cw = ((rc.right - rc.left) - frame_w).max(1) as f64;
    let proposed_ch = ((rc.bottom - rc.top) - frame_h).max(1) as f64;

    let use_width = match edge {
        WMSZ_LEFT | WMSZ_RIGHT => true,
        WMSZ_TOP | WMSZ_BOTTOM => false,
        WMSZ_TOPLEFT | WMSZ_TOPRIGHT | WMSZ_BOTTOMLEFT | WMSZ_BOTTOMRIGHT => {
            // 拖四角时跟随鼠标变化更大的那条边，避免另一条边把窗口拽回去。
            let dw = (proposed_cw - cur_cw).abs();
            let dh = (proposed_ch - cur_ch).abs() * MAIN_WINDOW_ASPECT;
            dw >= dh
        }
        _ => return,
    };
    let (mut target_cw, mut target_ch) = if use_width {
        (proposed_cw, proposed_cw / MAIN_WINDOW_ASPECT)
    } else {
        (proposed_ch * MAIN_WINDOW_ASPECT, proposed_ch)
    };
    if target_cw < MAIN_WINDOW_WIDTH || target_ch < MAIN_WINDOW_HEIGHT {
        target_cw = MAIN_WINDOW_WIDTH;
        target_ch = MAIN_WINDOW_HEIGHT;
    }
    let new_w = target_cw.round() as i32 + frame_w;
    let new_h = target_ch.round() as i32 + frame_h;
    match edge {
        WMSZ_LEFT => {
            let cy = (rc.top + rc.bottom) / 2;
            rc.left = rc.right - new_w;
            rc.top = cy - new_h / 2;
            rc.bottom = rc.top + new_h;
        }
        WMSZ_RIGHT => {
            let cy = (rc.top + rc.bottom) / 2;
            rc.right = rc.left + new_w;
            rc.top = cy - new_h / 2;
            rc.bottom = rc.top + new_h;
        }
        WMSZ_TOP => {
            let cx = (rc.left + rc.right) / 2;
            rc.top = rc.bottom - new_h;
            rc.left = cx - new_w / 2;
            rc.right = rc.left + new_w;
        }
        WMSZ_BOTTOM => {
            let cx = (rc.left + rc.right) / 2;
            rc.bottom = rc.top + new_h;
            rc.left = cx - new_w / 2;
            rc.right = rc.left + new_w;
        }
        WMSZ_TOPLEFT => {
            rc.left = rc.right - new_w;
            rc.top = rc.bottom - new_h;
        }
        WMSZ_TOPRIGHT => {
            rc.right = rc.left + new_w;
            rc.top = rc.bottom - new_h;
        }
        WMSZ_BOTTOMLEFT => {
            rc.left = rc.right - new_w;
            rc.bottom = rc.top + new_h;
        }
        WMSZ_BOTTOMRIGHT => {
            rc.right = rc.left + new_w;
            rc.bottom = rc.top + new_h;
        }
        _ => {}
    }
}

#[cfg(windows)]
pub(crate) fn install_main_aspect_hook(window: &WebviewWindow) {
    let Ok(raw) = window.hwnd() else { return };
    let hwnd = HWND(raw.0 as *mut std::ffi::c_void);
    if hwnd.0.is_null() {
        return;
    }
    unsafe {
        let orig = GetWindowLongPtrW(hwnd, GWLP_WNDPROC);
        if orig == 0 {
            return;
        }
        if MAIN_WNDPROC
            .compare_exchange(0, orig, Ordering::SeqCst, Ordering::SeqCst)
            .is_ok()
        {
            SetWindowLongPtrW(
                hwnd,
                GWLP_WNDPROC,
                main_aspect_wndproc as *const () as usize as isize,
            );
        }
    }
}
