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
  reset: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M20 11a8 8 0 1 0 2 5.5"/><path d="M20 5v6h-6"/></svg>`,
  update: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 16V4"/><path d="M8 8l4-4 4 4"/><path d="M4 16v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/></svg>`,
  fish: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M20.5 12c-2.2-3.4-5.6-5.2-9.5-5.2-3.2 0-5.8 1.6-7.8 5.2 2 3.6 4.6 5.2 7.8 5.2 3.9 0 7.3-1.8 9.5-5.2z"/><path d="M3.2 12L1 8.6v6.8L3.2 12z"/><circle cx="16.2" cy="11" r=".8" fill="currentColor" stroke="none"/></svg>`,
};

const state = {
  config: null,
  status: '已停止',
  paused: true,
  logs: [],
  fishCatalog: [],
  catchHistory: { today: '', days: {}, max_weights: {}, selected_qualities: {} },
  codexModalFish: '',
  codexModalForm: -1,
  codexModalQuality: '',
  codexModalDetail: null,
  codexRenderSeq: 0,
  codexFilterOptionsCache: null,
  codexSort: 'default',
  codexSortReverse: false,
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
  const langChanged = applyLanguage(cfg.global_settings.language);
  if (langChanged) renderLogs();
  renderBanner();
  renderFish();
  renderGlobal();
  if (langChanged && state.page === 'codex') {
    // 语言切换后重新渲染，让鱼名等按当前语言显示。
    renderCodex();
    if (state.codexModalFish && !$('codexModal')?.classList.contains('hidden')) renderCodexModal();
  }
}

// ---------- banner ----------
function renderBanner() {
  hideTooltip();
  const cfg = state.config;
  if (!cfg) return;
  const cur = currentPreset();
  const g = cfg.global_settings;

  $('presetSelectText').textContent = cur ? cur.display_name : '';
  const presetIdx = sortedPresetKeys().indexOf(cfg.current_preset);
  const presetHotkeyText = presetIdx >= 0 && presetIdx < 9
    ? `${g.preset_hotkey_modifier}+${presetIdx + 1}`
    : '';
  const presetHotkeyEl = $('presetSelectHotkey');
  if (presetHotkeyEl) presetHotkeyEl.textContent = presetHotkeyText;
  $('presetSelectBtn').removeAttribute('data-tip');
  const canEdit = !isDefaultSlot(cfg.current_preset);
  $('renamePresetBtn').disabled = !canEdit;
  $('deletePresetBtn').disabled = !canEdit || sortedPresetKeys().length <= 2;

  $('switchKeyText').textContent = g.preset_hotkey_modifier;
  $('switchKeyBtn').dataset.tip = `按住绑定的切换快捷键 + 数字 1-9 切换对应序号预设`;

  const autoUpdateOn = g.auto_update !== false;
  $('autoUpdateSwitch')?.classList.toggle('on', autoUpdateOn);
  if ($('autoUpdateSwitch')) {
    $('autoUpdateSwitch').dataset.tip = autoUpdateOn
      ? '已开启：发现新版本时会自动弹出更新窗口'
      : '已关闭：有新版本时只在底部“检查更新”显示红点';
  }

  $('debugSwitch').classList.toggle('on', !!g.enable_debug_hotkey);
  const dbgField = $('debugSwitch')?.closest('.debug-field');
  if (dbgField) dbgField.classList.toggle('debug-off', !g.enable_debug_hotkey);
  const dbgKey = $('debugHotkeyBtn');
  dbgKey.classList.remove('hidden');
  dbgKey.classList.toggle('disabled', !g.enable_debug_hotkey);
  dbgKey.textContent = g.debug_hotkey;
  dbgKey.dataset.tip = g.enable_debug_hotkey
    ? '调试截图快捷键（点击后按下新快捷键）'
    : '调试已关闭，开启调试开关后可修改快捷键';

  $('pinBtn').classList.toggle('pinned', !!g.always_on_top);
  $('pinBtn').title = g.always_on_top ? '取消置顶' : '置顶窗口';
}

// ---------- fish card ----------
function makeItemHtml(icon, title, sub, rightHtml, extraClass = '') {
  return `<div class="item ${extraClass}">
    <div class="item-icon">${icon}</div>
    <div class="item-text">
      <div class="item-title" title="${escapeHtml(title)}">${escapeHtml(title)}</div>
      <div class="item-sub" title="${escapeHtml(sub)}">${escapeHtml(sub)}</div>
    </div>
    ${rightHtml}
  </div>`;
}

function stepperHtml(field, meta) {
  const val = formatFishValue(field, meta.decimals);
  return `<div class="stepper">
    <button class="step-btn" data-step-field="${field}" data-dir="-1" aria-label="减少">−</button>
    <input class="step-value" data-value-field="${field}" readonly tabindex="-1" value="${val}" />
    <button class="step-btn" data-step-field="${field}" data-dir="1" aria-label="增加">+</button>
  </div>`;
}

function formatFishValue(field, decimals) {
  const v = Number(ui.draft?.[field] ?? 0);
  return v.toFixed(decimals);
}

function renderFish() {
  hideTooltip();
  const cfg = state.config;
  const preset = currentPreset();
  const grid = $('fishGrid');
  if (!cfg || !preset || !ui.draft) {
    grid.innerHTML = '';
    return;
  }
  const smart = preset.template_name === '智能钓鱼';
  ui.fishMeta = {
    cast_time: { min: 0.01, max: 10, step: 0.1, decimals: 2 },
    release_time: { min: 0.01, max: 10, step: 0.1, decimals: 2 },
    cycle_interval: { min: 0.01, max: 10, step: 0.1, decimals: 2 },
    max_pulls: { min: 1, max: 100, step: 1, decimals: 0 },
    ...(smart
      ? { smart_velocity_threshold: { min: 1, max: 30, step: 0.5, decimals: 1 } }
      : { reel_in_time: { min: 0.01, max: 10, step: 0.1, decimals: 2 } }),
  };

  const dynamicField = smart ? 'smart_velocity_threshold' : 'reel_in_time';
  const dynamicTitle = smart ? '智能松手阈值' : '收线时间';
  const dynamicSub = smart ? '指针角速度超过该阈值时提前放线 (°/s)' : '按住收线键的持续时间 (秒)';
  const dynamicIcon = smart ? ICONS.gauge : ICONS.reel;

  grid.innerHTML = [
    makeItemHtml(ICONS.cast, '抛竿时间', '按下抛竿键的持续时间 (秒)', stepperHtml('cast_time', ui.fishMeta.cast_time)),
    `<div id="dynamicSlot">${makeItemHtml(dynamicIcon, dynamicTitle, dynamicSub, stepperHtml(dynamicField, ui.fishMeta[dynamicField]))}</div>`,
    makeItemHtml(ICONS.release, '放线时间', '智能收竿下仍生效，松手后放线时长 (秒)', stepperHtml('release_time', ui.fishMeta.release_time)),
    makeItemHtml(ICONS.cycle, '循环间隔', '两次循环之间的等待时间 (秒)', stepperHtml('cycle_interval', ui.fishMeta.cycle_interval)),
    makeItemHtml(ICONS.pulls, '最大拉竿次数', '单次钓鱼过程中的最大拉竿尝试次数', stepperHtml('max_pulls', ui.fishMeta.max_pulls)),
    `<div class="actions-cell">
      <button class="btn restore-btn" id="fishRestoreBtn">恢复默认</button>
      <button class="btn primary-btn" id="fishSaveBtn">保存钓鱼配置</button>
    </div>`,
  ].join('');

  // replace the dynamic wrapper with its actual grid item (avoid double wrapper breaking grid)
  const dynWrapper = $('dynamicSlot');
  if (dynWrapper) {
    const inner = dynWrapper.firstElementChild;
    if (inner) dynWrapper.replaceWith(inner);
  }

  grid.querySelectorAll('.step-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const field = btn.dataset.stepField;
      const dir = Number(btn.dataset.dir);
      bumpFishValue(field, dir);
    });
  });
  $('fishRestoreBtn').addEventListener('click', onFishRestore);
  $('fishSaveBtn').addEventListener('click', onFishSave);
}

function bumpFishValue(field, dir) {
  const meta = ui.fishMeta[field];
  if (!meta || !ui.draft) return;
  const step = Number(meta.step);
  const min = Number(meta.min);
  const max = Number(meta.max);
  const p = 10 ** meta.decimals;
  let next = Number(ui.draft[field] ?? 0) + dir * step;
  next = Math.min(max, Math.max(min, next));
  next = Math.round((next + Number.EPSILON) * p) / p;
  ui.draft[field] = next;
  const input = document.querySelector(`[data-value-field="${field}"]`);
  if (input) input.value = next.toFixed(meta.decimals);
}

async function onFishRestore() {
  const key = state.config.current_preset;
  try {
    const def = await call('reset_preset_defaults', { key });
    if (!ui.draft) return;
    ui.draft.cast_time = Number(def.cast_time ?? ui.draft.cast_time);
    ui.draft.release_time = Number(def.release_time ?? ui.draft.release_time);
    ui.draft.max_pulls = Number(def.max_pulls ?? ui.draft.max_pulls);
    ui.draft.cycle_interval = Number(def.cycle_interval ?? ui.draft.cycle_interval);
    if (def.reel_in_time != null) ui.draft.reel_in_time = Number(def.reel_in_time);
    if (def.smart_velocity_threshold != null) ui.draft.smart_velocity_threshold = Number(def.smart_velocity_threshold);
    renderFish();
    toast('已恢复当前模板默认值（尚未保存）', 'error', 2200);
  } catch (e) {
    toast(`恢复默认失败：${errMsg(e)}`, 'error');
  }
}

async function onFishSave() {
  const preset = currentPreset();
  if (!preset || !ui.draft) return;
  const smart = preset.template_name === '智能钓鱼';
  const payload = {
    template_name: preset.template_name,
    display_name: preset.display_name,
    cast_time: Number(ui.draft.cast_time),
    release_time: Number(ui.draft.release_time),
    max_pulls: Math.round(Number(ui.draft.max_pulls)),
    cycle_interval: Number(ui.draft.cycle_interval),
    reel_in_time: smart ? null : Number(ui.draft.reel_in_time),
    smart_velocity_threshold: smart ? Number(ui.draft.smart_velocity_threshold) : null,
  };
  try {
    const cfg = await call('save_preset', { key: state.config.current_preset, preset: payload });
    applyConfig(cfg, false);
    toast('钓鱼配置已保存', 'success');
  } catch (e) {
    toast(`保存失败：${errMsg(e)}`, 'error');
  }
}

// ---------- global card ----------
function gamepadMappingLabel(mapping) {
  if (!mapping || !mapping.button) return 'LS';
  return mapping.button;
}

function switchHtml(id, on) {
  return `<button class="switch ${on ? 'on' : ''}" id="${id}" aria-label="开关"></button>`;
}

