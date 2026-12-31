use crate::model::{
    local_date_key, normalize_quality, CatchHistory, FishCatalogEntry, QUALITY_ORDER,
};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, HashMap, HashSet};

#[derive(Clone, Debug, Default, Deserialize)]
pub struct CodexFilters {
    #[serde(rename = "type", default)]
    pub rod_types: Vec<String>,
    #[serde(default)]
    pub location: Vec<String>,
    #[serde(default)]
    pub time: Vec<String>,
    #[serde(default)]
    pub weather: Vec<String>,
    #[serde(default)]
    pub season: Vec<String>,
    #[serde(default)]
    pub rarity: Vec<String>,
}

impl CodexFilters {
    fn as_set(values: &[String]) -> HashSet<&str> {
        values.iter().map(|v| v.as_str()).collect()
    }

    fn is_empty(&self) -> bool {
        self.rod_types.is_empty()
            && self.location.is_empty()
            && self.time.is_empty()
            && self.weather.is_empty()
            && self.season.is_empty()
            && self.rarity.is_empty()
    }
}

#[derive(Clone, Debug, Default, Deserialize)]
pub struct CodexQuery {
    #[serde(default)]
    pub date: String,
    #[serde(default)]
    pub search: String,
    #[serde(default)]
    pub filters: CodexFilters,
}

#[derive(Clone, Debug, Serialize)]
pub struct CodexEntryView {
    pub fish: FishCatalogEntry,
    pub count: u32,
    pub caught: bool,
    pub qualities: Vec<String>,
    pub quality_counts: BTreeMap<String, u32>,
    pub max_weight: f64,
    /// 按日期查看时，该条目对应的鱼获品质（没有品质记录时为空）
    #[serde(skip_serializing_if = "Option::is_none")]
    pub quality: Option<String>,
    /// 当天第一次钓到该鱼（该品质）的时间，用于单日视图按实际钓获时间排序
    #[serde(skip_serializing_if = "Option::is_none")]
    pub caught_at: Option<String>,
}

#[derive(Clone, Debug, Serialize)]
pub struct CodexStatsView {
    pub label1: String,
    pub value1: String,
    pub label2: String,
    pub value2: String,
}

#[derive(Clone, Debug, Serialize)]
pub struct QualityCountView {
    pub quality: String,
    pub count: u32,
}

#[derive(Clone, Debug, Serialize)]
pub struct CodexDaySummaryView {
    pub total_count: u32,
    pub quality_known: u32,
    pub unknown_count: u32,
    pub qualities: Vec<QualityCountView>,
}

#[derive(Clone, Debug, Serialize)]
pub struct CodexView {
    pub is_day_view: bool,
    pub date: String,
    pub date_label: String,
    pub today: String,
    pub stats: CodexStatsView,
    pub entries: Vec<CodexEntryView>,
    pub day_summary: Option<CodexDaySummaryView>,
    pub day_entry_count: usize,
    pub day_total_count: u32,
    pub has_day_records: bool,
}

#[derive(Clone, Debug, Serialize)]
pub struct CodexFilterOptions {
    #[serde(rename = "type")]
    pub rod_types: Vec<String>,
    pub location: Vec<String>,
    pub time: Vec<String>,
    pub weather: Vec<String>,
    pub season: Vec<String>,
    pub rarity: Vec<String>,
}

#[derive(Clone, Debug, Serialize)]
pub struct CodexFishDetail {
    pub fish: FishCatalogEntry,
    pub selected_qualities: Vec<String>,
    pub recorded_qualities: Vec<String>,
    pub day_entry: Option<CodexEntryView>,
    pub total_count: u32,
    pub global_max_weight: f64,
    pub max_weight: f64,
    pub has_override: bool,
    pub is_lit: bool,
    pub all_unlocked: bool,
}

struct CatalogIndex<'a> {
    by_name: HashMap<String, &'a FishCatalogEntry>,
    alias_to_name: HashMap<String, String>,
}

