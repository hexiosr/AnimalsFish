use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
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

fn year_key_for_date(date: &str) -> String {
    let trimmed = date.trim();
    if trimmed.len() >= 4 && trimmed.as_bytes()[..4].iter().all(|b| b.is_ascii_digit()) {
        trimmed[..4].to_string()
    } else {
        "unknown".to_string()
    }
}

/// Local date key (UTC+8) in YYYY-MM-DD form, used to reset daily catches.
pub fn local_date_key() -> String {
    use std::time::{SystemTime, UNIX_EPOCH};
    let secs = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0);
    let local = secs + 8 * 3600;
    let days = (local / 86400) as i64;
    let z = days + 719468;
    let era = if z >= 0 { z } else { z - 146096 } / 146097;
    let doe = (z - era * 146097) as u64;
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    let y = yoe as i64 + era * 400;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let d = doy - (153 * mp + 2) / 5 + 1;
    let m = if mp < 10 { mp + 3 } else { mp - 9 };
    let y = y + if m <= 2 { 1 } else { 0 };
    format!("{y:04}-{m:02}-{d:02}")
}

/// Local date-time (UTC+8) in `YYYY-MM-DD HH:MM:SS` form, used for log lines.
pub fn local_datetime_string() -> String {
    use std::time::{SystemTime, UNIX_EPOCH};
    let secs = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0);
    let local = secs + 8 * 3600;
    let days = (local / 86400) as i64;
    let rem = local % 86400;
    let (h, mi, s) = (rem / 3600, (rem % 3600) / 60, rem % 60);
    let z = days + 719468;
    let era = if z >= 0 { z } else { z - 146096 } / 146097;
    let doe = (z - era * 146097) as u64;
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    let y = yoe as i64 + era * 400;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let d = doy - (153 * mp + 2) / 5 + 1;
    let m = if mp < 10 { mp + 3 } else { mp - 9 };
    let y = y + if m <= 2 { 1 } else { 0 };
    format!("{y:04}-{m:02}-{d:02} {h:02}:{mi:02}:{s:02}")
}

pub fn local_time_string() -> String {
    let full = local_datetime_string();
    full.get(11..).unwrap_or("").to_string()
}

fn split_datetime_string(value: &str) -> Option<(String, String)> {
    let (date, time) = value.trim().split_once(' ')?;
    if date.len() >= 4 && time.contains(':') {
        Some((date.to_string(), time.to_string()))
    } else {
        None
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, Default)]
pub struct CatchEvent {
    /// 钓上这条鱼时的本地时间（HH:MM:SS）
    #[serde(default)]
    pub time: String,
    #[serde(default)]
    pub fish: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub quality: Option<String>,
    #[serde(default)]
    pub weight: f64,
}

#[derive(Clone, Debug, Serialize, Deserialize, Default)]
pub struct CatchDay {
    #[serde(default)]
    pub counts: BTreeMap<String, u32>,
    #[serde(default)]
    pub qualities: BTreeMap<String, BTreeMap<String, u32>>,
    /// 当天每条鱼的最大重量（kg）
    #[serde(default)]
    pub max_weights: BTreeMap<String, f64>,
    /// 当天每条鱼按品质区分的最大重量（kg）：鱼名 -> 品质 -> 重量
    #[serde(default)]
    pub quality_max_weights: BTreeMap<String, BTreeMap<String, f64>>,
    /// 当天每次钓获的时间顺序记录（旧数据可能为空）
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub catches: Vec<CatchEvent>,
}

#[derive(Clone, Debug, Serialize, Deserialize, Default)]
pub struct CatchHistory {
    #[serde(default)]
    pub days: BTreeMap<String, CatchDay>,
    /// 每条鱼历史最大重量（kg）
    #[serde(default)]
    pub max_weights: BTreeMap<String, f64>,
    /// 图鉴中每条鱼已点亮/已收录的品质（显式保存，与每日钓获记录相互独立；
    /// 空数组表示该项被手动取消点亮）
    #[serde(default)]
    pub selected_qualities: BTreeMap<String, Vec<String>>,
}

#[derive(Clone, Debug, Serialize, Default)]
pub struct CatchHistoryView {
    pub today: String,
    pub days: BTreeMap<String, CatchDay>,
    pub max_weights: BTreeMap<String, f64>,
    pub selected_qualities: BTreeMap<String, Vec<String>>,
}

pub const QUALITY_ORDER: [&str; 5] = ["标准", "非凡", "稀有", "史诗", "传奇"];

fn sort_quality_list(list: &mut Vec<String>) {
    list.retain(|q| QUALITY_ORDER.contains(&q.as_str()));
    list.sort_by_key(|q| QUALITY_ORDER.iter().position(|x| x == q).unwrap_or(99));
    list.dedup();
}

