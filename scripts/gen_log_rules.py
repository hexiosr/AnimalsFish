"""生成前端英文日志翻译表 frontend/generated/i18n-log-en.js。

Rust 侧日志由 format! 生成（中文 + 变量），前端无法用整句词表翻译。
这里把 Rust 日志模板逐条登记为「中文模板 -> 英文模板」：
  - 中文模板里的 {} 表示一个变量占位（顺序与英文模板的 $1、$2 … 对应）；
  - 生成时把中文模板转成锚定正则（^...$），英文模板做 $n 替换；
  - 固定文案直接进 fixed 表做整句精确匹配。
新增 Rust 日志时，在下面的表里补一条并重新运行本脚本即可。
用法：python scripts/gen_log_rules.py
"""
import json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "frontend" / "generated" / "i18n-log-en.js"

FIXED = {
    # worker.rs
    "[诊断] 开始抛竿验证，超时时间: 5秒": "[Diag] Cast verification started, timeout 5 s",
    "[诊断] 连续多次未识别到鱼饵数量，继续等待咬钩（最长 60 秒）。": "[Diag] Bait count unreadable several times in a row; still waiting for a bite (up to 60 s).",
    "后台渔获识别失败。": "Background catch recognition failed.",
    "启动预热中...": "Warming up...",
    "启动预热完成！开钓！！！": "Warm-up complete! Let's fish!",
    "启动预热未完全完成：未预热的 OCR 会在首次使用时按需初始化": "Warm-up incomplete: un-warmed OCR will initialize on first use",
    "已将快捷键恢复为默认值。": "Hotkeys reset to defaults.",
    "已抛竿, 进入等待咬钩状态。": "Cast successful, waiting for a bite.",
    "已清除全部日期的钓获记录（图鉴保持不变）": "Cleared catches for all dates (codex unchanged)",
    "已清除图鉴点亮状态与图鉴最大重量（保留每日钓获记录）": "Cleared codex unlocks and max weights (daily catches kept)",
    "已激活游戏窗口": "Game window activated",
    "已自动点击'否'。": "Clicked 'No' automatically.",
    "已自动点击'是'。": "Clicked 'Yes' automatically.",
    "开始下载更新...": "Starting update download...",
    "开始自动化钓鱼...": "Starting automated fishing...",
    "弹窗处理服务已停止。": "Popup service stopped.",
    "弹窗处理服务已启动。": "Popup service started.",
    "截图失败: 无法捕获屏幕": "Screenshot failed: cannot capture the screen",
    "手柄模式：首次收竿前同步鼠标输入。": "Gamepad mode: syncing mouse input before the first reel.",
    "抛竿提示一闪而过，继续确认收线状态。": "Cast prompt flashed by; still checking the reeling state.",
    "抛竿超时, 未找到抛竿提示。": "Cast timed out: cast prompt not found.",
    "抛竿阶段未获取到鱼饵数量，尝试重新获取...": "No bait count read at cast time; retrying...",
    "抛竿验证期间被手动暂停或停止，重置状态。": "Paused or stopped during cast verification; state reset.",
    "抛竿验证超时，将重新尝试。": "Cast verification timed out; retrying.",
    "收线过程中检测到抛竿提示，判定为鱼跑了！": "Cast prompt appeared while reeling — fish got away!",
    "收起渔获, 准备下一轮。": "Catch stored, getting ready for the next round.",
    "放线...": "Releasing line...",
    "更新已下载，正在重启并应用更新...": "Update downloaded; restarting to apply...",
    "未找到游戏窗口，请先打开游戏窗口再启动自动化。": "Game window not found. Open the game before starting automation.",
    "未找到游戏窗口，请先打开游戏窗口后再启动。": "Game window not found. Open the game before starting.",
    "游戏窗口不在前台，未启动钓鱼。": "Game window is not in the foreground; not starting fishing.",
    "未能识别当前钓鱼状态，重新寻找抛竿提示。": "Could not detect the current fishing state; looking for the cast prompt again.",
    "未采集到有效渔获快照，回退到同步识别。": "No valid catch snapshot captured; falling back to synchronous OCR.",
    "检测到'收起'按钮，判定为上鱼成功。": "'Collect' button detected — fish caught.",
    "检测到已抛竿，直接进入等待咬钩状态": "Already cast — waiting for a bite.",
    "检测到已进入等待咬钩界面，停止额外点击": "Waiting-for-bite screen detected; stopping extra clicks",
    "检测到弹窗（加时/AFK），正在处理...": "Popup detected (overtime/AFK), handling...",
    "检测到当前处于渔获弹窗，正在恢复处理...": "Catch popup detected; resuming...",
    "检测到当前已抛竿，恢复等待咬钩状态。": "Already cast — resuming the wait-for-bite state.",
    "检测到抛竿图标，可能未抛竿成功或已超时。重置循环。": "Cast icon detected; cast may have failed or timed out. Resetting cycle.",
    "检测到抛竿提示, 准备抛竿。": "Cast prompt detected, casting.",
    "检测到抛竿提示已恢复，停止额外点击": "Cast prompt is back; stopping extra clicks",
    "检测到收线成功信号，判定为上鱼成功。": "Reel success signal detected — fish caught.",
    "检测到游戏提示：鱼桶满了，无法钓鱼。": "Game says the fish bucket is full — cannot fish.",
    "检测到游戏窗口失去焦点，已暂停；1 分钟内回到游戏将自动继续。": "Game window lost focus; paused. It resumes automatically if you return within 1 minute.",
    "检测到游戏窗口恢复焦点，自动继续运行。": "Game window regained focus; resuming automatically.",
    "检测到游戏窗口最小化，已暂停检测，等待窗口恢复...": "Game window minimized; detection paused until it is restored...",
    "正在寻找抛竿提示...": "Looking for the cast prompt...",
    "正在检测游戏窗口...": "Looking for the game window...",
    "正在生成调试截图...": "Taking debug screenshot...",
    "渔获弹窗已关闭": "Catch popup closed",
    "游戏窗口已恢复，继续检测弹窗。": "Game window restored; checking popups again.",
    "游戏窗口超过 1 分钟未恢复焦点，已取消自动恢复，请手动启动。": "Game window unfocused for over 1 minute; auto-resume cancelled, start manually.",
    "等待咬钩期间检测到抛竿提示，判定鱼线已收回，重新准备下一竿。": "Cast prompt appeared while waiting for a bite — line reeled in, preparing the next cast.",
    "等待咬钩超时，开始收线，等待抛竿提示出现...": "Wait-for-bite timed out; reeling in and waiting for the cast prompt...",
    "等待识别鱼饵数量期间抛竿提示消失，重新寻找抛竿提示。": "Cast prompt disappeared while reading the bait count; looking for the cast prompt again.",
    "收线完成，检测到抛竿提示，准备重新抛竿。": "Line reeled in; cast prompt detected, preparing to cast again.",
    "收线超时，未检测到抛竿提示。": "Reel-in timed out: cast prompt not detected.",
    "等待弹窗清除超时": "Timed out waiting for the popup to clear",
    "等待鱼饵数量减少...": "Waiting for the bait count to drop...",
    "脚本已暂停，状态已重置，已松开鼠标。": "Script paused; state reset and mouse released.",
    "自动化已恢复。": "Automation resumed.",
    "自动化钓鱼已停止。": "Automated fishing stopped.",
    "警告: 无法获取初始鱼饵数量，将监控任意鱼饵变化。": "Warning: no initial bait count; watching for any change.",
    "警告: 渔获弹窗可能未完全关闭，继续下一轮": "Warning: catch popup may not be fully closed; continuing anyway",
    "达到最大拉竿次数，仍未检测到星星。": "Reached the max reel attempts without seeing the success star.",
    "进入收放线循环...": "Entering the reel/release loop...",
    "连续 3 次抛竿未生效，请检查鱼桶是否已满、鱼饵或游戏状态。": "3 casts had no effect; check the fish bucket, bait and game state.",
    "连续丢失张力识别结果（指针或危险区），切换到安全放线。": "Lost tension readings repeatedly (pointer or danger zone); releasing the line safely.",
    "钓鱼配置已保存。": "Fishing settings saved.",
    "错误: 抛竿前无法获取鱼饵数量。": "Error: cannot read the bait count before casting.",
    "鱼饵用完了。": "Out of bait.",
    # core.rs
    "检测到游戏窗口最小化，已暂停检测，等待窗口恢复...": "Game window minimized; detection paused until it is restored...",
    # ocr.rs
    "检测到新纪录！": "New record!",
    "OCR结果不包含关键字，判定为钓鱼失败。": "OCR text has no keywords; treating as no catch.",
    "OCR failed on all cached frames.": "OCR failed on all cached frames.",
    # lib.rs
    "已取消下载更新": "Update download cancelled",
    "已取消选择备份文件": "Backup file selection cancelled",
    "已取消选择导出位置": "Export location selection cancelled",
    "API 未返回最新版本号": "API did not return a latest version",
    "GitHub API 请求失败": "GitHub API request failed",
    "Release 订阅中没有条目": "No entries in the release feed",
    "Release 订阅更新说明不完整": "Release feed notes are incomplete",
    "Release 订阅更新说明为空": "Release feed notes are empty",
    "Release 订阅更新说明格式异常": "Release feed notes have an unexpected format",
    "Release 订阅缺少更新说明": "Release feed has no notes",
    "Release 订阅请求失败": "Release feed request failed",
    "Release 跳转未解析到最新版本号": "Could not resolve the latest version from the release redirect",
    "下载到的更新文件无效": "Downloaded update file is invalid",
    "下载更新失败": "Update download failed",
    "下载更新失败，请检查网络后重试": "Update download failed; check your network and retry",
    "保存品质失败": "Failed to save quality",
    "保存最大重量失败": "Failed to save max weight",
    "当前系统暂不支持文件选择": "File selection is not supported on this system",
    "无效的品质": "Invalid quality",
    "更新下载地址无效": "Invalid update download URL",
    "更新版本号无效": "Invalid version number",
    "请求 Release 页面失败": "Failed to request the release page",
    "请选择 .zip 格式的图鉴备份压缩包": "Please choose a .zip codex backup archive",
    "选择的导出位置不存在": "The chosen export location does not exist",
    "预设不存在": "Preset does not exist",
}

