use crate::codex;
use crate::core::AppCore;
use crate::model;
use crate::model::{CatchHistory, CatchHistoryView, ConfigData, FishCatalogEntry};
use crate::vision;
use serde::Serialize;
use std::process::Command;
use std::sync::atomic::Ordering;
use std::sync::Arc;
use tauri::{Emitter, State};

#[cfg(windows)]
use std::os::windows::process::CommandExt;
#[cfg(windows)]
const CREATE_NO_WINDOW: u32 = 0x08000000;

#[derive(Serialize)]
pub struct Bootstrap {
    config: ConfigData,
    status: String,
    logs: Vec<String>,
    paused: bool,
    elapsed_ms: u64,
    data_dir: String,
    version: String,
    fish_catalog: Vec<FishCatalogEntry>,
    catch_history: CatchHistoryView,
}

#[tauri::command]
pub fn get_bootstrap(state: State<'_, Arc<AppCore>>) -> Bootstrap {
    let config = state.config.lock().unwrap().clone();
    let logs = state.logs.lock().unwrap().clone();
    Bootstrap {
        config,
        status: state.status_text(),
        logs,
        paused: state.paused.load(Ordering::SeqCst),
        elapsed_ms: state.log_elapsed_ms.load(Ordering::SeqCst),
        data_dir: model::data_dir().to_string_lossy().to_string(),
        version: env!("CARGO_PKG_VERSION").to_string(),
        fish_catalog: state.ocr.fish_catalog(),
        catch_history: state.catch_history_snapshot(),
    }
}

#[tauri::command]
pub fn get_catch_history(state: State<'_, Arc<AppCore>>) -> CatchHistoryView {
    state.catch_history_snapshot()
}

#[tauri::command]
pub fn set_fish_max_weight(
    state: State<'_, Arc<AppCore>>,
    fish_name: String,
    weight: f64,
    quality: Option<String>,
) -> Result<CatchHistoryView, String> {
    let quality = quality
        .as_deref()
        .map(str::trim)
        .filter(|q| !q.is_empty())
        .ok_or_else(|| "缺少品质，无法保存重量".to_string())?;
    if weight.is_finite() && weight > 0.0 {
        let catalog = state.ocr.fish_catalog();
        if let Some((min, max, raw)) = codex::weight_range_for_fish(&catalog, &fish_name, quality) {
            if weight < min - 1e-9 || weight > max + 1e-9 {
                let label = if raw.to_ascii_lowercase().ends_with("kg") || raw.ends_with("千克") {
                    raw
                } else {
                    format!("{raw} kg")
                };
                return Err(format!("重量需在 {label} 区间内"));
            }
        }
    }
    state
        .set_fish_max_weight(&fish_name, quality, weight)
        .ok_or_else(|| "保存当前品质重量失败".to_string())
}

#[derive(Serialize)]
pub struct QualityToggleResult {
    history: CatchHistoryView,
    unlocked: bool,
}

#[tauri::command]
pub fn get_codex_view(
    state: State<'_, Arc<AppCore>>,
    query: codex::CodexQuery,
) -> codex::CodexView {
    let catalog = state.ocr.fish_catalog();
    let history = state.catch_history.lock().unwrap();
    codex::build_codex_view(&history, &catalog, &query)
}

#[tauri::command]
pub fn get_codex_filter_options(state: State<'_, Arc<AppCore>>) -> codex::CodexFilterOptions {
    let catalog = state.ocr.fish_catalog();
    codex::filter_options(&catalog)
}

#[tauri::command]
pub fn get_codex_fish_detail(
    state: State<'_, Arc<AppCore>>,
    fish_name: String,
    date: String,
    quality: Option<String>,
) -> Option<codex::CodexFishDetail> {
    let catalog = state.ocr.fish_catalog();
    let history = state.catch_history.lock().unwrap();
    codex::fish_detail(
        &history,
        &catalog,
        &fish_name,
        &date,
        quality.as_deref().unwrap_or(""),
    )
}

#[tauri::command]
pub fn toggle_fish_quality(
    state: State<'_, Arc<AppCore>>,
    fish_name: String,
    quality: String,
) -> Result<QualityToggleResult, String> {
    let catalog = state.ocr.fish_catalog();
    let (history_view, unlocked) = {
        let mut history = state.catch_history.lock().unwrap();
        let mut current = codex::effective_qualities(&history, &catalog, &fish_name);
        let quality = quality.trim();
        let unlocked = if let Some(pos) = current.iter().position(|q| q == quality) {
            current.remove(pos);
            false
        } else {
            let Some(normalized) = model::normalize_quality(quality) else {
                return Err("无效的品质".into());
            };
            current.push(normalized.to_string());
            true
        };
        if !history.set_selected_qualities(&fish_name, &current) {
            return Err("保存品质失败".into());
        }
        (AppCore::history_view(&history), unlocked)
    };
    let _ = state.app.emit("catch-history", history_view.clone());
    Ok(QualityToggleResult {
        history: history_view,
        unlocked,
    })
}

