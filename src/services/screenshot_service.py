# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\services\\screenshot_service.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

# NOTE: 反编译伪影已人工修复（screenshot / _save_png_image / capture_first_catch / capture_rarity / _press_f12_screenshot）

"""\n截图服务\n负责线程安全的屏幕截图和特殊截图功能\n"""
from pathlib import Path
import time
import mss
import cv2
import numpy as np
import threading
from src.config import cfg
class ScreenshotService:
    _steam_f12_lock = threading.Lock()
    _last_steam_f12_monotonic = 0.0
    _steam_f12_cooldown_sec = 0.7
    def __init__(self):
        """初始化截图服务"""
        self._screenshot_lock = threading.Lock()
        self._thread_local = threading.local()
    def screenshot(self, region=None):
        """\n        线程安全的屏幕截图\n\n        Args:\n            region: 截图区域 (x, y, width, height)，None 表示截取整个游戏窗口\n\n        Returns:\n            numpy.ndarray: BGR 格式的图像\n        """
        with self._screenshot_lock:
            cfg.update_game_window()
            max_retries = 5
            for attempt in range(max_retries):
                try:
                    if not hasattr(self._thread_local, 'sct') or self._thread_local.sct is None:
                        self._thread_local.sct = mss.mss()
                    if region is None:
                        monitor = {'left': cfg.window_offset_x, 'top': cfg.window_offset_y, 'width': cfg.screen_width, 'height': cfg.screen_height}
                    else:
                        monitor = {'left': region[0] + cfg.window_offset_x, 'top': region[1] + cfg.window_offset_y, 'width': region[2], 'height': region[3]}
                    sct_img = self._thread_local.sct.grab(monitor)
                    img = np.array(sct_img)
                    return cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
                except Exception as e:
                    try:
                        if hasattr(self._thread_local, 'sct') and self._thread_local.sct:
                            self._thread_local.sct.close()
                    except Exception:
                        pass
                    self._thread_local.sct = None
                    if attempt < max_retries - 1:
                        time.sleep(0.1)
                    else:
                        raise e
    @staticmethod
    def _save_png_image(image, filename: Path) -> tuple[bool, str]:
        """将内存中的 BGR 图像保存为 PNG。"""
        try:
            filename.parent.mkdir(parents=True, exist_ok=True)
            success, buffer = cv2.imencode('.png', image)
            if not success:
                return (False, 'cv2.imencode failed')
            buffer.tofile(str(filename))
            return (True, str(filename))
        except Exception as e:
            return (False, str(e))
