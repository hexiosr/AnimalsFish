use crate::core::AppCore;
use crate::model::{ConfigData, GlobalSettings, Preset};
use std::sync::atomic::Ordering;
use std::sync::Arc;
use tauri::{State, WebviewWindow};

#[tauri::command]
pub fn save_preset(state: State<'_, Arc<AppCore>>, key: String, preset: Preset) -> Result<ConfigData, String> {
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
pub fn reset_preset_defaults(state: State<'_, Arc<AppCore>>, key: String) -> Result<Preset, String> {
    let cfg = state.config.lock().unwrap();
    let p = cfg.presets.get(&key).ok_or_else(|| "预设不存在".to_string())?;
    let mut d = Preset::template_default(&p.template_name);
    d.display_name = p.display_name.clone();
    d.template_name = p.template_name.clone();
    Ok(d)
}

#[tauri::command]
pub fn switch_preset(state: State<'_, Arc<AppCore>>, key: String) -> Result<ConfigData, String> {
    if !state.config.lock().unwrap().presets.contains_key(&key) {
        return Err("预设不存在".into());
    }
    state.switch_preset(&key, "UI");
    let snapshot = state.config.lock().unwrap().clone();
    Ok(snapshot)
}

#[tauri::command]
pub fn add_preset(state: State<'_, Arc<AppCore>>, source_key: String, name: String) -> Result<ConfigData, String> {
    let label = {
        let mut cfg = state.config.lock().unwrap();
        let key = cfg.add_preset(&source_key, &name)?;
        let label = AppCore::display_label(&cfg, &key);
        (key, label)
    };
    state.log(format!("已新增预设 {}", label.1));
    state.switch_preset(&label.0, "UI");
    Ok(state.config.lock().unwrap().clone())
}

#[tauri::command]
pub fn rename_preset(state: State<'_, Arc<AppCore>>, key: String, name: String) -> Result<ConfigData, String> {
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
pub fn delete_preset(state: State<'_, Arc<AppCore>>, key: String) -> Result<ConfigData, String> {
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
pub fn save_global_settings(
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
pub fn set_auto_update(state: State<'_, Arc<AppCore>>, value: bool) -> Result<ConfigData, String> {
    let snapshot = {
        let mut cfg = state.config.lock().unwrap();
        cfg.global_settings.auto_update = value;
        cfg.save();
        cfg.clone()
    };
    state.emit_config();
    Ok(snapshot)
}

#[tauri::command]
pub fn set_always_on_top(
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
pub fn reset_hotkeys(state: State<'_, Arc<AppCore>>) -> Result<ConfigData, String> {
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
pub fn set_gamepad_capture(state: State<'_, Arc<AppCore>>, active: bool) -> bool {
    state.gamepad.capture.store(active, Ordering::SeqCst);
    state.gamepad_capture.store(active, Ordering::SeqCst);
    active
}
