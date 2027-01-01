import json, os, pathlib, zhconv
ROOT = pathlib.Path(__file__).resolve().parent.parent
p = os.path.join(os.path.dirname(zhconv.__file__), 'zhcdict.json')
d = json.load(open(p, encoding='utf-8'))
keys = sorted(set(d['zh2Hant']) | set(d['zh2TW']))
def has_cjk(s): return any('\u3400' <= c <= '\u9fff' or '\uf900' <= c <= '\ufaff' for c in s)
# 仅保留 BMP 内的字符，避免 JS 端按 UTF-16 处理时遇到代理对。 
def bmp_only(s): return all(ord(c) <= 0xffff for c in s)
chars = {}
for k in keys:
    if len(k) == 1 and has_cjk(k) and bmp_only(k):
        v = zhconv.convert(k, 'zh-tw')
        if v != k and bmp_only(v): chars[k] = v
phr = {}
for k in keys:
    if len(k) > 1 and has_cjk(k) and bmp_only(k):
        v = zhconv.convert(k, 'zh-tw')
        if bmp_only(v) and ''.join(chars.get(c, c) for c in k) != v: phr[k] = v
# sanity: every phrase value must be non-empty and deterministic
char_str = ''.join(k + v for k, v in chars.items())
phrase_str = '\n'.join(k + '\t' + v for k, v in phr.items())
# 反向表（繁 -> 简）：用于把用户输入的繁体搜索词转回简体去匹配数据。多对一时取 zhconv 的通用简体写法。
rchars = {}
for v in chars.values():
    r = zhconv.convert(v, 'zh-cn')
    if r != v and len(r) == 1 and bmp_only(r): rchars.setdefault(v, r)
rphr = {}
for v in phr.values():
    r = zhconv.convert(v, 'zh-cn')
    if r != v and bmp_only(r): rphr.setdefault(v, r)
rchar_str = ''.join(k + v for k, v in rchars.items())
rphrase_str = '\n'.join(k + '\t' + v for k, v in rphr.items())

out = ('/* 简繁转换数据表，由 zhconv (MIT) 的 OpenCC 词典数据派生：\n'
       '   chars/phrases   简体 -> 台湾正体标准（单字表 + 仅保留无法由单字表直接推导的词组表，含一对多歧义词与台湾常用词汇）\n'
       '   rchars/rphrases 繁体 -> 简体（用于搜索输入回转）\n'
       '   生成脚本：scripts/gen_i18n_data.py。请勿手工修改。 */\n')
out += 'window.__I18N_DATA__ = {\n  chars: %s,\n  phrases: %s,\n  rchars: %s,\n  rphrases: %s\n};\n' % (
    json.dumps(char_str, ensure_ascii=False), json.dumps(phrase_str, ensure_ascii=False),
    json.dumps(rchar_str, ensure_ascii=False), json.dumps(rphrase_str, ensure_ascii=False))
(ROOT / 'frontend' / 'generated' / 'i18n-data.js').write_text(out, encoding='utf-8', newline='\n')
print('chars', len(chars), 'phrases', len(phr), 'bytes', len(out.encode()))
