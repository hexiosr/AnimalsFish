/* AnimalsFish Tauri frontend */
let invoke = null;
let listen = null;

const ICONS = {
  cast: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 17c5-2 9-6 12-11"/><path d="M16 6l3-3"/><circle cx="19" cy="11" r="2"/><path d="M19 13v5"/></svg>`,
  gauge: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12a7 7 0 0 1 12-4.9"/><path d="M19 4v4h-4"/><path d="M19 12a7 7 0 0 1-12 4.9"/><path d="M5 20v-4h4"/></svg>`,
  reel: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 16c5-2 9-6 12-11"/><circle cx="19" cy="12" r="2.2"/><path d="M19 14.2V19"/></svg>`,
  release: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 15c4-1 7-4 9-8"/><path d="M6 19c4-1 8-4 11-9"/><path d="M17 6l3-3"/></svg>`,
  cycle: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M20 11a8 8 0 0 0-14.3-3.9L4 9"/><path d="M4 4v5h5"/><path d="M4 13a8 8 0 0 0 14.3 3.9L20 15"/><path d="M20 20v-5h-5"/></svg>`,
  pulls: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M19 8a8 8 0 1 0 1 6"/><path d="M20 4v4h-4"/><path d="M12 8v4l2.5 1.5"/></svg>`,
  keyboard: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="2.5" y="6" width="19" height="12" rx="3"/><path d="M6 10h1M9.5 10h1M13 10h1M16.5 10h1M7 14h10"/></svg>`,
  gamepad: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M7 8h10a4 4 0 0 1 3.8 5l-.8 3.2a2.2 2.2 0 0 1-4 .7L15 15H9l-1 1.9a2.2 2.2 0 0 1-4-.7L3.2 13A4 4 0 0 1 7 8z"/><path d="M7.5 11v3M6 12.5h3"/><circle cx="16" cy="11.5" r=".8" fill="currentColor"/><circle cx="18" cy="13.2" r=".8" fill="currentColor"/></svg>`,
  jiashi: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4l8.5 15h-17L12 4z"/><path d="M12 9.5v4.2M12 16.5h.01"/></svg>`,
  eye: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 12s3.5-6 9.5-6 9.5 6 9.5 6-3.5 6-9.5 6-9.5-6-9.5-6z"/><circle cx="12" cy="12" r="2.7"/></svg>`,
  sliders: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7h10M18 7h2M4 12h4M12 12h8M4 17h13M20 17h0"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="19" cy="17" r="2"/></svg>`,
  reset: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/></svg>`,
  update: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7.5v8"/><path d="M8.5 12L12 15.5 15.5 12"/></svg>`,
  fishCoin: `<svg viewBox="0 0 24 24" aria-hidden="true"><defs><linearGradient id="fishCoinGrad" x1="0.25" y1="0.1" x2="0.8" y2="0.95"><stop offset="0" stop-color="#FFE4B0"/><stop offset="0.55" stop-color="#F7BF6A"/><stop offset="1" stop-color="#ECA451"/></linearGradient></defs><path d="M17.9 4.5c1.7-.1 2.8 1.2 2.7 3.3-.2 2.7-1.4 5.5-3.5 7.8-1.7 1.8-3.8 3.1-5.3 4.5-.3.3-.3.8 0 1.3l.3.5c.4.7-.2 1.3-1 1-1.4-.6-2.6-1.6-3.1-2.8-.2-.6-.7-.9-1.4-.8l-1.6.4c-.9.2-1.4-.7-.8-1.4 1.1-1.2 2.7-1.9 4.3-2 .4 0 .7-.3.7-.7-.3-2.2-.9-4.5.5-6.4 1.5-2 4.9-4.1 7.9-4.6z" fill="url(#fishCoinGrad)"/><ellipse cx="16.6" cy="8.3" rx="1.15" ry="1.05" fill="#AD651F"/></svg>`,
  closeMin: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="5" width="16" height="14" rx="2.5"/><path d="M8 12h8"/></svg>`,
  debug: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="6" width="18" height="14" rx="3"/><circle cx="12" cy="13" r="3.4"/><path d="M8.2 6l1.4-2h4.8l1.4 2"/></svg>`,
  fish: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M20.5 12c-2.2-3.4-5.6-5.2-9.5-5.2-3.2 0-5.8 1.6-7.8 5.2 2 3.6 4.6 5.2 7.8 5.2 3.9 0 7.3-1.8 9.5-5.2z"/><path d="M3.2 12L1 8.6v6.8L3.2 12z"/><circle cx="16.2" cy="11" r=".8" fill="currentColor" stroke="none"/></svg>`,
};

