pub mod embedded;
mod core;
mod input;
mod model;
mod ocr;
mod vision;
mod worker;

use core::AppCore;
use model::{CatchHistoryView, ConfigData, FishCatalogEntry, GlobalSettings, Preset};
use serde::Serialize;
use std::collections::HashMap;
use std::sync::atomic::Ordering;
use std::sync::Arc;
use tauri::{Manager, State, WebviewWindow};

#[derive(Serialize)]
struct Bootstrap {
    config: ConfigData,
    status: String,
    logs: Vec<String>,
    paused: bool,
    data_dir: String,
    version: String,
    fish_rarities: HashMap<String, u8>,
    fish_catalog: Vec<FishCatalogEntry>,
    catch_history: CatchHistoryView,
}

#[tauri::command]
fn get_bootstrap(state: State<'_, Arc<AppCore>>) -> Bootstrap {
    let config = state.config.lock().unwrap().clone();
    let logs = state.logs.lock().unwrap().clone();
    Bootstrap {
        config,
        status: state.status_text(),
        logs,
        paused: state.paused.load(Ordering::SeqCst),
        data_dir: model::data_dir().to_string_lossy().to_string(),
        version: env!("CARGO_PKG_VERSION").to_string(),
        fish_rarities: state.ocr.fish_rarities(),
        fish_catalog: state.ocr.fish_catalog(),
        catch_history: state.catch_history_snapshot(),
    }
}

#[tauri::command]
fn get_catch_history(state: State<'_, Arc<AppCore>>) -> CatchHistoryView {
    state.catch_history_snapshot()
}

#[tauri::command]
fn set_fish_qualities(
    state: State<'_, Arc<AppCore>>,
    fish_name: String,
    qualities: Vec<String>,
) -> Result<CatchHistoryView, String> {
    state
        .set_fish_qualities(&fish_name, &qualities)
        .ok_or_else(|| "保存品质失败".to_string())
}

#[tauri::command]
fn set_fish_max_weight(
    state: State<'_, Arc<AppCore>>,
    fish_name: String,
    weight: f64,
) -> Result<CatchHistoryView, String> {
    state
        .set_fish_max_weight(&fish_name, weight)
        .ok_or_else(|| "保存最大重量失败".to_string())
}

#[tauri::command]
fn save_preset(state: State<'_, Arc<AppCore>>, key: String, preset: Preset) -> Result<ConfigData, String> {
    let snapshot = {
        let mut cfg = state.config.lock().unwrap();
        let p = cfg.presets.get_mut(&key).ok_or_else(|| "预设不存在".to_string())?;
        p.cast_time = preset.cast_time;
        p.release_time = preset.release_time;
        p.max_pulls = preset.max_pulls;
        p.cycle_interval = preset.cycle_interval;
        if p.is_smart() {
            p.smart_velocity_threshold = preset.smart_velocity_threshold.or(Some(15.0));
            p.reel_in_time = None;
        } else {
            p.reel_in_time = preset.reel_in_time.or(Some(0.4));
            p.smart_velocity_threshold = None;
        }
        p.sanitize();
        cfg.save();
        cfg.clone()
    };
    state.emit_config();
    state.log("钓鱼配置已保存。");
    Ok(snapshot)
}

#[tauri::command]
fn reset_preset_defaults(state: State<'_, Arc<AppCore>>, key: String) -> Result<Preset, String> {
    let cfg = state.config.lock().unwrap();
    let p = cfg.presets.get(&key).ok_or_else(|| "预设不存在".to_string())?;
    let mut d = Preset::template_default(&p.template_name);
    d.display_name = p.display_name.clone();
    d.template_name = p.template_name.clone();
    Ok(d)
}

#[tauri::command]
fn switch_preset(state: State<'_, Arc<AppCore>>, key: String) -> Result<ConfigData, String> {
    if !state.config.lock().unwrap().presets.contains_key(&key) {
        return Err("预设不存在".into());
    }
    state.switch_preset(&key, "UI");
    let snapshot = state.config.lock().unwrap().clone();
    Ok(snapshot)
}

#[tauri::command]
fn add_preset(state: State<'_, Arc<AppCore>>, source_key: String, name: String) -> Result<ConfigData, String> {
    let label = {
        let mut cfg = state.config.lock().unwrap();
        let key = cfg.add_preset(&source_key, &name)?;
        let p = cfg.presets.get(&key).unwrap().clone();
        let label = format!("{}（{}）", p.display_name, p.template_name);
        (key, label)
    };
    state.log(format!("已新增预设 {}", label.1));
    state.switch_preset(&label.0, "UI");
    Ok(state.config.lock().unwrap().clone())
}

