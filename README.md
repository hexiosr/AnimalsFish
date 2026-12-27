# AnimalsFish

Windows 桌面辅助钓鱼工具（Rust 重写版，Tauri v2 + 静态 Web 前端）。逆向学习，他人产品提供的思路，仅供学习技术交流。

![AnimalsFish 界面预览](docs/screenshot.png)

## 说明

- 当前分支 `rust-rewrite` 为 Rust 重写版本，界面与功能对齐原 Python 版。
- 用户配置目录：`%APPDATA%\AnimalsFishRust`
- OCR 模型与 DirectML 运行库已随资源内置，首次启动会自动准备模型，无需额外联网下载。

## 开发与构建

环境要求：Rust 工具链、Node.js、Visual Studio C++ 生成工具、WebView2。

```powershell
npm install
npm run tauri dev
npm run tauri build
```

构建产物位于 `src-tauri/target/release/`：

- 可执行文件：`src-tauri/target/release/animalsfish.exe`
- NSIS 安装包：`src-tauri/target/release/bundle/nsis/AnimalsFish_0.1.0_x64-setup.exe`