use crate::input::{self, GamepadCfg, GamepadShared, HotkeyConfig, InputEvent};
use crate::model::{CatchHistory, CatchHistoryView, ConfigData, local_date_key};
use crate::ocr::OcrEngine;
use crate::vision::{self, Vision};
use serde_json::json;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};
use tauri::{AppHandle, Emitter};

pub struct AppCore {
    pub app: AppHandle,
    pub config: Mutex<ConfigData>,
    pub vision: Arc<Vision>,
    pub ocr: Arc<OcrEngine>,
    pub paused: AtomicBool,
    pub focus_auto_paused: AtomicBool,
    pub focus_lost_at: Mutex<Option<Instant>>,
    pub running: AtomicBool,
    pub exiting: AtomicBool,
    pub first_start: AtomicBool,
    pub status: Mutex<String>,
    pub logs: Mutex<Vec<String>>,
    pub gamepad: Arc<GamepadShared>,
    pub debug_last: Mutex<Option<String>>,
    pub gamepad_capture: AtomicBool,
    pub catch_history: Mutex<CatchHistory>,
    pub update_cancel: AtomicBool,
}

impl AppCore {
    pub fn new(app: AppHandle, resource_dir: Option<std::path::PathBuf>) -> Arc<Self> {
        let cfg = ConfigData::load();
        let vision = Arc::new(Vision::new(resource_dir));
        let ocr = Arc::new(OcrEngine::new(vision.resource_root.clone()));
        let gamepad = Arc::new(GamepadShared {
            capture: AtomicBool::new(false),
            cfg: Mutex::new(GamepadCfg {
                enabled: cfg.global_settings.enable_gamepad,
                button: cfg.global_settings.gamepad_mappings.toggle.button.clone(),
                mode: cfg.global_settings.gamepad_mappings.toggle.mode.clone(),
                hold_ms: cfg.global_settings.gamepad_mappings.toggle.hold_ms,
            }),
        });
        Arc::new(Self {
            app,
            config: Mutex::new(cfg),
            vision,
            ocr,
            paused: AtomicBool::new(true),
            focus_auto_paused: AtomicBool::new(false),
            focus_lost_at: Mutex::new(None),
            running: AtomicBool::new(true),
            exiting: AtomicBool::new(false),
            first_start: AtomicBool::new(true),
            status: Mutex::new("已停止".into()),
            logs: Mutex::new(Vec::new()),
            gamepad,
            debug_last: Mutex::new(None),
            gamepad_capture: AtomicBool::new(false),
            catch_history: Mutex::new(CatchHistory::load()),
            update_cancel: AtomicBool::new(false),
        })
    }

    /// 生成发给前端的钓获记录快览（lib.rs 的图鉴命令也在用）。
    pub fn history_view(history: &CatchHistory) -> CatchHistoryView {
        CatchHistoryView {
            today: local_date_key(),
            days: history.days.clone(),
            max_weights: history.max_weights.clone(),
            selected_qualities: history.selected_qualities.clone(),
        }
    }

    pub fn record_catch(&self, fish_name: &str, quality: Option<&str>, weight: f64, caught_at: &str) {
        let payload = {
            let mut history = self.catch_history.lock().unwrap();
            if !history.record(fish_name, quality, weight, Some(caught_at)) {
                return;
            }
            Self::history_view(&history)
        };
        let _ = self.app.emit("catch-history", payload);
    }

    pub fn set_fish_max_weight(&self, fish_name: &str, weight: f64) -> Option<CatchHistoryView> {
        let payload = {
            let mut history = self.catch_history.lock().unwrap();
            if !history.set_max_weight(fish_name, weight) {
                return None;
            }
            Self::history_view(&history)
        };
        let _ = self.app.emit("catch-history", payload.clone());
        Some(payload)
    }

    pub fn catch_history_snapshot(&self) -> CatchHistoryView {
        let history = self.catch_history.lock().unwrap();
        Self::history_view(&history)
    }

