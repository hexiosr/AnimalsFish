// ---------- banner ----------
function renderBanner() {
  hideTooltip();
  const cfg = state.config;
  if (!cfg) return;
  const cur = currentPreset();
  const g = cfg.global_settings;

  const presetTextEl = $('presetSelectText');
  presetTextEl.textContent = cur ? cur.display_name : '';
  // 只有内置默认预设名参与多语言转换；用户自定义的预设名保持原文。
  presetTextEl.toggleAttribute('data-i18n-skip', !cur || !isDefaultPresetDisplayName(cur.display_name));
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
  $('switchKeyBtn').removeAttribute('data-tip');

  $('pinBtn').classList.toggle('pinned', !!g.always_on_top);
  $('pinBtn').title = g.always_on_top ? '取消置顶' : '置顶窗口';
  const closeMinimize = !!g.close_minimize;
  const closeBtn = $('closeBtn');
  if (closeBtn) {
    closeBtn.removeAttribute('title');
    closeBtn.setAttribute('aria-label', closeMinimize ? '隐藏到托盘' : '关闭');
  }
}

// ---------- fish card ----------
function makeItemHtml(icon, title, sub, rightHtml, extraClass = '', hoverTip = true) {
  const titleAttr = hoverTip ? ` title="${escapeHtml(title)}"` : '';
  const subAttr = hoverTip ? ` title="${escapeHtml(sub)}"` : '';
  return `<div class="item ${extraClass}">
    <div class="item-icon">${icon}</div>
    <div class="item-text">
      <div class="item-title"${titleAttr}>${escapeHtml(title)}</div>
      <div class="item-sub"${subAttr}>${escapeHtml(sub)}</div>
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
  const debugOn = !!g.enable_debug_hotkey;
  const autoUpdateOn = g.auto_update !== false;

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
    makeItemHtml(
      ICONS.debug,
      '调试',
      '开启后可设置调试截图快捷键',
      `<div class="control-row">
        <button class="key-pill debug-key ${debugOn ? '' : 'disabled'}" id="debugHotkeyBtn">${escapeHtml(g.debug_hotkey)}</button>
        <button class="switch ${debugOn ? 'on' : ''}" id="debugSwitch" aria-label="调试"></button>
      </div>`,
      debugOn ? '' : 'item-off',
      false
    ),
    makeItemHtml(ICONS.closeMin, '关闭时隐藏到托盘', '开启后点击 × 隐藏到任务栏托盘，关闭后点击 × 退出应用', switchHtml('closeMinSwitch', !!g.close_minimize), g.close_minimize ? '' : 'item-off'),
    makeItemHtml(
      ICONS.update,
      '接收更新弹窗',
      '开启后：收到更新后会自动弹出更新窗口',
      `<button class="switch ${autoUpdateOn ? 'on' : ''}" id="autoUpdateSwitch" aria-label="接收更新弹窗"></button>`,
      '',
      false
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
  $('closeMinSwitch').addEventListener('click', () => saveGlobal({ close_minimize: !g.close_minimize }));
  $('debugSwitch').addEventListener('click', () => {
    const next = !state.config.global_settings.enable_debug_hotkey;
    if (!next && ui.captureTarget === 'debug_hotkey') endCaptureUi();
    saveGlobal({ enable_debug_hotkey: next });
  });
  $('debugHotkeyBtn').addEventListener('click', () => {
    if (!state.config.global_settings.enable_debug_hotkey) return;
    beginKeyCapture('debug_hotkey');
  });
  $('autoUpdateSwitch').addEventListener('click', async () => {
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
    if (item.skipI18n) btn.querySelector('.dropdown-label')?.setAttribute('data-i18n-skip', '');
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
      skipI18n: !isDefaultPresetDisplayName(p.display_name),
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
      if (next === codexDefaultView()) {
        if (next === 'today') setCodexDate(getTodayKey());
        else setCodexDate('');
        return;
      }
      const cfg = await saveGlobal({ codex_default_view: next });
      if (!cfg) return;
      const viewText = $('codexViewSelectText');
      if (viewText) viewText.textContent = next === 'today' ? '今日钓获' : '全部鱼类';
      if (next === 'today') setCodexDate(getTodayKey());
      else setCodexDate('');
      toast(`默认视图已设为「${next === 'today' ? '今日钓获' : '全部鱼类'}」`, 'success', 2400);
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
function openMapModal() {
  const backdrop = $('mapBackdrop');
  if (!backdrop) return;
  backdrop.setAttribute('aria-label', T('钓鱼地图', 'Fishing map'));
  const closeBtn = $('mapModalClose');
  if (closeBtn) closeBtn.setAttribute('aria-label', T('关闭地图', 'Close map'));
  const img = backdrop.querySelector('img');
  if (img) {
    img.alt = T('猛兽派对钓鱼地图', 'Party Animals fishing map');
    applyMapLanguage(normalizeLanguage(ui.langMode));
  }
  backdrop.classList.remove('hidden');
  setTimeout(() => closeBtn?.focus(), 20);
}

function closeMapModal() {
  $('mapBackdrop')?.classList.add('hidden');
}

function openModal({ title, message = '', html = undefined, input = undefined, placeholder = '', confirmText = '确定', danger = false, titleClass = '', panelClass = '', dismissible = true }) {
  return new Promise((resolve) => {
    ui.modalResolve = resolve;
    ui.modalDismissible = dismissible;
    const panel = $('modal');
    if (panel) panel.className = `glass modal${panelClass ? ` ${panelClass}` : ''}`;
    const titleEl = $('modalTitle');
    titleEl.textContent = title;
    titleEl.className = titleClass;
    const msg = $('modalMessage');
    if (html !== undefined) {
      msg.innerHTML = html;
      msg.classList.add('modal-message-rich');
    } else {
      msg.textContent = message;
      msg.classList.remove('modal-message-rich');
    }
    msg.classList.toggle('hidden', html === undefined && !message);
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
  if (s === '未找到游戏窗口' || s === '游戏窗口不在前台') return { label: s, cls: 'status-paused', paused: true };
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
  const el = $('statusTime');
  if (el) el.textContent = formatElapsed(currentElapsedMs());
}

function currentElapsedMs() {
  let ms = state.elapsedBeforeMs;
  if (state.runStartedAt != null) ms += Date.now() - state.runStartedAt;
  return Math.max(0, Math.round(ms));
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