pub fn normalize_quality(raw: &str) -> Option<&'static str> {
    match raw.trim() {
        "标准" | "標準" => Some("标准"),
        "非凡" => Some("非凡"),
        "稀有" | "稀少" => Some("稀有"),
        "史诗" | "史詩" => Some("史诗"),
        "传奇" | "傳奇" | "传说" | "傳說" => Some("传奇"),
        _ => None,
    }
}

impl CatchHistory {
    pub fn load() -> Self {
        let mut history = Self::default();
        // 全部鱼类图鉴数据单独存 all_fish.json
        if let Ok(text) = fs::read_to_string(all_fish_path()) {
            if let Ok(value) = serde_json::from_str::<serde_json::Value>(&text) {
                if let Some(mw) = value.get("max_weights") {
                    if let Ok(map) = serde_json::from_value::<BTreeMap<String, f64>>(mw.clone()) {
                        history.max_weights = map;
                    }
                }
                if let Some(sq) = value.get("selected_qualities") {
                    if let Ok(map) = serde_json::from_value::<BTreeMap<String, Vec<String>>>(sq.clone()) {
                        history.selected_qualities = map;
                    }
                }
            }
        }
        // 每日钓鱼记录按年分文件 daily_catches_YYYY.json
        if let Ok(entries) = fs::read_dir(catches_dir()) {
            for entry in entries.flatten() {
                let name = entry.file_name().to_string_lossy().to_string();
                let Some(year) = name
                    .strip_prefix("daily_catches_")
                    .and_then(|s| s.strip_suffix(".json"))
                else {
                    continue;
                };
                if year.len() != 4 || !year.chars().all(|c| c.is_ascii_digit()) {
                    continue;
                }
                let Ok(text) = fs::read_to_string(entry.path()) else { continue };
                let Ok(value) = serde_json::from_str::<serde_json::Value>(&text) else { continue };
                let Some(days) = value.get("days").and_then(|v| v.as_object()) else { continue };
                for (date, day_value) in days {
                    if let Ok(day) = serde_json::from_value::<CatchDay>(day_value.clone()) {
                        if !day.counts.is_empty() || !day.qualities.is_empty() {
                            history.days.insert(date.clone(), day);
                        }
                    }
                }
            }
        }
        history.normalized()
    }

    pub fn normalized(mut self) -> Self {
        for day in self.days.values_mut() {
            for event in &mut day.catches {
                let fish = event.fish.trim().to_string();
                event.fish = fish;
                if event.fish.is_empty() {
                    continue;
                }
                event.time = event.time.trim().to_string();
                let quality = event
                    .quality
                    .as_deref()
                    .and_then(normalize_quality)
                    .map(|q| q.to_string());
                event.quality = quality;
                if event.weight.is_finite() && event.weight > 0.0 {
                    event.weight = (event.weight * 100.0).round() / 100.0;
                } else {
                    event.weight = 0.0;
                }
            }
            day.catches.retain(|event| !event.fish.is_empty());
            for qmap in day.qualities.values_mut() {
                *qmap = qmap
                    .iter()
                    .filter_map(|(q, n)| normalize_quality(q).map(|nq| (nq.to_string(), *n)))
                    .fold(BTreeMap::new(), |mut acc, (q, n)| {
                        *acc.entry(q).or_insert(0) += n;
                        acc
                    });
            }
            // 规范化按品质记录的最大重量，并把旧数据中只有单一品质的当日最大重量迁移过来。
            let mut normalized_qmax: BTreeMap<String, BTreeMap<String, f64>> = BTreeMap::new();
            for (fish, qmap) in std::mem::take(&mut day.quality_max_weights) {
                let mut target = BTreeMap::new();
                for (q, w) in qmap {
                    if let Some(nq) = normalize_quality(&q) {
                        if w.is_finite() && w > 0.0 {
                            let rounded = (w * 100.0).round() / 100.0;
                            let entry = target.entry(nq.to_string()).or_insert(0.0);
                            if rounded > *entry {
                                *entry = rounded;
                            }
                        }
                    }
                }
                if !target.is_empty() {
                    normalized_qmax.insert(fish, target);
                }
            }
            for (fish, qmap) in &day.qualities {
                if normalized_qmax.contains_key(fish) {
                    continue;
                }
                let only: Vec<&String> = qmap
                    .iter()
                    .filter(|(q, n)| **n > 0 && normalize_quality(q).map(|nq| nq == q.as_str()).unwrap_or(false))
                    .map(|(q, _)| q)
                    .collect();
                if only.len() == 1 {
                    if let Some(w) = day.max_weights.get(fish).copied().filter(|w| w.is_finite() && *w > 0.0) {
                        let mut target = BTreeMap::new();
                        target.insert(only[0].clone(), (w * 100.0).round() / 100.0);
                        normalized_qmax.insert(fish.clone(), target);
                    }
                }
            }
            day.quality_max_weights = normalized_qmax;
        }
        for list in self.selected_qualities.values_mut() {
            sort_quality_list(list);
        }
        // 兼容旧数据：旧版图鉴点亮状态是从每日钓获里推导出来的，
        // 加载时把历史鱼获中的品质迁移为独立的图鉴状态；已存在显式覆盖（包括空数组）的项保持不变。
        let mut day_qualities: BTreeMap<String, Vec<String>> = BTreeMap::new();
        for day in self.days.values() {
            for (name, qmap) in &day.qualities {
                for (q, n) in qmap {
                    if *n > 0 {
                        day_qualities.entry(name.clone()).or_default().push(q.clone());
                    }
                }
            }
        }
        for (name, mut list) in day_qualities {
            sort_quality_list(&mut list);
            self.selected_qualities.entry(name).or_insert(list);
        }
        // 取消图鉴点亮时只清掉图鉴最大重量，每日钓获里的重量属于钓获记录，不做联动删除。
        let cleared: Vec<String> = self
            .selected_qualities
            .iter()
            .filter(|(_, list)| list.is_empty())
            .map(|(name, _)| name.clone())
            .collect();
        self.max_weights
            .retain(|name, v| v.is_finite() && *v > 0.0 && !cleared.contains(name));
        self
    }

