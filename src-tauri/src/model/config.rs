use super::{config_path, DEFAULT_DISPLAY_NAMES, DEFAULT_TEMPLATE_ORDER, SMART_NAME};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::fs;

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
    #[serde(default)]
    pub id: u32,
    pub name: String,
    #[serde(default)]
    pub name_tw: String,
    #[serde(default)]
    pub name_en: String,
    #[serde(default)]
    pub description: String,
    #[serde(rename = "type", default)]
    pub rod_type: String,
    #[serde(default)]
    pub rarity_level: u8,
    #[serde(default)]
    pub locations: Vec<FishLocationGroup>,
    #[serde(default)]
    pub price_ranges: Vec<String>,
    #[serde(default)]
    pub weight_ranges: Vec<String>,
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
    pub close_minimize: bool,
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
            close_minimize: false,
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