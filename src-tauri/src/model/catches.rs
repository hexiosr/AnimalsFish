use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::OnceLock;

use super::fish::{
    normalize_quality, parse_fish_code, parse_selected_quality_value,
    quality_from_suffix, quality_suffix, sort_quality_list, FishIdMap, QUALITY_ORDER,
};
use super::time::{local_date_key, local_datetime_string, local_time_string, split_datetime_string};
use super::{all_fish_path, catches_dir, year_catches_path, year_key_for_date};

/// 单日存档中的一条聚合记录：同一天、同一种鱼、同一品质只保留一条。
/// count = 当日钓获次数，weight = 当日最重记录(kg)，time = 当日最早钓到时间(HH:MM:SS)。
#[derive(Clone, Debug, Serialize, Deserialize, Default)]
pub struct CatchRecord {
    pub fish: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub quality: Option<String>,
    #[serde(default)]
    pub count: u32,
    #[serde(default)]
    pub weight: f64,
    #[serde(default)]
    pub time: String,
}

#[derive(Clone, Debug, Serialize, Deserialize, Default)]
pub struct CatchDay {
    #[serde(default)]
    pub records: Vec<CatchRecord>,
}

impl CatchDay {
    fn merge_record(
        &mut self,
        fish: &str,
        quality: Option<&str>,
        count: u32,
        weight: f64,
        time: &str,
    ) {
        if count == 0 {
            return;
        }
        let fish = fish.trim();
        if fish.is_empty() {
            return;
        }
        let weight = if weight.is_finite() && weight > 0.0 {
            (weight * 100.0).round() / 100.0
        } else {
            0.0
        };
        let time = normalize_catch_time(time);
        if let Some(rec) = self
            .records
            .iter_mut()
            .find(|r| r.fish == fish && r.quality.as_deref() == quality)
        {
            rec.count = rec.count.saturating_add(count);
            if weight > rec.weight {
                rec.weight = weight;
            }
            if !time.is_empty() && (rec.time.is_empty() || time.as_str() < rec.time.as_str()) {
                rec.time = time;
            }
        } else {
            self.records.push(CatchRecord {
                fish: fish.to_string(),
                quality: quality.map(str::to_string),
                count,
                weight,
                time,
            });
        }
    }

    fn sort_records(&mut self) {
        self.records.sort_by(|a, b| {
            let ta = a.time.trim();
            let tb = b.time.trim();
            let by_time = match (ta.is_empty(), tb.is_empty()) {
                (true, false) => std::cmp::Ordering::Greater,
                (false, true) => std::cmp::Ordering::Less,
                (false, false) => ta.cmp(tb),
                (true, true) => std::cmp::Ordering::Equal,
            };
            by_time
                .then_with(|| a.fish.cmp(&b.fish))
                .then_with(|| a.quality.cmp(&b.quality))
        });
    }
}

fn normalize_catch_time(raw: &str) -> String {
    let s = raw.trim();
    if s.is_empty() {
        return String::new();
    }
    let time = s.rsplit_once(' ').map(|(_, t)| t.trim()).unwrap_or(s);
    let mut parts = time.split(':');
    let Some(h) = parts.next() else {
        return time.to_string();
    };
    let Some(m) = parts.next() else {
        return time.to_string();
    };
    if h.is_empty() || m.is_empty() {
        return time.to_string();
    }
    let sec = parts.next().unwrap_or("00");
    if parts.next().is_some() {
        return time.to_string();
    }
    let Ok(h) = h.parse::<u32>() else {
        return time.to_string();
    };
    let Ok(m) = m.parse::<u32>() else {
        return time.to_string();
    };
    let Ok(s) = sec.parse::<u32>() else {
        return time.to_string();
    };
    format!("{h:02}:{m:02}:{s:02}")
}

#[derive(Clone, Debug, Serialize, Deserialize, Default)]
pub struct FishQualityRecord {
    /// 该品质的历史最大重量（kg），0 表示尚未记录重量
    #[serde(default)]
    pub max_weight: f64,
    /// 该品质最早解锁时间 YYYY-MM-DD HH:MM:SS
    #[serde(default)]
    pub unlocked_at: String,
}

