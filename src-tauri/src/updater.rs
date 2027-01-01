use crate::core::AppCore;
use crate::model;
use serde::Serialize;
use std::io::Read;
use std::process::{Command, Stdio};
use std::sync::atomic::Ordering;
use std::sync::Arc;
use std::time::{Duration, Instant};
use tauri::{AppHandle, Emitter, State};

#[cfg(windows)]
use std::os::windows::process::CommandExt;
#[cfg(windows)]
const CREATE_NO_WINDOW: u32 = 0x08000000;

#[derive(Serialize)]
pub struct UpdateInfo {
    current_version: String,
    latest_version: String,
    has_update: bool,
    notes: String,
    html_url: String,
    download_url: String,
    size: u64,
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

pub(crate) async fn check_update_inner() -> Result<UpdateInfo, String> {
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
                .to_string();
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

pub(crate) async fn install_update_inner(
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
    // 文件大小在下载循环里已经校验过（>= 1 MB），这里只把进度条推到 100%。
    let downloaded = std::fs::metadata(&new_exe).map(|m| m.len()).unwrap_or(0);
    let _ = app.emit(
        "update-progress",
        serde_json::json!({
            "version": safe_version.clone(),
            "downloaded": downloaded,
            "total": total_size.max(downloaded),
        }),
    );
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
