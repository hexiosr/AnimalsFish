mod catches;
mod config;
mod fish;
mod time;

pub use catches::{CatchHistory, CatchHistoryView};
pub use config::{
    ConfigData, FishCatalogEntry, GlobalSettings, Preset,
};
pub use fish::{normalize_quality, QUALITY_ORDER};
pub use time::{local_date_key, local_datetime_string};

use std::fs;
use std::path::PathBuf;

pub const SMART_NAME: &str = "智能钓鱼";
pub const DEFAULT_DISPLAY_NAMES: [&str; 2] = ["智能钓鱼", "预设参数"];
pub const DEFAULT_TEMPLATE_ORDER: [&str; 2] = ["智能钓鱼", "路亚轻竿"];

pub fn data_dir() -> PathBuf {
    let base = std::env::var("APPDATA")
        .map(PathBuf::from)
        .unwrap_or_else(|_| std::env::current_dir().unwrap_or_else(|_| PathBuf::from(".")));
    let dir = base.join("AnimalsFishRust");
    let _ = fs::create_dir_all(&dir);
    dir
}

pub fn config_path() -> PathBuf {
    data_dir().join("config.json")
}

pub fn catches_dir() -> PathBuf {
    let dir = data_dir().join("catches");
    let _ = fs::create_dir_all(&dir);
    dir
}

pub fn all_fish_path() -> PathBuf {
    catches_dir().join("all_fish.json")
}

pub fn year_catches_path(year: &str) -> PathBuf {
    catches_dir().join(format!("daily_catches_{year}.json"))
}

pub(super) fn year_key_for_date(date: &str) -> String {
    let trimmed = date.trim();
    if trimmed.len() >= 4 && trimmed.as_bytes()[..4].iter().all(|b| b.is_ascii_digit()) {
        trimmed[..4].to_string()
    } else {
        "unknown".to_string()
    }
}
