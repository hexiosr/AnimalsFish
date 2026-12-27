# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\managers\\signal_manager.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

"""信号管理器：负责 MainWindow 中所有后台服务与界面之间的信号连接。"""
class SignalManager:
    """信号管理器类"""
    def __init__(self, main_window):
        self.window = main_window
    def connect_all(self):
        """连接所有信号"""
        self._connect_worker_signals()
        self._connect_popup_worker_signals()
        self._connect_input_controller_signals()
        self._connect_settings_signals()
        self._connect_home_signals()
        self._connect_hotkey_signals()
    def _connect_worker_signals(self):
        """连接 worker 相关信号"""
        self.window.worker.log_updated.connect(self.window.append_log)
        self.window.worker.status_updated.connect(self.window.update_status)
    def _connect_popup_worker_signals(self):
        """连接 popup worker 相关信号"""
        self.window.popup_worker.log_updated.connect(self.window.append_log)
    def _connect_input_controller_signals(self):
        """连接输入控制器相关信号"""
        self.window.input_controller.toggle_script_signal.connect(self.window.toggle_script)
        self.window.input_controller.debug_screenshot_signal.connect(self.window.take_debug_screenshot)
        self.window.input_controller.preset_hotkey_signal.connect(self.window._on_preset_hotkey_triggered)
    def _connect_settings_signals(self):
        """连接设置界面相关信号"""
        settings = self.window.settings_interface
        settings.hotkey_changed_signal.connect(self.window.input_controller.refresh_main_hotkey)
        settings.debug_hotkey_changed_signal.connect(self.window.input_controller.refresh_debug_hotkey)
        settings.preset_hotkey_modifier_changed_signal.connect(self.window.input_controller.refresh_preset_hotkeys)
        settings.preset_list_changed_signal.connect(self.window.home_interface.banner_widget.refresh_preset_controls)
        banner = self.window.home_interface.banner_widget
        banner.add_preset_requested.connect(settings._on_add_preset)
        banner.rename_preset_requested.connect(settings._on_rename_preset)
        banner.delete_preset_requested.connect(settings._on_delete_preset)
    def _connect_home_signals(self):
        """连接首页相关信号"""
        self.window.home_interface.preset_changed_signal.connect(self.window.on_preset_changed)
    def _connect_hotkey_signals(self):
        """连接快捷键相关信号"""
        self.window.preset_should_change.connect(self.window.worker.update_preset)
        self.window.settings_interface.gamepad_mapping_changed_signal.connect(self.window.input_controller.refresh_gamepad_bindings)