    fn year_groups(&self) -> BTreeMap<String, BTreeMap<String, &CatchDay>> {
        let mut years: BTreeMap<String, BTreeMap<String, &CatchDay>> = BTreeMap::new();
        for (date, day) in &self.days {
            years
                .entry(year_key_for_date(date))
                .or_default()
                .insert(date.clone(), day);
        }
        years
    }

    fn all_fish_json_text(&self) -> Result<String, String> {
        serde_json::to_string_pretty(&serde_json::json!({
            "app": "AnimalsFish",
            "format": 2,
            "max_weights": &self.max_weights,
            "selected_qualities": &self.selected_qualities,
        }))
        .map_err(|e| format!("生成全部鱼类数据失败：{e}"))
    }

    fn year_json_text(year: &str, days: &BTreeMap<String, &CatchDay>) -> Result<String, String> {
        serde_json::to_string_pretty(&serde_json::json!({
            "format": 2,
            "year": year,
            "days": days,
        }))
        .map_err(|e| format!("生成 {year} 年每日钓获数据失败：{e}"))
    }

    /// 导出为 zip：直接打包 catches 文件夹里的 all_fish.json + daily_catches_YYYY.json
    pub fn to_backup_zip_bytes(&self) -> Result<Vec<u8>, String> {
        use std::io::{Cursor, Write};
        self.save();
        let dir = catches_dir();
        let mut files: Vec<(String, PathBuf)> = fs::read_dir(&dir)
            .map_err(|e| format!("读取图鉴数据文件夹失败：{e}"))?
            .flatten()
            .filter_map(|entry| {
                if !entry.path().is_file() {
                    return None;
                }
                let name = entry.file_name().to_string_lossy().to_string();
                let is_target = name == "all_fish.json"
                    || (name.starts_with("daily_catches_") && name.ends_with(".json"));
                if is_target {
                    Some((name, entry.path()))
                } else {
                    None
                }
            })
            .collect();
        files.sort_by(|a, b| a.0.cmp(&b.0));
        let mut writer = zip::ZipWriter::new(Cursor::new(Vec::new()));
        let options = zip::write::SimpleFileOptions::default()
            .compression_method(zip::CompressionMethod::Deflated);
        for (name, path) in files {
            let bytes = fs::read(&path).map_err(|e| format!("读取 {name} 失败：{e}"))?;
            writer
                .start_file(name, options)
                .map_err(|e| format!("创建备份压缩包失败：{e}"))?;
            writer
                .write_all(&bytes)
                .map_err(|e| format!("写入备份压缩包失败：{e}"))?;
        }
        let cursor = writer
            .finish()
            .map_err(|e| format!("生成备份压缩包失败：{e}"))?;
        Ok(cursor.into_inner())
    }