    pub fn export_catch_history_zip(&self) -> Result<Vec<u8>, String> {
        let history = self.catch_history.lock().unwrap().clone();
        history.to_backup_zip_bytes()
    }

    pub fn replace_catch_history(&self, history: CatchHistory) -> CatchHistoryView {
        let payload = {
            let mut guard = self.catch_history.lock().unwrap();
            *guard = history;
            guard.save();
            Self::history_view(&guard)
        };
        let _ = self.app.emit("catch-history", payload.clone());
        payload
    }

    pub fn clear_codex(&self) -> CatchHistoryView {
        let payload = {
            let mut history = self.catch_history.lock().unwrap();
            history.clear_codex();
            Self::history_view(&history)
        };
        let _ = self.app.emit("catch-history", payload.clone());
        payload
    }

    pub fn clear_day_catches(&self, date: &str) -> CatchHistoryView {
        let payload = {
            let mut history = self.catch_history.lock().unwrap();
            history.clear_day_catches(date);
            Self::history_view(&history)
        };
        let _ = self.app.emit("catch-history", payload.clone());
        payload
    }

    pub fn clear_history_catches(&self) -> CatchHistoryView {
        let payload = {
            let mut history = self.catch_history.lock().unwrap();
            history.clear_history_catches();
            Self::history_view(&history)
        };
        let _ = self.app.emit("catch-history", payload.clone());
        payload
    }

    pub fn log(&self, msg: impl Into<String>) {
        self.log_with_time(msg);
    }

    pub fn log_with_time(&self, msg: impl Into<String>) -> String {
        let stamp = crate::model::local_datetime_string();
        let m = format!("[{stamp}] {}", msg.into());
        if let Ok(mut logs) = self.logs.lock() {
            logs.push(m.clone());
            let len = logs.len();
            if len > 500 {
                logs.drain(0..(len - 500));
            }
        }
        let _ = self.app.emit("log", json!({ "message": m }));
        stamp
    }

    pub fn set_status(&self, status: &str) {
        if let Ok(mut s) = self.status.lock() {
            *s = status.to_string();
        }
        let _ = self.app.emit("status", status.to_string());
    }

    pub fn status_text(&self) -> String {
        self.status.lock().map(|s| s.clone()).unwrap_or_else(|_| "已停止".into())
    }

    pub fn emit_config(&self) {
        let snapshot = self.config.lock().unwrap().clone();
        let _ = self.app.emit("config", snapshot);
    }

    pub fn hotkey_config(&self) -> HotkeyConfig {
        let cfg = self.config.lock().unwrap();
        HotkeyConfig {
            hotkey: cfg.global_settings.hotkey.clone(),
            debug_hotkey: cfg.global_settings.debug_hotkey.clone(),
            enable_debug: cfg.global_settings.enable_debug_hotkey,
            enable_keyboard: cfg.global_settings.enable_keyboard,
            preset_modifier: cfg.global_settings.preset_hotkey_modifier.clone(),
        }
    }

    pub fn sync_gamepad(&self) {
        let cfg = self.config.lock().unwrap();
        if let Ok(mut g) = self.gamepad.cfg.lock() {
            g.enabled = cfg.global_settings.enable_gamepad;
            g.button = cfg.global_settings.gamepad_mappings.toggle.button.clone();
            g.mode = cfg.global_settings.gamepad_mappings.toggle.mode.clone();
            g.hold_ms = cfg.global_settings.gamepad_mappings.toggle.hold_ms;
        }
    }

    pub fn is_active(&self) -> bool {
        !self.paused.load(Ordering::SeqCst)
            && self.running.load(Ordering::SeqCst)
            && !self.exiting.load(Ordering::SeqCst)
    }

    pub fn display_label(cfg: &ConfigData, key: &str) -> String {
        let display = cfg.presets.get(key).map(|p| p.display_name.clone()).unwrap_or_else(|| key.to_string());
        let template = cfg.presets.get(key).map(|p| p.template_name.clone()).unwrap_or_default();
        if ConfigData::is_default_slot(key) || display == template {
            display
        } else {
            format!("{display}（{template}）")
        }
    }

