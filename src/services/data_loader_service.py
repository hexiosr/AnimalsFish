# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\services\\data_loader_service.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

"""数据加载服务：加载鱼类数据。"""
import json
class DataLoaderService:
    """数据加载服务类"""
    def __init__(self, config):
        self.config = config
    def load_fish_data(self):
        """加载鱼类数据"""
        base_path = self.config._get_base_path()
        fish_config_path = base_path / 'resources' / 'fish.json'
        if not fish_config_path.exists():
            self.config.startup_errors.append('⚠️ 关键配置文件缺失: resources/fish.json，鱼名匹配功能将不可用')
            self.config.fish_names_list = []
            self.config.fish_names_set = set()
            self.config.fish_alias_map = {}
            self.config.fish_name_variant_map = {}
            return
        else:
            try:
                with open(fish_config_path, 'r', encoding='utf-8') as f:
                    fish_data = json.load(f)
                    fish_names_list = []
                    fish_names_set = set()
                    fish_alias_map = {}
                    fish_name_variant_map = {}
                    for item in fish_data:
                        if not isinstance(item.get('name'), str):
                            continue
                        else:
                            canonical_name = item['name'].strip()
                            if not canonical_name:
                                continue
                            else:
                                alias = item.get('alias')
                                resolved_name = alias.strip() if isinstance(alias, str) and alias.strip() else canonical_name
                                if resolved_name != canonical_name:
                                    fish_alias_map[canonical_name] = resolved_name
                                for variant_name in [canonical_name, item.get('name_tw')]:
                                    if not isinstance(variant_name, str):
                                        continue
                                    else:
                                        variant_name = variant_name.strip()
                                        if not variant_name:
                                            continue
                                        else:
                                            if variant_name not in fish_names_set:
                                                fish_names_list.append(variant_name)
                                                fish_names_set.add(variant_name)
                                            fish_name_variant_map[variant_name] = resolved_name
                    self.config.fish_names_list = fish_names_list
                    self.config.fish_names_set = fish_names_set
                    self.config.fish_alias_map = fish_alias_map
                    self.config.fish_name_variant_map = fish_name_variant_map
            except Exception as e:
                self.config.startup_errors.append(f'⚠️ 加载 fish.json 失败: {e}')
                self.config.fish_names_list = []
                self.config.fish_names_set = set()
                self.config.fish_alias_map = {}
                self.config.fish_name_variant_map = {}
