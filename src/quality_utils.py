# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\quality_utils.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

"""品质归一化工具模块。\n\n将繁体/异体品质统一为简体标准值，供内部逻辑（图鉴、里程、保护鱼等）使用。\n独立模块，无循环依赖风险。\n"""
QUALITIES = ['标准', '非凡', '稀有', '史诗', '传奇']
_QUALITY_NORMALIZE_MAP = {'传说': '传奇', '傳說': '传奇', '傳奇': '传奇', '標準': '标准', '史詩': '史诗', '稀少': '稀有'}
def normalize_quality(quality: str) -> str:
    """将品质字符串归一化为标准简体值（用于内部逻辑匹配，不用于显示）。"""
    return _QUALITY_NORMALIZE_MAP.get(quality, quality)