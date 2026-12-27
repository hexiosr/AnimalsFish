# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'main.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

# NOTE: 反编译伪影已人工修复（原文把 try/except 缩进打乱、if __name__ 块被掏空）

import sys
from pathlib import Path
from PySide6.QtCore import QTimer
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import QApplication
from qfluentwidgets import Theme, setTheme
from src.config import cfg
from src.gui.dpi_scale import init_scale
from src.gui.liquid_glass import resolve_theme_setting
from src.gui.single_instance import SingleInstance
from src.services.language_service import language_service

if getattr(sys, 'frozen', False):
    resources_path = Path(sys._MEIPASS)
    application_path = Path(sys.executable).parent
else:
    resources_path = Path(__file__).parent
    application_path = Path(__file__).parent

if __name__ == '__main__':
    try:
        cfg.set_base_path(resources_path, application_path)
        single_instance = SingleInstance('AnimalsFish')
        if single_instance.is_running():
            print('[单例检测] 检测到 AnimalsFish 已在运行，阻止双开')
            single_instance.show_running_message()
            sys.exit(0)
        # Windows 任务栏单独使用本程序的图标（不跟随 python.exe）
        if sys.platform == 'win32':
            try:
                import ctypes
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('AnimalsFish.App.1')
            except Exception:
                pass
        app = QApplication(sys.argv)
        icon_path = cfg._get_base_path() / 'resources' / 'favicon.ico'
        if icon_path.exists():
            app.setWindowIcon(QIcon(str(icon_path)))
        init_scale(app)
        if not single_instance.start_server():
            print('警告: 无法启动单例服务')
        theme_name = cfg.get_global_setting('theme', 'Light')
        actual_theme = resolve_theme_setting(theme_name)
        if actual_theme == 'Light':
            setTheme(Theme.LIGHT)
        else:
            setTheme(Theme.DARK)
        saved_lang = 'simplified'
        language_service.set_language(saved_lang)
        ui_font = cfg.get_ui_font()
        app_font = QFont(ui_font, 9)
        app_font.setWeight(QFont.Weight.Normal)
        app.setFont(app_font)
        print(f'界面语言: {saved_lang}')
        print(f'界面字体: {ui_font}')
        font = app.font()
        print(f'当前字体: {font.family()}, 大小: {font.pointSize()}')
        # 启动不再显示“正在加载…”弹窗，直接构建并展示主窗口
        from src.gui.main_window import MainWindow
        w = MainWindow()
        w.show()
        app.processEvents()
        sys.exit(app.exec())
    except Exception as e:
        print(f'CRITICAL ERROR: {e}')
        import traceback
        traceback.print_exc()
        if not getattr(sys, 'frozen', False):
            input('Press Enter to exit...')