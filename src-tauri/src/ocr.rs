use image::RgbImage;
use crate::model::FishCatalogEntry;
use rapidocr_core::{
    config::PipelineConfig,
    model::{model_set_by_name, ModelCache, ModelDownloadMode, DEFAULT_MODEL_SET_NAME},
    RapidOcr,
};
use regex::{Regex, RegexBuilder};
use std::collections::{HashMap, HashSet};
use std::path::PathBuf;
use std::sync::Mutex;

#[derive(Clone, Debug)]
pub struct CatchData {
    pub name: String,
    pub canonical_name: String,
    pub weight: f64,
    pub quality: String,
}

pub struct OcrEngine {
    engine: Mutex<Option<RapidOcr>>,
    models_dir: PathBuf,
    resource_root: PathBuf,
    fish_names_list: Vec<String>,
    fish_names_set: HashSet<String>,
    variant_map: HashMap<String, String>,
    alias_map: HashMap<String, String>,
    fish_catalog: Vec<FishCatalogEntry>,
    corrections: HashMap<String, String>,
}

impl OcrEngine {
    pub fn new(resource_root: PathBuf) -> Self {
        let models_dir = crate::model::data_dir().join("models");
        let _ = std::fs::create_dir_all(&models_dir);
        let mut fish_names_list: Vec<String> = Vec::new();
        let mut fish_names_set: HashSet<String> = HashSet::new();
        let mut variant_map: HashMap<String, String> = HashMap::new();
        let mut alias_map: HashMap<String, String> = HashMap::new();
        let mut fish_catalog: Vec<FishCatalogEntry> = Vec::new();
        let mut hidden_aliases: HashMap<String, Vec<String>> = HashMap::new();
        if let Ok(txt) = std::fs::read_to_string(resource_root.join("fish.json")) {
            if let Ok(v) = serde_json::from_str::<serde_json::Value>(&txt) {
                if let Some(arr) = v.as_array() {
                    for item in arr {
                        let Some(name) = item.get("name").and_then(|x| x.as_str()).map(|s| s.trim()) else { continue };
                        if name.is_empty() {
                            continue;
                        }
                        let alias = item.get("alias").and_then(|x| x.as_str()).map(|s| s.trim()).unwrap_or("");
                        let resolved = if alias.is_empty() { name.to_string() } else { alias.to_string() };
                        let rarity = item
                            .get("rarity_level")
                            .and_then(|x| x.as_u64())
                            .unwrap_or(1)
                            .clamp(1, 6) as u8;
                        let visible = item.get("show_in_pokedex").and_then(|x| x.as_bool()).unwrap_or(true);
                        if !visible {
                            if !alias.is_empty() {
                                hidden_aliases.entry(resolved.clone()).or_default().push(name.to_string());
                            }
                        } else if let Ok(mut entry) = serde_json::from_value::<FishCatalogEntry>(item.clone()) {
                            entry.name = name.to_string();
                            entry.name_tw = entry.name_tw.trim().to_string();
                            entry.rarity_level = rarity;
                            fish_catalog.push(entry);
                        }
                        if resolved != name {
                            alias_map.insert(name.to_string(), resolved.clone());
                        }
                        let mut variants = vec![name.to_string()];
                        if let Some(tw) = item.get("name_tw").and_then(|x| x.as_str()).map(|s| s.trim()) {
                            if !tw.is_empty() {
                                variants.push(tw.to_string());
                            }
                        }
                        if let Some(en) = item.get("name_en").and_then(|x| x.as_str()).map(|s| s.trim()) {
                            if !en.is_empty() {
                                variants.push(en.to_string());
                                let lower = en.to_lowercase();
                                if lower != en {
                                    variants.push(lower);
                                }
                            }
                        }
                        for var in variants {
                            if fish_names_set.insert(var.clone()) {
                                fish_names_list.push(var.clone());
                            }
                            variant_map.insert(var, resolved.clone());
                        }
                    }
                }
            }
        }
        for entry in &mut fish_catalog {
            if let Some(aliases) = hidden_aliases.get(&entry.name) {
                entry.aliases = aliases.clone();
            }
        }
        let mut corrections = HashMap::new();
        if let Ok(txt) = std::fs::read_to_string(resource_root.join("fish_name_ocr_corrections.json")) {
            if let Ok(v) = serde_json::from_str::<serde_json::Value>(&txt) {
                if let Some(obj) = v.as_object() {
                    for (k, val) in obj {
                        if let Some(s) = val.as_str() {
                            corrections.insert(k.trim().to_string(), s.trim().to_string());
                        }
                    }
                }
            }
        }
        Self {
            engine: Mutex::new(None),
            models_dir,
            resource_root,
            fish_names_list,
            fish_names_set,
            variant_map,
            alias_map,
            fish_catalog,
            corrections,
        }
    }