function renderGlobal() {
  hideTooltip();
  const cfg = state.config;
  const grid = $('globalGrid');
  if (!cfg) return;
  const g = cfg.global_settings;
  const mapping = g.gamepad_mappings?.toggle || { button: 'LS', mode: 'press', hold_ms: 500 };
  const jitter = Number(g.jitter_range || 0);
  const pct = Math.round((jitter / 30) * 100);
  const keyboardOn = g.enable_keyboard !== false;

  grid.innerHTML = [
    makeItemHtml(
      ICONS.keyboard,
      '启动/暂停键盘快捷键',
      '设置启动/暂停脚本的键盘快捷键',
      `<div class="control-row">
        <button class="key-pill keyboard-toggle ${keyboardOn ? '' : 'disabled'}" id="keyboardHotkeyBtn" data-tip="${keyboardOn ? '点击后按下新的键盘快捷键（支持鼠标侧键）' : '请先开启右侧开关'}">${escapeHtml(g.hotkey)}</button>
        ${switchHtml('keyboardSwitch', keyboardOn)}
      </div>`,
      keyboardOn ? '' : 'item-off'
    ),
    makeItemHtml(
      ICONS.gamepad,
      '启动/暂停手柄快捷键',
      '设置启动/暂停脚本的手柄快捷键',
      `<div class="control-row">
        <button class="key-pill gamepad-toggle ${g.enable_gamepad ? '' : 'disabled'}" id="gamepadHotkeyBtn" data-tip="${g.enable_gamepad ? '点击后按下手柄按键完成绑定' : '请先开启右侧开关'}">${escapeHtml(gamepadMappingLabel(mapping))}</button>
        ${switchHtml('gamepadSwitch', g.enable_gamepad)}
      </div>`,
      g.enable_gamepad ? '' : 'item-off'
    ),
    makeItemHtml(ICONS.jiashi, '自动加时', "检测到加时弹窗时自动点击'是'", switchHtml('jiashiSwitch', g.enable_jiashi), g.enable_jiashi ? '' : 'item-off'),
    makeItemHtml(ICONS.eye, '视觉防挂机', '检测挂机弹窗并自动点击恢复', switchHtml('afkSwitch', g.enable_anti_afk), g.enable_anti_afk ? '' : 'item-off'),
    makeItemHtml(
      ICONS.sliders,
      '时间抖动范围',
      // 后端只对“放线时间”做随机抖动（见 worker.rs 的 add_jitter），抛竿时长决定抛竿力度，不做抖动。
      '放线时间的随机波动百分比',
      `<div class="control-row">
        <input class="jitter-range" id="jitterRange" type="range" min="0" max="30" step="1" value="${jitter}" style="--pct:${pct}%" />
        <span class="jitter-label" id="jitterLabel">${jitter}%</span>
      </div>`
    ),
    makeItemHtml(ICONS.reset, '恢复默认热键', '将所有快捷键恢复为默认值', `<button class="btn restore-hotkey-btn" id="resetHotkeysBtn">恢复</button>`),
  ].join('');

  $('keyboardHotkeyBtn').addEventListener('click', () => {
    if (state.config.global_settings.enable_keyboard === false) {
      toast('请先开启右侧的键盘快捷键开关', 'success', 1800);
      return;
    }
    beginKeyCapture('hotkey');
  });
  $('keyboardSwitch').addEventListener('click', () => {
    const next = state.config.global_settings.enable_keyboard === false;
    if (!next && ui.captureTarget === 'hotkey') endCaptureUi();
    saveGlobal({ enable_keyboard: next });
  });
  $('gamepadSwitch').addEventListener('click', () => saveGlobal({ enable_gamepad: !g.enable_gamepad }));
  $('gamepadHotkeyBtn').addEventListener('click', () => {
    if (!state.config.global_settings.enable_gamepad) {
      toast('请先开启右侧的手柄快捷键开关', 'success', 1800);
      return;
    }
    beginGamepadCapture();
  });
  $('jiashiSwitch').addEventListener('click', () => saveGlobal({ enable_jiashi: !g.enable_jiashi }));
  $('afkSwitch').addEventListener('click', () => saveGlobal({ enable_anti_afk: !g.enable_anti_afk }));

  const range = $('jitterRange');
  const label = $('jitterLabel');
  range.addEventListener('input', () => {
    const v = Number(range.value);
    range.style.setProperty('--pct', `${Math.round((v / 30) * 100)}%`);
    label.textContent = `${v}%`;
  });
  range.addEventListener('change', () => {
    saveGlobal({ jitter_range: Number(range.value) });
  });

  $('resetHotkeysBtn').addEventListener('click', async () => {
    try {
      const cfg2 = await call('reset_hotkeys');
      applyConfig(cfg2, false);
      endCaptureUi();
      toast('已恢复默认热键', 'error');
    } catch (e) {
      toast(`恢复失败：${errMsg(e)}`, 'error');
    }
  });
}

async function saveGlobal(patch) {
  if (!state.config) return null;
  const settings = JSON.parse(JSON.stringify(state.config.global_settings));
  Object.assign(settings, patch);
  try {
    const cfg = await call('save_global_settings', { settings });
    applyConfig(cfg, false);
    return cfg;
  } catch (e) {
    toast(`保存设置失败：${errMsg(e)}`, 'error');
    return null;
  }
}

// ---------- dropdown ----------
function closeDropdown() {
  if (!ui.dropdown) return;
  const { el, anchor } = ui.dropdown;
  el.classList.add('hidden');
  el.innerHTML = '';
  anchor.classList.remove('open');
  ui.dropdown = null;
}

function openDropdown(anchor, items, onPick, minWidth = 160) {
  if (ui.dropdown && ui.dropdown.anchor === anchor) {
    closeDropdown();
    return;
  }
  closeDropdown();
  hideTooltip();
  const el = $('dropdown');
  el.innerHTML = '';
  el.style.minWidth = `${Math.max(minWidth, anchor.offsetWidth)}px`;
  for (const item of items) {
    const btn = document.createElement('button');
    btn.className = `dropdown-item ${item.selected ? 'selected' : ''}`;
    btn.innerHTML = `<span class="dropdown-label">${escapeHtml(item.label)}</span>${
      item.hint ? `<span class="dropdown-hint">${escapeHtml(item.hint)}</span>` : ''
    }`;
    if (item.tip) btn.dataset.tip = item.tip;
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      closeDropdown();
      onPick(item.value);
    });
    el.appendChild(btn);
  }
  const rect = anchor.getBoundingClientRect();
  el.style.left = `${Math.max(8, rect.left)}px`;
  el.style.top = `${rect.bottom + 6}px`;
  el.classList.remove('hidden');
  anchor.classList.add('open');
  ui.dropdown = { el, anchor };
  // adjust horizontal overflow after measured
  requestAnimationFrame(() => {
    const r = el.getBoundingClientRect();
    if (r.right > window.innerWidth - 8) {
      el.style.left = `${Math.max(8, window.innerWidth - 8 - r.width)}px`;
    }
  });
}

// open preset dropdown
function openPresetDropdown() {
  const cfg = state.config;
  const keys = sortedPresetKeys();
  const items = keys.map((key) => {
    const p = cfg.presets[key];
    return {
      value: key,
      label: p.display_name,
      selected: key === cfg.current_preset,
    };
  });
  openDropdown($('presetSelectBtn'), items, async (key) => {
    if (key === state.config.current_preset) return;
    try {
      const next = await call('switch_preset', { key });
      applyConfig(next, true);
    } catch (e) {
      toast(`切换预设失败：${errMsg(e)}`, 'error');
    }
  }, 240);
}

function codexDefaultView() {
  return state.config?.global_settings?.codex_default_view === 'today' ? 'today' : 'all';
}

function openCodexViewDropdown() {
  const current = codexDefaultView();
  const items = [
    { value: 'all', label: '全部鱼类', selected: current === 'all' },
    { value: 'today', label: '今日钓获', selected: current === 'today' },
  ];
  openDropdown(
    $('codexViewSelectBtn'),
    items,
    async (val) => {
      const next = val === 'today' ? 'today' : 'all';
      if (next === codexDefaultView()) return;
      const cfg = await saveGlobal({ codex_default_view: next });
      if (!cfg) return;
      const viewText = $('codexViewSelectText');
      if (viewText) viewText.textContent = next === 'today' ? '今日钓获' : '全部鱼类';
      toast(`默认视图已设为「${next === 'today' ? '今日钓获' : '全部鱼类'}」，下次进入图鉴生效`, 'success', 2400);
    },
    180
  );
}

function openSwitchKeyDropdown() {
  const cur = state.config.global_settings.preset_hotkey_modifier;
  const options = ['Ctrl', 'Alt', 'Shift'];
  openDropdown(
    $('switchKeyBtn'),
    options.map((v) => ({ value: v, label: v, selected: v === cur })),
    async (val) => {
      if (val === state.config.global_settings.preset_hotkey_modifier) return;
      const cfg = await saveGlobal({ preset_hotkey_modifier: val });
      if (cfg) toast(`切换快捷键已设为 ${val}`, 'success', 1800);
    },
    100
  );
}

// ---------- modal ----------
function openModal({ title, message = '', input = undefined, placeholder = '', confirmText = '确定', danger = false, titleClass = '', panelClass = '', dismissible = true }) {
  return new Promise((resolve) => {
    ui.modalResolve = resolve;
    ui.modalDismissible = dismissible;
    const panel = $('modal');
    if (panel) panel.className = `glass modal${panelClass ? ` ${panelClass}` : ''}`;
    const titleEl = $('modalTitle');
    titleEl.textContent = title;
    titleEl.className = titleClass;
    const msg = $('modalMessage');
    msg.textContent = message;
    msg.classList.toggle('hidden', !message);
    const inputEl = $('modalInput');
    if (input === undefined) {
      inputEl.classList.add('hidden');
      inputEl.value = '';
    } else {
      inputEl.classList.remove('hidden');
      inputEl.value = input;
      inputEl.placeholder = placeholder;
    }
    const confirmBtn = $('modalConfirm');
    confirmBtn.textContent = confirmText;
    confirmBtn.style.background = danger
      ? 'linear-gradient(180deg, #ef4444, #dc2626)'
      : '';
    confirmBtn.style.borderColor = danger ? 'rgba(239,68,68,.65)' : '';
    $('modalBackdrop').classList.remove('hidden');
    setTimeout(() => {
      if (input !== undefined) {
        inputEl.focus();
        inputEl.select();
      } else {
        confirmBtn.focus();
      }
    }, 30);
  });
}

function closeModal(result) {
  $('modalBackdrop').classList.add('hidden');
  ui.modalDismissible = true;
  const r = ui.modalResolve;
  ui.modalResolve = null;
  if (r) r(result);
}

function confirmModal() {
  const inputEl = $('modalInput');
  if (!inputEl.classList.contains('hidden')) {
    const v = inputEl.value.trim();
    if (!v) {
      toast('请输入预设名称', 'success', 1800);
      return;
    }
    closeModal(v);
  } else {
    closeModal(true);
  }
}