    pub fn activate_game_window(&self) -> bool {
        #[cfg(windows)]
        unsafe {
            use windows::Win32::UI::WindowsAndMessaging::{SetForegroundWindow, ShowWindow, SW_RESTORE};
            let hwnd = vision::find_game_window();
            if hwnd.0.is_null() {
                return false;
            }
            let _ = ShowWindow(hwnd, SW_RESTORE);
            let ok = SetForegroundWindow(hwnd).as_bool();
            ok
        }
        #[cfg(not(windows))]
        false
    }

    pub fn toggle_script(&self) {
        if self.exiting.load(Ordering::SeqCst) {
            return;
        }
        if self.paused.load(Ordering::SeqCst) {
            // 启动前先检查游戏窗口，找不到就不进入运行状态、不触发后续检测。
            if self.vision.refresh_window().hwnd == 0 {
                self.set_status("未找到游戏窗口");
                self.log("未找到游戏窗口，请先打开游戏窗口后再启动。");
                return;
            }
            self.focus_auto_paused.store(false, Ordering::SeqCst);
            *self.focus_lost_at.lock().unwrap() = None;
            self.paused.store(false, Ordering::SeqCst);
            self.set_status("运行中");
            if self.first_start.swap(false, Ordering::SeqCst) {
                self.log("开始自动化钓鱼...");
                if self.activate_game_window() {
                    self.log("已激活游戏窗口");
                }
            } else {
                self.log("自动化已恢复。");
                if self.activate_game_window() {
                    self.log("已激活游戏窗口");
                }
            }
        } else {
            self.pause(None);
        }
    }

    pub fn pause(&self, reason: Option<&str>) {
        self.focus_auto_paused.store(false, Ordering::SeqCst);
        *self.focus_lost_at.lock().unwrap() = None;
        self.pause_inner(reason);
    }

    pub fn pause_focus_lost(&self) {
        self.focus_auto_paused.store(true, Ordering::SeqCst);
        *self.focus_lost_at.lock().unwrap() = Some(Instant::now());
        self.paused.store(true, Ordering::SeqCst);
        input::mouse_up_left();
        self.set_status("已暂停: 游戏窗口已失去焦点");
        self.log("检测到游戏窗口失去焦点，已暂停；1 分钟内回到游戏将自动继续。");
    }

    pub fn focus_resume_timed_out(&self) -> bool {
        self.focus_lost_at
            .lock()
            .unwrap()
            .map(|t| t.elapsed() >= Duration::from_secs(60))
            .unwrap_or(false)
    }

    pub fn cancel_focus_auto_resume(&self) {
        if !self.focus_auto_paused.swap(false, Ordering::SeqCst) {
            return;
        }
        *self.focus_lost_at.lock().unwrap() = None;
        if self.paused.load(Ordering::SeqCst) {
            self.set_status("已暂停: 超过 1 分钟未回到游戏");
            self.log("游戏窗口超过 1 分钟未恢复焦点，已取消自动恢复，请手动启动。");
        }
    }

    pub fn resume_from_focus(&self) -> bool {
        if self.exiting.load(Ordering::SeqCst)
            || !self.focus_auto_paused.swap(false, Ordering::SeqCst)
            || !self.paused.load(Ordering::SeqCst)
        {
            *self.focus_lost_at.lock().unwrap() = None;
            return false;
        }
        *self.focus_lost_at.lock().unwrap() = None;
        self.paused.store(false, Ordering::SeqCst);
        self.set_status("运行中");
        self.log("检测到游戏窗口恢复焦点，自动继续运行。");
        true
    }

    fn pause_inner(&self, reason: Option<&str>) {
        self.paused.store(true, Ordering::SeqCst);
        input::mouse_up_left();
        let status = match reason {
            Some(r) => format!("已暂停: {r}"),
            None => "已暂停".into(),
        };
        self.set_status(&status);
        match reason {
            Some(r) => self.log(format!("脚本已暂停（{r}），状态已重置，已松开鼠标。")),
            None => self.log("脚本已暂停，状态已重置，已松开鼠标。"),
        }
    }

