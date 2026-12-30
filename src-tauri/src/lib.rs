pub mod embedded;
mod codex;
mod core;
mod input;
mod model;
mod ocr;
mod vision;
mod worker;

use core::AppCore;
use model::{CatchHistory, CatchHistoryView, ConfigData, FishCatalogEntry, GlobalSettings, Preset};
use serde::Serialize;
use std::collections::HashMap;
use std::io::Read;
use std::process::{Command, Stdio};
use std::sync::atomic::Ordering;
use std::sync::Arc;
use std::time::{Duration, Instant};
use tauri::{AppHandle, Emitter, Manager, State, WebviewUrl, WebviewWindow, WebviewWindowBuilder};

#[cfg(windows)]
use std::os::windows::process::CommandExt;

#[cfg(windows)]
const CREATE_NO_WINDOW: u32 = 0x08000000;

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

#[derive(Serialize)]
struct UpdateInfo {
    current_version: String,
    latest_version: String,
    has_update: bool,
    notes: String,
    html_url: String,
    download_url: String,
    size: u64,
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

#[derive(Serialize)]
struct QualityToggleResult {
    history: CatchHistoryView,
    unlocked: bool,
}

fn catch_history_view(history: &CatchHistory) -> CatchHistoryView {
    CatchHistoryView {
        today: model::local_date_key(),
        days: history.days.clone(),
        max_weights: history.max_weights.clone(),
        selected_qualities: history.selected_qualities.clone(),
    }
}

#[tauri::command]
fn get_codex_view(
    state: State<'_, Arc<AppCore>>,
    query: codex::CodexQuery,
) -> codex::CodexView {
    let catalog = state.ocr.fish_catalog();
    let history = state.catch_history.lock().unwrap();
    codex::build_codex_view(&history, &catalog, &query)
}

#[tauri::command]
fn get_codex_filter_options(state: State<'_, Arc<AppCore>>) -> codex::CodexFilterOptions {
    let catalog = state.ocr.fish_catalog();
    codex::filter_options(&catalog)
}

#[tauri::command]
fn get_codex_fish_detail(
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
fn toggle_fish_quality(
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
        (catch_history_view(&history), unlocked)
    };
    let _ = state.app.emit("catch-history", history_view.clone());
    Ok(QualityToggleResult {
        history: history_view,
        unlocked,
    })
}

#[tauri::command]
fn toggle_all_fish_qualities(
    state: State<'_, Arc<AppCore>>,
    fish_name: String,
) -> Result<QualityToggleResult, String> {
    let catalog = state.ocr.fish_catalog();
    let (history_view, unlocked) = {
        let mut history = state.catch_history.lock().unwrap();
        let current = codex::effective_qualities(&history, &catalog, &fish_name);
        let all_selected = current.len() == model::QUALITY_ORDER.len();
        let next: Vec<String> = if all_selected {
            Vec::new()
        } else {
            model::QUALITY_ORDER.iter().map(|q| (*q).to_string()).collect()
        };
        if !history.set_selected_qualities(&fish_name, &next) {
            return Err("保存品质失败".into());
        }
        (catch_history_view(&history), !all_selected)
    };
    let _ = state.app.emit("catch-history", history_view.clone());
    Ok(QualityToggleResult {
        history: history_view,
        unlocked,
    })
}

fn version_tuple(raw: &str) -> (u64, u64, u64) {
    let core = raw
        .trim()
        .trim_start_matches(|c: char| c == 'v' || c == 'V')
        .split(|c: char| c == '-' || c == '+')
        .next()
        .unwrap_or("");
    let mut it = core.split('.').map(|part| part.parse::<u64>().unwrap_or(0));
    (
        it.next().unwrap_or(0),
        it.next().unwrap_or(0),
        it.next().unwrap_or(0),
    )
}

fn read_reg_value(name: &str) -> Option<String> {
    let mut cmd = Command::new("reg.exe");
    cmd.args([
        "query",
        r"HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings",
        "/v",
        name,
    ]);
    #[cfg(windows)]
    {
        cmd.creation_flags(CREATE_NO_WINDOW);
    }
    let output = cmd.output().ok()?;
    if !output.status.success() {
        return None;
    }
    let text = String::from_utf8_lossy(&output.stdout);
    for line in text.lines() {
        if line.contains(name) {
            if let Some(last) = line.split_whitespace().last() {
                let value = last.trim().to_string();
                if !value.is_empty() {
                    return Some(value);
                }
            }
        }
    }
    None
}

fn system_proxy() -> Option<String> {
    for key in ["HTTPS_PROXY", "https_proxy", "ALL_PROXY", "all_proxy"] {
        if let Ok(value) = std::env::var(key) {
            let value = value.trim().to_string();
            if !value.is_empty() {
                return Some(value);
            }
        }
    }
    #[cfg(windows)]
    {
        let enabled = read_reg_value("ProxyEnable")
            .map(|v| v == "0x1" || v == "1")
            .unwrap_or(false);
        if enabled {
            if let Some(server) = read_reg_value("ProxyServer") {
                let lower = server.to_ascii_lowercase();
                let candidate = if let Some(idx) = lower.find("https=") {
                    server[idx + 6..].split(';').next().unwrap_or("")
                } else if let Some(idx) = lower.find("socks=") {
                    let value = server[idx + 6..].split(';').next().unwrap_or("").trim();
                    if value.is_empty() {
                        ""
                    } else {
                        return Some(if value.contains("://") {
                            value.to_string()
                        } else {
                            format!("socks5h://{value}")
                        });
                    }
                } else if let Some(idx) = lower.find("http=") {
                    server[idx + 5..].split(';').next().unwrap_or("")
                } else {
                    server.as_str()
                };
                let candidate = candidate.trim();
                if !candidate.is_empty() {
                    return Some(if candidate.contains("://") {
                        candidate.to_string()
                    } else {
                        format!("http://{candidate}")
                    });
                }
            }
        }
    }
    None
}

fn latest_release_tag_from_redirect() -> Result<String, String> {
    let url = "https://github.com/hexiosr/AnimalsFish/releases/latest";
    let null_sink = if cfg!(windows) { "NUL" } else { "/dev/null" };
    let mut cmd = Command::new("curl.exe");
    cmd.args([
        "-sS",
        "-L",
        "--max-time",
        "15",
        "-o",
        null_sink,
        "-w",
        "%{url_effective}",
        "-H",
        "User-Agent: AnimalsFish",
        url,
    ]);
    if let Some(proxy) = system_proxy() {
        cmd.arg("-x").arg(proxy);
    }
    #[cfg(windows)]
    {
        cmd.creation_flags(CREATE_NO_WINDOW);
    }
    let output = cmd.output().map_err(|e| format!("无法启动更新检查：{e}"))?;
    if !output.status.success() {
        let err = String::from_utf8_lossy(&output.stderr).trim().to_string();
        return Err(if err.is_empty() { "请求 Release 页面失败".into() } else { err.to_string() });
    }
    let effective = String::from_utf8_lossy(&output.stdout).trim().to_string();
    let tag = effective
        .split("/releases/tag/")
        .nth(1)
        .unwrap_or("")
        .trim_matches('/')
        .split('?')
        .next()
        .unwrap_or("")
        .trim_start_matches(|c: char| c == 'v' || c == 'V')
        .to_string();
    if tag.is_empty() {
        return Err("Release 跳转未解析到最新版本号".into());
    }
    Ok(tag)
}

fn fetch_api_release() -> Result<serde_json::Value, String> {
    let api = "https://api.github.com/repos/hexiosr/AnimalsFish/releases/latest";
    let mut cmd = Command::new("curl.exe");
    cmd.args([
        "-sS",
        "-L",
        "--max-time",
        "10",
        "-H",
        "User-Agent: AnimalsFish",
        "-H",
        "Accept: application/vnd.github+json",
        api,
    ]);
    if let Some(proxy) = system_proxy() {
        cmd.arg("-x").arg(proxy);
    }
    #[cfg(windows)]
    {
        cmd.creation_flags(CREATE_NO_WINDOW);
    }
    let output = cmd.output().map_err(|e| format!("无法启动 API 请求：{e}"))?;
    if !output.status.success() {
        let err = String::from_utf8_lossy(&output.stderr).trim().to_string();
        return Err(if err.is_empty() { "GitHub API 请求失败".into() } else { err.to_string() });
    }
    serde_json::from_slice::<serde_json::Value>(&output.stdout)
        .map_err(|e| format!("解析 API 返回失败：{e}"))
}

fn decode_html_entities(input: &str) -> String {
    input
        .replace("&nbsp;", " ")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", "\"")
        .replace("&#39;", "'")
        .replace("&apos;", "'")
        .replace("&amp;", "&")
}

