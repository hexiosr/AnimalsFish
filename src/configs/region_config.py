# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\configs\\region_config.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

"""\n区域定义配置\n包含游戏中各个检测区域的坐标定义\n"""
class RegionConfig:
    """区域配置类"""
    def __init__(self):
        self.REGIONS = {'cast_rod': {'coords': (1087, 1318, 35, 42), 'anchor': 'bottom_center'}, 'cast_rod_ice': {'coords': (1198, 1318, 35, 42), 'anchor': 'bottom_center'}, 'wait_bite': {'coords': (975, 1318, 35, 42), 'anchor': 'bottom_center'}, 'shangyu': {'coords': (1143, 1313, 25, 28), 'anchor': 'bottom_center'}, 'reel_in_star': {'coords': (1167, 160, 44, 44), 'anchor': 'top_center'}, 'bait_count': {'coords': (2316, 1294, 32, 26), 'anchor': 'bottom_right'}, 'bait_icon': {'coords': (2252, 1291, 91, 90), 'anchor': 'bottom_right'}, 'jiashi_popup': {'coords': (1237, 669, 40, 40), 'anchor': 'center'}, 'afk_popup': {'coords': (1147, 678, 40, 40), 'anchor': 'center'}, 'popup_exclamation': {'coords': (1250, 420, 60, 110), 'anchor': 'center'}, 'ocr_area': {'coords': (915, 75, 725, 150), 'anchor': 'top_center'}, 'tension_bar': {'coords': (1009, 1167, 542, 227), 'anchor': 'bottom_center'}, 'fish_name_tooltip': {'coords': (1819, 400, 235, 132), 'anchor': 'bottom_right'}, 'weather_icon': {'coords': (2430, 45, 75, 70), 'anchor': 'top_right'}}