// ---------- key / gamepad capture ----------
function normalizeKeyEvent(e) {
  const code = e.code || '';
  if (code.startsWith('Key')) return code.slice(3).toUpperCase();
  if (code.startsWith('Digit')) return code.slice(5);
  if (code.startsWith('Numpad') && /\d$/.test(code)) return code.slice(-1);
  if (/^F([1-9]|1\d|2[0-4])$/.test(code)) return code.toUpperCase();
  switch (code) {
    case 'Space': return 'SPACE';
    case 'Enter': case 'NumpadEnter': return 'ENTER';
    case 'Tab': return 'TAB';
    case 'Backspace': return 'BACKSPACE';
    case 'Delete': return 'DELETE';
    case 'Insert': return 'INSERT';
    case 'Home': return 'HOME';
    case 'End': return 'END';
    case 'PageUp': return 'PAGEUP';
    case 'PageDown': return 'PAGEDOWN';
    case 'ArrowUp': return 'UP';
    case 'ArrowDown': return 'DOWN';
    case 'ArrowLeft': return 'LEFT';
    case 'ArrowRight': return 'RIGHT';
    default: {
      if (e.key && e.key.length === 1 && e.key !== ' ') return e.key.toUpperCase();
      return '';
    }
  }
}

function captureButtonFor(target) {
  if (target === 'hotkey') return $('keyboardHotkeyBtn');
  if (target === 'debug_hotkey') return $('debugHotkeyBtn');
  return null;
}

function beginKeyCapture(target) {
  if (ui.captureTarget === target) {
    endCaptureUi();
    return;
  }
  endCaptureUi();
  if (ui.gamepadCapturing) {
    stopGamepadCapture();
  }
  ui.captureTarget = target;
  const btn = captureButtonFor(target);
  if (btn) {
    btn.classList.add('capturing');
    btn.textContent = '按键…';
  }
}

function endCaptureUi() {
  if (ui.captureTarget) {
    const btn = captureButtonFor(ui.captureTarget);
    if (btn) btn.classList.remove('capturing');
  }
  ui.captureTarget = null;
  if (state.config) {
    const btnKb = $('keyboardHotkeyBtn');
    if (btnKb) btnKb.textContent = state.config.global_settings.hotkey;
    const btnDbg = $('debugHotkeyBtn');
    if (btnDbg) btnDbg.textContent = state.config.global_settings.debug_hotkey;
  }
}

async function handleKeyCaptureEvent(e) {
  if (!ui.captureTarget) return false;
  e.preventDefault();
  e.stopPropagation();
  if (e.key === 'Escape') {
    endCaptureUi();
    return true;
  }
  const mods = [];
  if (e.ctrlKey) mods.push('Ctrl');
  if (e.altKey) mods.push('Alt');
  if (e.shiftKey) mods.push('Shift');
  const keyName = normalizeKeyEvent(e);
  if (!keyName) return true; // wait for non-modifier key
  const combo = [...mods, keyName].join('+');
  const target = ui.captureTarget;
  ui.captureTarget = null;
  if (target === 'hotkey') {
    const cfg = await saveGlobal({ hotkey: combo });
    if (cfg) toast(`启动/暂停快捷键已设为 ${combo}`, 'success', 1800);
  } else if (target === 'debug_hotkey') {
    const cfg = await saveGlobal({ debug_hotkey: combo });
    if (cfg) toast(`调试快捷键已设为 ${combo}`, 'success', 1800);
  }
  endCaptureUi();
  return true;
}

function beginGamepadCapture() {
  if (ui.gamepadCapturing) {
    stopGamepadCapture();
    return;
  }
  endCaptureUi();
  ui.gamepadCapturing = true;
  ui.gamepadButton = null;
  ui.gamepadPressStart = 0;
  const btn = $('gamepadHotkeyBtn');
  if (btn) {
    btn.classList.add('capturing');
    btn.textContent = '手柄键…';
  }
  call('set_gamepad_capture', { active: true }).catch(() => {});
}

function stopGamepadCapture() {
  ui.gamepadCapturing = false;
  ui.gamepadButton = null;
  if (ui.gamepadTimer) {
    clearInterval(ui.gamepadTimer);
    ui.gamepadTimer = null;
  }
  call('set_gamepad_capture', { active: false }).catch(() => {});
  const btn = $('gamepadHotkeyBtn');
  if (btn) {
    btn.classList.remove('capturing');
    if (state.config) btn.textContent = gamepadMappingLabel(state.config.global_settings.gamepad_mappings.toggle);
  }
}

async function onGamepadCaptureEvent(payload) {
  if (!ui.gamepadCapturing) return;
  const btn = $('gamepadHotkeyBtn');
  if (payload.pressed) {
    if (ui.gamepadButton) return;
    ui.gamepadButton = payload.button;
    if (btn) btn.textContent = payload.button;
  } else if (payload.button === ui.gamepadButton) {
    const mapping = { button: payload.button, mode: 'press', hold_ms: 500 };
    stopGamepadCapture();
    const settings = JSON.parse(JSON.stringify(state.config.global_settings));
    settings.gamepad_mappings = settings.gamepad_mappings || {};
    settings.gamepad_mappings.toggle = mapping;
    try {
      const cfg = await call('save_global_settings', { settings });
      applyConfig(cfg, false);
      toast(`已绑定手柄按键：${payload.button}`, 'success', 2200);
    } catch (e) {
      toast(`保存手柄快捷键失败：${errMsg(e)}`, 'error');
    }
  }
}

// ---------- status & timer ----------
function statusDisplay(status, paused) {
  const s = String(status || '');
  if (s === '运行中') return { label: '运行中', cls: 'status-running', paused: false };
  if (s === '未找到游戏窗口') return { label: s, cls: 'status-paused', paused: true };
  if (s.includes('暂停')) return { label: '已暂停', cls: 'status-paused', paused: true };
  if (s.includes('停止')) return { label: '已停止', cls: 'status-stopped', paused: true };
  return {
    label: s || '已停止',
    cls: 'status-stopped',
    paused: paused === undefined ? state.paused : !!paused,
  };
}

function applyStatus(status, paused) {
  const info = statusDisplay(status, paused);
  const wasPaused = state.paused;
  state.status = status;
  state.paused = info.paused;
  if (!info.paused && state.runStartedAt == null) {
    state.runStartedAt = Date.now();
  } else if (info.paused && state.runStartedAt != null) {
    state.elapsedBeforeMs += Date.now() - state.runStartedAt;
    state.runStartedAt = null;
  }
  $('statusPill').className = `status-pill ${info.cls}`;
  $('statusText').textContent = info.label;
  $('statusText').title = status || '';
  updateTimerDisplay();
  void wasPaused;
}

function formatElapsed(ms) {
  const total = Math.max(0, Math.floor(ms / 1000));
  const h = String(Math.floor(total / 3600)).padStart(2, '0');
  const m = String(Math.floor((total % 3600) / 60)).padStart(2, '0');
  const s = String(total % 60).padStart(2, '0');
  return `${h}:${m}:${s}`;
}

function updateTimerDisplay() {
  let ms = state.elapsedBeforeMs;
  if (state.runStartedAt != null) ms += Date.now() - state.runStartedAt;
  const el = $('statusTime');
  if (el) el.textContent = formatElapsed(ms);
}

// ---------- logs ----------
// 日志行的拆分、分类与 DOM 生成见 log-shared.js（与独立日志窗口共用）。
const createLogNode = (message) => window.LogShared.createLogNode(message);

function appendLog(message) {
  state.logs.push(message);
  if (state.logs.length > 500) {
    state.logs.splice(0, state.logs.length - 500);
  }
  const field = $('logField');
  if (!field) return;
  field.appendChild(createLogNode(message));
  while (field.childElementCount > 500) field.removeChild(field.firstElementChild);
  field.scrollTop = field.scrollHeight;
}