    pub fn fish_catalog(&self) -> Vec<FishCatalogEntry> {
        self.fish_catalog.clone()
    }

    fn sync_bundled_models(&self) {
        let bundled_models = self.resource_root.join("models");
        let Ok(entries) = std::fs::read_dir(&bundled_models) else { return };
        for entry in entries.flatten() {
            let src = entry.path();
            let Some(name) = entry.file_name().to_str().map(|s| s.to_string()) else { continue };
            if name.starts_with('.') || !src.is_file() {
                continue;
            }
            let dst = self.models_dir.join(&name);
            if src == dst {
                continue;
            }
            // Sync bundled models so stale/corrupted cached files are repaired automatically.
            // Compare sizes first to avoid needless full reads, then bytes to catch same-size damage.
            let needs_copy = match (std::fs::metadata(&src), std::fs::metadata(&dst)) {
                (Ok(s), Ok(d)) => {
                    if s.len() != d.len() {
                        true
                    } else {
                        match (std::fs::read(&src), std::fs::read(&dst)) {
                            (Ok(src_bytes), Ok(dst_bytes)) => src_bytes != dst_bytes,
                            _ => false,
                        }
                    }
                }
                (Ok(_), Err(_)) => true,
                _ => false,
            };
            if needs_copy {
                let _ = std::fs::copy(&src, &dst);
            }
        }
    }

    pub fn ensure_engine(&self) -> Result<(), String> {
        let mut guard = self.engine.lock().unwrap();
        if guard.is_some() {
            return Ok(());
        }
        self.sync_bundled_models();
        let started = std::time::Instant::now();
        let set_name = std::env::var("RAPIDOCR_MODEL_SET").unwrap_or_else(|_| DEFAULT_MODEL_SET_NAME.to_string());
        let model_set = model_set_by_name(&set_name)
            .ok_or_else(|| format!("未知 OCR 模型集: {set_name}"))?;
        let pipeline = PipelineConfig::without_cls();
        let cache = ModelCache::new(&self.models_dir);
        cache
            .ensure_model_set_for_pipeline(model_set, pipeline, ModelDownloadMode::Missing)
            .map_err(|e| format!("OCR 模型准备失败: {e}"))?;
        let cfg = cache.config_for(model_set).with_pipeline(pipeline);
        let ocr = RapidOcr::from_config(cfg).map_err(|e| format!("OCR 引擎初始化失败: {e}"))?;
        let _ = started;
        *guard = Some(ocr);
        Ok(())
    }

    pub fn warm_up(&self) -> Result<(), String> {
        self.ensure_engine()?;
        let mut guard = self.engine.lock().unwrap();
        if let Some(ocr) = guard.as_mut() {
            let img = RgbImage::from_pixel(725, 150, image::Rgb([0, 0, 0]));
            let _ = ocr.run_image(&img);
        }
        Ok(())
    }

    pub fn resolve_fish_name(&self, raw: &str) -> String {
        let n = raw.trim();
        if let Some(v) = self.variant_map.get(n) {
            return v.trim().to_string();
        }
        if let Some(v) = self.alias_map.get(n) {
            return v.trim().to_string();
        }
        n.to_string()
    }

