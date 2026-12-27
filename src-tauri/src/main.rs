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

fn main() {
    #[cfg(windows)]
    preload_directml();
    animalsfish_lib::run()
}