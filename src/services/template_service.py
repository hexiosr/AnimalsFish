# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\services\\template_service.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

"""\n模板管理和匹配服务\n负责模板加载、动态缩放和各种模板匹配功能\n"""
import cv2
import numpy as np
import os
from src.config import cfg
class TemplateService:
    """模板管理和匹配服务类"""
    MUSHROOM_ACORN_MARGIN = 0.08
    MUSHROOM_CONFIRM_SCORE = 0.82
    def __init__(self, screenshot_service):
        """\n        初始化模板服务\n\n        Args:\n            screenshot_service: ScreenshotService 实例\n        """
        self.screenshot_service = screenshot_service
        self.templates = {}
        self.raw_templates = {}
        self._loaded = False
        self._last_scale = None
        self._last_ui_scale_mode = None
    def _maybe_detect_ui_scale_mode(self):
        """如果尚未检测 UI 缩放模式，则执行一次自动检测。"""
        if cfg.coordinate_service._ui_scale_mode is None and self.raw_templates:
                cfg.coordinate_service.detect_ui_scale_mode(self.screenshot_service, self.raw_templates)
    def _ensure_loaded(self):
        """确保模板已加载，并在缩放或检测模式变化时重新缩放"""
        if not self._loaded:
            self.load_templates()
            self._loaded = True
            self._maybe_detect_ui_scale_mode()
            self._last_scale = (cfg.scale_x, cfg.scale_y)
            self._last_ui_scale_mode = cfg.coordinate_service.ui_scale_mode
            return
        else:
            current_scale = (cfg.scale_x, cfg.scale_y)
            if cfg.coordinate_service._ui_scale_mode is None:
                self._maybe_detect_ui_scale_mode()
            current_mode = cfg.coordinate_service.ui_scale_mode
            if self._last_scale != current_scale or self._last_ui_scale_mode != current_mode:
                self._rescale_templates()
                self._last_scale = current_scale
                self._last_ui_scale_mode = current_mode
    @staticmethod
    def _base_aspect_ratio():
        return cfg.BASE_SCREEN_WIDTH / cfg.BASE_SCREEN_HEIGHT
    def _horizontal_template_scale(self):
        """返回水平方向模板缩放因子，使用 coordinate_service 的检测结果。"""
        return cfg.scale_h
    def load_templates(self):
        """从磁盘加载 PNG 模板"""
        resources_path = cfg._get_base_path() / 'resources'
        for filename in os.listdir(resources_path):
            if filename.endswith('.png'):
                file_path = os.path.join(resources_path, filename)
                img = cv2.imdecode(np.fromfile(file_path, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
                if img is not None:
                    template_name = os.path.splitext(filename)[0]
                    self.raw_templates[template_name] = img
        weather_path = resources_path / 'weather'
        if weather_path.exists():
            for filename in os.listdir(weather_path):
                if filename.endswith('.png'):
                    file_path = os.path.join(weather_path, filename)
                    img = cv2.imdecode(np.fromfile(file_path, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
                    if img is not None:
                        template_name = 'weather_' + os.path.splitext(filename)[0]
                        self.raw_templates[template_name] = img
        weather_game_path = resources_path / 'weather_game'
        if weather_game_path.exists():
            for filename in os.listdir(weather_game_path):
                if filename.endswith('.png'):
                    file_path = os.path.join(weather_game_path, filename)
                    img = cv2.imdecode(np.fromfile(file_path, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
                    if img is not None:
                        template_name = 'wg_' + os.path.splitext(filename)[0]
                        self.raw_templates[template_name] = img
        self._rescale_templates()
    def _rescale_templates(self):
        """基于当前 cfg.scale_x / cfg.scale_y 重新缩放所有模板。\n        带鱼屏（超宽屏）下游戏 UI 在水平和垂直方向有不同缩放比例，\n        模板宽度按 scale_x 缩放，高度按 scale_y 缩放，以匹配实际游戏画面。\n        """
        self.templates.clear()
        scale_x = self._horizontal_template_scale()
        scale_y = cfg.scale_y
        for name, raw_img in self.raw_templates.items():
            if scale_x != 1.0 or scale_y != 1.0:
                width = max(int(raw_img.shape[1] * scale_x), 1)
                height = max(int(raw_img.shape[0] * scale_y), 1)
                interpolation = cv2.INTER_LINEAR if scale_x >= 1.0 or scale_y >= 1.0 else cv2.INTER_AREA
                img = cv2.resize(raw_img, (width, height), interpolation=interpolation)
            else:
                img = raw_img.copy()
            self.templates[name] = img
    def find_template(self, template_name, region=None, threshold=0.8):
        """\n        基础模板匹配\n\n        Args:\n            template_name: 模板名称\n            region: 搜索区域\n            threshold: 匹配阈值\n\n        Returns:\n            (center_x, center_y) 或 None\n        """
        self._ensure_loaded()
        screenshot = self.screenshot_service.screenshot(region)
        template = self.templates.get(template_name)
        if template is None:
            raise ValueError(f'Template \'{template_name}\' not found.')
        else:
            t_h, t_w = template.shape[:2]
            s_h, s_w = screenshot.shape[:2]
            if t_h > s_h or t_w > s_w:
                return None
            else:
                if len(template.shape) == 3:
                    if template.shape[2] == 4:
                        mask = template[:, :, 3]
                        template = template[:, :, :3]
                        result = cv2.matchTemplate(screenshot, template, cv2.TM_CCORR_NORMED, mask=mask)
                    else:
                        result = cv2.matchTemplate(screenshot, template, cv2.TM_CCOEFF_NORMED)
                else:
                    gray_screenshot = cv2.cvtColor(screenshot, cv2.COLOR_BGR2GRAY)
                    result = cv2.matchTemplate(gray_screenshot, template, cv2.TM_CCOEFF_NORMED)
                min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
                if max_val >= threshold:
                    template_w = template.shape[1]
                    template_h = template.shape[0]
                    center_x = max_loc[0] + template_w // 2
                    center_y = max_loc[1] + template_h // 2
                    return (center_x, center_y)
    def find_template_in_image(self, template_name, image, threshold=0.8):
        """\n        在给定图像中查找模板（多尺度匹配）\n\n        Returns:\n            (center_x, center_y, width, height) 或 None\n        """
        self._ensure_loaded()
        raw_template = self.raw_templates.get(template_name)
        if raw_template is None:
            return
        else:
            gray_image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            best_score = (-1)
            best_loc = None
            best_size = None
            for scale in [0.5, 0.75, 1.0, 1.25, 1.5, cfg.scale]:
                w = int(raw_template.shape[1] * scale)
                h = int(raw_template.shape[0] * scale)
                w = max(w, 1)
                h = max(h, 1)
                if w > gray_image.shape[1] or h > gray_image.shape[0]:
                    continue
                else:
                    resized_t = cv2.resize(raw_template, (w, h), interpolation=cv2.INTER_LINEAR)
                    if len(resized_t.shape) == 3:
                        resized_t_gray = cv2.cvtColor(resized_t, cv2.COLOR_BGR2GRAY)
                    else:
                        resized_t_gray = resized_t
                    result = cv2.matchTemplate(gray_image, resized_t_gray, cv2.TM_CCOEFF_NORMED)
                    min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
                    if max_val > best_score:
                        best_score = max_val
                        best_loc = max_loc
                        best_size = (w, h)
            if abs(cfg.scale_h - cfg.scale_y) > 0.01:
                w = max(int(raw_template.shape[1] * cfg.scale_h), 1)
                h = max(int(raw_template.shape[0] * cfg.scale_y), 1)
                if w <= gray_image.shape[1] and h <= gray_image.shape[0]:
                        resized_t = cv2.resize(raw_template, (w, h), interpolation=cv2.INTER_LINEAR)
                        if len(resized_t.shape) == 3:
                            resized_t_gray = cv2.cvtColor(resized_t, cv2.COLOR_BGR2GRAY)
                        else:
                            resized_t_gray = resized_t
                        result = cv2.matchTemplate(gray_image, resized_t_gray, cv2.TM_CCOEFF_NORMED)
                        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
                        if max_val > best_score:
                            best_score = max_val
                            best_loc = max_loc
                            best_size = (w, h)
            if best_score >= threshold and best_loc and best_size:
                center_x = best_loc[0] + best_size[0] // 2
                center_y = best_loc[1] + best_size[1] // 2
                return (center_x, center_y, best_size[0], best_size[1])
            else:
                return None
    def find_template_popup(self, template_name, region=None, threshold=0.8):
        """\n        弹窗专用模板匹配（使用 popup_scale）\n\n        Returns:\n            (center_x, center_y) 或 None\n        """
        self._ensure_loaded()
        screenshot = self.screenshot_service.screenshot(region)
        raw_template = self.raw_templates.get(template_name)
        if raw_template is None:
            raise ValueError(f'Template \'{template_name}\' not found.')
        else:
            popup_scale = min(cfg.scale_x, cfg.scale_y)
            if popup_scale != 1.0:
                width = int(raw_template.shape[1] * popup_scale)
                height = int(raw_template.shape[0] * popup_scale)
                width = max(width, 1)
                height = max(height, 1)
                template = cv2.resize(raw_template, (width, height), interpolation=cv2.INTER_AREA)
            else:
                template = raw_template
            t_h, t_w = template.shape[:2]
            s_h, s_w = screenshot.shape[:2]
            if t_h > s_h or t_w > s_w:
                return None
            else:
                if len(template.shape) == 3:
                    if template.shape[2] == 4:
                        mask = template[:, :, 3]
                        template = template[:, :, :3]
                        result = cv2.matchTemplate(screenshot, template, cv2.TM_CCORR_NORMED, mask=mask)
                    else:
                        result = cv2.matchTemplate(screenshot, template, cv2.TM_CCOEFF_NORMED)
                else:
                    gray_screenshot = cv2.cvtColor(screenshot, cv2.COLOR_BGR2GRAY)
                    result = cv2.matchTemplate(gray_screenshot, template, cv2.TM_CCOEFF_NORMED)
                min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
                if max_val >= threshold:
                    template_w = template.shape[1]
                    template_h = template.shape[0]
                    center_x = max_loc[0] + template_w // 2
                    center_y = max_loc[1] + template_h // 2
                    return (center_x, center_y)
    def find_template_with_score(self, template_name, region=None):
        """\n        返回模板匹配的分数和位置\n\n        Returns:\n            (score, (x, y)) 或 None\n        """
        self._ensure_loaded()
        screenshot = self.screenshot_service.screenshot(region)
        template = self.templates.get(template_name)
        if template is None:
            return
        else:
            t_h, t_w = template.shape[:2]
            s_h, s_w = screenshot.shape[:2]
            if t_h > s_h or t_w > s_w:
                return None
            else:
                if len(template.shape) == 3:
                    if template.shape[2] == 4:
                        mask = template[:, :, 3]
                        template = template[:, :, :3]
                        result = cv2.matchTemplate(screenshot, template, cv2.TM_CCORR_NORMED, mask=mask)
                    else:
                        result = cv2.matchTemplate(screenshot, template, cv2.TM_CCOEFF_NORMED)
                else:
                    gray_screenshot = cv2.cvtColor(screenshot, cv2.COLOR_BGR2GRAY)
                    result = cv2.matchTemplate(gray_screenshot, template, cv2.TM_CCOEFF_NORMED)
                min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
                template_w = template.shape[1]
                template_h = template.shape[0]
                center_x = max_loc[0] + template_w // 2
                center_y = max_loc[1] + template_h // 2
                return (max_val, (center_x, center_y))