    fn candidate_names(&self, raw: &str) -> Vec<String> {
        let mut out = Vec::new();
        let mut seen = HashSet::new();
        let mut push = |out: &mut Vec<String>, s: String| {
            let s = s.trim().to_string();
            if !s.is_empty() && seen.insert(s.clone()) {
                out.push(s);
            }
        };
        push(&mut out, raw.to_string());
        let cjk: String = raw.chars().filter(|c| ('\u{4e00}'..='\u{9fa5}').contains(c)).collect();
        push(&mut out, cjk);
        let ascii = normalize_ascii_words(raw);
        push(&mut out, ascii.clone());
        if !ascii.is_empty() {
            push(&mut out, ascii.replace(' ', ""));
        }
        let snapshot = out.clone();
        for v in snapshot {
            for (src, dst) in &self.corrections {
                if v.contains(src.as_str()) {
                    push(&mut out, dst.clone());
                }
            }
        }
        out
    }

    fn find_fish_name_in_text(&self, full_text: &str) -> Option<(String, String)> {
        let ascii_norm = normalize_ascii_words(full_text);
        let ascii_spaced = format!(" {} ", ascii_norm);
        let ascii_compact = ascii_norm.replace(' ', "");
        let cjk_compact: String = full_text.chars().filter(|c| is_cjk(*c)).collect();
        let mut best: Option<(String, String)> = None;
        for variant in &self.fish_names_list {
            let is_ascii_name = variant.chars().any(|c| c.is_ascii_alphabetic());
            let matched = if is_ascii_name {
                let norm = normalize_ascii_words(variant);
                if norm.is_empty() {
                    false
                } else if ascii_spaced.contains(&format!(" {} ", norm)) {
                    true
                } else {
                    let compact = norm.replace(' ', "");
                    compact.len() >= 4 && ascii_compact.contains(&compact)
                }
            } else {
                cjk_compact.contains(variant.as_str())
            };
            if matched {
                let len = variant.chars().count();
                if best.as_ref().map(|(v, _)| len > v.chars().count()).unwrap_or(true) {
                    best = Some((variant.clone(), self.resolve_fish_name(variant)));
                }
            }
        }
        best
    }

    fn best_match(&self, candidates: &[String]) -> Option<(String, f64)> {
        let mut best: Option<(String, f64)> = None;
        for cand in candidates {
            if self.fish_names_set.contains(cand) {
                return Some((cand.clone(), 100.0));
            }
            for name in &self.fish_names_list {
                let score = similarity(cand, name) * 100.0;
                if score >= 60.0 {
                    if best.as_ref().map(|(_, s)| score > *s).unwrap_or(true) {
                        best = Some((name.clone(), score));
                    }
                }
            }
        }
        best
    }

