// ---------- codex ----------
const RARITY_LABELS = { 1: '标准', 2: '非凡', 3: '稀有', 4: '史诗', 5: '传说', 6: '传奇' };
// 注意：这是本工具按售价划分的 6 个档位，不是游戏的 5 档品质；游戏没有官方英文档位名，第 6 档取 Mythic。
const RARITY_LABELS_EN = { 1: 'Standard', 2: 'Uncommon', 3: 'Rare', 4: 'Epic', 5: 'Legendary', 6: 'Mythic' };
const QUALITY_NAMES = ['标准', '非凡', '稀有', '史诗', '传奇'];
function qualityToast(message, quality) {
  const qi = QUALITY_NAMES.indexOf(quality);
  toast(message, 'success', 1600, qi >= 0 ? `quality-tone q${qi}` : '');
}

// 品质解锁 / 取消提示：英文直接拼完整句子（避免词典碎片拼接出现 "Unlocked X Uncommon" 这类生硬语序）。
function qualityUnlockMessage(fishName, quality, unlocked, all = false) {
  const label = fishDisplayNameByKey(fishName);
  const i18n = window.I18N;
  if (i18n?.isEnglish()) {
    if (all) return unlocked ? `Unlocked all qualities: ${label}` : `Locked all qualities: ${label}`;
    const q = i18n.toEnglish(quality) || quality;
    return unlocked ? `Unlocked ${q} quality: ${label}` : `Locked ${q} quality: ${label}`;
  }
  if (all) return unlocked ? `已解锁「${label}」全部品质` : `已取消「${label}」全部品质`;
  return unlocked ? `已解锁「${label}」${quality}品质` : `已取消「${label}」${quality}品质`;
}
const WEATHER_ICON_FILES = {
  晴天: 'w_sunny',
  雾天: 'w_foggy',
  小雨: 'w_lightrain',
  大雨: 'w_heavyrain',
  小雪: 'w_lightsnow',
  大雪: 'w_heavysnow',
  流星雨: 'w_meteor',
};
const CODEX_TIME_ICON_FILES = {
  凌晨: 't_midnight',
  清晨: 't_dawn',
  上午: 't_morning',
  下午: 't_midday',
  黄昏: 't_dusk',
  深夜: 't_night',
};
const CODEX_LOC_ICON_FILES = {
  河湾: 'loc_riverbend',
  码头: 'loc_dock',
  岸边: 'loc_shoreline',
  河中央: 'loc_midriver',
  沉船: 'loc_wreckage',
  巨石: 'loc_boulder',
  冰洞: 'loc_icehole',
  池塘: 'loc_pond',
  无: 'loc_none',
};
function codexMaskIcon(file, extraClass = '') {
  if (!file) return '';
  // 样式表已移入 css/ 子目录，CSS 变量里的相对 url 可能按样式表路径解析；
  // 这里直接基于页面地址生成绝对 URL，避免 mask 图标全部加载失败。
  const iconUrl = new URL(`assets/codex-icons/${file}.png`, document.baseURI).href;
  return `<span class="book-mask-icon ${extraClass}" style="--icon:url('${iconUrl}')" aria-hidden="true"></span>`;
}
const CODEX_ROD_SVG = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M5 19L18 5"/><path d="M18 5c2 3 1.5 7-1 10"/><circle cx="13" cy="13" r="1.5"/></svg>`;

function pad2(n) { return String(n).padStart(2, '0'); }
function getTodayKey() {
  if (state.catchHistory?.today) return state.catchHistory.today;
  const d = new Date();
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
}
function parseDateKey(key) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(key || ''));
  return m ? { y: Number(m[1]), m: Number(m[2]), d: Number(m[3]) } : null;
}
function formatDailyDate(dateKey) {
  const m = String(dateKey || '').match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!m) return dateKey || '';
  if (isEnLang()) return `${m[1]}-${m[2]}-${m[3]}`;
  return `${m[1]}年${Number(m[2])}月${Number(m[3])}日`;
}
const EN_MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const EN_WEEKDAYS = ['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su'];
function monthCellLabel(m) {
  return isEnLang() ? (EN_MONTHS[m - 1] || String(m)) : `${m}月`;
}
function yearCellLabel(y) {
  return isEnLang() ? String(y) : `${y}年`;
}
function rarityOptionLabel(level) {
  if (isEnLang()) return `Lv.${level} · ${RARITY_LABELS_EN[level] || ''}`;
  return `${level}级 · ${RARITY_LABELS[level] || ''}`;
}
function getFishIconPath(fish) {
  const forms = getFishForms(fish);
  return forms.length ? forms[forms.length - 1].src : '';
}
function fishCircleOffsetStyle(size) {
  const fx = Number(size?.[2]) || 0;
  const fy = Number(size?.[3]) || 0;
  return `transform:translate(${(-fx * 100).toFixed(2)}%,${(-fy * 100).toFixed(2)}%)`;
}
function fishZoomStyle(iconPath) {
  const size = window.FISH_VISUAL_SIZE && window.FISH_VISUAL_SIZE[iconPath];
  if (!Array.isArray(size) || size.length < 4) return '';
  const ew = Number(size[0]) || 0;
  const eh = Number(size[1]) || 0;
  const vw = Number(size[4]) || ew;
  const vh = Number(size[5]) || eh;
  if (!(vw > 0) || !(vh > 0) || !(ew > 0) || !(eh > 0)) return '';
  const DETAIL_MAX_W = 280;
  const DETAIL_MAX_H = 140;
  const DETAIL_TARGET_AREA = 18000;
  let k = Math.sqrt(DETAIL_TARGET_AREA / (vw * vh));
  const fit = Math.min(1, DETAIL_MAX_W / (vw * k), DETAIL_MAX_H / (vh * k));
  k *= fit;
  return ` style="width:${(ew * k).toFixed(1)}px;height:${(eh * k).toFixed(1)}px;${fishCircleOffsetStyle(size)}"`;
}
function fishCardSizeStyle(iconPath) {
  const size = window.FISH_VISUAL_SIZE && window.FISH_VISUAL_SIZE[iconPath];
  if (!Array.isArray(size) || size.length < 2) return '';
  const scale = 0.94;
  return ` style="width:${(size[0] * scale).toFixed(1)}px;height:${(size[1] * scale).toFixed(1)}px;${fishCircleOffsetStyle(size)}"`;
}
function getFishForms(fish) {
  const map = window.FISH_FORM_MAP || {};
  const candidates = [fish?.name, fish?.name_tw, ...(fish?.aliases || []), fish?.image_name].filter(Boolean);
  for (const c of candidates) {
    const hit = map[String(c).trim()];
    if (hit && Array.isArray(hit.forms) && hit.forms.length) return hit.forms;
  }
  return [];
}
function formatWeight(value) {
  const num = Number(value);
  if (!Number.isFinite(num) || num <= 0) return '0.0';
  const s = num.toFixed(2).replace(/0+$/, '').replace(/\.$/, '');
  return s.includes('.') ? s : `${s}.0`;
}
function parseWeightRange(raw) {
  const s = String(raw || '').trim().replace(/,/g, '.');
  const m = s.match(/^(\d+(?:\.\d+)?)\s*(?:~|～|-|–|—|至|到)\s*(\d+(?:\.\d+)?)/);
  if (!m) return null;
  const min = Number(m[1]);
  const max = Number(m[2]);
  if (!Number.isFinite(min) || !Number.isFinite(max) || max < min) return null;
  return { min, max };
}
function formatUnlockTime(raw) {
  const s = String(raw || '').trim();
  if (!s) return T('未记录', 'Not recorded');
  const m = s.match(/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}:\d{2})(?::(\d{2}))?/);
  if (m) return `${m[1]}-${m[2]}-${m[3]} ${m[4]}:${m[5] || '00'}`;
  return s;
}
function formatDayCatchTime(raw) {
  const s = String(raw || '').trim();
  if (!s) return T('未记录', 'Not recorded');
  const m = s.match(/(\d{1,2}):(\d{2})(?::(\d{2}))?/);
  if (!m) return s;
  return `${String(m[1]).padStart(2, '0')}:${m[2]}:${m[3] || '00'}`;
}
function applyCatchHistory(history) {
  const days = history && typeof history.days === 'object' && history.days ? history.days : {};
  state.catchHistory = {
    today: history && typeof history.today === 'string' && history.today ? history.today : state.catchHistory?.today || '',
    days,
    quality_records:
      history && typeof history.quality_records === 'object' && history.quality_records ? history.quality_records : {},
    cleared_fish: Array.isArray(history?.cleared_fish) ? history.cleared_fish : [],
  };
  if (state.page === 'codex') {
    renderCodex();
    if (!$('calendarPopover')?.classList.contains('hidden')) renderCalendar();
  }
}

