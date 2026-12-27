# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\configs\\display_config.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

"""\n显示相关配置\n包含屏幕分辨率、缩放因子等显示相关的配置\n"""
class DisplayConfig:
    """显示配置类"""
    def __init__(self):
        self.BASE_SCREEN_WIDTH = 2560
        self.BASE_SCREEN_HEIGHT = 1440
        self.screen_width = self.BASE_SCREEN_WIDTH
        self.screen_height = self.BASE_SCREEN_HEIGHT
        self.scale_x = 1.0
        self.scale_y = 1.0
        self.scale = 1.0
        self.window_offset_x = 0
        self.window_offset_y = 0