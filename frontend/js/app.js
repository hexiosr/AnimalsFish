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
  // 筛选弹层移到 body 顶层并用 fixed 定位，避免被左侧栏或网格容器裁剪/遮挡。
  const filterPop = $('filterPopover');
  if (filterPop && filterPop.parentElement !== document.body) document.body.appendChild(filterPop);
  const titlebar = $('titlebar');
  titlebar.addEventListener('mousedown', (e) => {
    if (e.button !== 0) return;
    if (e.target.closest('button')) return;
    call('window_start_drag').catch(() => {});
  });
  $('minBtn').addEventListener('click', () => call('window_minimize').catch(() => {}));
  const syncMaximizeButton = (maximized) => {
    const btn = $('maxBtn');
    if (!btn) return;
    const label = maximized ? T('还原', 'Restore') : T('最大化', 'Maximize');
    btn.classList.toggle('maximized', !!maximized);
    btn.title = label;
    btn.setAttribute('aria-label', label);
  };
  $('maxBtn')?.addEventListener('click', async () => {
    try {
      const maximized = await call('window_toggle_maximize');
      syncMaximizeButton(!!maximized);
    } catch (e) {
      toast(`最大化/还原窗口失败：${errMsg(e)}`, 'error', 2400);
    }
  });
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
      await saveGlobal({ theme: mode });
    });
  });

  $('titlebarLang')?.querySelectorAll('.titlebar-theme-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const mode = btn.dataset.langMode;
      if (!state.config || normalizeLanguage(state.config.global_settings.language) === mode) return;
      // 保存后由 applyConfig -> applyLanguage 统一切换语言并重绘图鉴。
      await saveGlobal({ language: mode });
    });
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
      await call('open_log_window', { elapsedMs: currentElapsedMs() });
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

  document.querySelectorAll('.book-tab[data-codex-category]').forEach((tab) => {
    tab.addEventListener('click', () => {
      const next = tab.dataset.codexCategory === 'other' ? 'other' : 'fish';
      if (state.codexCategory === next) return;
      state.codexCategory = next;
      state.codexDayQualityHidden?.clear();
      state.codexModalFish = '';
      state.codexModalQuality = '';
      state.codexModalForm = -1;
      state.codexModalDetail = null;
      if (state.page === 'codex') renderCodex();
    });
  });
  $('codexAllFishBtn')?.addEventListener('click', () => {
    if (state.codexDate) setCodexDate('');
  });
  $('codexTodayBtn')?.addEventListener('click', () => setCodexDate(getTodayKey()));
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
  $('codexViewSelectBtn')?.addEventListener('click', (e) => {
    e.stopPropagation();
    openCodexViewDropdown();
  });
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
  const syncCodexSearchClear = () => {
    const input = $('codexSearchInput');
    const clear = $('codexSearchClear');
    if (input && clear) clear.classList.toggle('hidden', !input.value);
  };
  $('codexSearchInput')?.addEventListener('input', (e) => {
    syncCodexSearchClear();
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
  $('codexSearchClear')?.addEventListener('click', () => {
    const input = $('codexSearchInput');
    if (input) {
      input.value = '';
      input.focus();
    }
    syncCodexSearchClear();
    state.codexSearch = '';
    if (state.codexSearchTimer) {
      clearTimeout(state.codexSearchTimer);
      state.codexSearchTimer = null;
    }
    if (state.page === 'codex') renderCodex();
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
  $('codexBody')?.addEventListener('click', async (e) => {
    const mapBtn = e.target.closest('[data-open-map]');
    if (mapBtn) {
      e.preventDefault();
      openMapModal();
      return;
    }
    const fishNav = e.target.closest('[data-codex-fish-nav]');
    if (fishNav) {
      e.preventDefault();
      cycleCodexFish(Number(fishNav.dataset.codexFishNav) || 0);
      return;
    }
    const detailQuality = e.target.closest('[data-detail-quality]');
    if (detailQuality) {
      e.preventDefault();
      e.stopPropagation();
      if (state.codexDate) return;
      const idx = QUALITY_NAMES.indexOf(detailQuality.dataset.detailQuality || '');
      if (idx < 0 || !state.codexModalDetail?.fish) return;
      state.codexModalForm = idx;
      await renderCodexModal();
      return;
    }
    const btn = e.target.closest('[data-codex-action]');
    if (btn) {
      if (btn.dataset.codexAction === 'show-all') {
        setCodexDate('');
      } else if (btn.dataset.codexAction === 'reset-codex') {
        if ($('codexSearchInput')) $('codexSearchInput').value = '';
        syncCodexSearchClear();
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
      if (card?.dataset.fishName) {
        toggleCardQuality(
          card.dataset.fishName,
          qDot.dataset.cardQuality,
          qDot.getAttribute('aria-pressed') === 'true'
        );
      }
      return;
    }
    const card = e.target.closest('.codex-fish-card');
    if (card && card.dataset.fishName) {
      openCodexModal(card.dataset.fishName, card.dataset.fishQuality || '');
    }
  });
  $('codexBody')?.addEventListener('change', async (e) => {
    const weightInput = e.target.closest('#codexMaxWeight');
    if (weightInput) await saveCodexModalWeight(weightInput.value);
  });
  $('codexBody')?.addEventListener('keydown', async (e) => {
    const weightInput = e.target.closest('#codexMaxWeight');
    if (weightInput && e.key === 'Enter') {
      e.preventDefault();
      weightInput.blur();
      return;
    }
    const card = e.target.closest('.codex-fish-card');
    if (card && (e.key === 'Enter' || e.key === ' ')) {
      e.preventDefault();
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
  $('mapModalClose')?.addEventListener('click', closeMapModal);
  $('mapBackdrop')?.addEventListener('mousedown', (e) => {
    if (e.target === $('mapBackdrop')) closeMapModal();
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
    const filterPop = $('filterPopover');
    if (filterWrap && !filterWrap.contains(e.target) && !filterPop?.contains(e.target)) setFilterOpen(false);
  });
  document.addEventListener('contextmenu', (e) => e.preventDefault());
  window.addEventListener('resize', () => {
    if (!$('filterPopover')?.classList.contains('hidden')) positionFilterPopover();
    if (ui.maximizeSyncTimer) clearTimeout(ui.maximizeSyncTimer);
    ui.maximizeSyncTimer = setTimeout(async () => {
      ui.maximizeSyncTimer = null;
      try {
        const maximized = await call('window_is_maximized');
        const btn = $('maxBtn');
        if (!btn) return;
        const label = maximized ? T('还原', 'Restore') : T('最大化', 'Maximize');
        btn.classList.toggle('maximized', !!maximized);
        btn.title = label;
        btn.setAttribute('aria-label', label);
      } catch (_) {}
    }, 120);
  });

  window.addEventListener('keydown', async (e) => {
    if (!$('mapBackdrop')?.classList.contains('hidden')) {
      if (e.key === 'Escape') {
        e.preventDefault();
        e.stopPropagation();
        closeMapModal();
      }
      return;
    }
    if (!$('modalBackdrop').classList.contains('hidden')) return;
    if (ui.captureTarget) {
      await handleKeyCaptureEvent(e);
      return;
    }
    if (e.key === 'Escape') {
      if (ui.gamepadCapturing) stopGamepadCapture();
      const hadPopover = !$('calendarPopover')?.classList.contains('hidden') || !$('filterPopover')?.classList.contains('hidden');
      setCalendarOpen(false);
      setFilterOpen(false);
      closeDropdown();
      hideTooltip();
      if (state.page === 'codex' && !hadPopover) switchPage('control');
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
      `仅清除 ${dateLabel} 这一天的钓获记录：鱼种、次数、品质次数和当日最大重量；不会影响图鉴点亮状态、图鉴历史最大重量，也不会影响其他日期的钓获记录。此操作无法恢复，确定清除吗？`,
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
    message: '将清除所有日期（包含今天）的钓获记录：鱼种、次数、品质次数和每日最大重量；图鉴的点亮状态和历史最大重量保持不变。此操作无法恢复，建议先导出备份，确定清除吗？',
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

function renderReleaseInline(text) {
  return escapeHtml(text)
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
}

// 把 Release 的 Markdown 说明整理成有层级的结构化内容：章节标题、分组说明和条目。
function renderReleaseNotesHtml(notes) {
  const out = [];
  let sectionOpen = false;
  let listTag = '';
  const closeList = () => {
    if (listTag) {
      out.push(`</${listTag}>`);
      listTag = '';
    }
  };
  const closeSection = () => {
    closeList();
    if (sectionOpen) {
      out.push('</section>');
      sectionOpen = false;
    }
  };
  const ensureSection = () => {
    if (!sectionOpen) {
      out.push('<section class="release-section">');
      sectionOpen = true;
    }
  };
  for (const raw of String(notes || '').replace(/\r/g, '').split('\n')) {
    const line = raw.trim();
    if (!line) {
      closeList();
      continue;
    }
    const heading = line.match(/^(#{1,6})\s+(.*)$/);
    if (heading) {
      closeSection();
      const level = heading[1].length;
      const text = renderReleaseInline(heading[2].trim());
      if (level <= 2) {
        out.push(`<div class="release-notes-kicker"><span>${text}</span></div>`);
      } else {
        out.push(`<section class="release-section"><h4 class="release-section-title">${text}</h4>`);
        sectionOpen = true;
      }
      continue;
    }
    const bullet = raw.match(/^(\s*)[-*+]\s+(.*)$/);
    if (bullet) {
      ensureSection();
      if (listTag !== 'ul') {
        closeList();
        out.push('<ul class="release-list">');
        listTag = 'ul';
      }
      const depth = Math.min(2, Math.floor(bullet[1].replace(/\t/g, '  ').length / 2));
      out.push(`<li class="release-item${depth ? ` depth-${depth}` : ''}">${renderReleaseInline(bullet[2].trim())}</li>`);
      continue;
    }
    const numbered = raw.match(/^(\s*)\d+[.)]\s+(.*)$/);
    if (numbered) {
      ensureSection();
      if (listTag !== 'ol') {
        closeList();
        out.push('<ol class="release-list release-list-numbered">');
        listTag = 'ol';
      }
      const depth = Math.min(2, Math.floor(numbered[1].replace(/\t/g, '  ').length / 2));
      out.push(`<li class="release-item${depth ? ` depth-${depth}` : ''}">${renderReleaseInline(numbered[2].trim())}</li>`);
      continue;
    }
    closeList();
    out.push(`<p class="release-paragraph">${renderReleaseInline(line)}</p>`);
  }
  closeSection();
  return out.join('');
}

async function promptUpdate(info) {
  if (!info?.has_update) return false;
  if (!info.download_url) {
    toast('该版本暂未提供可下载的 exe 文件', 'error', 2600);
    return false;
  }
  const notesHtml = renderReleaseNotesHtml(info.notes);
  const parts = [
    `<div class="update-meta"><span>当前版本：</span><strong>v${escapeHtml(info.current_version)}</strong></div>`,
  ];
  if (notesHtml) {
    parts.push(`<div class="update-notes-label"><span>更新内容：</span></div><div class="release-notes">${notesHtml}</div>`);
  }
  parts.push('<p class="update-question">是否下载并自动更新？</p>');
  const ok = await openModal({
    title: `发现新版本 v${info.latest_version}`,
    titleClass: 'update-modal-title',
    panelClass: 'update-modal',
    html: parts.join(''),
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