impl<'a> CatalogIndex<'a> {
    fn new(catalog: &'a [FishCatalogEntry]) -> Self {
        let mut by_name = HashMap::new();
        let mut alias_to_name = HashMap::new();
        for fish in catalog {
            by_name.insert(fish.name.clone(), fish);
            alias_to_name.insert(fish.name.clone(), fish.name.clone());
            let tw = fish.name_tw.trim();
            if !tw.is_empty() {
                alias_to_name.insert(tw.to_string(), fish.name.clone());
            }
            let en = fish.name_en.trim();
            if !en.is_empty() {
                alias_to_name.insert(en.to_string(), fish.name.clone());
                alias_to_name.insert(en.to_lowercase(), fish.name.clone());
            }
            for alias in &fish.aliases {
                let alias = alias.trim();
                if !alias.is_empty() {
                    alias_to_name.insert(alias.to_string(), fish.name.clone());
                }
            }
        }
        Self { by_name, alias_to_name }
    }

    fn resolve(&self, raw: &str) -> String {
        let key = raw.trim();
        self.alias_to_name
            .get(key)
            .cloned()
            .unwrap_or_else(|| key.to_string())
    }
}

fn normalize_qualities(list: &[String]) -> Vec<String> {
    let mut out: Vec<String> = list
        .iter()
        .filter_map(|q| normalize_quality(q).map(|s| s.to_string()))
        .collect();
    out.sort_by_key(|q| QUALITY_ORDER.iter().position(|x| *x == q).unwrap_or(99));
    out.dedup();
    out
}

fn lookup_alias_value<'a, T>(
    map: &'a BTreeMap<String, T>,
    name: &str,
    index: &CatalogIndex,
) -> Option<&'a T> {
    if let Some(value) = map.get(name) {
        return Some(value);
    }
    map.iter()
        .find(|(key, _)| index.resolve(key) == name)
        .map(|(_, value)| value)
}

fn recorded_qualities_by_fish(
    history: &CatchHistory,
    index: &CatalogIndex,
) -> (HashMap<String, Vec<String>>, HashSet<String>) {
    let mut map: HashMap<String, Vec<String>> = HashMap::new();
    let mut overridden: HashSet<String> = HashSet::new();
    for (raw, list) in &history.selected_qualities {
        let name = index.resolve(raw);
        overridden.insert(name.clone());
        let entry = map.entry(name).or_default();
        entry.extend(normalize_qualities(list));
    }
    for list in map.values_mut() {
        *list = normalize_qualities(list);
    }
    (map, overridden)
}

fn catch_totals(history: &CatchHistory, index: &CatalogIndex) -> HashMap<String, u32> {
    let mut totals: HashMap<String, u32> = HashMap::new();
    for day in history.days.values() {
        for (raw, count) in &day.counts {
            if *count == 0 {
                continue;
            }
            let name = index.resolve(raw);
            *totals.entry(name).or_insert(0) += *count;
        }
    }
    totals
}

fn ensure_day_entry<'a>(
    name: &str,
    quality: Option<&str>,
    order: &mut Vec<(String, Option<String>)>,
    map: &'a mut HashMap<(String, Option<String>), CodexEntryView>,
    index: &CatalogIndex,
) -> &'a mut CodexEntryView {
    let key = (name.to_string(), quality.map(|q| q.to_string()));
    if !map.contains_key(&key) {
        order.push(key.clone());
        let fish = index
            .by_name
            .get(name)
            .map(|f| (*f).clone())
            .unwrap_or_else(|| FishCatalogEntry {
                name: name.to_string(),
                rarity_level: 1,
                ..Default::default()
            });
        map.insert(
            key.clone(),
            CodexEntryView {
                fish,
                count: 0,
                caught: true,
                qualities: Vec::new(),
                quality_counts: BTreeMap::new(),
                max_weight: 0.0,
                quality: quality.map(|q| q.to_string()),
                caught_at: None,
            },
        );
    }
    map.get_mut(&key).unwrap()
}

