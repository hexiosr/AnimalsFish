use crate::commands::*;
use crate::core::AppCore;
use crate::window::{apply_main_window_aspect, restore_main_window_size, save_main_window_size};
#[cfg(windows)]
use crate::window::install_main_aspect_hook;
use std::sync::atomic::Ordering;
use std::sync::Arc;
use tauri::tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent};
use tauri::Manager;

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
            // apply saved always-on-top and start hooks / background threads
            if let Some(win) = app.get_webview_window("main") {
                let top = core.config.lock().unwrap().global_settings.always_on_top;
                let _ = win.set_always_on_top(top);
                restore_main_window_size(&win);
                #[cfg(windows)]
                install_main_aspect_hook(&win);
            }
            // 系统托盘：隐藏后从右下角托盘恢复，右键可退出
            {
                use tauri::menu::{Menu, MenuItem};
                let show_item = MenuItem::with_id(
                    app,
                    "tray_show",
                    "显示主窗口",
                    true,
                    None::<&str>,
                )?;
                let quit_item =
                    MenuItem::with_id(app, "tray_quit", "退出", true, None::<&str>)?;
                let tray_menu = Menu::with_items(app, &[&show_item, &quit_item])?;
                let mut tray_builder = TrayIconBuilder::with_id("main-tray")
                    .menu(&tray_menu)
                    .show_menu_on_left_click(false)
                    .tooltip("AnimalsFish")
                    .on_menu_event(|app, event| match event.id.as_ref() {
                        "tray_show" => show_main_window_inner(app),
                        "tray_quit" => {
                            save_main_window_size();
                            if let Some(core) = app.try_state::<Arc<AppCore>>() {
                                core.shutdown();
                            }
                            if let Some(log_win) = app.get_webview_window("log") {
                                let _ = log_win.close();
                            }
                            app.exit(0);
                        }
                        _ => {}
                    })
                    .on_tray_icon_event(|tray, event| {
                        let should_show = matches!(
                            event,
                            TrayIconEvent::Click {
                                button: MouseButton::Left,
                                button_state: MouseButtonState::Up,
                                ..
                            } | TrayIconEvent::DoubleClick { .. }
                        );
                        if should_show {
                            show_main_window_inner(tray.app_handle());
                        }
                    });
                if let Some(icon) = app.default_window_icon().cloned() {
                    tray_builder = tray_builder.icon(icon);
                }
                let _tray = tray_builder.build(app)?;
            }
            core.start_background();
            Ok(())
        })
        .on_window_event(|window, event| {
            if window.label() == "main" {
                if let tauri::WindowEvent::Resized(size) = event {
                    apply_main_window_aspect(window, size);
                    return;
                }
            }
            if let tauri::WindowEvent::CloseRequested { api, .. } = event {
                match window.label() {
                    "main" => {
                        save_main_window_size();
                        if let Some(core) = window.try_state::<Arc<AppCore>>() {
                            let hide_to_tray = !core.exiting.load(Ordering::SeqCst)
                                && core
                                    .config
                                    .lock()
                                    .map(|cfg| cfg.global_settings.close_minimize)
                                    .unwrap_or(false);
                            if hide_to_tray {
                                api.prevent_close();
                                let _ = window.hide();
                                return;
                            }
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
            set_gamepad_capture,
            clear_logs,
            export_logs_and_open,
            open_github,
            open_data_folder,
            window_start_drag,
            window_minimize,
            window_toggle_maximize,
            window_is_maximized,
            window_close,
            open_log_window,
            set_log_window_pinned,
            close_log_window,
            show_log_window,
            show_main_window
        ])
        .run(tauri::generate_context!())
        .expect("error while running AnimalsFish");
}