fn html_to_note_text(raw: &str) -> String {
    let decoded = decode_html_entities(raw);
    let with_breaks = decoded
        .replace("<br>", "\n")
        .replace("<br/>", "\n")
        .replace("<br />", "\n")
        .replace("</li>", "\n")
        .replace("</h2>", "\n")
        .replace("</h3>", "\n")
        .replace("</p>", "\n");
    let stripped = regex::Regex::new(r"(?i)<[^>]+>")
        .map(|re| re.replace_all(&with_breaks, "").to_string())
        .unwrap_or(with_breaks);
    let mut lines = Vec::new();
    for line in stripped.lines() {
        let cleaned = line
            .trim()
            .trim_start_matches('#')
            .trim()
            .trim_start_matches(|c: char| c == '-' || c == '*' || c == '•')
            .trim();
        if cleaned.is_empty() || cleaned == "更新内容" || cleaned == "更新日志" {
            continue;
        }
        lines.push(cleaned.to_string());
    }
    lines.join("\n")
}

fn fetch_atom_release_notes(version: &str) -> Result<String, String> {
    let url = "https://github.com/hexiosr/AnimalsFish/releases.atom";
    let mut cmd = Command::new("curl.exe");
    cmd.args([
        "-sS",
        "-L",
        "--max-time",
        "12",
        "-H",
        "User-Agent: AnimalsFish",
        url,
    ]);
    if let Some(proxy) = system_proxy() {
        cmd.arg("-x").arg(proxy);
    }
    #[cfg(windows)]
    {
        cmd.creation_flags(CREATE_NO_WINDOW);
    }
    let output = cmd.output().map_err(|e| format!("无法启动 Release 订阅请求：{e}"))?;
    if !output.status.success() {
        let err = String::from_utf8_lossy(&output.stderr).trim().to_string();
        return Err(if err.is_empty() { "Release 订阅请求失败".into() } else { err });
    }
    let feed = String::from_utf8_lossy(&output.stdout);
    let version = version.trim().trim_start_matches(|c: char| c == 'v' || c == 'V');
    let marker = format!("/releases/tag/v{version}");
    let entries: Vec<&str> = feed.split("<entry>").skip(1).collect();
    let entry = entries
        .iter()
        .copied()
        .find(|entry| entry.contains(&marker))
        .or_else(|| entries.first().copied())
        .ok_or_else(|| "Release 订阅中没有条目".to_string())?;
    let content_start = entry
        .find("<content")
        .ok_or_else(|| "Release 订阅缺少更新说明".to_string())?;
    let content_after_tag = &entry[content_start..];
    let open_end = content_after_tag
        .find('>')
        .ok_or_else(|| "Release 订阅更新说明格式异常".to_string())?;
    let content_body = &content_after_tag[open_end + 1..];
    let content_end = content_body
        .find("</content>")
        .ok_or_else(|| "Release 订阅更新说明不完整".to_string())?;
    let notes = html_to_note_text(&content_body[..content_end]);
    if notes.trim().is_empty() {
        return Err("Release 订阅更新说明为空".into());
    }
    Ok(notes)
}

