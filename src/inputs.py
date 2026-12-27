# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\inputs.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import ctypes
import time
import random
from pynput import keyboard, mouse
from PySide6.QtCore import QObject, Signal, QTimer
from src.config import cfg
MOUSEEVENTF_LEFTDOWN = 2
MOUSEEVENTF_LEFTUP = 4
MOUSEEVENTF_WHEEL = 2048
WHEEL_DELTA = 120
class InputActions:
    """轻量输入执行器，仅负责发送按键/鼠标操作，不启动任何监听。"""
    KEYEVENTF_KEYUP = 2
    _COMBINATION_VK_MAP = {'CTRL': 17, 'CONTROL': 17, 'ALT': 18, 'SHIFT': 16, 'WIN': 91, 'CMD': 91, 'SPACE': 32, 'ENTER': 13, 'RETURN': 13, 'ESC': 27, 'ESCAPE': 27, 'TAB': 9, 'BACKSPACE': 8, 'DELETE': 46, 'INSERT': 45, 'HOME': 36, 'END': 35, 'PGUP': 33, 'PAGEUP': 33, 'PGDN': 34, 'PAGEDOWN': 34, 'UP': 38, 'DOWN': 40, 'LEFT': 37, 'RIGHT': 39}
    def __init__(self):
        self.is_mouse_down = False
    def add_jitter(self, base_time):
        jitter_range = cfg.get_global_setting('jitter_range', 0)
        if jitter_range <= 0:
            return base_time
        else:
            multiplier = random.uniform(1 - jitter_range / 100, 1 + jitter_range / 100)
            jittered_time = round(base_time * multiplier, 3)
            return max(0.01, jittered_time)
    @staticmethod
    def jitter_click(x, y):
        ctypes.windll.user32.SetCursorPos(x, y)
        ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        time.sleep(random.uniform(0.05, 0.12))
        ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
    def click(self, x, y):
        self.jitter_click(x, y)
    @staticmethod
    def press_key(key_name):
        """使用虚拟键码模拟按下和释放按键。"""
        key_name = key_name.upper()
        vk_map = {'F1': (112, 59), 'F2': (113, 60), 'F3': (114, 61), 'F4': (115, 62), 'F12': (123, 88), 'E': (69, 18), 'R': (82, 19), 'SPACE': (32, 57), 'ESC': (27, 1)}
        key_info = vk_map.get(key_name)
        if key_info:
            vk, scan = key_info
            ctypes.windll.user32.keybd_event(vk, scan, 0, 0)
            time.sleep(random.uniform(0.05, 0.1))
            ctypes.windll.user32.keybd_event(vk, scan, 2, 0)
        else:
            print(f'Unknown key for simulation: {key_name}')
    @classmethod
    def _resolve_combination_vk(cls, key_name):
        token = str(key_name or '').strip().upper()
        if not token:
            return
        else:
            if token in cls._COMBINATION_VK_MAP:
                return cls._COMBINATION_VK_MAP[token]
            else:
                if token.startswith('F') and token[1:].isdigit():
                    try:
                        function_index = int(token[1:])
                    except ValueError:
                        function_index = 0
                    if 1 <= function_index <= 24:
                        return 111 + function_index
                if len(token) == 1 and token.isalnum():
                    return ord(token)
                else:
                    if len(token) == 1:
                        vk_code = ctypes.windll.user32.VkKeyScanW(ord(token))
                        if vk_code != (-1):
                            return vk_code & 255
                    return None
    @classmethod
    def send_combination_keys(cls, hotkey_string):
        tokens = [part.strip() for part in str(hotkey_string or '').split('+') if part.strip()]
        if not tokens:
            return False
        pressed_keys = []
        for token in tokens:
            vk_code = cls._resolve_combination_vk(token)
            if vk_code is None:
                print(f'Unknown hotkey token for simulation: {token}')
                for vk_code, scan_code in reversed(pressed_keys):
                    ctypes.windll.user32.keybd_event(vk_code, scan_code, cls.KEYEVENTF_KEYUP, 0)
                    time.sleep(0.02)
                return False
            scan_code = ctypes.windll.user32.MapVirtualKeyW(vk_code, 0)
            ctypes.windll.user32.keybd_event(vk_code, scan_code, 0, 0)
            pressed_keys.append((vk_code, scan_code))
            time.sleep(0.02)
        time.sleep(0.08)
        for vk_code, scan_code in reversed(pressed_keys):
            ctypes.windll.user32.keybd_event(vk_code, scan_code, cls.KEYEVENTF_KEYUP, 0)
            time.sleep(0.02)
        return True
    @staticmethod
    def double_click(x, y):
        ctypes.windll.user32.SetCursorPos(x, y)
        ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        time.sleep(random.uniform(0.05, 0.08))
        ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
        time.sleep(random.uniform(0.05, 0.08))
        ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        time.sleep(random.uniform(0.05, 0.08))
        ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
    def press_mouse_button(self):
        ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        self.is_mouse_down = True
    def release_mouse_button(self):
        ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
        self.is_mouse_down = False
    def hold_mouse(self, duration, sleep_fn=time.sleep):
        actual_duration = self.add_jitter(duration)
        self.press_mouse_button()
        try:
            sleep_fn(actual_duration)
        finally:
            self.release_mouse_button()
    def hold_mouse_at(self, x, y, duration, sleep_fn=time.sleep):
        ctypes.windll.user32.SetCursorPos(x, y)
        self.hold_mouse(duration, sleep_fn)
    def left_click(self):
        ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        self.is_mouse_down = True
        time.sleep(0.1)
        ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
        self.is_mouse_down = False
    def ensure_mouse_up(self):
        if self.is_mouse_down:
            ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
            self.is_mouse_down = False
    @staticmethod
    def hold_key(key_name):
        key_name = key_name.upper()
        vk_map = {'C': 67, 'ESC': 27}
        vk = vk_map.get(key_name)
        if vk:
            ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
    @staticmethod
    def release_key(key_name):
        key_name = key_name.upper()
        vk_map = {'C': 67, 'ESC': 27}
        vk = vk_map.get(key_name)
        if vk:
            ctypes.windll.user32.keybd_event(vk, 0, 2, 0)
    @staticmethod
    def scroll_wheel(clicks):
        for _ in range(abs(clicks)):
            delta = WHEEL_DELTA if clicks > 0 else -WHEEL_DELTA
            ctypes.windll.user32.mouse_event(MOUSEEVENTF_WHEEL, 0, 0, delta, 0)
            time.sleep(0.1)
