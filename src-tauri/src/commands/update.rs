use crate::core::AppCore;
use crate::updater::{self, UpdateInfo};
use std::sync::atomic::Ordering;
use std::sync::Arc;
use tauri::{AppHandle, State};

#[tauri::command(async)]
pub async fn check_update() -> Result<UpdateInfo, String> {
    updater::check_update_inner().await
}

#[tauri::command(async)]
pub async fn install_update(
    app: AppHandle,
    state: State<'_, Arc<AppCore>>,
    version: String,
    url: String,
    size: Option<u64>,
) -> Result<(), String> {
    updater::install_update_inner(app, state, version, url, size).await
}

#[tauri::command]
pub fn cancel_update_download(state: State<'_, Arc<AppCore>>) {
    state.update_cancel.store(true, Ordering::SeqCst);
}
