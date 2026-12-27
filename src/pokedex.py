# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\pokedex.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

"""\n图鉴数据管理模块\n负责管理鱼类数据和用户收集状态\n"""
import json
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
from PySide6.QtCore import QObject, Signal
from src.config import cfg
from src.quality_utils import QUALITIES
TIME_ORDER = ['凌晨', '清晨', '上午', '下午', '黄昏', '深夜']
WEATHER_ORDER = ['晴天', '雾天', '小雨', '大雨', '小雪', '大雪']
ROD_ORDER = ['路亚轻竿', '路亚重竿', '池塘轻竿', '池塘重竿', '冰钓轻竿', '冰钓重竿']
SEASON_WEATHER_MAP = {'春季': ['晴天', '雾天', '小雨', '大雨'], '夏季': ['晴天', '雾天', '小雨', '大雨'], '秋季': ['晴天', '雾天', '小雨', '大雨'], '冬季': ['晴天', '雾天', '小雪', '大雪']}
class Pokedex(QObject):
    """\n    图鉴数据管理类\n    - 加载 fish.json 鱼类数据\n    - 管理用户收集状态 pokedex.json\n    - 同步 records.csv 更新收集状态\n    """
    data_changed = Signal()
    LEGACY_POKEDEX_ALIASES = {'奇怪的东西2': '不明的机械'}
    def __init__(self):
        super().__init__()
        self._fish_data = []
        self._collection = {}
        self._load_fish_data()
        self._load_collection()
    def _get_pokedex_path(self) -> Path:
        """获取当前账号的图鉴数据路径"""
        return cfg.user_data_dir / 'accounts' / cfg.current_account / 'pokedex.json'
    def _load_fish_data(self):
        """加载 fish.json 鱼类数据"""
        fish_path = cfg._get_base_path() / 'resources' / 'fish.json'
        try:
            if fish_path.exists():
                with open(fish_path, 'r', encoding='utf-8') as f:
                    self._fish_data = json.load(f)
        except Exception as e:
            print(f'[Pokedex] 加载 fish.json 失败: {e}')
            self._fish_data = []
    def _load_collection(self):
        """加载用户收集数据"""
        path = self._get_pokedex_path()
        if path.exists():
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    self._collection = json.load(f)
            except Exception as e:
                print(f'[Pokedex] 加载图鉴数据失败: {e}')
                self._collection = {}
        else:
            self._collection = {}
        if self._normalize_collection():
            self._save_collection()
    def _save_collection(self):
        """保存用户收集数据"""
        path = self._get_pokedex_path()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(self._collection, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f'[Pokedex] 保存图鉴数据失败: {e}')
    @staticmethod
    def _merge_collection_weight(current, incoming):
        if current is None:
            return incoming
        else:
            if incoming is None:
                return current
            else:
                try:
                    if float(incoming) > float(current):
                        return incoming
                    else:
                        return current
                except (TypeError, ValueError):
                    return current
    def _normalize_collection(self) -> bool:
        """Normalize legacy alias keys in pokedex.json to canonical fish names."""
        normalized = {}
        changed = False
        for fish_name, status in self._collection.items():
            canonical_name = self.resolve_fish_name(fish_name)
            if canonical_name != fish_name:
                changed = True
            if not isinstance(status, dict):
                changed = True
                continue
            else:
                merged_status = normalized.setdefault(canonical_name, {})
                for quality, weight in status.items():
                    merged_weight = self._merge_collection_weight(merged_status.get(quality), weight)
                    if merged_weight is not None:
                        merged_status[quality] = merged_weight
        if normalized != self._collection:
            self._collection = normalized
            changed = True
        return changed
    def reload(self):
        """重新加载数据（账号切换时调用）"""
        self._load_collection()
        self.data_changed.emit()
    def get_all_fish(self) -> List[Dict]:
        """获取所有可显示的鱼类数据（过滤 show_in_pokedex=false）"""
        return [f for f in self._fish_data if f.get('show_in_pokedex', True)]
    def get_fish_entry(self, fish_name: str, include_hidden: bool=True) -> Optional[Dict]:
        """Return the fish entry for the provided name."""
        if not fish_name:
            return
        else:
            fish_name = str(fish_name).strip()
            if not fish_name:
                return
            else:
                for fish in self._fish_data:
                    candidate_names = []
                    for field in ['name', 'name_tw']:
                        value = fish.get(field)
                        if not isinstance(value, str):
                            continue
                        else:
                            value = value.strip()
                            if value and value not in candidate_names:
                                    candidate_names.append(value)
                    if fish_name not in candidate_names:
                        continue
                    else:
                        if not include_hidden and (not fish.get('show_in_pokedex', True)):
                                continue
                        return fish
    def resolve_fish_name(self, fish_name: str) -> str:
        """Map hidden alias entries back to the canonical pokedex name."""
        fish = self.get_fish_entry(fish_name, include_hidden=True)
        if not fish:
            legacy_name = self.LEGACY_POKEDEX_ALIASES.get(fish_name)
            if legacy_name:
                return legacy_name
            else:
                return cfg.resolve_fish_name(fish_name)
        else:
            alias = fish.get('alias')
            if isinstance(alias, str) and alias.strip():
                return alias.strip()
            else:
                legacy_name = self.LEGACY_POKEDEX_ALIASES.get(fish_name)
                if legacy_name:
                    return legacy_name
                else:
                    return cfg.resolve_fish_name(fish_name)
    def get_fish_types(self) -> List[str]:
        """获取所有钓竿类型"""
        types = set()
        for fish in self._fish_data:
            if 'type' in fish:
                types.add(fish['type'])
        return sorted(types)
    def get_fish_by_type(self, fish_type: str) -> List[Dict]:
        """按钓竿类型筛选鱼类"""
        visible_fish = [f for f in self._fish_data if f.get('show_in_pokedex', True)]
        if not fish_type or fish_type == '全部':
            return visible_fish
        else:
            return [f for f in visible_fish if f.get('type') == fish_type]
    def search_fish(self, keyword: str) -> List[Dict]:
        """搜索鱼类（按名称）"""
        visible_fish = [f for f in self._fish_data if f.get('show_in_pokedex', True)]
        if not keyword:
            return visible_fish
        else:
            keyword = ''.join(str(keyword).strip().lower().split())
            if not keyword:
                return visible_fish
            else:
                matched_fish = []
                for fish in visible_fish:
                    canonical_name = str(fish.get('name', '')).strip()
                    simplified_name, traditional_name = cfg.get_fish_display_names(canonical_name)
                    candidate_names = []
                    for candidate in [canonical_name, simplified_name, traditional_name, fish.get('name_tw')]:
                        if not isinstance(candidate, str):
                            continue
                        else:
                            candidate = candidate.strip()
                            if not candidate:
                                continue
                            else:
                                if candidate not in candidate_names:
                                    candidate_names.append(candidate)
                    for hidden_fish in self._fish_data:
                        if hidden_fish.get('alias') != canonical_name:
                            continue
                        else:
                            for field in ['name', 'name_tw']:
                                candidate = hidden_fish.get(field)
                                if not isinstance(candidate, str):
                                    continue
                                else:
                                    candidate = candidate.strip()
                                    if not candidate:
                                        continue
                                    else:
                                        if candidate not in candidate_names:
                                            candidate_names.append(candidate)
                    if any((keyword in ''.join(candidate.lower().split()) for candidate in candidate_names)):
                        matched_fish.append(fish)
                return matched_fish
    def get_fish_image_path(self, fish_name: str) -> Optional[Path]:
        """获取鱼类图片路径"""
        base_path = cfg._get_base_path() / 'resources' / 'fish'
        entry = self.get_fish_entry(fish_name, include_hidden=True)
        canonical_name = self.resolve_fish_name(fish_name)
        candidate_names = []
        image_name = entry.get('image_name') if entry else None
        if isinstance(image_name, str) and image_name.strip():
                candidate_names.append(image_name.strip())
        for name in [entry.get('name') if entry else None, entry.get('name_tw') if entry else None, canonical_name, fish_name]:
            if name and name not in candidate_names:
                    candidate_names.append(name)
        for candidate_name in candidate_names:
            for ext in ['.png', '.jpg', '.jpeg']:
                path = base_path / f'{candidate_name}{ext}'
                if path.exists():
                    return path
        return
    @staticmethod
    def _parse_rarity_level(value) -> Optional[int]:
        """Normalize rarity level values from fish data or filter criteria."""
        if isinstance(value, int):
            return value
        else:
            if isinstance(value, str):
                text = value.strip()
                if text.endswith('级'):
                    text = text[:(-1)]
                try:
                    return int(text)
                except ValueError:
                    return None
            else:
                return None
    def get_fish_rarity_level(self, fish_name: str) -> int:
        """Return the normalized rarity level for a fish name or alias."""
        fish = self.get_fish_entry(fish_name, include_hidden=True)
        if fish is None:
            canonical_name = self.resolve_fish_name(fish_name)
            fish = self.get_fish_entry(canonical_name, include_hidden=True)
        if fish is None:
            return 0
        else:
            return self._parse_rarity_level(fish.get('rarity_level')) or 0
    def get_collection_status(self, fish_name: str) -> Dict[str, Optional[float]]:
        """\n        获取指定鱼类的收集状态\n        返回: {品质: 最大重量 或 None}\n        """
        fish_name = self.resolve_fish_name(fish_name)
        if fish_name not in self._collection:
            return {q: None for q in QUALITIES}
        else:
            status = self._collection[fish_name]
            return {q: status.get(q) for q in QUALITIES}
    def is_collected(self, fish_name: str, quality: str) -> bool:
        """检查某品质是否已收集"""
        fish_name = self.resolve_fish_name(fish_name)
        return self._collection.get(fish_name, {}).get(quality) is not None
    def mark_caught(self, fish_name: str, quality: str, weight: Optional[float]=0):
        """\n        标记某品质已收集\n        :param fish_name: 鱼名\n        :param quality: 品质\n        :param weight: 重量（手动标记时为 0）\n        """
        fish_name = self.resolve_fish_name(fish_name)
        if fish_name not in self._collection:
            self._collection[fish_name] = {}
        current = self._collection[fish_name].get(quality)
        if current is None or (weight is not None and weight > current):
            self._collection[fish_name][quality] = weight
        self._save_collection()
        self.data_changed.emit()
    def mark_uncaught(self, fish_name: str, quality: str):
        """取消某品质的收集标记"""
        fish_name = self.resolve_fish_name(fish_name)
        if fish_name in self._collection and quality in self._collection[fish_name]:
                self._collection[fish_name][quality] = None
                self._save_collection()
                self.data_changed.emit()
    def mark_all_caught(self, fish_name: str):
        """标记所有品质为已收集（重量设为 0）"""
        fish_name = self.resolve_fish_name(fish_name)
        self._collection[fish_name] = {q: 0 for q in QUALITIES}
        self._save_collection()
        self.data_changed.emit()
    def mark_all_pokedex_caught(self) -> int:
        """将当前图鉴中可显示的鱼全部标记为全品质已收集（重量设为 0）"""
        changed_count = 0
        for fish in self.get_all_fish():
            fish_name = fish.get('name', '')
            if not fish_name:
                continue
            else:
                current = self._collection.get(fish_name, {})
                if all((current.get(q) is not None for q in QUALITIES)):
                    continue
                else:
                    self._collection[fish_name] = {q: 0 for q in QUALITIES}
                    changed_count += 1
        if changed_count > 0:
            self._save_collection()
            self.data_changed.emit()
        return changed_count
    def clear_all_pokedex(self) -> int:
        """清空当前图鉴中可显示鱼的全部收集状态"""
        changed_count = 0
        for fish in self.get_all_fish():
            fish_name = fish.get('name', '')
            if not fish_name:
                continue
            else:
                current = self._collection.get(fish_name)
                if current is None or current == {}:
                    continue
                else:
                    self._collection[fish_name] = {}
                    changed_count += 1
        if changed_count > 0:
            self._save_collection()
            self.data_changed.emit()
        return changed_count
    def clear_all(self, fish_name: str):
        """清空某鱼的所有收集状态"""
        fish_name = self.resolve_fish_name(fish_name)
        if fish_name in self._collection:
            self._collection[fish_name] = {}
            self._save_collection()
            self.data_changed.emit()
    def toggle_quality(self, fish_name: str, quality: str):
        """切换某品质的收集状态"""
        if self.is_collected(fish_name, quality):
            self.mark_uncaught(fish_name, quality)
        else:
            self.mark_caught(fish_name, quality, 0)
    def get_progress(self) -> tuple:
        """\n        获取收集进度（仅计算可显示的鱼类）\n        返回: (已收集鱼类数, 总鱼类数, 已收集总品质数, 总可收集品质数)\n        """
        visible_fish = [f for f in self._fish_data if f.get('show_in_pokedex', True)]
        total_fish = len(visible_fish)
        collected_fish = 0
        total_qualities = total_fish * len(QUALITIES)
        collected_qualities_total = 0
        for fish in visible_fish:
            name = fish.get('name', '')
            status = self.get_collection_status(name)
            q_count = sum((1 for v in status.values() if v is not None))
            if q_count > 0:
                collected_fish += 1
            collected_qualities_total += q_count
        return (collected_fish, total_fish, collected_qualities_total, total_qualities)
    def get_fish_collected_count(self, fish_name: str) -> int:
        """获取某鱼已收集的品质数量"""
        status = self.get_collection_status(fish_name)
        return sum((1 for v in status.values() if v is not None))
    @staticmethod
    def get_current_game_time() -> str:
        """\n        获取当前游戏时段\n        对应关系 (每小时分钟数):\n        00-10: 凌晨\n        10-20: 清晨\n        20-30: 上午\n        30-40: 下午\n        40-50: 黄昏\n        50-00: 深夜\n        """
        minute = datetime.now().minute
        if 0 <= minute < 10:
            return '凌晨'
        else:
            if 10 <= minute < 20:
                return '清晨'
            else:
                if 20 <= minute < 30:
                    return '上午'
                else:
                    if 30 <= minute < 40:
                        return '下午'
                    else:
                        if 40 <= minute < 50:
                                return '黄昏'
                        else:
                            return '深夜'
    @staticmethod
    def get_next_game_time(current_time: Optional[str]=None) -> str:
        """获取下一个游戏时段。"""
        current_time = current_time or Pokedex.get_current_game_time()
        if current_time not in TIME_ORDER:
            return TIME_ORDER[0]
        else:
            index = TIME_ORDER.index(current_time)
            return TIME_ORDER[(index + 1) % len(TIME_ORDER)]
    @staticmethod
    def detect_current_weather() -> Optional[str]:
        """\n        通过模板匹配识别当前游戏天气（单次截图）\n        Returns:\n            天气名称（晴天/雾天/小雨/大雨）或 None\n        """
        from src.vision import vision
        import cv2
        try:
            has_game_window = cfg.update_game_window()
            if not has_game_window or cfg.game_hwnd is None or cfg.screen_width <= 0 or (cfg.screen_height <= 0):
                return None
            weather_types = ['晴天', '雾天', '小雨', '大雨']
            region = cfg.get_rect('weather_icon')
            screenshot = vision.screenshot(region)
            if screenshot is None:
                return None
            if len(screenshot.shape) == 3 and screenshot.shape[2] == 4:
                screenshot_bgr = cv2.cvtColor(screenshot, cv2.COLOR_BGRA2BGR)
            else:
                screenshot_bgr = screenshot
            best_score = float('inf')
            best_weather = None
            TEMPLATE_BASE_HEIGHT = 1080
            tmpl_scale = cfg.screen_height / TEMPLATE_BASE_HEIGHT
            if abs(tmpl_scale - 1.0) > 0.01:
                up_w = max(1, int(screenshot_bgr.shape[1] / tmpl_scale))
                up_h = max(1, int(screenshot_bgr.shape[0] / tmpl_scale))
                match_img = cv2.resize(screenshot_bgr, (up_w, up_h), interpolation=cv2.INTER_LINEAR)
            else:
                match_img = screenshot_bgr
            vision.template_service._ensure_loaded()
            for weather in weather_types:
                template_name = f'wg_{weather}'
                template = vision.raw_templates.get(template_name)
                if template is None:
                    continue
                t_h, t_w = template.shape[:2]
                s_h, s_w = match_img.shape[:2]
                if t_h > s_h or t_w > s_w:
                    continue
                if len(template.shape) == 3 and template.shape[2] == 4:
                    tmpl_bgr = template[:, :, :3]
                    mask = template[:, :, 3]
                    mask_3ch = cv2.merge([mask, mask, mask])
                    result = cv2.matchTemplate(match_img, tmpl_bgr, cv2.TM_SQDIFF_NORMED, mask=mask_3ch)
                else:
                    if len(template.shape) == 2:
                        tmpl_bgr = cv2.cvtColor(template, cv2.COLOR_GRAY2BGR)
                    else:
                        tmpl_bgr = template
                    result = cv2.matchTemplate(match_img, tmpl_bgr, cv2.TM_SQDIFF_NORMED)
                min_val, _, _, _ = cv2.minMaxLoc(result)
                if min_val < best_score:
                    best_score = min_val
                    best_weather = weather
            if best_score <= 0.4:
                return best_weather
            return None
        except Exception as e:
            print(f'[Pokedex] 天气识别失败: {e}')
            return None
    def get_filter_options(self) -> Dict[str, List[str]]:
        """获取所有筛选选项的动态列表"""
        options = {'weather': set(), 'location': set(), 'season': set(), 'rarity_level': set()}
        for fish in self._fish_data:
            if fish.get('show_in_pokedex', True):
                rarity_level = self._parse_rarity_level(fish.get('rarity_level'))
                if rarity_level is not None:
                    options['rarity_level'].add(rarity_level)
                for loc in fish.get('locations', []):
                    raw_loc = loc.get('location', '')
                    loc_list = raw_loc if isinstance(raw_loc, list) else [raw_loc] if raw_loc else []
                    for location_name in loc_list:
                        options['location'].add(location_name)
                    for cond in loc.get('conditions', []):
                        for w in cond.get('weather', []):
                            options['weather'].add(w)
                        for s in cond.get('season', []):
                            options['season'].add(s)
        season_order = ['春季', '夏季', '秋季', '冬季']
        sorted_season = sorted(list(options['season']), key=lambda x: season_order.index(x) if x in season_order else 99)
        return {'weather': sorted(list(options['weather'])), 'location': sorted(list(options['location'])), 'season': sorted_season, 'rarity_level': [f'{level}级' for level in sorted(options['rarity_level'])]}
    def filter_fish_multi(self, fish_list: List[Dict], criteria: Dict[str, List[str]]) -> List[Dict]:
        """\n        多条件组合筛选\n        criteria 结构: {\n            "time": ["凌晨", "清晨"...],\n            "weather": ["晴天", ...],\n            "location": ["岸边", ...],\n            "type": ["路亚轻竿"],\n            "season": ["春季"],\n            "collection": ["collected", "uncollected", "all_collected"]\n        }\n        逻辑:\n        1. 类别内为 OR (如选中 晴天 或 多云 -> 显示任意一种)\n        2. 类别间为 AND (如 晴天 且 岸边 -> 必须同时满足)\n        """
        if not criteria:
            return fish_list
        result = []
        target_locs = set(criteria.get('location', []) or [])
        target_times = set(criteria.get('time', []) or [])
        target_weathers = set(criteria.get('weather', []) or [])
        target_seasons = set(criteria.get('season', []) or [])
        target_rarity_levels = {level for level in (self._parse_rarity_level(value) for value in criteria.get('rarity_level', []) or []) if level is not None}
        for fish in fish_list:
            is_match = True
            if criteria.get('type') and fish.get('type') not in criteria['type']:
                is_match = False
            if is_match and target_rarity_levels:
                fish_rarity_level = self._parse_rarity_level(fish.get('rarity_level'))
                if fish_rarity_level not in target_rarity_levels:
                    is_match = False
            if is_match and any([target_locs, target_times, target_weathers, target_seasons]):
                location_match_found = False
                for loc in fish.get('locations', []):
                    raw_loc = loc.get('location', '')
                    loc_list = raw_loc if isinstance(raw_loc, list) else [raw_loc] if raw_loc else []
                    if target_locs and not any((location_name in target_locs for location_name in loc_list)):
                        continue
                    condition_match_found = False
                    for cond in loc.get('conditions', []):
                        if target_times:
                            fish_times = set(cond.get('time_of_day', []))
                            if not fish_times.intersection(target_times):
                                continue
                        if target_weathers:
                            fish_weathers = set(cond.get('weather', []))
                            if not fish_weathers.intersection(target_weathers):
                                continue
                        if target_seasons:
                            fish_seasons = set(cond.get('season', []))
                            if not fish_seasons.intersection(target_seasons):
                                continue
                        condition_match_found = True
                        break
                    if condition_match_found:
                        location_match_found = True
                        break
                if not location_match_found:
                    is_match = False
            if is_match:
                coll_criteria = criteria.get('collection', []) or []
                if coll_criteria:
                    status = self.get_collection_status(fish.get('name'))
                    collected_count = sum((1 for v in status.values() if v is not None))
                    is_full = collected_count == len(QUALITIES)
                    is_any = collected_count > 0
                    if 'hide_completed' in coll_criteria and is_full:
                        is_match = False
                    if 'only_uncaught' in coll_criteria and is_any:
                        is_match = False
            if is_match:
                result.append(fish)
        return result
    def filter_by_time(self, fish_list: List[Dict], time_period: str) -> List[Dict]:
        """\n        兼容保留：筛选在该时段出没的鱼类\n        """
        if not time_period:
            return fish_list
        else:
            return self.filter_fish_multi(fish_list, {'time': [time_period]})
    def sort_fish(self, fish_list: List[Dict], sort_key: str, reverse: bool=False) -> List[Dict]:
        """\n        对鱼类列表进行排序\n        :param fish_list: 待排序列表\n        :param sort_key: 排序键 (\'default\', \'name\', \'progress\', \'weight\')\n        :param reverse: 是否倒序\n        """
        if sort_key == 'name':
            return sorted(fish_list, key=lambda x: cfg.get_fish_display_name(x.get('name', '')), reverse=reverse)
        else:
            if sort_key == 'progress':
                weight_map = {'传奇': 16, '史诗': 8, '稀有': 4, '非凡': 2, '标准': 1}
                def get_uncollected_score(fish):
                    name = fish.get('name', '')
                    status = self.get_collection_status(name)
                    score = 0
                    for q, w in weight_map.items():
                        if status.get(q) is None:
                            score += w
                    return score
                return sorted(fish_list, key=lambda f: -get_uncollected_score(f), reverse=reverse)
            else:
                if sort_key == 'weight':
                    def get_max_weight(fish):
                        status = self.get_collection_status(fish.get('name', ''))
                        weights = [w for w in status.values() if w is not None]
                        return max(weights) if weights else 0
                    return sorted(fish_list, key=get_max_weight, reverse=reverse)
                else:
                    if reverse:
                        return list(reversed(fish_list))
                    else:
                        return fish_list
pokedex = Pokedex()
