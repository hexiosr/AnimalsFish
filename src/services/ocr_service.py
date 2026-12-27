# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\services\\ocr_service.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

"""\nOCR 服务\n负责处理文本识别和解析\n"""
import json
import re
import time
from rapidfuzz import process, fuzz
import cv2
import numpy as np
from rapidocr_onnxruntime import RapidOCR
from src.config import cfg
class OCRService:
    """OCR 服务类"""
    FISH_NAME_CORRECTIONS_FILENAME = 'fish_name_ocr_corrections.json'
    _fish_name_phrase_corrections = None
    def __init__(self, intra_op_num_threads: int=4, inter_op_num_threads: int=4):
        """初始化 OCR 引擎"""
        self._ocr = None
        self._intra_op_num_threads = intra_op_num_threads
        self._inter_op_num_threads = inter_op_num_threads
    @staticmethod
    def _should_save_failed_debug_screenshot() -> bool:
        return cfg.get_global_setting('save_ocr_debug_screenshots', False)
    def _save_failed_debug_screenshot(self, image, filename_prefix: str, log_callback=None, success_message: str='OCR失败，已保存调试截图: {path}', failure_message: str='保存调试截图失败: {error}') -> None:
        if image is None or not self._should_save_failed_debug_screenshot():
            return None
        try:
            debug_dir = cfg._get_application_path() / 'debug_screenshots'
            if not debug_dir.exists():
                debug_dir.mkdir(parents=True)
            timestamp = time.strftime('%Y%m%d_%H%M%S')
            debug_filename = debug_dir / f'{filename_prefix}_{timestamp}.png'
            cv2.imwrite(str(debug_filename), image)
            if log_callback:
                log_callback(success_message.format(path=debug_filename))
        except Exception as e:
            if log_callback:
                log_callback(failure_message.format(error=e))
    @property
    def ocr(self):
        if self._ocr is None:
            self._ocr = RapidOCR(intra_op_num_threads=self._intra_op_num_threads, inter_op_num_threads=self._inter_op_num_threads)
        return self._ocr
    def warm_up(self) -> dict:
        """Initialize the OCR engine and run one blank inference for warm-up."""
        rect = cfg.get_rect('ocr_area')
        width = rect[2] if rect and len(rect) >= 4 else 725
        height = rect[3] if rect and len(rect) >= 4 else 150
        warmup_image = np.zeros((max(1, height), max(1, width), 3), dtype=np.uint8)
        start_total = time.perf_counter()
        start_init = time.perf_counter()
        ocr_engine = self.ocr
        init_ms = (time.perf_counter() - start_init) * 1000
        start_inference = time.perf_counter()
        ocr_engine(warmup_image)
        inference_ms = (time.perf_counter() - start_inference) * 1000
        total_ms = (time.perf_counter() - start_total) * 1000
        return {'init_ms': init_ms, 'inference_ms': inference_ms, 'total_ms': total_ms}
    @classmethod
    def _load_fish_name_phrase_corrections(cls) -> dict[str, str]:
        # ***<module>.OCRService._load_fish_name_phrase_corrections: Failure: Different control flow
        if cls._fish_name_phrase_corrections is not None:
            return cls._fish_name_phrase_corrections
        else:
            corrections = {}
            try:
                corrections_path = cfg._get_base_path() / 'resources' / cls.FISH_NAME_CORRECTIONS_FILENAME
                if corrections_path.exists():
                    with open(corrections_path, 'r', encoding='utf-8') as file:
                        data = json.load(file)
                    if isinstance(data, dict):
                        corrections = {str(key).strip(): str(value).strip() for key, value in data.items()}
            except Exception:
                corrections = {}
            cls._fish_name_phrase_corrections = corrections
            return corrections
    @classmethod
    def _build_fish_name_search_candidates(cls, fish_name: str) -> list[str]:
        candidates = []
        seen = set()
        def add_candidate(value: str):
            if not isinstance(value, str):
                return
            else:
                value = value.strip()
                if not value or value in seen:
                    return None
                else:
                    seen.add(value)
                    candidates.append(value)
        add_candidate(fish_name)
        cjk_only = ''.join(re.findall('[\\u4e00-\\u9fa5]+', fish_name or ''))
        add_candidate(cjk_only)
        corrections = cls._load_fish_name_phrase_corrections()
        for value in list(candidates):
            for source, target in corrections.items():
                if source in value:
                    add_candidate(target)
        return candidates
    def recognize_catch_info(self, vision, log_callback=None) -> tuple[bool, dict]:
        """\n        识别渔获信息（带重试机制）\n\n        Args:\n            vision: 视觉模块实例\n            log_callback: 日志回调函数\n\n        Returns:\n            (成功标志, 渔获数据字典)\n            渔获数据包含: name, canonical_name, quality, weight, is_new_record\n        """
        # ***<module>.OCRService.recognize_catch_info: Failure: Different control flow
        rect = cfg.get_rect('ocr_area')
        if not rect:
            if log_callback:
                log_callback('错误: 未在配置中找到 \'ocr_area\' 区域。')
        else:
            max_ocr_retries = 3
            result = None
            image = None
            for ocr_attempt in range(max_ocr_retries):
                image = vision.screenshot(rect)
                if image is None:
                    if log_callback:
                        log_callback('截图失败。')
                    return (False, {})
                else:
                    result, _ = self.ocr(image)
                    if result:
                        break
                    else:
                        if ocr_attempt < max_ocr_retries - 1:
                            if log_callback:
                                log_callback(f'OCR 未识别到内容，等待 0.5 秒后重试 ({ocr_attempt + 1}/{max_ocr_retries})...')
                            time.sleep(0.5)
                        else:
                            if log_callback:
                                log_callback('OCR未能识别到有效的渔获信息。')
                            self._save_failed_debug_screenshot(image, 'ocr_failed', log_callback=log_callback)
                            return (False, {})
            full_text = ''.join([res[1] for res in result])
            if log_callback:
                log_callback(f'识别到原始文本: {full_text}')
            return self._parse_catch_text(full_text, log_callback)
    def recognize_catch_info_from_images(self, images, log_callback=None) -> tuple[bool, dict]:
        """Recognize catch info from pre-captured image frames."""
        # ***<module>.OCRService.recognize_catch_info_from_images: Failure: Different control flow
        if images is None:
            log_callback('OCR input is empty.') if log_callback else (False, {})
        else:
            if not isinstance(images, (list, tuple)):
                images = [images]
            valid_images = [img for img in images if img is not None]
            if not valid_images:
                if log_callback:
                    log_callback('OCR did not receive any valid frame.')
            else:
                total = len(valid_images)
                for idx, image in enumerate(valid_images, start=1):
                    result, _ = self.ocr(image)
                    if not result:
                        if log_callback:
                            log_callback(f'OCR frame {idx}/{total}: no text detected.')
                        continue
                    else:
                        full_text = ''.join([res[1] for res in result])
                        if log_callback:
                            log_callback(f'OCR raw text (frame {idx}): {full_text}')
                        success, catch_data = self._parse_catch_text(full_text, log_callback)
                        if success:
                            return (True, catch_data)
                if log_callback:
                    log_callback('OCR failed on all cached frames.')
                self._save_failed_debug_screenshot(valid_images[(-1)], 'ocr_failed_snapshot', log_callback=log_callback, success_message='Saved OCR debug snapshot: {path}', failure_message='Failed to save OCR debug snapshot: {error}')
                return (False, {})
    def _parse_catch_text(self, full_text: str, log_callback=None) -> tuple[bool, dict]:
        """\n        解析渔获文本\n\n        Args:\n            full_text: OCR 识别的完整文本\n            log_callback: 日志回调函数\n\n        Returns:\n            (成功标志, 渔获数据字典)\n        """
        # ***<module>.OCRService._parse_catch_text: Failure: Different control flow
        new_record_patterns = ['新纪录', '新记录', '新紀錄']
        is_new_record = any((p in full_text for p in new_record_patterns))
        if is_new_record and log_callback:
                log_callback('检测到新纪录！')
        for p in new_record_patterns:
            full_text = full_text.replace(p, '')
        catch_prefix_found = '你钓到了' in full_text or '你釣到了' in full_text
        if not catch_prefix_found:
            if '千克' in full_text or '公斤' in full_text:
                if log_callback:
                    log_callback('未检测到\'你钓到了\'前缀，但发现重量单位，尝试继续解析。')
            else:
                log_callback('OCR结果不包含关键字，判定为钓鱼失败。') if log_callback else (False, {})
        cleaned_text = full_text.replace(' ', '').replace('(', '').replace(')', '')
        new_record_keywords = ['新纪录', '新记录', '新紀錄', '首次捕获', '首次捕獲', '首次']
        for kw in new_record_keywords:
            if kw in cleaned_text:
                is_new_record = True
                cleaned_text = cleaned_text.replace(kw, '')
        cleaned_text = cleaned_text.replace(':', '').replace('：', '')
        try:
            if '你钓到了' in cleaned_text:
                text_after_prefix = cleaned_text.split('你钓到了', 1)[(-1)]
            else:
                if '你釣到了' in cleaned_text:
                    text_after_prefix = cleaned_text.split('你釣到了', 1)[(-1)]
                else:
                    text_after_prefix = cleaned_text
            qualities = ['标准', '非凡', '稀有', '史诗', '传说', '传奇', '標準', '傳說', '傳奇', '史詩', '稀少']
            weight = 0.0
            weight_match = re.search('(\\d+\\.?\\d*)千克', text_after_prefix)
            if weight_match:
                weight = float(weight_match.group(1))
                text_after_prefix = text_after_prefix.replace(weight_match.group(0), '').strip()
            quality = '标准'
            for q in qualities:
                if q in text_after_prefix:
                    quality = q
                    text_after_prefix = text_after_prefix.replace(q, '').strip()
                    break
            fish_name = text_after_prefix.strip()
            raw_fish_name = fish_name
            match_method = 'raw'
            match_score = None
            if hasattr(cfg, 'fish_names_list') and cfg.fish_names_list:
                search_candidates = self._build_fish_name_search_candidates(fish_name)
                exact_match = None
                fish_names_set = getattr(cfg, 'fish_names_set', set())
                for candidate in search_candidates:
                    if candidate in fish_names_set:
                        exact_match = candidate
                        break
                if exact_match:
                    fish_name = exact_match
                    match_method = 'exact'
                    match_score = 100.0
                    if raw_fish_name != exact_match and log_callback:
                            log_callback(f'鱼名校正: \'{raw_fish_name}\' -> \'{exact_match}\' (exact)')
                else:
                    matches = []
                    best_query = None
                    best_score = (-1.0)
                    for candidate in search_candidates:
                        candidate_matches = process.extract(candidate, cfg.fish_names_list, scorer=fuzz.WRatio, limit=1, score_cutoff=60)
                        if not candidate_matches:
                            continue
                        else:
                            score = float(candidate_matches[0][1])
                            if score > best_score:
                                matches = candidate_matches
                                best_query = candidate
                                best_score = score
                    if matches:
                        matched_name = matches[0][0]
                        match_score = float(matches[0][1])
                        match_method = 'fuzzy'
                        if fish_name != matched_name and log_callback:
                                log_callback(f'鱼名校正: \'{fish_name}\' -> \'{matched_name}\' (score={match_score:.1f}, query=\'{best_query}\')')
                        fish_name = matched_name
                    else:
                        match_method = 'unmatched'
                        if re.search('[\\u4e00-\\u9fa5]', fish_name):
                            fish_name = re.sub('[^\\u4e00-\\u9fa50-9]+$', '', fish_name)
                        else:
                            fish_name = ''
            else:
                match_method = 'cleaned'
                if re.search('[\\u4e00-\\u9fa5]', fish_name):
                    fish_name = re.sub('[^\\u4e00-\\u9fa50-9]+$', '', fish_name)
                else:
                    cleaned_non_chinese = re.sub('[^a-zA-Z0-9]+', '', fish_name)
                    fish_name = cleaned_non_chinese if len(cleaned_non_chinese) >= 2 else ''
            fish_name = fish_name.strip()
            display_fish_name = fish_name
            canonical_fish_name = cfg.resolve_fish_name(display_fish_name)
            if not display_fish_name:
                if log_callback:
                    log_callback(f'无法从 \'{full_text}\' 中解析出鱼名。')
                return (False, {})
            else:
                if log_callback:
                    parsed_name_log = f'解析结果 -> 鱼名: \'{display_fish_name}\''
                    if match_method == 'fuzzy' and match_score is not None:
                            parsed_name_log += f', 匹配分数: {match_score:.1f}'
                    parsed_name_log += f', 品质: \'{quality}\', 重量: {weight}'
                    log_callback(parsed_name_log)
                return (True, {'name': display_fish_name, 'canonical_name': canonical_fish_name, 'raw_name': raw_fish_name, 'match_method': match_method, 'match_score': match_score, 'weight': weight, 'quality': quality, 'is_new_record': is_new_record})
        except Exception as e:
            if log_callback:
                log_callback(f'数据解析过程中发生错误: {e}')
            return (False, {})
    def recognize_text(self, image) -> str:
        """\n        识别图像中的文本（简单版本，用于鱼名和菜单识别）\n\n        Args:\n            image: 图像数据\n\n        Returns:\n            识别到的文本，如果失败返回空字符串\n        """
        if image is None:
            return ''
        else:
            result, _ = self.ocr(image)
            if result:
                for item in result:
                    text = item[1].strip()
                    if text and len(text) > 1:
                            return text
            return ''
    def recognize_text_with_boxes(self, image) -> list:
        """\n        识别图像中的文本并返回位置信息\n\n        Args:\n            image: 图像数据\n\n        Returns:\n            OCR 结果列表，每项包含 [box, text]\n        """
        if image is None:
            return []
        else:
            result, _ = self.ocr(image)
            return result if result else []