#[tauri::command]
fn rename_preset(state: State<'_, Arc<AppCore>>, key: String, name: String) -> Result<ConfigData, String> {
    let snapshot = {
        let mut cfg = state.config.lock().unwrap();
        cfg.rename_preset(&key, &name)?;
        cfg.clone()
    };
    state.log(format!("预设已重命名为 {}", name.trim()));
    state.emit_config();
    Ok(snapshot)
}

#[tauri::command]
fn delete_preset(state: State<'_, Arc<AppCore>>, key: String) -> Result<ConfigData, String> {
    let (deleted_current, display, was_paused, new_current) = {
        let mut cfg = state.config.lock().unwrap();
        let display = cfg.presets.get(&key).map(|p| p.display_name.clone()).unwrap_or_else(|| key.clone());
        let was_current = cfg.current_preset == key;
        let new_current = cfg.delete_preset(&key)?;
        (was_current, display, state.paused.load(Ordering::SeqCst), new_current)
    };
    state.log(format!("预设 {display} 已删除"));
    if deleted_current || !state.paused.load(Ordering::SeqCst) {
        if !was_paused {
            state.pause(None);
        }
        if deleted_current {
            state.switch_preset(&new_current, "UI");
        } else {
            state.emit_config();
        }
    } else {
        state.emit_config();
    }
    Ok(state.config.lock().unwrap().clone())
}

#[tauri::command]
fn save_global_settings(
    state: State<'_, Arc<AppCore>>,
    window: WebviewWindow,
    mut settings: GlobalSettings,
) -> Result<ConfigData, String> {
    settings.sanitize();
    let snapshot = {
        let mut cfg = state.config.lock().unwrap();
        cfg.global_settings = settings.clone();
        cfg.save();
        cfg.clone()
    };
    let _ = window.set_always_on_top(settings.always_on_top);
    state.sync_gamepad();
    state.emit_config();
    Ok(snapshot)
}

#[tauri::command]
fn set_always_on_top(
    state: State<'_, Arc<AppCore>>,
    window: WebviewWindow,
    value: bool,
) -> Result<ConfigData, String> {
    let snapshot = {
        let mut cfg = state.config.lock().unwrap();
        cfg.global_settings.always_on_top = value;
        cfg.save();
        cfg.clone()
    };
    let _ = window.set_always_on_top(value);
    state.emit_config();
    Ok(snapshot)
}

#[tauri::command]
fn reset_hotkeys(state: State<'_, Arc<AppCore>>) -> Result<ConfigData, String> {
    let snapshot = {
        let mut cfg = state.config.lock().unwrap();
        cfg.global_settings.hotkey = "F2".into();
        cfg.global_settings.debug_hotkey = "F10".into();
        cfg.global_settings.gamepad_mappings.toggle.button = "LS".into();
        cfg.global_settings.gamepad_mappings.toggle.mode = "press".into();
        cfg.global_settings.gamepad_mappings.toggle.hold_ms = 500;
        cfg.save();
        cfg.clone()
    };
    state.sync_gamepad();
    state.emit_config();
    state.log("已将快捷键恢复为默认值。");
    Ok(snapshot)
}

#[tauri::command]
fn toggle_script(state: State<'_, Arc<AppCore>>) {
    state.toggle_script();
}

#[tauri::command]
fn take_debug_screenshot(state: State<'_, Arc<AppCore>>) {
    state.take_debug_screenshot();
}

#[tauri::command]
fn set_gamepad_capture(state: State<'_, Arc<AppCore>>, active: bool) -> bool {
    state.gamepad.capture.store(active, Ordering::SeqCst);
    state.gamepad_capture.store(active, Ordering::SeqCst);
    active
}

#[tauri::command]
fn clear_logs(state: State<'_, Arc<AppCore>>) {
    if let Ok(mut logs) = state.logs.lock() {
        logs.clear();
    }
}

fn prune_old_logs(dir: &std::path::Path, keep: usize) {
    let Ok(entries) = std::fs::read_dir(dir) else { return };
    let mut logs: Vec<(String, std::path::PathBuf)> = entries
        .flatten()
        .filter_map(|entry| {
            let path = entry.path();
            if !path.is_file() {
                return None;
            }
            let name = path.file_name()?.to_str()?.to_string();
            if name.starts_with("运行日志_") && name.ends_with(".log") {
                Some((name, path))
            } else {
                None
            }
        })
        .collect();
    // 文件名中包含 YYYYMMDD_HHMMSS，按名称倒序即为最新在前
    logs.sort_by(|a, b| b.0.cmp(&a.0));
    for (_, path) in logs.into_iter().skip(keep) {
        let _ = std::fs::remove_file(path);
    }
}

