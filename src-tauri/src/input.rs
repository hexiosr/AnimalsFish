use once_cell::sync::OnceCell;
use std::collections::HashSet;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

use windows::Win32::Foundation::{HMODULE, LPARAM, LRESULT, WPARAM};
use windows::Win32::System::LibraryLoader::GetModuleHandleW;
use windows::Win32::UI::Input::KeyboardAndMouse::{
    mouse_event, MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP,
};
use windows::Win32::UI::WindowsAndMessaging::{
    CallNextHookEx, DispatchMessageW, GetMessageW, SetCursorPos, SetWindowsHookExW,
    TranslateMessage, MSG, WH_KEYBOARD_LL, WH_MOUSE_LL, WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN,
    WM_SYSKEYUP, WM_XBUTTONDOWN, KBDLLHOOKSTRUCT, MSLLHOOKSTRUCT,
};

#[derive(Clone, Debug, Default)]
pub struct HotkeyConfig {
    pub hotkey: String,
    pub debug_hotkey: String,
    pub enable_debug: bool,
    pub enable_keyboard: bool,
    pub preset_modifier: String,
}

#[derive(Clone, Debug)]
pub enum InputEvent {
    Toggle,
    MoveInput,
    Debug,
    Preset(usize),
    GamepadCapture { button: String, pressed: bool, held_ms: u32 },
}

type CfgFn = Arc<dyn Fn() -> HotkeyConfig + Send + Sync>;
type EmitFn = Arc<dyn Fn(InputEvent) + Send + Sync>;

struct HookCtx {
    cfg: CfgFn,
    emit: EmitFn,
}

static KB_CTX: OnceCell<HookCtx> = OnceCell::new();
static MOUSE_CTX: OnceCell<HookCtx> = OnceCell::new();
static PRESSED_KEYS: OnceCell<Mutex<HashSet<u32>>> = OnceCell::new();
static MODS: std::sync::atomic::AtomicU32 = std::sync::atomic::AtomicU32::new(0);

/// WASD / 手柄左摇杆持续移动超过该秒数才判定为“角色可能移动”并暂停，避免误触或短暂拨动摇杆立即暂停。
pub const MOVE_PAUSE_HOLD_SECS: f64 = 3.0;
/// WASD 持续按住状态：(开始按住的时刻, 是否已经触发过停止事件)。
static MOVE_HOLD: Mutex<Option<(Instant, bool)>> = Mutex::new(None);

const MOVE_KEYS: [u32; 4] = [0x57, 0x41, 0x53, 0x44]; // W A S D

const MOD_CTRL: u32 = 1;
const MOD_ALT: u32 = 2;
const MOD_SHIFT: u32 = 4;

fn mod_bit(name: &str) -> u32 {
    match name.to_ascii_lowercase().as_str() {
        "ctrl" | "control" => MOD_CTRL,
        "alt" => MOD_ALT,
        "shift" => MOD_SHIFT,
        _ => 0,
    }
}

fn normalize_key(k: &str) -> String {
    let t = k.trim();
    let up = t.to_ascii_uppercase();
    match up.as_str() {
        "RETURN" | "ENTER" => "ENTER".into(),
        "ESC" => "ESC".into(),
        "SPACE" | "SPACEBAR" => "SPACE".into(),
        "PAGEUP" | "PGUP" => "PAGEUP".into(),
        "PAGEDOWN" | "PGDN" => "PAGEDOWN".into(),
        "DEL" => "DELETE".into(),
        "INS" => "INSERT".into(),
        "BACK" | "BACKSPACE" => "BACKSPACE".into(),
        "TAB" => "TAB".into(),
        _ => up,
    }
}

pub fn parse_hotkey(s: &str) -> (u32, String) {
    let mut mods = 0u32;
    let mut key = String::new();
    for part in s.split('+') {
        let p = part.trim();
        if p.is_empty() {
            continue;
        }
        match p.to_ascii_lowercase().as_str() {
            "ctrl" | "control" => mods |= MOD_CTRL,
            "alt" => mods |= MOD_ALT,
            "shift" => mods |= MOD_SHIFT,
            _ => key = normalize_key(p),
        }
    }
    (mods, key)
}

