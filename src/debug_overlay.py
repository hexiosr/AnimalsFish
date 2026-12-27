# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\debug_overlay.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import os
import cv2
import numpy as np
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
from src.vision import vision
from src.config import cfg
_FONT_CACHE = {}
def _get_font(size=20):
    # ***<module>._get_font: Failure: Different control flow
    if size not in _FONT_CACHE:
        try:
            font_path = str(cfg._get_base_path() / 'resources' / 'fonts' / 'ZCOOLKuaiLe-Regular.ttf')
            _FONT_CACHE[size] = ImageFont.truetype(font_path, size)
        except Exception:
            _FONT_CACHE[size] = ImageFont.load_default()
        return _FONT_CACHE[size]
def _draw_zh_labels(img, labels, font_size=20):
    """在 cv2 图像(BGR)上批量绘制中文标签。labels: [(text, (x,y), (b,g,r)), ...]"""
    pil_img = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(pil_img)
    font = _get_font(font_size)
    for text, (x, y), bgr in labels:
        rgb = (int(bgr[2]), int(bgr[1]), int(bgr[0]))
        draw.text((x, y), text, font=font, fill=rgb)
    return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
def generate_debug_screenshot(show_image=False):
    # irreducible cflow, using cdg fallback
    """\n    Captures screen, draws debug overlays, and saves/shows the image.\n    增强版：显示识别结果和置信度\n    """
    # ***<module>.generate_debug_screenshot: Failure: Compilation Error
    print('Capturing screenshot...')
    screenshot = vision.screenshot()
    debug_config = {}
    for name in cfg.REGIONS.keys():
        try:
            debug_config[name] = list(cfg.get_rect(name))
        except Exception as e:
            print(f'Error calculating rect for {name}: {e}')
    debug_config.pop('tension_bar', None)
    recognition_results = []
    try:
        bait_amount = vision.get_bait_amount()
        recognition_results.append(f"鱼饵数量: {(bait_amount if bait_amount is not None else '无法识别')}")
    except Exception as e:
        recognition_results.append(f'鱼饵数量: 错误 ({e})')
    for template_name in ['F1_grayscale', 'F2_grayscale']:
        for region_name in ['cast_rod', 'cast_rod_ice', 'wait_bite']:
            try:
                region = cfg.get_rect(region_name)
                result = vision.find_template_with_score(template_name, region=region)
                if result:
                    score, pos = result
                    if score >= 0.5:
                        recognition_results.append(f'{region_name}/{template_name}: {score:.2f}')
            except Exception:
                pass
    try:
        star_region = cfg.get_rect('reel_in_star')
        result = vision.find_template_with_score('star_grayscale', region=star_region)
        if result:
            score, pos = result
            recognition_results.append(f'收竿星星: {score:.2f}')
    except Exception:
        pass
    try:
        shangyu_region = cfg.get_rect('shangyu')
        result = vision.find_template_with_score('shangyu_grayscale', region=shangyu_region)
        if result:
            score, pos = result
            recognition_results.append(f'收鱼按钮: {score:.2f}')
    except Exception:
        pass
    try:
        popup_region = cfg.get_rect('popup_exclamation')
        result = vision.find_template_with_score('exclamation_grayscale', region=popup_region)
        if result:
            score, pos = result
            recognition_results.append(f'弹窗感叹号: {score:.2f}')
    except Exception:
        pass
    print('Drawing debug overlay...')
    vision.draw_debug_rects(screenshot, debug_config, recognition_results)
    jiashi_yes_pos = cfg.get_center_anchored_pos(cfg.BTN_JIASHI_YES)
    jiashi_no_pos = cfg.get_center_anchored_pos(cfg.BTN_JIASHI_NO)
    cv2.circle(screenshot, jiashi_yes_pos, 10, (0, 255, 0), 2)
    cv2.putText(screenshot, 'YES', (jiashi_yes_pos[0] + 15, jiashi_yes_pos[1] + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
    cv2.circle(screenshot, jiashi_no_pos, 10, (0, 0, 255), 2)
    cv2.putText(screenshot, 'NO', (jiashi_no_pos[0] + 15, jiashi_no_pos[1] + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    save_dir = cfg._get_application_path() / 'debug_screenshots'
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)
    filename = f'visual_debug_{timestamp}.png'
    filepath = os.path.join(save_dir, filename)
    is_success, buffer = cv2.imencode('.png', screenshot)
    if is_success:
        with open(filepath, 'wb') as f:
            f.write(buffer)
        print(f'Debug screenshot saved to: {filepath}')
    else:
        print('Failed to save debug screenshot.')
        return
    if show_image:
        try:
            os.startfile(filepath)
        except AttributeError:
            import subprocess
            try:
                subprocess.call(['xdg-open', filepath])
            except Exception:
                pass
            try:
                subprocess.call(['open', filepath])
            except Exception:
                print('Could not open default image viewer. Using OpenCV.')
                cv2.imshow('Debug Overlay', screenshot)
                cv2.waitKey(0)
                cv2.destroyAllWindows()
    return filepath
def main():
    print('Starting Debug Overlay...')
    print(f'Screen Resolution: {cfg.screen_width}x{cfg.screen_height}')
    generate_debug_screenshot(show_image=False)
if __name__ == '__main__':
    main()
