// Prevents additional console window on Windows in release, DO NOT REMOVE!!
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

#[cfg(windows)]
fn preload_directml() {
    use std::os::windows::ffi::OsStrExt;
    use windows::core::PCWSTR;
    use windows::Win32::System::LibraryLoader::LoadLibraryW;

    let Ok(exe) = std::env::current_exe() else { return };
    let Some(dir) = exe.parent() else { return };
    // Prefer bundled resources, then a DLL placed next to the exe, then the
    // single-file runtime copy extracted into app data.
    let external = [dir.join("resources\\DirectML.dll"), dir.join("DirectML.dll")];
    let mut found_external = false;
    for path in external {
        if !path.exists() {
            continue;
        }
        found_external = true;
        let wide: Vec<u16> = path.as_os_str().encode_wide().chain(Some(0)).collect();
        if unsafe { LoadLibraryW(PCWSTR(wide.as_ptr())) }.is_ok() {
            return;
        }
    }
    if found_external {
        return;
    }
    let extracted = animalsfish_lib::embedded::prepare_runtime_resources().join("DirectML.dll");
    if extracted.exists() {
        let wide: Vec<u16> = extracted.as_os_str().encode_wide().chain(Some(0)).collect();
        let _ = unsafe { LoadLibraryW(PCWSTR(wide.as_ptr())) };
    }
}

fn focus_existing_window_once() -> bool {
    use windows::core::PCWSTR;
    use windows::Win32::UI::WindowsAndMessaging::{
        BringWindowToTop, FindWindowW, SetForegroundWindow, ShowWindow, SW_RESTORE,
    };

    let title: Vec<u16> = "AnimalsFish".encode_utf16().chain(Some(0)).collect();
    let Ok(hwnd) = (unsafe { FindWindowW(None, PCWSTR(title.as_ptr())) }) else {
        return false;
    };
    if hwnd.0.is_null() {
        return false;
    }
    unsafe {
        let _ = ShowWindow(hwnd, SW_RESTORE);
        let _ = BringWindowToTop(hwnd);
        let _ = SetForegroundWindow(hwnd);
    }
    true
}

#[cfg(windows)]
fn focus_existing_window() {
    // 启动中的实例可能还没创建窗口，短暂等待后重试。
    for _ in 0..40 {
        if focus_existing_window_once() {
            return;
        }
        std::thread::sleep(std::time::Duration::from_millis(50));
    }
}

#[cfg(windows)]
fn ensure_single_instance() -> bool {
    use windows::core::PCWSTR;
    use windows::Win32::Foundation::{CloseHandle, GetLastError, ERROR_ALREADY_EXISTS};
    use windows::Win32::System::Threading::CreateMutexW;

    // 兼容尚未使用命名互斥量的旧版本实例。
    if focus_existing_window_once() {
        return false;
    }
    let name: Vec<u16> = "Local\\AnimalsFish_SingleInstance"
        .encode_utf16()
        .chain(Some(0))
        .collect();
    match unsafe { CreateMutexW(None, false, PCWSTR(name.as_ptr())) } {
        Ok(handle) => {
            let already_running = unsafe { GetLastError() } == ERROR_ALREADY_EXISTS;
            if already_running {
                unsafe {
                    let _ = CloseHandle(handle);
                }
                focus_existing_window();
                false
            } else {
                // 互斥量句柄需随进程存活；进程退出时由系统自动释放。
                std::mem::forget(handle);
                true
            }
        }
        Err(_) => true,
    }
}

fn main() {
    #[cfg(windows)]
    if !ensure_single_instance() {
        return;
    }
    #[cfg(windows)]
    preload_directml();
    animalsfish_lib::run()
}