#[tauri::command(async)]
fn check_update() -> Result<UpdateInfo, String> {
    // 两种方式同时检查：优先解析 releases/latest 的跳转地址（不受 API 匿名限流影响），
    // 失败时回退到 REST API；两者任一成功即可获取最新版本，API 成功时还会补充更新说明和文件大小。
    let redirect_result = latest_release_tag_from_redirect();
    let api_result = fetch_api_release();
    let api_tag = api_result
        .as_ref()
        .ok()
        .and_then(|v| v.get("tag_name"))
        .and_then(|v| v.as_str())
        .unwrap_or("")
        .trim()
        .trim_start_matches(|c: char| c == 'v' || c == 'V')
        .to_string();
    let latest_version = match redirect_result {
        Ok(tag) => tag,
        Err(redirect_err) => {
            if !api_tag.is_empty() {
                api_tag.clone()
            } else {
                let api_err = api_result
                    .as_ref()
                    .err()
                    .cloned()
                    .unwrap_or_else(|| "API 未返回最新版本号".into());
                return Err(format!("检查更新失败：{redirect_err}；{api_err}"));
            }
        }
    };
    let current_version = env!("CARGO_PKG_VERSION").to_string();
    let has_update = version_tuple(&latest_version) > version_tuple(&current_version);
    let mut download_url = format!(
        "https://github.com/hexiosr/AnimalsFish/releases/download/v{latest_version}/AnimalsFish-win64.exe"
    );
    let mut download_size: u64 = 0;
    let mut notes = String::new();
    let mut html_url = format!("https://github.com/hexiosr/AnimalsFish/releases/tag/v{latest_version}");

    if let Ok(value) = &api_result {
        if !api_tag.is_empty() && api_tag == latest_version {
            if let Some(assets) = value.get("assets").and_then(|v| v.as_array()) {
                let mut found_url = String::new();
                let mut found_size: u64 = 0;
                for asset in assets {
                    let name = asset.get("name").and_then(|v| v.as_str()).unwrap_or("");
                    if !name.to_ascii_lowercase().ends_with(".exe") {
                        continue;
                    }
                    let url = asset
                        .get("browser_download_url")
                        .and_then(|v| v.as_str())
                        .unwrap_or("");
                    if url.is_empty() {
                        continue;
                    }
                    let asset_size = asset.get("size").and_then(|v| v.as_u64()).unwrap_or(0);
                    if found_url.is_empty() {
                        found_url = url.to_string();
                        found_size = asset_size;
                    }
                    if name.to_ascii_lowercase().contains("win64") {
                        found_url = url.to_string();
                        found_size = asset_size;
                        break;
                    }
                }
                if !found_url.is_empty() {
                    download_url = found_url;
                    download_size = found_size;
                }
            }
            notes = value
                .get("body")
                .and_then(|v| v.as_str())
                .unwrap_or("")
                .trim()
                .chars()
                .take(1200)
                .collect::<String>();
            if let Some(url) = value.get("html_url").and_then(|v| v.as_str()) {
                if !url.is_empty() {
                    html_url = url.to_string();
                }
            }
        }
    }
    if notes.is_empty() {
        if let Ok(atom_notes) = fetch_atom_release_notes(&latest_version) {
            notes = atom_notes;
        }
    }
    if notes.chars().count() > 1200 {
        notes = notes.chars().take(1200).collect();
    }
    Ok(UpdateInfo {
        current_version,
        latest_version,
        has_update,
        notes,
        html_url,
        download_url,
        size: download_size,
    })
}