fn vk_to_name(vk: u32) -> Option<String> {
    let name = match vk {
        0x70..=0x87 => format!("F{}", vk - 0x6F),
        0x30..=0x39 => ((vk as u8) as char).to_string(),
        0x60..=0x69 => ((vk as u8 - 0x60) as char).to_string(),
        0x41..=0x5A => ((vk as u8) as char).to_string(),
        0x20 => "SPACE".into(),
        0x0D => "ENTER".into(),
        0x1B => "ESC".into(),
        0x09 => "TAB".into(),
        0x08 => "BACKSPACE".into(),
        0x2E => "DELETE".into(),
        0x2D => "INSERT".into(),
        0x24 => "HOME".into(),
        0x23 => "END".into(),
        0x21 => "PAGEUP".into(),
        0x22 => "PAGEDOWN".into(),
        0x26 => "UP".into(),
        0x28 => "DOWN".into(),
        0x25 => "LEFT".into(),
        0x27 => "RIGHT".into(),
        _ => return None,
    };
    Some(name)
}

fn check_hotkey(cfg: &HotkeyConfig, mods: u32, key: &str, emit: &EmitFn) -> bool {
    if !cfg.enable_keyboard {
        return false;
    }
    let (m_main, k_main) = parse_hotkey(&cfg.hotkey);
    if k_main == key && (mods & 7) == m_main {
        emit(InputEvent::Toggle);
        return true;
    }
    if cfg.enable_debug {
        let (m_dbg, k_dbg) = parse_hotkey(&cfg.debug_hotkey);
        if k_dbg == key && (mods & 7) == m_dbg {
            emit(InputEvent::Debug);
            return true;
        }
    }
    let pm = mod_bit(&cfg.preset_modifier);
    if pm != 0 && (mods & 7) == pm && key.len() == 1 {
        if let Some(d) = key.chars().next().and_then(|c| c.to_digit(10)) {
            if (1..=9).contains(&d) {
                // 按键 1~9 对应预设列表第 1~9 项，内部索引从 0 开始
                emit(InputEvent::Preset((d - 1) as usize));
                return true;
            }
        }
    }
    false
}

unsafe extern "system" fn keyboard_hook(ncode: i32, wparam: WPARAM, lparam: LPARAM) -> LRESULT {
    if ncode >= 0 {
        if let Some(ctx) = KB_CTX.get() {
            let kb = *(lparam.0 as *const KBDLLHOOKSTRUCT);
            if kb.flags.0 & 16 != 0 {
                // injected event; ignore
                return CallNextHookEx(None, ncode, wparam, lparam);
            }
            let vk = kb.vkCode;
            let pressed = PRESSED_KEYS.get_or_init(|| Mutex::new(HashSet::new()));
            let is_down = wparam.0 as u32 == WM_KEYDOWN || wparam.0 as u32 == WM_SYSKEYDOWN;
            let is_up = wparam.0 as u32 == WM_KEYUP || wparam.0 as u32 == WM_SYSKEYUP;
            if is_down {
                let bit = match vk {
                    0xA2 | 0xA3 => MOD_CTRL,
                    0xA4 | 0xA5 => MOD_ALT,
                    0xA0 | 0xA1 => MOD_SHIFT,
                    _ => 0,
                };
                if bit != 0 {
                    MODS.fetch_or(bit, Ordering::SeqCst);
                } else {
                    let mut guard = pressed.lock().unwrap();
                    if guard.insert(vk) {
                        drop(guard);
                        let mods = MODS.load(Ordering::SeqCst);
                        let cfg = (ctx.cfg)();
                        let handled = vk_to_name(vk)
                            .map(|name| check_hotkey(&cfg, mods, &name, &ctx.emit))
                            .unwrap_or(false);
                        if !handled && MOVE_KEYS.contains(&vk) {
                            // 不立即暂停：记录按住起点，持续超过阈值后由监控线程触发
                            let mut hold = MOVE_HOLD.lock().unwrap();
                            if hold.is_none() {
                                *hold = Some((Instant::now(), false));
                            }
                        }
                    }
                }
            } else if is_up {
                let bit = match vk {
                    0xA2 | 0xA3 => MOD_CTRL,
                    0xA4 | 0xA5 => MOD_ALT,
                    0xA0 | 0xA1 => MOD_SHIFT,
                    _ => 0,
                };
                if bit != 0 {
                    MODS.fetch_and(!bit, Ordering::SeqCst);
                } else {
                    let mut guard = pressed.lock().unwrap();
                    guard.remove(&vk);
                    // 所有 WASD 都已松开才清除按住计时；多个方向键之间切换保持连续计时
                    if MOVE_KEYS.contains(&vk) && !MOVE_KEYS.iter().any(|k| guard.contains(k)) {
                        if let Ok(mut hold) = MOVE_HOLD.lock() {
                            *hold = None;
                        }
                    }
                }
            }
        }
    }
    CallNextHookEx(None, ncode, wparam, lparam)
}

