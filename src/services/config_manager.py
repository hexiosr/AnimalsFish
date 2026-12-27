# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\services\\config_manager.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

"""\n配置管理服务\n负责配置文件的加载、保存和预设管理\n"""
import json
from collections import Counter
class ConfigManager:
    """配置管理服务类"""
    PRESET_DISPLAY_NAME_KEY = 'display_name'
    REMOVED_PRESET_NAMES = set()
    REMOVED_PRESET_KEYS = {'enable_smart_velocity_control', 'smart_release_time', 'smart_release_angle'}
    SMART_FISHING_PRESET_NAME = '智能钓鱼'
    DEFAULT_PRESET_SLOT = '1'
    DEFAULT_PRESET_TEMPLATE_ORDER = (SMART_FISHING_PRESET_NAME, '路亚轻竿')
    DEFAULT_PRESET_DISPLAY_NAMES = (SMART_FISHING_PRESET_NAME, '预设参数')
    DEPRECATED_GLOBAL_KEYS = ('sell_hotkey', 'weather_refresh_hotkey', 'enable_weather_refresh',
        'weather_refresh_target', 'weather_refresh_char_select_timeout', 'weather_refresh_space_retries',
        'weather_refresh_max_cycles', 'last_weather_refresh_cycles', 'weather_target_seasons',
        'auto_click_sell', 'enable_fish_recognition', 'enable_legendary_screenshot',
        'rarity_screenshot_threshold', 'enable_first_catch_screenshot', 'screen_record_config',
        'screenshot_mode', 'email_enabled', 'email_provider', 'email_address', 'email_auth_code',
        'email_smtp_host', 'email_smtp_port', 'email_use_ssl', 'email_events', 'no_catch_reminder_minutes',
        'full_selection_defaults_version',
        'manual_hotkey', 'uno_hotkey', 'uno_max_cards', 'control_sound_enabled', 'enable_sound_alert',
        'enable_record_only_bite_sound_alert', 'enable_fish_name_protection', 'fishing_mode',
        'enable_conditional_fishing', 'conditional_fishing_times', 'conditional_fishing_weathers',
        'auto_release_enabled', 'release_mode', 'release_settings', 'release_standard', 'release_uncommon',
        'release_rare', 'release_epic', 'release_legendary', 'selected_baits')
    def __init__(self, config):
        """\n        初始化配置管理服务\n\n        Args:\n            config: Config 实例引用\n        """
        self.config = config
    @staticmethod
    def _normalize_preset_name(name):
        if not isinstance(name, str):
            return name
        else:
            normalized = name.replace(chr(26438), '竿')
            legacy_map = {'冰钓轻竿': '池塘轻竿', '冰钓重竿': '池塘重竿'}
            return legacy_map.get(normalized, normalized)
    def get_default_presets(self):
        """返回默认预设字典"""
        return {self.SMART_FISHING_PRESET_NAME: {'cast_time': 0.1, 'release_time': 0.5, 'max_pulls': 99, 'cycle_interval': 0.1, 'smart_velocity_threshold': 15.0}, '路亚轻竿': {'cast_time': 0.1, 'reel_in_time': 0.4, 'release_time': 0.2, 'max_pulls': 99, 'cycle_interval': 0.1}, '路亚重竿': {'cast_time': 0.1, 'reel_in_time': 0.8, 'release_time': 0.4, 'max_pulls': 99, 'cycle_interval': 0.1}, '池塘轻竿': {'cast_time': 0.1, 'reel_in_time': 0.2, 'release_time': 0.1, 'max_pulls': 99, 'cycle_interval': 0.1}, '池塘重竿': {'cast_time': 0.1, 'reel_in_time': 0.2, 'release_time': 0.1, 'max_pulls': 99, 'cycle_interval': 0.1}}
    @staticmethod
    def _preset_sort_key(name):
        name = str(name)
        if name.isdigit():
            return (0, int(name))
        else:
            return (1, name)
    def get_sorted_preset_names(self, presets=None):
        preset_source = self.config.presets if presets is None else presets
        preset_names = preset_source.keys()
        return sorted((str(name) for name in preset_names), key=self._preset_sort_key)
    def get_default_preset_slots(self):
        slots = {}
        for index, template_name in enumerate(self.DEFAULT_PRESET_TEMPLATE_ORDER, start=1):
            slots[str(index)] = self._sanitize_single_preset(str(index), {'template_name': template_name, self.PRESET_DISPLAY_NAME_KEY: self.DEFAULT_PRESET_DISPLAY_NAMES[index - 1]}, fallback_template=template_name)
        return slots
    def get_default_preset_slot_count(self):
        return len(self.DEFAULT_PRESET_TEMPLATE_ORDER)
    def is_default_preset_slot(self, preset_name):
        preset_name = str(preset_name)
        return preset_name.isdigit() and int(preset_name) <= self.get_default_preset_slot_count()
    def get_smart_fishing_preset_name(self):
        return self.SMART_FISHING_PRESET_NAME
    def is_smart_fishing_preset(self, preset_name):
        return self.get_preset_template_name(preset_name) == self.SMART_FISHING_PRESET_NAME
    def get_preset_template_name(self, preset_name=None, presets=None):
        # ***<module>.ConfigManager.get_preset_template_name: Failure: Different control flow
        preset_name = self.config.current_preset_name if preset_name is None else str(preset_name)
        presets = self.config.presets if presets is None else presets
        default_presets = self.get_default_presets()
        preset = presets.get(preset_name, {})
        if isinstance(preset, dict):
            template_name = self._normalize_preset_name(preset.get('template_name'))
            if template_name in default_presets:
                return template_name
        normalized_name = self._normalize_preset_name(preset_name)
        if normalized_name in default_presets:
            return normalized_name
        else:
            if preset_name.isdigit():
                index = int(preset_name) - 1
                if 0 <= index < len(self.DEFAULT_PRESET_TEMPLATE_ORDER):
                    return self.SMART_FISHING_PRESET_NAME
            return self.DEFAULT_PRESET_TEMPLATE_ORDER[0]
    def _normalize_preset_display_name(self, display_name, fallback):
        if isinstance(display_name, str):
            normalized = display_name.strip()
            if normalized:
                return normalized
        return fallback
    def get_preset_display_name(self, preset_name=None, presets=None):
        preset_name = self.config.current_preset_name if preset_name is None else str(preset_name)
        presets = self.config.presets if presets is None else presets
        template_name = self.get_preset_template_name(preset_name, presets)
        preset = presets.get(preset_name, {})
        if isinstance(preset, dict):
            return self._normalize_preset_display_name(preset.get(self.PRESET_DISPLAY_NAME_KEY), template_name)
        else:
            return template_name
    def get_preset_display_label(self, preset_name=None, presets=None):
        preset_name = self.config.current_preset_name if preset_name is None else str(preset_name)
        display_name = self.get_preset_display_name(preset_name, presets)
        template_name = self.get_preset_template_name(preset_name, presets)
        if self.is_default_preset_slot(preset_name) or display_name == template_name:
            return display_name
        else:
            return f'{display_name}（{template_name}）'
    def get_preset_display_items(self, presets=None):
        presets = self.config.presets if presets is None else presets
        return [(preset_name, self.get_preset_display_name(preset_name, presets)) for preset_name in self.get_sorted_preset_names(presets)]
    def get_preset_selection_items(self, presets=None):
        display_items = self.get_preset_display_items(presets)
        display_counts = Counter((display_name for _, display_name in display_items))
        selection_items = []
        for preset_name, display_name in display_items:
            if display_counts[display_name] > 1:
                selection_items.append((preset_name, f'{display_name}（{preset_name}）'))
            else:
                selection_items.append((preset_name, display_name))
        return selection_items
    def normalize_current_preset_name(self, preset_name, presets=None):
        presets = self.config.presets if presets is None else presets
        preset_name = str(preset_name) if preset_name is not None else ''
        if preset_name in presets:
            return preset_name
        else:
            normalized_name = self._normalize_preset_name(preset_name)
            if normalized_name in self.DEFAULT_PRESET_TEMPLATE_ORDER:
                mapped_name = str(self.DEFAULT_PRESET_TEMPLATE_ORDER.index(normalized_name) + 1)
                if mapped_name in presets:
                    return mapped_name
            sorted_names = self.get_sorted_preset_names(presets)
            return sorted_names[0] if sorted_names else self.DEFAULT_PRESET_SLOT
    def _sanitize_single_preset(self, preset_name, preset, fallback_template=None):
        default_presets = self.get_default_presets()
        template_name = fallback_template
        if isinstance(preset, dict):
            candidate = self._normalize_preset_name(preset.get('template_name'))
            if candidate in default_presets:
                template_name = candidate
        if template_name not in default_presets:
            template_name = self.get_preset_template_name(preset_name, {str(preset_name): preset or {}})
        merged_preset = default_presets[template_name].copy()
        if isinstance(preset, dict):
            merged_preset.update({key: value for key, value in preset.items() if key != 'template_name'})
        merged_preset[self.PRESET_DISPLAY_NAME_KEY] = self._normalize_preset_display_name(merged_preset.get(self.PRESET_DISPLAY_NAME_KEY), template_name)
        merged_preset['template_name'] = template_name
        if template_name == self.SMART_FISHING_PRESET_NAME:
            merged_preset.pop('reel_in_time', None)
        else:
            merged_preset.pop('smart_velocity_threshold', None)
        return merged_preset
    def _migrate_default_preset_layout(self, presets):
        if not isinstance(presets, dict):
            return presets
        migrated = {name: dict(preset) for name, preset in presets.items() if isinstance(preset, dict)}
        for preset in migrated.values():
            template = self._normalize_preset_name(preset.get('template_name'))
            if template == self.SMART_FISHING_PRESET_NAME:
                preset.pop('reel_in_time', None)
            else:
                preset.pop('smart_velocity_threshold', None)
            preset[self.PRESET_DISPLAY_NAME_KEY] = self._normalize_preset_display_name(preset.get(self.PRESET_DISPLAY_NAME_KEY), preset.get('template_name', '路亚轻竿'))
        has_smart = any(self.get_preset_template_name(name, migrated) == self.SMART_FISHING_PRESET_NAME for name in migrated)
        if not has_smart:
            # 老配置里没有智能钓鱼预设时自动补一个，保留原有预设序号与当前预设
            next_slot = 1
            existing = set(migrated.keys())
            while str(next_slot) in existing:
                next_slot += 1
            migrated[str(next_slot)] = self._sanitize_single_preset(str(next_slot), {'template_name': self.SMART_FISHING_PRESET_NAME, self.PRESET_DISPLAY_NAME_KEY: self.SMART_FISHING_PRESET_NAME}, fallback_template=self.SMART_FISHING_PRESET_NAME)
        for index, (template_name, display_name) in enumerate(zip(self.DEFAULT_PRESET_TEMPLATE_ORDER, self.DEFAULT_PRESET_DISPLAY_NAMES), start=1):
            slot_name = str(index)
            preset = migrated.get(slot_name)
            if isinstance(preset, dict):
                current_display_name = self._normalize_preset_display_name(preset.get(self.PRESET_DISPLAY_NAME_KEY), template_name)
                if self.is_default_preset_slot(slot_name) and self.get_preset_template_name(slot_name, migrated) == template_name:
                    # 智能钓鱼 / 预设参数是固定默认预设，名称始终恢复为默认，避免历史上被改名
                    preset[self.PRESET_DISPLAY_NAME_KEY] = display_name
                elif self.get_preset_template_name(slot_name, migrated) == template_name and current_display_name in {template_name, display_name, '预设参数', '参数1', '参数2', '路亚轻竿', '路亚重竿', '池塘轻竿', '池塘重竿'}:
                    preset[self.PRESET_DISPLAY_NAME_KEY] = display_name
        return {name: migrated[name] for name in self.get_sorted_preset_names(migrated)}
    def _sanitize_presets(self, presets):
        """Remove deprecated presets, merge defaults, and ensure presets exist."""
        if not isinstance(presets, dict) or not presets:
            return self.get_default_preset_slots()
        default_presets = self.get_default_presets()
        legacy_presets = {}
        normalized_entries = []
        for raw_name, raw_preset in presets.items():
            normalized_name = self._normalize_preset_name(str(raw_name).strip())
            if not normalized_name or normalized_name in self.REMOVED_PRESET_NAMES:
                continue
            raw_template = self._normalize_preset_name(raw_preset.get('template_name')) if isinstance(raw_preset, dict) else None
            if normalized_name in default_presets and (not isinstance(raw_preset, dict) or raw_template not in default_presets):
                legacy_presets[normalized_name] = raw_preset
            else:
                normalized_entries.append((normalized_name, raw_preset))
        if legacy_presets and (not normalized_entries):
            return {str(index): self._sanitize_single_preset(str(index), legacy_presets.get(template_name, {}), fallback_template=template_name) for index, template_name in enumerate(self.DEFAULT_PRESET_TEMPLATE_ORDER, start=1)}
        sanitized = {}
        for index, (raw_name, raw_preset) in enumerate(normalized_entries, start=1):
            slot_name = str(index)
            fallback_template = raw_name if raw_name in default_presets else None
            sanitized[slot_name] = self._sanitize_single_preset(slot_name, raw_preset, fallback_template=fallback_template)
        if not sanitized:
            return self.get_default_preset_slots()
        return self._migrate_default_preset_layout(sanitized)
    def _sanitize_global_settings(self, default_settings, loaded_settings):
        """Merge and normalize global settings, correcting stale tension config."""
        sanitized = default_settings.copy()
        if isinstance(loaded_settings, dict):
            for key in default_settings:
                if key in loaded_settings:
                    sanitized[key] = loaded_settings[key]
            for key in loaded_settings:
                if key not in sanitized:
                    sanitized[key] = loaded_settings[key]
        def _normalize_string_list(value, fallback):
            # ***<module>.ConfigManager._sanitize_global_settings._normalize_string_list: Failure: Different control flow
            if isinstance(value, str):
                items = [value] if value.strip() else []
            else:
                if isinstance(value, (list, tuple, set)):
                    items = [str(item).strip() if isinstance(item, str) and item.strip() else item for item in value]
                else:
                    items = []
            return items or list(fallback)
        def _normalize_ratio(value, fallback, minimum=0.0, maximum=1.0):
            try:
                ratio = float(value)
            except (TypeError, ValueError):
                return fallback
            if minimum <= ratio <= maximum:
                    return ratio
            else:
                return fallback
        def _normalize_range(value, fallback, minimum=0.0, maximum=1.0):
            if not isinstance(value, (list, tuple)) or len(value) < 2:
                return fallback
            else:
                try:
                    start = float(value[0])
                    end = float(value[1])
                except (TypeError, ValueError):
                    return fallback
                if start > end:
                    start, end = (end, start)
                if start < minimum or end > maximum or start == end:
                    return fallback
                else:
                    return [start, end]
        sanitized['tension_center_y_ratio'] = _normalize_ratio(sanitized.get('tension_center_y_ratio'), 0.53, minimum=0.2, maximum=0.8)
        pointer_hsv_ranges = sanitized.get('pointer_hsv_ranges')
        legacy_pointer_ranges = [[[10, 80, 180], [40, 255, 255]]]
        if not isinstance(pointer_hsv_ranges, list) or not pointer_hsv_ranges or pointer_hsv_ranges == legacy_pointer_ranges:
            sanitized['pointer_hsv_ranges'] = [[[10, 190, 230], [30, 255, 255]]]
        sanitized['tension_radius_range'] = _normalize_range(sanitized.get('tension_radius_range'), [0.35, 0.48], minimum=0.1, maximum=0.7)
        sanitized['tension_critical_deg'] = _normalize_ratio(sanitized.get('tension_critical_deg'), 16.0, minimum=1.0, maximum=30.0)
        for key in self.DEPRECATED_GLOBAL_KEYS:
            sanitized.pop(key, None)
        return sanitized
    def load_config_from_json(self):
        """从 JSON 文件加载配置"""
        config_path = self.config.user_data_dir / 'config.json'
        if not config_path.exists():
            self._create_default_config()
            return
        else:
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)
            except json.JSONDecodeError:
                self._create_default_config()
                return
            loaded_presets = config_data.get('presets', self.get_default_presets())
            self.config.presets = self._sanitize_presets(loaded_presets)
            self.config.current_preset_name = self.normalize_current_preset_name(config_data.get('current_preset', self.DEFAULT_PRESET_SLOT), self.config.presets)
            default_global_settings = self._get_default_global_settings()
            loaded_global_settings = config_data.get('global_settings', {})
            self.config.global_settings = self._sanitize_global_settings(default_global_settings, loaded_global_settings)
            self.config.global_settings['gamepad_mappings'] = self.config.normalize_gamepad_mappings(self.config.global_settings.get('gamepad_mappings', {}))
            self.config.current_bait = config_data.get('current_bait', '蔓越莓')
            self.config.current_account = config_data.get('current_account', '默认账号')
            self.config._get_account_data_dir().mkdir(parents=True, exist_ok=True)
            self.config.account_service.ensure_account_settings_migrated()
            self.config.account_service.apply_account_settings()
            self.config.qfluent_settings = config_data.get('QFluentWidgets', {'ThemeMode': 'Light'})
    def _create_default_config(self):
        """创建默认配置"""
        self.config.presets = self.get_default_preset_slots()
        self.config.current_preset_name = self.DEFAULT_PRESET_SLOT
        self.config.global_settings = self._get_default_global_settings()
        self.config.qfluent_settings = {'ThemeMode': 'Light'}
        self.save()
    def _get_default_global_settings(self):
        """返回默认全局设置"""
        # ***<module>.ConfigManager._get_default_global_settings: Failure: Compilation Error
        """返回默认全局设置"""
        return {
            'hotkey': 'F2', 'debug_hotkey': 'F10', 'enable_debug_hotkey': False,
            'preset_hotkey_modifier': 'Ctrl',
            'theme': 'Light', 'language': 'simplified',
            'enable_jiashi': True,
            'enable_anti_afk': False,
            'save_ocr_debug_screenshots': False,
            'jitter_range': 0, 'enable_gamepad': False,
            'gamepad_mappings': {},
            'pokedex_filter_criteria': {},
            'server_region': 'CN',
        }
    def save(self):
        """保存配置到 JSON 文件"""
        config_path = self.config.user_data_dir / 'config.json'
        self.config.account_service.persist_current_account_settings()
        self.config.presets = self._sanitize_presets(self.config.presets)
        config_data = {'current_preset': self.config.current_preset_name, 'current_bait': self.config.current_bait, 'current_account': self.config.current_account, 'presets': self.config.presets, 'global_settings': self.config.account_service.get_shared_global_settings(), 'QFluentWidgets': self.config.qfluent_settings}
        config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, indent=2, ensure_ascii=False)
    def get_current_preset(self):
        """返回当前活动预设的字典"""
        return self.config.presets.get(self.config.current_preset_name)
    def load_preset(self, name):
        """切换当前预设"""
        if name in self.config.presets:
            self.config.current_preset_name = name
        else:
            raise ValueError(f'Preset \'{name}\' not found.')