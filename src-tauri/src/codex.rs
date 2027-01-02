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
    /// 图鉴分类：fish = 鱼类，other = 其他（特殊物品）
    #[serde(default)]
    pub category: String,
}

const OTHER_FISH_NAMES: &[&str] = &[
    "粉丝虾",
    "狼蛛蟹",
    "金蛙",
    "拳击虾",
    "大师龟",
    "夜明珠",
    "钱袋",
    "奇怪的东西",
    "娃娃鱼",
    "戒指",
    "奇虾",
    "不明化石",
    "不明的机械",
    "抱抱蝾",
    "榴莲龟",
];

pub fn is_other_fish(fish: &FishCatalogEntry) -> bool {
    OTHER_FISH_NAMES.contains(&fish.name.as_str())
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
    #[serde(skip_serializing_if = "Option::is_none")]
    pub label3: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub value3: Option<String>,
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
    pub day_entry: Option<CodexEntryView>,
    pub total_count: u32,
    /// 该鱼各品质的最大重量（品质 -> kg）
    pub quality_max_weights: BTreeMap<String, f64>,
    /// 该鱼各品质的解锁时间（品质 -> YYYY-MM-DD HH:MM:SS）
    pub quality_unlock_times: BTreeMap<String, String>,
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
) -> HashMap<String, Vec<String>> {
    let mut map: HashMap<String, Vec<String>> = HashMap::new();
    for (raw, per_fish) in &history.quality_records {
        let name = index.resolve(raw);
        let entry = map.entry(name).or_default();
        entry.extend(per_fish.keys().cloned());
    }
    for list in map.values_mut() {
        *list = normalize_qualities(list);
    }
    map
}