unsafe extern "system" fn mouse_hook(ncode: i32, wparam: WPARAM, lparam: LPARAM) -> LRESULT {
    if ncode >= 0 && wparam.0 as u32 == WM_XBUTTONDOWN {
        if let Some(ctx) = MOUSE_CTX.get() {
            let ms = *(lparam.0 as *const MSLLHOOKSTRUCT);
            if ms.flags & 1 == 0 {
                let which = (ms.mouseData >> 16) & 0xFFFF;
                let name = match which {
                    1 => Some("MOUSE4"),
                    2 => Some("MOUSE5"),
                    _ => None,
                };
                if let Some(name) = name {
                    let mods = MODS.load(Ordering::SeqCst);
                    let cfg = (ctx.cfg)();
                    let _ = check_hotkey(&cfg, mods, name, &ctx.emit);
                }
            }
        }
    }
    CallNextHookEx(None, ncode, wparam, lparam)
}

pub fn start_hooks(cfg: CfgFn, emit: EmitFn) {
    let emit_move = emit.clone();
    let _ = KB_CTX.set(HookCtx { cfg: cfg.clone(), emit: emit.clone() });
    let _ = MOUSE_CTX.set(HookCtx { cfg, emit });
    // WASD 持续按住超过阈值才触发“角色可能移动”，短按/误触不暂停
    std::thread::spawn(move || loop {
        let fire = match MOVE_HOLD.lock() {
            Ok(mut hold) => match hold.as_mut() {
                Some((since, emitted))
                    if !*emitted && since.elapsed().as_secs_f64() >= MOVE_PAUSE_HOLD_SECS =>
                {
                    *emitted = true;
                    true
                }
                _ => false,
            },
            Err(_) => false,
        };
        if fire {
            emit_move(InputEvent::MoveInput);
        }
        std::thread::sleep(Duration::from_millis(50));
    });
    std::thread::spawn(|| unsafe {
        let hmod = GetModuleHandleW(None).unwrap_or(HMODULE(std::ptr::null_mut()));
        let _hook = SetWindowsHookExW(WH_KEYBOARD_LL, Some(keyboard_hook), hmod, 0);
        let mut msg = MSG::default();
        while GetMessageW(&mut msg, None, 0, 0).as_bool() {
            let _ = TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }
    });
    std::thread::spawn(|| unsafe {
        let hmod = GetModuleHandleW(None).unwrap_or(HMODULE(std::ptr::null_mut()));
        let _hook = SetWindowsHookExW(WH_MOUSE_LL, Some(mouse_hook), hmod, 0);
        let mut msg = MSG::default();
        while GetMessageW(&mut msg, None, 0, 0).as_bool() {
            let _ = TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }
    });
}

pub fn mouse_down_left() {
    unsafe {
        mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0);
    }
}

pub fn mouse_up_left() {
    unsafe {
        mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0);
    }
}

pub fn click_at(x: i32, y: i32) {
    unsafe {
        let _ = SetCursorPos(x, y);
        std::thread::sleep(Duration::from_millis(rand::random::<u64>() % 70 + 50));
        mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0);
        std::thread::sleep(Duration::from_millis(rand::random::<u64>() % 70 + 50));
        mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0);
    }
}

