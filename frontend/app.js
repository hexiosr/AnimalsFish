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
  fish: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M20.5 12c-2.2-3.4-5.6-5.2-9.5-5.2-3.2 0-5.8 1.6-7.8 5.2 2 3.6 4.6 5.2 7.8 5.2 3.9 0 7.3-1.8 9.5-5.2z"/><path d="M3.2 12L1 8.6v6.8L3.2 12z"/><circle cx="16.2" cy="11" r=".8" fill="currentColor" stroke="none"/></svg>`,
};

const state = {
  config: null,
  status: '已停止',
  paused: true,
  logs: [],
  fishRarities: {},
  dailyCatches: { date: '', counts: {} },
  page: 'control',
  dataDir: '',
  elapsedBeforeMs: 0,
  runStartedAt: null,
  timerHandle: null,
};

const ui = {
  draft: null,
  draftKey: null,
  fishMeta: {},
  captureTarget: null,
  gamepadCapturing: false,
  gamepadButton: null,
  gamepadPressStart: 0,
  gamepadTimer: null,
  dropdown: null,
  modalResolve: null,
  bootLoaded: false,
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

function toast(message, type = 'success', duration = 2400) {
  const stack = $('toastStack');
  if (!stack) return;
  const el = document.createElement('div');
  el.className = `toast ${type}`;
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

function presetDisplayLabel(key) {
  const p = state.config.presets[key];
  if (!p) return key;
  if (isDefaultSlot(key) || p.display_name === p.template_name) return p.display_name;
  return `${p.display_name}（${p.template_name}）`;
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
  document.querySelectorAll('#themeSegment .segment-item').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.themeMode === mode);
  });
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
  renderBanner();
  renderFish();
  renderGlobal();
}