#[derive(Clone, Debug, Serialize, Deserialize, Default)]
pub struct CatchHistory {
    #[serde(default)]
    pub days: BTreeMap<String, CatchDay>,
    /// 图鉴记录：鱼名 -> 品质 -> 单条记录（最大重量 + 解锁时间）
    #[serde(default)]
    pub quality_records: BTreeMap<String, BTreeMap<String, FishQualityRecord>>,
    /// 被手动清空图鉴的鱼（显式标记，避免重新回退到历史钓获推导）
    #[serde(default)]
    pub cleared_fish: BTreeSet<String>,
}

#[derive(Clone, Debug, Serialize, Default)]
pub struct CatchHistoryView {
    pub today: String,
    pub days: BTreeMap<String, CatchDay>,
    pub quality_records: BTreeMap<String, BTreeMap<String, FishQualityRecord>>,
    pub cleared_fish: BTreeSet<String>,
}

/// 仅识别当前每日存档格式（format = 1），避免把旧版文件当成本版本数据导出或清理。
fn is_current_daily_file(path: &Path) -> bool {
    fs::read_to_string(path)
        .ok()
        .and_then(|text| serde_json::from_str::<serde_json::Value>(&text).ok())
        .and_then(|value| value.get("format").and_then(|v| v.as_u64()))
        == Some(1)
}

fn fish_id_map() -> &'static FishIdMap {
    static MAP: OnceLock<FishIdMap> = OnceLock::new();
    MAP.get_or_init(FishIdMap::load)
}

fn parse_all_fish_value(value: &serde_json::Value, history: &mut CatchHistory) {
    let map = fish_id_map();
    if let Some(records) = value.get("records").and_then(|v| v.as_array()) {
        for item in records {
            let Some(obj) = item.as_object() else { continue };
            let raw_fish = obj.get("fish").and_then(|v| v.as_str()).unwrap_or("").trim();
            let Some((fish_id, _)) = parse_fish_code(raw_fish) else { continue };
            let Some(fish_name) = map.code_to_name.get(&fish_id).cloned() else { continue };
            let Some(quality) = obj
                .get("quality")
                .and_then(|v| v.as_str())
                .and_then(parse_selected_quality_value)
            else {
                continue;
            };
            let max_weight = obj
                .get("max_weight")
                .and_then(|v| v.as_f64())
                .filter(|v| v.is_finite() && *v > 0.0)
                .map(|v| (v * 100.0).round() / 100.0)
                .unwrap_or(0.0);
            let unlocked_at = obj
                .get("unlocked_at")
                .and_then(|v| v.as_str())
                .map(str::trim)
                .unwrap_or("")
                .to_string();
            if max_weight <= 0.0 && unlocked_at.is_empty() {
                continue;
            }
            let target = history
                .quality_records
                .entry(fish_name)
                .or_default();
            let rec = target
                .entry(quality.to_string())
                .or_default();
            if max_weight > rec.max_weight {
                rec.max_weight = max_weight;
            }
            if rec.unlocked_at.is_empty() && !unlocked_at.is_empty() {
                rec.unlocked_at = unlocked_at;
            } else if !unlocked_at.is_empty() && unlocked_at < rec.unlocked_at {
                rec.unlocked_at = unlocked_at;
            }
        }
    }
    if let Some(cleared) = value.get("cleared_fish").and_then(|v| v.as_array()) {
        for item in cleared {
            let Some(raw) = item.as_str() else { continue };
            let Some((fish_id, _)) = parse_fish_code(raw) else { continue };
            let Some(name) = map.code_to_name.get(&fish_id) else { continue };
            history.cleared_fish.insert(name.clone());
        }
    }
}