fn day_entries(
    history: &CatchHistory,
    date: &str,
    index: &CatalogIndex,
) -> Vec<CodexEntryView> {
    let Some(day) = history.days.get(date) else {
        return Vec::new();
    };
    // 汇总别名到标准鱼名，避免同一鱼不同叫法被拆成多张卡
    let mut totals: BTreeMap<String, u32> = BTreeMap::new();
    for (raw, count) in &day.counts {
        let name = index.resolve(raw);
        *totals.entry(name).or_insert(0) += *count;
    }
    let mut qcounts: BTreeMap<String, BTreeMap<String, u32>> = BTreeMap::new();
    for (raw, qmap) in &day.qualities {
        let name = index.resolve(raw);
        let target = qcounts.entry(name).or_default();
        for (q, count) in qmap {
            if *count == 0 {
                continue;
            }
            if let Some(nq) = normalize_quality(q) {
                *target.entry(nq.to_string()).or_insert(0) += *count;
            }
        }
    }
    let mut day_max: BTreeMap<String, f64> = BTreeMap::new();
    for (raw, weight) in &day.max_weights {
        let name = index.resolve(raw);
        let entry = day_max.entry(name).or_insert(0.0);
        if weight.is_finite() && *weight > *entry {
            *entry = *weight;
        }
    }
    let mut quality_max: BTreeMap<String, BTreeMap<String, f64>> = BTreeMap::new();
    for (raw, qmap) in &day.quality_max_weights {
        let name = index.resolve(raw);
        let target = quality_max.entry(name).or_default();
        for (q, weight) in qmap {
            if let Some(nq) = normalize_quality(q) {
                if weight.is_finite() && *weight > 0.0 {
                    let entry = target.entry(nq.to_string()).or_insert(0.0);
                    if *weight > *entry {
                        *entry = *weight;
                    }
                }
            }
        }
    }
    let mut names: std::collections::BTreeSet<String> = std::collections::BTreeSet::new();
    names.extend(totals.keys().cloned());
    names.extend(qcounts.keys().cloned());
    // 记录每条鱼（每个品质）当天第一次被钓上的时间与事件序号，按实际钓获顺序排序。
    let mut first_catch: HashMap<(String, Option<String>), (String, usize)> = HashMap::new();
    for (idx, event) in day.catches.iter().enumerate() {
        let time = event.time.trim();
        if time.is_empty() {
            continue;
        }
        let name = index.resolve(&event.fish);
        let quality = event
            .quality
            .as_deref()
            .and_then(normalize_quality)
            .map(|q| q.to_string());
        let key = (name, quality);
        let candidate = (time.to_string(), idx);
        if first_catch
            .get(&key)
            .map(|current| &candidate < current)
            .unwrap_or(true)
        {
            first_catch.insert(key, candidate);
        }
    }
    let mut order: Vec<(String, Option<String>)> = Vec::new();
    let mut map: HashMap<(String, Option<String>), CodexEntryView> = HashMap::new();

    for name in names {
        let total = totals.get(&name).copied().unwrap_or(0);
        let qmap = qcounts.get(&name).cloned().unwrap_or_default();
        let q_total: u32 = qmap.values().sum();
        let fish_max = day_max.get(&name).copied().unwrap_or(0.0);
        let qmax = quality_max.get(&name).cloned().unwrap_or_default();
        let single_quality = qmap.len() == 1;
        for q in QUALITY_ORDER.iter().copied() {
            let count = qmap.get(q).copied().unwrap_or(0);
            if count == 0 {
                continue;
            }
            let entry = ensure_day_entry(&name, Some(q), &mut order, &mut map, index);
            entry.count += count;
            *entry.quality_counts.entry(q.to_string()).or_insert(0) += count;
            let weight = qmax
                .get(q)
                .copied()
                .filter(|w| *w > 0.0)
                .or_else(|| if single_quality { Some(fish_max) } else { None })
                .unwrap_or(0.0);
            entry.max_weight = weight;
        }
        let unknown = total.saturating_sub(q_total);
        if unknown > 0 {
            let entry = ensure_day_entry(&name, None, &mut order, &mut map, index);
            entry.count += unknown;
            if qmap.is_empty() {
                entry.max_weight = fish_max;
            }
        }
    }
    // 有实际钓获时间的按时间先后排；旧数据没有时间记录的按鱼名、品质稳定排列。
    order.sort_by(|a, b| {
        let time_order = match (first_catch.get(a), first_catch.get(b)) {
            (Some(ca), Some(cb)) => ca.cmp(cb),
            (Some(_), None) => std::cmp::Ordering::Less,
            (None, Some(_)) => std::cmp::Ordering::Greater,
            (None, None) => std::cmp::Ordering::Equal,
        };
        if time_order != std::cmp::Ordering::Equal {
            return time_order;
        }
        a.0.cmp(&b.0).then_with(|| {
            let qa = a
                .1
                .as_deref()
                .and_then(|q| QUALITY_ORDER.iter().position(|x| *x == q))
                .unwrap_or(QUALITY_ORDER.len());
            let qb = b
                .1
                .as_deref()
                .and_then(|q| QUALITY_ORDER.iter().position(|x| *x == q))
                .unwrap_or(QUALITY_ORDER.len());
            qa.cmp(&qb)
        })
    });
    order
        .into_iter()
        .filter_map(|key| {
            let caught_at = first_catch.get(&key).map(|(time, _)| time.clone());
            map.remove(&key).map(|mut entry| {
                entry.caught_at = caught_at;
                entry
            })
        })
        .map(|mut entry| {
            entry.qualities = entry.quality_counts.keys().cloned().collect();
            entry.qualities.sort_by_key(|q| {
                QUALITY_ORDER.iter().position(|x| *x == q).unwrap_or(99)
            });
            if entry.count == 0 && !entry.quality_counts.is_empty() {
                entry.count = entry.quality_counts.values().sum();
            }
            entry
        })
        .filter(|e| e.count > 0 || !e.qualities.is_empty())
        .collect()
}

