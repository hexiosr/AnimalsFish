# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\gui\\main_window.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import sys
import os
import ctypes
import threading
from PySide6.QtCore import Qt, QSize, Signal, QTimer
from PySide6.QtGui import QIcon, QPainter, QColor
from PySide6.QtWidgets import QApplication
from qfluentwidgets import FluentIcon, FluentWindow, qconfig, Theme, isDarkTheme
try:
    from qfluentwidgets.window.fluent_window import FluentTitleBarButton
except Exception:
    FluentTitleBarButton = None
try:
    from src._version import __version__
except ImportError:
    __version__ = 'DEV'
from src.gui.home_interface import HomeInterface
from src.gui.settings_interface import SettingsInterface
from src.gui.liquid_glass import apply_liquid_glass, paint_aurora, resolve_theme_setting
from src.gui.shutdown import shutdown_main_window_services
from src.managers.signal_manager import SignalManager

class MainWindow(FluentWindow):
    preset_should_change = Signal(str)
    DEFAULT_WINDOW_SIZE = QSize(1320, 800)
    def nativeEvent(self, event_type, message):
        """\n        Override the native event handler to gracefully handle KeyboardInterrupts\n        that might be raised by underlying libraries (like pynput) interacting\n        with the Qt event loop.\n        """
        try:
            return super().nativeEvent(event_type, message)
        except KeyboardInterrupt:
            print('DEBUG: Caught and ignored KeyboardInterrupt in nativeEvent.')
            return (True, 0)
    def __init__(self):
        super().__init__()
        print('Initializing MainWindow UI...')
        self._closing = False
        self._backend_ready = False
        self._setup_window_chrome()
        self.setWindowTitle('AnimalsFish')
        from src.config import cfg
        icon_path = cfg._get_base_path() / 'resources' / 'favicon.ico'
        icon = QIcon(str(icon_path)) if icon_path.exists() else FluentIcon.GAME.icon()
        self.setWindowIcon(icon)
        app = QApplication.instance()
        if app is not None:
            app.setWindowIcon(icon)
        # 标题栏只显示文字标题，不显示左侧小图标（窗口/任务栏图标仍保留）
        title_bar = getattr(self, 'titleBar', None)
        if title_bar is not None:
            icon_label = getattr(title_bar, 'iconLabel', None)
            if icon_label is not None:
                icon_label.hide()
            # 标题文字与主内容区左边缘对齐（22px），不再保留原来的左侧缩进
            try:
                title_bar.hBoxLayout.setContentsMargins(22, 0, 22, 0)
                title_bar.hBoxLayout.setSpacing(0)
            except Exception:
                pass
        self.setFixedSize(self.DEFAULT_WINDOW_SIZE)
        try:
            self.setResizeEnabled(False)
        except Exception:
            pass
        screen = QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            self.move((geo.width() - self.width()) // 2 + geo.x(), (geo.height() - self.height()) // 2 + geo.y())
        print('Instantiating interfaces...')
        self.home_interface = HomeInterface(self)
        self.settings_interface = SettingsInterface(self)
        self.home_interface.attach_settings_groups(
            [self.settings_interface.fishingGroup, self.settings_interface.saveResetButtonWidget],
            [self.settings_interface.globalGroup],
            old_layout=self.settings_interface.vBoxLayout,
        )
        self.home_interface.banner_widget.theme_changed.connect(self._on_theme_changed)
        self.home_interface.banner_widget.debug_hotkey_toggled.connect(self.settings_interface.set_debug_hotkey_enabled)
        self.settings_interface.attach_debug_hotkey_to(self.home_interface.banner_widget)
        self.settings_interface.attach_preset_hotkey_to(self.home_interface.banner_widget)
        # 设置容器只负责承载卡片，已搬到主页后必须隐藏，避免残留控件覆盖标题栏
        self.settings_interface.hide()
        print('Setting up home layout...')
        # 不再使用左侧导航栏：隐藏侧栏、返回按钮与折叠入口
        self.navigationInterface.panel.setReturnButtonVisible(False)
        self.navigationInterface.panel.setCollapsible(False)
        self.navigationInterface.panel.setMenuButtonVisible(False)
        self.navigationInterface.hide()
        self.stackedWidget.addWidget(self.home_interface)
        self.stackedWidget.setCurrentWidget(self.home_interface)
        self._theme_listeners = []
        self._theme_class_listeners = []
        self._language_listeners = []
        self._language_class_listeners = []
        self._register_theme_listeners()
        self._register_language_listeners()
        self._cleanup_legacy_hidden_info_settings()
        self._connect_system_theme_listener()
        self._pending_theme_name = None
        self._theme_apply_timer = QTimer(self)
        self._theme_apply_timer.setSingleShot(True)
        self._theme_apply_timer.timeout.connect(self._apply_pending_theme)
        apply_liquid_glass(self)
        # 窗口先显示，再在首个事件循环初始化耗时后台服务（cv2/识别模型/热键监听等），
        # 缩短启动到可见的时间，也不再弹“加载中”窗口。
        QTimer.singleShot(30, self._init_backend)

    def _init_backend(self):
        """延迟初始化后台服务；在窗口首次绘制后执行，避免阻塞首屏显示。"""
        if getattr(self, '_backend_ready', False) or getattr(self, '_closing', False):
            return
        print('Instantiating worker and input controller...')
        from src.workers import FishingWorker, PopupWorker
        from src.inputs import InputController
        self.worker = FishingWorker()
        self.popup_worker = PopupWorker()
        self.input_controller = InputController()
        self.home_interface.attach_worker(self.worker)
        self.signal_manager = SignalManager(self)
        self.signal_manager.connect_all()
        self.worker.start()
        self.popup_worker.start()
        self.input_controller.start_listening()
        self._backend_ready = True

    def resizeEvent(self, e):
        super().resizeEvent(e)
        # FluentWindow 默认把标题栏右移 46px；本项目隐藏了左侧导航栏，让标题栏占满窗口，标题与内容区左边缘对齐
        tb = getattr(self, 'titleBar', None)
        if tb is not None:
            try:
                tb.move(0, 0)
                tb.resize(self.width(), tb.height())
            except Exception:
                pass

    def _setup_window_chrome(self):
        """固定窗口尺寸，隐藏最大化按钮，并在标题栏添加置顶按钮。"""
        from src.config import cfg
        try:
            self.titleBar.setDoubleClickEnabled(False)
            self.titleBar.maxBtn.hide()
            # FluentTitleBar 与基类各自连接了一次 windowTitleChanged -> setTitle，
            # 去重后避免每次设置标题都重复 adjustSize，启动更省时
            try:
                self.windowTitleChanged.disconnect()
            except Exception:
                pass
            self.windowTitleChanged.connect(self.titleBar.setTitle)
        except Exception:
            pass
        self._always_on_top = bool(cfg.get_global_setting('always_on_top', False))
        self._pin_state_restored = False
        self._pin_button = None
        if FluentTitleBarButton is None:
            return
        try:
            btn = FluentTitleBarButton(FluentIcon.PIN, self.titleBar)
            btn.setFixedSize(40, 32)
            btn.setCursor(Qt.CursorShape.ArrowCursor)
            btn.clicked.connect(self._toggle_always_on_top)
            self.titleBar.buttonLayout.insertWidget(0, btn)
            self._pin_button = btn
            self._refresh_pin_button()
        except Exception as e:
            print(f'[Window] 创建置顶按钮失败: {e}')
            self._pin_button = None

    def _refresh_pin_button(self):
        btn = getattr(self, '_pin_button', None)
        if btn is None:
            return
        pinned = bool(getattr(self, '_always_on_top', False))
        try:
            dark = isDarkTheme()
            if pinned:
                color = QColor(96, 165, 250) if dark else QColor(37, 99, 235)
                btn.setToolTip('取消窗口置顶')
            else:
                color = QColor(255, 255, 255) if dark else QColor(17, 24, 39)
                btn.setToolTip('窗口置顶')
            btn.setIcon(FluentIcon.PIN.icon(color=color))
            btn.update()
        except Exception:
            pass

    def _apply_always_on_top(self, pinned: bool):
        self._always_on_top = bool(pinned)
        try:
            user32 = ctypes.windll.user32
            user32.SetWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
            user32.SetWindowPos.restype = ctypes.c_bool
            hwnd = int(self.winId())
            insert_after = -1 if pinned else -2  # HWND_TOPMOST / HWND_NOTOPMOST
            flags = 0x0001 | 0x0002 | 0x0010  # SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE
            user32.SetWindowPos(ctypes.c_void_p(hwnd), ctypes.c_void_p(insert_after), 0, 0, 0, 0, flags)
        except Exception as e:
            print(f'[Window] 设置窗口置顶失败: {e}')
        self._refresh_pin_button()

    def _toggle_always_on_top(self, *_):
        from src.config import cfg
        pinned = not bool(getattr(self, '_always_on_top', False))
        self._apply_always_on_top(pinned)
        cfg.set_global_setting('always_on_top', pinned)
        cfg.save()

    def showEvent(self, event):
        super().showEvent(event)
        if not getattr(self, '_pin_state_restored', False):
            self._pin_state_restored = True
            self._refresh_pin_button()
            if bool(getattr(self, '_always_on_top', False)):
                QTimer.singleShot(0, lambda: self._apply_always_on_top(True))

    def paintEvent(self, event):
        """液态玻璃极光背景：整窗渐变 + 柔和色团，玻璃卡片透出底图。"""
        painter = QPainter(self)
        paint_aurora(painter, self.rect())
        painter.end()
    def _cleanup_legacy_hidden_info_settings(self):
        from src.config import cfg
        removed = False
        missing = object()
        for key in ['external_ip', 'external_ip_updated_at']:
            if cfg.pop_global_setting(key, missing) is not missing:
                removed = True
        if removed:
            cfg.save()
    def _on_language_changed(self):
        self._notify_language_listeners()
        self.update()
    def _get_current_theme_name(self) -> str:
        """当前实际生效的明暗（用于内部判断），System 会被解析为 Light/Dark。"""
        theme_value = qconfig.theme.value
        if hasattr(theme_value, 'name'):
            return 'Dark' if str(theme_value.name).upper() == 'DARK' else 'Light'
        else:
            return 'Dark' if str(theme_value).lower() == 'dark' else 'Light'
    def _get_theme_setting(self) -> str:
        """配置项里的主题选择：System / Light / Dark。"""
        from src.config import cfg
        value = cfg.get_global_setting('theme', 'Light')
        return value if value in ('System', 'Light', 'Dark') else 'Light'
    def _update_theme_toggle_button(self):
        self.home_interface.banner_widget.set_theme(self._get_theme_setting())
    def _connect_system_theme_listener(self):
        """选择「跟随系统」时，系统明暗切换后实时跟着刷新界面。"""
        try:
            hints = QApplication.styleHints()
            signal = getattr(hints, 'colorSchemeChanged', None)
            if signal is not None:
                signal.connect(self._on_system_color_scheme_changed)
        except Exception:
            pass
    def _set_theme_fast(self, actual: str):
        """切换 qfluent 主题状态，只刷新少量仍依赖 qfluent 样式表的可见控件。

        避免 qfluentwidgets.setTheme 对全部已注册控件（含自绘玻璃控件）重复 setStyleSheet 造成卡顿。
        """
        from qfluentwidgets.common.config import qconfig
        from qfluentwidgets.common.style_sheet import styleSheetManager, getStyleSheet
        from qfluentwidgets import ComboBox, SpinBox, DoubleSpinBox, PushButton, ToolButton, CheckBox, SettingCard, SettingCardGroup, PivotItem, TextEdit
        from qfluentwidgets.components.widgets.switch_button import Indicator
        qconfig.set(qconfig.themeMode, Theme.LIGHT if actual == 'Light' else Theme.DARK, save=False)
        skip_types = (ComboBox, SpinBox, DoubleSpinBox, PushButton, ToolButton, CheckBox, SettingCard, SettingCardGroup, Indicator, TextEdit, PivotItem)
        for widget, source in list(styleSheetManager.items()):
            try:
                if not widget.isVisible() or isinstance(widget, skip_types):
                    continue
                widget.setStyleSheet(getStyleSheet(source, qconfig.theme))
            except RuntimeError:
                styleSheetManager.deregister(widget)
        qconfig.themeChangedFinished.emit()

    def _on_system_color_scheme_changed(self, *_args):
        if self._get_theme_setting() != 'System':
            return
        actual = resolve_theme_setting('System')
        self._set_theme_fast(actual)
        self._notify_theme_listeners()
        apply_liquid_glass(self, relayout=False)
        self._refresh_pin_button()
        self.update()
    def toggle_theme_mode(self):
        actual = resolve_theme_setting(self._get_theme_setting())
        next_theme = 'Dark' if actual == 'Light' else 'Light'
        self._on_theme_changed(next_theme)
    def _on_theme_changed(self, theme: str):
        from src.config import cfg
        if theme not in ('System', 'Light', 'Dark'):
            theme = 'Light'
        if cfg.get_global_setting('theme', 'Light') != theme:
            cfg.set_global_setting('theme', theme)
            cfg.save()
        self._pending_theme_name = theme
        self._update_theme_toggle_button()
        # 等液态透镜切换动画播放完再统一应用主题，避免动画中途执行重样式刷新导致卡顿
        if getattr(self, '_theme_apply_timer', None) is None:
            self._apply_pending_theme()
        else:
            self._theme_apply_timer.start(340)

    def _apply_pending_theme(self):
        theme = getattr(self, '_pending_theme_name', None) or self._get_theme_setting()
        self._pending_theme_name = None
        actual = resolve_theme_setting(theme)
        if getattr(self, '_theme_apply_timer', None) is not None:
            self._theme_apply_timer.stop()
        if self._get_current_theme_name() == actual:
            # 实际明暗未变化（如亮色下切到跟随系统且系统为亮色），无需重刷样式
            return
        if actual == 'Light':
            self._set_theme_fast('Light')
        else:
            self._set_theme_fast('Dark')
        self._notify_theme_listeners()
        apply_liquid_glass(self, relayout=False)
        self._refresh_pin_button()
        self.update()
    def register_theme_listener(self, callback):
        """注册主题刷新回调"""
        if callback not in self._theme_listeners:
            self._theme_listeners.append(callback)
    def register_theme_class(self, cls, method_name='refresh_theme', top_level=True):
        """注册需要主题刷新的弹窗类\n\n        Args:\n            cls: 组件/弹窗类\n            method_name: 刷新方法名，默认 refresh_theme\n            top_level: True 表示遍历顶层窗口，False 表示使用 findChildren\n        """
        self._theme_class_listeners.append((cls, method_name, top_level))
    def register_language_listener(self, callback):
        """注册语言刷新回调"""
        if callback not in self._language_listeners:
            self._language_listeners.append(callback)
    def register_language_class(self, cls, method_name='refresh_language', top_level=True):
        """注册需要语言刷新的组件或弹窗"""
        self._language_class_listeners.append((cls, method_name, top_level))
    def _register_theme_listeners(self):
        """集中注册所有界面和弹窗的主题监听器"""
        self.register_theme_listener(self.home_interface.refresh_theme)
        self.register_theme_listener(self.settings_interface.refresh_theme)
        from src.gui.single_instance import TransparentDialog as SITransparentDialog
        self.register_theme_class(SITransparentDialog)
    def _register_language_listeners(self):
        """集中注册界面和弹窗的语言刷新监听器"""
        self.register_language_listener(self.home_interface.refresh_language)
        self.register_language_listener(self.settings_interface.refresh_language)
        from src.gui.settings_interface import PresetNameDialog
        self.register_language_class(PresetNameDialog)
    def _notify_theme_listeners(self):
        """通知所有注册的监听器刷新主题"""
        for callback in self._theme_listeners:
            try:
                callback()
            except Exception as e:
                print(f'[Theme] 主题刷新回调失败: {e}')
                pass
        for cls, method_name, top_level in self._theme_class_listeners:
            try:
                widgets = QApplication.topLevelWidgets() if top_level else self.findChildren(cls)
                for widget in widgets:
                    if isinstance(widget, cls):
                        method = getattr(widget, method_name, None)
                        if method:
                            method()
            except Exception as e:
                print(f'[Theme] 弹窗主题刷新失败 ({cls.__name__}): {e}')
    def _notify_language_listeners(self):
        """通知所有注册的监听器刷新语言"""
        for callback in self._language_listeners:
            try:
                callback()
            except Exception as e:
                print(f'[Language] 语言刷新回调失败: {e}')
                pass
        for cls, method_name, top_level in self._language_class_listeners:
            try:
                widgets = QApplication.topLevelWidgets() if top_level else self.findChildren(cls)
                for widget in widgets:
                    if isinstance(widget, cls):
                        method = getattr(widget, method_name, None)
                        if method:
                            method()
            except Exception as e:
                print(f'[Language] 弹窗语言刷新失败 ({cls.__name__}): {e}')
    def append_log(self, message):
        """在日志窗口追加日志"""
        self.home_interface.update_log(message)
    def update_status(self, status):
        """更新状态标签"""
        self.home_interface.update_status(status)
    def toggle_script(self):
        """切换脚本的运行/暂停状态"""
        if self.worker.paused:
            self.worker.resume()
        else:
            self.worker.pause()
    def take_debug_screenshot(self):
        """Taking debug screenshot and opening it"""
        from src.config import cfg
        if not cfg.get_global_setting('enable_debug_hotkey', False):
            return
        print('Taking debug screenshot via hotkey...')
        try:
            from src.debug_overlay import generate_debug_screenshot
            filepath = generate_debug_screenshot(show_image=True)
            self.append_log(f'调试截图已保存: {filepath}')
            self.update_status('调试截图已生成')
        except Exception as e:
            print(f'Failed to take debug screenshot: {e}')
            self.append_log(f'截图失败: {e}')
            return
    def on_preset_changed(self, preset_name: str):
        """\n        当UI中的预设改变时，通过信号安全地通知工作线程。\n        """
        self._apply_preset_change(preset_name, source='UI')
    def _apply_preset_change(self, preset_name: str, source: str):
        from src.config import cfg
        display_label = cfg.get_preset_display_label(preset_name)
        if hasattr(self, 'settings_interface'):
            self.settings_interface.set_current_preset(preset_name)
        self.append_log(f'{source}请求更改预设为: {display_label}')
        self.preset_should_change.emit(preset_name)
        if not self.worker.paused:
            self.worker.pause()
        self.update_status(f'预设已切换为 \'{display_label}\'，脚本已暂停。')
        self.append_log('请检查配置，然后按快捷键继续。')
    def _on_preset_hotkey_triggered(self, preset_name: str):
        from src.config import cfg
        if preset_name not in cfg.presets:
            return
        else:
            self.home_interface.banner_widget.set_current_preset(preset_name)
            if cfg.current_preset_name == preset_name:
                self.settings_interface.set_current_preset(preset_name)
                return
            else:
                cfg.load_preset(preset_name)
                cfg.save()
                self._apply_preset_change(preset_name, source='快捷键')
    def _wait_for_thread_shutdown(self, thread, thread_name: str, timeout_ms: int=5000):
        if thread.wait(timeout_ms):
            return True
        else:
            message = f'{thread_name}未能在 {timeout_ms / 1000:.1f} 秒内停止，尝试强制结束。'
            print(message)
            self.append_log(message)
            request_interruption = getattr(thread, 'requestInterruption', None)
            if callable(request_interruption):
                try:
                    request_interruption()
                except Exception:
                    pass
            quit_thread = getattr(thread, 'quit', None)
            if callable(quit_thread):
                try:
                    quit_thread()
                except Exception:
                    pass
            if thread.wait(2000):
                self.append_log(f'{thread_name}已在额外等待后停止。')
                return True
            else:
                terminate_thread = getattr(thread, 'terminate', None)
                if callable(terminate_thread) and thread.isRunning():
                    try:
                        terminate_thread()
                    except Exception:
                        pass
                    if thread.wait(1000):
                        self.append_log(f'{thread_name}已强制停止。')
                        return True
                message = f'{thread_name}强制结束失败，已取消关闭。'
                print(message)
                self.append_log(message)
                self.update_status('关闭已取消：后台线程仍在运行')
                return False
    @staticmethod
    def _terminate_thread_immediately(thread):
        if thread is None or not thread.isRunning():
            return None
        else:
            request_interruption = getattr(thread, 'requestInterruption', None)
            if callable(request_interruption):
                try:
                    request_interruption()
                except Exception:
                    pass
            quit_thread = getattr(thread, 'quit', None)
            if callable(quit_thread):
                try:
                    quit_thread()
                except Exception:
                    pass
            terminate_thread = getattr(thread, 'terminate', None)
            if callable(terminate_thread):
                try:
                    terminate_thread()
                except Exception:
                    return
    @staticmethod
    def _schedule_force_process_exit(delay_seconds: float=0.25):
        timer = threading.Timer(delay_seconds, os._exit, args=(0,))
        timer.daemon = True
        timer.start()
    def closeEvent(self, event):
        """关闭窗口事件。"""
        print('Closing application immediately...')
        self._closing = True
        shutdown_main_window_services(self, immediate=True)
        worker = getattr(self, 'worker', None)
        if worker is not None:
            worker.stop('应用正在关闭', wait_for_async=False)
        popup_worker = getattr(self, 'popup_worker', None)
        if popup_worker is not None:
            popup_worker.stop()
        log_widget = getattr(getattr(self, 'home_interface', None), 'log_widget', None)
        save_latest_log_snapshot = getattr(log_widget, 'save_latest_log_snapshot', None)
        if callable(save_latest_log_snapshot):
            save_latest_log_snapshot()
        self._terminate_thread_immediately(worker)
        self._terminate_thread_immediately(popup_worker)
        app = QApplication.instance()
        if app is not None:
            QTimer.singleShot(0, app.quit)
        self._schedule_force_process_exit()
        print('Close requested. Force-exit fallback armed.')
        event.accept()
if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())