(() => {
  const $ = (id) => document.getElementById(id);
  let invoke;
  let listen;
  let logs = [];
  let pinned = false;
  const runtime = {
    status: '已停止',
    paused: true,
    elapsedBeforeMs: 0,
    runStartedAt: null,
  };

  function call(cmd, args) {
    return invoke(cmd, args || {});
  }

  function effectiveTheme(mode) {
    if (mode === 'Dark') return 'dark';
    if (mode === 'Light') return 'light';
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }

  function applyTheme(mode) {
    document.documentElement.dataset.theme = effectiveTheme(mode || 'Light');
  }

  function applyLanguage(mode) {
    const lang = mode === 'traditional' || mode === 'english' ? mode : 'simplified';
    if (window.I18N) window.I18N.setMode(lang);
  }

  function statusDisplay(status, paused) {
    const s = String(status || '');
    if (s === '运行中') return { label: '运行中', cls: 'status-running', paused: false };
    if (s === '未找到游戏窗口' || s === '游戏窗口不在前台') return { label: s, cls: 'status-paused', paused: true };
    if (s.includes('暂停')) return { label: '已暂停', cls: 'status-paused', paused: true };
    if (s.includes('停止')) return { label: '已停止', cls: 'status-stopped', paused: true };
    return {
      label: s || '已停止',
      cls: 'status-stopped',
      paused: paused === undefined ? runtime.paused : !!paused,
    };
  }

  function formatElapsed(ms) {
    const total = Math.max(0, Math.floor(ms / 1000));
    const h = String(Math.floor(total / 3600)).padStart(2, '0');
    const m = String(Math.floor((total % 3600) / 60)).padStart(2, '0');
    const s = String(total % 60).padStart(2, '0');
    return `${h}:${m}:${s}`;
  }

  function updateTimerDisplay() {
    let ms = runtime.elapsedBeforeMs;
    if (runtime.runStartedAt != null) ms += Date.now() - runtime.runStartedAt;
    const el = $('statusTime');
    if (el) el.textContent = formatElapsed(ms);
  }

  function applyStatus(status, paused, elapsedMs) {
    const info = statusDisplay(status, paused);
    if (typeof elapsedMs === 'number' && Number.isFinite(elapsedMs)) {
      runtime.elapsedBeforeMs = Math.max(0, elapsedMs);
      runtime.runStartedAt = info.paused ? null : Date.now();
    } else if (!info.paused && runtime.runStartedAt == null) {
      runtime.runStartedAt = Date.now();
    } else if (info.paused && runtime.runStartedAt != null) {
      runtime.elapsedBeforeMs += Date.now() - runtime.runStartedAt;
      runtime.runStartedAt = null;
    }
    runtime.status = status;
    runtime.paused = info.paused;
    const pill = $('statusPill');
    if (pill) pill.className = `status-pill ${info.cls}`;
    const text = $('statusText');
    if (text) {
      text.textContent = info.label;
      text.title = status || '';
    }
    updateTimerDisplay();
  }

  // 日志行的拆分、分类与 DOM 生成见 log-shared.js（与主窗口共用）。
  const createLogNode = (message) => window.LogShared.createLogNode(message);

  function renderLogs() {
    const field = $('logField');
    if (!field) return;
    field.innerHTML = '';
    for (const line of logs.slice(-500)) field.appendChild(createLogNode(line));
    field.scrollTop = field.scrollHeight;
  }

  function appendLog(message) {
    logs.push(message);
    if (logs.length > 500) logs.splice(0, logs.length - 500);
    const field = $('logField');
    if (!field) return;
    field.appendChild(createLogNode(message));
    while (field.childElementCount > 500) field.removeChild(field.firstElementChild);
    field.scrollTop = field.scrollHeight;
  }

  function bindWindowEvents() {
    $('logWinTitlebar')?.addEventListener('mousedown', (e) => {
      if (e.button !== 0) return;
      if (e.target.closest('button')) return;
      call('window_start_drag').catch(() => {});
    });
    $('logWinCloseBtn')?.addEventListener('click', () => {
      call('close_log_window').catch(() => {});
    });
    $('logWinPinBtn')?.addEventListener('click', async () => {
      const next = !pinned;
      try {
        await call('set_log_window_pinned', { value: next });
        pinned = next;
        const btn = $('logWinPinBtn');
        if (btn) {
          btn.classList.toggle('pinned', pinned);
          btn.title = pinned ? '取消置顶' : '置顶日志窗口';
          btn.setAttribute('aria-label', btn.title);
        }
      } catch (e) {
        console.error('set_log_window_pinned failed', e);
      }
    });
  }

  async function init() {
    if (!window.__TAURI__ || !window.__TAURI__.core) {
      document.body.innerHTML = '<div style="padding:24px;font-family:sans-serif">Tauri API 不可用，请通过 AnimalsFish 程序启动。</div>';
      return;
    }
    invoke = window.__TAURI__.core.invoke;
    listen = window.__TAURI__.event.listen;
    bindWindowEvents();
    try {
      const boot = await call('get_bootstrap');
      applyTheme(boot.config?.global_settings?.theme);
      applyLanguage(boot.config?.global_settings?.language);
      if (window.I18N?.setFishNames) {
        const namePairs = {};
        for (const f of boot.fish_catalog || []) {
          if (f.name && f.name_en) namePairs[f.name] = f.name_en;
          if (f.name_tw && f.name_en) namePairs[f.name_tw] = f.name_en;
        }
        window.I18N.setFishNames(namePairs);
      }
      logs = Array.isArray(boot.logs) ? boot.logs.slice(-500) : [];
      applyStatus(boot.status || '已停止', boot.paused, Number.isFinite(boot.elapsed_ms) ? boot.elapsed_ms : 0);
      setInterval(updateTimerDisplay, 250);
      renderLogs();
    } catch (e) {
      console.error('log window init failed', e);
    }
    try {
      await listen('log', (event) => {
        const message = typeof event.payload === 'string' ? event.payload : event.payload?.message;
        if (message != null) appendLog(String(message));
      });
      await listen('logs-cleared', () => {
        logs = [];
        renderLogs();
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
        const prevLang = window.I18N ? window.I18N.mode : '';
        applyTheme(event.payload?.global_settings?.theme);
        applyLanguage(event.payload?.global_settings?.language);
        if (window.I18N && window.I18N.mode !== prevLang) renderLogs();
      });
    } catch (e) {
      console.error('log window listen failed', e);
    }
    // 窗口先隐藏创建，等主题和日志内容渲染完成后再显示，避免 WebView2 首帧白屏闪烁。
    setTimeout(() => {
      call('show_log_window').catch((e) => console.error('show_log_window failed', e));
    }, 80);
  }

  init();
})();