    pub fn switch_preset(&self, key: &str, _source: &str) -> bool {
        let (ok, label) = {
            let mut cfg = self.config.lock().unwrap();
            if !cfg.presets.contains_key(key) {
                return false;
            }
            cfg.current_preset = key.to_string();
            cfg.save();
            let label = Self::display_label(&cfg, key);
            (true, label)
        };
        if !ok {
            return false;
        }
        let was_running = !self.paused.load(Ordering::SeqCst);
        if was_running {
            self.focus_auto_paused.store(false, Ordering::SeqCst);
            *self.focus_lost_at.lock().unwrap() = None;
            self.paused.store(true, Ordering::SeqCst);
            input::mouse_up_left();
        }
        self.set_status(&format!("预设已切换为 '{label}'，脚本已暂停。"));
        self.log(if was_running {
            format!("已切换预设为「{label}」，脚本已暂停。")
        } else {
            format!("已切换预设为「{label}」。")
        });
        self.emit_config();
        true
    }

    pub fn switch_preset_by_index(&self, index0: usize, source: &str) -> bool {
        let key = {
            let cfg = self.config.lock().unwrap();
            cfg.sorted_names().get(index0).cloned()
        };
        if let Some(k) = key {
            self.switch_preset(&k, source)
        } else {
            false
        }
    }

    pub fn take_debug_screenshot(&self) {
        let enabled = self.config.lock().unwrap().global_settings.enable_debug_hotkey;
        if !enabled {
            return;
        }
        self.set_status("正在生成调试截图...");
        self.log("正在生成调试截图...");
        match vision::save_debug_overlay(&self.vision) {
            Some(path) => {
                let p = path.to_string_lossy().to_string();
                if let Ok(mut d) = self.debug_last.lock() {
                    *d = Some(p.clone());
                }
                self.log(format!("调试截图已保存: {p}"));
                self.set_status("调试截图已生成");
                let _ = std::process::Command::new("rundll32")
                    .args(["url.dll,FileProtocolHandler", &p])
                    .spawn();
            }
            None => {
                self.log("截图失败: 无法捕获屏幕");
                self.set_status("截图失败");
            }
        }
    }

    pub fn handle_input_event(self: &Arc<Self>, ev: InputEvent) {
        match ev {
            InputEvent::Toggle => self.toggle_script(),
            InputEvent::MoveInput => {
                if self.is_active() {
                    self.pause(Some("检测到角色可能移动"));
                }
            }
            InputEvent::Debug => self.take_debug_screenshot(),
            InputEvent::Preset(idx) => {
                self.switch_preset_by_index(idx, "快捷键");
            }
            InputEvent::GamepadCapture { button, pressed, held_ms } => {
                if self.gamepad_capture.load(Ordering::SeqCst) {
                    let _ = self.app.emit(
                        "gamepad-capture",
                        json!({"button": button, "pressed": pressed, "held_ms": held_ms}),
                    );
                }
            }
        }
    }