#[tauri::command]
fn export_logs_and_open(state: State<'_, Arc<AppCore>>) -> Result<String, String> {
    let dir = model::data_dir().join("log");
    std::fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
    let logs = state.logs.lock().unwrap().clone();
    let content = logs.join("\r\n");
    let fname = format!("运行日志_{}.log", vision::chrono_like_timestamp());
    let path = dir.join(&fname);
    std::fs::write(&path, &content).map_err(|e| e.to_string())?;
    // 旧版本遗留的 latest.log 不再保留，日志目录只保留最新的 5 份
    let _ = std::fs::remove_file(dir.join("latest.log"));
    prune_old_logs(&dir, 5);
    let _ = std::process::Command::new("explorer").arg(&dir).spawn();
    state.log(format!("已保存当前运行日志: {}", path.display()));
    Ok(path.to_string_lossy().to_string())
}

#[tauri::command]
fn open_github() -> Result<(), String> {
    #[cfg(target_os = "windows")]
    {
        std::process::Command::new("rundll32.exe")
            .args(["url.dll,FileProtocolHandler", "https://github.com/hexiosr/AnimalsFish"])
            .spawn()
            .map_err(|e| e.to_string())?;
    }
    #[cfg(not(target_os = "windows"))]
    {
        std::process::Command::new("xdg-open")
            .arg("https://github.com/hexiosr/AnimalsFish")
            .spawn()
            .map_err(|e| e.to_string())?;
    }
    Ok(())
}

#[tauri::command]
fn open_data_folder() -> Result<(), String> {
    let dir = model::data_dir();
    std::fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
    let _ = std::process::Command::new("explorer").arg(&dir).spawn();
    Ok(())
}

#[tauri::command]
fn window_start_drag(window: WebviewWindow) -> Result<(), String> {
    window.start_dragging().map_err(|e| e.to_string())
}

#[tauri::command]
fn window_minimize(window: WebviewWindow) -> Result<(), String> {
    window.minimize().map_err(|e| e.to_string())
}

#[tauri::command]
fn window_close(state: State<'_, Arc<AppCore>>, window: WebviewWindow) -> Result<(), String> {
    state.shutdown();
    window.close().map_err(|e| e.to_string())
}

pub fn run() {
    #[cfg(windows)]
    unsafe {
        use windows::Win32::UI::HiDpi::{
            SetProcessDpiAwarenessContext, DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2,
        };
        let _ = SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
    }

    tauri::Builder::default()
        .setup(|app| {
            let resource_dir = app.path().resource_dir().ok();
            let core = AppCore::new(app.handle().clone(), resource_dir);
            app.manage(core.clone());
            core.log("正在检测游戏窗口...");
            let m = core.vision.refresh_window();
            if m.hwnd != 0 {
                core.log(format!("游戏窗口: {}x{}", m.width, m.height));
            } else {
                core.log("⚠️ 未找到游戏窗口，使用全屏模式");
            }
            // apply saved always-on-top and start hooks / background threads
            if let Some(win) = app.get_webview_window("main") {
                let top = core.config.lock().unwrap().global_settings.always_on_top;
                let _ = win.set_always_on_top(top);
            }
            core.start_background();
            Ok(())
        })
        .on_window_event(|window, event| {
            if let tauri::WindowEvent::CloseRequested { .. } = event {
                if let Some(core) = window.try_state::<Arc<AppCore>>() {
                    core.shutdown();
                }
            }
        })
        .invoke_handler(tauri::generate_handler![
            get_bootstrap,
            get_catch_history,
            set_fish_qualities,
            set_fish_max_weight,
            save_preset,
            reset_preset_defaults,
            switch_preset,
            add_preset,
            rename_preset,
            delete_preset,
            save_global_settings,
            set_always_on_top,
            reset_hotkeys,
            toggle_script,
            take_debug_screenshot,
            set_gamepad_capture,
            clear_logs,
            export_logs_and_open,
            open_github,
            open_data_folder,
            window_start_drag,
            window_minimize,
            window_close
        ])
        .run(tauri::generate_context!())
        .expect("error while running AnimalsFish");
}