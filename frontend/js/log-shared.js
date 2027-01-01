/* AnimalsFish 日志行处理（主窗口 app.js 与独立日志窗口 log-window.js 共用）。
 *
 * 日志原文形如 "[2026-12-31 09:40:01] 本轮第1条: 芭蕾蓬蓬鱼, 重量: 1.5kg, 品质: 稀有"：
 *   - splitLogLine      拆出时间戳与正文；
 *   - isCatchLine       判断是否为钓获记录行（按鱼获品质着色）；
 *   - createLogNode     生成一行 DOM，英文模式下正文经 I18N.translateLog 翻译，分类仍按原文判断。
 */
(() => {
  // 钓到鱼日志按鱼获品质着色（标准/非凡/稀有/史诗/传奇），同时兼容繁体与个别异体写法。
  const QUALITY_LEVEL = {
    标准: 1, 標準: 1,
    非凡: 2,
    稀有: 3, 稀少: 3,
    史诗: 4, 史詩: 4,
    传奇: 5, 傳奇: 5, 传说: 5, 傳說: 5,
  };
  const LOG_TIME_RE = /^(\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\])\s*(.*)$/s;

  function splitLogLine(message) {
    const raw = String(message ?? '');
    const m = LOG_TIME_RE.exec(raw);
    return m ? { time: m[1], text: m[2] } : { time: '', text: raw };
  }

  function catchQualityLevel(text) {
    // 兼容繁体界面下 OCR/日志里出现的「品質」。
    const qMatch = text.match(/品[质質][:：]\s*([^\s,，]+)/);
    const quality = qMatch ? qMatch[1].trim() : '';
    return QUALITY_LEVEL[quality] || 1;
  }

  function isCatchLine(text) {
    return text.startsWith('钓到鱼:') || text.startsWith('钓到鱼：') || /^本轮第\d+条[:：]/.test(text);
  }

  function logLineClass(message) {
    const text = splitLogLine(message).text;
    return isCatchLine(text) ? `log-line log-catch log-catch-q${catchQualityLevel(text)}` : 'log-line';
  }

  function createLogNode(message) {
    const { time, text } = splitLogLine(message);
    const div = document.createElement('div');
    div.className = logLineClass(message);
    if (time) {
      const span = document.createElement('span');
      span.className = 'log-time';
      span.textContent = time;
      div.appendChild(span);
    }
    div.appendChild(document.createTextNode(window.I18N ? window.I18N.translateLog(text) : text));
    return div;
  }

  window.LogShared = { splitLogLine, catchQualityLevel, isCatchLine, logLineClass, createLogNode };
})();