const CODEX_FISH_OFFICIAL_ORDER = [
  '芭蕾蓬蓬鱼', '幻光鱼', '甲方满意鱼', '蓝眼泪', '飞机头', '华丽鳅', '鳅鳅鱼', '拟岩鱼',
  '鬼刀鱼', '宝气鱼', '陶艺鱼', '黑鲫鱼', '粗红线', '水法老', '辐射鲈', '地包天鱼',
  '黄鸭叫', '极道鱼', '鬼牙鱼', '大罐子鱼', '鬼虎鱼', '牡丹鱼', '平凡鱼', '流浪剑客',
  '宇航鱼', '天线鱼', '烟花鱼', '路易鱼', '泥猴子', '光斑鱼', '美髯公', '海底豚',
  '嘟嘟鱼', '保洁鱼', '骗子鱼', '势利眼', '呆呆鲶', '七星刀', '狗头鱼', '尖齿鱼',
  '教练鱼', '刃鱼', '阿宝鱼', '视觉系', '猪鼻鱼', '拷贝鱼', '筷子鳝', '青瓷鱼',
  '鳄霸鱼', '熔岩鱼', '冰河鲟', '雷鳗', '吉利鱼', '发财鲤', '冰溜子鱼', '象鼻鱼',
  '果冻鱼', '罗汉鱼', '河马', '流星鱼', '剑龙鱼',
];
const CODEX_OTHER_OFFICIAL_ORDER = [
  '粉丝虾', '狼蛛蟹', '金蛙', '拳击虾',
  '大师龟', '夜明珠', '钱袋', '奇怪的东西',
  '娃娃鱼', '戒指', '奇虾', '不明化石',
  '不明的机械', '抱抱蝾', '榴莲龟',
];
function codexOfficialRank(entry) {
  const name = entry?.fish?.name || '';
  const fishIdx = CODEX_FISH_OFFICIAL_ORDER.indexOf(name);
  if (fishIdx >= 0) return fishIdx;
  const otherIdx = CODEX_OTHER_OFFICIAL_ORDER.indexOf(name);
  if (otherIdx >= 0) return 1000 + otherIdx;
  return 2000 + (Number(entry?.fish?.id) || 0);
}
function sortCodexEntries(entries, isDayView = false) {
  // 按游戏官方图鉴顺序：鱼类按“鱼类”页实际顺序，其它按官方“其它”页实际排列顺序。
  return entries
    .map((entry, idx) => ({ entry, idx }))
    .sort((A, B) => {
      const ra = codexOfficialRank(A.entry);
      const rb = codexOfficialRank(B.entry);
      if (ra !== rb) return ra - rb;
      if (isDayView) {
        const qa = QUALITY_NAMES.indexOf(A.entry.quality || '');
        const qb = QUALITY_NAMES.indexOf(B.entry.quality || '');
        if (qa !== qb) return qa - qb;
      }
      return A.idx - B.idx;
    })
    .map((item) => item.entry);
}