    pub fn parse_catch_text(&self, raw_text: &str, log: &dyn Fn(String)) -> Option<CatchData> {
        let mut full_text = raw_text.replace('\r', " ").replace('\n', " ");
        let lower_full = full_text.to_lowercase();
        let is_new_record = ["新纪录", "新记录", "新紀錄"].iter().any(|p| full_text.contains(p))
            || lower_full.contains("new record");
        if is_new_record {
            log("检测到新纪录！".into());
        }
        for p in ["新纪录", "新记录", "新紀錄"] {
            full_text = full_text.replace(p, " ");
        }
        if let Ok(re) = RegexBuilder::new(r"(?i)\bnew\s+record\b").build() {
            full_text = re.replace_all(&full_text, " ").to_string();
        }
        let has_prefix = full_text.contains("你钓到了")
            || full_text.contains("你釣到了")
            || lower_full.contains("you caught")
            || lower_full.contains("you reeled in");
        let mut weight = 0.0f64;
        let weight_re = Regex::new(r"(?i)(\d+(?:\.\d+)?)\s*(?:千克|公斤|kg)").unwrap();
        if let Some(cap) = weight_re.captures(&full_text) {
            if let Some(m) = cap.get(0) {
                weight = cap.get(1).and_then(|x| x.as_str().parse::<f64>().ok()).unwrap_or(0.0);
                full_text = full_text.replace(m.as_str(), " ");
            }
        }
        if !has_prefix && weight == 0.0 {
            log("OCR结果不包含关键字，判定为钓鱼失败。".into());
        }

        let (quality, quality_alias) = find_quality_in_text(&full_text);
        if let Some(alias) = quality_alias.as_deref() {
            full_text = remove_phrase(&full_text, alias);
        }
        for kw in ["首次捕获", "首次捕獲", "首次"] {
            full_text = full_text.replace(kw, " ");
        }

        // 直接在 OCR 文本中查找目录里的鱼名（简体 / 繁体 / 英文），不依赖弹窗文案顺序。
        if let Some((matched_name, canonical)) = self.find_fish_name_in_text(raw_text) {
            log(format!("解析结果 -> 鱼名: '{}', 品质: '{}', 重量: {}", canonical, quality, weight));
            return Some(CatchData {
                name: matched_name,
                canonical_name: canonical,
                weight,
                quality,
            });
        }

        // 目录未直接命中时，用残余文本做模糊匹配兜底。
        let mut rest = full_text.trim().to_string();
        for prefix in ["你钓到了", "你釣到了"] {
            if let Some(idx) = rest.find(prefix) {
                rest = rest[idx + prefix.len()..].trim().to_string();
            }
        }
        if let Ok(re) = RegexBuilder::new(r"(?i)\b(?:you\s+(?:have\s+)?caught|you\s+reeled\s+in|caught|reeled\s+in)\b").build() {
            rest = re.replace_all(&rest, " ").to_string();
        }
        if let Ok(re) = RegexBuilder::new(r"(?i)^\s*(?:a|an|the)\s+").build() {
            rest = re.replace(&rest, "").to_string();
        }
        if let Ok(re) = RegexBuilder::new(r"(?i)\b(?:weight|quality|rarity)\b").build() {
            rest = re.replace_all(&rest, " ").to_string();
        }
        let has_cjk = rest.chars().any(is_cjk);
        let raw_fish_name = if has_cjk {
            rest.chars()
                .filter(|c| !matches!(c, ' ' | '(' | ')' | '（' | '）' | ':' | '：' | '，' | ',' | '!' | '！' | '。' | '.'))
                .collect::<String>()
                .trim()
                .to_string()
        } else {
            rest.trim().trim_matches(|c: char| !c.is_alphanumeric()).to_string()
        };
        let mut fish_name = raw_fish_name.clone();
        let candidates = self.candidate_names(&fish_name);
        if let Some((matched, score)) = self.best_match(&candidates) {
            if matched != fish_name {
                log(format!("鱼名校正: '{}' -> '{}' (score={:.1})", fish_name, matched, score));
            }
            fish_name = matched;
        } else if !fish_name.is_empty() {
            let re_cn = Regex::new(r"[^\u{4e00}-\u{9fa5}0-9]+$").unwrap();
            if Regex::new(r"[\u{4e00}-\u{9fa5}]").unwrap().is_match(&fish_name) {
                fish_name = re_cn.replace(&fish_name, "").to_string();
            } else {
                let clean = normalize_ascii_words(&fish_name);
                fish_name = if clean.len() >= 2 { clean } else { String::new() };
            }
        }
        let fish_name = fish_name.trim().to_string();
        if fish_name.is_empty() {
            log(format!("无法从 '{}' 中解析出鱼名。", raw_text));
            return None;
        }
        let canonical = self.resolve_fish_name(&fish_name);
        log(format!("解析结果 -> 鱼名: '{}', 品质: '{}', 重量: {}", fish_name, quality, weight));
        Some(CatchData {
            canonical_name: canonical,
            name: fish_name,
            weight,
            quality,
        })
    }