function renderLogs() {
  const field = $('logField');
  if (!field) return;
  field.innerHTML = '';
  for (const line of state.logs.slice(-500)) {
    field.appendChild(createLogNode(line));
  }
  field.scrollTop = field.scrollHeight;
}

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
const WEATHER_SVGS = {
  晴天: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="3.8"/><path d="M12 2.8v2M12 19.2v2M4.7 4.7l1.4 1.4M17.9 17.9l1.4 1.4M2.8 12h2M19.2 12h2M4.7 19.3l1.4-1.4M17.9 6.1l1.4-1.4"/></svg>`,
  雾天: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M4 8h16M6 12h14M4 16h12"/></svg>`,
  小雨: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M7 14.5a4 4 0 0 1 .5-8 5.2 5.2 0 0 1 9.8 1.4A3.4 3.4 0 0 1 17 14.5H7z"/><path d="M9 17.5l-.8 2M13 17.5l-.8 2M16.5 17.5l-.8 2"/></svg>`,
  大雨: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M7 13.5a4 4 0 0 1 .5-8 5.2 5.2 0 0 1 9.8 1.4A3.4 3.4 0 0 1 17 13.5H7z"/><path d="M8 16.5l-1 3M12 16.5l-1 3M16 16.5l-1 3M10 19l-.4 1.5M14 19l-.4 1.5"/></svg>`,
  小雪: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M7 13.5a4 4 0 0 1 .5-8 5.2 5.2 0 0 1 9.8 1.4A3.4 3.4 0 0 1 17 13.5H7z"/><path d="M8.5 17v2M7.5 18h2M14.5 17v2M13.5 18h2"/></svg>`,
  大雪: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M7 12.5a4 4 0 0 1 .5-8 5.2 5.2 0 0 1 9.8 1.4A3.4 3.4 0 0 1 17 12.5H7z"/><path d="M8 16v3M6.5 17.5h3M14 16v3M12.5 17.5h3M18 18v2M17 19h2"/></svg>`,
  流星雨: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M3.5 7.5l6.2 6.2M3.5 11l4.2 4.2M7.5 4.5l4.2 4.2"/><path d="M18 3.5l1 2.5 2.5 1-2.5 1-1 2.5-1-2.5-2.5-1 2.5-1z"/><path d="M15 15.5l4.8 4.8"/></svg>`,
};
const CODEX_TIME_SVG = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 1.8"/></svg>`;
const CODEX_LOC_SVG = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9c2.2-2 4.4-2 6.6 0s4.4 2 6.6 0 4.4-2 6.6 0M3 14c2.2-2 4.4-2 6.6 0s4.4 2 6.6 0 4.4-2 6.6 0"/></svg>`;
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
function rarityBadgeLabel(level) {
  if (isEnLang()) return `Lv.${level} · ${RARITY_LABELS_EN[level] || ''}`;
  return `${level}级${RARITY_LABELS[level] || ''}`;
}
function rarityOptionLabel(level) {
  if (isEnLang()) return `Lv.${level} · ${RARITY_LABELS_EN[level] || ''}`;
  return `${level}级 · ${RARITY_LABELS[level] || ''}`;
}
function shortRodType(t) {
  const s = String(t || '').trim();
  if (!s) return '';
  const m = s.match(/^(.+?)(?:轻竿|重竿)$/);
  return m ? m[1] : s.replace(/钓竿$/, '');
}
function getFishIconPath(fish) {
  const forms = getFishForms(fish);
  return forms.length ? forms[forms.length - 1].src : '';
}
function fishZoomStyle(src) {
  const zoom = window.FISH_ZOOM_MAP?.[src];
  return zoom && zoom > 1.01 ? ` style="--fish-zoom:${zoom}"` : '';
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
function applyCatchHistory(history) {
  const days = history && typeof history.days === 'object' && history.days ? history.days : {};
  state.catchHistory = {
    today: history && typeof history.today === 'string' && history.today ? history.today : state.catchHistory?.today || '',
    days,
    max_weights: history && typeof history.max_weights === 'object' && history.max_weights ? history.max_weights : {},
    selected_qualities:
      history && typeof history.selected_qualities === 'object' && history.selected_qualities ? history.selected_qualities : {},
  };
  if (state.page === 'codex') {
    renderCodex();
    if (!$('calendarPopover')?.classList.contains('hidden')) renderCalendar();
    if (state.codexModalFish && !$('codexModal')?.classList.contains('hidden')) renderCodexModal();
  }
}

function sortCodexEntries(entries, isDayView = false) {
  const arr = [...entries];
  // 按名称排序：简繁两种中文模式都用简体名的拼音序（zh-CN 排序规则），这样切换繁体后顺序不变；
  // 浏览器对 zh-Hant 默认按笔画/部首排序，直接用繁体名会得到完全不同的顺序。
  // 英文模式按官方英文名的字母序。
  const isEn = !!window.I18N?.isEnglish();
  const sortKey = (fish) => (isEn && fish.name_en ? String(fish.name_en) : String(fish.name || ''));
  const sortLocale = isEn ? 'en' : 'zh-CN';
  const byName = (a, b) =>
    sortKey(a.fish).localeCompare(sortKey(b.fish), sortLocale) ||
    fishDisplayName(a.fish).localeCompare(fishDisplayName(b.fish), sortLocale);
  const byQuality = (a, b) => {
    const qa = a.quality ? QUALITY_NAMES.indexOf(a.quality) : -1;
    const qb = b.quality ? QUALITY_NAMES.indexOf(b.quality) : -1;
    return qa - qb;
  };
  if (isDayView) {
    // 单日视图默认按实际钓上鱼的时间先后排列；没有时间记录的旧数据排最后。
    const indexed = arr.map((entry, idx) => ({ entry, idx }));
    indexed.sort((A, B) => {
      const a = A.entry;
      const b = B.entry;
      const ta = (a.caught_at || '').trim();
      const tb = (b.caught_at || '').trim();
      if (ta && tb) {
        const cmp = ta.localeCompare(tb);
        return cmp || A.idx - B.idx;
      }
      if (ta) return -1;
      if (tb) return 1;
      return byName(a, b) || byQuality(a, b) || A.idx - B.idx;
    });
    return indexed.map((item) => item.entry);
  }
  const sort = state.codexSort || 'default';
  if (sort === 'collection') {
    // 默认收集度高的在前；反序后收集度低的在前。
    const sign = state.codexSortReverse ? 1 : -1;
    arr.sort((a, b) => {
      const ca = a.qualities?.size || 0;
      const cb = b.qualities?.size || 0;
      return sign * (ca - cb) || byName(a, b) || byQuality(a, b);
    });
  } else if (sort === 'rarity') {
    // 默认稀有度高的在前；反序后稀有度低的在前。
    const sign = state.codexSortReverse ? 1 : -1;
    arr.sort((a, b) => {
      const ra = Number(a.fish.rarity_level || 1);
      const rb = Number(b.fish.rarity_level || 1);
      return sign * (ra - rb) || byName(a, b) || byQuality(a, b);
    });
  } else {
    // 默认排序就是按名称正序，不提供反序。
    arr.sort((a, b) => byName(a, b) || byQuality(a, b));
  }
  return arr;
}
function fishDayQualityHtml(entry) {
  const q = entry.quality || '';
  const qi = QUALITY_NAMES.indexOf(q);
  if (qi < 0) return `<span class="fish-day-q-none">品质未记录</span>`;
  return `<span class="fish-day-q q${qi}">${escapeHtml(q)}</span>`;
}

function fishCardHtml(entry, isDayView) {
  const { fish } = entry;
  const level = Math.max(1, Math.min(6, Number(fish.rarity_level || 1)));
  const group = (fish.locations || [])[0] || {};
  const locs = group.location || [];
  const conds = group.conditions || [];
  const times = [...new Set(conds.flatMap((c) => c.time_of_day || []))];
  const weathers = [...new Set(conds.flatMap((c) => c.weather || []))];
  const seasons = [...new Set(conds.flatMap((c) => c.season || []))];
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
    ? `<div class="fish-art"><img src="${escapeHtml(iconPath)}"${fishZoomStyle(iconPath)} alt="${escapeHtml(fishDisplayName(fish))}" draggable="false" loading="lazy" onerror="this.parentElement.classList.add('no-icon');this.remove()">${ICONS.fish}</div>`
    : `<div class="fish-art no-icon">${ICONS.fish}</div>`;
  const caught = isDayView ? Number(entry.count || 0) > 0 : !!entry.caught;
  let badgeHtml = '';
  if (isDayView && entry.count > 0) {
    badgeHtml = `<span class="fish-count-badge">${entry.count}<small>${T('次', '×')}</small></span>`;
  } else if (!isDayView && caught) {
    const allUnlocked = QUALITY_NAMES.every((q) => entry.qualities?.has(q));
    badgeHtml = `<span class="fish-caught-badge">✓ ${allUnlocked ? '已收录' : '已点亮'}</span>`;
  }
  const timeHtml = `<span class="fish-cond-item">${CODEX_TIME_SVG}<span>${escapeHtml(times.length ? times.join(' / ') : '未知时段')}</span></span>`;
  const weatherHtml = weathers.length
    ? weathers.map((w) => `<span class="fish-cond-item">${WEATHER_SVGS[w] || ''}<span>${escapeHtml(w)}</span></span>`).join('')
    : `<span class="fish-cond-item">${WEATHER_SVGS.晴天}<span>未知</span></span>`;
  const typeText = shortRodType(fish.rod_type);
  const typeHtml = typeText
    ? `<span class="fish-type" aria-label="${escapeHtml(fish.rod_type || '')}">${CODEX_ROD_SVG}<span>${escapeHtml(typeText)}</span></span>`
    : '';
  const qualityHtml = isDayView
    ? fishDayQualityHtml(entry)
    : QUALITY_NAMES.map((q, i) => {
        const filled = entry.qualities?.has(q);
        const tip = filled ? `${q}（点击取消解锁）` : `${q}（点击解锁）`;
        return `<button type="button" class="fish-q-dot q${i} ${filled ? 'filled' : ''}" data-card-quality="${q}" title="${escapeHtml(tip)}" aria-label="${escapeHtml(tip)}" aria-pressed="${filled ? 'true' : 'false'}"></button>`;
      }).join('');
  return `<article class="codex-fish-card codex-r${level}${caught ? ' caught' : ''}${isDayView ? ' day-view' : ''}" data-fish-name="${escapeHtml(fish.name)}" data-fish-quality="${escapeHtml(isDayView ? (entry.quality || '') : '')}" role="button" tabindex="0">
    ${badgeHtml}
    <div class="fish-card-loc">${CODEX_LOC_SVG}<span>${escapeHtml(locLabel)}</span></div>
    ${art}
    <div class="fish-name-row">
      <span class="fish-name">${escapeHtml(fishDisplayName(fish))}</span>
      ${typeHtml}
    </div>
    <div class="fish-conditions">
      <div class="fish-cond-line">${timeHtml}</div>
      <div class="fish-cond-line">${weatherHtml}</div>
    </div>
    <div class="fish-quality-dots${isDayView ? ' day-counts' : ''}">${qualityHtml}</div>
  </article>`;
}

async function renderCodex() {
  const body = $('codexBody');
  if (!body) return;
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
      },
    });
  } catch (e) {
    if (seq === state.codexRenderSeq) console.error('get_codex_view failed', e);
    return;
  }
  if (seq !== state.codexRenderSeq) return;
  const isDayView = !!view.is_day_view;
  for (const entry of view.entries || []) {
    entry.qualities = new Set(entry.qualities || []);
    entry.qualityCounts = new Map(Object.entries(entry.quality_counts || {}));
  }
  $('codexStat1Label').textContent = view.stats.label1;
  $('codexStat1Value').textContent = view.stats.value1;
  $('codexStat2Label').textContent = view.stats.label2;
  $('codexStat2Value').textContent = view.stats.value2;
  $('codexDateBtnText').textContent = isDayView ? (isEnLang() ? formatDailyDate(state.codexDate) : view.date_label) : '选择日期';

  const daySummary = $('codexDaySummary');
  if (daySummary) {
    if (isDayView) {
      const hidden = state.codexDayQualityHidden || new Set();
      let summaryLeft = '';
      if (view.day_summary && view.day_entry_count > 0) {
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
        summaryLeft = `<span class="day-summary-label">当日品质</span><span class="day-summary-empty">当日暂无钓获记录</span>`;
      }
      daySummary.innerHTML = `<div class="day-summary-left">${summaryLeft}</div>`;
      daySummary.classList.remove('hidden');
    } else {
      daySummary.innerHTML = '';
      daySummary.classList.add('hidden');
    }
  }
  $('codexSort')?.classList.toggle('hidden', isDayView);
  const todayKey = view.today || getTodayKey();
  const isTodayView = isDayView && state.codexDate === todayKey;
  const dateBtn = $('codexDateBtn');
  if (dateBtn) dateBtn.classList.toggle('active', isDayView && !isTodayView);
  $('codexAllFishBtn')?.classList.toggle('active', !isDayView);
  const todayBtn = $('codexTodayBtn');
  if (todayBtn) todayBtn.classList.toggle('active', isTodayView);
  const viewText = $('codexViewSelectText');
  if (viewText) {
    viewText.textContent = codexDefaultView() === 'today' ? '今日钓获' : '全部鱼类';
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
  const reverseBtn = $('codexSortReverseBtn');
  if (reverseBtn) {
    reverseBtn.classList.toggle('hidden', state.codexSort === 'default');
    reverseBtn.classList.toggle('active', state.codexSort !== 'default' && !!state.codexSortReverse);
  }

  let entries = view.entries || [];
  if (isDayView && state.codexDayQualityHidden?.size) {
    entries = entries.filter((e) => {
      const q = e.quality || '';
      return q ? !state.codexDayQualityHidden.has(q) : !state.codexDayQualityHidden.has('__unknown');
    });
  }
  const filtered = sortCodexEntries(entries, isDayView);
  if (!filtered.length) {
    if (isDayView && !view.has_day_records) {
      body.innerHTML = `<div class="codex-empty">
        ${ICONS.fish}
        <strong>这一天没有钓到鱼</strong>
        <span>点击右上角日期切换其他日期，或查看全部鱼类图鉴</span>
        <button class="codex-empty-btn" type="button" data-codex-action="show-all">查看全部鱼类</button>
      </div>`;
    } else {
      body.innerHTML = `<div class="codex-empty">
        ${ICONS.fish}
        <strong>没有符合条件的鱼类</strong>
        <span>可以调整搜索关键词，或重置筛选条件后再看看</span>
        <button class="codex-empty-btn" type="button" data-codex-action="reset-codex">重置筛选</button>
      </div>`;
    }
    return;
  }
  body.innerHTML = filtered.map((e) => fishCardHtml(e, isDayView)).join('');
}