# (中文模板, 英文模板)，中文里的 {} 按顺序对应英文的 $1、$2 …
RULES = [
    # worker.rs
    ("[调试] 疑似过渡帧，忽略（{}）", "[Debug] Likely transition frame, ignored ({})"),
    ("检测到鱼饵数量减少（{}），判定为咬钩。", "Bait count decreased ({}) — bite detected."),
    ("未检测到“鱼桶满了，无法钓鱼”提示，抛竿未生效（第 {}/3 次），将重新尝试。", "No \"bucket full\" prompt seen; cast had no effect (attempt {}/3), retrying."),
    ("鱼饵减少 ({:?} -> {:?} -> {:?}) 但未成功进入收线，判定为鱼跑了。", "Bait decreased ($1 -> $2 -> $3) but reeling never started — fish got away."),
    ("鱼饵减少 ({:?} -> {:?} -> {:?}) 且抛竿图标出现，错过咬钩，鱼跑了！", "Bait decreased ($1 -> $2 -> $3) and the cast icon is back — missed the bite, fish got away!"),
    ("等待咬钩超时（60 秒）。最后已知鱼饵: {}, 初始: {}", "Wait-for-bite timed out (60 s). Last bait: $1, initial: $2"),
    ("[诊断] 抛竿验证超时。检测次数: {checks}, 耗时: {elapsed:.2}秒", "[Diag] Cast verification timed out. Checks: $1, elapsed: $2 s"),
    ("[诊断] 检查“鱼桶满了，无法钓鱼”提示失败: {e}", "[Diag] Failed to check the \"bucket full\" prompt: $1"),
    ("[调试] 初始鱼饵识别疑似截断，已校正基准: {init} -> {recovered}", "[Debug] Initial bait looked truncated; baseline corrected: $1 -> $2"),
    ("[调试] 初始鱼饵识别疑似截断，已重设基准: {initial_bait} -> {recovered}", "[Debug] Initial bait looked truncated; baseline reset: $1 -> $2"),
    ("[调试] 抛竿前鱼饵数量: {bait}", "[Debug] Bait before cast: $1"),
    ("[调试] 检测到鱼饵数量上浮，忽略 ({} -> {})", "[Debug] Bait count went up, ignored ($1 -> $2)"),
    ("{context}已恢复，继续钓鱼。", "{} recovered, continuing to fish."),
    ("警告: 抛竿前无法识别鱼饵数量（连续第 {}/{} 次），跳过鱼饵基准直接抛竿，等待咬钩阶段会自动重试获取基准。", "Warning: bait count unreadable before casting (consecutive attempt {}/{}); casting without a baseline and retrying during wait-for-bite."),
    ("{context}过程中检测到加时/AFK弹窗，等待处理...", "Overtime/AFK popup detected during {}, waiting for it to clear..."),
    ("⚠️ 张力过高，距离危险区 {:.1}°，立即放线。", "⚠️ Tension too high, $1° from the danger zone — releasing line now."),
    ("初始鱼饵数量: {b}", "Initial bait count: {}"),
    ("启动预热：同步渔获 OCR 预热失败: {e}", "Warm-up: catch OCR warm-up failed: {}"),
    ("已保存当前运行日志: {}", "Logs saved: {}"),
    ("已导出图鉴备份: {}", "Codex backup exported: {}"),
    ("已恢复图鉴备份: {path}", "Codex backup restored: {}"),
    ("已新增预设 {}", "Preset added: {}"),
    ("已清除 {date} 的钓获记录（图鉴保持不变）", "Cleared catches on {} (codex unchanged)"),
    ("已获取基准鱼饵数量: {initial_bait}", "Baseline bait count: {}"),
    ("本轮第{catch_index}条: {name}, 重量: {weight}kg, 品质: {}", "Catch #{} this round: {}, weight {}kg, quality {}"),
    ("渔获名称校验失败，已忽略本次识别结果: {e}", "Catch name validation failed; result ignored: {}"),
    ("游戏窗口: {}x{}", "Game window: {}x{}"),
    ("直连下载失败，尝试备用下载线路 {idx}...", "Direct download failed; trying mirror {}..."),
    ("第 {}/{} 次尝试: 收线...", "Attempt {}/{}: reeling..."),
    ("脚本已暂停（{r}），状态已重置，已松开鼠标。", "Script paused ({}); state reset and mouse released."),
    ("调试截图已保存: {p}", "Debug screenshot saved: {}"),
    ("预设 {display} 已删除", "Preset {} deleted"),
    ("预设已重命名为 {}", "Preset renamed to {}"),
    # core.rs
    ("已切换预设为「{label}」。", "Switched to preset \"{}\"."),
    ("已切换预设为「{label}」，脚本已暂停。", "Switched to preset \"{}\"; script paused."),
    ("预设已切换为 '{label}'，脚本已暂停。", "Switched to preset '{}'; script paused."),
    # ocr.rs
    ("鱼名校正: '{}' -> '{}' (score={:.1})", "Name corrected: '{}' -> '{}' (score={})"),
    ("解析结果 -> 鱼名: '{}', 品质: '{}', 重量: {}", "Parsed -> name: '{}', quality: '{}', weight: {}"),
    ("无法从 '{}' 中解析出鱼名。", "Could not parse a fish name from '{}'."),
    ("后台渔获处理异常: {e}", "Background catch processing error: {}"),
    # lib.rs
    ("检查更新失败：{redirect_err}；{api_err}", "Update check failed: {}; {}"),
    ("下载更新失败（已尝试备用线路）：{last_error}", "Update download failed (all mirrors tried): {}"),
    ("打开日志窗口失败：{e}", "Failed to open log window: {}"),
    ("读取备份文件失败：{e}", "Failed to read backup file: {}"),
    ("保存图鉴备份失败：{e}", "Failed to save codex backup: {}"),
    ("写入更新脚本失败：{e}", "Failed to write update script: {}"),
    ("启动更新脚本失败：{e}", "Failed to launch update script: {}"),
    ("无法打开文件选择窗口：{e}", "Failed to open file dialog: {}"),
    ("无法定位当前程序：{e}", "Failed to locate the current executable: {}"),
    ("无法启动下载：{e}", "Failed to start download: {}"),
    ("无法启动更新检查：{e}", "Failed to start update check: {}"),
    ("无法启动 API 请求：{e}", "Failed to start API request: {}"),
    ("无法启动 Release 订阅请求：{e}", "Failed to start release feed request: {}"),
    ("解析 API 返回失败：{e}", "Failed to parse API response: {}"),
    ("等待下载完成失败：{e}", "Failed while waiting for the download: {}"),
]

