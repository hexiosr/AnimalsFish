use super::data_dir;
use std::collections::HashMap;
use std::fs;
use std::path::PathBuf;

pub const QUALITY_ORDER: [&str; 5] = ["标准", "非凡", "稀有", "史诗", "传奇"];

pub(super) fn sort_quality_list(list: &mut Vec<String>) {
    list.retain(|q| QUALITY_ORDER.contains(&q.as_str()));
    list.sort_by_key(|q| QUALITY_ORDER.iter().position(|x| x == q).unwrap_or(99));
    list.dedup();
}

pub fn normalize_quality(raw: &str) -> Option<&'static str> {
    match raw.trim() {
        "标准" | "標準" | "普通" => Some("标准"),
        "非凡" | "不寻常" | "不尋常" => Some("非凡"),
        "稀有" | "稀少" => Some("稀有"),
        "史诗" | "史詩" => Some("史诗"),
        "传奇" | "傳奇" | "传说" | "傳說" => Some("传奇"),
        _ => {
            let lower = raw.trim().to_ascii_lowercase();
            match lower.as_str() {
                "standard" | "common" => Some("标准"),
                "uncommon" => Some("非凡"),
                "rare" => Some("稀有"),
                "epic" => Some("史诗"),
                "legendary" | "mythic" => Some("传奇"),
                _ => None,
            }
        }
    }
}

// ---------- 存档代号（主鱼编号 01-76 + 品质后缀 a-e） ----------
// 例：01a = 01 号鱼的标准品质，01e = 01 号鱼的传奇品质。
const QUALITY_SUFFIX_MAP: [(&str, char); 5] = [
    ("标准", 'a'),
    ("非凡", 'b'),
    ("稀有", 'c'),
    ("史诗", 'd'),
    ("传奇", 'e'),
];

pub(super) fn quality_suffix(raw: &str) -> Option<char> {
    let q = normalize_quality(raw)?;
    QUALITY_SUFFIX_MAP
        .iter()
        .find(|(name, _)| *name == q)
        .map(|(_, suffix)| *suffix)
}

pub(super) fn quality_from_suffix(suffix: char) -> Option<&'static str> {
    let suffix = suffix.to_ascii_lowercase();
    QUALITY_SUFFIX_MAP
        .iter()
        .find(|(_, s)| *s == suffix)
        .map(|(name, _)| *name)
}

/// all_fish.json 的 selected_qualities 值固定为单字母品质后缀 a-e。
pub(super) fn parse_selected_quality_value(raw: &str) -> Option<&'static str> {
    let mut chars = raw.trim().chars();
    let suffix = chars.next()?;
    if chars.next().is_some() {
        return None;
    }
    quality_from_suffix(suffix)
}

pub(super) fn parse_fish_code(raw: &str) -> Option<(u64, Option<char>)> {
    let key = raw.trim();
    if key.is_empty() {
        return None;
    }
    let mut split = 0;
    for b in key.bytes() {
        if b.is_ascii_digit() {
            split += 1;
        } else {
            break;
        }
    }
    if split == 0 {
        return None;
    }
    let id = key[..split].parse::<u64>().ok()?;
    if split == key.len() {
        return Some((id, None));
    }
    let rest = &key[split..];
    if rest.chars().count() != 1 {
        return None;
    }
    let suffix = rest.chars().next()?.to_ascii_lowercase();
    if quality_from_suffix(suffix).is_some() {
        Some((id, Some(suffix)))
    } else {
        None
    }
}

pub(super) fn format_base_code(id: u64) -> String {
    format!("{id:02}")
}

pub(super) fn format_variant_code(id: u64, suffix: char) -> String {
    format!("{id:02}{suffix}")
}

#[derive(Default)]
pub(super) struct FishIdMap {
    /// 简体标准鱼名 -> 稳定主鱼编号
    pub(super) name_to_code: HashMap<String, u64>,
    /// 稳定主鱼编号 -> 简体标准鱼名
    pub(super) code_to_name: HashMap<u64, String>,
}

impl FishIdMap {
    pub(super) fn load() -> Self {
        let mut map = Self::default();
        let mut paths: Vec<PathBuf> = Vec::new();
        #[cfg(debug_assertions)]
        paths.push(
            PathBuf::from(env!("CARGO_MANIFEST_DIR"))
                .join("..")
                .join("resources")
                .join("fish.json"),
        );
        paths.push(data_dir().join("fish.json"));
        let Some(text) = paths.iter().find_map(|p| fs::read_to_string(p).ok()) else {
            return map;
        };
        let Ok(value) = serde_json::from_str::<serde_json::Value>(&text) else {
            return map;
        };
        let Some(arr) = value.as_array() else {
            return map;
        };
        for item in arr {
            let visible = item
                .get("show_in_pokedex")
                .and_then(|v| v.as_bool())
                .unwrap_or(true);
            if !visible {
                continue;
            }
            let Some(name) = item
                .get("name")
                .and_then(|v| v.as_str())
                .map(str::trim)
                .filter(|s| !s.is_empty())
            else {
                continue;
            };
            let Some(id) = item
                .get("id")
                .and_then(|v| v.as_u64())
                .filter(|id| *id > 0)
            else {
                continue;
            };
            map.name_to_code.insert(name.to_string(), id);
            map.code_to_name
                .entry(id)
                .or_insert_with(|| name.to_string());
        }
        map
    }

    pub(super) fn code_for_name(&self, raw: &str) -> Option<u64> {
        self.name_to_code.get(raw.trim()).copied()
    }

    pub(super) fn base_code(&self, fish_name: &str) -> String {
        self.code_for_name(fish_name)
            .map(format_base_code)
            .unwrap_or_else(|| fish_name.trim().to_string())
    }

    pub(super) fn variant_code(&self, fish_name: &str, quality: &str) -> Option<String> {
        let id = self.code_for_name(fish_name)?;
        let suffix = quality_suffix(quality)?;
        Some(format_variant_code(id, suffix))
    }

}