    /// 从 zip 恢复：读取 all_fish.json 和所有 daily_catches_YYYY.json
    pub fn from_backup_zip_bytes(bytes: &[u8]) -> Result<Self, String> {
        use std::io::{Cursor, Read};
        let mut archive = zip::ZipArchive::new(Cursor::new(bytes))
            .map_err(|e| format!("备份不是有效的 zip 压缩包：{e}"))?;
        let mut history = Self::default();
        let mut found_any = false;
        for i in 0..archive.len() {
            let mut file = archive
                .by_index(i)
                .map_err(|e| format!("读取压缩包失败：{e}"))?;
            if file.is_dir() {
                continue;
            }
            let name = file.name().to_string();
            let base = name.rsplit('/').next().unwrap_or(&name);
            if base == "all_fish.json" {
                let mut text = String::new();
                file.read_to_string(&mut text)
                    .map_err(|e| format!("读取 all_fish.json 失败：{e}"))?;
                let value: serde_json::Value = serde_json::from_str(&text)
                    .map_err(|e| format!("all_fish.json 不是有效的 JSON：{e}"))?;
                if let Some(mw) = value.get("max_weights") {
                    if let Ok(map) = serde_json::from_value::<BTreeMap<String, f64>>(mw.clone()) {
                        history.max_weights = map;
                    }
                }
                if let Some(sq) = value.get("selected_qualities") {
                    if let Ok(map) = serde_json::from_value::<BTreeMap<String, Vec<String>>>(sq.clone()) {
                        history.selected_qualities = map;
                    }
                }
                found_any = true;
            } else if let Some(year) = base
                .strip_prefix("daily_catches_")
                .and_then(|s| s.strip_suffix(".json"))
            {
                if year.len() != 4 || !year.chars().all(|c| c.is_ascii_digit()) {
                    continue;
                }
                let mut text = String::new();
                file.read_to_string(&mut text)
                    .map_err(|e| format!("读取 {base} 失败：{e}"))?;
                let value: serde_json::Value = serde_json::from_str(&text)
                    .map_err(|e| format!("{base} 不是有效的 JSON：{e}"))?;
                if let Some(days) = value.get("days").and_then(|v| v.as_object()) {
                    for (date, day_value) in days {
                        if let Ok(day) = serde_json::from_value::<CatchDay>(day_value.clone()) {
                            if !day.counts.is_empty() || !day.qualities.is_empty() {
                                history.days.insert(date.clone(), day);
                            }
                        }
                    }
                    found_any = true;
                }
            }
        }
        if !found_any {
            return Err("压缩包中没有找到 all_fish.json 或每日钓获数据".into());
        }
        Ok(history.normalized())
    }

    pub fn save(&self) {
        let dir = catches_dir();
        let _ = fs::create_dir_all(&dir);
        if let Ok(text) = self.all_fish_json_text() {
            let _ = fs::write(all_fish_path(), text);
        }
        let year_groups = self.year_groups();
        for (year, days) in &year_groups {
            if let Ok(text) = Self::year_json_text(year, days) {
                let _ = fs::write(year_catches_path(year), text);
            }
        }
        // 清理已经没有任何日期的旧年份文件
        if let Ok(entries) = fs::read_dir(&dir) {
            for entry in entries.flatten() {
                let name = entry.file_name().to_string_lossy().to_string();
                let Some(year) = name
                    .strip_prefix("daily_catches_")
                    .and_then(|s| s.strip_suffix(".json"))
                else {
                    continue;
                };
                if year.len() == 4 && year.chars().all(|c| c.is_ascii_digit()) && !year_groups.contains_key(year) {
                    let _ = fs::remove_file(entry.path());
                }
            }
        }
    }

    pub fn record(
        &mut self,
        fish_name: &str,
        quality: Option<&str>,
        weight: f64,
        caught_at: Option<&str>,
    ) -> bool {
        let name = fish_name.trim();
        if name.is_empty() {
            return false;
        }
        let fallback = local_datetime_string();
        let stamp = caught_at
            .map(str::trim)
            .filter(|s| !s.is_empty())
            .unwrap_or(&fallback);
        let (today, catch_time) =
            split_datetime_string(stamp).unwrap_or_else(|| (local_date_key(), local_time_string()));
        let normalized_quality = quality.and_then(normalize_quality);
        let rounded_weight = if weight.is_finite() && weight > 0.0 {
            (weight * 100.0).round() / 100.0
        } else {
            0.0
        };
        {
            let day = self.days.entry(today.clone()).or_default();
            *day.counts.entry(name.to_string()).or_insert(0) += 1;
            if let Some(q) = normalized_quality {
                *day.qualities
                    .entry(name.to_string())
                    .or_default()
                    .entry(q.to_string())
                    .or_insert(0) += 1;
            }
            day.catches.push(CatchEvent {
                time: catch_time,
                fish: name.to_string(),
                quality: normalized_quality.map(|q| q.to_string()),
                weight: rounded_weight,
            });
        }
        if weight.is_finite() && weight > 0.0 {
            let rounded = rounded_weight;
            {
                let day = self.days.entry(today).or_default();
                let day_entry = day.max_weights.entry(name.to_string()).or_insert(0.0);
                if rounded > *day_entry {
                    *day_entry = rounded;
                }
                if let Some(q) = normalized_quality {
                    let q_entry = day
                        .quality_max_weights
                        .entry(name.to_string())
                        .or_default()
                        .entry(q.to_string())
                        .or_insert(0.0);
                    if rounded > *q_entry {
                        *q_entry = rounded;
                    }
                }
            }
            let entry = self.max_weights.entry(name.to_string()).or_insert(0.0);
            if rounded > *entry {
                *entry = rounded;
            }
        }
        if let Some(q) = normalized_quality {
            let selected = self
                .selected_qualities
                .entry(name.to_string())
                .or_default();
            if !selected.iter().any(|x| x == q) {
                selected.push(q.to_string());
                sort_quality_list(selected);
            }
        }
        self.save();
        true
    }

