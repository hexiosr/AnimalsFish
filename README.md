# AnimalsFish

Windows 桌面辅助钓鱼工具（Rust 重写版，Tauri v2 + 静态 Web 前端）。逆向学习，他人产品提供的思路，仅供学习技术交流。

![AnimalsFish 界面预览](docs/screenshot.png)

## 说明

- `main` 分支为 Rust 版本（Tauri v2 + 静态 Web 前端），项目已完全迁移至 Rust。
- 用户配置目录：`%APPDATA%\AnimalsFishRust`
- OCR 模型与 DirectML 运行库已随程序内置，单文件 exe 首次启动会自动释放到配置目录，无需额外联网下载。

## 开发与构建

环境要求：Rust 工具链、Node.js、Visual Studio C++ 生成工具、WebView2。

```powershell
npm install
npm run tauri dev
npm run tauri build -- --no-bundle
```

单文件构建产物位于 `src-tauri/target/release/animalsfish.exe`（可重命名为 `AnimalsFish.exe`），资源已内嵌，双击即可运行，无需安装。