fn catch_totals(history: &CatchHistory, index: &CatalogIndex) -> HashMap<String, u32> {
    let mut totals: HashMap<String, u32> = HashMap::new();
    for day in history.days.values() {
        for record in &day.records {
            if record.count == 0 {
                continue;
            }
            let name = index.resolve(&record.fish);
            *totals.entry(name).or_insert(0) += record.count;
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
    let mut order: Vec<(String, Option<String>)> = Vec::new();
    let mut map: HashMap<(String, Option<String>), CodexEntryView> = HashMap::new();

    for record in &day.records {
        if record.count == 0 {
            continue;
        }
        let name = index.resolve(&record.fish);
        let quality = record
            .quality
            .as_deref()
            .and_then(normalize_quality)
            .map(|q| q.to_string());
        let entry = ensure_day_entry(&name, quality.as_deref(), &mut order, &mut map, index);
        entry.count = entry.count.saturating_add(record.count);
        if let Some(q) = quality.as_deref() {
            *entry.quality_counts.entry(q.to_string()).or_insert(0) += record.count;
        }
        if record.weight.is_finite() && record.weight > entry.max_weight {
            entry.max_weight = record.weight;
        }
        let time = record.time.trim();
        if !time.is_empty()
            && entry
                .caught_at
                .as_deref()
                .map(|current| time < current)
                .unwrap_or(true)
        {
            entry.caught_at = Some(time.to_string());
        }
    }

    // 当日卡片按当天最早钓到时间排序；没有时间记录的按鱼名、品质稳定排列。
    order.sort_by(|a, b| {
        let ta = map
            .get(a)
            .and_then(|entry| entry.caught_at.as_deref())
            .unwrap_or("");
        let tb = map
            .get(b)
            .and_then(|entry| entry.caught_at.as_deref())
            .unwrap_or("");
        let time_order = match (ta.is_empty(), tb.is_empty()) {
            (true, false) => std::cmp::Ordering::Greater,
            (false, true) => std::cmp::Ordering::Less,
            (false, false) => ta.cmp(tb),
            (true, true) => std::cmp::Ordering::Equal,
        };
        if time_order != std::cmp::Ordering::Equal {
            return time_order;
        }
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
        a.0.cmp(&b.0).then_with(|| qa.cmp(&qb))
    });

    order
        .into_iter()
        .filter_map(|key| map.remove(&key))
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
        .filter(|entry| entry.count > 0 || !entry.qualities.is_empty())
        .collect()
}

fn all_entries(
    history: &CatchHistory,
    catalog: &[FishCatalogEntry],
    index: &CatalogIndex,
) -> (Vec<CodexEntryView>, usize, usize) {
    let totals = catch_totals(history, index);
    let recorded = recorded_qualities_by_fish(history, index);
    let mut entries = Vec::with_capacity(catalog.len());
    let mut collected_species = 0usize;
    let mut quality_count = 0usize;
    for fish in catalog {
        let count = totals.get(&fish.name).copied().unwrap_or(0);
        let qualities = recorded.get(&fish.name).cloned().unwrap_or_default();
        let max_weight = lookup_alias_value(&history.quality_records, &fish.name, index)
            .map(|per_fish| {
                per_fish
                    .values()
                    .map(|rec| if rec.max_weight.is_finite() && rec.max_weight > 0.0 { rec.max_weight } else { 0.0 })
                    .fold(0.0_f64, f64::max)
            })
            .unwrap_or(0.0);
        // 图鉴卡片的“已解锁”外观必须与品质圆点一致：只有点亮了至少一个品质才显示为已解锁。
        let caught = !qualities.is_empty();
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

fn parse_price_range(raw: &str) -> Option<(i64, i64)> {
    let mut parts = raw
        .trim()
        .split(|c: char| matches!(c, '~' | '～' | '-' | '–' | '—' | '至' | '到'));
    let min = parts.next()?.trim().parse::<i64>().ok()?;
    let max = parts.next()?.trim().parse::<i64>().ok()?;
    if parts.next().is_some() || max < min {
        return None;
    }
    Some((min, max))
}

fn estimated_day_price(entries: &[CodexEntryView]) -> Option<String> {
    let mut min_total = 0i64;
    let mut max_total = 0i64;
    let mut counted = 0u32;
    for entry in entries {
        if entry.count == 0 {
            continue;
        }
        let Some(quality) = entry.quality.as_deref() else {
            continue;
        };
        let Some(qi) = QUALITY_ORDER.iter().position(|q| *q == quality) else {
            continue;
        };
        let Some(range) = entry.fish.price_ranges.get(qi) else {
            continue;
        };
        let Some((min, max)) = parse_price_range(range) else {
            continue;
        };
        let count = i64::from(entry.count);
        min_total = min_total.saturating_add(min.saturating_mul(count));
        max_total = max_total.saturating_add(max.saturating_mul(count));
        counted = counted.saturating_add(entry.count);
    }
    if counted == 0 {
        return None;
    }
    Some(if min_total == max_total {
        min_total.to_string()
    } else {
        format!("{min_total}~{max_total}")
    })
}

pub fn build_codex_view(
    history: &CatchHistory,
    catalog: &[FishCatalogEntry],
    query: &CodexQuery,
) -> CodexView {
    let index = CatalogIndex::new(catalog);
    let category = query.category.trim();
    let catalog_view: Vec<FishCatalogEntry> = match category {
        "other" => catalog.iter().filter(|f| is_other_fish(f)).cloned().collect(),
        "fish" => catalog.iter().filter(|f| !is_other_fish(f)).cloned().collect(),
        _ => catalog.to_vec(),
    };
    let catalog = catalog_view.as_slice();
    let today = local_date_key();
    let date = query.date.trim().to_string();
    let is_day_view = !date.is_empty();

    let (mut entries, collected_species, quality_count) = all_entries(history, catalog, &index);
    let mut stats = CodexStatsView {
        label1: "已收录".into(),
        value1: format!("{collected_species}/{}", catalog.len()),
        label2: "品质进度".into(),
        value2: format!("{quality_count}/{}", catalog.len() * QUALITY_ORDER.len()),
        label3: None,
        value3: None,
    };
    let day_entries_all = if is_day_view {
        day_entries(history, &date, &index)
    } else {
        Vec::new()
    };
    let day_entry_count = day_entries_all.len();
    let day_total_count: u32 = day_entries_all.iter().map(|e| e.count).sum();
    let day_summary = if is_day_view {
        let mut entries_for_category = day_entries_all.clone();
        if matches!(category, "fish" | "other") {
            let want_other = category == "other";
            entries_for_category.retain(|e| is_other_fish(&e.fish) == want_other);
        }
        let category_day_records = !entries_for_category.is_empty();
        let category_total_count: u32 = entries_for_category.iter().map(|e| e.count).sum();
        let mut totals: BTreeMap<String, u32> = BTreeMap::new();
        let mut quality_known = 0u32;
        for entry in &entries_for_category {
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
        // 顶部“当日鱼种 / 当日钓获 / 预估可售价”始终按当天全部记录统计（鱼类与其它合计），不随下方分类切换。
        stats = CodexStatsView {
            label1: "当日鱼种".into(),
            value1: day_entries_all
                .iter()
                .map(|e| e.fish.name.as_str())
                .collect::<HashSet<_>>()
                .len()
                .to_string(),
            label2: "当日钓获".into(),
            value2: day_total_count.to_string(),
            label3: Some("预估可售价".into()),
            value3: Some(
                estimated_day_price(&day_entries_all).unwrap_or_else(|| "-".to_string()),
            ),
        };
        entries = entries_for_category;
        Some((
            CodexDaySummaryView {
                total_count: category_total_count,
                quality_known,
                unknown_count: category_total_count.saturating_sub(quality_known),
                qualities,
            },
            category_day_records,
        ))
    } else {
        None
    };
    let (day_summary, category_day_records) = match day_summary {
        Some((summary, has_records)) => (Some(summary), has_records),
        None => (None, true),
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
        has_day_records: !is_day_view || category_day_records,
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

pub fn parse_weight_range(raw: &str) -> Option<(f64, f64)> {
    let s = raw.trim().replace(',', ".");
    let s = s.trim_end_matches(|c: char| {
        c.is_whitespace() || matches!(c, 'k' | 'K' | 'g' | 'G' | '千' | '克')
    });
    let mut parts = s.split(|c: char| matches!(c, '~' | '～' | '-' | '–' | '—' | '至' | '到'));
    let min = parts.next()?.trim().parse::<f64>().ok()?;
    let max = parts.next()?.trim().parse::<f64>().ok()?;
    if parts.next().is_some() || !min.is_finite() || !max.is_finite() || max < min {
        return None;
    }
    Some((min, max))
}

/// 按当前品质查找该鱼的重量区间，用于校验手动填写的重量纪录。
pub fn weight_range_for_fish(
    catalog: &[FishCatalogEntry],
    fish_name: &str,
    quality: &str,
) -> Option<(f64, f64, String)> {
    let index = CatalogIndex::new(catalog);
    let canonical = index.resolve(fish_name);
    let fish = index.by_name.get(&canonical)?;
    let q = normalize_quality(quality)?;
    let qi = QUALITY_ORDER.iter().position(|x| *x == q)?;
    let raw = fish.weight_ranges.get(qi)?.trim();
    let (min, max) = parse_weight_range(raw)?;
    Some((min, max, raw.to_string()))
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
    let recorded = recorded_qualities_by_fish(history, &index);
    let selected = recorded.get(&canonical).cloned().unwrap_or_default();
    let total_count = catch_totals(history, &index)
        .get(&canonical)
        .copied()
        .unwrap_or(0);
    let records = lookup_alias_value(&history.quality_records, &canonical, &index)
        .cloned()
        .unwrap_or_default();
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
        } else {
            // 未识别品质的按日期条目
            candidates
                .iter()
                .find(|e| e.quality.is_none())
                .cloned()
                .or_else(|| candidates.into_iter().next())
        }
    } else {
        None
    };
    let mut quality_max_weights: BTreeMap<String, f64> = BTreeMap::new();
    let mut quality_unlock_times: BTreeMap<String, String> = BTreeMap::new();
    for (q, rec) in &records {
        if rec.max_weight.is_finite() && rec.max_weight > 0.0 {
            quality_max_weights.insert(q.clone(), rec.max_weight);
        }
        let stamp = rec.unlocked_at.trim();
        if !stamp.is_empty() {
            quality_unlock_times.insert(q.clone(), stamp.to_string());
        }
    }
    // 历史最大重量与解锁时间只读取 all_fish.json，不再从每日钓获反推。
    Some(CodexFishDetail {
        fish,
        selected_qualities: selected,
        day_entry,
        total_count,
        quality_max_weights,
        quality_unlock_times,
    })
}

pub fn effective_qualities(
    history: &CatchHistory,
    catalog: &[FishCatalogEntry],
    fish_name: &str,
) -> Vec<String> {
    let index = CatalogIndex::new(catalog);
    let canonical = index.resolve(fish_name);
    let recorded = recorded_qualities_by_fish(history, &index);
    recorded.get(&canonical).cloned().unwrap_or_default()
}