fn encode_catch_day(day: &CatchDay, map: &FishIdMap) -> serde_json::Value {
    let mut records = day.clone();
    records.sort_records();
    let mut out = Vec::new();
    for record in &records.records {
        let code = match &record.quality {
            Some(q) => map
                .variant_code(&record.fish, q)
                .unwrap_or_else(|| map.base_code(&record.fish)),
            None => map.base_code(&record.fish),
        };
        let mut obj = serde_json::Map::new();
        obj.insert("fish".into(), serde_json::Value::from(code));
        obj.insert("count".into(), serde_json::json!(record.count));
        obj.insert("weight".into(), serde_json::json!(record.weight));
        obj.insert("time".into(), serde_json::Value::from(record.time.clone()));
        out.push(serde_json::Value::Object(obj));
    }
    serde_json::Value::Array(out)
}

fn decode_catch_record(item: &serde_json::Value, map: &FishIdMap) -> Option<CatchRecord> {
    let obj = item.as_object()?;
    let code = obj.get("fish").and_then(|v| v.as_str()).unwrap_or("").trim();
    let (fish_id, suffix) = parse_fish_code(code)?;
    let fish = map.code_to_name.get(&fish_id)?.clone();
    let quality = suffix
        .and_then(quality_from_suffix)
        .map(|q| q.to_string());
    let count = obj.get("count").and_then(|v| v.as_u64())? as u32;
    if count == 0 {
        return None;
    }
    let weight = obj.get("weight").and_then(|v| v.as_f64()).unwrap_or(0.0);
    let time = obj.get("time").and_then(|v| v.as_str()).unwrap_or("");
    Some(CatchRecord {
        fish,
        quality,
        count,
        weight,
        time: normalize_catch_time(time),
    })
}

fn decode_catch_day(value: &serde_json::Value, map: &FishIdMap) -> Option<CatchDay> {
    let list = value.as_array()?;
    let mut day = CatchDay::default();
    for item in list {
        if let Some(record) = decode_catch_record(item, map) {
            day.merge_record(
                &record.fish,
                record.quality.as_deref(),
                record.count,
                record.weight,
                &record.time,
            );
        }
    }
    Some(day)
}