    pub fn validate_catch_name(&self, data: &CatchData) -> Result<(), String> {
        let resolved = if !data.name.trim().is_empty() { data.name.trim() } else { data.canonical_name.trim() };
        if resolved.is_empty() {
            return Err("未解析出有效鱼名".into());
        }
        let mut valid: HashSet<String> = self.fish_names_set.clone();
        for v in self.variant_map.values() {
            valid.insert(v.trim().to_string());
        }
        if !valid.is_empty() && !valid.contains(resolved) {
            return Err(format!("识别结果 '{}' 不在鱼名列表中", data.name));
        }
        Ok(())
    }

    pub fn recognize_catch_frames(&self, frames: &[RgbImage], log: &dyn Fn(String)) -> Option<CatchData> {
        if frames.is_empty() {
            return None;
        }
        if let Err(e) = self.ensure_engine() {
            log(format!("后台渔获处理异常: {e}"));
            return None;
        }
        let mut guard = self.engine.lock().unwrap();
        let ocr = guard.as_mut()?;
        let total = frames.len();
        for (idx, img) in frames.iter().enumerate() {
            let res = match ocr.run_image(img) {
                Ok(out) => out,
                Err(e) => {
                    log(format!("OCR frame {}/{}: error: {e}", idx + 1, total));
                    continue;
                }
            };
            if res.lines.is_empty() {
                log(format!("OCR frame {}/{}: no text detected.", idx + 1, total));
                continue;
            }
            let text: String = res.lines.iter().map(|l| l.text.as_str()).collect::<Vec<_>>().join(" ");
            log(format!("OCR raw text (frame {}): {}", idx + 1, text));
            if let Some(data) = self.parse_catch_text(&text, log) {
                match self.validate_catch_name(&data) {
                    Ok(()) => return Some(data),
                    Err(e) => {
                        // 弹窗刚出现时某一帧可能只识别出残缺文字（例如鱼名被误识别为 "C5"）。
                        // 名称校验不通过时继续尝试后续缓存帧，不要直接丢弃整次识别。
                        log(format!("渔获名称校验失败，已忽略本次识别结果: {e}"));
                        continue;
                    }
                }
            }
        }
        log("OCR failed on all cached frames.".into());
        None
    }

    /// 检查画面中是否出现游戏原生的满桶提示“鱼桶满了，无法钓鱼”。
    pub fn detect_bucket_full(&self, img: &RgbImage) -> Result<bool, String> {
        self.ensure_engine()?;
        let mut guard = self.engine.lock().unwrap();
        let Some(ocr) = guard.as_mut() else {
            return Ok(false);
        };
        let res = ocr.run_image(img).map_err(|e| format!("OCR 识别失败: {e}"))?;
        let text: String = res.lines.iter().map(|l| l.text.as_str()).collect::<Vec<_>>().join("");
        Ok(is_bucket_full_text(&text))
    }
}

fn is_bucket_full_text(text: &str) -> bool {
    let normalized: String = text
        .chars()
        .filter(|c| {
            !c.is_whitespace()
                && !matches!(
                    c,
                    '，' | ',' | '。' | '.' | '！' | '!' | '：' | ':' | '；' | ';' | '、' | '"' | '“' | '”' | '…' | '—' | '-'
                )
        })
        .map(|c| match c {
            '魚' => '鱼',
            '滿' => '满',
            '無' => '无',
            '釣' => '钓',
            _ => c,
        })
        .collect();
    normalized.contains("鱼桶满")
        || (normalized.contains("鱼桶") && normalized.contains("无法钓"))
        || (normalized.contains("满") && normalized.contains("无法钓"))
        || {
            let lower = normalized.to_lowercase();
            lower.contains("bucket")
                && (lower.contains("full") || lower.contains("cannot fish") || lower.contains("can't fish"))
        }
}