// ---------------- Gamepad ----------------
pub struct GamepadShared {
    pub capture: AtomicBool,
    pub cfg: Mutex<GamepadCfg>,
}

#[derive(Clone, Debug)]
pub struct GamepadCfg {
    pub enabled: bool,
    pub button: String,
    pub mode: String,
    pub hold_ms: u32,
}

fn map_button(b: gilrs::Button) -> Option<&'static str> {
    use gilrs::Button::*;
    Some(match b {
        South => "A",
        East => "B",
        West => "X",
        North => "Y",
        LeftTrigger => "LB",
        RightTrigger => "RB",
        LeftTrigger2 => "LT",
        RightTrigger2 => "RT",
        Select => "Back",
        Start => "Start",
        Mode => "Guide",
        LeftThumb => "LS",
        RightThumb => "RS",
        DPadUp => "DpadUp",
        DPadDown => "DpadDown",
        DPadLeft => "DpadLeft",
        DPadRight => "DpadRight",
        _ => return None,
    })
}

pub fn start_gamepad(shared: Arc<GamepadShared>, emit: EmitFn) {
    std::thread::spawn(move || {
        let mut gilrs = match gilrs::Gilrs::new() {
            Ok(g) => g,
            Err(_) => return,
        };
        let mut held: Option<String> = None;
        let mut left_x = 0.0f32;
        let mut left_y = 0.0f32;
        // 左摇杆持续推离中心超过阈值才触发暂停；开始推动的时刻 + 是否已触发
        let mut left_stick_since: Option<Instant> = None;
        let mut left_stick_emitted = false;
        let update_left_stick = |moving: bool,
                                 since: &mut Option<Instant>,
                                 emitted: &mut bool| {
            if moving {
                if since.is_none() {
                    *since = Some(Instant::now());
                    *emitted = false;
                }
            } else {
                *since = None;
                *emitted = false;
            }
        };
        loop {
            while let Some(ev) = gilrs.next_event() {
                use gilrs::EventType::*;
                match ev.event {
                    AxisChanged(gilrs::Axis::LeftStickX, value, _) => {
                        left_x = value;
                        let moving = left_x * left_x + left_y * left_y > 0.35 * 0.35;
                        update_left_stick(moving, &mut left_stick_since, &mut left_stick_emitted);
                    }
                    AxisChanged(gilrs::Axis::LeftStickY, value, _) => {
                        left_y = value;
                        let moving = left_x * left_x + left_y * left_y > 0.35 * 0.35;
                        update_left_stick(moving, &mut left_stick_since, &mut left_stick_emitted);
                    }
                    ButtonPressed(btn, _) => {
                        let Some(name) = map_button(btn) else { continue };
                        let capturing = shared.capture.load(Ordering::SeqCst);
                        held = Some(name.to_string());
                        if capturing {
                            emit(InputEvent::GamepadCapture {
                                button: name.to_string(),
                                pressed: true,
                                held_ms: 0,
                            });
                        } else if let Ok(cfg) = shared.cfg.lock() {
                            if cfg.enabled && cfg.button == name {
                                emit(InputEvent::Toggle);
                            }
                        }
                    }
                    ButtonReleased(btn, _) => {
                        let Some(name) = map_button(btn) else { continue };
                        let capturing = shared.capture.load(Ordering::SeqCst);
                        if held.as_deref() == Some(name) {
                            held = None;
                            if capturing {
                                emit(InputEvent::GamepadCapture {
                                    button: name.to_string(),
                                    pressed: false,
                                    held_ms: 0,
                                });
                            }
                        }
                    }
                    _ => {}
                }
            }
            if let Some(since) = left_stick_since {
                if !left_stick_emitted && since.elapsed().as_secs_f64() >= MOVE_PAUSE_HOLD_SECS {
                    left_stick_emitted = true;
                    emit(InputEvent::MoveInput);
                }
            }
            std::thread::sleep(Duration::from_millis(8));
        }
    });
}