class InputController(QObject, InputActions):
    toggle_script_signal = Signal()
    debug_screenshot_signal = Signal()
    preset_hotkey_signal = Signal(str)
    def __init__(self):
        QObject.__init__(self)
        InputActions.__init__(self)
        self.running = False
        self.keyboard_listener = None
        self._hotkey_handler = None
        self._debug_hotkey_handler = None
        self._preset_hotkey_handlers = {}
        self._preset_hotkey_modifier = cfg.get_global_setting('preset_hotkey_modifier', 'Ctrl')
        self._update_hotkey_handler()
        self._update_debug_hotkey_handler()
        self._update_preset_hotkey_handlers()
        self._gamepad_controller = None
        self._gamepad_hold_timers = {}
        self._active_gamepad_buttons = set()
        self._init_gamepad()
    def _parse_hotkey_string(self, hotkey_string):
        """辅助函数，将热键字符串解析为 pynput 格式。"""
        raw = hotkey_string.lower()
        parts = raw.split('+')
        formatted_parts = []
        special_keys = {'pgup', 'f4', 'up', 'shift', 'f3', 'f7', 'cmd', 'down', 'space', 'backspace', 'f5', 'alt', 'f9', 'f8', 'esc', 'tab', 'end', 'win', 'delete', 'f6', 'pgdn', 'insert', 'f11', 'f10', 'home', 'ctrl', 'f12', 'right', 'left', 'enter', 'f2', 'f1'}
        mouse_buttons = {'mouse1': 'Button.left', 'mouse2': 'Button.right', 'mouse3': 'Button.middle', 'mouse4': 'Button.x1', 'mouse5': 'Button.x2', 'x1': 'Button.x1', 'x2': 'Button.x2', '侧键1': 'Button.x1', '侧键2': 'Button.x2'}
        for p in parts:
            p = p.strip()
            if p in special_keys:
                formatted_parts.append(f'<{p}>')
            else:
                if p in mouse_buttons:
                    formatted_parts.append(mouse_buttons[p])
                else:
                    formatted_parts.append(p)
        return '+'.join(formatted_parts)
    def _create_hotkey_handler(self, config_key, default_value, callback, hotkey_str_attr=None):
        """\n        从配置解析热键字符串并创建 pynput HotKey 处理器。\n\n        Args:\n            config_key: 配置文件中的热键键名。\n            default_value: 热键默认值。\n            callback: 热键触发时调用的回调函数。\n            hotkey_str_attr: 可选，用于存储当前热键字符串的实例属性名。\n\n        Returns:\n            keyboard.HotKey 实例，或 None（鼠标按钮 / 解析失败）。\n        """
        hotkey_str = cfg.get_global_setting(config_key, default_value)
        if hotkey_str_attr:
            setattr(self, hotkey_str_attr, hotkey_str)
        if hotkey_str in ['Mouse1', 'Mouse2', 'Mouse3', 'Mouse4', 'Mouse5']:
            return
        else:
            try:
                formatted_hotkey = self._parse_hotkey_string(hotkey_str)
                return keyboard.HotKey(keyboard.HotKey.parse(formatted_hotkey), callback)
            except Exception as e:
                print(f'Error parsing hotkey \'{hotkey_str}\': {e}')
                return
    def _update_hotkey_handler(self):
        """更新主热键处理器。"""
        self._hotkey_handler = self._create_hotkey_handler('hotkey', 'F2', self.toggle_script_signal.emit, '_main_hotkey_str')
    def _emit_debug_hotkey(self):
        if cfg.get_global_setting('enable_debug_hotkey', False):
            self.debug_screenshot_signal.emit()
    def _update_debug_hotkey_handler(self):
        """更新调试热键处理器。"""
        self._debug_hotkey_handler = self._create_hotkey_handler('debug_hotkey', 'F10', self._emit_debug_hotkey, '_debug_hotkey_str')
    def refresh_hotkey(self, hotkey_type):
        """刷新指定类型的热键处理器：main / debug / preset。"""
        update_methods = {'main': self._update_hotkey_handler, 'debug': self._update_debug_hotkey_handler, 'preset': self._update_preset_hotkey_handlers}
        updater = update_methods.get(hotkey_type)
        if updater is not None:
            updater()
        else:
            print(f'Unknown hotkey type: {hotkey_type}')
    def refresh_main_hotkey(self):
        """刷新主热键（兼容接口）。"""
        self.refresh_hotkey('main')
    def refresh_debug_hotkey(self):
        """刷新调试热键（兼容接口）。"""
        self.refresh_hotkey('debug')
    def _normalize_preset_hotkey_modifier(self, modifier):
        modifier = str(modifier or 'Ctrl').strip().title()
        return modifier if modifier in {'Ctrl', 'Shift', 'Alt'} else 'Ctrl'
    def _update_preset_hotkey_handlers(self):
        self._preset_hotkey_modifier = self._normalize_preset_hotkey_modifier(cfg.get_global_setting('preset_hotkey_modifier', 'Ctrl'))
        self._preset_hotkey_handlers = {}
        for index in range(1, 10):
            preset_name = str(index)
            try:
                formatted_hotkey = self._parse_hotkey_string(f'{self._preset_hotkey_modifier}+{preset_name}')
                self._preset_hotkey_handlers[preset_name] = keyboard.HotKey(keyboard.HotKey.parse(formatted_hotkey), lambda slot=preset_name: self.preset_hotkey_signal.emit(slot))
            except Exception as e:
                print(f'Error parsing preset hotkey \'{self._preset_hotkey_modifier}+{preset_name}\': {e}')
    def refresh_preset_hotkeys(self):
        self._update_preset_hotkey_handlers()
    def _init_gamepad(self):
        """\n        如果启用，初始化手柄控制器。\n        """
        if not cfg.get_global_setting('enable_gamepad', False):
            return
        try:
            from src.gamepad_controller import gamepad_controller
        except ImportError as e:
            print(f'Gamepad controller module not found: {e}')
            self._gamepad_controller = None
            return None
        self._gamepad_controller = gamepad_controller
        try:
            try:
                self._gamepad_controller.gamepad_button_state_changed.disconnect(self._on_gamepad_button_state_changed)
            except Exception:
                pass
            self._gamepad_controller.gamepad_button_state_changed.connect(self._on_gamepad_button_state_changed)
            if self.running:
                self._gamepad_controller.start_listening()
        except Exception as e:
            print(f'Failed to initialize gamepad controller: {e}')
            self._gamepad_controller = None
            return None
    def _reinit_gamepad(self):
        """\n        重新初始化手柄控制器（当手柄设置更改时调用）。\n        """
        if self._gamepad_controller:
            self._gamepad_controller.stop_listening()
            try:
                self._gamepad_controller.gamepad_button_state_changed.disconnect(self._on_gamepad_button_state_changed)
            except Exception:
                pass
            self._gamepad_controller = None
        self._clear_gamepad_hold_state()
        self._init_gamepad()
    def refresh_gamepad_bindings(self):
        self._reinit_gamepad()
    def _on_gamepad_button(self, button_name):
        """\n        处理手柄按钮按下事件。\n        """
        if not cfg.get_global_setting('enable_gamepad', False):
            return
        mappings = cfg.normalize_gamepad_mappings(cfg.get_global_setting('gamepad_mappings', {}))
        for action_name, mapping in mappings.items():
            if mapping.get('button') == button_name and mapping.get('mode') == 'press':
                    self._emit_gamepad_action(action_name)
    def _emit_gamepad_action(self, action_name):
        if not cfg.get_global_setting('enable_gamepad', False):
            return
        if action_name == 'toggle':
            self.toggle_script_signal.emit()
    def _cancel_gamepad_hold(self, action_name):
        timer = self._gamepad_hold_timers.pop(action_name, None)
        if timer:
            timer.stop()
            timer.deleteLater()
    def _clear_gamepad_hold_state(self):
        for action_name in list(self._gamepad_hold_timers):
            self._cancel_gamepad_hold(action_name)
        self._active_gamepad_buttons.clear()
    def _on_gamepad_hold_timeout(self, action_name, button_name):
        mapping = cfg.get_gamepad_mapping(action_name)
        if mapping.get('mode') == 'hold' and mapping.get('button') == button_name and (button_name in self._active_gamepad_buttons):
                    self._emit_gamepad_action(action_name)
        self._cancel_gamepad_hold(action_name)
    def _start_gamepad_hold(self, action_name, button_name, hold_ms):
        self._cancel_gamepad_hold(action_name)
        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.timeout.connect(lambda action=action_name, button=button_name: self._on_gamepad_hold_timeout(action, button))
        self._gamepad_hold_timers[action_name] = timer
        timer.start(cfg.normalize_gamepad_hold_ms(hold_ms))
    def _on_gamepad_button_state_changed(self, button_name, pressed):
        """Handle gamepad button state changes for press/hold mappings."""
        if not cfg.get_global_setting('enable_gamepad', False):
            self._clear_gamepad_hold_state()
            return
        if pressed:
            self._active_gamepad_buttons.add(button_name)
        else:
            self._active_gamepad_buttons.discard(button_name)
        mappings = cfg.normalize_gamepad_mappings(cfg.get_global_setting('gamepad_mappings', {}))
        cfg.set_global_setting('gamepad_mappings', mappings)
        for action_name, mapping in mappings.items():
            if mapping.get('button') != button_name:
                continue
            else:
                if mapping.get('mode') == 'hold':
                    if pressed:
                        self._start_gamepad_hold(action_name, button_name, mapping.get('hold_ms', cfg.GAMEPAD_HOLD_MS))
                    else:
                        self._cancel_gamepad_hold(action_name)
                else:
                    if pressed:
                        self._emit_gamepad_action(action_name)
    def _on_press(self, key):
        """\n        键盘按下事件回调。\n        """
        if self._hotkey_handler:
            try:
                self._hotkey_handler.press(self.keyboard_listener.canonical(key))
            except Exception:
                pass
        if self._debug_hotkey_handler:
            try:
                self._debug_hotkey_handler.press(self.keyboard_listener.canonical(key))
            except Exception:
                pass
        for handler in self._preset_hotkey_handlers.values():
            try:
                handler.press(self.keyboard_listener.canonical(key))
            except Exception:
                pass
    def _on_release(self, key):
        """\n        键盘释放事件回调。\n        """
        if self._hotkey_handler:
            try:
                self._hotkey_handler.release(self.keyboard_listener.canonical(key))
            except Exception:
                pass
        if self._debug_hotkey_handler:
            try:
                self._debug_hotkey_handler.release(self.keyboard_listener.canonical(key))
            except Exception:
                pass
        for handler in self._preset_hotkey_handlers.values():
            try:
                handler.release(self.keyboard_listener.canonical(key))
            except Exception:
                pass
    def start_listening(self):
        """\n        启动键盘监听器。\n        """
        if self.running:
            return
        else:
            self._update_hotkey_handler()
            self._update_debug_hotkey_handler()
            self._update_preset_hotkey_handlers()
            self._init_gamepad()
            self.running = True
            self.keyboard_listener = keyboard.Listener(on_press=self._on_press, on_release=self._on_release)
            self.keyboard_listener.start()
            self.mouse_listener = mouse.Listener(on_click=self._on_mouse_click)
            self.mouse_listener.start()
            if self._gamepad_controller:
                self._gamepad_controller.start_listening()
    def stop_listening(self, immediate=False):
        """\n        停止键盘和鼠标监听器。\n        """
        if not self.running:
            return
        else:
            self.running = False
            if self.keyboard_listener:
                self.keyboard_listener.stop()
                if not immediate:
                    join = getattr(self.keyboard_listener, 'join', None)
                    if callable(join):
                        try:
                            join(timeout=1.0)
                        except Exception:
                            pass
                self.keyboard_listener = None
            if hasattr(self, 'mouse_listener') and self.mouse_listener:
                    self.mouse_listener.stop()
                    if not immediate:
                        join = getattr(self.mouse_listener, 'join', None)
                        if callable(join):
                            try:
                                join(timeout=1.0)
                            except Exception:
                                pass
                    self.mouse_listener = None
            if self._gamepad_controller:
                self._gamepad_controller.stop_listening(immediate=immediate)
            self._clear_gamepad_hold_state()
    def _on_mouse_click(self, x, y, button, pressed):
        """\n        鼠标点击事件处理，支持侧键热键\n        """
        if not pressed:
            return
        else:
            button_str = ''
            if button == mouse.Button.left:
                button_str = 'Mouse1'
            else:
                if button == mouse.Button.right:
                    button_str = 'Mouse2'
                else:
                    if button == mouse.Button.middle:
                        button_str = 'Mouse3'
                    else:
                        if button == mouse.Button.x1:
                            button_str = 'Mouse4'
                        else:
                            if button == mouse.Button.x2:
                                button_str = 'Mouse5'
            if not button_str:
                return
            else:
                if button_str == self._main_hotkey_str:
                    self.toggle_script_signal.emit()
                elif button_str == self._debug_hotkey_str:
                    self._emit_debug_hotkey()