fn is_cjk(c: char) -> bool {
    matches!(c, '\u{4e00}'..='\u{9fa5}')
}

fn normalize_ascii_words(text: &str) -> String {
    let mut out = String::new();
    let mut pending_space = false;
    for ch in text.chars() {
        if ch.is_ascii_alphanumeric() {
            if pending_space && !out.is_empty() {
                out.push(' ');
            }
            pending_space = false;
            out.push(ch.to_ascii_lowercase());
        } else {
            pending_space = true;
        }
    }
    out
}

fn remove_phrase(text: &str, phrase: &str) -> String {
    if phrase.is_empty() {
        return text.to_string();
    }
    if phrase.is_ascii() {
        let pat = format!(r"(?i)\b{}\b", regex::escape(phrase));
        if let Ok(re) = RegexBuilder::new(&pat).build() {
            return re.replace_all(text, " ").to_string();
        }
        return text.to_string();
    }
    text.replace(phrase, " ")
}

fn find_quality_in_text(text: &str) -> (String, Option<String>) {
    let cjk_compact: String = text.chars().filter(|c| is_cjk(*c)).collect();
    const CN: &[(&str, &str)] = &[
        ("标准", "标准"),
        ("標準", "标准"),
        ("普通", "标准"),
        ("常见", "标准"),
        ("常見", "标准"),
        ("非凡", "非凡"),
        ("不寻常", "非凡"),
        ("不尋常", "非凡"),
        ("稀有", "稀有"),
        ("稀少", "稀有"),
        ("史诗", "史诗"),
        ("史詩", "史诗"),
        ("传说", "传奇"),
        ("傳說", "传奇"),
        ("传奇", "传奇"),
        ("傳奇", "传奇"),
    ];
    for (alias, canonical) in CN {
        if cjk_compact.contains(alias) {
            return (canonical.to_string(), Some(alias.to_string()));
        }
    }
    let ascii_spaced = format!(" {} ", normalize_ascii_words(text));
    const EN: &[(&str, &str)] = &[
        ("standard", "标准"),
        ("common", "标准"),
        ("uncommon", "非凡"),
        ("rare", "稀有"),
        ("epic", "史诗"),
        ("legendary", "传奇"),
        ("mythic", "传奇"),
    ];
    for (alias, canonical) in EN {
        if ascii_spaced.contains(&format!(" {} ", alias)) {
            return (canonical.to_string(), Some(alias.to_string()));
        }
    }
    ("标准".to_string(), None)
}

fn similarity(a: &str, b: &str) -> f64 {
    let av: Vec<char> = a.chars().collect();
    let bv: Vec<char> = b.chars().collect();
    let max_len = av.len().max(bv.len());
    if max_len == 0 {
        return 1.0;
    }
    let mut prev: Vec<usize> = (0..=bv.len()).collect();
    for (i, ca) in av.iter().enumerate() {
        let mut cur = vec![i + 1];
        for (j, cb) in bv.iter().enumerate() {
            let cost = if ca == cb { 0 } else { 1 };
            cur.push((prev[j + 1] + 1).min(cur[j] + 1).min(prev[j] + cost));
        }
        prev = cur;
    }
    let dist = prev[bv.len()];
    1.0 - dist as f64 / max_len as f64
}
#[cfg(test)]
mod bucket_full_tests {
    use super::is_bucket_full_text;

    #[test]
    fn detects_bucket_full_message() {
        assert!(is_bucket_full_text("鱼桶满了，无法钓鱼"));
        assert!(is_bucket_full_text("魚桶滿了，無法釣魚"));
        assert!(is_bucket_full_text("提示：鱼桶满了 无法钓鱼"));
        assert!(is_bucket_full_text("鱼桶 满了\n无法钓"));
        assert!(!is_bucket_full_text("鱼饵 3"));
        assert!(!is_bucket_full_text("当前无法钓鱼"));
        assert!(!is_bucket_full_text("钓到鱼: 辐射鲈"));
    }
}