# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\configs\\game_config.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

"""\n游戏相关配置\n包含游戏窗口、鱼饵、按钮位置等游戏相关的配置\n"""
class GameConfig:
    """游戏配置类"""
    def __init__(self):
        self.game_window_titles = ['猛兽派对', '猛獸派對', 'Party Animals']
        self.game_hwnd = None
        self.current_bait = '蔓越莓'
        self.BAIT_CROP_WIDTH1_BASE = 15
        self.BTN_JIASHI_NO = (1175, 778)
        self.BTN_JIASHI_YES = (1390, 778)