// ---------- banner ----------
function renderBanner() {
  hideTooltip();
  const cfg = state.config;
  if (!cfg) return;
  const cur = currentPreset();
  const g = cfg.global_settings;

  $('presetSelectText').textContent = cur ? cur.display_name : '';
  $('presetSelectBtn').dataset.tip = cur
    ? `当前预设：${presetDisplayLabel(cfg.current_preset)}`
    : '';
  const canEdit = !isDefaultSlot(cfg.current_preset);
  $('renamePresetBtn').disabled = !canEdit;
  $('deletePresetBtn').disabled = !canEdit || sortedPresetKeys().length <= 2;

  $('switchKeyText').textContent = g.preset_hotkey_modifier;
  $('switchKeyBtn').dataset.tip = `按住绑定的切换键 + 数字 1-9 切换对应序号预设`;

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
    toast('已恢复当前模板默认值（尚未保存）', 'success', 2200);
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

  grid.innerHTML = [
    makeItemHtml(
      ICONS.keyboard,
      '启动/暂停键盘快捷键',
      '设置启动/暂停脚本的键盘快捷键',
      `<button class="key-pill" id="keyboardHotkeyBtn" data-tip="点击后按下新的键盘快捷键（支持鼠标侧键）">${escapeHtml(g.hotkey)}</button>`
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
      '操作时间的随机波动百分比',
      `<div class="control-row">
        <input class="jitter-range" id="jitterRange" type="range" min="0" max="30" step="1" value="${jitter}" style="--pct:${pct}%" />
        <span class="jitter-label" id="jitterLabel">${jitter}%</span>
      </div>`
    ),
    makeItemHtml(ICONS.reset, '恢复默认热键', '将所有快捷键恢复为默认值', `<button class="btn restore-hotkey-btn" id="resetHotkeysBtn">恢复</button>`),
  ].join('');

  $('keyboardHotkeyBtn').addEventListener('click', () => beginKeyCapture('hotkey'));
  $('gamepadSwitch').addEventListener('click', () => saveGlobal({ enable_gamepad: !g.enable_gamepad }));
  $('gamepadHotkeyBtn').addEventListener('click', () => {
    if (!state.config.global_settings.enable_gamepad) {
      toast('请先开启右侧的手柄快捷键开关', 'info', 1800);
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
      toast('已恢复默认热键', 'success');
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
  const modifier = cfg.global_settings.preset_hotkey_modifier;
  const keys = sortedPresetKeys();
  const items = keys.map((key, idx) => {
    const p = cfg.presets[key];
    const hint = idx < 9 ? `${modifier}+${idx + 1}` : '';
    return {
      value: key,
      label: p.display_name,
      hint,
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
  }, 180);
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
      if (cfg) toast(`预设切换键已设为 ${val}`, 'success', 1800);
    },
    100
  );
}

// ---------- modal ----------
function openModal({ title, message = '', input = undefined, placeholder = '', confirmText = '确定', danger = false }) {
  return new Promise((resolve) => {
    ui.modalResolve = resolve;
    $('modalTitle').textContent = title;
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
  const r = ui.modalResolve;
  ui.modalResolve = null;
  if (r) r(result);
}

function confirmModal() {
  const inputEl = $('modalInput');
  if (!inputEl.classList.contains('hidden')) {
    const v = inputEl.value.trim();
    if (!v) {
      toast('请输入预设名称', 'warning', 1800);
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
const QUALITY_RARITY = {
  标准: 1, 非凡: 2, 稀有: 3, 史诗: 4, 传说: 5, 传奇: 6,
  標準: 1, 稀少: 3, 史詩: 4, 傳說: 5, 傳奇: 6,
};

function catchRarityLevel(text) {
  const nameMatch = text.match(/^钓到鱼[:：]\s*(.+?)(?:[,，]\s*重量|$)/);
  const fishName = nameMatch ? nameMatch[1].trim() : '';
  let level = Number(state.fishRarities?.[fishName] || 0);
  if (!level) {
    const qMatch = text.match(/品质[:：]\s*([^\s,，]+)/);
    level = qMatch ? (QUALITY_RARITY[qMatch[1]] || 1) : 1;
  }
  return Math.max(1, Math.min(6, level || 1));
}

function logLineClass(message) {
  const text = String(message ?? '');
  if (text.startsWith('钓到鱼:') || text.startsWith('钓到鱼：')) {
    return `log-line log-catch log-catch-r${catchRarityLevel(text)}`;
  }
  return 'log-line';
}

function appendLog(message) {
  state.logs.push(message);
  if (state.logs.length > 500) {
    state.logs.splice(0, state.logs.length - 500);
  }
  const field = $('logField');
  if (!field) return;
  const div = document.createElement('div');
  div.className = logLineClass(message);
  div.textContent = message;
  field.appendChild(div);
  while (field.childElementCount > 500) field.removeChild(field.firstElementChild);
  field.scrollTop = field.scrollHeight;
}

function renderLogs() {
  const field = $('logField');
  if (!field) return;
  field.innerHTML = '';
  for (const line of state.logs.slice(-500)) {
    const div = document.createElement('div');
    div.className = logLineClass(line);
    div.textContent = line;
    field.appendChild(div);
  }
  field.scrollTop = field.scrollHeight;
}

// ---------- today codex ----------
const RARITY_LABELS = { 1: '标准', 2: '非凡', 3: '稀有', 4: '史诗', 5: '传说', 6: '传奇' };

function applyDailyCatches(daily) {
  const counts = daily && typeof daily.counts === 'object' && daily.counts ? daily.counts : {};
  state.dailyCatches = {
    date: daily && typeof daily.date === 'string' ? daily.date : '',
    counts,
  };
  if (state.page === 'codex') renderCodex();
}

function formatDailyDate(dateKey) {
  const m = String(dateKey || '').match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!m) return dateKey || '';
  return `${m[1]}年${Number(m[2])}月${Number(m[3])}日`;
}

function renderCodex() {
  const body = $('codexBody');
  if (!body) return;
  const daily = state.dailyCatches || { date: '', counts: {} };
  const entries = Object.entries(daily.counts || {})
    .map(([name, count]) => [name, Number(count) || 0])
    .filter(([, count]) => count > 0)
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], 'zh-CN'));

  const total = entries.reduce((sum, [, count]) => sum + count, 0);
  $('codexDate').textContent = formatDailyDate(daily.date);
  $('codexTotal').textContent = String(total);
  $('codexSpecies').textContent = String(entries.length);

  if (!entries.length) {
    body.innerHTML = `<div class="codex-empty">
      ${ICONS.fish}
      <strong>今天还没有鱼获</strong>
      <span>去钓鱼页签开始钓鱼，钓到的鱼会自动记录在这里</span>
    </div>`;
    return;
  }

  const iconMap = window.FISH_ICON_MAP || {};
  body.innerHTML = entries.map(([name, count]) => {
    const level = Math.max(1, Math.min(6, Number(state.fishRarities?.[name] || 0)));
    const label = RARITY_LABELS[level] || '鱼类';
    const iconPath = iconMap[name] || iconMap[String(name).trim()];
    const art = iconPath
      ? `<div class="codex-art"><img src="${escapeHtml(iconPath)}" alt="${escapeHtml(name)}" draggable="false" onerror="this.parentElement.classList.add('no-icon');this.remove()">${ICONS.fish}</div>`
      : `<div class="codex-art no-icon">${ICONS.fish}</div>`;
    return `<article class="codex-item codex-r${level}">
      ${art}
      <div class="codex-info">
        <div class="codex-name" title="${escapeHtml(name)}">${escapeHtml(name)}</div>
        <div class="codex-rarity">${label}</div>
      </div>
      <div class="codex-count"><strong>${count}</strong><span>次</span></div>
    </article>`;
  }).join('');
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
    renderCodex();
    if (refresh) {
      try {
        const daily = await call('get_daily_catches');
        applyDailyCatches(daily);
      } catch (e) {
        console.error('get_daily_catches failed', e);
      }
    }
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
    toast('智能钓鱼和预设参数这两个默认预设不能重命名', 'warning');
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
    toast(errMsg(e), 'warning', 2800);
  }
}

async function onDeletePreset() {
  closeDropdown();
  const key = state.config.current_preset;
  if (isDefaultSlot(key)) {
    toast('智能钓鱼和预设参数这两个默认预设不能删除', 'warning');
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
    toast(errMsg(e), 'warning', 2800);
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

  $('themeSegment').querySelectorAll('.segment-item').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const mode = btn.dataset.themeMode;
      if (state.config.global_settings.theme === mode) return;
      applyTheme(mode);
      const cfg = await saveGlobal({ theme: mode });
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

  $('githubLink').addEventListener('click', async () => {
    try {
      await call('open_github');
    } catch (e) {
      toast(`打开 GitHub 失败：${errMsg(e)}`, 'error');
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

  $('modalCancel').addEventListener('click', () => closeModal(false));
  $('modalConfirm').addEventListener('click', confirmModal);
  $('modalBackdrop').addEventListener('mousedown', (e) => {
    if (e.target === $('modalBackdrop')) closeModal(false);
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
    await listen('daily-catches', (event) => {
      applyDailyCatches(event.payload || {});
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
    return;
  }
  state.dataDir = boot.data_dir || '';
  state.config = boot.config;
  state.fishRarities = boot.fish_rarities || {};
  applyDailyCatches(boot.daily_catches || {});
  state.logs = Array.isArray(boot.logs) ? boot.logs.slice(-500) : [];
  const footerVersion = $('footerVersion');
  if (footerVersion && boot.version) footerVersion.textContent = `v${boot.version}`;
  ui.bootLoaded = true;
  resetFishDraft();
  applyTheme(state.config.global_settings.theme);
  renderBanner();
  renderFish();
  renderGlobal();
  renderLogs();
  renderCodex();
  await switchPage('control', false);
  applyStatus(boot.status || '已停止', boot.paused);
  await setupListeners();
}

init();