#[tauri::command(async)]
fn install_update(
    app: AppHandle,
    state: State<'_, Arc<AppCore>>,
    version: String,
    url: String,
    size: Option<u64>,
) -> Result<(), String> {
    if !url.starts_with("https://github.com/hexiosr/AnimalsFish/releases/download/") {
        return Err("更新下载地址无效".into());
    }
    let current_exe = std::env::current_exe().map_err(|e| format!("无法定位当前程序：{e}"))?;
    let updates_dir = model::data_dir().join("updates");
    std::fs::create_dir_all(&updates_dir).map_err(|e| e.to_string())?;
    let safe_version: String = version
        .chars()
        .filter(|c| c.is_ascii_alphanumeric() || matches!(c, '.' | '-' | '_'))
        .collect();
    if safe_version.is_empty() {
        return Err("更新版本号无效".into());
    }
    let new_exe = updates_dir.join("AnimalsFish-win64.exe");
    let total_size = size.unwrap_or(0);
    state.update_cancel.store(false, Ordering::SeqCst);

    // 大陆网络直连 GitHub Release 可能超时或被重置：先直连，失败后依次尝试备用加速线路。
    let mut download_urls = vec![url.clone()];
    for prefix in [
        "https://ghfast.top/",
        "https://gh-proxy.com/",
        "https://ghproxy.net/",
    ] {
        download_urls.push(format!("{prefix}{url}"));
    }

    let mut last_error = String::new();
    let mut downloaded_ok = false;
    for (idx, candidate) in download_urls.iter().enumerate() {
        if state.update_cancel.load(Ordering::SeqCst) {
            let _ = std::fs::remove_file(&new_exe);
            return Err("已取消下载更新".into());
        }
        let _ = std::fs::remove_file(&new_exe);
        if idx == 0 {
            state.log("开始下载更新...");
        } else {
            state.log(format!("直连下载失败，尝试备用下载线路 {idx}..."));
        }
        let mut curl = Command::new("curl.exe");
        curl.args([
            "-L",
            "--fail",
            "--silent",
            "--show-error",
            "--connect-timeout",
            "15",
            "--max-time",
            "900",
            "--speed-time",
            "25",
            "--speed-limit",
            "1024",
            "--retry",
            "1",
            "--retry-delay",
            "1",
            "-o",
        ])
        .arg(&new_exe)
        .arg(candidate)
        .stdout(Stdio::null())
        .stderr(Stdio::piped());
        if let Some(proxy) = system_proxy() {
            curl.arg("-x").arg(proxy);
        }
        #[cfg(windows)]
        {
            curl.creation_flags(CREATE_NO_WINDOW);
        }
        let mut child = match curl.spawn() {
            Ok(child) => child,
            Err(e) => {
                last_error = format!("无法启动下载：{e}");
                continue;
            }
        };
        let _ = app.emit(
            "update-progress",
            serde_json::json!({ "version": safe_version.clone(), "downloaded": 0u64, "total": total_size }),
        );
        let mut last_downloaded = 0u64;
        let mut last_emit = Instant::now();
        let mut wait_failed = false;
        let status = loop {
            if state.update_cancel.load(Ordering::SeqCst) {
                let _ = child.kill();
                let _ = child.wait();
                let _ = std::fs::remove_file(&new_exe);
                return Err("已取消下载更新".into());
            }
            match child.try_wait() {
                Ok(Some(status)) => break Some(status),
                Ok(None) => {
                    let downloaded = std::fs::metadata(&new_exe).map(|m| m.len()).unwrap_or(0);
                    if downloaded != last_downloaded || last_emit.elapsed() >= Duration::from_millis(250) {
                        let _ = app.emit(
                            "update-progress",
                            serde_json::json!({
                                "version": safe_version.clone(),
                                "downloaded": downloaded,
                                "total": total_size,
                            }),
                        );
                        last_downloaded = downloaded;
                        last_emit = Instant::now();
                    }
                    std::thread::sleep(Duration::from_millis(100));
                }
                Err(e) => {
                    last_error = format!("等待下载完成失败：{e}");
                    wait_failed = true;
                    break None;
                }
            }
        };
        if wait_failed {
            let _ = child.kill();
            continue;
        }
        let Some(status) = status else { continue };
        if !status.success() {
            let mut err = String::new();
            if let Some(mut stderr) = child.stderr.take() {
                let _ = stderr.read_to_string(&mut err);
            }
            let err = err.trim();
            if !err.is_empty() {
                last_error = err.to_string();
            } else if last_error.is_empty() {
                last_error = "下载更新失败".into();
            }
            continue;
        }
        let downloaded = std::fs::metadata(&new_exe).map(|m| m.len()).unwrap_or(0);
        if downloaded < 1_000_000 {
            let _ = std::fs::remove_file(&new_exe);
            last_error = "下载到的更新文件无效".into();
            continue;
        }
        downloaded_ok = true;
        break;
    }
    if !downloaded_ok {
        return Err(if last_error.is_empty() {
            "下载更新失败，请检查网络后重试".into()
        } else {
            format!("下载更新失败（已尝试备用线路）：{last_error}")
        });
    }
    if state.update_cancel.load(Ordering::SeqCst) {
        let _ = std::fs::remove_file(&new_exe);
        return Err("已取消下载更新".into());
    }
    let downloaded = std::fs::metadata(&new_exe).map(|m| m.len()).unwrap_or(0);
    let _ = app.emit(
        "update-progress",
        serde_json::json!({
            "version": safe_version.clone(),
            "downloaded": downloaded,
            "total": total_size.max(downloaded),
        }),
    );
    let size = std::fs::metadata(&new_exe).map(|m| m.len()).unwrap_or(0);
    if size < 1_000_000 {
        let _ = std::fs::remove_file(&new_exe);
        return Err("下载到的更新文件无效".into());
    }
    let script_path = updates_dir.join("apply_update.ps1");
    let script = r#"param([int]$WaitPid, [string]$NewFile, [string]$Target)
for ($i = 0; $i -lt 240; $i++) {
  if (-not (Get-Process -Id $WaitPid -ErrorAction SilentlyContinue)) { break }
  Start-Sleep -Milliseconds 250
}
Start-Sleep -Milliseconds 500
for ($i = 0; $i -lt 20; $i++) {
  try {
    Copy-Item -LiteralPath $NewFile -Destination $Target -Force -ErrorAction Stop
    Start-Process -FilePath $Target
    exit 0
  } catch { Start-Sleep -Milliseconds 500 }
}
exit 1
"#;
    std::fs::write(&script_path, script).map_err(|e| format!("写入更新脚本失败：{e}"))?;
    let pid = std::process::id().to_string();
    let mut ps = Command::new("powershell.exe");
    ps.args(["-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File"])
        .arg(&script_path)
        .arg(&pid)
        .arg(&new_exe)
        .arg(&current_exe);
    #[cfg(windows)]
    {
        ps.creation_flags(CREATE_NO_WINDOW);
    }
    ps.spawn().map_err(|e| format!("启动更新脚本失败：{e}"))?;
    state.log("更新已下载，正在重启并应用更新...");
    let app_handle = app.clone();
    std::thread::spawn(move || {
        std::thread::sleep(std::time::Duration::from_millis(700));
        app_handle.exit(0);
    });
    Ok(())
}

