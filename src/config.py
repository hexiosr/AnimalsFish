# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\config.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import os
import shutil
import sys
from pathlib import Path
from src.configs.display_config import DisplayConfig
from src.configs.game_config import GameConfig
from src.configs.region_config import RegionConfig
_MISSING = object()
class SingletonMeta(type):
    _instances = {}
    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            instance = super().__call__(*args, **kwargs)
            cls._instances[cls] = instance
        return cls._instances[cls]
class Config(metaclass=SingletonMeta):
    GAMEPAD_TRIGGER_MODES = {'press', 'hold'}
    GAMEPAD_HOLD_MS = 500
    GAMEPAD_HOLD_MS_MIN = 100
    GAMEPAD_HOLD_MS_MAX = 3000
    DEFAULT_GAMEPAD_MAPPINGS = {'toggle': {'button': 'LS', 'mode': 'press', 'hold_ms': GAMEPAD_HOLD_MS}}
    def __init__(self):
        self._display_config = DisplayConfig()
        self._game_config = GameConfig()
        self._region_config = RegionConfig()
        self.BASE_SCREEN_WIDTH = self._display_config.BASE_SCREEN_WIDTH
        self.BASE_SCREEN_HEIGHT = self._display_config.BASE_SCREEN_HEIGHT
        self.window_offset_x = self._display_config.window_offset_x
        self.window_offset_y = self._display_config.window_offset_y
        self.screen_width = self._display_config.screen_width
        self.screen_height = self._display_config.screen_height
        self.scale_x = self._display_config.scale_x
        self.scale_y = self._display_config.scale_y
        self.scale = self._display_config.scale
        self.game_window_titles = self._game_config.game_window_titles
        self.current_bait = self._game_config.current_bait
        self.BAIT_CROP_WIDTH1_BASE = self._game_config.BAIT_CROP_WIDTH1_BASE
        self.BTN_JIASHI_NO = self._game_config.BTN_JIASHI_NO
        self.BTN_JIASHI_YES = self._game_config.BTN_JIASHI_YES
        self.REGIONS = self._region_config.REGIONS
        self.game_hwnd = self._game_config.game_hwnd
        from src.services.window_service import WindowService
        self.window_service = WindowService(self)
        from src.services.coordinate_service import CoordinateService
        self.coordinate_service = CoordinateService(self)
        self.coordinate_service.recalculate_scale()
        from src.services.account_service import AccountService
        self.account_service = AccountService(self)
        from src.services.data_loader_service import DataLoaderService
        self.data_loader_service = DataLoaderService(self)
        from src.services.config_manager import ConfigManager
        self.config_manager = ConfigManager(self)
        self.current_preset_name = '1'
        self.presets = {}
        self.global_settings = {}
        self.qfluent_settings = {}
        self.current_account = '默认账号'
        self.fish_names_list = []
        self.fish_names_set = set()
        self.fish_alias_map = {}
        self.fish_name_variant_map = {}
        self.startup_errors = []
        self._base_path = None
        self._application_path = None
        self.user_data_dir = Path(os.environ.get('APPDATA')) / 'AnimalsFish'
        self._ensure_user_data()
        self.config_manager.load_config_from_json()
    def set_base_path(self, resources_path, application_path):
        """设置应用程序的基础路径。应在启动时调用一次。"""
        self._base_path = resources_path
        self._application_path = application_path
        self.config_manager.load_config_from_json()
        self._load_fish_data()
        self._ensure_user_data()
    def _ensure_user_data(self):
        """确保用户数据目录存在。"""
        if not self.user_data_dir.exists():
            try:
                self.user_data_dir.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                self.startup_errors.append(f'创建用户数据目录失败: {e}')
        default_account_data_dir = self.user_data_dir / 'accounts' / '默认账号' / 'data'
        if not default_account_data_dir.exists():
            try:
                default_account_data_dir.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                self.startup_errors.append(f'创建默认账号数据目录失败: {e}')
    @property
    def records_file(self):
        return self.account_service.get_records_file()
    @property
    def sales_file(self):
        return self.account_service.get_sales_file()
    def _get_account_data_dir(self):
        return self.account_service.get_account_data_dir()
    def get_screenshot_dir(self, account_name=None):
        return self.account_service.get_screenshot_dir(account_name)
    def get_screenshot_category_dir(self, category, account_name=None):
        return self.account_service.get_screenshot_category_dir(category, account_name)
    def get_current_account_server_region(self):
        """获取当前账号的区服设置"""
        return self.account_service.get_account_server_region()
    def _get_base_path(self):
        """获取应用程序的基础路径。由 main.py 设置。"""
        if self._base_path is None:
            if getattr(sys, 'frozen', False):
                return Path(sys._MEIPASS)
            else:
                return Path(__file__).parent.parent
        else:
            return self._base_path
    def _get_application_path(self):
        """获取应用程序路径（可执行文件目录）用于用户数据。"""
        if self._application_path is None:
            if getattr(sys, 'frozen', False):
                return Path(sys.executable).parent
            else:
                return Path(__file__).parent.parent
        else:
            return self._application_path
    def _recalculate_scale(self):
        self.coordinate_service.recalculate_scale()
    @property
    def scale_h(self):
        """水平方向缩放因子（自动适配带鱼屏/窄窗口）。\n        超宽屏（宽高比 > 16:9）返回 scale_x，窄窗口返回 scale_y。\n        """
        return self.coordinate_service._horizontal_ui_scale()
    def update_game_window(self):
        return self.window_service.update_game_window()
    def activate_game_window(self):
        return self.window_service.activate_game_window()
    def get_top_center_rect(self, coords):
        return self.coordinate_service.get_top_center_rect(coords)
    def get_bottom_center_rect(self, coords):
        return self.coordinate_service.get_bottom_center_rect(coords)
    def get_bottom_right_rect(self, coords):
        return self.coordinate_service.get_bottom_right_rect(coords)
    def get_center_anchored_rect(self, coords):
        return self.coordinate_service.get_center_anchored_rect(coords)
    def get_center_anchored_pos(self, coords):
        return self.coordinate_service.get_center_anchored_pos(coords)
    def get_center_anchored_ui_pos(self, coords):
        return self.coordinate_service.get_center_anchored_ui_pos(coords)
    def get_bottom_right_pos(self, coords):
        return self.coordinate_service.get_bottom_right_pos(coords)
    def get_top_left_pos(self, coords):
        return self.coordinate_service.get_top_left_pos(coords)
    def normalize_gamepad_mapping(self, action, mapping):
        """Normalize one gamepad mapping to the structured config format."""
        default_mapping = self.DEFAULT_GAMEPAD_MAPPINGS.get(action, {'button': '', 'mode': 'press', 'hold_ms': self.GAMEPAD_HOLD_MS})
        if isinstance(mapping, str):
            normalized = {'button': mapping.strip(), 'mode': default_mapping['mode'], 'hold_ms': default_mapping['hold_ms']}
        else:
            if isinstance(mapping, dict):
                normalized = {'button': str(mapping.get('button', default_mapping['button']) or ''), 'mode': mapping.get('mode', default_mapping['mode']), 'hold_ms': mapping.get('hold_ms', default_mapping['hold_ms'])}
            else:
                normalized = default_mapping.copy()
        if normalized['mode'] not in self.GAMEPAD_TRIGGER_MODES:
            normalized['mode'] = 'press'
        normalized['hold_ms'] = self.normalize_gamepad_hold_ms(normalized.get('hold_ms', default_mapping['hold_ms']))
        return normalized
    def normalize_gamepad_hold_ms(self, hold_ms):
        """Normalize one gamepad hold threshold in milliseconds."""
        try:
            hold_ms = int(hold_ms)
        except (TypeError, ValueError):
            hold_ms = self.GAMEPAD_HOLD_MS
        return max(self.GAMEPAD_HOLD_MS_MIN, min(self.GAMEPAD_HOLD_MS_MAX, hold_ms))
    def normalize_gamepad_mappings(self, mappings):
        """Normalize all gamepad mappings and fill missing defaults."""
        mappings = mappings if isinstance(mappings, dict) else {}
        return {action: self.normalize_gamepad_mapping(action, mappings.get(action)) for action in self.DEFAULT_GAMEPAD_MAPPINGS}
    def get_gamepad_mapping(self, action):
        """Return one normalized gamepad mapping."""
        mappings = self.normalize_gamepad_mappings(self.global_settings.get('gamepad_mappings', {}))
        self.global_settings['gamepad_mappings'] = mappings
        return mappings.get(action, {'button': '', 'mode': 'press', 'hold_ms': self.GAMEPAD_HOLD_MS})
    def set_gamepad_mapping(self, action, button, mode='press', hold_ms=None):
        """Update one gamepad mapping in normalized form."""
        mappings = self.normalize_gamepad_mappings(self.global_settings.get('gamepad_mappings', {}))
        mappings[action] = self.normalize_gamepad_mapping(action, {'button': button, 'mode': mode, 'hold_ms': self.GAMEPAD_HOLD_MS if hold_ms is None else hold_ms})
        self.global_settings['gamepad_mappings'] = mappings
    def get_global_setting(self, name, default=_MISSING):
        """Return one global setting with fallback to default settings."""
        if name in self.global_settings:
            return self.global_settings[name]
        else:
            default_settings = self._get_default_global_settings()
            if name in default_settings:
                return default_settings[name]
            else:
                if default is not _MISSING:
                    return default
                else:
                    raise KeyError(name)
    def set_global_setting(self, name, value):
        """Update one global setting explicitly."""
        self.global_settings[name] = value
        return value
    def update_global_settings(self, updates):
        """Update multiple global settings explicitly."""
        for name, value in updates.items():
            self.set_global_setting(name, value)
        return updates
    def pop_global_setting(self, name, default=_MISSING):
        """Remove one global setting explicitly."""
        if default is _MISSING:
            return self.global_settings.pop(name)
        else:
            return self.global_settings.pop(name, default)
    def get_preset(self, preset_name, default=None):
        """Return one preset dict without mutating storage."""
        preset = self.presets.get(preset_name)
        return preset if isinstance(preset, dict) else default
    def ensure_preset(self, preset_name):
        """Return one preset dict, creating it from defaults if needed."""
        preset_name = str(preset_name)
        preset = self.get_preset(preset_name)
        if preset is None:
            preset = self.get_default_preset_slots().get(preset_name, {'template_name': self.get_preset_template_name(preset_name)}).copy()
            self.presets[preset_name] = preset
        return preset
    def get_preset_value_for(self, preset_name, name, default=_MISSING):
        """Return one preset value for a specific preset name."""
        preset_name = str(preset_name)
        preset = self.get_preset(preset_name, {})
        if name in preset:
            return preset[name]
        else:
            template_name = self.get_preset_template_name(preset_name)
            default_preset = self._get_default_presets().get(template_name, {})
            if name in default_preset:
                return default_preset[name]
            else:
                if default is not _MISSING:
                    return default
                else:
                    raise KeyError(name)
    def get_preset_value(self, name, default=_MISSING):
        """Return one preset value with fallback to default preset values."""
        return self.get_preset_value_for(self.current_preset_name, name, default)
    def set_preset_value_for(self, preset_name, name, value):
        """Update one preset value for a specific preset name explicitly."""
        preset = self.ensure_preset(preset_name)
        preset[name] = value
        return value
    def set_preset_value(self, name, value):
        """Update one preset value explicitly."""
        return self.set_preset_value_for(self.current_preset_name, name, value)
    def __getattr__(self, name):
        """\n        动态从当前预设或全局设置获取属性。\n        这确保了与使用 cfg.attribute 的代码的向后兼容性。\n        """
        try:
            return self.get_preset_value(name)
        except KeyError:
            pass
        else:
            pass
        try:
            return self.get_global_setting(name)
        except KeyError:
            pass
        else:
            pass
        raise AttributeError(f'\'Config\' object has no attribute \'{name}\'')
    def __setattr__(self, name, value):
        """\n        允许设置属性。\n        如果属性存在于当前预设中，则在那里更新它。\n        如果它存在于 global_settings 中，则在那里更新它。\n        否则，将其设置为普通实例属性。\n        """
        if name in ['_display_config', '_game_config', '_region_config', 'BASE_SCREEN_WIDTH', 'BASE_SCREEN_HEIGHT', 'screen_width', 'screen_height', 'scale_x', 'scale_y', 'scale', 'current_preset_name', 'presets', 'global_settings', 'qfluent_settings', 'REGIONS', '_instances', 'window_offset_x', 'window_offset_y', 'game_window_titles', 'current_account', 'window_service', 'coordinate_service', 'account_service', 'data_loader_service', 'config_manager', 'fish_names_list', 'fish_names_set', 'fish_alias_map', 'fish_name_variant_map', 'startup_errors', '_base_path', 'user_data_dir', 'BAIT_CROP_WIDTH1_BASE', 'BTN_JIASHI_NO', 'BTN_JIASHI_YES', 'current_bait', 'game_hwnd']:
            super().__setattr__(name, value)
            return
        else:
            current_preset = self.get_current_preset()
            if current_preset and name in current_preset:
                self.set_preset_value(name, value)
            else:
                if 'global_settings' in self.__dict__ and name in self.global_settings:
                    self.set_global_setting(name, value)
                else:
                    super().__setattr__(name, value)
    def _get_default_presets(self):
        return self.config_manager.get_default_presets()
    def get_default_preset_slots(self):
        return self.config_manager.get_default_preset_slots()
    def get_sorted_preset_names(self, presets=None):
        return self.config_manager.get_sorted_preset_names(presets)
    def get_preset_template_name(self, preset_name=None):
        return self.config_manager.get_preset_template_name(preset_name)
    def get_preset_display_name(self, preset_name=None):
        return self.config_manager.get_preset_display_name(preset_name)
    def get_preset_display_label(self, preset_name=None):
        return self.config_manager.get_preset_display_label(preset_name)
    def get_preset_display_items(self, presets=None):
        return self.config_manager.get_preset_display_items(presets)
    def get_preset_selection_items(self, presets=None):
        return self.config_manager.get_preset_selection_items(presets)
    def get_default_preset_slot_count(self):
        return self.config_manager.get_default_preset_slot_count()
    def is_default_preset_slot(self, preset_name):
        return self.config_manager.is_default_preset_slot(preset_name)
    def get_smart_fishing_preset_name(self):
        return self.config_manager.get_smart_fishing_preset_name()
    def is_smart_fishing_preset(self, preset_name=None):
        if preset_name is None:
            preset_name = self.current_preset_name
        return self.config_manager.is_smart_fishing_preset(preset_name)
    def _get_default_global_settings(self):
        return self.config_manager._get_default_global_settings()
    def _load_fish_data(self):
        self.data_loader_service.load_fish_data()
    def resolve_fish_name(self, fish_name):
        if not fish_name:
            return fish_name
        else:
            fish_name = str(fish_name).strip()
            if not fish_name:
                return fish_name
            else:
                if not self.fish_name_variant_map and (not self.fish_alias_map):
                        try:
                            self._load_fish_data()
                        except Exception:
                            pass
                resolved_name = self.fish_name_variant_map.get(fish_name)
                if isinstance(resolved_name, str) and resolved_name.strip():
                    return resolved_name.strip()
                else:
                    alias = self.fish_alias_map.get(fish_name)
                    if isinstance(alias, str) and alias.strip():
                        return alias.strip()
                    else:
                        return fish_name
    def get_fish_display_names(self, fish_name):
        """返回标准简体名和台湾繁体名。"""
        if not fish_name:
            return (fish_name, fish_name)
        else:
            raw_name = str(fish_name).strip()
            if not raw_name:
                return (raw_name, raw_name)
            else:
                simplified_name = self.resolve_fish_name(raw_name)
                traditional_name = simplified_name
                fish_entry = None
                try:
                    from src.pokedex import pokedex
                    fish_entry = pokedex.get_fish_entry(raw_name, include_hidden=True)
                    if fish_entry is None and simplified_name != raw_name:
                            fish_entry = pokedex.get_fish_entry(simplified_name, include_hidden=True)
                    if fish_entry is not None:
                        standard_name = fish_entry.get('name')
                        if isinstance(standard_name, str) and standard_name.strip():
                                simplified_name = standard_name.strip()
                        traditional_candidate = fish_entry.get('name_tw')
                        if isinstance(traditional_candidate, str) and traditional_candidate.strip():
                                traditional_name = traditional_candidate.strip()
                except Exception:
                    fish_entry = None
                if not traditional_name or traditional_name == simplified_name:
                    try:
                        from src.services.language_service import language_service
                        traditional_name = language_service.to_traditional(simplified_name)
                    except Exception:
                        traditional_name = simplified_name
                return (simplified_name or raw_name, traditional_name or simplified_name or raw_name)
    def get_fish_display_name(self, fish_name):
        """按当前界面语言返回鱼的显示名。"""
        simplified_name, traditional_name = self.get_fish_display_names(fish_name)
        if getattr(self, 'language', 'simplified') == 'traditional':
            return traditional_name
        else:
            return simplified_name
    def _load_config_from_json(self):
        self.config_manager.load_config_from_json()
    def save(self):
        self.config_manager.save()
    def get_current_preset(self):
        return self.config_manager.get_current_preset()
    def load_preset(self, name):
        self.config_manager.load_preset(name)
    def get_ui_font(self):
        """\n        返回适合当前软件语言的 UI 字体名称（优先参考项目的 Noto Sans SC）。\n        """
        language = self.get_global_setting('language', 'simplified')
        if language == 'traditional':
            candidates = ('Microsoft JhengHei UI', 'Microsoft JhengHei')
        else:
            candidates = ('Microsoft YaHei UI', 'Microsoft YaHei', 'Segoe UI')
        try:
            from PySide6.QtGui import QFontDatabase
            families = set(QFontDatabase.families())
            for name in candidates:
                if name in families:
                    return name
        except Exception:
            pass
        return candidates[-1]
    def get_rect(self, name):
        return self.coordinate_service.get_rect(name)
cfg = Config()