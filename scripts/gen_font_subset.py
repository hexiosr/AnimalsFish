"""重新生成前端内置字体子集 frontend/assets/fonts/NotoSansSC-subset.woff2。

覆盖范围：前端界面文案 + Rust 侧日志/状态文案 + fish.json 等数据 + 简繁转换表两端的全部字符
（即简体、繁体、英文/数字/符号都能用同一套 Noto Sans SC 渲染，不再出现混排回退）。

用法（需要 fonttools + brotli）：
    python scripts/gen_font_subset.py <NotoSansSC[wght].ttf 路径>
字体来源（OFL 许可）：https://github.com/google/fonts/blob/main/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf
"""
import pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "NotoSansSC[wght].ttf"
OUT = ROOT / "frontend" / "assets" / "fonts" / "NotoSansSC-subset.woff2"

sources = []
for pat in ["frontend/*.html", "frontend/js/*.js", "frontend/generated/*.js",
            "frontend/css/*.css", "resources/*.json", "src-tauri/src/**/*.rs"]:
    sources += [p for p in ROOT.glob(pat) if p.name != "i18n-data.js"]

chars = set()
for p in sources:
    chars |= set(p.read_text(encoding="utf-8", errors="ignore"))
# 简繁转换表：简体键 + 繁体值都纳入
d = (ROOT / "frontend" / "generated" / "i18n-data.js").read_text(encoding="utf-8")
chars |= set(d)
# 基础拉丁、标点与常用符号（为后续英文界面预留）
for lo, hi in [(0x20, 0x7E), (0xA0, 0xFF), (0x2010, 0x2027), (0x2030, 0x203A),
               (0x2190, 0x2199), (0x2460, 0x2473), (0x25A0, 0x25CF), (0x3000, 0x303F),
               (0xFF00, 0xFF5E)]:
    chars |= {chr(c) for c in range(lo, hi + 1)}
chars |= set("✓✔✕✖★☆→←↑↓·•…—–□■▲△▶◀")

unicodes = sorted({ord(c) for c in chars if ord(c) >= 0x20})
tmp = ROOT / "scripts" / ".font_chars.txt"
tmp.write_text("\n".join(f"{u:04X}" for u in unicodes), encoding="ascii")
cmd = [sys.executable, "-m", "fontTools.subset", str(FONT), f"--unicodes-file={tmp}",
       "--flavor=woff2", "--layout-features=*", "--notdef-outline", "--name-IDs=*",
       "--drop-tables+=DSIG", f"--output-file={OUT}"]
subprocess.run(cmd, check=True)
tmp.unlink()
print(f"glyph targets: {len(unicodes)}  ->  {OUT}  ({OUT.stat().st_size / 1024:.0f} KB)")
