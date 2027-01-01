/* AnimalsFish 多语言引擎（简体 / 繁體 / English）
 *
 * 作用：把界面上的简体中文文本（静态 HTML、JS 动态渲染的内容、Rust 推送的状态文本）
 * 在 DOM 层实时转换，无需改动各处字符串：
 *   - traditional：简体 -> 繁体（台湾正体）
 *   - english    ：简体 -> English（词表见 i18n-en.js，未收录的中文原样保留；
 *                 日志栏不走 DOM 转换，由 translateLog 按日志模板单独翻译）
 *
 * 用法：
 *   I18N.setMode('simplified' | 'traditional' | 'english')
 *   I18N.convert(text)        // 简 -> 繁（不论当前模式，始终转换）
 *   I18N.toSimplified(text)   // 繁 -> 简（用于把用户输入的繁体搜索词转成简体去匹配数据）
 *   I18N.isTraditional() / I18N.isEnglish() / I18N.mode
 *   I18N.translateLog(text)  // 英文模式下翻译 Rust 日志
 *   I18N.setFishNames(map)  // 注入 鱼名 -> 英文官方名，供日志翻译使用
 *
 * 需要固定显示原文（例如“简体”按钮本身）的元素加 data-i18n-skip，其子树不会被转换。
 */
(() => {
  const MODES = ['simplified', 'traditional', 'english'];
  const ATTRS = ['title', 'alt', 'placeholder', 'aria-label', 'data-tip'];
  const SKIP_SELECTOR = '[data-i18n-skip], script, style';
  const CJK_RE = /[㐀-鿿]/;

  // ---- 简繁表 ----
  const raw = window.__I18N_DATA__ || { chars: '', phrases: '', rchars: '', rphrases: '' };

  function parseChars(str) {
    const map = new Map();
    const units = Array.from(str || '');
    for (let i = 0; i + 1 < units.length; i += 2) map.set(units[i], units[i + 1]);
    return map;
  }

  function parsePhrases(str) {
    const map = new Map();
    for (const line of (str || '').split('\n')) {
      if (!line) continue;
      const tab = line.indexOf('\t');
      if (tab > 0) map.set(line.slice(0, tab), line.slice(tab + 1));
    }
    return map;
  }

  // 短语表：按最大正向匹配，先查词组，未命中再查单字。
  const charMap = parseChars(raw.chars);
  const phraseMap = parsePhrases(raw.phrases);
  // 台湾正体以「岩」为标准字，zhconv 把它映射成异体「巖」；这里改回「岩」，
  // 避免官方繁体鱼名「擬岩魚」「熔岩魚」被二次转换写成异体。
  charMap.set('岩', '岩');
  // 反向表（繁 -> 简），用于把用户输入的繁体搜索词转回简体去匹配数据。
  const reverseCharMap = parseChars(raw.rchars);
  const reversePhraseMap = parsePhrases(raw.rphrases);
  function buildIndex(phrases, chars) {
    const firstChars = new Set(chars.keys());
    for (const k of phrases.keys()) firstChars.add(k[0]);
    let maxLen = 0;
    for (const k of phrases.keys()) if (k.length > maxLen) maxLen = k.length;
    return { phrases, chars, firstChars, maxLen };
  }

  function walk(text, idx) {
    const { phrases, chars, firstChars, maxLen } = idx;
    const src = Array.from(text);
    const n = src.length;
    let possible = false;
    for (let i = 0; i < n && !possible; i++) possible = firstChars.has(src[i]);
    if (!possible) return text;
    const out = [];
    let i = 0;
    while (i < n) {
      let hit = null;
      for (let len = Math.min(maxLen, n - i); len >= 2; len--) {
        const v = phrases.get(src.slice(i, i + len).join(''));
        if (v != null) {
          hit = { v, len };
          break;
        }
      }
      if (hit) {
        out.push(hit.v);
        i += hit.len;
        continue;
      }
      const v = chars.get(src[i]);
      out.push(v != null ? v : src[i]);
      i += 1;
    }
    return out.join('');
  }

  // ---- 台湾用语补充表 ----
  // zhconv 只做字形和部分词汇转换，以下按台湾软件界面的惯用词（微软术语 + 通行用法）补充/覆盖。
  // 全部是“简体原文 -> 台湾用语”，最长匹配优先；新增文案若有大陆惯用词，在这里补一条即可。
  const TW_VOCAB = {
    '默认预设': '內建預設',
    '智能钓鱼': '智慧釣魚',
    '恢复默认热键': '重設預設快速鍵',
    '已恢复默认热键': '已重設為預設快速鍵',
    '恢复默认': '還原預設值',
    '无法恢复': '無法復原',
    '从备份恢复': '從備份還原',
    '已从备份恢复': '已從備份還原',
    '恢复图鉴备份': '還原圖鑑備份',
    '已激活游戏窗口': '已將遊戲視窗切至前景',
    'API 返回': 'API 傳回',
    '未返回': '未傳回',
    '过渡帧': '過渡影格',
    '首次捕获': '首次捕獲',
    '切换反序': '切換為反向排序',
    '回退到': '改用',
    '已设为': '已設定為',
    // 界面与基本动词
    '界面': '介面', '窗口': '視窗', '弹窗': '彈出視窗', '视图': '檢視', '快捷键': '快速鍵',
    '默认': '預設', '设置': '設定', '配置': '設定', '保存': '儲存', '存储': '儲存', '打开': '開啟',
    '搜索': '搜尋', '点击': '點選', '重置': '重設', '重命名': '重新命名', '添加': '新增', '创建': '建立',
    '导入': '匯入', '导出': '匯出', '拆分': '分割', '当前': '目前', '模板': '範本', '循环': '迴圈',
    '文件': '檔案', '文件夹': '資料夾', '压缩包': '壓縮檔', '仓库': '儲存庫',
    // 技术用语
    '调试': '偵錯', '智能': '智慧', '运行': '執行', '程序': '程式', '重启': '重新啟動', '手柄': '控制器',
    '检测': '偵測', '识别': '辨識', '超时': '逾時', '校验': '驗證', '生成': '產生', '数据': '資料',
    '支持': '支援', '网络': '網路', '后台': '背景', '屏幕': '螢幕', '捕获屏幕': '擷取螢幕', '指针': '指標',
    '跳转': '重新導向', '直连': '直接連線', '备用': '備援', '条目': '項目', '全局': '全域',
    '丢失': '遺失', '选中': '選取', '图标': '圖示', '序号': '編號', '通过': '透過',
    // 文案
    '售卖': '販售', '举报': '檢舉',
  };
  for (const [k, v] of Object.entries(TW_VOCAB)) if (k !== v) phraseMap.set(k, v);

  const forward = buildIndex(phraseMap, charMap);
  const reverse = buildIndex(reversePhraseMap, reverseCharMap);
  const s2t = (text) => walk(text, forward);
  const t2s = (text) => walk(text, reverse);

  // ---- 英文表（i18n-en.js） ----
  const enEntries = Object.entries(window.__I18N_EN__ || {});
  const enExact = new Map(enEntries);
  const enFirstChars = new Set();
  let enMaxLen = 0;
  for (const [k] of enExact) {
    enFirstChars.add(k[0]);
    if (k.length > enMaxLen) enMaxLen = k.length;
  }

  // 子串片段替换：动态消息由多条片段拼成（如 "已解锁「" + 鱼名 + "」标准品质"）。
  function enInline(text) {
    let possible = false;
    for (const c of text) {
      if (enFirstChars.has(c)) {
        possible = true;
        break;
      }
    }
    if (!possible) return text;
    const src = Array.from(text);
    const n = src.length;
    const out = [];
    let i = 0;
    while (i < n) {
      let hit = null;
      for (let len = Math.min(enMaxLen, n - i); len >= 1; len--) {
        const cand = src.slice(i, i + len).join('');
        const v = enExact.get(cand);
        if (v != null) {
          hit = { v, len };
          break;
        }
      }
      if (hit) {
        out.push(hit.v);
        i += hit.len;
      } else {
        out.push(src[i]);
        i += 1;
      }
    }
    return out.join('');
  }

  // 英文词 -> 中文原文（大小写不敏感），用于把英文模式下输入的搜索词换回数据源用的中文。
  const zhByEnglish = new Map();
  for (const [zh, en] of enExact) {
    const key = String(en).trim().toLowerCase();
    if (key && !zhByEnglish.has(key)) zhByEnglish.set(key, zh);
  }

  function toEnglish(text) {
    if (!text) return text;
    const m = /^(\s*)([\s\S]*?)(\s*)$/.exec(text);
    if (enExact.has(m[2])) return m[1] + enExact.get(m[2]) + m[3];
    return enInline(text);
  }

  // ---- 英文日志表（i18n-log-en.js，由 scripts/gen_log_rules.py 从 Rust 日志模板生成） ----
  const logRaw = window.__I18N_LOG_EN__ || { fixed: {}, rules: [] };
  const logFixed = new Map(Object.entries(logRaw.fixed || {}));
  const logRules = (logRaw.rules || []).map(([src, dst]) => [new RegExp(src), dst]);
  // 鱼名（简体/繁体 -> 英文官方名），由 app.js / log-window.js 在拿到数据后注入，用于翻译日志里嵌入的鱼名。
  const fishEn = new Map();
  function setFishNames(pairs) {
    fishEn.clear();
    for (const [zh, en] of Object.entries(pairs || {})) {
      if (zh && en) fishEn.set(zh, en);
    }
  }

  // 翻译一条 Rust 日志（仅 english 模式生效）：先按模板规则整句匹配，再把嵌入的鱼名、品质、地点等片段换成英文。
  function translateLog(text) {
    if (mode !== 'english' || !text) return text;
    let out = null;
    if (logFixed.has(text)) out = logFixed.get(text);
    else {
      for (const [re, dst] of logRules) {
        const replaced = text.replace(re, dst);
        if (replaced !== text) {
          out = replaced;
          break;
        }
      }
    }
    if (out == null) return text; // 未收录的日志原样保留，避免半中半英
    if (fishEn.size) {
      for (const [zh, en] of fishEn) {
        if (out.includes(zh)) out = out.split(zh).join(en);
      }
    }
    return enInline(out);
  }

  let protectedNames = [];
  function setProtectedNames(names) {
    const list = Array.from(new Set((names || []).map((n) => String(n || '').trim()).filter(Boolean)));
    list.sort((a, b) => b.length - a.length);
    protectedNames = list;
  }

  function transform(text) {
    if (!text || !protectedNames.length) {
      if (mode === 'traditional') return s2t(text);
      if (mode === 'english') return toEnglish(text);
      return text;
    }
    // 用户自定义预设名等属于用户原文，任何语言下都不参与翻译或简繁转换。
    // 但文本本身恰好等于该名称时（例如图鉴地点“岸边”），仍按普通界面词条翻译，
    // 避免自定义预设名与地点等常用词同名时误伤正常翻译。
    let masked = text;
    const standalone = text.trim();
    if (protectedNames.includes(standalone)) {
      if (mode === 'traditional') return s2t(text);
      if (mode === 'english') return toEnglish(text);
      return text;
    }
    const tokens = [];
    for (let i = 0; i < protectedNames.length; i++) {
      const name = protectedNames[i];
      if (!masked.includes(name)) continue;
      const token = `\uE000${i}\uE001`;
      masked = masked.split(name).join(token);
      tokens.push([token, name]);
    }
    if (!tokens.length) {
      if (mode === 'traditional') return s2t(text);
      if (mode === 'english') return toEnglish(text);
      return text;
    }
    let out = mode === 'traditional' ? s2t(masked) : mode === 'english' ? toEnglish(masked) : masked;
    for (const [token, name] of tokens) out = out.split(token).join(name);
    return out;
  }

  // ---- state ----
  // 初始固定为简体，实际语言只由后端配置（global_settings.language）在启动时通过 setMode 应用；
  // 不再读写 localStorage，避免残留缓存覆盖默认语言或与配置文件不一致。
  let mode = 'simplified';

  // 记录原文，切回简体时还原；也用来避免把已转换的文本再次转换。
  const textSource = new WeakMap(); // Text -> { src, out }
  const attrSource = new WeakMap(); // Element -> Map<attr, { src, out }>

  function translateText(node) {
    if (mode === 'simplified') return;
    const cur = node.data;
    if (!cur || !CJK_RE.test(cur)) return;
    const saved = textSource.get(node);
    if (saved && saved.out === cur) return; // 已是转换结果
    const out = transform(cur);
    if (out === cur) return;
    textSource.set(node, { src: cur, out });
    node.data = out;
  }

  function translateAttributes(el) {
    for (const attr of ATTRS) {
      if (!el.hasAttribute(attr)) continue;
      const cur = el.getAttribute(attr);
      if (!cur || !CJK_RE.test(cur)) continue;
      const saved = attrSource.get(el)?.get(attr);
      if (saved && saved.out === cur) continue; // 已是转换结果
      const out = transform(cur);
      if (out === cur) continue;
      let map = attrSource.get(el);
      if (!map) {
        map = new Map();
        attrSource.set(el, map);
      }
      map.set(attr, { src: cur, out });
      el.setAttribute(attr, out);
    }
  }

  function isSkipped(node) {
    const el = node.nodeType === Node.ELEMENT_NODE ? node : node.parentElement;
    if (!el || el.closest(SKIP_SELECTOR)) return true;
    // 日志由 Rust 生成，英文模式下保留原文（避免半中半英的替换）。
    return mode === 'english' && !!el.closest('#logField');
  }

  function translateTree(root) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
      acceptNode: (node) => (isSkipped(node) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT),
    });
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      if (node.nodeType === Node.TEXT_NODE) translateText(node);
      else translateAttributes(node);
    }
  }

  function restoreTree(root) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      if (node.nodeType === Node.TEXT_NODE) {
        const saved = textSource.get(node);
        if (saved && node.data === saved.out) node.data = saved.src;
        textSource.delete(node);
      } else {
        const map = attrSource.get(node);
        if (!map) continue;
        for (const [attr, saved] of map) {
          if (node.hasAttribute(attr) && node.getAttribute(attr) === saved.out) node.setAttribute(attr, saved.src);
        }
        attrSource.delete(node);
      }
    }
  }

  function handleMutations(records) {
    if (mode === 'simplified') return;
    for (const r of records) {
      const target = r.target;
      if (r.type === 'characterData') {
        if (target.nodeType === Node.TEXT_NODE && !isSkipped(target)) translateText(target);
      } else if (r.type === 'attributes') {
        if (ATTRS.includes(r.attributeName) && !isSkipped(target)) translateAttributes(target);
      } else if (r.type === 'childList') {
        for (const node of r.addedNodes) {
          if (isSkipped(node)) continue;
          if (node.nodeType === Node.TEXT_NODE) translateText(node);
          else if (node.nodeType === Node.ELEMENT_NODE) translateTree(node);
        }
      }
    }
  }

  let observer = null;
  function ensureObserver() {
    if (observer || !document.body) return;
    observer = new MutationObserver(handleMutations);
    observer.observe(document.body, {
      childList: true,
      subtree: true,
      characterData: true,
      attributes: true,
      attributeFilter: ATTRS,
    });
  }

  function applyDocumentFlags() {
    document.documentElement.dataset.lang = mode;
    document.documentElement.lang = mode === 'traditional' ? 'zh-Hant' : mode === 'english' ? 'en' : 'zh-CN';
  }

  function setMode(next) {
    const normalized = MODES.includes(next) ? next : 'simplified';
    const changed = normalized !== mode;
    mode = normalized;
    applyDocumentFlags();
    if (mode === 'simplified') {
      observer?.disconnect();
      observer = null;
      if (changed && document.body) restoreTree(document.body);
      return;
    }
    if (!document.body) return;
    const firstStart = !observer;
    ensureObserver();
    if (changed || firstStart) {
      // 先还原为简体原文，再按当前语言整体转换（简繁互切、切到英文/从英文切回都走这条路）。
      restoreTree(document.body);
      translateTree(document.body);
    }
  }

  window.I18N = {
    setMode,
    get mode() {
      return mode;
    },
    isTraditional: () => mode === 'traditional',
    isEnglish: () => mode === 'english',
    convert: (text) => (text == null ? text : s2t(String(text))),
    toSimplified: (text) => (text == null ? text : t2s(String(text))),
    toEnglish: (text) => (text == null ? text : toEnglish(String(text))),
    translateLog: (text) => (text == null ? text : translateLog(String(text))),
    englishTermToZh: (text) => zhByEnglish.get(String(text ?? '').trim().toLowerCase()) || '',
    setFishNames,
    setProtectedNames,
  };

  applyDocumentFlags();
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => setMode(mode));
  } else {
    setMode(mode);
  }
})();