function openCodexModal(fishName, quality = '') {
  state.codexModalFish = fishName;
  state.codexModalForm = -1;
  state.codexModalQuality = quality || '';
  state.codexModalDetail = null;
  setCalendarOpen(false);
  setFilterOpen(false);
  renderCodexModal();
  $('codexModal')?.classList.remove('hidden');
}
function closeCodexModal() {
  state.codexModalFish = '';
  state.codexModalForm = -1;
  state.codexModalQuality = '';
  state.codexModalDetail = null;
  $('codexModal')?.classList.add('hidden');
}
async function renderCodexModal() {
  const panel = $('codexModalPanel');
  const requestedName = state.codexModalFish;
  if (!panel || !requestedName) return;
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
  if (state.codexModalFish !== requestedName) return;
  if (!detail) {
    closeCodexModal();
    return;
  }
  const isDayView = !!state.codexDate;
  const fish = detail.fish;
  state.codexModalFish = fish.name;
  state.codexModalDetail = detail;
  const caughtQualities = new Set(detail.recorded_qualities || []);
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
  const maxWeight = Number(detail.max_weight) || 0;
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
  const art = `<div class="modal-fish-art ${iconPath ? '' : 'no-icon'}">${
    iconPath
      ? `<img src="${escapeHtml(iconPath)}"${fishZoomStyle(iconPath)} alt="${escapeHtml(fishDisplayName(fish))}${form ? ` ${escapeHtml(form.label || '')}` : ''}" draggable="false" onerror="this.remove();this.parentElement.classList.add('no-icon')">`
      : ''
  }${ICONS.fish}</div>`;
  const formSwitcher = !isDayView && forms.length > 1 ? `<div class="modal-form-switcher">
      <button type="button" class="modal-form-nav" data-modal-form-nav="-1" aria-label="上一个形态">
        <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M14.5 6l-6 6 6 6"/></svg>
      </button>
      <div class="modal-form-center">
        <div class="modal-form-label">${escapeHtml(form?.label || '形态')} <span>${formIdx + 1}/${forms.length}</span></div>
        <div class="modal-form-dots">${forms.map((f, i) => {
          let q = f.quality || '';
          if (!QUALITY_NAMES.includes(q) && f.label) q = QUALITY_NAMES.find((name) => String(f.label).startsWith(name)) || '';
          const qi = QUALITY_NAMES.indexOf(q);
          return `<button type="button" class="modal-form-dot${qi >= 0 ? ` q${qi}` : ''}${i === formIdx ? ' active' : ''}" data-modal-form-index="${i}" aria-label="${escapeHtml(f.label || '')}" title="${escapeHtml(f.label || '')}"></button>`;
        }).join('')}</div>
      </div>
      <button type="button" class="modal-form-nav" data-modal-form-nav="1" aria-label="下一个形态">
        <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M9.5 6l6 6-6 6"/></svg>
      </button>
    </div>` : '';
  const weatherHtml = weathers.length
    ? weathers.map((w) => `<span class="modal-weather-icon" title="${escapeHtml(w)}" aria-label="${escapeHtml(w)}">${WEATHER_SVGS[w] || ''}</span>`).join('')
    : `<span class="modal-cond-value">未知</span>`;
  const locHtml = locs.length
    ? locs.map((loc) => `<span class="modal-loc-chip">${CODEX_LOC_SVG}<span>${escapeHtml(loc)}</span></span>`).join('')
    : `<span class="modal-cond-value">未标注</span>`;
  const dots = QUALITY_NAMES.map((q, i) => {
    const filled = displayQualities.has(q);
    const auto = caughtQualities.has(q);
    const tip = isDayView ? q : `${q}${auto ? '（已自动记录）' : ''}`;
    return `<button type="button" class="modal-q-dot q${i} ${filled ? 'filled' : ''}" data-modal-quality="${q}" ${isDayView ? 'disabled' : ''} aria-pressed="${filled ? 'true' : 'false'}" aria-label="${escapeHtml(tip)}" title="${escapeHtml(tip)}"></button>`;
  }).join('');
  const allSelected = QUALITY_NAMES.every((q) => displayQualities.has(q));
  const qualityAction = isDayView
    ? `<span class="modal-readonly-tag modal-day-quality-summary" aria-label="按日期查看的当日钓获仅可查看，不能手动修改">仅查看</span>`
    : `<button class="modal-quality-all" type="button" data-modal-quality-all>${allSelected ? '清空' : '全选'}</button>`;
  const isLit = !!detail.is_lit;
  const allUnlocked = !!detail.all_unlocked;
  const caughtPill = isDayView
    ? (dayEntry && dayEntry.count > 0 ? `<span class="modal-pill caught">当日钓获</span>` : '')
    : (isLit ? `<span class="modal-pill caught">✓ ${allUnlocked ? '已收录' : '已点亮'}</span>` : '');
  panel.innerHTML = `
    <div class="modal-head">
      <div class="modal-title">${escapeHtml(fishDisplayName(fish))}</div>
      <button class="modal-close" type="button" data-codex-close aria-label="关闭">
        <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 6l12 12M18 6L6 18"/></svg>
      </button>
    </div>
    <div class="modal-section modal-hero">
      ${art}
      ${formSwitcher}
      <div class="modal-pills">
        ${fish.rod_type ? `<span class="modal-pill rod">${CODEX_ROD_SVG}<span>${escapeHtml(fish.rod_type)}</span></span>` : ''}
        <span class="modal-pill rarity">${rarityBadgeLabel(level)}</span>
        ${caughtPill}
      </div>
    </div>
    <div class="modal-section modal-cond-grid">
      <div class="modal-cond-col">
        <div class="modal-cond-label">季节</div>
        <div class="modal-cond-value">${escapeHtml(seasons.length ? seasons.join('、') : '未知')}</div>
      </div>
      <div class="modal-cond-col">
        <div class="modal-cond-label">时间</div>
        <div class="modal-cond-value">${escapeHtml(times.length ? times.join('、') : '未知')}</div>
      </div>
      <div class="modal-cond-col">
        <div class="modal-cond-label">天气</div>
        <div class="modal-cond-icons">${weatherHtml}</div>
      </div>
    </div>
    <div class="modal-section modal-locs">
      <div class="modal-loc-title">出没地点</div>
      <div class="modal-loc-chips">${locHtml}</div>
    </div>
    <div class="modal-section modal-quality-row">
      <span class="modal-quality-label">${isDayView ? '当日品质' : '品质'}</span>
      <div class="modal-quality-dots">${dots}</div>
      ${qualityAction}
    </div>
    <div class="modal-section modal-weight-row">
      <label class="modal-weight-label" for="codexMaxWeight">最大重量</label>
      <input class="modal-weight-input" id="codexMaxWeight" type="text" inputmode="decimal" autocomplete="off" spellcheck="false" value="${escapeHtml(formatWeight(maxWeight))}" ${isDayView ? 'readonly tabindex="-1"' : ''} aria-label="最大重量（kg）" />
      <span class="modal-weight-unit">kg</span>
    </div>`;
}
function cycleCodexModalForm(delta) {
  if (state.codexDate) return;
  const fish = state.codexModalDetail?.fish;
  if (!fish) return;
  const forms = getFishForms(fish);
  if (forms.length < 2) return;
  let idx = Number.isInteger(state.codexModalForm) && state.codexModalForm >= 0 && state.codexModalForm < forms.length
    ? state.codexModalForm
    : forms.length - 1;
  idx = (idx + delta + forms.length) % forms.length;
  state.codexModalForm = idx;
  renderCodexModal();
}
function setCodexModalFormIndex(index) {
  if (state.codexDate) return;
  const fish = state.codexModalDetail?.fish;
  if (!fish) return;
  const forms = getFishForms(fish);
  if (!Number.isInteger(index) || index < 0 || index >= forms.length) return;
  state.codexModalForm = index;
  renderCodexModal();
}
async function toggleCodexModalQuality(quality) {
  const fishName = state.codexModalFish;
  if (!fishName) return;
  if (state.codexDate) {
    toast('当日钓获仅可查看，不能修改品质', 'success', 2000);
    return;
  }
  const qi = QUALITY_NAMES.indexOf(quality);
  if (qi >= 0) state.codexModalForm = qi;
  try {
    const result = await call('toggle_fish_quality', { fishName, quality });
    applyCatchHistory(result.history);
    qualityToast(qualityUnlockMessage(fishName, quality, result.unlocked), quality);
  } catch (e) {
    toast(`保存品质失败：${errMsg(e)}`, 'error');
  }
}
async function toggleCardQuality(fishName, quality) {
  if (!fishName || state.codexDate) return;
  if (!QUALITY_NAMES.includes(quality)) return;
  try {
    const result = await call('toggle_fish_quality', { fishName, quality });
    if (state.codexModalFish === fishName && !$('codexModal')?.classList.contains('hidden')) {
      const qi = QUALITY_NAMES.indexOf(quality);
      if (qi >= 0) state.codexModalForm = qi;
    }
    applyCatchHistory(result.history);
    qualityToast(qualityUnlockMessage(fishName, quality, result.unlocked), quality);
  } catch (e) {
    toast(`保存品质失败：${errMsg(e)}`, 'error');
  }
}
async function toggleAllCodexModalQualities() {
  const fishName = state.codexModalFish;
  if (!fishName) return;
  if (state.codexDate) {
    toast('当日钓获仅可查看，不能修改品质', 'success', 2000);
    return;
  }
  try {
    const result = await call('toggle_all_fish_qualities', { fishName });
    applyCatchHistory(result.history);
    toast(qualityUnlockMessage(fishName, '', result.unlocked, true), 'success', 1600, 'quality-tone all');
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
  try {
    const history = await call('set_fish_max_weight', { fishName, weight: num });
    applyCatchHistory(history);
    renderCodexModal();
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
    const total = day ? Object.values(day.counts || {}).reduce((sum, v) => sum + (Number(v) || 0), 0) : 0;
    const cls = ['calendar-day'];
    if (key === today) cls.push('today');
    if (key === state.codexDate) cls.push('selected');
    if (total > 0) cls.push('has-catch');
    const speciesCount = day ? Object.keys(day.counts || {}).length : 0;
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
function setFilterOpen(open) {
  const pop = $('filterPopover');
  const btn = $('codexFilterBtn');
  if (!pop) return;
  if (open) {
    setCalendarOpen(false);
    renderFilterPopover();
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
// ---------- tooltip ----------
function hideTooltip() {
  const tip = $('tooltip');
  if (tip) tip.classList.add('hidden');
}

function showTooltipFor(target) {
  const text = target?.dataset?.tip;
  if (!text) {
    hideTooltip();
    return;
  }
  const tip = $('tooltip');
  if (!tip) return;
  tip.textContent = text;
  tip.classList.remove('hidden');
  const rect = target.getBoundingClientRect();
  const tr = tip.getBoundingClientRect();
  let left = rect.left + rect.width / 2 - tr.width / 2;
  left = Math.max(8, Math.min(window.innerWidth - tr.width - 8, left));
  let top = rect.bottom + 8;
  if (top + tr.height > window.innerHeight - 8) {
    top = rect.top - tr.height - 8;
  }
  tip.style.left = `${left}px`;
  tip.style.top = `${top}px`;
}

// ---------- preset actions ----------
async function onAddPreset() {
  closeDropdown();
  const curKey = state.config.current_preset;
  const cur = currentPreset();
  if (!cur) return;
  const defName = uniqueDisplayName(cur.display_name, null);
  const name = await openModal({
    title: '添加预设',
    message: '将基于当前预设的参数创建一个新预设',
    input: defName,
    placeholder: '请输入预设名称',
    confirmText: '添加',
  });
  if (!name) return;
  try {
    const cfg = await call('add_preset', { sourceKey: curKey, name });
    applyConfig(cfg, true);
    toast(`已新增预设 ${name}`, 'success');
  } catch (e) {
    toast(`新增失败：${errMsg(e)}`, 'error');
  }
}

async function onRenamePreset() {
  closeDropdown();
  const key = state.config.current_preset;
  if (isDefaultSlot(key)) {
    toast('智能钓鱼和预设参数这两个默认预设不能重命名', 'success');
    return;
  }
  const cur = state.config.presets[key];
  if (!cur) return;
  const name = await openModal({
    title: '重命名预设',
    message: '请输入新的预设名称：',
    input: cur.display_name,
    placeholder: '例如：夜钓参数',
    confirmText: '保存',
  });
  if (!name || name === cur.display_name) return;
  try {
    const cfg = await call('rename_preset', { key, name });
    applyConfig(cfg, false);
    toast(`预设已重命名为 ${name}`, 'success');
  } catch (e) {
    toast(errMsg(e), 'error', 2800);
  }
}

async function onDeletePreset() {
  closeDropdown();
  const key = state.config.current_preset;
  if (isDefaultSlot(key)) {
    toast('智能钓鱼和预设参数这两个默认预设不能删除', 'success');
    return;
  }
  const cur = state.config.presets[key];
  if (!cur) return;
  const ok = await openModal({
    title: '确认删除',
    message: `确定要删除预设 '${cur.display_name}' 吗？`,
    confirmText: '删除',
    danger: true,
  });
  if (!ok) return;
  try {
    const cfg = await call('delete_preset', { key });
    applyConfig(cfg, true);
    toast(`预设 ${cur.display_name} 已删除`, 'success');
  } catch (e) {
    toast(errMsg(e), 'error', 2800);
  }
}

// ---------- init ----------
function bindStaticEvents() {
  const titlebar = $('titlebar');
  titlebar.addEventListener('mousedown', (e) => {
    if (e.button !== 0) return;
    if (e.target.closest('button')) return;
    call('window_start_drag').catch(() => {});
  });
  $('minBtn').addEventListener('click', () => call('window_minimize').catch(() => {}));
  $('closeBtn').addEventListener('click', () => call('window_close').catch(() => {}));
  $('pageTabs')?.querySelectorAll('.titlebar-tab').forEach((btn) => {
    btn.addEventListener('click', () => switchPage(btn.dataset.page));
  });
  $('pinBtn').addEventListener('click', async () => {
    const next = !state.config.global_settings.always_on_top;
    try {
      const cfg = await call('set_always_on_top', { value: next });
      applyConfig(cfg, false);
      toast(next ? '窗口已置顶' : '已取消置顶', 'success', 1600);
    } catch (e) {
      toast(`置顶设置失败：${errMsg(e)}`, 'error');
    }
  });

  $('presetSelectBtn').addEventListener('click', openPresetDropdown);
  $('switchKeyBtn').addEventListener('click', openSwitchKeyDropdown);
  $('addPresetBtn').addEventListener('click', onAddPreset);
  $('renamePresetBtn').addEventListener('click', onRenamePreset);
  $('deletePresetBtn').addEventListener('click', onDeletePreset);

  $('titlebarTheme').querySelectorAll('.titlebar-theme-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const mode = btn.dataset.themeMode;
      if (state.config.global_settings.theme === mode) return;
      applyTheme(mode);
      const cfg = await saveGlobal({ theme: mode });
      if (cfg) applyConfig(cfg, false);
    });
  });

  $('titlebarLang')?.querySelectorAll('.titlebar-theme-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const mode = btn.dataset.langMode;
      if (!state.config || normalizeLanguage(state.config.global_settings.language) === mode) return;
      // 保存后由 applyConfig -> applyLanguage 统一切换语言并重绘图鉴。
      const cfg = await saveGlobal({ language: mode });
      if (cfg) applyConfig(cfg, false);
    });
  });

  $('debugSwitch').addEventListener('click', () => {
    const next = !state.config.global_settings.enable_debug_hotkey;
    if (!next && ui.captureTarget === 'debug_hotkey') endCaptureUi();
    saveGlobal({ enable_debug_hotkey: next });
  });
  $('debugHotkeyBtn').addEventListener('click', () => {
    if (!state.config.global_settings.enable_debug_hotkey) return;
    beginKeyCapture('debug_hotkey');
  });

  $('autoUpdateSwitch')?.addEventListener('click', async () => {
    const next = !(state.config.global_settings.auto_update !== false);
    let cfg = null;
    try {
      cfg = await call('set_auto_update', { value: next });
      if (cfg) applyConfig(cfg, false);
    } catch (e) {
      toast(`保存设置失败：${errMsg(e)}`, 'error');
    }
    if (!cfg) return;
    ui.promptedUpdateVersion = '';
    if (next) {
      if (state.updateInfo?.has_update) {
        if ($('modalBackdrop')?.classList.contains('hidden')) promptUpdate(state.updateInfo);
      } else {
        checkForUpdates(false);
      }
    }
  });

  $('githubLink').addEventListener('click', async () => {
    try {
      await call('open_github');
    } catch (e) {
      toast(`打开 GitHub 失败：${errMsg(e)}`, 'error');
    }
  });

  $('detachLogsBtn')?.addEventListener('click', async () => {
    try {
      await call('open_log_window');
    } catch (e) {
      toast(`拆分日志窗口失败：${errMsg(e)}`, 'error');
    }
  });

  $('clearLogsBtn').addEventListener('click', async () => {
    try {
      await call('clear_logs');
      state.logs = [];
      renderLogs();
      toast('已清理当前日志', 'success', 1600);
    } catch (e) {
      toast(`清理日志失败：${errMsg(e)}`, 'error');
    }
  });

  $('exportLogsBtn').addEventListener('click', async () => {
    try {
      const path = await call('export_logs_and_open');
      toast(`已导出日志：${path}`, 'success', 2600);
    } catch (e) {
      toast(`导出日志失败：${errMsg(e)}`, 'error');
    }
  });

  $('codexSort')?.querySelectorAll('.codex-tool-btn[data-sort]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.codexSort = btn.dataset.sort || 'default';
      if (state.codexSort === 'default') state.codexSortReverse = false;
      $('codexSort')?.querySelectorAll('.codex-tool-btn[data-sort]').forEach((b) => b.classList.toggle('active', b === btn));
      const reverseBtn = $('codexSortReverseBtn');
      if (reverseBtn) {
        reverseBtn.classList.toggle('hidden', state.codexSort === 'default');
        reverseBtn.classList.toggle('active', state.codexSort !== 'default' && !!state.codexSortReverse);
      }
      if (state.page === 'codex') renderCodex();
    });
  });
  $('codexSortReverseBtn')?.addEventListener('click', () => {
    if (state.codexSort === 'default') return;
    state.codexSortReverse = !state.codexSortReverse;
    $('codexSortReverseBtn')?.classList.toggle('active', state.codexSortReverse);
    if (state.page === 'codex') renderCodex();
  });
  $('codexDaySummary')?.addEventListener('click', (e) => {
    const chip = e.target.closest('[data-day-quality]');
    if (!chip) return;
    const q = chip.dataset.dayQuality || '';
    if (!q) return;
    if (!state.codexDayQualityHidden) state.codexDayQualityHidden = new Set();
    if (state.codexDayQualityHidden.has(q)) state.codexDayQualityHidden.delete(q);
    else state.codexDayQualityHidden.add(q);
    if (state.page === 'codex') renderCodex();
  });
  $('codexAllFishBtn')?.addEventListener('click', () => setCodexDate(''));
  $('codexViewSelectBtn')?.addEventListener('click', (e) => {
    e.stopPropagation();
    openCodexViewDropdown();
  });
  $('codexTodayBtn')?.addEventListener('click', () => setCodexDate(getTodayKey()));
  $('codexClearDayBtn')?.addEventListener('click', () => clearDayCatches(state.codexDate));
  $('codexImportBtn')?.addEventListener('click', importCodexBackup);
  $('codexExportBtn')?.addEventListener('click', exportCodexBackup);
  $('codexOpenLocationBtn')?.addEventListener('click', async () => {
    try {
      await call('open_data_folder');
    } catch (e) {
      toast(`打开钓鱼存档位置失败：${errMsg(e)}`, 'error');
    }
  });
  $('codexClearBtn')?.addEventListener('click', clearCodex);
  $('codexClearHistoryBtn')?.addEventListener('click', clearHistoryCatches);
  $('updateBtn')?.addEventListener('click', onUpdateButtonClick);
  $('codexSearchInput')?.addEventListener('input', (e) => {
    // 繁体模式下把搜索词转成简体去匹配鱼种数据（数据源为简体，鱼名繁体写法由 Rust 侧一并匹配）。
    const raw = e.target.value || '';
    const i18n = window.I18N;
    if (i18n?.isEnglish()) {
      // 图鉴数据是中文：输入的地点/天气/时段/鱼竿等英文词先换回中文再检索；鱼名可直接按英文匹配。
      state.codexSearch = i18n.englishTermToZh(raw) || raw;
    } else {
      state.codexSearch = i18n?.isTraditional() ? i18n.toSimplified(raw) : raw;
    }
    if (state.codexSearchTimer) clearTimeout(state.codexSearchTimer);
    state.codexSearchTimer = setTimeout(() => {
      state.codexSearchTimer = null;
      if (state.page === 'codex') renderCodex();
    }, 120);
  });
  $('codexDateBtn')?.addEventListener('click', (e) => {
    e.stopPropagation();
    const open = $('calendarPopover')?.classList.contains('hidden');
    setCalendarOpen(!!open);
  });
  $('calendarPopover')?.addEventListener('click', (e) => {
    const monthStep = e.target.closest('[data-cal-month-step]');
    if (monthStep) {
      const mk = /^\d{4}-\d{2}$/.test(state.calendarMonth || '') ? state.calendarMonth : getTodayKey().slice(0, 7);
      let [year, month] = mk.split('-').map(Number);
      const total = year * 12 + (month - 1) + (Number(monthStep.dataset.calMonthStep) || 0);
      const nextYear = Math.floor(total / 12);
      const nextMonth = ((total % 12) + 12) % 12 + 1;
      state.calendarMonth = `${nextYear}-${pad2(nextMonth)}`;
      state.calendarYearOpen = false;
      state.calendarMonthOpen = false;
      renderCalendar();
      return;
    }
    const yearToggle = e.target.closest('[data-cal-year-toggle]');
    if (yearToggle) {
      const mk = /^\d{4}-\d{2}$/.test(state.calendarMonth || '') ? state.calendarMonth : getTodayKey().slice(0, 7);
      const year = Number(mk.slice(0, 4));
      state.calendarYearOpen = !state.calendarYearOpen;
      state.calendarMonthOpen = false;
      if (state.calendarYearOpen) state.calendarYearPageStart = Math.floor(year / 12) * 12;
      renderCalendar();
      return;
    }
    const monthToggle = e.target.closest('[data-cal-month-toggle]');
    if (monthToggle) {
      state.calendarMonthOpen = !state.calendarMonthOpen;
      state.calendarYearOpen = false;
      renderCalendar();
      return;
    }
    const yearPage = e.target.closest('[data-cal-year-page]');
    if (yearPage) {
      const mk = /^\d{4}-\d{2}$/.test(state.calendarMonth || '') ? state.calendarMonth : getTodayKey().slice(0, 7);
      const year = Number(mk.slice(0, 4));
      const currentStart = Number.isFinite(Number(state.calendarYearPageStart)) ? Number(state.calendarYearPageStart) : Math.floor(year / 12) * 12;
      state.calendarYearPageStart = currentStart + (Number(yearPage.dataset.calYearPage) || 0) * 12;
      renderCalendar();
      return;
    }
    const yearCell = e.target.closest('[data-cal-year]');
    if (yearCell) {
      const mk = /^\d{4}-\d{2}$/.test(state.calendarMonth || '') ? state.calendarMonth : getTodayKey().slice(0, 7);
      const month = mk.slice(5, 7);
      state.calendarMonth = `${yearCell.dataset.calYear}-${month}`;
      state.calendarYearOpen = false;
      renderCalendar();
      return;
    }
    const monthCell = e.target.closest('[data-cal-month]');
    if (monthCell) {
      const mk = /^\d{4}-\d{2}$/.test(state.calendarMonth || '') ? state.calendarMonth : getTodayKey().slice(0, 7);
      state.calendarMonth = `${mk.slice(0, 4)}-${pad2(Number(monthCell.dataset.calMonth) || 1)}`;
      state.calendarMonthOpen = false;
      renderCalendar();
      return;
    }
    const day = e.target.closest('[data-cal-day]');
    if (day) { setCodexDate(day.dataset.calDay); return; }
    const action = e.target.closest('[data-cal-action]');
    if (action) {
      if (action.dataset.calAction === 'all') setCodexDate('');
      else if (action.dataset.calAction === 'today') setCodexDate(getTodayKey());
    }
  });
  $('codexFilterBtn')?.addEventListener('click', (e) => {
    e.stopPropagation();
    const open = $('filterPopover')?.classList.contains('hidden');
    setFilterOpen(!!open);
  });
  $('filterPopover')?.addEventListener('click', (e) => {
    const chip = e.target.closest('[data-filter-group]');
    if (chip) {
      const group = chip.dataset.filterGroup;
      const value = chip.dataset.filterValue;
      const set = state.codexFilters?.[group];
      if (!set) return;
      if (set.has(value)) set.delete(value); else set.add(value);
      chip.classList.toggle('active', set.has(value));
      updateFilterBadge();
      if (state.page === 'codex') renderCodex();
      return;
    }
    const action = e.target.closest('[data-filter-action]');
    if (action) {
      if (action.dataset.filterAction === 'reset') resetCodexFilters();
      else if (action.dataset.filterAction === 'done') setFilterOpen(false);
    }
  });
  $('codexModal')?.addEventListener('click', async (e) => {
    if (e.target === $('codexModal')) { closeCodexModal(); return; }
    if (e.target.closest('[data-codex-close]')) { closeCodexModal(); return; }
    const qBtn = e.target.closest('[data-modal-quality]');
    if (qBtn) { await toggleCodexModalQuality(qBtn.dataset.modalQuality); return; }
    const allBtn = e.target.closest('[data-modal-quality-all]');
    if (allBtn) { await toggleAllCodexModalQualities(); return; }
    const formNav = e.target.closest('[data-modal-form-nav]');
    if (formNav) { cycleCodexModalForm(Number(formNav.dataset.modalFormNav) || 0); return; }
    const formDot = e.target.closest('[data-modal-form-index]');
    if (formDot) { setCodexModalFormIndex(Number(formDot.dataset.modalFormIndex)); }
  });
  $('codexModal')?.addEventListener('change', async (e) => {
    const weightInput = e.target.closest('#codexMaxWeight');
    if (weightInput) await saveCodexModalWeight(weightInput.value);
  });
  $('codexModal')?.addEventListener('keydown', (e) => {
    const weightInput = e.target.closest('#codexMaxWeight');
    if (weightInput && e.key === 'Enter') {
      e.preventDefault();
      weightInput.blur();
    }
  });
  $('codexBody')?.addEventListener('click', (e) => {
    const btn = e.target.closest('[data-codex-action]');
    if (btn) {
      if (btn.dataset.codexAction === 'show-all') {
        setCodexDate('');
      } else if (btn.dataset.codexAction === 'reset-codex') {
        if ($('codexSearchInput')) $('codexSearchInput').value = '';
        state.codexSearch = '';
        if (state.codexSearchTimer) {
          clearTimeout(state.codexSearchTimer);
          state.codexSearchTimer = null;
        }
        resetCodexFilters();
      }
      return;
    }
    const qDot = e.target.closest('[data-card-quality]');
    if (qDot) {
      e.stopPropagation();
      const card = qDot.closest('.codex-fish-card');
      if (card?.dataset.fishName) toggleCardQuality(card.dataset.fishName, qDot.dataset.cardQuality);
      return;
    }
    const card = e.target.closest('.codex-fish-card');
    if (card && card.dataset.fishName) {
      openCodexModal(card.dataset.fishName, card.dataset.fishQuality || '');
    }
  });

  $('updateProgressCancel')?.addEventListener('click', async () => {
    const cancelBtn = $('updateProgressCancel');
    if (cancelBtn) cancelBtn.disabled = true;
    try {
      await call('cancel_update_download');
    } catch (e) {
      if (cancelBtn) cancelBtn.disabled = false;
      toast(`取消下载失败：${errMsg(e)}`, 'error', 2400);
    }
  });
  $('modalCancel').addEventListener('click', () => closeModal(false));
  $('modalConfirm').addEventListener('click', confirmModal);
  $('modalBackdrop').addEventListener('mousedown', (e) => {
    if (e.target === $('modalBackdrop') && ui.modalDismissible !== false) closeModal(false);
  });
  $('modalInput').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      confirmModal();
    } else if (e.key === 'Escape') {
      e.preventDefault();
      closeModal(false);
    }
  });

  document.addEventListener('mousedown', (e) => {
    if (ui.dropdown && !ui.dropdown.el.contains(e.target) && !ui.dropdown.anchor.contains(e.target)) {
      closeDropdown();
    }
    const dateWrap = document.querySelector('.date-picker-wrap');
    if (dateWrap && !dateWrap.contains(e.target)) setCalendarOpen(false);
    const filterWrap = document.querySelector('.filter-picker-wrap');
    if (filterWrap && !filterWrap.contains(e.target)) setFilterOpen(false);
  });
  document.addEventListener('contextmenu', (e) => e.preventDefault());

  window.addEventListener('keydown', async (e) => {
    if (!$('modalBackdrop').classList.contains('hidden')) return;
    if (ui.captureTarget) {
      await handleKeyCaptureEvent(e);
      return;
    }
    if (e.key === 'Escape') {
      if (ui.gamepadCapturing) stopGamepadCapture();
      setCalendarOpen(false);
      setFilterOpen(false);
      closeCodexModal();
      closeDropdown();
      hideTooltip();
    }
  }, true);

  window.addEventListener('mousedown', async (e) => {
    if (!ui.captureTarget || !ui.captureTarget.includes('hotkey')) return;
    if (!$('modalBackdrop').classList.contains('hidden')) return;
    let keyName = '';
    if (e.button === 3) keyName = 'Mouse4';
    else if (e.button === 4) keyName = 'Mouse5';
    if (!keyName) return;
    e.preventDefault();
    e.stopPropagation();
    const mods = [];
    if (e.ctrlKey) mods.push('Ctrl');
    if (e.altKey) mods.push('Alt');
    if (e.shiftKey) mods.push('Shift');
    const combo = [...mods, keyName].join('+');
    const target = ui.captureTarget;
    ui.captureTarget = null;
    const patch = target === 'hotkey' ? { hotkey: combo } : { debug_hotkey: combo };
    const cfg = await saveGlobal(patch);
    if (cfg) toast(`${target === 'hotkey' ? '启动/暂停' : '调试'}快捷键已设为 ${combo}`, 'success', 1800);
    endCaptureUi();
  }, true);

  document.addEventListener('mouseover', (e) => {
    const target = e.target.closest?.('[data-tip]');
    if (target) showTooltipFor(target);
  });
  document.addEventListener('mouseout', (e) => {
    const target = e.target.closest?.('[data-tip]');
    if (target && !target.contains(e.relatedTarget)) {
      // keep tooltip if moving to another element with tooltip (mouseover will update it)
      hideTooltip();
    }
  });
  document.addEventListener('mouseleave', hideTooltip);

  if (window.matchMedia) {
    const mq = window.matchMedia('(prefers-color-scheme: dark)');
    const onChange = () => {
      if (state.config && state.config.global_settings.theme === 'System') {
        applyTheme('System');
      }
    };
    if (mq.addEventListener) mq.addEventListener('change', onChange);
  }

  setInterval(updateTimerDisplay, 250);
}