def zh_to_regex(tpl: str) -> str:
    tpl = re.sub(r"\{[^{}]*\}", "{}", tpl)  # 归一化 {name} / {:?} / {:.1} 等占位符
    parts = tpl.split("{}")
    body = r"(.+?)".join(re.escape(p) for p in parts)
    return "^" + body + "$"

def to_js_tpl(en: str) -> str:
    # 英文模板里用 {} 按顺序表示变量，这里依次换成 $1、$2 …；其余字面 $ 转义为 $$
    out, idx = [], 0
    for part in re.split(r"(\{\})", en):
        if part == "{}":
            idx += 1
            out.append(f"${idx}")
        else:
            out.append(part)
    return re.sub(r"\$(?!\d)", "$$$$", "".join(out))

rules = [[zh_to_regex(zh), to_js_tpl(en)] for zh, en in RULES]
out = (
    "/* 英文日志翻译表（由 scripts/gen_log_rules.py 从 Rust 日志模板生成，请勿手工修改）。\n"
    " * fixed：整句精确匹配；rules：[正则源码, 英文替换模板] 按顺序匹配，$1/$2… 为捕获的变量。 */\n"
    "window.__I18N_LOG_EN__ = {\n"
    "  fixed: " + json.dumps(FIXED, ensure_ascii=False, indent=2).replace("\n", "\n  ") + ",\n"
    "  rules: " + json.dumps(rules, ensure_ascii=False, indent=2).replace("\n", "\n  ") + "\n"
    "};\n"
)
OUT.write_text(out, encoding="utf-8", newline="\n")
print(f"fixed {len(FIXED)}  rules {len(rules)}  -> {OUT.relative_to(ROOT)} ({len(out.encode())} bytes)")
