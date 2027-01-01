use crate::core::AppCore;
use crate::window::save_main_window_size;
use std::sync::atomic::Ordering;
use std::sync::Arc;
use tauri::{AppHandle, Manager, State, WebviewUrl, WebviewWindow, WebviewWindowBuilder};

#[tauri::command]
pub fn window_start_drag(window: WebviewWindow) -> Result<(), String> {
    window.start_dragging().map_err(|e| e.to_string())
}

#[tauri::command]
pub fn window_minimize(window: WebviewWindow) -> Result<(), String> {
    window.minimize().map_err(|e| e.to_string())
}

#[tauri::command]
pub fn window_toggle_maximize(window: WebviewWindow) -> Result<bool, String> {
    let maximized = window.is_maximized().unwrap_or(false);
    if maximized {
        window.unmaximize().map_err(|e| e.to_string())?;
    } else {
        window.maximize().map_err(|e| e.to_string())?;
    }
    Ok(!maximized)
}

#[tauri::command]
pub fn window_is_maximized(window: WebviewWindow) -> Result<bool, String> {
    window.is_maximized().map_err(|e| e.to_string())
}

#[tauri::command]
pub fn window_close(state: State<'_, Arc<AppCore>>, window: WebviewWindow) -> Result<(), String> {
    let hide_to_tray = state
        .config
        .lock()
        .map(|cfg| cfg.global_settings.close_minimize)
        .unwrap_or(false);
    if hide_to_tray {
        save_main_window_size();
        return window.hide().map_err(|e| e.to_string());
    }
    state.shutdown();
    window.close().map_err(|e| e.to_string())
}

#[tauri::command]
pub async fn open_log_window(
    state: State<'_, Arc<AppCore>>,
    app: AppHandle,
    elapsed_ms: Option<u64>,
) -> Result<(), String> {
    state
        .log_elapsed_ms
        .store(elapsed_ms.unwrap_or(0), Ordering::SeqCst);
    if let Some(log_win) = app.get_webview_window("log") {
        let _ = log_win.unminimize();
        let _ = log_win.show();
        let _ = log_win.set_focus();
    } else {
        WebviewWindowBuilder::new(&app, "log", WebviewUrl::App("log.html".into()))
            .title("AnimalsFish 运行日志")
            .inner_size(620.0, 500.0)
            .min_inner_size(380.0, 280.0)
            .resizable(true)
            .maximizable(false)
            .decorations(false)
            .transparent(false)
            .visible(false)
            .shadow(true)
            .center()
            .build()
            .map_err(|e| format!("打开日志窗口失败：{e}"))?;
    }
    // 日志窗口和主窗口互斥：打开日志窗口后隐藏主窗口，关闭日志窗口时再显示主窗口。
    if let Some(main) = app.get_webview_window("main") {
        main.hide().map_err(|e| e.to_string())?;
    }
    Ok(())
}

#[tauri::command]
pub fn set_log_window_pinned(window: WebviewWindow, value: bool) -> Result<bool, String> {
    window.set_always_on_top(value).map_err(|e| e.to_string())?;
    Ok(value)
}

#[tauri::command]
pub fn close_log_window(window: WebviewWindow) -> Result<(), String> {
    window.close().map_err(|e| e.to_string())
}

#[tauri::command]
pub fn show_log_window(window: WebviewWindow) -> Result<(), String> {
    window.show().map_err(|e| e.to_string())?;
    let _ = window.set_focus();
    Ok(())
}

#[tauri::command]
pub fn show_main_window(window: WebviewWindow) -> Result<(), String> {
    window.show().map_err(|e| e.to_string())?;
    let _ = window.set_focus();
    Ok(())
}

pub(crate) fn show_main_window_inner(app: &AppHandle) {
    if let Some(main) = app.get_webview_window("main") {
        let _ = main.show();
        let _ = main.unminimize();
        let _ = main.set_focus();
    }
}