    pub fn set_selected_qualities(&mut self, fish_name: &str, qualities: &[String]) -> bool {
        let name = fish_name.trim();
        if name.is_empty() {
            return false;
        }
        let mut cleaned: Vec<String> = qualities
            .iter()
            .filter_map(|q| normalize_quality(q))
            .map(|q| q.to_string())
            .collect();
        sort_quality_list(&mut cleaned);
        let cleared = cleaned.is_empty();
        self.selected_qualities.insert(name.to_string(), cleaned);
        if cleared {
            // 只取消图鉴里的最大重量；每日钓获记录中的重量保持不变。
            self.max_weights.remove(name);
        }
        self.save();
        true
    }

    /// 只清除图鉴：清空全部鱼类的点亮品质与图鉴最大重量，保留每日钓获记录。
    pub fn clear_codex(&mut self) {
        use std::collections::BTreeSet;
        let mut names: BTreeSet<String> = BTreeSet::new();
        names.extend(self.selected_qualities.keys().cloned());
        names.extend(self.max_weights.keys().cloned());
        for day in self.days.values() {
            names.extend(day.counts.keys().cloned());
            names.extend(day.qualities.keys().cloned());
            names.extend(day.max_weights.keys().cloned());
        }
        for name in names {
            // 写入空数组，作为“该鱼图鉴已手动清空”的显式状态，避免又回退到历史钓获推导。
            self.selected_qualities.insert(name, Vec::new());
        }
        self.max_weights.clear();
        self.save();
    }

    /// 只清除某一天的钓获记录（不修改图鉴点亮状态与图鉴最大重量）。
    pub fn clear_day_catches(&mut self, date: &str) -> bool {
        let removed = self.days.remove(date).is_some();
        if removed {
            self.save();
        }
        removed
    }

    /// 只清除全部日期的钓获记录（不修改图鉴点亮状态与图鉴最大重量）。
    pub fn clear_history_catches(&mut self) -> bool {
        let removed = !self.days.is_empty();
        self.days.clear();
        if removed {
            self.save();
        }
        removed
    }

    pub fn set_max_weight(&mut self, fish_name: &str, weight: f64) -> bool {
        let name = fish_name.trim();
        if name.is_empty() {
            return false;
        }
        if !weight.is_finite() || weight <= 0.0 {
            self.max_weights.remove(name);
        } else {
            let rounded = (weight * 100.0).round() / 100.0;
            self.max_weights.insert(name.to_string(), rounded);
        }
        self.save();
        true
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, Default)]
pub struct FishCondition {
    #[serde(default)]
    pub time_of_day: Vec<String>,
    #[serde(default)]
    pub weather: Vec<String>,
    #[serde(default)]
    pub season: Vec<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub rarity: Option<String>,
}

#[derive(Clone, Debug, Serialize, Deserialize, Default)]
pub struct FishLocationGroup {
    #[serde(default, deserialize_with = "deserialize_string_or_vec")]
    pub location: Vec<String>,
    #[serde(default)]
    pub conditions: Vec<FishCondition>,
}

fn deserialize_string_or_vec<'de, D>(deserializer: D) -> Result<Vec<String>, D::Error>
where
    D: serde::Deserializer<'de>,
{
    #[derive(Deserialize)]
    #[serde(untagged)]
    enum OneOrMany {
        One(String),
        Many(Vec<String>),
    }
    Ok(match OneOrMany::deserialize(deserializer)? {
        OneOrMany::One(s) => {
            let s = s.trim().to_string();
            if s.is_empty() { Vec::new() } else { vec![s] }
        }
        OneOrMany::Many(v) => v,
    })
}

#[derive(Clone, Debug, Serialize, Deserialize, Default)]
pub struct FishCatalogEntry {
    pub name: String,
    #[serde(default)]
    pub name_tw: String,
    #[serde(default)]
    pub name_en: String,
    #[serde(rename = "type", default)]
    pub rod_type: String,
    #[serde(default)]
    pub rarity_level: u8,
    #[serde(default)]
    pub locations: Vec<FishLocationGroup>,
    #[serde(default)]
    pub aliases: Vec<String>,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Preset {
    pub template_name: String,
    pub display_name: String,
    #[serde(default)]
    pub cast_time: f64,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub reel_in_time: Option<f64>,
    #[serde(default)]
    pub release_time: f64,
    #[serde(default)]
    pub max_pulls: i32,
    #[serde(default)]
    pub cycle_interval: f64,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub smart_velocity_threshold: Option<f64>,
}

impl Preset {
    pub fn is_smart(&self) -> bool {
        self.template_name == SMART_NAME
    }

    pub fn default_smart() -> Self {
        Self {
            template_name: SMART_NAME.into(),
            display_name: "智能钓鱼".into(),
            cast_time: 0.1,
            reel_in_time: None,
            release_time: 0.5,
            max_pulls: 99,
            cycle_interval: 0.1,
            smart_velocity_threshold: Some(15.0),
        }
    }