async function exportCodexBackup() {
  try {
    const path = await call('export_codex_backup');
    toast(`图鉴和每日钓获已导出压缩包到：${path}`, 'success', 4800);
  } catch (e) {
    const msg = errMsg(e);
    if (msg.includes('取消')) toast('已取消导出', 'error', 1800);
    else toast(`导出图鉴失败：${msg}`, 'error', 3400);
  }
}

async function clearCodex() {
  const ok = await openModal({
    title: '清除图鉴',
    message: '仅清除全部鱼类的图鉴点亮状态、品质与图鉴最大重量，不会删除今天或历史日期的钓获记录（日期里的鱼保持不变）。此操作无法恢复，建议先导出备份，确定清除吗？',
    confirmText: '确认清除图鉴',
    danger: true,
  });
  if (!ok) return;
  try {
    const history = await call('clear_codex');
    applyCatchHistory(history || {});
    if (state.page === 'codex') renderCodex();
    toast('图鉴已清除，每日钓获记录已保留', 'error', 2400);
  } catch (e) {
    toast(`清除图鉴失败：${errMsg(e)}`, 'error');
  }
}

async function clearDayCatches(date) {
  const target = date || state.codexDate;
  if (!target) return;
  const dateLabel = formatDailyDate(target);
  const ok = await openModal({
    title: '清除当日钓获',
    message: T(
      `仅清除 ${dateLabel} 这一天的钓获记录：鱼种、次数、品质次数和当日最大重量；不会影响图鉴点亮状态，也不会影响其他日期的钓获记录。此操作无法恢复，确定清除吗？`,
      `This deletes the catch records of ${dateLabel}: species, counts, quality counts and max weight of the day. The codex and other dates are not affected. This cannot be undone. Continue?`
    ),
    confirmText: '确认清除当日钓获',
    danger: true,
  });
  if (!ok) return;
  try {
    const history = await call('clear_day_catches', { date: target });
    applyCatchHistory(history || {});
    if (state.page === 'codex') renderCodex();
    toast(T(`${dateLabel} 的钓获已清除，图鉴保持不变`, `Catches on ${dateLabel} cleared; codex unchanged`), 'error', 2400);
  } catch (e) {
    toast(`清除当日钓获失败：${errMsg(e)}`, 'error');
  }
}

