# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\services\\vision_utils_service.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

"""\n视觉工具服务\n负责 OCR、颜色检测和调试绘图功能\n"""
import math
import cv2
import numpy as np
from rapidocr_onnxruntime import RapidOCR
from src.config import cfg
class VisionUtilsService:
    """视觉工具服务类"""
    def __init__(self, screenshot_service):
        """\n        初始化视觉工具服务\n\n        Args:\n            screenshot_service: ScreenshotService 实例\n        """
        self.screenshot_service = screenshot_service
        self._ocr = None
    @property
    def ocr(self):
        if self._ocr is None:
            self._ocr = RapidOCR()
        return self._ocr
    def find_text_position(self, text, region=None):
        """\n        使用 OCR 检测文字位置\n\n        Returns:\n            (x, y): 中心坐标，或 None\n        """
        screenshot = self.screenshot_service.screenshot(region=region)
        result, _ = self.ocr(screenshot)
        if result is None:
            return
        else:
            for item in result:
                detected_text = item[1]
                if text in detected_text:
                    box = item[0]
                    center_x = int((box[0][0] + box[2][0]) / 2)
                    center_y = int((box[0][1] + box[2][1]) / 2)
                    if region:
                        center_x += region[0]
                        center_y += region[1]
                    print(f'[OCR] 找到文字 \'{text}\' 在位置: ({center_x}, {center_y})')
                    return (center_x, center_y)
    def ocr_text_detection(self, image):
        """使用 OCR 识别图像中的文字"""
        if image is None or image.size == 0:
            return None
        else:
            return self.ocr(image)
    def detect_star_color(self, image):
        """识别星星外围背景色（品质颜色）"""
        if image is None or image.size == 0:
            return None
        else:
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            color_ranges = {'gray': ([0, 0, 50], [180, 50, 210]), 'green': ([35, 100, 150], [55, 200, 255]), 'blue': ([95, 100, 200], [115, 200, 255]), 'purple': ([130, 100, 200], [150, 200, 255]), 'yellow': ([15, 150, 200], [30, 255, 255])}
            priority_order = ['yellow', 'purple', 'blue', 'green', 'gray']
            pixel_counts = {}
            for color in priority_order:
                lower, upper = color_ranges[color]
                mask = cv2.inRange(hsv, np.array(lower), np.array(upper))
                pixel_count = cv2.countNonZero(mask)
                pixel_counts[color] = pixel_count
            print(f'[颜色检测] 像素统计: {pixel_counts}')
            sorted_counts = sorted(pixel_counts.items(), key=lambda x: x[1], reverse=True)
            max_color, max_pixels = sorted_counts[0]
            second_max_pixels = sorted_counts[1][1] if len(sorted_counts) > 1 else 0
            if max_pixels < 10:
                print(f'[颜色检测] 像素数太少({max_pixels})，判定为无星星')
                return
            else:
                if max_color == 'gray':
                    purple_pixels = pixel_counts.get('purple', 0)
                    yellow_pixels = pixel_counts.get('yellow', 0)
                    if purple_pixels > max_pixels * 0.2 and purple_pixels > 15:
                        print(f'[颜色检测] 灰色误判修正: 检测到紫色像素{purple_pixels}，修正为purple')
                        max_color = 'purple'
                        max_pixels = purple_pixels
                    else:
                        if yellow_pixels > max_pixels * 0.2 and yellow_pixels > 15:
                                print(f'[颜色检测] 灰色误判修正: 检测到黄色像素{yellow_pixels}，修正为yellow')
                                max_color = 'yellow'
                                max_pixels = yellow_pixels
                if max_color in ['purple', 'yellow']:
                    required_ratio = 3.0
                    if second_max_pixels > 0 and max_pixels < second_max_pixels * required_ratio:
                        print(f'[颜色检测] 高品质({max_color})置信度不足: {max_pixels} < {second_max_pixels} * {required_ratio}')
                        return
                    else:
                        if max_pixels < 30:
                            print(f'[颜色检测] 高品质({max_color})像素数不足: {max_pixels} < 30')
                            return
                else:
                    if second_max_pixels > 0 and max_pixels < second_max_pixels * 2:
                        print(f'[颜色检测] 置信度不足: {max_pixels} < {second_max_pixels} * 2')
                        return
                print(f'[颜色检测] 识别为: {max_color} (像素数: {max_pixels})')
                return max_color
    @staticmethod
    def _normalize_radius_range(raw_range, default_range):
        if not isinstance(raw_range, (list, tuple)) or len(raw_range) < 2:
            return [float(default_range[0]), float(default_range[1])]
        else:
            start = float(raw_range[0])
            end = float(raw_range[1])
            if start > end:
                start, end = (end, start)
            return [start, end]
    @staticmethod
    def _find_min_red_danger_angle(red_mask, dist_sq, cx, cy, min_dist_sq, max_dist_sq):
        if red_mask is None or red_mask.size == 0:
            return 360.0
        filtered_mask = red_mask.copy()
        filtered_mask[(dist_sq < min_dist_sq) | (dist_sq > max_dist_sq)] = 0
        red_points = cv2.findNonZero(filtered_mask)
        if red_points is None:
            return 360.0
        red_min_angle = 360.0
        points = red_points[::10] if len(red_points) > 500 else red_points
        for point in points:
            px, py = point[0]
            angle = math.degrees(math.atan2(py - cy, px - cx)) % 360.0
            if 270.0 <= angle < red_min_angle:
                red_min_angle = angle
        return red_min_angle
    def get_tension_status(self, draw_on_img=None):
        """识别张力条指针位置以及与危险区的角度距离。"""
        region_rect = cfg.get_rect('tension_bar')
        if not region_rect:
            return ('unknown', (-999.0), (-999.0))
        rx, ry, rw, rh = region_rect
        crop = None
        if draw_on_img is not None:
            img_h, img_w = draw_on_img.shape[:2]
            if abs(img_w - rw) < 20 and abs(img_h - rh) < 20:
                crop = draw_on_img
                rx = 0
                ry = 0
            elif img_w >= rx + rw and img_h >= ry + rh:
                crop = draw_on_img[ry:ry + rh, rx:rx + rw]
        if crop is None:
            crop = self.screenshot_service.screenshot(region=region_rect)
        if crop is None or crop.size == 0:
            return ('unknown', (-999.0), (-999.0))
        try:
            hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
            cx = int(rw * 0.5)
            cy = int(rw * float(getattr(cfg, 'tension_center_y_ratio', 0.53)))
            radius_range = self._normalize_radius_range(getattr(cfg, 'tension_radius_range', [0.35, 0.48]), [0.35, 0.48])
            min_radius = float(radius_range[0]) * rw
            max_radius = float(radius_range[1]) * rw
            min_dist_sq = min_radius ** 2
            max_dist_sq = max_radius ** 2
            y_indices, x_indices = np.indices(hsv.shape[:2])
            dist_sq = (x_indices - cx) ** 2 + (y_indices - cy) ** 2
            red_mask1 = cv2.inRange(hsv, np.array([0, 100, 100]), np.array([10, 255, 255]))
            red_mask2 = cv2.inRange(hsv, np.array([160, 100, 100]), np.array([180, 255, 255]))
            red_mask = cv2.bitwise_or(red_mask1, red_mask2)
            red_mask_right = red_mask.copy()
            red_mask_right[:, :int(rw * 0.45)] = 0
            red_min_angle = self._find_min_red_danger_angle(red_mask_right, dist_sq, cx, cy, min_dist_sq, max_dist_sq)
            configured_pointer_ranges = getattr(cfg, 'pointer_hsv_ranges', [[[10, 190, 230], [30, 255, 255]]])
            fallback_pointer_ranges = [[[10, 80, 180], [40, 255, 255]]]
            pointer_mask = np.zeros(hsv.shape[:2], dtype=np.uint8)
            pointer_points = None
            for candidate_ranges in [configured_pointer_ranges, fallback_pointer_ranges]:
                pointer_mask = np.zeros(hsv.shape[:2], dtype=np.uint8)
                for range_pair in candidate_ranges:
                    if not isinstance(range_pair, (list, tuple)) or len(range_pair) < 2:
                        continue
                    else:
                        lower, upper = range_pair
                        current = cv2.inRange(hsv, np.array(lower, dtype=np.uint8), np.array(upper, dtype=np.uint8))
                        pointer_mask = cv2.bitwise_or(pointer_mask, current)
                pointer_mask[(dist_sq < min_dist_sq) | (dist_sq > max_dist_sq)] = 0
                pointer_points = cv2.findNonZero(pointer_mask)
                if pointer_points is not None and len(pointer_points) > 5:
                    break
            pointer_pos = None
            pointer_angle = None
            if pointer_points is not None and len(pointer_points) > 5:
                moments = cv2.moments(pointer_mask, True)
                if moments['m00']:
                    px = int(moments['m10'] / moments['m00'])
                    py = int(moments['m01'] / moments['m00'])
                    pointer_pos = (px, py)
                    pointer_angle = math.degrees(math.atan2(py - cy, px - cx)) % 360.0
            status = 'unknown'
            angle_dist = (-999.0)
            critical_deg = float(getattr(cfg, 'tension_critical_deg', 16.0))
            if pointer_angle is not None and red_min_angle < 360.0:
                angle_dist = red_min_angle - pointer_angle
                status = 'critical' if angle_dist < critical_deg else 'safe'
            if draw_on_img is not None:
                draw_radius = int((min_radius + max_radius) / 2.0)
                cv2.circle(draw_on_img, (rx + cx, ry + cy), 5, (255, 0, 255), (-1))
                if red_min_angle < 360.0:
                    red_rad = math.radians(red_min_angle)
                    cv2.line(draw_on_img, (rx + cx, ry + cy), (rx + cx + int(draw_radius * math.cos(red_rad)), ry + cy + int(draw_radius * math.sin(red_rad))), (0, 0, 255), 3)
                    critical_rad = math.radians(red_min_angle - critical_deg)
                    cv2.line(draw_on_img, (rx + cx, ry + cy), (rx + cx + int(draw_radius * math.cos(critical_rad)), ry + cy + int(draw_radius * math.sin(critical_rad))), (255, 0, 0), 1)
                if pointer_pos is not None:
                    cv2.circle(draw_on_img, (rx + pointer_pos[0], ry + pointer_pos[1]), 5, (0, 255, 0), (-1))
                    if pointer_angle is not None:
                        pointer_rad = math.radians(pointer_angle)
                        cv2.line(draw_on_img, (rx + cx, ry + cy), (rx + cx + int(draw_radius * math.cos(pointer_rad)), ry + cy + int(draw_radius * math.sin(pointer_rad))), (0, 255, 0), 2)
                info_text = f'Dist:{angle_dist:.1f} {status}' if angle_dist != (-999.0) else status
                cv2.putText(draw_on_img, info_text, (rx + 20, ry + 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            return (status, angle_dist, pointer_angle if pointer_angle is not None else (-999.0))
        except Exception:
            return ('unknown', (-999.0), (-999.0))
    def draw_debug_rects(self, image, config, recognition_results=None):
        """绘制调试矩形和中文标签"""
        # ***<module>.VisionUtilsService.draw_debug_rects: Failure: Different control flow
        print('[DEBUG] Entering draw_debug_rects.')
        print(f'[DEBUG] Received config with {len(config)} items.')
        label_map = {'cast_rod': '抛竿检测', 'cast_rod_ice': '冰钓抛竿', 'wait_bite': '咬钩等待', 'reel_in': '收竿检测', 'bait_count': '鱼饵计数', 'f3_menu': 'F3菜单', 'repair': '修理检测', 'shangyu': '收鱼检测', 'reel_in_star': '收竿判定', 'jiashi_popup': '加时弹窗', 'afk_popup': 'AFK弹窗', 'ocr_area': 'OCR区域', 'tension_bar': '张力条'}
        font_cjk = None
        pil_available = False
        font_load_error = ''
        try:
            from PIL import Image, ImageDraw, ImageFont
            pil_available = True
            try:
                font_cjk = ImageFont.truetype('msyh.ttc', 15)
            except IOError:
                try:
                    font_cjk = ImageFont.truetype('simhei.ttf', 15)
                except IOError:
                    font_load_error = '未找到中文字体(msyh.ttc, simhei.ttf)'
                    font_cjk = ImageFont.load_default()
                else:
                    pass
        except ImportError:
            font_load_error = 'PIL(Pillow)库未安装'
            print('PIL not found, falling back to English labels for debug overlay.')
        if not pil_available:
            cv2.putText(image, font_load_error, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            for name, rect_data in config.items():
                if name == 'scale' or not isinstance(rect_data, list):
                    continue
                else:
                    x, y, w, h = rect_data
                    cv2.rectangle(image, (x, y), (x + w, y + h), (0, 255, 0), 2)
                    cv2.putText(image, name, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
            return image
        else:
            img_pil = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(img_pil, 'RGBA')
            legend_x, legend_y = (10, 10)
            legend_line_height = 20
            legend_width = 350
            legend_content = ['调试图例:']
            if font_load_error:
                legend_content.append(font_load_error)
            if recognition_results:
                legend_content.append('--- 识别结果 ---')
                legend_content.extend(recognition_results)
                legend_content.append('--- 区域坐标 ---')
            rects_for_legend = {k: config[k] for k in label_map if k in config and isinstance(config.get(k), list)}
            legend_content.extend([f'- {label_map[name]}: ({rect[0]},{rect[1]},{rect[2]},{rect[3]})' for name, rect in rects_for_legend.items()])
            legend_height = len(legend_content) * legend_line_height + 10
            draw.rectangle([legend_x, legend_y, legend_x + legend_width, legend_y + legend_height], fill=(0, 0, 0, 128))
            for i, text in enumerate(legend_content):
                draw.text((legend_x + 5, legend_y + 5 + i * legend_line_height), text, font=font_cjk, fill=(255, 255, 255))
            for name, rect_data in config.items():
                if name == 'scale' or not isinstance(rect_data, list):
                    continue
                else:
                    print(f'[DEBUG] Drawing rect: {name} with data {rect_data}')
                    x, y, w, h = rect_data
                    draw.rectangle([x, y, x + w, y + h], outline=(0, 255, 0), width=2)
                    if name == 'bait_count':
                        slice_width = int(cfg.BAIT_CROP_WIDTH1_BASE * cfg.scale_h)
                        slice_width = max(slice_width, 1)
                        draw.rectangle([x, y, x + slice_width, y + h], outline=(255, 0, 0), width=1)
                        draw.rectangle([x + w - slice_width, y, x + w, y + h], outline=(0, 0, 255), width=1)
                        center_start = x + (w - slice_width) // 2
                        draw.rectangle([center_start, y, center_start + slice_width, y + h], outline=(255, 255, 0), width=1)
                    label_text = label_map.get(name, name)
                    try:
                        bbox = draw.textbbox((0, 0), label_text, font=font_cjk)
                        text_w, text_h = (bbox[2] - bbox[0], bbox[3] - bbox[1])
                    except AttributeError:
                        text_w, text_h = draw.textsize(label_text, font=font_cjk)
                    text_x = x
                    text_y = y - text_h - 5
                    if text_y < 0:
                        text_y = y + h + 5
                    draw.rectangle([text_x, text_y, text_x + text_w, text_y + text_h], fill=(0, 0, 0, 128))
                    draw.text((text_x, text_y), label_text, font=font_cjk, fill=(0, 255, 0))
            image[:] = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
            print('[DEBUG] Exiting draw_debug_rects.')
            return image