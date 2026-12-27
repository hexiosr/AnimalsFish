# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\services\\coordinate_service.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

"""\n坐标服务\n负责处理屏幕坐标的缩放和锚点计算\n"""
import cv2
import numpy as np
class CoordinateService:
    """坐标服务类"""
    def __init__(self, config):
        """\n        初始化坐标服务\n\n        Args:\n            config: Config 实例引用\n        """
        self.config = config
        self._ui_scale_mode = None
    def recalculate_scale(self):
        """重新计算缩放因子，基于当前 screen_width 和 screen_height。\n        scale_x / scale_y 保留原始比值，实际水平缩放因子由自动检测结果决定。\n        """
        self.config.scale_x = self.config.screen_width / self.config.BASE_SCREEN_WIDTH
        self.config.scale_y = self.config.screen_height / self.config.BASE_SCREEN_HEIGHT
        self.config.scale = self.config.scale_y
    @property
    def ui_scale_mode(self):
        """当前 UI 缩放模式，未检测时默认返回 uniform。"""
        if self._ui_scale_mode is None:
            return 'uniform'
        else:
            return self._ui_scale_mode
    def reset_ui_scale_mode(self):
        """将检测模式置为未检测状态，下次使用模板时会重新检测。"""
        self._ui_scale_mode = None
    def _base_aspect_ratio(self):
        return self.config.BASE_SCREEN_WIDTH / self.config.BASE_SCREEN_HEIGHT
    def _current_aspect_ratio(self):
        if not self.config.screen_height:
            return self._base_aspect_ratio()
        else:
            return self.config.screen_width / self.config.screen_height
    def _horizontal_ui_scale(self):
        """水平方向缩放因子，根据自动检测结果返回 scale_x 或 scale_y。"""
        if self.ui_scale_mode == 'stretch':
            return self.config.scale_x
        else:
            return self.config.scale_y
    def get_top_center_rect(self, coords):
        """\n        Calculates coordinates for a top-center anchored region.\n        水平方向使用 scale_x，垂直方向使用 scale_y，支持带鱼屏非均匀缩放。\n        """
        base_x, base_y, base_w, base_h = coords
        horizontal_scale = self._horizontal_ui_scale()
        base_center_x = base_x + base_w / 2
        offset_from_center_x = base_center_x - self.config.BASE_SCREEN_WIDTH / 2
        new_w = int(base_w * horizontal_scale)
        new_h = int(base_h * self.config.scale_y)
        new_center_x = self.config.screen_width / 2 + offset_from_center_x * horizontal_scale
        new_x = int(new_center_x - new_w / 2)
        new_y = int(base_y * self.config.scale_y)
        return (new_x, new_y, new_w, new_h)
    def get_bottom_center_rect(self, coords):
        """Calculates coordinates for a bottom-center anchored region.\n        水平方向使用 scale_x，垂直方向使用 scale_y，支持带鱼屏非均匀缩放。\n        """
        base_x, base_y, base_w, base_h = coords
        horizontal_scale = self._horizontal_ui_scale()
        base_center_x = base_x + base_w / 2
        offset_from_center_x = base_center_x - self.config.BASE_SCREEN_WIDTH / 2
        offset_from_bottom = self.config.BASE_SCREEN_HEIGHT - base_y
        new_w = int(base_w * horizontal_scale)
        new_h = int(base_h * self.config.scale_y)
        new_center_x = self.config.screen_width / 2 + offset_from_center_x * horizontal_scale
        new_y = int(self.config.screen_height - offset_from_bottom * self.config.scale_y)
        new_x = int(new_center_x - new_w / 2)
        return (new_x, new_y, new_w, new_h)
    def get_top_right_rect(self, coords):
        """Calculates coordinates for a top-right anchored region.\n        水平方向使用 scale_x，垂直方向使用 scale_y，支持带鱼屏非均匀缩放。\n        """
        base_x, base_y, base_w, base_h = coords
        horizontal_scale = self._horizontal_ui_scale()
        offset_from_right = self.config.BASE_SCREEN_WIDTH - base_x
        new_w = int(base_w * horizontal_scale)
        new_h = int(base_h * self.config.scale_y)
        new_x = int(self.config.screen_width - offset_from_right * horizontal_scale)
        new_y = int(base_y * self.config.scale_y)
        return (new_x, new_y, new_w, new_h)
    def get_bottom_right_rect(self, coords):
        """Calculates coordinates for a bottom-right anchored region.\n        水平方向使用 scale_x，垂直方向使用 scale_y，支持带鱼屏非均匀缩放。\n        """
        base_x, base_y, base_w, base_h = coords
        horizontal_scale = self._horizontal_ui_scale()
        offset_from_right = self.config.BASE_SCREEN_WIDTH - base_x
        offset_from_bottom = self.config.BASE_SCREEN_HEIGHT - base_y
        new_w = int(base_w * horizontal_scale)
        new_h = int(base_h * self.config.scale_y)
        new_x = int(self.config.screen_width - offset_from_right * horizontal_scale)
        new_y = int(self.config.screen_height - offset_from_bottom * self.config.scale_y)
        return (new_x, new_y, new_w, new_h)
    def get_bottom_right_pos(self, coords):
        """\n        Calculates coordinates for a bottom-right anchored point (x, y).\n        Uses separate scale_x and scale_y for proper scaling.\n        """
        base_x, base_y = coords
        horizontal_scale = self._horizontal_ui_scale()
        offset_from_right = self.config.BASE_SCREEN_WIDTH - base_x
        offset_from_bottom = self.config.BASE_SCREEN_HEIGHT - base_y
        new_x = int(self.config.screen_width - offset_from_right * horizontal_scale)
        new_y = int(self.config.screen_height - offset_from_bottom * self.config.scale_y)
        return (new_x, new_y)
    def get_top_left_pos(self, coords):
        """\n        Calculates coordinates for a top-left anchored point (x, y).\n        水平方向使用 _horizontal_ui_scale()，垂直方向使用 scale_y，\n        适用于靠左边缘的游戏 UI 按钮（如房间面板按钮）。\n        """
        base_x, base_y = coords
        horizontal_scale = self._horizontal_ui_scale()
        new_x = int(base_x * horizontal_scale)
        new_y = int(base_y * self.config.scale_y)
        return (new_x, new_y)
    def get_center_anchored_rect(self, coords):
        """\n        Calculates coordinates for a center-center anchored region.\n        弹窗 UI 保持宽高比，所以偏移缩放使用 min(scale_x, scale_y)。\n        """
        base_x, base_y, base_w, base_h = coords
        base_center_x = base_x + base_w / 2
        base_center_y = base_y + base_h / 2
        offset_from_center_x = base_center_x - self.config.BASE_SCREEN_WIDTH / 2
        offset_from_center_y = base_center_y - self.config.BASE_SCREEN_HEIGHT / 2
        popup_scale = min(self.config.scale_x, self.config.scale_y)
        new_w = int(base_w * popup_scale)
        new_h = int(base_h * popup_scale)
        new_center_x = self.config.screen_width / 2 + offset_from_center_x * popup_scale
        new_center_y = self.config.screen_height / 2 + offset_from_center_y * popup_scale
        new_x = int(new_center_x - new_w / 2)
        new_y = int(new_center_y - new_h / 2)
        return (new_x, new_y, new_w, new_h)
    def get_center_anchored_pos(self, coords):
        """\n        Calculates coordinates for a center-center anchored point (x, y).\n        弹窗 UI 保持宽高比，所以偏移缩放使用 min(scale_x, scale_y)。\n        """
        base_x, base_y = coords
        offset_from_center_x = base_x - self.config.BASE_SCREEN_WIDTH / 2
        offset_from_center_y = base_y - self.config.BASE_SCREEN_HEIGHT / 2
        popup_scale = min(self.config.scale_x, self.config.scale_y)
        new_x = int(self.config.screen_width / 2 + offset_from_center_x * popup_scale)
        new_y = int(self.config.screen_height / 2 + offset_from_center_y * popup_scale)
        return (new_x, new_y)
    def get_center_anchored_ui_pos(self, coords):
        """\n        计算\"居中锚定\"的游戏 UI 元素坐标（x, y）。\n        与 get_center_anchored_pos 不同，这里水平方向使用自动检测的\n        _horizontal_ui_scale()，垂直方向使用 scale_y，适用于非弹窗的游戏 UI 按钮。\n        """
        base_x, base_y = coords
        offset_from_center_x = base_x - self.config.BASE_SCREEN_WIDTH / 2
        offset_from_center_y = base_y - self.config.BASE_SCREEN_HEIGHT / 2
        h_scale = self._horizontal_ui_scale()
        new_x = int(self.config.screen_width / 2 + offset_from_center_x * h_scale)
        new_y = int(self.config.screen_height / 2 + offset_from_center_y * self.config.scale_y)
        return (new_x, new_y)
    def get_rect(self, name):
        """\n        Calculates the scaled rectangle for a predefined region using an anchor-based dispatcher.\n        """
        if name not in self.config.REGIONS:
            raise KeyError(f'Region \'{name}\' not defined in Config.')
        else:
            region_info = self.config.REGIONS[name]
            coords = region_info['coords']
            anchor_type = region_info.get('anchor', 'default')
            if name == 'bait_count' and self.config.screen_width == 1280 and (self.config.screen_height == 800):
                        x, y, w, h = coords
                        coords = (x, y, w + 23, h)
            dispatcher = {'top_center': self.get_top_center_rect, 'top_right': self.get_top_right_rect, 'bottom_center': self.get_bottom_center_rect, 'bottom_right': self.get_bottom_right_rect, 'center': self.get_center_anchored_rect}
            calculation_method = dispatcher.get(anchor_type)
            if calculation_method:
                return calculation_method(coords)
            else:
                horizontal_scale = self._horizontal_ui_scale()
                x, y, w, h = coords
                scaled_x = int(x * horizontal_scale)
                scaled_y = int(y * self.config.scale_y)
                scaled_w = int(w * horizontal_scale)
                scaled_h = int(h * self.config.scale_y)
                return (scaled_x, scaled_y, scaled_w, scaled_h)
    def detect_ui_scale_mode(self, screenshot_service, raw_templates):
        """自动检测当前游戏画面是拉伸铺满还是统一缩放。\n\n        通过对比天气图标区域在两种缩放模式下的模板匹配得分来决定。\n        默认回退到 uniform（统一缩放），兼容 3.4.2 行为。\n\n        Args:\n            screenshot_service: ScreenshotService 实例\n            raw_templates: 原始模板字典（来自 TemplateService.raw_templates）\n        """
        self._ui_scale_mode = 'uniform'
        if not raw_templates or screenshot_service is None:
            return None
        reference_templates = [name for name in ['wg_晴天', 'wg_小雨', 'wg_大雨', 'wg_雾天'] if name in raw_templates]
        if not reference_templates:
            return None
        region_name = 'weather_icon'
        if region_name not in self.config.REGIONS:
            return None
        try:
            scores = {'stretch': 0.0, 'uniform': 0.0}
            counts = {'stretch': 0, 'uniform': 0}
            for mode, h_scale, v_scale in [('stretch', self.config.scale_x, self.config.scale_y), ('uniform', self.config.scale_y, self.config.scale_y)]:
                self._ui_scale_mode = mode
                region = self._calc_rect_with_scale(region_name, h_scale, v_scale)
                if region[2] <= 0 or region[3] <= 0:
                    continue
                img = screenshot_service.screenshot(region)
                if img is None or img.size == 0:
                    continue
                gray_img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                for template_name in reference_templates:
                    raw_t = raw_templates[template_name]
                    resized = cv2.resize(raw_t, (region[2], region[3]), interpolation=cv2.INTER_LINEAR)
                    if len(resized.shape) == 3:
                        resized_gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
                    else:
                        resized_gray = resized
                    score = self._quick_match_score(gray_img, resized_gray)
                    if score > 0:
                        scores[mode] += score
                        counts[mode] += 1
            if counts['stretch'] > 0 and counts['uniform'] > 0:
                avg_stretch = scores['stretch'] / counts['stretch']
                avg_uniform = scores['uniform'] / counts['uniform']
                if avg_stretch > avg_uniform + 0.05:
                    self._ui_scale_mode = 'stretch'
        except Exception:
            self._ui_scale_mode = 'uniform'
        return self._ui_scale_mode
    def _calc_rect_with_scale(self, region_name, scale_x, scale_y):
        # irreducible cflow, using cdg fallback
        """临时使用指定缩放因子计算某个区域的矩形。"""
        # ***<module>.CoordinateService._calc_rect_with_scale: Failure: Different control flow
        region_info = self.config.REGIONS[region_name]
        coords = region_info['coords']
        anchor_type = region_info.get('anchor', 'default')
        orig_scale_x, orig_scale_y = (self.config.scale_x, self.config.scale_y)
        self.config.scale_x, self.config.scale_y = (scale_x, scale_y)
        dispatcher = {'top_center': self.get_top_center_rect, 'top_right': self.get_top_right_rect, 'bottom_center': self.get_bottom_center_rect, 'bottom_right': self.get_bottom_right_rect, 'center': self.get_center_anchored_rect}
        method = dispatcher.get(anchor_type)
        if method:
            return method(coords)
        else:
            return (int(coords[0] * scale_x), int(coords[1] * scale_y), int(coords[2] * scale_x), int(coords[3] * scale_y))
    @staticmethod
    def _quick_match_score(image_gray, template_gray):
        """对灰度图做模板匹配，返回最大得分（0~1）。"""
        if template_gray.shape[0] > image_gray.shape[0] or template_gray.shape[1] > image_gray.shape[1]:
            return 0.0
        else:
            result = cv2.matchTemplate(image_gray, template_gray, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, _ = cv2.minMaxLoc(result)
            return float(max_val)