    pub fn default_manual(template: &str, display: &str) -> Self {
        let (reel, release) = match template {
            "路亚重竿" => (0.8, 0.4),
            "池塘轻竿" | "池塘重竿" => (0.2, 0.1),
            _ => (0.4, 0.2),
        };
        Self {
            template_name: template.into(),
            display_name: display.into(),
            cast_time: 0.1,
            reel_in_time: Some(reel),
            release_time: release,
            max_pulls: 99,
            cycle_interval: 0.1,
            smart_velocity_threshold: None,
        }
    }

    pub fn template_default(name: &str) -> Self {
        match name {
            SMART_NAME => Self::default_smart(),
            "路亚重竿" => Self::default_manual("路亚重竿", "路亚重竿"),
            "池塘轻竿" => Self::default_manual("池塘轻竿", "池塘轻竿"),
            "池塘重竿" => Self::default_manual("池塘重竿", "池塘重竿"),
            _ => Self::default_manual("路亚轻竿", "路亚轻竿"),
        }
    }

    pub fn sanitize(&mut self) {
        if self.template_name == "冰钓轻竿" {
            self.template_name = "池塘轻竿".into();
        } else if self.template_name == "冰钓重竿" {
            self.template_name = "池塘重竿".into();
        }
        if self.template_name != SMART_NAME && self.template_name != "路亚轻竿"
            && self.template_name != "路亚重竿" && self.template_name != "池塘轻竿"
            && self.template_name != "池塘重竿"
        {
            self.template_name = "路亚轻竿".into();
        }
        let defaults = Self::template_default(&self.template_name);
        if self.cast_time <= 0.0 {
            self.cast_time = defaults.cast_time;
        }
        if self.release_time <= 0.0 {
            self.release_time = defaults.release_time;
        }
        if self.max_pulls <= 0 {
            self.max_pulls = defaults.max_pulls;
        }
        if self.cycle_interval <= 0.0 {
            self.cycle_interval = defaults.cycle_interval;
        }
        self.cast_time = clamp_round(self.cast_time, 0.01, 10.0, 2);
        self.release_time = clamp_round(self.release_time, 0.01, 10.0, 2);
        self.cycle_interval = clamp_round(self.cycle_interval, 0.01, 10.0, 2);
        self.max_pulls = self.max_pulls.clamp(1, 100);
        if self.template_name == SMART_NAME {
            self.reel_in_time = None;
            let v = self.smart_velocity_threshold.unwrap_or(15.0);
            self.smart_velocity_threshold = Some(clamp_round(v, 1.0, 30.0, 1));
        } else {
            self.smart_velocity_threshold = None;
            let v = self.reel_in_time.unwrap_or(defaults.reel_in_time.unwrap_or(0.4));
            self.reel_in_time = Some(clamp_round(v, 0.01, 10.0, 2));
        }
        if self.display_name.trim().is_empty() {
            self.display_name = self.template_name.clone();
        }
    }
}

pub fn clamp_round(v: f64, min: f64, max: f64, decimals: i32) -> f64 {
    let c = v.clamp(min, max);
    let p = 10_f64.powi(decimals);
    (c * p).round() / p
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(default)]
pub struct GamepadMapping {
    pub button: String,
    pub mode: String,
    pub hold_ms: u32,
}

impl Default for GamepadMapping {
    fn default() -> Self {
        Self { button: "LS".into(), mode: "press".into(), hold_ms: 500 }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(default)]
pub struct GamepadMappings {
    pub toggle: GamepadMapping,
}

impl Default for GamepadMappings {
    fn default() -> Self {
        Self { toggle: GamepadMapping::default() }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(default)]
pub struct GlobalSettings {
    pub hotkey: String,
    pub debug_hotkey: String,
    pub enable_debug_hotkey: bool,
    pub enable_keyboard: bool,
    pub preset_hotkey_modifier: String,
    pub theme: String,
    pub language: String,
    pub enable_jiashi: bool,
    pub enable_anti_afk: bool,
    pub jitter_range: i32,
    pub enable_gamepad: bool,
    pub gamepad_mappings: GamepadMappings,
    pub always_on_top: bool,
    pub auto_update: bool,
    pub codex_default_view: String,
}

impl Default for GlobalSettings {
    fn default() -> Self {
        Self {
            hotkey: "F2".into(),
            debug_hotkey: "F10".into(),
            enable_debug_hotkey: false,
            enable_keyboard: true,
            preset_hotkey_modifier: "Ctrl".into(),
            theme: "Light".into(),
            language: "simplified".into(),
            enable_jiashi: true,
            enable_anti_afk: false,
            jitter_range: 0,
            enable_gamepad: false,
            gamepad_mappings: GamepadMappings::default(),
            always_on_top: false,
            auto_update: true,
            codex_default_view: "all".into(),
        }
    }
}

pub const SUPPORTED_LANGUAGES: [&str; 3] = ["simplified", "traditional", "english"];

pub fn is_supported_language(lang: &str) -> bool {
    SUPPORTED_LANGUAGES.contains(&lang)
}

/// 系统界面语言 -> 首次启动的默认界面语言：
/// 繁体中文区域（台湾 / 香港 / 澳门）用繁体，其余中文区域（大陆 / 新加坡等）用简体，非中文用英文。
#[cfg(windows)]
fn system_language() -> &'static str {
    #[link(name = "kernel32")]
    extern "system" {
        fn GetUserDefaultUILanguage() -> u16;
    }
    let lang_id = unsafe { GetUserDefaultUILanguage() };
    if lang_id & 0x3ff == 0x04 {
        match lang_id {
            0x0404 | 0x0c04 | 0x1404 => "traditional",
            _ => "simplified",
        }
    } else {
        "english"
    }
}

#[cfg(not(windows))]
fn system_language() -> &'static str {
    let locale = std::env::var("LANG")
        .or_else(|_| std::env::var("LC_ALL"))
        .unwrap_or_default()
        .to_ascii_lowercase();
    if locale.starts_with("zh") {
        if locale.contains("tw") || locale.contains("hk") || locale.contains("mo") || locale.contains("hant") {
            "traditional"
        } else {
            "simplified"
        }
    } else if locale.is_empty() {
        "simplified"
    } else {
        "english"
    }
}

impl GlobalSettings {
    pub fn sanitize(&mut self) {
        if self.hotkey.trim().is_empty() {
            self.hotkey = "F2".into();
        }
        if self.debug_hotkey.trim().is_empty() {
            self.debug_hotkey = "F10".into();
        }
        if !matches!(self.preset_hotkey_modifier.as_str(), "Ctrl" | "Alt" | "Shift") {
            self.preset_hotkey_modifier = "Ctrl".into();
        }
        if !matches!(self.theme.as_str(), "Light" | "Dark" | "System") {
            self.theme = "Light".into();
        }
        if !is_supported_language(&self.language) {
            self.language = "simplified".into();
        }
        if !matches!(self.codex_default_view.as_str(), "all" | "today") {
            self.codex_default_view = "all".into();
        }
        self.jitter_range = self.jitter_range.clamp(0, 30);
        self.gamepad_mappings.toggle.hold_ms = 500;
        self.gamepad_mappings.toggle.mode = "press".into();
        if self.gamepad_mappings.toggle.button.trim().is_empty() {
            self.gamepad_mappings.toggle.button = "LS".into();
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(default)]
pub struct ConfigData {
    pub current_preset: String,
    pub presets: BTreeMap<String, Preset>,
    pub global_settings: GlobalSettings,
}

impl Default for ConfigData {
    fn default() -> Self {
        let mut presets = BTreeMap::new();
        presets.insert("1".into(), Preset::default_smart());
        presets.insert("2".into(), Preset::default_manual("路亚轻竿", "预设参数"));
        Self {
            current_preset: "1".into(),
            presets,
            global_settings: GlobalSettings::default(),
        }
    }
}

impl ConfigData {
    pub fn sorted_names(&self) -> Vec<String> {
        let mut names: Vec<String> = self.presets.keys().cloned().collect();
        names.sort_by_key(|s| {
            if let Ok(n) = s.parse::<i64>() {
                (0, n, s.clone())
            } else {
                (1, 0, s.clone())
            }
        });
        names
    }

    pub fn is_default_slot(name: &str) -> bool {
        matches!(name, "1" | "2")
    }

    pub fn current(&self) -> Option<&Preset> {
        self.presets.get(&self.current_preset)
    }

    pub fn sanitize(&mut self) {
        if self.presets.is_empty() {
            self.presets = Self::default().presets;
        }
        let old = std::mem::take(&mut self.presets);
        let mut entries: Vec<(String, Preset)> = old.into_iter().collect();
        entries.sort_by_key(|(k, _)| k.parse::<i64>().unwrap_or(i64::MAX / 2));
        let mut new_map = BTreeMap::new();
        for (i, (k, mut p)) in entries.into_iter().enumerate() {
            let key = if k.parse::<i64>().is_ok() { k } else { (i + 1).to_string() };
            p.sanitize();
            new_map.entry(key).or_insert(p);
        }
        self.presets = new_map;

        let has_smart = self.presets.values().any(|p| p.is_smart());
        if !has_smart {
            let mut n = 1;
            while self.presets.contains_key(&n.to_string()) {
                n += 1;
            }
            self.presets.insert(n.to_string(), Preset::default_smart());
        }
        // fixed default slots always keep canonical display names
        for (idx, template) in DEFAULT_TEMPLATE_ORDER.iter().enumerate() {
            let slot = (idx + 1).to_string();
            if let Some(p) = self.presets.get_mut(&slot) {
                if p.template_name == *template {
                    p.display_name = DEFAULT_DISPLAY_NAMES[idx].into();
                }
            }
        }
        if !self.presets.contains_key(&self.current_preset) {
            self.current_preset = self.sorted_names().first().cloned().unwrap_or_else(|| "1".into());
        }
        self.global_settings.sanitize();
    }

    pub fn load() -> Self {
        let path = config_path();
        if let Ok(txt) = fs::read_to_string(&path) {
            if let Ok(value) = serde_json::from_str::<serde_json::Value>(&txt) {
                // 只有配置里已经存在受支持的语言值才视为“用户已选择”；缺失或无效视为首次启动。
                let has_language = value
                    .pointer("/global_settings/language")
                    .and_then(|v| v.as_str())
                    .map(is_supported_language)
                    .unwrap_or(false);
                if let Ok(mut cfg) = serde_json::from_value::<ConfigData>(value) {
                    cfg.sanitize();
                    if !has_language {
                        cfg.global_settings.language = system_language().into();
                        cfg.save();
                    }
                    return cfg;
                }
            }
        }
        let mut cfg = ConfigData::default();
        cfg.global_settings.language = system_language().into();
        cfg.sanitize();
        cfg.save();
        cfg
    }

    pub fn save(&self) {
        let path = config_path();
        if let Some(parent) = path.parent() {
            let _ = fs::create_dir_all(parent);
        }
        if let Ok(txt) = serde_json::to_string_pretty(self) {
            let _ = fs::write(path, txt);
        }
    }

    pub fn unique_display_name(&self, base: &str, exclude: Option<&str>) -> String {
        let base = base.trim();
        let base = if base.is_empty() { "新预设" } else { base };
        let existing: Vec<&str> = self
            .presets
            .iter()
            .filter(|(k, _)| Some(k.as_str()) != exclude)
            .map(|(_, p)| p.display_name.as_str())
            .collect();
        if !existing.contains(&base) {
            return base.to_string();
        }
        let mut n = 2;
        loop {
            let cand = format!("{base}{n}");
            if !existing.contains(&cand.as_str()) {
                return cand;
            }
            n += 1;
        }
    }

    pub fn add_preset(&mut self, source_key: &str, desired_name: &str) -> Result<String, String> {
        let source = self
            .presets
            .get(source_key)
            .cloned()
            .or_else(|| self.current().cloned())
            .ok_or_else(|| "当前预设不存在".to_string())?;
        let mut n = 1;
        while self.presets.contains_key(&n.to_string()) {
            n += 1;
        }
        let key = n.to_string();
        let mut p = source;
        p.display_name = self.unique_display_name(desired_name, None);
        p.sanitize();
        self.presets.insert(key.clone(), p);
        self.current_preset = key.clone();
        self.save();
        Ok(key)
    }

    pub fn rename_preset(&mut self, key: &str, new_name: &str) -> Result<(), String> {
        if Self::is_default_slot(key) {
            return Err("智能钓鱼和预设参数这两个默认预设不能重命名".into());
        }
        let name = new_name.trim();
        if name.is_empty() {
            return Err("请输入预设名称".into());
        }
        let unique = self.unique_display_name(name, Some(key));
        if unique != name {
            return Err(format!("已存在同名预设，建议使用：{unique}"));
        }
        if let Some(p) = self.presets.get_mut(key) {
            p.display_name = name.to_string();
            self.save();
            Ok(())
        } else {
            Err("预设不存在".into())
        }
    }

    pub fn delete_preset(&mut self, key: &str) -> Result<String, String> {
        if Self::is_default_slot(key) {
            return Err("智能钓鱼和预设参数这两个默认预设不能删除".into());
        }
        if !self.presets.contains_key(key) {
            return Err("预设不存在".into());
        }
        let names = self.sorted_names();
        let remaining: Vec<String> = names.iter().filter(|n| n.as_str() != key).cloned().collect();
        if remaining.is_empty() {
            return Err("至少保留一个预设".into());
        }
        let mutate_current = self.current_preset == key;
        let old_current = self.current_preset.clone();
        let mut kept: Vec<(String, Preset)> = names
            .iter()
            .filter(|n| n.as_str() != key)
            .filter_map(|n| self.presets.get(n).cloned().map(|p| (n.clone(), p)))
            .collect();
        // reindex sequentially like Python and remember old->new mapping
        let mut mapping: std::collections::HashMap<String, String> = std::collections::HashMap::new();
        let mut new_presets = BTreeMap::new();
        for (i, (old_name, p)) in kept.drain(..).enumerate() {
            let new_key = (i + 1).to_string();
            mapping.insert(old_name, new_key.clone());
            new_presets.insert(new_key, p);
        }
        self.presets = new_presets;
        self.sanitize();
        if mutate_current {
            self.current_preset = "1".into();
        } else {
            self.current_preset = mapping
                .get(&old_current)
                .cloned()
                .filter(|k| self.presets.contains_key(k))
                .unwrap_or_else(|| self.sorted_names().first().cloned().unwrap_or_else(|| "1".into()));
        }
        self.save();
        Ok(self.current_preset.clone())
    }
}