function fishCardHtml(entry, isDayView) {
  const { fish } = entry;
  const level = Math.max(1, Math.min(6, Number(fish.rarity_level || 1)));
  const group = (fish.locations || [])[0] || {};
  const locs = group.location || [];
  const conds = group.conditions || [];
  const times = [...new Set(conds.flatMap((c) => c.time_of_day || []))];
  const weathers = [...new Set(conds.flatMap((c) => c.weather || []))];
  const locLabel = locs.length
    ? (locs.length > 1 ? `${locs[0]} +${locs.length - 1}` : locs[0])
    : '未标注';
  let iconPath = getFishIconPath(fish);
  if (isDayView) {
    const forms = getFishForms(fish);
    const qi = QUALITY_NAMES.indexOf(entry.quality || '');
    if (qi >= 0 && forms[qi]?.src) iconPath = forms[qi].src;
  }
  const art = iconPath
    ? `<div class="fish-art"><img src="${escapeHtml(iconPath)}"${fishCardSizeStyle(iconPath)} alt="${escapeHtml(fishDisplayName(fish))}" draggable="false" loading="lazy" onerror="this.parentElement.classList.add('no-icon');this.remove()">${ICONS.fish}</div>`
    : `<div class="fish-art no-icon">${ICONS.fish}</div>`;
  const caught = isDayView ? Number(entry.count || 0) > 0 : !!entry.caught;
  const qualityIndex = isDayView ? QUALITY_NAMES.indexOf(entry.quality || '') : -1;
  const badgeHtml = isDayView && entry.count > 0
    ? `<span class="fish-count-badge${qualityIndex >= 0 ? ` q${qualityIndex}` : ''}">${entry.count}<small>${T('次', '×')}</small></span>`
    : '';
  const qualityHtml = isDayView
    ? ''
    : QUALITY_NAMES.map((q, i) => {
        const filled = entry.qualities?.has(q);
        const tip = filled ? `${q}（点击取消解锁）` : `${q}（点击解锁）`;
        return `<button type="button" class="fish-q-dot q${i} ${filled ? 'filled' : ''}" data-card-quality="${q}" title="${escapeHtml(tip)}" aria-label="${escapeHtml(tip)}" aria-pressed="${filled ? 'true' : 'false'}"></button>`;
      }).join('');
  const qualityDotsHtml = isDayView ? '' : `<div class="fish-quality-dots">${qualityHtml}</div>`;
  const ariaLabel = fishDisplayName(fish) + (isDayView && entry.quality ? ` · ${entry.quality}` : '');
  let selectionQi = -1;
  if (isDayView) {
    selectionQi = QUALITY_NAMES.indexOf(entry.quality || '');
  } else if (entry.qualities && typeof entry.qualities.has === 'function') {
    for (let i = QUALITY_NAMES.length - 1; i >= 0; i--) {
      if (entry.qualities.has(QUALITY_NAMES[i])) { selectionQi = i; break; }
    }
  }
  const selQClass = selectionQi >= 0 ? ` sel-q${selectionQi}` : '';
  const locBadgeHtml = `<div class="fish-card-loc">${codexMaskIcon(CODEX_LOC_ICON_FILES[locs[0]] || 'loc_none')}<span>${escapeHtml(locLabel)}</span></div>`;
  const timeHtml = times.length
    ? times.map((t) => `<span class="fish-cond-item">${codexMaskIcon(CODEX_TIME_ICON_FILES[t] || 't_none')}<span>${escapeHtml(t)}</span></span>`).join('')
    : `<span class="fish-cond-item">${codexMaskIcon('t_dawn')}<span>未知时段</span></span>`;
  const weatherHtml = weathers.length
    ? weathers.map((w) => `<span class="fish-cond-item">${codexMaskIcon(WEATHER_ICON_FILES[w] || 'w_sunny')}<span>${escapeHtml(w)}</span></span>`).join('')
    : `<span class="fish-cond-item">${codexMaskIcon('w_sunny')}<span>未知</span></span>`;
  return `<article class="codex-fish-card codex-r${level}${caught ? ' caught' : ''}${isDayView ? ' day-view' : ''}${selQClass}" data-fish-name="${escapeHtml(fish.name)}" data-fish-quality="${escapeHtml(isDayView ? (entry.quality || '') : '')}" role="button" tabindex="0" aria-label="${escapeHtml(ariaLabel)}">
    ${badgeHtml}
    ${locBadgeHtml}
    ${art}
    <div class="fish-name-row">
      <span class="fish-name">${escapeHtml(fishDisplayName(fish))}</span>
    </div>
    <div class="fish-conditions">
      <div class="fish-cond-line">${timeHtml}</div>
      <div class="fish-cond-line">${weatherHtml}</div>
    </div>
    ${qualityDotsHtml}
  </article>`;
}
function codexEntryMatchesSelection(entry) {
  if (!entry || entry.fish.name !== state.codexModalFish) return false;
  if (state.codexDate) return (entry.quality || '') === (state.codexModalQuality || '');
  return true;
}
function syncCodexSelectedCard() {
  document.querySelectorAll('#codexGrid .codex-fish-card').forEach((card) => {
    const entry = { fish: { name: card.dataset.fishName || '' }, quality: card.dataset.fishQuality || '' };
    const selected = codexEntryMatchesSelection(entry);
    card.classList.toggle('selected', selected);
    card.setAttribute('aria-current', selected ? 'true' : 'false');
  });
}

