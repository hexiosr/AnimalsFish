use crate::core::AppCore;
use crate::model;
use crate::vision;
use std::sync::Arc;
use tauri::{AppHandle, Emitter, State};

#[tauri::command]
pub fn clear_logs(app: AppHandle, state: State<'_, Arc<AppCore>>) {
    if let Ok(mut logs) = state.logs.lock() {
        logs.clear();
    }
    let _ = app.emit("logs-cleared", ());
}

pub fn prune_old_logs(dir: &std::path::Path, keep: usize) {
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
pub fn export_logs_and_open(state: State<'_, Arc<AppCore>>) -> Result<String, String> {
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
pub fn open_github() -> Result<(), String> {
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
pub fn open_data_folder() -> Result<(), String> {
    let dir = model::catches_dir();
    std::fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
    let _ = std::process::Command::new("explorer").arg(&dir).spawn();
    Ok(())
}