fn all_entries(
    history: &CatchHistory,
    catalog: &[FishCatalogEntry],
    index: &CatalogIndex,
) -> (Vec<CodexEntryView>, usize, usize) {
    let totals = catch_totals(history, index);
    let (recorded, overridden) = recorded_qualities_by_fish(history, index);
    let mut entries = Vec::with_capacity(catalog.len());
    let mut collected_species = 0usize;
    let mut quality_count = 0usize;
    for fish in catalog {
        let count = totals.get(&fish.name).copied().unwrap_or(0);
        let qualities = recorded.get(&fish.name).cloned().unwrap_or_default();
        let max_weight = lookup_alias_value(&history.max_weights, &fish.name, index)
            .copied()
            .filter(|v| v.is_finite() && *v > 0.0)
            .unwrap_or(0.0);
        let caught = !qualities.is_empty() || (count > 0 && !overridden.contains(&fish.name));
        if qualities.len() == QUALITY_ORDER.len() {
            collected_species += 1;
        }
        quality_count += qualities.len();
        entries.push(CodexEntryView {
            fish: fish.clone(),
            count,
            caught,
            qualities,
            quality_counts: BTreeMap::new(),
            max_weight,
            quality: None,
            caught_at: None,
        });
    }
    (entries, collected_species, quality_count)
}

fn matches_search(fish: &FishCatalogEntry, search: &str) -> bool {
    let q = search.trim().to_lowercase();
    if q.is_empty() {
        return true;
    }
    let mut parts: Vec<&str> = vec![&fish.name, &fish.name_tw, &fish.name_en, &fish.rod_type];
    parts.extend(fish.aliases.iter().map(|s| s.as_str()));
    for group in &fish.locations {
        parts.extend(group.location.iter().map(|s| s.as_str()));
        for cond in &group.conditions {
            parts.extend(cond.time_of_day.iter().map(|s| s.as_str()));
            parts.extend(cond.weather.iter().map(|s| s.as_str()));
            parts.extend(cond.season.iter().map(|s| s.as_str()));
        }
    }
    parts
        .join(" ")
        .to_lowercase()
        .contains(&q)
}

fn matches_filters(fish: &FishCatalogEntry, filters: &CodexFilters) -> bool {
    let types = CodexFilters::as_set(&filters.rod_types);
    let rarity = CodexFilters::as_set(&filters.rarity);
    let locations = CodexFilters::as_set(&filters.location);
    let times = CodexFilters::as_set(&filters.time);
    let weathers = CodexFilters::as_set(&filters.weather);
    let seasons = CodexFilters::as_set(&filters.season);

    if !types.is_empty() && !types.contains(fish.rod_type.as_str()) {
        return false;
    }
    if !rarity.is_empty()
        && !rarity.contains(fish.rarity_level.max(1).to_string().as_str())
    {
        return false;
    }
    if locations.is_empty() && times.is_empty() && weathers.is_empty() && seasons.is_empty() {
        return true;
    }
    for group in &fish.locations {
        if !locations.is_empty()
            && !group.location.iter().any(|l| locations.contains(l.as_str()))
        {
            continue;
        }
        for cond in &group.conditions {
            let time_ok =
                times.is_empty() || cond.time_of_day.iter().any(|t| times.contains(t.as_str()));
            let weather_ok =
                weathers.is_empty() || cond.weather.iter().any(|w| weathers.contains(w.as_str()));
            let season_ok =
                seasons.is_empty() || cond.season.iter().any(|s| seasons.contains(s.as_str()));
            if time_ok && weather_ok && season_ok {
                return true;
            }
        }
    }
    false
}