async function renderCodex() {
  const body = $('codexBody');
  const grid = $('codexGrid');
  if (!body || !grid) return;
  const seq = ++state.codexRenderSeq;
  const filters = Object.fromEntries(
    Object.entries(state.codexFilters || {}).map(([key, set]) => [key, [...set]])
  );
  let view;
  try {
    view = await call('get_codex_view', {
      query: {
        date: state.codexDate || '',
        search: state.codexSearch || '',
        filters,
        category: state.codexCategory || 'fish',
      },
    });
  } catch (e) {
    if (seq === state.codexRenderSeq) console.error('get_codex_view failed', e);
    return;
  }
  if (seq !== state.codexRenderSeq) return;
  state.codexView = view;
  const isDayView = !!view.is_day_view;
  state.codexIsDayView = isDayView;
  for (const entry of view.entries || []) {
    entry.qualities = new Set(entry.qualities || []);
    entry.qualityCounts = new Map(Object.entries(entry.quality_counts || {}));
  }
  $('codexStat1Label').textContent = view.stats.label1;
  $('codexStat1Value').textContent = view.stats.value1;
  $('codexStat2Label').textContent = view.stats.label2;
  $('codexStat2Value').textContent = view.stats.value2;
  const stat3 = $('codexStat3');
  if (stat3) {
    const hasStat3 = view.stats.label3 != null && view.stats.value3 != null;
    stat3.classList.toggle('hidden', !hasStat3);
    if (hasStat3) {
      $('codexStat3Label').textContent = view.stats.label3;
      $('codexStat3Value').textContent = view.stats.value3;
      const coin = $('codexStat3Coin');
      const showCoin = !['', '-', '未知'].includes(String(view.stats.value3).trim());
      if (coin) {
        coin.innerHTML = showCoin ? ICONS.fishCoin : '';
        coin.classList.toggle('hidden', !showCoin);
      }
    }
  }
  $('codexDateBtnText').textContent = isDayView ? (isEnLang() ? formatDailyDate(state.codexDate) : view.date_label) : '选择日期';

  const daySummary = $('codexDaySummary');
  if (daySummary) {
    if (isDayView) {
      const hidden = state.codexDayQualityHidden || new Set();
      let summaryLeft = '';
      if (view.day_summary && view.day_summary.total_count > 0) {
        const chips = QUALITY_NAMES.map((q, i) => {
          const item = (view.day_summary.qualities || []).find((x) => x.quality === q);
          const n = item ? Number(item.count) || 0 : 0;
          if (n <= 0) return '';
          const off = hidden.has(q);
          return `<button type="button" class="day-quality-chip q${i}${off ? ' excluded' : ''}" data-day-quality="${q}" aria-pressed="${off}" title="${off ? `点击恢复显示${q}品质` : `点击隐藏${q}品质`}"><i></i>${q}<b>${n}</b></button>`;
        }).join('');
        const unknownN = Number(view.day_summary.unknown_count) || 0;
        const unknownOff = hidden.has('__unknown');
        const unknown = unknownN > 0
          ? `<button type="button" class="day-quality-chip unknown${unknownOff ? ' excluded' : ''}" data-day-quality="__unknown" aria-pressed="${unknownOff}" title="${unknownOff ? '点击恢复显示未记录品质' : '点击隐藏未记录品质'}"><i></i>未记录品质<b>${unknownN}</b></button>`
          : '';
        summaryLeft = `<span class="day-summary-label">当日品质</span>${chips}${unknown}`;
      } else {
        summaryLeft = `<span class="day-summary-label">当日品质</span><span class="day-summary-empty">${T('当前分类暂无钓获记录', 'No catches in this category')}</span>`;
      }
      daySummary.innerHTML = `<div class="day-summary-left">${summaryLeft}</div>`;
      daySummary.classList.remove('hidden');
    } else {
      daySummary.innerHTML = '';
      daySummary.classList.add('hidden');
    }
  }
  const todayKey = view.today || getTodayKey();
  const isTodayView = isDayView && state.codexDate === todayKey;
  const dateBtn = $('codexDateBtn');
  if (dateBtn) dateBtn.classList.toggle('active', isDayView && !isTodayView);
  $('codexAllFishBtn')?.classList.toggle('active', !isDayView);
  $('codexTodayBtn')?.classList.toggle('active', isTodayView);
  const category = state.codexCategory === 'other' ? 'other' : 'fish';
  $('codexFishTab')?.classList.toggle('active', category === 'fish');
  $('codexOtherTab')?.classList.toggle('active', category === 'other');
  $('codexFishTab')?.setAttribute('aria-selected', category === 'fish' ? 'true' : 'false');
  $('codexOtherTab')?.setAttribute('aria-selected', category === 'other' ? 'true' : 'false');
  const viewText = $('codexViewSelectText');
  if (viewText) {
    viewText.textContent = isDayView ? '今日钓获' : '全部鱼类';
  }
  const clearDayBtn = $('codexClearDayBtn');
  if (clearDayBtn) {
    const emptyDay = !isDayView || view.day_entry_count === 0;
    clearDayBtn.classList.toggle('hidden', !isDayView);
    clearDayBtn.disabled = emptyDay;
    clearDayBtn.dataset.tip = emptyDay
      ? '当前日期没有钓获记录'
      : T(`清除 ${view.date_label || formatDailyDate(state.codexDate)} 的全部钓获记录（不影响图鉴）`, `Clear all catches on ${formatDailyDate(state.codexDate)} (codex unchanged)`);
  }
  let entries = view.entries || [];
  if (isDayView && state.codexDayQualityHidden?.size) {
    entries = entries.filter((e) => {
      const q = e.quality || '';
      return q ? !state.codexDayQualityHidden.has(q) : !state.codexDayQualityHidden.has('__unknown');
    });
  }
  const filtered = sortCodexEntries(entries, isDayView);
  state.codexEntries = filtered;
  if (!filtered.length) {
    state.codexModalFish = '';
    state.codexModalQuality = '';
    state.codexModalDetail = null;
    state.codexModalForm = -1;
    state.codexDetailSeq++;
    const emptyAction = isDayView && !view.has_day_records ? 'show-all' : 'reset-codex';
    const emptyTitle = isDayView && !view.has_day_records
      ? (category === 'other' ? '这一天没有钓到其它物品' : '这一天没有钓到鱼')
      : (category === 'other' ? '没有符合条件的物品' : '没有符合条件的鱼类');
    const emptyHint = isDayView && !view.has_day_records
      ? '选择其他日期，或切换到全部鱼类图鉴'
      : '可以调整搜索关键词，或重置筛选条件后再看看';
    const emptyBtnText = emptyAction === 'show-all' ? '查看全部' : '重置筛选';
    grid.innerHTML = `<div class="codex-empty book-empty">
        ${codexEmptyIconHtml()}
        <strong>${emptyTitle}</strong>
        <span>${emptyHint}</span>
        <button class="codex-empty-btn" type="button" data-codex-action="${emptyAction}">${emptyBtnText}</button>
      </div>`;
    const detail = $('codexDetailContent');
    if (detail) {
      detail.innerHTML = `<div class="book-detail-empty">${codexEmptyIconHtml()}<strong>${emptyTitle}</strong></div>`;
    }
    return;
  }
  const current = filtered.find(codexEntryMatchesSelection);
  if (!current) {
    const first = filtered[0];
    state.codexModalFish = first.fish.name;
    state.codexModalQuality = isDayView ? (first.quality || '') : '';
    state.codexModalForm = -1;
    state.codexModalDetail = null;
  }
  grid.innerHTML = filtered.map((e) => fishCardHtml(e, isDayView)).join('');
  syncCodexSelectedCard();
  renderCodexModal();
}
function openCodexModal(fishName, quality = '') {
  state.codexModalFish = fishName;
  state.codexModalForm = -1;
  state.codexModalQuality = quality || '';
  state.codexModalDetail = null;
  setCalendarOpen(false);
  setFilterOpen(false);
  syncCodexSelectedCard();
  renderCodexModal();
}
function closeCodexModal() {
  state.codexModalFish = '';
  state.codexModalForm = -1;
  state.codexModalQuality = '';
  state.codexModalDetail = null;
  state.codexDetailSeq++;
  const detail = $('codexDetailContent');
  if (detail) detail.innerHTML = `<div class="book-detail-empty">${codexEmptyIconHtml()}<strong>选择一条鱼查看详情</strong></div>`;
  syncCodexSelectedCard();
}
function cycleCodexFish(delta) {
  const list = state.codexEntries || [];
  if (list.length < 2) return;
  let idx = list.findIndex(codexEntryMatchesSelection);
  if (idx < 0) idx = 0;
  idx = (idx + delta + list.length) % list.length;
  const next = list[idx];
  openCodexModal(next.fish.name, state.codexDate ? (next.quality || '') : '');
}
async function renderCodexModal() {
  const panel = $('codexDetailContent');
  const requestedName = state.codexModalFish;
  if (!panel) return;
  if (!requestedName) {
    panel.innerHTML = `<div class="book-detail-empty">${codexEmptyIconHtml()}<strong>选择一条鱼查看详情</strong></div>`;
    return;
  }
  const seq = ++state.codexDetailSeq;
  let detail;
  try {
    detail = await call('get_codex_fish_detail', {
      fishName: requestedName,
      date: state.codexDate || '',
      quality: state.codexModalQuality || '',
    });
  } catch (e) {
    console.error('get_codex_fish_detail failed', e);
    return;
  }
  if (seq !== state.codexDetailSeq) return;
  if (!detail) {
    closeCodexModal();
    return;
  }
  const isDayView = !!state.codexDate;
  const fish = detail.fish;
  state.codexModalFish = fish.name;
  state.codexModalDetail = detail;
  const selectedQualities = new Set(detail.selected_qualities || []);
  const dayEntry = detail.day_entry
    ? {
        ...detail.day_entry,
        qualities: new Set(detail.day_entry.qualities || []),
        qualityCounts: new Map(Object.entries(detail.day_entry.quality_counts || {})),
        maxWeight: Number(detail.day_entry.max_weight) || 0,
      }
    : null;
  const displayQualities = isDayView ? new Set(dayEntry?.qualities || []) : selectedQualities;
  const totalCount = Number(detail.total_count) || 0;
  const level = Math.max(1, Math.min(6, Number(fish.rarity_level || 1)));
  const groups = fish.locations || [];
  const conds = groups.flatMap((g) => g.conditions || []);
  const locs = [...new Set(groups.flatMap((g) => g.location || []))];
  const times = [...new Set(conds.flatMap((c) => c.time_of_day || []))];
  const weathers = [...new Set(conds.flatMap((c) => c.weather || []))];
  const seasons = [...new Set(conds.flatMap((c) => c.season || []))];
  const forms = getFishForms(fish);
  // 没有明确选中某个形态时，取已点亮的最高品质；都没有则用最高品质的图。
  const fallbackFormIdx = () => {
    let idx = -1;
    for (let i = QUALITY_NAMES.length - 1; i >= 0; i--) {
      if (displayQualities.has(QUALITY_NAMES[i])) { idx = i; break; }
    }
    return idx < 0 || idx >= forms.length ? forms.length - 1 : idx;
  };
  let formIdx = state.codexModalForm;
  if (!forms.length) {
    formIdx = -1;
  } else if (isDayView) {
    // 当日钓获直接显示对应品质的鱼图，不提供品质切换
    const dayQuality = dayEntry?.quality || state.codexModalQuality || '';
    const qi = QUALITY_NAMES.indexOf(dayQuality);
    formIdx = qi >= 0 && qi < forms.length ? qi : -1;
    if (formIdx < 0) formIdx = fallbackFormIdx();
  } else if (!Number.isInteger(formIdx) || formIdx < 0 || formIdx >= forms.length) {
    formIdx = fallbackFormIdx();
  }
  state.codexModalForm = formIdx;
  const form = forms.length ? forms[formIdx] : null;
  const iconPath = form ? form.src : getFishIconPath(fish);
  const art = `<div class="book-fish-art ${iconPath ? '' : 'no-icon'}">${
    iconPath
      ? `<img src="${escapeHtml(iconPath)}"${fishZoomStyle(iconPath)} alt="${escapeHtml(fishDisplayName(fish))}${form ? ` ${escapeHtml(form.label || '')}` : ''}" draggable="false" onerror="this.remove();this.parentElement.classList.add('no-icon')">`
      : ''
  }${ICONS.fish}</div>`;
  const list = state.codexEntries || [];
  const canNav = list.length > 1;
  const prevBtn = `<button type="button" class="book-fish-nav book-fish-prev" data-codex-fish-nav="-1" aria-label="上一条鱼" ${canNav ? '' : 'disabled'}><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14.5 6l-6 6 6 6"/></svg></button>`;
  const nextBtn = `<button type="button" class="book-fish-nav book-fish-next" data-codex-fish-nav="1" aria-label="下一条鱼" ${canNav ? '' : 'disabled'}><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9.5 6l6 6-6 6"/></svg></button>`;
  const stars = QUALITY_NAMES.map((q, i) => {
    const filled = displayQualities.has(q);
    const current = i === formIdx;
    const tip = isDayView ? q : (filled ? `${q}（已点亮，点击切换预览）` : `${q}（未点亮，点击切换预览）`);
    const cls = `book-q-star q${i} ${filled ? 'filled' : 'locked'}${current ? ' current' : ''}`;
    const img = `<img src="assets/codex-icons/rarity_${(i + 1) * 100}.png" alt="" draggable="false">`;
    if (isDayView) {
      return `<span class="${cls}" role="img" aria-label="${escapeHtml(tip)}" title="${escapeHtml(tip)}">${img}</span>`;
    }
    return `<button type="button" class="${cls}" data-detail-quality="${escapeHtml(q)}" aria-label="${escapeHtml(tip)}" aria-pressed="${current ? 'true' : 'false'}" title="${escapeHtml(tip)}">${img}</button>`;
  }).join('');
  const timeHtml = times.length
    ? times.map((t) => `<span class="book-time-item">${codexMaskIcon(CODEX_TIME_ICON_FILES[t] || 't_none', 'book-time-mask')}<span>${escapeHtml(t)}</span></span>`).join('')
    : `<span class="book-info-empty">未知</span>`;
  const seasonHtml = seasons.length
    ? seasons.map((s) => `<span class="book-season-text">${escapeHtml(s)}</span>`).join('')
    : `<span class="book-info-empty">未知</span>`;
  const weatherHtml = weathers.length
    ? weathers.map((w) => `<span class="book-weather-item">${codexMaskIcon(WEATHER_ICON_FILES[w] || 'w_sunny', 'book-weather-mask')}<span>${escapeHtml(w)}</span></span>`).join('')
    : `<span class="book-info-empty">未知</span>`;
  const locHtml = locs.length
    ? locs.map((loc) => `<span class="book-loc-item">${codexMaskIcon(CODEX_LOC_ICON_FILES[loc] || 'loc_none', 'book-loc-mask')}<span>${escapeHtml(loc)}</span></span>`).join('')
    : `<span class="book-info-empty">未标注</span>`;
  const activeQi = formIdx >= 0 ? formIdx : 0;
  const activeQuality = QUALITY_NAMES[activeQi] || '';
  const maxWeight = isDayView
    ? (Number(dayEntry?.maxWeight) || 0)
    : (Number(detail.quality_max_weights?.[activeQuality]) || 0);
  const rodType = String(fish.rod_type || fish.type || '').trim();
  const priceRange = Array.isArray(fish.price_ranges) ? String(fish.price_ranges[activeQi] || '').trim() : '';
  const weightRangeRaw = Array.isArray(fish.weight_ranges) ? String(fish.weight_ranges[activeQi] || '').trim() : '';
  const weightRange = weightRangeRaw
    ? (/(?:kg|千克)$/i.test(weightRangeRaw) ? weightRangeRaw : `${weightRangeRaw} kg`)
    : '';
  const unlockLabel = formatUnlockTime(detail.quality_unlock_times?.[activeQuality] || '');
  const catchTimeLabel = formatDayCatchTime(dayEntry?.caught_at || '');
  const weightLabel = isDayView
    ? T('今日重量记录:', "Today's weight record:")
    : T('重量记录:', 'Weight record:');
  const timeLabel = isDayView
    ? T('上钩时间:', 'Hooked at:')
    : T('解锁时间:', 'Unlocked:');
  const timeValue = isDayView ? catchTimeLabel : unlockLabel;
  const descriptionText = String(fish.description || '').trim();
  const displayName = fishFormDisplayName(fish, formIdx);
  panel.innerHTML = `
    <div class="book-detail${isDayView ? ' is-day-view' : ''}" data-fish-name="${escapeHtml(fish.name)}">
      <div class="book-name-banner">${escapeHtml(displayName)}</div>
      <div class="book-preview">
        ${prevBtn}
        ${art}
        ${nextBtn}
        <div class="book-quality-stars" role="group" aria-label="品质">${stars}</div>
      </div>
      <div class="book-info-grid">
        <div class="book-info-card book-info-cell">
          <div class="book-info-title">活跃季节:</div>
          <div class="book-info-body book-season-list">${seasonHtml}</div>
        </div>
        <div class="book-info-card book-info-cell">
          <div class="book-info-title">活跃时间:</div>
          <div class="book-info-body book-time-list">${timeHtml}</div>
        </div>
        <div class="book-info-card book-info-cell">
          <div class="book-info-title">活跃天气:</div>
          <div class="book-info-body book-weather-list">${weatherHtml}</div>
        </div>
      </div>
      <div class="book-info-card book-info-loc">
        <div class="book-info-loc-head">
          <div class="book-info-title">出没地点:</div>
          <button type="button" class="book-map-eye" data-open-map data-tip="${escapeHtml(T('查看钓鱼地图', 'View fishing map'))}" aria-label="${escapeHtml(T('查看钓鱼地图', 'View fishing map'))}">${ICONS.eye}</button>
        </div>
        <div class="book-info-body book-loc-list">${locHtml}</div>
      </div>
      <div class="book-info-grid">
        <div class="book-info-card book-info-cell">
          <div class="book-info-title">${T('可用钓竿:', 'Rod:')}</div>
          <div class="book-info-body book-attr-value">${escapeHtml(rodType || '未知')}</div>
        </div>
        <div class="book-info-card book-info-cell">
          <div class="book-info-title">${T('售价区间:', 'Sell range:')}</div>
          <div class="book-info-body book-attr-value"><span class="book-price-value"><span>${escapeHtml(priceRange || '未知')}</span>${priceRange ? `<span class="book-coin-icon">${ICONS.fishCoin}</span>` : ''}</span></div>
        </div>
        <div class="book-info-card book-info-cell">
          <div class="book-info-title">${T('重量区间:', 'Weight range:')}</div>
          <div class="book-info-body book-attr-value">${escapeHtml(weightRange || '未知')}</div>
        </div>
      </div>
      <div class="book-bottom-row">
        <div class="book-info-card book-info-weight">
          <span class="book-bottom-label">${weightLabel}</span>
          <label class="book-weight-field" for="codexMaxWeight">
            <input class="modal-weight-input" id="codexMaxWeight" type="text" inputmode="decimal" autocomplete="off" spellcheck="false" value="${escapeHtml(formatWeight(maxWeight))}" ${isDayView ? 'readonly tabindex="-1"' : ''} aria-label="${escapeHtml(isDayView ? T('今日重量记录（千克）', "Today's weight record (kg)") : T('重量记录（千克）', 'Weight record (kg)'))}" />
            <span class="book-weight-unit">${T('千克', 'kg')}</span>
          </label>
        </div>
        <div class="book-info-card book-unlock-time">
          <span class="book-bottom-label">${timeLabel}</span>
          <div class="book-unlock-value">${escapeHtml(timeValue)}</div>
        </div>
      </div>
      <div class="book-desc-card">
        <p class="book-desc-text">${escapeHtml(descriptionText || '暂无描述')}</p>
      </div>
    </div>`;
}
async function toggleCardQuality(fishName, quality, wasUnlocked) {
  if (!fishName || state.codexDate) return;
  if (!QUALITY_NAMES.includes(quality)) return;
  const unlocked =
    typeof wasUnlocked === 'boolean'
      ? wasUnlocked
      : !!(state.catchHistory?.quality_records?.[fishName]?.[quality]);
  if (unlocked) {
    const ok = await openModal({
      title: T('取消解锁品质', 'Lock quality'),
      message: T(
        `取消解锁「${fishName}」的${quality}品质后，该品质的最大重量和解锁时间会一起删除，之后重新点亮或再次钓到会重新记录。确定取消吗？`,
        `Locking the ${quality} quality of "${fishName}" will also remove its max weight and unlock time. Unlocking or catching it again will record them anew. Continue?`
      ),
      confirmText: T('取消解锁', 'Lock'),
      danger: true,
    });
    if (!ok) return;
  }
  try {
    const qi = QUALITY_NAMES.indexOf(quality);
    if (state.codexModalFish === fishName && qi >= 0) state.codexModalForm = qi;
    const result = await call('toggle_fish_quality', { fishName, quality });
    applyCatchHistory(result.history);
    qualityToast(qualityUnlockMessage(fishName, quality, result.unlocked), quality);
  } catch (e) {
    toast(`保存品质失败：${errMsg(e)}`, 'error');
  }
}
async function saveCodexModalWeight(raw) {
  const fishName = state.codexModalFish;
  if (!fishName) return;
  if (state.codexDate) {
    renderCodexModal();
    toast('当日钓获仅可查看，不能填写重量', 'success', 2000);
    return;
  }
  const text = String(raw ?? '').trim().replace(',', '.');
  const num = text === '' ? 0 : Number(text);
  if (!Number.isFinite(num) || num < 0) {
    toast('请输入有效的最大重量（kg）', 'error', 2000);
    renderCodexModal();
    return;
  }
  const detail = state.codexModalDetail || {};
  const fish = detail.fish || {};
  const formIdx = Number.isInteger(state.codexModalForm) ? state.codexModalForm : 0;
  const quality = QUALITY_NAMES[formIdx] || '';
  const rawRange = Array.isArray(fish.weight_ranges) ? String(fish.weight_ranges[formIdx] || '').trim() : '';
  const bounds = parseWeightRange(rawRange);
  if (num > 0 && bounds && (num < bounds.min - 1e-9 || num > bounds.max + 1e-9)) {
    const rangeLabel = /(?:kg|千克)$/i.test(rawRange) ? rawRange : `${rawRange} kg`;
    toast(`重量需在 ${rangeLabel} 区间内`, 'error', 2600);
    renderCodexModal();
    return;
  }
  try {
    const history = await call('set_fish_max_weight', { fishName, weight: num, quality });
    applyCatchHistory(history);
  } catch (e) {
    toast(`保存最大重量失败：${errMsg(e)}`, 'error');
    renderCodexModal();
  }
}
function updateFilterBadge() {
  const badge = $('codexFilterBadge');
  const btn = $('codexFilterBtn');
  if (!badge) return;
  const count = Object.values(state.codexFilters || {}).reduce((sum, set) => sum + set.size, 0);
  badge.textContent = String(count);
  badge.classList.toggle('hidden', count === 0);
  btn?.classList.toggle('has-filter', count > 0);
}
async function renderFilterPopover() {
  const pop = $('filterPopover');
  if (!pop) return;
  let opt = state.codexFilterOptionsCache;
  if (!opt) {
    try {
      opt = await call('get_codex_filter_options');
      state.codexFilterOptionsCache = opt;
    } catch (e) {
      console.error('get_codex_filter_options failed', e);
      return;
    }
  }
  const groups = [
    ['type', '钓竿类型', opt.type, (v) => v],
    ['rarity', '稀有度', opt.rarity, (v) => rarityOptionLabel(Number(v))],
    ['location', '地点', opt.location, (v) => v],
    ['time', '时段', opt.time, (v) => v],
    ['weather', '天气', opt.weather, (v) => v],
    ['season', '季节', opt.season, (v) => v],
  ];
  pop.innerHTML = groups.map(([key, title, vals, label]) => `
    <div class="filter-group">
      <div class="filter-group-title">${title}</div>
      <div class="filter-chips">
        ${vals.map((v) => {
          const value = String(v);
          const active = state.codexFilters[key]?.has(value);
          return `<button type="button" class="filter-chip ${active ? 'active' : ''}" data-filter-group="${key}" data-filter-value="${escapeHtml(value)}">${escapeHtml(label(value))}</button>`;
        }).join('')}
      </div>
    </div>`).join('') + `
    <div class="filter-foot">
      <button class="filter-foot-btn" type="button" data-filter-action="reset">重置</button>
      <button class="filter-foot-btn primary" type="button" data-filter-action="done">完成</button>
    </div>`;
}
function resetCodexFilters() {
  for (const set of Object.values(state.codexFilters || {})) set.clear();
  state.codexDayQualityHidden?.clear();
  updateFilterBadge();
  if (!$('filterPopover')?.classList.contains('hidden')) renderFilterPopover();
  if (state.page === 'codex') renderCodex();
}
function renderCalendar() {
  const pop = $('calendarPopover');
  if (!pop) return;
  const today = getTodayKey();
  let mk = state.calendarMonth;
  if (!/^\d{4}-\d{2}$/.test(mk)) {
    const base = parseDateKey(state.codexDate || today);
    mk = base ? `${base.y}-${pad2(base.m)}` : today.slice(0, 7);
    state.calendarMonth = mk;
  }
  const [year, month] = mk.split('-').map(Number);
  const firstWeekday = new Date(year, month - 1, 1).getDay();
  const offset = (firstWeekday + 6) % 7; // 周一为一周的第一天
  const daysInMonth = new Date(year, month, 0).getDate();
  const cells = [];
  for (let i = 0; i < offset; i++) cells.push('<span class="calendar-day blank"></span>');
  for (let dayNum = 1; dayNum <= daysInMonth; dayNum++) {
    const key = `${year}-${pad2(month)}-${pad2(dayNum)}`;
    const day = state.catchHistory?.days?.[key];
    const records = Array.isArray(day?.records) ? day.records : [];
    const total = records.reduce((sum, r) => sum + (Number(r.count) || 0), 0);
    const cls = ['calendar-day'];
    if (key === today) cls.push('today');
    if (key === state.codexDate) cls.push('selected');
    if (total > 0) cls.push('has-catch');
    const speciesCount = new Set(records.map((r) => r.fish).filter(Boolean)).size;
    const title = total > 0
      ? T(`${key}：${speciesCount} 种鱼 / ${total} 次`, `${key}: ${speciesCount} species / ${total} catches`)
      : T(`${key}：无钓获记录`, `${key}: no catches`);
    cells.push(`<button type="button" class="${cls.join(' ')}" data-cal-day="${key}" aria-label="${escapeHtml(title)}">${dayNum}</button>`);
  }
  pop.innerHTML = `
    <div class="calendar-head">
      <button class="calendar-nav calendar-month-nav" type="button" data-cal-month-step="-1" aria-label="${T('上个月', 'Previous month')}"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14.5 6l-6 6 6 6"/></svg></button>
      <div class="calendar-title-group">
        <button class="calendar-year-btn${state.calendarYearOpen ? ' open' : ''}" type="button" data-cal-year-toggle aria-expanded="${state.calendarYearOpen ? 'true' : 'false'}" data-tip="选择年份">${yearCellLabel(year)}<svg viewBox="0 0 24 24" width="11" height="11" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button>
        <button class="calendar-year-btn${state.calendarMonthOpen ? ' open' : ''}" type="button" data-cal-month-toggle aria-expanded="${state.calendarMonthOpen ? 'true' : 'false'}" data-tip="选择月份">${monthCellLabel(month)}<svg viewBox="0 0 24 24" width="11" height="11" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button>
      </div>
      <button class="calendar-nav calendar-month-nav" type="button" data-cal-month-step="1" aria-label="${T('下个月', 'Next month')}"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9.5 6l6 6-6 6"/></svg></button>
    </div>
    ${state.calendarYearOpen ? renderCalendarYearPanel(year) : state.calendarMonthOpen ? renderCalendarMonthPanel(month) : `
    <div class="calendar-weekdays">${(isEnLang() ? EN_WEEKDAYS : ['一', '二', '三', '四', '五', '六', '日']).map((d) => `<span>${d}</span>`).join('')}</div>
    <div class="calendar-grid">${cells.join('')}</div>`}`;
}
function renderCalendarMonthPanel(currentMonth) {
  const months = [];
  for (let m = 1; m <= 12; m++) {
    months.push(`<button type="button" class="calendar-year-cell${m === currentMonth ? ' selected' : ''}" data-cal-month="${m}">${monthCellLabel(m)}</button>`);
  }
  return `
    <div class="calendar-year-panel calendar-month-panel">
      <div class="calendar-year-grid">${months.join('')}</div>
    </div>`;
}
function renderCalendarYearPanel(currentYear) {
  let start = Number(state.calendarYearPageStart);
  if (!Number.isFinite(start)) start = Math.floor(currentYear / 12) * 12;
  state.calendarYearPageStart = start;
  const todayYear = Number(getTodayKey().slice(0, 4));
  const years = [];
  for (let y = start; y < start + 12; y++) {
    const cls = ['calendar-year-cell'];
    if (y === currentYear) cls.push('selected');
    if (y === todayYear) cls.push('today');
    years.push(`<button type="button" class="${cls.join(' ')}" data-cal-year="${y}">${y}</button>`);
  }
  return `
    <div class="calendar-year-panel">
      <div class="calendar-year-head">
        <button class="calendar-nav" type="button" data-cal-year-page="-1" aria-label="前 12 年"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14.5 6l-6 6 6 6"/></svg></button>
        <span class="calendar-year-range">${start} - ${start + 11}</span>
        <button class="calendar-nav" type="button" data-cal-year-page="1" aria-label="后 12 年"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9.5 6l6 6-6 6"/></svg></button>
      </div>
      <div class="calendar-year-grid">${years.join('')}</div>
    </div>`;
}
function setCalendarOpen(open) {
  const pop = $('calendarPopover');
  const btn = $('codexDateBtn');
  if (!pop) return;
  state.calendarYearOpen = false;
  state.calendarMonthOpen = false;
  if (open) {
    setFilterOpen(false);
    renderCalendar();
  }
  pop.classList.toggle('hidden', !open);
  btn?.classList.toggle('open', open);
  btn?.setAttribute('aria-expanded', open ? 'true' : 'false');
}
function positionFilterPopover() {
  const pop = $('filterPopover');
  const btn = $('codexFilterBtn');
  if (!pop || !btn) return;
  const r = btn.getBoundingClientRect();
  const margin = 12;
  const width = Math.min(480, window.innerWidth - margin * 2);
  // 以筛选按钮中心为基准水平居中，再限制在窗口范围内。
  const centered = r.left + r.width / 2 - width / 2;
  const left = Math.max(margin, Math.min(window.innerWidth - width - margin, centered));
  const top = Math.max(margin, Math.min(window.innerHeight - 180, r.bottom + 8));
  pop.classList.add('fixed-layer');
  pop.style.position = 'fixed';
  pop.style.left = `${Math.round(left)}px`;
  pop.style.top = `${Math.round(top)}px`;
  pop.style.right = 'auto';
  pop.style.width = `${Math.round(width)}px`;
  pop.style.maxWidth = 'none';
  pop.style.maxHeight = `${Math.max(160, Math.floor(window.innerHeight - top - margin))}px`;
  pop.style.zIndex = '9999';
}
function setFilterOpen(open) {
  const pop = $('filterPopover');
  const btn = $('codexFilterBtn');
  if (!pop) return;
  if (open) {
    setCalendarOpen(false);
    renderFilterPopover();
    positionFilterPopover();
    requestAnimationFrame(() => { if (pop.classList.contains('fixed-layer') && !pop.classList.contains('hidden')) positionFilterPopover(); });
  }
  pop.classList.toggle('hidden', !open);
  btn?.classList.toggle('open', open);
  btn?.setAttribute('aria-expanded', open ? 'true' : 'false');
}
function setCodexDate(dateKey) {
  state.codexDate = dateKey || '';
  state.codexDayQualityHidden?.clear();
  if (state.codexDate) {
    state.calendarMonth = state.codexDate.slice(0, 7);
    const [y, m, d] = state.codexDate.split('-');
    if (y && m && d) {
      toast(T(`已选择 ${y}年${Number(m)}月${Number(d)}日`, `Selected ${y}-${m}-${d}`), 'success', 1800);
    }
  }
  setCalendarOpen(false);
  renderCodex();
}

async function switchPage(page, refresh = true) {
  const target = page === 'codex' ? 'codex' : 'control';
  state.page = target;
  $('controlPage')?.classList.toggle('hidden', target !== 'control');
  $('codexPage')?.classList.toggle('hidden', target !== 'codex');
  $('banner')?.classList.toggle('hidden', target === 'codex');
  document.querySelectorAll('#pageTabs .titlebar-tab').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.page === target);
  });
  if (target === 'codex') {
    const defaultView = codexDefaultView();
    state.codexDate = defaultView === 'today' ? getTodayKey() : '';
    state.codexDayQualityHidden?.clear();
    if (state.codexDate) state.calendarMonth = state.codexDate.slice(0, 7);
    renderCodex();
    if (refresh) {
      try {
        const history = await call('get_catch_history');
        applyCatchHistory(history);
      } catch (e) {
        console.error('get_catch_history failed', e);
      }
    }
  } else {
    setCalendarOpen(false);
    setFilterOpen(false);
  }
}
