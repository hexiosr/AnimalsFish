# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\gui\\components\\__init__.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

# ***<module>: Failure detected at line number 8 and instruction offset 118: Different bytecode
from importlib import import_module
from PySide6.QtGui import QColor
QUALITY_COLORS = {'标准': (QColor('#606060'), QColor('#D0D0D0')), '非凡': (QColor('#1E9E00'), QColor('#2ECC71')), '稀有': (QColor('#007ACC'), QColor('#3498DB')), '史诗': (QColor('#8A2BE2'), QColor('#9B59B6')), '传奇': (QColor('#FF8C00'), QColor('#F39C12')), '传说': (QColor('#606060'), QColor('#D0D0D0')), '標準': (QColor('#FF8C00'), QColor('#F39C12')), '史詩': (QColor('#FF8C00'), QColor('#F39C12')), '稀少': (QColor('#FF8C00'), QColor('#F39C12')), '傳奇': (QColor('#FF8C00'), QColor('#F39C12')), '傳說': (QColor('#FF8C00'), QColor('#F39C12'))}
_COMPONENT_EXPORTS = {'BannerWidget': ('src.gui.components.banner_widget', 'BannerWidget'), 'KeyBindingWidget': ('src.gui.components.key_binding_widget', 'KeyBindingWidget'), 'LogWidget': ('src.gui.components.log_widget', 'LogWidget')}
__all__ = ['BannerWidget', 'KeyBindingWidget', 'LogWidget', 'QUALITY_COLORS']
def __getattr__(name):
    if name not in _COMPONENT_EXPORTS:
        raise AttributeError(f'module {__name__!r} has no attribute {name!r}')
    else:
        module_name, attr_name = _COMPONENT_EXPORTS[name]
        module = import_module(module_name)
        value = getattr(module, attr_name)
        globals()[name] = value
        return value