async function clearHistoryCatches() {
  const ok = await openModal({
    title: '清除历史钓获',
    message: '将清除所有日期（包含今天）的钓获记录：鱼种、次数、品质次数和重量；图鉴的点亮状态和最大重量保持不变。此操作无法恢复，建议先导出备份，确定清除吗？',
    confirmText: '确认清除历史钓获',
    danger: true,
  });
  if (!ok) return;
  try {
    const history = await call('clear_catch_history');
    applyCatchHistory(history || {});
    if (state.page === 'codex') renderCodex();
    toast('历史钓获已清除，图鉴保持不变', 'error', 2400);
  } catch (e) {
    toast(`清除历史钓获失败：${errMsg(e)}`, 'error');
  }
}

async function importCodexBackup() {
  const ok = await openModal({
    title: '恢复图鉴备份',
    message: '导入 zip 备份压缩包将覆盖当前全部图鉴点亮状态、最大重量，以及每日钓获记录（各日期里的钓到鱼也会一起恢复），确定继续吗？',
    confirmText: '选择备份压缩包',
    danger: true,
  });
  if (!ok) return;
  try {
    const history = await call('import_codex_backup');
    applyCatchHistory(history || {});
    if (state.page === 'codex') renderCodex();
    toast('图鉴已从备份恢复', 'success', 2400);
  } catch (e) {
    const msg = errMsg(e);
    if (msg.includes('取消')) toast('已取消选择备份文件', 'error', 1800);
    else toast(`导入图鉴失败：${msg}`, 'error', 3400);
  }
}

