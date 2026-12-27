# AnimalsFish

Windows 桌面辅助钓鱼工具（PySide6 + qfluentwidgets），单窗口三栏界面 + 置顶悬浮窗。

![AnimalsFish 界面预览](docs/screenshot.png)

- 版本号：`src/_version.py` → `__version__ = '0.1.0'`
- 用户配置目录：`%APPDATA%\AnimalsFish`（首次启动自动创建，不会读取其它目录）
- 界面：浅色 / 深色 / 跟随系统三套主题，液态玻璃质感控件，微软雅黑 UI 字体，固定窗口 1320×800

## 目录结构
```
main.py                   入口（单实例检测 + 主窗口）
requirements.txt          运行/打包依赖
build.ps1                 一键打包脚本（默认 D:\AnimalsFish-build）
packaging/
  AnimalsFish.spec        PyInstaller 分文件夹（onedir）打包配置
  version_info.txt        exe 版本资源
resources/                图标、鱼图、模板、字体、模型等运行资源
src/
  config.py, configs/     全局配置与显示/游戏/区域常量
  gui/                    主窗口、设置页、悬浮窗、运行日志、液态玻璃皮肤
  gui/components/         顶部控制条、主题分段、数值/键位控件等
  managers/               信号管理
  services/               钓鱼流程、OCR、模板匹配、截图、账号存储等
  inputs.py, workers.py   热键/手柄输入、后台线程
  pokedex.py, vision.py   图鉴与视觉识别
```

## 功能概览
- **预设**：顶部下拉切换、右侧 `+` 新增、垃圾桶删除；快捷键 `Ctrl+1~9` 快速切换；每个预设独立保存钓鱼参数
- **钓鱼参数**：抛竿时间、收线时间/智能松手阈值、放线时间、循环间隔、最大拉竿次数；数值框仅支持 `+` / `−` 加减，禁止手输与滚轮
- **全局配置**：
  - 启动/暂停快捷键：键盘快捷键 + 手柄按键（右侧开关控制手柄支持）
  - 自动加时、视觉防挂机、时间抖动范围
  - 悬浮窗：显示/隐藏置顶状态浮窗 + 重置到屏幕中心
  - 热键配置恢复默认
- **调试**：顶部主题右侧「调试」开关，开启后显示调试快捷键（仅键盘，默认 F10）并启用调试截图
- **运行日志**：右栏实时日志，可一键打开反馈材料文件夹
- **窗口**：标题栏图钉切换置顶；固定尺寸，不可缩放/最大化

## 运行与打包
```powershell
# 源码运行
python main.py

# 打包（需要 PyInstaller 与依赖库目录，见 build.ps1）
.\build.ps1
```
打包产物位于 `dist\AnimalsFish\AnimalsFish.exe`（onedir，需整个文件夹一起分发）。

## 配置说明
配置保存于 `%APPDATA%\AnimalsFish\config.json`，包含预设、全局设置和窗口/悬浮窗状态；旧版本遗留的无用配置键在加载时自动丢弃。