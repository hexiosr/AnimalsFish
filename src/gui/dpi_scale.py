# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\gui\\dpi_scale.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

from __future__ import annotations
global _scale_factor
global _is_initialized
from PySide6.QtWidgets import QApplication
_scale_factor = 1.0
_is_initialized = False
BASELINE_W = 1707
BASELINE_H = 960
def init_scale(app: QApplication | None=None) -> None:
    """Initialize the shared UI scale factor once."""
    global _scale_factor
    global _is_initialized
    if _is_initialized:
        return
    else:
        app = app or QApplication.instance()
        if app is None:
            return
        else:
            screen = app.primaryScreen()
            if screen is None:
                _is_initialized = True
                return
            else:
                available = screen.availableGeometry()
                scale_w = available.width() / BASELINE_W
                scale_h = available.height() / BASELINE_H
                raw_factor = min(scale_w, scale_h)
                factor = raw_factor ** 0.5 if raw_factor < 1 else raw_factor
                _scale_factor = max(0.9, min(factor, 1.15))
                _is_initialized = True
def s(px: int) -> int:
    """Scale an integer pixel value."""
    return max(1, int(round(px * _scale_factor)))
def sf(px: float) -> float:
    """Scale a float pixel value."""
    return px * _scale_factor