function formatBytes(bytes) {
  const n = Number(bytes) || 0;
  if (n >= 1024 * 1024) return `${(n / (1024 * 1024)).toFixed(1)} MB`;
  if (n >= 1024) return `${Math.round(n / 1024)} KB`;
  return `${Math.round(n)} B`;
}

function hideUpdateProgress() {
  $('updateProgress')?.classList.add('hidden');
  const cancelBtn = $('updateProgressCancel');
  if (cancelBtn) cancelBtn.disabled = false;
}

function applyUpdateProgress(payload) {
  const panel = $('updateProgress');
  if (!panel) return;
  const downloaded = Math.max(0, Number(payload.downloaded) || 0);
  const total = Math.max(0, Number(payload.total) || 0);
  const pct = total > 0 ? Math.min(100, Math.round((downloaded / total) * 100)) : 0;
  const title = $('updateProgressTitle');
  const percent = $('updateProgressPercent');
  const track = $('updateProgressTrack');
  const fill = $('updateProgressFill');
  const meta = $('updateProgressMeta');
  const version = payload.version || state.updateInfo?.latest_version || '';
  panel.classList.remove('hidden');
  const cancelBtn = $('updateProgressCancel');
  if (cancelBtn) cancelBtn.disabled = false;
  if (title) title.textContent = version ? `正在下载更新 v${version}` : '正在下载更新';
  if (percent) percent.textContent = total > 0 ? `${pct}%` : '';
  if (track) track.classList.toggle('indeterminate', total <= 0);
  if (fill && total > 0) fill.style.width = `${pct}%`;
  if (meta) {
    meta.textContent = total > 0
      ? `${formatBytes(downloaded)} / ${formatBytes(total)}`
      : `已下载 ${formatBytes(downloaded)}`;
  }
  const text = $('updateBtnText');
  if (text) text.textContent = total > 0 ? `更新中 ${pct}%` : '更新中...';
}

function renderUpdateIndicator() {
  const info = state.updateInfo;
  const btn = $('updateBtn');
  const dot = $('updateDot');
  const text = $('updateBtnText');
  if (!btn || !dot || !text) return;
  const has = !!info?.has_update;
  btn.classList.toggle('has-update', has);
  btn.classList.toggle('updating', false);
  dot.classList.toggle('hidden', !has);
  if (has) {
    text.textContent = '发现新版本';
    btn.dataset.tip = `发现新版本 v${info.latest_version}，点击更新`;
  } else {
    text.textContent = '检查更新';
    btn.dataset.tip = '检查 GitHub Release 更新';
  }
}

// 把 Release 的 Markdown 说明整理成可在弹窗中显示的纯文本：保留全部条目，不再截断行数或字数。
function formatReleaseNotes(notes) {
  const out = [];
  for (const raw of String(notes || '').replace(/\r/g, '').split('\n')) {
    let line = raw.trim();
    if (!line) continue;
    let heading = false;
    const h = line.match(/^#{1,6}\s+(.*)$/);
    if (h) { heading = true; line = h[1].trim(); }
    line = line
      .replace(/`([^`]+)`/g, '$1')
      .replace(/\*\*([^*]+)\*\*/g, '$1')
      .replace(/^[-*•]\s+/, '')
      .trim();
    if (!line) continue;
    out.push(heading ? `【${line}】` : `• ${line}`);
  }
  return out.join('\n');
}

async function promptUpdate(info) {
  if (!info?.has_update) return false;
  if (!info.download_url) {
    toast('该版本暂未提供可下载的 exe 文件', 'error', 2600);
    return false;
  }
  const notesText = formatReleaseNotes(info.notes);
  const messageLines = [`当前版本：v${info.current_version}`];
  if (notesText) messageLines.push('', '更新内容：', notesText);
  messageLines.push('', '是否下载并自动更新？');
  const ok = await openModal({
    title: `发现新版本 v${info.latest_version}`,
    titleClass: 'update-modal-title',
    panelClass: 'update-modal',
    message: messageLines.join('\n'),
    confirmText: '下载并更新',
    dismissible: false,
  });
  if (!ok) return false;
  const btn = $('updateBtn');
  const text = $('updateBtnText');
  btn?.classList.add('updating');
  if (text) text.textContent = '更新中...';
  applyUpdateProgress({ version: info.latest_version, downloaded: 0, total: Number(info.size || 0) });
  try {
    await call('install_update', { version: info.latest_version, url: info.download_url, size: Number(info.size || 0) });
    toast('更新已下载，程序即将重启完成更新', 'success', 2600);
    return true;
  } catch (e) {
    const msg = errMsg(e);
    hideUpdateProgress();
    btn?.classList.remove('updating');
    renderUpdateIndicator();
    if (msg.includes('已取消')) {
      toast('已取消下载更新', 'error', 1800);
    } else {
      toast(`更新失败：${msg}`, 'error', 3600);
    }
    return false;
  }
}

async function checkForUpdates(manual = false) {
  if (ui.updateChecking) return state.updateInfo;
  ui.updateChecking = true;
  try {
    const info = await call('check_update');
    state.updateInfo = info || null;
    renderUpdateIndicator();
    if (manual) {
      if (!info?.has_update) toast(`当前已是最新版本 v${info?.current_version || ''}`.trim(), 'success', 1800);
    } else if (info?.has_update && state.config?.global_settings?.auto_update !== false) {
      // 开启“接收更新弹窗”时，自动检查到新版本直接弹出更新窗口
      const version = String(info.latest_version || '');
      if (ui.promptedUpdateVersion !== version && $('modalBackdrop')?.classList.contains('hidden')) {
        ui.promptedUpdateVersion = version;
        promptUpdate(info);
      }
    }
    return info;
  } catch (e) {
    if (manual) toast(`检查更新失败：${errMsg(e)}`, 'error', 3200);
    return null;
  } finally {
    ui.updateChecking = false;
  }
}

async function onUpdateButtonClick() {
  let info = state.updateInfo;
  if (!info || !info.has_update) {
    info = await checkForUpdates(true);
    if (!info || !info.has_update) return;
  }
  if (!info.has_update) return;
  await promptUpdate(info);
}

async function setupListeners() {
  try {
    await listen('log', (event) => {
      const message = typeof event.payload === 'string' ? event.payload : event.payload?.message;
      if (message != null) appendLog(String(message));
    });
    await listen('status', (event) => {
      const payload = event.payload;
      if (payload && typeof payload === 'object') {
        applyStatus(payload.status, payload.paused);
      } else {
        applyStatus(String(payload));
      }
    });
    await listen('config', (event) => {
      applyConfig(event.payload, false);
    });
    await listen('gamepad-capture', (event) => {
      onGamepadCaptureEvent(event.payload || {});
    });
    await listen('catch-history', (event) => {
      applyCatchHistory(event.payload || {});
    });
    await listen('update-progress', (event) => {
      applyUpdateProgress(event.payload || {});
    });
  } catch (e) {
    console.error('listen failed', e);
  }
}

async function init() {
  if (!window.__TAURI__ || !window.__TAURI__.core) {
    document.body.innerHTML = '<div style="padding:40px;font-family:sans-serif">Tauri API 不可用，请通过 AnimalsFish 程序启动。</div>';
    return;
  }
  invoke = window.__TAURI__.core.invoke;
  listen = window.__TAURI__.event.listen;

  bindStaticEvents();

  let boot;
  try {
    boot = await call('get_bootstrap');
  } catch (e) {
    toast(`初始化失败：${errMsg(e)}`, 'error', 4000);
    setTimeout(() => call('show_main_window').catch(() => {}), 80);
    return;
  }
  state.dataDir = boot.data_dir || '';
  state.config = boot.config;
  state.fishCatalog = (Array.isArray(boot.fish_catalog) ? boot.fish_catalog : []).map((f) => ({ ...f, rod_type: f.rod_type || f.type || '' }));
  // 注入鱼名对照（简/繁 -> 官方英文名），供日志翻译把嵌入的鱼名换成英文。
  if (window.I18N?.setFishNames) {
    const namePairs = {};
    for (const f of state.fishCatalog) {
      if (f.name && f.name_en) namePairs[f.name] = f.name_en;
      if (f.name_tw && f.name_en) namePairs[f.name_tw] = f.name_en;
    }
    window.I18N.setFishNames(namePairs);
  }
  applyCatchHistory(boot.catch_history || {});
  updateFilterBadge();
  state.logs = Array.isArray(boot.logs) ? boot.logs.slice(-500) : [];
  const footerVersion = $('footerVersion');
  if (footerVersion && boot.version) footerVersion.textContent = `v${boot.version}`;
  ui.bootLoaded = true;
  resetFishDraft();
  applyTheme(state.config.global_settings.theme);
  applyLanguage(state.config.global_settings.language);
  renderBanner();
  document.documentElement.dataset.booted = '1';
  renderFish();
  renderGlobal();
  renderLogs();
  await switchPage('control', false);
  applyStatus(boot.status || '已停止', boot.paused);
  await setupListeners();
  renderUpdateIndicator();
  // 主窗口先隐藏创建，等主题和首屏内容渲染完成后再显示，避免启动白闪。
  setTimeout(() => {
    call('show_main_window').catch((e) => console.error('show_main_window failed', e));
  }, 80);
  ui.autoUpdateTimer = setTimeout(() => {
    ui.autoUpdateTimer = null;
    checkForUpdates(false);
  }, 2800);
  setInterval(() => {
    checkForUpdates(false);
  }, 6 * 60 * 60 * 1000);
}

init();