# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\services\\account_service.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

"""\n账号管理服务\n负责多账号的创建、切换、删除和数据目录管理\n"""
import json
import shutil
from copy import deepcopy
class AccountService:
    """账号管理服务类"""
    ACCOUNT_SPECIFIC_GLOBAL_KEYS = ('pokedex_filter_criteria',)
    DEFAULT_ACCOUNT_SETTINGS = {'server_region': 'CN', 'current_preset': '1', 'current_bait': '蔓越莓', 'pokedex_filter_criteria': {}}
    def __init__(self, config):
        """\n        初始化账号服务\n\n        Args:\n            config: Config 实例引用\n        """
        self.config = config
    @staticmethod
    def _normalize_preset_name(name):
        if not isinstance(name, str):
            return name
        else:
            normalized = name.replace(chr(26438), '竿')
            legacy_map = {'冰钓轻竿': '池塘轻竿', '冰钓重竿': '池塘重竿'}
            return legacy_map.get(normalized, normalized)
    def get_account_data_dir(self):
        """返回当前账号的数据目录"""
        return self.config.user_data_dir / 'accounts' / self.config.current_account / 'data'
    def get_screenshot_dir(self, account_name=None):
        """返回指定账号的截图目录，默认为当前账号。"""
        if account_name is None:
            account_name = self.config.current_account
        account_name = str(account_name or '默认账号').strip() or '默认账号'
        return self.config._get_application_path() / '截图' / account_name
    def get_screenshot_category_dir(self, category, account_name=None):
        """返回指定账号下某类截图目录。"""
        return self.get_screenshot_dir(account_name) / category
    def get_records_file(self):
        """返回当前账号的钓鱼记录文件路径"""
        return self.get_account_data_dir() / 'records.csv'
    def get_sales_file(self):
        """返回当前账号的销售记录文件路径"""
        return self.get_account_data_dir() / 'sales.csv'
    def get_accounts(self):
        """获取所有账号列表"""
        # ***<module>.AccountService.get_accounts: Failure: Different control flow
        accounts_dir = self.config.user_data_dir / 'accounts'
        if accounts_dir.exists():
            accounts = [d.name for d in accounts_dir.iterdir() if d.is_dir()]
            return sorted(accounts) if accounts else ['默认账号']
    def switch_account(self, account_name):
        """\n        切换账号\n        :param account_name: 目标账号名\n        :return: True 如果切换成功\n        """
        self.persist_current_account_settings()
        self.config.current_account = account_name
        account_dir = self.get_account_data_dir()
        account_dir.mkdir(parents=True, exist_ok=True)
        self.ensure_account_settings_migrated(account_name)
        self.apply_account_settings(account_name)
        self.config.save()
        return True
    def delete_account(self, account_name):
        """\n        删除账号\n        :param account_name: 要删除的账号名\n        :return: True 如果删除成功\n        """
        if account_name == self.config.current_account:
            return False
        else:
            account_dir = self.config.user_data_dir / 'accounts' / account_name
            if account_dir.exists():
                shutil.rmtree(account_dir)
                return True
            else:
                return False
    def get_account_settings_file(self, account_name=None):
        """\n        返回账号设置文件路径\n        :param account_name: 账号名，默认为当前账号\n        """
        if account_name is None:
            account_name = self.config.current_account
        return self.config.user_data_dir / 'accounts' / account_name / 'account_settings.json'
    def _get_default_account_settings(self):
        return deepcopy(self.DEFAULT_ACCOUNT_SETTINGS)
    def _sanitize_account_presets(self, presets):
        if hasattr(self.config, 'config_manager'):
            return self.config.config_manager._sanitize_presets(presets)
        else:
            return deepcopy(self.config.get_default_preset_slots())
    def _normalize_account_settings(self, settings):
        normalized = self._get_default_account_settings()
        if isinstance(settings, dict):
            normalized.update(settings)
        normalized['current_preset'] = self._normalize_preset_name(normalized.get('current_preset'))
        if not isinstance(normalized.get('selected_baits'), list):
            normalized['selected_baits'] = []
        if not isinstance(normalized.get('pokedex_filter_criteria'), dict):
            normalized['pokedex_filter_criteria'] = {}
        presets = settings.get('presets') if isinstance(settings, dict) else None
        if presets is None:
            presets = self.config.get_default_preset_slots()
        normalized['presets'] = self._sanitize_account_presets(presets)
        for key in self.ACCOUNT_SPECIFIC_GLOBAL_KEYS:
            if normalized.get(key) is None:
                normalized[key] = deepcopy(self.DEFAULT_ACCOUNT_SETTINGS.get(key))
        return normalized
    def get_account_settings(self, account_name=None):
        """\n        获取账号设置\n        :param account_name: 账号名，默认为当前账号\n        :return: 账号设置字典\n        """
        settings_file = self.get_account_settings_file(account_name)
        settings = {}
        if settings_file.exists():
            try:
                with open(settings_file, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
            except (json.JSONDecodeError, Exception):
                settings = {}
        return self._normalize_account_settings(settings)
    def save_account_settings(self, settings, account_name=None):
        """\n        保存账号设置\n        :param settings: 设置字典\n        :param account_name: 账号名，默认为当前账号\n        """
        settings_file = self.get_account_settings_file(account_name)
        settings_file.parent.mkdir(parents=True, exist_ok=True)
        with open(settings_file, 'w', encoding='utf-8') as f:
            json.dump(self._normalize_account_settings(settings), f, indent=2, ensure_ascii=False)
    def get_shared_global_settings(self):
        """返回应该写入全局配置文件的共享设置。"""
        # ***<module>.AccountService.get_shared_global_settings: Failure: Different control flow
        return {key: deepcopy(value) for key, value in self.config.global_settings.items()}
    def ensure_account_settings_migrated(self, account_name=None):
        """\n        将旧版全局配置中的账号相关字段迁移到当前账号。\n        """
        settings_file = self.get_account_settings_file(account_name)
        if settings_file.exists():
            try:
                with open(settings_file, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
            except (json.JSONDecodeError, Exception):
                settings = {}
        else:
            settings = {}
        changed = False
        if 'current_preset' not in settings:
            settings['current_preset'] = self.config.current_preset_name
            changed = True
        if 'current_bait' not in settings:
            settings['current_bait'] = self.config.current_bait
            changed = True
        if 'presets' not in settings:
            settings['presets'] = deepcopy(self.config.presets)
            changed = True
        for key in self.ACCOUNT_SPECIFIC_GLOBAL_KEYS:
            if key not in settings and key in self.config.global_settings:
                    settings[key] = deepcopy(self.config.global_settings.get(key))
                    changed = True
        if changed:
            self.save_account_settings(settings, account_name)
    def apply_account_settings(self, account_name=None):
        """将账号私有配置加载到当前运行时配置中。"""
        settings = self.get_account_settings(account_name)
        self.config.presets = self._sanitize_account_presets(settings.get('presets'))
        for key in self.ACCOUNT_SPECIFIC_GLOBAL_KEYS:
            self.config.global_settings[key] = deepcopy(settings.get(key))
        preset_name = self.config.config_manager.normalize_current_preset_name(settings.get('current_preset', self.config.current_preset_name), self.config.presets)
        self.config.current_preset_name = preset_name
        self.config.current_bait = settings.get('current_bait', self.config.current_bait)
    def persist_current_account_settings(self):
        """保存当前账号的私有配置。"""
        settings = self.get_account_settings()
        settings['current_preset'] = self.config.current_preset_name
        settings['current_bait'] = self.config.current_bait
        settings['presets'] = deepcopy(self.config.presets)
        for key in self.ACCOUNT_SPECIFIC_GLOBAL_KEYS:
            settings[key] = deepcopy(self.config.global_settings.get(key))
        self.save_account_settings(settings)
    def get_account_server_region(self, account_name=None):
        """\n        获取账号的区服设置\n        :param account_name: 账号名，默认为当前账号\n        :return: \"CN\" 或 \"Global\"\n        """
        settings = self.get_account_settings(account_name)
        return settings.get('server_region', 'CN')
    def set_account_server_region(self, region, account_name=None):
        """\n        设置账号的区服\n        :param region: \"CN\" 或 \"Global\"\n        :param account_name: 账号名，默认为当前账号\n        """
        settings = self.get_account_settings(account_name)
        settings['server_region'] = region
        self.save_account_settings(settings, account_name)
    def create_account(self, account_name, server_region='CN'):
        """\n        创建新账号\n        :param account_name: 新账号名\n        :param server_region: 区服设置，\"CN\" 或 \"Global\"\n        :return: True 如果创建成功，False 如果账号已存在\n        """
        if not account_name or account_name.strip() == '':
            return False
        else:
            account_name = account_name.strip()
            account_dir = self.config.user_data_dir / 'accounts' / account_name / 'data'
            if account_dir.exists():
                return False
            else:
                account_dir.mkdir(parents=True, exist_ok=True)
                settings = self._get_default_account_settings()
                settings['server_region'] = server_region
                self.save_account_settings(settings, account_name)
                return True