fn format_date_label(date: &str) -> String {
    let parts: Vec<&str> = date.split('-').collect();
    if parts.len() == 3 {
        if let (Ok(y), Ok(m), Ok(d)) = (
            parts[0].parse::<u32>(),
            parts[1].parse::<u32>(),
            parts[2].parse::<u32>(),
        ) {
            return format!("{y}年{m}月{d}日");
        }
    }
    date.to_string()
}

pub fn build_codex_view(
    history: &CatchHistory,
    catalog: &[FishCatalogEntry],
    query: &CodexQuery,
) -> CodexView {
    let index = CatalogIndex::new(catalog);
    let today = local_date_key();
    let date = query.date.trim().to_string();
    let is_day_view = !date.is_empty();

    let (mut entries, collected_species, quality_count) = all_entries(history, catalog, &index);
    let mut stats = CodexStatsView {
        label1: "已收录".into(),
        value1: format!("{collected_species}/{}", catalog.len()),
        label2: "品质进度".into(),
        value2: format!("{quality_count}/{}", catalog.len() * QUALITY_ORDER.len()),
    };
    let all_day_entries = if is_day_view {
        day_entries(history, &date, &index)
    } else {
        Vec::new()
    };
    let day_entry_count = all_day_entries.len();
    let day_total_count: u32 = all_day_entries.iter().map(|e| e.count).sum();
    let day_summary = if is_day_view {
        let mut totals: BTreeMap<String, u32> = BTreeMap::new();
        let mut quality_known = 0u32;
        for entry in &all_day_entries {
            for (q, n) in &entry.quality_counts {
                *totals.entry(q.clone()).or_insert(0) += *n;
                quality_known += *n;
            }
        }
        let qualities = QUALITY_ORDER
            .iter()
            .filter_map(|q| {
                let count = totals.get(*q).copied().unwrap_or(0);
                (count > 0).then(|| QualityCountView {
                    quality: (*q).to_string(),
                    count,
                })
            })
            .collect();
        stats = CodexStatsView {
            label1: "当日鱼种".into(),
            value1: all_day_entries
                .iter()
                .map(|e| e.fish.name.as_str())
                .collect::<HashSet<_>>()
                .len()
                .to_string(),
            label2: "当日钓获".into(),
            value2: day_total_count.to_string(),
        };
        entries = all_day_entries.clone();
        Some(CodexDaySummaryView {
            total_count: day_total_count,
            quality_known,
            unknown_count: day_total_count.saturating_sub(quality_known),
            qualities,
        })
    } else {
        None
    };

    let search_active = !query.search.trim().is_empty();
    let filters_active = !query.filters.is_empty();
    if search_active || filters_active {
        entries.retain(|entry| {
            (!search_active || matches_search(&entry.fish, &query.search))
                && (!filters_active || matches_filters(&entry.fish, &query.filters))
        });
    }

    CodexView {
        is_day_view,
        date: date.clone(),
        date_label: if is_day_view { format_date_label(&date) } else { String::new() },
        today,
        stats,
        entries,
        day_summary,
        day_entry_count,
        day_total_count,
        has_day_records: !is_day_view || day_entry_count > 0,
    }
}