const state = {
  config: null,
  status: '已停止',
  paused: true,
  logs: [],
  fishCatalog: [],
  catchHistory: { today: '', days: {}, quality_records: {}, cleared_fish: [] },
  codexModalFish: '',
  codexModalForm: -1,
  codexModalQuality: '',
  codexModalDetail: null,
  codexEntries: [],
  codexView: null,
  codexRenderSeq: 0,
  codexDetailSeq: 0,
  codexFilterOptionsCache: null,
  codexCategory: 'fish',
  codexDayQualityHidden: new Set(),
  codexSearch: '',
  codexSearchTimer: null,
  codexDate: '',
  calendarMonth: '',
  codexFilters: {
    type: new Set(),
    location: new Set(),
    time: new Set(),
    weather: new Set(),
    season: new Set(),
    rarity: new Set(),
  },
  page: 'control',
  dataDir: '',
  elapsedBeforeMs: 0,
  runStartedAt: null,
  timerHandle: null,
  updateInfo: null,
};

const ui = {
  draft: null,
  draftKey: null,
  fishMeta: {},
  langMode: null,
  captureTarget: null,
  gamepadCapturing: false,
  gamepadButton: null,
  gamepadPressStart: 0,
  gamepadTimer: null,
  dropdown: null,
  modalResolve: null,
  bootLoaded: false,
  updateChecking: false,
  promptedUpdateVersion: '',
  maximizeSyncTimer: null,
};

// ---------- helpers ----------
const $ = (id) => document.getElementById(id);

function escapeHtml(v) {
  return String(v ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

function toast(message, type = 'success', duration = 2400, extraClass = '') {
  const stack = $('toastStack');
  if (!stack) return;
  // 品质解锁提示同一时间只保留最新一条：连续点品质圆点时替换上一条，不再层层堆叠盖住弹窗。
  if (extraClass.includes('quality-tone')) {
    stack.querySelectorAll('.toast.quality-tone').forEach((old) => old.remove());
  }
  const el = document.createElement('div');
  el.className = `toast ${type}${extraClass ? ` ${extraClass}` : ''}`;
  el.textContent = message;
  stack.appendChild(el);
  setTimeout(() => {
    el.classList.add('out');
    setTimeout(() => el.remove(), 280);
  }, duration);
}

function errMsg(e) {
  if (e == null) return '未知错误';
  if (typeof e === 'string') return e;
  return e.message || String(e);
}

async function call(cmd, args) {
  return invoke(cmd, args || {});
}

function currentPreset() {
  const cfg = state.config;
  if (!cfg) return null;
  return cfg.presets[cfg.current_preset] || null;
}

function sortedPresetKeys() {
  const keys = Object.keys(state.config?.presets || {});
  return keys.sort((a, b) => {
    const na = /^\d+$/.test(a) ? Number(a) : Infinity;
    const nb = /^\d+$/.test(b) ? Number(b) : Infinity;
    if (na !== nb) return na - nb;
    return a.localeCompare(b);
  });
}

function isDefaultSlot(key) {
  return key === '1' || key === '2';
}

function isDefaultPresetDisplayName(name) {
  return name === '智能钓鱼' || name === '预设参数';
}

function uniqueDisplayName(base, excludeKey) {
  const clean = (base || '').trim() || '新预设';
  const names = new Set(
    Object.entries(state.config.presets)
      .filter(([k]) => k !== excludeKey)
      .map(([, p]) => p.display_name)
  );
  if (!names.has(clean)) return clean;
  let n = 2;
  while (names.has(`${clean}${n}`)) n++;
  return `${clean}${n}`;
}

// ---------- theme ----------
function effectiveTheme(mode) {
  if (mode === 'Dark') return 'dark';
  if (mode === 'Light') return 'light';
  return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

function applyTheme(mode) {
  const theme = effectiveTheme(mode || 'Light');
  document.documentElement.dataset.theme = theme;
  document.querySelectorAll('#titlebarTheme .titlebar-theme-btn').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.themeMode === mode);
  });
}

// ---------- language (简体 / 繁體) ----------
function normalizeLanguage(mode) {
  if (mode === 'traditional') return 'traditional';
  if (mode === 'english') return 'english';
  return 'simplified';
}

function isEnLang() {
  return window.I18N?.mode === 'english';
}

// 语言相关的动态文案：简体 / 繁体共用一个中文串（繁体由引擎自动转），英文时用第二段。
function T(zh, en) {
  return isEnLang() ? en : zh;
}

function applyMapLanguage(lang) {
  const img = document.querySelector('#mapBackdrop img');
  if (!img) return;
  const next = lang === 'english'
    ? 'assets/images/fishing-map-en.png'
    : lang === 'traditional'
      ? 'assets/images/fishing-map-tw.png'
      : 'assets/images/fishing-map.png';
  if (img.getAttribute('src') !== next) img.setAttribute('src', next);
}

