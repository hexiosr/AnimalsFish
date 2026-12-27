// Prevents additional console window on Windows in release, DO NOT REMOVE!!
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

#[cfg(windows)]
fn preload_directml() {
    use std::os::windows::ffi::OsStrExt;
    use windows::core::PCWSTR;
    use windows::Win32::System::LibraryLoader::LoadLibraryW;

    let Ok(exe) = std::env::current_exe() else { return };
    let Some(dir) = exe.parent() else { return };
    // Prefer the bundled copy, then fall back to a DLL placed next to the exe (dev build).
    for rel in ["resources\\DirectML.dll", "DirectML.dll"] {
        let path = dir.join(rel);
        if !path.exists() {
            continue;
        }
        let wide: Vec<u16> = path.as_os_str().encode_wide().chain(Some(0)).collect();
        if unsafe { LoadLibraryW(PCWSTR(wide.as_ptr())) }.is_ok() {
            return;
        }
    }
}

fn main() {
    #[cfg(windows)]
    preload_directml();
    animalsfish_lib::run()
}