fn pick_codex_backup_path(save: bool, default_name: &str) -> Result<String, String> {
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
fn export_codex_backup(state: State<'_, Arc<AppCore>>) -> Result<String, String> {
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
fn clear_codex(state: State<'_, Arc<AppCore>>) -> CatchHistoryView {
    let view = state.clear_codex();
    state.log("已清除图鉴点亮状态与图鉴最大重量（保留每日钓获记录）");
    view
}

#[tauri::command]
fn clear_day_catches(state: State<'_, Arc<AppCore>>, date: String) -> CatchHistoryView {
    let view = state.clear_day_catches(&date);
    state.log(format!("已清除 {date} 的钓获记录（图鉴保持不变）"));
    view
}

#[tauri::command]
fn clear_catch_history(state: State<'_, Arc<AppCore>>) -> CatchHistoryView {
    let view = state.clear_history_catches();
    state.log("已清除全部日期的钓获记录（图鉴保持不变）");
    view
}

#[tauri::command]
fn import_codex_backup(state: State<'_, Arc<AppCore>>) -> Result<CatchHistoryView, String> {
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
fn cancel_update_download(state: State<'_, Arc<AppCore>>) {
    state.update_cancel.store(true, Ordering::SeqCst);
}

#[tauri::command]
fn set_auto_update(state: State<'_, Arc<AppCore>>, value: bool) -> Result<ConfigData, String> {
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
fn clear_logs(app: AppHandle, state: State<'_, Arc<AppCore>>) {
    if let Ok(mut logs) = state.logs.lock() {
        logs.clear();
    }
    let _ = app.emit("logs-cleared", ());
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
    let dir = model::catches_dir();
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

#[tauri::command]
async fn open_log_window(app: AppHandle) -> Result<(), String> {
    if let Some(log_win) = app.get_webview_window("log") {
        let _ = log_win.unminimize();
        let _ = log_win.show();
        let _ = log_win.set_focus();
    } else {
        let log_win = WebviewWindowBuilder::new(&app, "log", WebviewUrl::App("log.html".into()))
            .title("AnimalsFish 运行日志")
            .inner_size(620.0, 500.0)
            .min_inner_size(380.0, 280.0)
            .resizable(true)
            .maximizable(false)
            .decorations(false)
            .transparent(false)
            .shadow(true)
            .center()
            .build()
            .map_err(|e| format!("打开日志窗口失败：{e}"))?;
        let _ = log_win.set_focus();
    }
    if let Some(main) = app.get_webview_window("main") {
        main.minimize().map_err(|e| e.to_string())?;
    }
    Ok(())
}

#[tauri::command]
fn set_log_window_pinned(window: WebviewWindow, value: bool) -> Result<bool, String> {
    window.set_always_on_top(value).map_err(|e| e.to_string())?;
    Ok(value)
}

#[tauri::command]
fn close_log_window(window: WebviewWindow) -> Result<(), String> {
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
                core.log("未找到游戏窗口，请先打开游戏窗口再启动自动化。");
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
                match window.label() {
                    "main" => {
                        if let Some(core) = window.try_state::<Arc<AppCore>>() {
                            core.shutdown();
                        }
                        if let Some(log_win) = window.app_handle().get_webview_window("log") {
                            let _ = log_win.close();
                        }
                    }
                    "log" => {
                        let exiting = window
                            .try_state::<Arc<AppCore>>()
                            .map(|core| core.exiting.load(Ordering::SeqCst))
                            .unwrap_or(false);
                        if !exiting {
                            if let Some(main) = window.app_handle().get_webview_window("main") {
                                let _ = main.show();
                                let _ = main.unminimize();
                                let _ = main.set_focus();
                            }
                        }
                    }
                    _ => {}
                }
            }
        })
        .invoke_handler(tauri::generate_handler![
            get_bootstrap,
            get_catch_history,
            get_codex_view,
            get_codex_filter_options,
            get_codex_fish_detail,
            toggle_fish_quality,
            toggle_all_fish_qualities,
            set_fish_qualities,
            set_fish_max_weight,
            check_update,
            install_update,
            export_codex_backup,
            import_codex_backup,
            clear_codex,
            clear_day_catches,
            clear_catch_history,
            save_preset,
            reset_preset_defaults,
            switch_preset,
            add_preset,
            rename_preset,
            delete_preset,
            save_global_settings,
            set_auto_update,
            cancel_update_download,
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
            window_close,
            open_log_window,
            set_log_window_pinned,
            close_log_window
        ])
        .run(tauri::generate_context!())
        .expect("error while running AnimalsFish");
}