function applyLanguage(mode) {
  const lang = normalizeLanguage(mode);
  document.querySelectorAll('#titlebarLang .titlebar-theme-btn').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.langMode === lang);
  });
  const changed = normalizeLanguage(ui.langMode) !== lang;
  ui.langMode = lang;
  if (window.I18N) window.I18N.setMode(lang);
  // 语言按钮本身固定显示“简体 / 繁體 / EN”，不参与转换，所以提示语在这里按当前语言单独设置。
  const tips = lang === 'english'
    ? { simplified: 'Language: Simplified Chinese', traditional: 'Language: Traditional Chinese', english: 'Language: English' }
    : lang === 'traditional'
      ? { simplified: '介面語言：簡體中文', traditional: '介面語言：繁體中文', english: '介面語言：English' }
      : { simplified: '界面语言：简体中文', traditional: '界面语言：繁體中文', english: '界面语言：English' };
  document.querySelectorAll('#titlebarLang .titlebar-theme-btn').forEach((btn) => {
    if (tips[btn.dataset.langMode]) btn.dataset.tip = tips[btn.dataset.langMode];
  });
  applyMapLanguage(lang);
  return changed;
}

// 图鉴里展示的鱼名：简体直接用 name，繁体用 fish.json 的 name_tw（个别仍含简体字时再转一次兜底），
// 英文用官方 name_en（缺失时回落到 name）。简体模式绝不能走简->繁转换。
function fishDisplayName(fish) {
  if (!fish) return '';
  const i18n = window.I18N;
  if (i18n?.isEnglish()) return fish.name_en && String(fish.name_en).trim() ? String(fish.name_en).trim() : String(fish.name || '');
  if (i18n?.isTraditional()) {
    // name_tw 已是官方繁体名，直接用；只有缺 name_tw 的旧数据才退回到把简体名转繁体。
    const tw = fish.name_tw && String(fish.name_tw).trim() ? String(fish.name_tw).trim() : '';
    return tw || i18n.convert(String(fish.name || ''));
  }
  return String(fish.name || '');
}

// 特殊物品在不同品质下拥有独立的官方名称（简 / 繁 / 英）。
const FISH_FORM_LOCAL_NAMES = {
  '金蛙': [
    ['蝌蚪宝宝', '蝌蚪寶寶', 'Baby Tadpole'],
    ['大蝌蚪', '大蝌蚪', 'Big Tadpole'],
    ['幼蛙', '幼蛙', 'Froglet'],
    ['青蛙', '青蛙', 'Frog'],
    ['金蛙', '金蛙', 'Golden Frog'],
  ],
  '不明的机械': [
    ['远古晶石', '遠古晶石', 'Ancient Crystal'],
    ['原始骨刀', '原始骨刀', 'Bone Blade'],
    ['冰封橡果', '冰封橡果', 'Frozen Acorn'],
    ['剑齿虎头骨', '劍齒虎頭骨', 'Sabertooth Skull'],
    ['不明的机械', '不明的機械', 'Unknown Device'],
  ],
};

function fishFormDisplayName(fish, formIdx) {
  const rows = FISH_FORM_LOCAL_NAMES[fish?.name];
  const row = rows && Number.isInteger(formIdx) ? rows[formIdx] : null;
  if (!row) return fishDisplayName(fish);
  if (isEnLang()) return row[2];
  if (window.I18N?.isTraditional?.()) return row[1];
  return row[0];
}

// 未选中/空状态统一使用对应页签的官方图标（鱼类 / 其它），避免回退到旧版线稿小鱼。
function codexEmptyIconHtml() {
  const kind = state.codexCategory === 'other' ? 'other' : 'fish';
  return `<span class="codex-empty-icon codex-empty-${kind}" aria-hidden="true"></span>`;
}

function fishDisplayNameByKey(fishName) {
  const fish = (state.fishCatalog || []).find((f) => f && f.name === fishName);
  return fish ? fishDisplayName(fish) : fishName;
}

// ---------- config / draft ----------
function resetFishDraft() {
  const p = currentPreset();
  if (!p) {
    ui.draft = null;
    return;
  }
  ui.draft = {
    cast_time: Number(p.cast_time ?? 0.1),
    release_time: Number(p.release_time ?? 0.2),
    max_pulls: Number(p.max_pulls ?? 99),
    cycle_interval: Number(p.cycle_interval ?? 0.1),
    reel_in_time: Number(p.reel_in_time ?? 0.4),
    smart_velocity_threshold: Number(p.smart_velocity_threshold ?? 15.0),
  };
  ui.draftKey = state.config.current_preset;
}

function applyConfig(cfg, resetDraft = false) {
  if (!cfg) return;
  if (ui.dropdown) closeDropdown();
  hideTooltip();
  const prevKey = ui.draftKey;
  state.config = cfg;
  if (resetDraft || !ui.draft || prevKey !== cfg.current_preset) {
    resetFishDraft();
  }
  applyTheme(cfg.global_settings.theme);
  if (window.I18N?.setProtectedNames) {
    window.I18N.setProtectedNames(
      Object.values(cfg.presets || {})
        .map((p) => p?.display_name)
        .filter((name) => name && !isDefaultPresetDisplayName(name))
    );
  }
  const langChanged = applyLanguage(cfg.global_settings.language);
  if (langChanged) renderLogs();
  renderBanner();
  renderFish();
  renderGlobal();
  if (langChanged && state.page === 'codex') {
    // 语言切换后重新渲染，让鱼名等按当前语言显示。
    renderCodex();
  }
}