impl CatchHistory {
    pub fn load() -> Self {
        let mut history = Self::default();
        // 全部鱼类图鉴数据单独存 all_fish.json
        if let Ok(text) = fs::read_to_string(all_fish_path()) {
            if let Ok(value) = serde_json::from_str::<serde_json::Value>(&text) {
                if value.get("format").and_then(|v| v.as_u64()) == Some(1) {
                    parse_all_fish_value(&value, &mut history);
                }
            }
        }
        // 每日钓鱼记录按年分文件 daily_catches_YYYY.json，只接受当前格式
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
                if value.get("format").and_then(|v| v.as_u64()) != Some(1) {
                    continue;
                }
                let Some(days) = value.get("days").and_then(|v| v.as_object()) else { continue };
                for (date, day_value) in days {
                    if let Some(day) = decode_catch_day(day_value, fish_id_map()) {
                        if !day.records.is_empty() {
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
            let old_records = std::mem::take(&mut day.records);
            let mut clean = CatchDay::default();
            for record in old_records {
                let fish = record.fish.trim().to_string();
                if fish.is_empty() {
                    continue;
                }
                let quality = record
                    .quality
                    .as_deref()
                    .and_then(normalize_quality)
                    .map(|q| q.to_string());
                if record.count == 0 {
                    continue;
                }
                clean.merge_record(
                    &fish,
                    quality.as_deref(),
                    record.count,
                    record.weight,
                    &record.time,
                );
            }
            clean.sort_records();
            *day = clean;
        }
        self.days.retain(|_, day| !day.records.is_empty());
        let old_records = std::mem::take(&mut self.quality_records);
        let mut normalized_records: BTreeMap<String, BTreeMap<String, FishQualityRecord>> = BTreeMap::new();
        for (raw_fish, per_fish) in old_records {
            let fish_name = raw_fish.trim().to_string();
            if fish_name.is_empty() {
                continue;
            }
            let mut target = BTreeMap::new();
            for (raw_q, mut rec) in per_fish {
                let Some(q) = normalize_quality(&raw_q) else { continue };
                rec.unlocked_at = rec.unlocked_at.trim().to_string();
                rec.max_weight = if rec.max_weight.is_finite() && rec.max_weight > 0.0 {
                    (rec.max_weight * 100.0).round() / 100.0
                } else {
                    0.0
                };
                if rec.max_weight <= 0.0 && rec.unlocked_at.is_empty() {
                    continue;
                }
                let entry = target.entry(q.to_string()).or_insert_with(FishQualityRecord::default);
                if rec.max_weight > entry.max_weight {
                    entry.max_weight = rec.max_weight;
                }
                if entry.unlocked_at.is_empty()
                    || (!rec.unlocked_at.is_empty() && rec.unlocked_at < entry.unlocked_at)
                {
                    entry.unlocked_at = rec.unlocked_at;
                }
            }
            if !target.is_empty() {
                normalized_records.insert(fish_name, target);
            }
        }
        self.quality_records = normalized_records;
        self.cleared_fish = self
            .cleared_fish
            .into_iter()
            .map(|name| name.trim().to_string())
            .filter(|name| !name.is_empty() && !self.quality_records.contains_key(name))
            .collect();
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
        let map = fish_id_map();
        let mut records: Vec<(String, usize, serde_json::Value)> = Vec::new();
        for (name, per_fish) in &self.quality_records {
            let base_code = map.base_code(name);
            for (quality, rec) in per_fish {
                let Some(suffix) = quality_suffix(quality) else { continue };
                let order = QUALITY_ORDER
                    .iter()
                    .position(|q| *q == quality)
                    .unwrap_or(99);
                records.push((
                    base_code.clone(),
                    order,
                    serde_json::json!({
                        "fish": base_code,
                        "quality": suffix.to_string(),
                        "max_weight": rec.max_weight,
                        "unlocked_at": rec.unlocked_at,
                    }),
                ));
            }
        }
        records.sort_by(|a, b| a.0.cmp(&b.0).then(a.1.cmp(&b.1)));
        let records: Vec<serde_json::Value> = records.into_iter().map(|(_, _, v)| v).collect();
        let mut cleared: Vec<String> = self
            .cleared_fish
            .iter()
            .map(|name| map.base_code(name))
            .collect();
        cleared.sort();
        let scheme = serde_json::json!({
            "a": "标准", "b": "非凡", "c": "稀有", "d": "史诗", "e": "传奇"
        });
        serde_json::to_string_pretty(&serde_json::json!({
            "app": "AnimalsFish",
            "format": 1,
            "fish_code_scheme": "01-76 = fish.json#id",
            "quality_suffix_scheme": scheme,
            "record_scheme": "records 每项对应一种鱼的某一种品质：fish=鱼编号(01-76)，quality=品质后缀(a-e)，max_weight=该品质历史最重记录(kg)，unlocked_at=该品质最早解锁时间",
            "records": records,
            "cleared_fish": cleared,
        }))
        .map_err(|e| format!("生成全部鱼类数据失败：{e}"))
    }

    fn year_json_text(year: &str, days: &BTreeMap<String, &CatchDay>) -> Result<String, String> {
        let map = fish_id_map();
        let mut encoded_days = serde_json::Map::new();
        for (date, day) in days {
            encoded_days.insert(date.clone(), encode_catch_day(day, map));
        }
        let scheme = serde_json::json!({
            "a": "标准", "b": "非凡", "c": "稀有", "d": "史诗", "e": "传奇"
        });
        serde_json::to_string_pretty(&serde_json::json!({
            "format": 1,
            "year": year,
            "fish_code_scheme": "01-76 = fish.json#id",
            "variant_code_scheme": "鱼编号+品质后缀，例如 01a/01e",
            "quality_suffix_scheme": scheme,
            "day_scheme": "days 下每个日期对应一个聚合数组，每项包含 fish、count、weight、time；同一天同鱼同品质只保留一条：count=次数，weight=当日最重记录(kg)，time=当日最早钓到时间(HH:MM:SS)",
            "days": serde_json::Value::Object(encoded_days),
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
                let is_current_daily = name.starts_with("daily_catches_")
                    && name.ends_with(".json")
                    && is_current_daily_file(&entry.path());
                let is_target = name == "all_fish.json" || is_current_daily;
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
                if value.get("format").and_then(|v| v.as_u64()) != Some(1) {
                    return Err("不支持的图鉴存档格式".into());
                }
                parse_all_fish_value(&value, &mut history);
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
                if value.get("format").and_then(|v| v.as_u64()) != Some(1) {
                    return Err(format!("{base} 不是当前每日钓获存档格式，请使用新版导出的备份"));
                }
                if let Some(days) = value.get("days").and_then(|v| v.as_object()) {
                    for (date, day_value) in days {
                        if let Some(day) = decode_catch_day(day_value, fish_id_map()) {
                            if !day.records.is_empty() {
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
                if year.len() == 4
                    && year.chars().all(|c| c.is_ascii_digit())
                    && !year_groups.contains_key(year)
                    && is_current_daily_file(&entry.path())
                {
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
            day.merge_record(
                name,
                normalized_quality,
                1,
                rounded_weight,
                &catch_time,
            );
            day.sort_records();
        }
        if let Some(q) = normalized_quality {
            self.cleared_fish.remove(name);
            let rec = self
                .quality_records
                .entry(name.to_string())
                .or_default()
                .entry(q.to_string())
                .or_default();
            let update_unlock =
                rec.unlocked_at.trim().is_empty() || stamp < rec.unlocked_at.trim();
            if update_unlock {
                rec.unlocked_at = stamp.to_string();
            }
            if rounded_weight > rec.max_weight {
                rec.max_weight = rounded_weight;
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
        let previous = self.quality_records.get(name).cloned().unwrap_or_default();
        let now = local_datetime_string();
        if cleaned.is_empty() {
            self.quality_records.remove(name);
            self.cleared_fish.insert(name.to_string());
            self.save();
            return true;
        }
        self.cleared_fish.remove(name);
        let mut next: BTreeMap<String, FishQualityRecord> = BTreeMap::new();
        for q in cleaned {
            let mut rec = previous.get(&q).cloned().unwrap_or_default();
            if rec.unlocked_at.trim().is_empty() {
                rec.unlocked_at = now.clone();
            }
            next.insert(q, rec);
        }
        self.quality_records.insert(name.to_string(), next);
        self.save();
        true
    }

    /// 只清除图鉴：清空全部鱼类的图鉴记录（品质、重量、解锁时间），保留每日钓获记录。
    pub fn clear_codex(&mut self) {
        let mut names: BTreeSet<String> = BTreeSet::new();
        names.extend(self.quality_records.keys().cloned());
        names.extend(self.cleared_fish.iter().cloned());
        for day in self.days.values() {
            names.extend(day.records.iter().map(|r| r.fish.clone()));
        }
        self.quality_records.clear();
        self.cleared_fish = names;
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

    pub fn set_max_weight(&mut self, fish_name: &str, quality: &str, weight: f64) -> bool {
        let name = fish_name.trim();
        if name.is_empty() {
            return false;
        }
        let Some(q) = normalize_quality(quality) else {
            return false;
        };
        if !weight.is_finite() || weight <= 0.0 {
            if let Some(per_fish) = self.quality_records.get_mut(name) {
                if let Some(rec) = per_fish.get_mut(q) {
                    rec.max_weight = 0.0;
                    if rec.unlocked_at.trim().is_empty() {
                        per_fish.remove(q);
                    }
                }
                if per_fish.is_empty() {
                    self.quality_records.remove(name);
                }
            }
        } else {
            self.cleared_fish.remove(name);
            let rec = self
                .quality_records
                .entry(name.to_string())
                .or_default()
                .entry(q.to_string())
                .or_default();
            if rec.unlocked_at.trim().is_empty() {
                rec.unlocked_at = local_datetime_string();
            }
            rec.max_weight = (weight * 100.0).round() / 100.0;
        }
        self.save();
        true
    }
}