pub fn filter_options(catalog: &[FishCatalogEntry]) -> CodexFilterOptions {
    let type_order = [
        "路亚轻竿",
        "路亚重竿",
        "池塘轻竿",
        "池塘重竿",
        "冰钓轻竿",
        "冰钓重竿",
    ];
    let loc_order = ["河中央", "河湾", "岸边", "码头", "沉船", "巨石", "池塘", "冰洞"];
    let mut types: Vec<String> = Vec::new();
    let mut locs: Vec<String> = Vec::new();
    for fish in catalog {
        if !fish.rod_type.is_empty() && !types.contains(&fish.rod_type) {
            types.push(fish.rod_type.clone());
        }
        for group in &fish.locations {
            for loc in &group.location {
                if !locs.contains(loc) {
                    locs.push(loc.clone());
                }
            }
        }
    }
    let order_list = |order: &[&str], existing: Vec<String>| -> Vec<String> {
        let mut out: Vec<String> = order
            .iter()
            .filter(|x| existing.iter().any(|v| v.as_str() == **x))
            .map(|x| (*x).to_string())
            .collect();
        for v in existing {
            if !out.contains(&v) {
                out.push(v);
            }
        }
        out
    };
    CodexFilterOptions {
        rod_types: order_list(&type_order, types),
        location: order_list(&loc_order, locs),
        time: ["凌晨", "清晨", "上午", "下午", "黄昏", "深夜"]
            .iter()
            .map(|s| s.to_string())
            .collect(),
        weather: ["晴天", "雾天", "小雨", "大雨", "小雪", "大雪", "流星雨"]
            .iter()
            .map(|s| s.to_string())
            .collect(),
        season: ["春季", "夏季", "秋季", "冬季"]
            .iter()
            .map(|s| s.to_string())
            .collect(),
        rarity: (1..=6).map(|n| n.to_string()).collect(),
    }
}

pub fn fish_detail(
    history: &CatchHistory,
    catalog: &[FishCatalogEntry],
    fish_name: &str,
    date: &str,
    quality: &str,
) -> Option<CodexFishDetail> {
    let index = CatalogIndex::new(catalog);
    let canonical = index.resolve(fish_name);
    let fish = index.by_name.get(&canonical).map(|f| (*f).clone())?;
    let (recorded, overridden) = recorded_qualities_by_fish(history, &index);
    let selected = recorded.get(&canonical).cloned().unwrap_or_default();
    let total_count = catch_totals(history, &index)
        .get(&canonical)
        .copied()
        .unwrap_or(0);
    let global_max_weight = lookup_alias_value(&history.max_weights, &canonical, &index)
        .copied()
        .filter(|v| v.is_finite() && *v > 0.0)
        .unwrap_or(0.0);
    let is_day_view = !date.trim().is_empty();
    let day_entry = if is_day_view {
        let normalized_q = normalize_quality(quality).map(|q| q.to_string());
        let candidates: Vec<CodexEntryView> = day_entries(history, date.trim(), &index)
            .into_iter()
            .filter(|e| e.fish.name == canonical)
            .collect();
        if let Some(q) = normalized_q {
            candidates
                .iter()
                .find(|e| e.quality.as_deref() == Some(q.as_str()))
                .cloned()
                .or_else(|| candidates.into_iter().next())
        } else if !quality.trim().is_empty() {
            // 未识别品质的按日期条目
            candidates
                .iter()
                .find(|e| e.quality.is_none())
                .cloned()
                .or_else(|| candidates.into_iter().next())
        } else {
            candidates.into_iter().next()
        }
    } else {
        None
    };
    let max_weight = if is_day_view {
        day_entry
            .as_ref()
            .map(|e| e.max_weight)
            .filter(|w| w.is_finite() && *w > 0.0)
            .unwrap_or(0.0)
    } else {
        global_max_weight
    };
    let has_override = overridden.contains(&canonical);
    let is_lit = !selected.is_empty() || (total_count > 0 && !has_override);
    let all_unlocked = selected.len() == QUALITY_ORDER.len();
    Some(CodexFishDetail {
        fish,
        selected_qualities: selected.clone(),
        recorded_qualities: selected,
        day_entry,
        total_count,
        global_max_weight,
        max_weight,
        has_override,
        is_lit,
        all_unlocked,
    })
}

pub fn effective_qualities(
    history: &CatchHistory,
    catalog: &[FishCatalogEntry],
    fish_name: &str,
) -> Vec<String> {
    let index = CatalogIndex::new(catalog);
    let canonical = index.resolve(fish_name);
    let (recorded, _) = recorded_qualities_by_fish(history, &index);
    recorded.get(&canonical).cloned().unwrap_or_default()
}