pub fn pick_codex_backup_path(save: bool, default_name: &str) -> Result<String, String> {
    #[cfg(windows)]
    {
        let title = if save {
            "导出 AnimalsFish 图鉴备份压缩包"
        } else {
            "选择 AnimalsFish 图鉴备份压缩包"
        };
        let dialog_kind = if save {
            "SaveFileDialog"
        } else {
            "OpenFileDialog"
        };
        let default_name = default_name.replace('\'', "''");
        let script = format!(
            r#"
Add-Type -AssemblyName System.Windows.Forms
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$dialog = New-Object System.Windows.Forms.{dialog_kind}
$dialog.Title = '{title}'
$dialog.Filter = 'AnimalsFish 图鉴备份压缩包 (*.zip)|*.zip'
$dialog.ValidateNames = $true
if ($dialog -is [System.Windows.Forms.SaveFileDialog]) {{
  $dialog.DefaultExt = 'zip'
  $dialog.AddExtension = $true
  $dialog.OverwritePrompt = $true
  $dialog.FileName = '{default_name}'
}} else {{
  $dialog.CheckFileExists = $true
  $dialog.Multiselect = $false
}}
if ($dialog.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {{
  [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
  Write-Output $dialog.FileName
}}
"#
        );
        let mut cmd = Command::new("powershell.exe");
        cmd.args(["-NoProfile", "-STA", "-Command", &script]);
        cmd.creation_flags(CREATE_NO_WINDOW);
        let output = cmd.output().map_err(|e| format!("无法打开文件选择窗口：{e}"))?;
        let path = String::from_utf8_lossy(&output.stdout)
            .trim()
            .trim_start_matches('\u{feff}')
            .trim()
            .to_string();
        if path.is_empty() {
            return Err(if save {
                "已取消选择导出位置".into()
            } else {
                "已取消选择备份文件".into()
            });
        }
        Ok(path)
    }
    #[cfg(not(windows))]
    {
        Err("当前系统暂不支持文件选择".into())
    }
}

#[tauri::command]
pub fn export_codex_backup(state: State<'_, Arc<AppCore>>) -> Result<String, String> {
    let default_name = format!(
        "AnimalsFish_图鉴备份_{}.zip",
        vision::chrono_like_timestamp()
    );
    let path = pick_codex_backup_path(true, &default_name)?;
    let bytes = state.export_catch_history_zip()?;
    let path = std::path::PathBuf::from(path);
    if let Some(parent) = path.parent() {
        if !parent.as_os_str().is_empty() && !parent.is_dir() {
            return Err("选择的导出位置不存在".into());
        }
    }
    std::fs::write(&path, bytes.as_slice()).map_err(|e| format!("保存图鉴备份失败：{e}"))?;
    state.log(format!("已导出图鉴备份: {}", path.display()));
    Ok(path.to_string_lossy().to_string())
}

#[tauri::command]
pub fn clear_codex(state: State<'_, Arc<AppCore>>) -> CatchHistoryView {
    let view = state.clear_codex();
    state.log("已清除图鉴点亮状态与图鉴最大重量（保留每日钓获记录）");
    view
}

#[tauri::command]
pub fn clear_day_catches(state: State<'_, Arc<AppCore>>, date: String) -> CatchHistoryView {
    let view = state.clear_day_catches(&date);
    state.log(format!("已清除 {date} 的钓获记录（图鉴保持不变）"));
    view
}

#[tauri::command]
pub fn clear_catch_history(state: State<'_, Arc<AppCore>>) -> CatchHistoryView {
    let view = state.clear_history_catches();
    state.log("已清除全部日期的钓获记录（图鉴保持不变）");
    view
}

#[tauri::command]
pub fn import_codex_backup(state: State<'_, Arc<AppCore>>) -> Result<CatchHistoryView, String> {
    let path = pick_codex_backup_path(false, "")?;
    if !std::path::Path::new(&path)
        .extension()
        .and_then(|e| e.to_str())
        .is_some_and(|e| e.eq_ignore_ascii_case("zip"))
    {
        return Err("请选择 .zip 格式的图鉴备份压缩包".into());
    }
    let bytes = std::fs::read(&path).map_err(|e| format!("读取备份文件失败：{e}"))?;
    let history = CatchHistory::from_backup_zip_bytes(&bytes)?;
    let view = state.replace_catch_history(history);
    state.log(format!("已恢复图鉴备份: {path}"));
    Ok(view)
}