    pub fn start_background(self: &Arc<Self>) {
        // 弹窗处理服务：运行中检测弹窗与焦点；因失焦暂停时等待焦点回到游戏并自动恢复
        {
            let core = self.clone();
            std::thread::spawn(move || {
                core.log("弹窗处理服务已启动。");
                let mut minimized_logged = false;
                let mut focus_regain_since: Option<Instant> = None;
                while !core.exiting.load(Ordering::SeqCst) {
                    if !core.is_active() {
                        minimized_logged = false;
                        if core.focus_auto_paused.load(Ordering::SeqCst) {
                            let m = core.vision.refresh_window();
                            let focused = m.hwnd != 0
                                && m.width > 0
                                && m.height > 0
                                && crate::vision::game_window_has_focus(&m) == Some(true);
                            if focused {
                                if focus_regain_since.is_none() {
                                    if core.focus_resume_timed_out() {
                                        core.cancel_focus_auto_resume();
                                        continue;
                                    }
                                    focus_regain_since = Some(Instant::now());
                                }
                                let since = focus_regain_since.unwrap();
                                if since.elapsed() >= Duration::from_millis(300) {
                                    focus_regain_since = None;
                                    core.resume_from_focus();
                                    continue;
                                }
                                std::thread::sleep(Duration::from_millis(80));
                                continue;
                            }
                            focus_regain_since = None;
                            if core.focus_resume_timed_out() {
                                core.cancel_focus_auto_resume();
                                continue;
                            }
                        }
                        focus_regain_since = None;
                        std::thread::sleep(Duration::from_millis(150));
                        continue;
                    }
                    focus_regain_since = None;
                    let m = core.vision.refresh_window();
                    if m.hwnd == 0 {
                        minimized_logged = false;
                        std::thread::sleep(Duration::from_millis(1000));
                        continue;
                    }
                    if m.width <= 0 || m.height <= 0 {
                        if !minimized_logged {
                            core.log("检测到游戏窗口最小化，已暂停检测，等待窗口恢复...");
                            minimized_logged = true;
                        }
                        std::thread::sleep(Duration::from_millis(1000));
                        continue;
                    }
                    if minimized_logged {
                        core.log("游戏窗口已恢复，继续检测弹窗。");
                        minimized_logged = false;
                    }
                    if crate::vision::game_window_has_focus(&m) == Some(false) {
                        core.pause_focus_lost();
                        continue;
                    }
                    if core.vision.find_popup_exclamation(0.7).is_some() {
                        core.log("检测到弹窗（加时/AFK），正在处理...");
                        let enable_jiashi = core.config.lock().unwrap().global_settings.enable_jiashi;
                        let (x, y) = if enable_jiashi {
                            core.log("已自动点击'是'。");
                            core.vision.release_pos()
                        } else {
                            core.log("已自动点击'否'。");
                            core.vision.no_pos()
                        };
                        let off = core.vision.metrics();
                        input::click_at(off.offset_x + x, off.offset_y + y);
                        std::thread::sleep(Duration::from_millis(1000));
                    }
                    std::thread::sleep(Duration::from_millis(500));
                }
                core.log("弹窗处理服务已停止。");
            });
        }

        // fishing worker (OCR warm-up at startup, then waits for first resume)
        {
            let core = self.clone();
            std::thread::spawn(move || {
                core.log("启动预热中...");
                match core.ocr.warm_up() {
                    Ok(()) => {
                        core.log("启动预热完成！开钓！！！");
                    }
                    Err(e) => {
                        core.log(format!("启动预热：同步渔获 OCR 预热失败: {e}"));
                        core.log("启动预热未完全完成：未预热的 OCR 会在首次使用时按需初始化");
                    }
                }
                crate::worker::run_worker_loop(core.clone());
                core.log("自动化钓鱼已停止。");
            });
        }

        // global keyboard & mouse hooks
        let core = self.clone();
        let cfg_fn = {
            let core = core.clone();
            Arc::new(move || core.hotkey_config()) as Arc<dyn Fn() -> HotkeyConfig + Send + Sync>
        };
        let emit_fn = {
            let core = core.clone();
            Arc::new(move |ev: InputEvent| core.handle_input_event(ev))
                as Arc<dyn Fn(InputEvent) + Send + Sync>
        };
        input::start_hooks(cfg_fn, emit_fn.clone());
        input::start_gamepad(self.gamepad.clone(), emit_fn);
        self.sync_gamepad();
    }

    pub fn shutdown(&self) {
        self.exiting.store(true, Ordering::SeqCst);
        self.running.store(false, Ordering::SeqCst);
        self.focus_auto_paused.store(false, Ordering::SeqCst);
        *self.focus_lost_at.lock().unwrap() = None;
        self.paused.store(true, Ordering::SeqCst);
        input::mouse_up_left();
    }
}