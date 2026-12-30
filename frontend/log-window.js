(() => {
  const $ = (id) => document.getElementById(id);
  const QUALITY_LEVEL = {
    标准: 1, 標準: 1,
    非凡: 2,
    稀有: 3, 稀少: 3,
    史诗: 4, 史詩: 4,
    传奇: 5, 傳奇: 5, 传说: 5, 傳說: 5,
  };
  const LOG_TIME_RE = /^(\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\])\s*(.*)$/s;

  let invoke;
  let listen;
  let logs = [];
  let pinned = false;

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

  function splitLogLine(message) {
    const raw = String(message ?? '');
    const m = LOG_TIME_RE.exec(raw);
    return m ? { time: m[1], text: m[2] } : { time: '', text: raw };
  }

  function catchQualityLevel(text) {
    const qMatch = text.match(/品质[:：]\s*([^\s,，]+)/);
    const quality = qMatch ? qMatch[1].trim() : '';
    return QUALITY_LEVEL[quality] || 1;
  }

  function createLogNode(message) {
    const { time, text } = splitLogLine(message);
    const div = document.createElement('div');
    let cls = 'log-line';
    if (text.startsWith('钓到鱼:') || text.startsWith('钓到鱼：') || /^本轮第\d+条[:：]/.test(text)) {
      cls += ` log-catch log-catch-q${catchQualityLevel(text)}`;
    }
    div.className = cls;
    if (time) {
      const span = document.createElement('span');
      span.className = 'log-time';
      span.textContent = time;
      div.appendChild(span);
    }
    div.appendChild(document.createTextNode(text));
    return div;
  }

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
      logs = Array.isArray(boot.logs) ? boot.logs.slice(-500) : [];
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
      await listen('config', (event) => {
        applyTheme(event.payload?.global_settings?.theme);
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
