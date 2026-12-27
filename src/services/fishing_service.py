# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\services\\fishing_service.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

"""\n钓鱼服务\n负责处理钓鱼的核心流程：抛竿、等待咬钩、收竿、记录渔获\n"""
import time
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from src.config import cfg
from src.services.ocr_service import OCRService
class FishingService:
    """钓鱼服务类"""
    def __init__(self, worker):
        self.worker = worker
        self._async_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='catch-recorder')
        self._async_futures = []
        self._async_futures_lock = threading.Lock()
        self._async_ocr_service = OCRService()
        self._last_reel_success_signal = None
    def warm_up_async_catch_ocr(self) -> dict:
        """Warm up the async catch OCR service on its executor thread."""
        future = self._async_executor.submit(self._async_ocr_service.warm_up)
        return future.result()
    @staticmethod
    def _resolve_catch_name(fish_name: str, canonical_name: str | None=None) -> str:
        """Keep the original fish name (preserving traditional/simplified variant)."""
        normalized_name = str(fish_name).strip() if fish_name else ''
        if normalized_name:
            return normalized_name
        else:
            if isinstance(canonical_name, str) and canonical_name.strip():
                return canonical_name.strip()
            else:
                return normalized_name
    @staticmethod
    def _append_capture_frame(payload, full_frame, ocr_frame) -> None:
        if ocr_frame is None:
            return
        else:
            payload.setdefault('ocr_snapshots', []).append(ocr_frame)
            if full_frame is not None:
                payload.setdefault('frames', []).append({'full_frame': full_frame, 'ocr_frame': ocr_frame})
    def _validate_catch_name(self, catch_data: dict) -> tuple[bool, str | None]:
        display_name = str(catch_data.get('name') or '').strip()
        canonical_name = str(catch_data.get('canonical_name') or '').strip()
        resolved_name = self._resolve_catch_name(display_name, canonical_name)
        if not resolved_name:
            return (False, '未解析出有效鱼名')
        else:
            valid_names = set(getattr(cfg, 'fish_names_set', set()) or set())
            variant_map = getattr(cfg, 'fish_name_variant_map', {})
            if isinstance(variant_map, dict):
                valid_names.update((value.strip() for value in variant_map.values()))
            if valid_names and resolved_name not in valid_names:
                return (False, f'识别结果 \'{display_name}\' 不在鱼名列表中')
            else:
                return (True, None)
    @staticmethod
    def _should_expect_double_digit_bait(reference_bait: int | None) -> bool:
        """Treat 11+ as definitely double-digit to reject dropped leading digits."""
        return isinstance(reference_bait, int) and reference_bait >= 11
    def _collect_bait_amount_readings(self, samples: int=3, interval_ms: int=20, expect_double_digit: bool=False) -> list[int | None]:
        """Collect multiple OCR readings for bait count."""
        readings = []
        for index in range(max(1, samples)):
            readings.append(self.worker.vision.get_bait_amount(expect_double_digit=expect_double_digit))
            if index < samples - 1:
                self.worker.msleep(interval_ms)
        return readings
    @staticmethod
    def _select_stable_bait_amount(readings: list[int | None], reference_bait: int | None=None, max_delta: int=2) -> int | None:
        """Collapse several bait OCR readings into one stable value."""
        # ***<module>.FishingService._select_stable_bait_amount: Failure: Different control flow
        valid_readings = [value for value in readings if isinstance(value, int) and value >= 0]
        if not valid_readings:
            return
        else:
            if isinstance(reference_bait, int) and reference_bait >= 0:
                valid_readings = [value for value in valid_readings if abs(value - reference_bait) <= max_delta]
                if not valid_readings:
                    return
            counts = Counter(valid_readings)
            latest_index = {value: index for index, value in enumerate(valid_readings)}
            if isinstance(reference_bait, int) and reference_bait >= 0:
                ordered_values = sorted(counts, key=lambda value: (-counts[value], abs(value - reference_bait), -latest_index[value], value))
                return ordered_values[0]
            else:
                ordered_values = sorted(counts, key=lambda value: (-counts[value], -latest_index[value], value))
                return ordered_values[0]
    def _read_stable_bait_amount(self, reference_bait: int | None=None, samples: int=3, interval_ms: int=20, max_delta: int=2) -> int | None:
        """Read bait amount multiple times and keep the most plausible value."""
        expect_double_digit = self._should_expect_double_digit_bait(reference_bait)
        readings = self._collect_bait_amount_readings(samples=samples, interval_ms=interval_ms, expect_double_digit=expect_double_digit)
        return self._select_stable_bait_amount(readings, reference_bait=reference_bait, max_delta=max_delta)
    def _read_initial_bait_amount(self) -> int | None:
        """Read the initial bait baseline with extra checks for dropped leading digits."""
        readings = self._collect_bait_amount_readings(samples=3, interval_ms=30)
        stable_bait = self._select_stable_bait_amount(readings)
        if stable_bait is None:
            return
        else:
            if stable_bait >= 10:
                return stable_bait
            else:
                if not any((isinstance(value, int) and value >= 10 for value in readings)):
                    return stable_bait
                else:
                    confirmed_readings = self._collect_bait_amount_readings(samples=4, interval_ms=30, expect_double_digit=True)
                    confirmed_bait = self._select_stable_bait_amount(confirmed_readings)
                    return confirmed_bait if confirmed_bait is not None else stable_bait
    def _recover_truncated_bait_baseline(self, initial_bait: int | None) -> int | None:
        """Recover a likely truncated single-digit baseline such as 4 -> 54."""
        if not isinstance(initial_bait, int) or initial_bait < 0 or initial_bait >= 10:
            return None
        else:
            recovered_bait = self._read_initial_bait_amount()
            if recovered_bait is None or recovered_bait < 10:
                return None
            else:
                if str(recovered_bait).endswith(str(initial_bait)):
                    return recovered_bait
                else:
                    return None
    @staticmethod
    def _is_confirmed_bait_drop(initial_bait: int | None, observed_bait: int | None, confirmed_bait: int | None) -> bool:
        """Only treat bait as consumed after two consecutive lower readings."""
        if initial_bait is None or initial_bait < 0:
            return False
        else:
            if observed_bait is None or confirmed_bait is None:
                return False
            else:
                observed_drop = initial_bait - observed_bait
                confirmed_drop = initial_bait - confirmed_bait
                return 1 <= observed_drop <= 2 and 1 <= confirmed_drop <= 2
    def _confirm_bait_drop(self, initial_bait: int | None, observed_bait: int | None, confirm_delay_ms: int=30) -> tuple[bool, int | None]:
        """Re-read once to filter transient OCR jitter in bait count detection."""
        if initial_bait is None or initial_bait < 0:
            return (False, None)
        else:
            if observed_bait is None or observed_bait >= initial_bait:
                return (False, None)
            else:
                self.worker.msleep(confirm_delay_ms)
                confirmed_bait = self._read_stable_bait_amount(reference_bait=initial_bait)
                return (self._is_confirmed_bait_drop(initial_bait, observed_bait, confirmed_bait), confirmed_bait)
    def read_bait_amount(self, reference_bait: int | None=None) -> int | None:
        """Read the current bait count without mutating worker state."""
        if isinstance(reference_bait, int) and reference_bait >= 0:
            return self._read_stable_bait_amount(reference_bait=reference_bait)
        else:
            return self._read_initial_bait_amount()
    def confirm_bait_drop(self, initial_bait: int | None, observed_bait: int | None, confirm_delay_ms: int=30) -> tuple[bool, int | None]:
        """Public wrapper for bait-drop confirmation used by manual flows."""
        return self._confirm_bait_drop(initial_bait, observed_bait, confirm_delay_ms=confirm_delay_ms)
    def check_for_unhook(self, initial_bait: int | None) -> bool:
        """Return True when the current wait state is judged as fish escaped."""
        cast_rod_region = cfg.get_rect('cast_rod')
        cast_rod_ice_region = cfg.get_rect('cast_rod_ice')
        return self._check_for_unhook(initial_bait, cast_rod_region, cast_rod_ice_region)
    def _get_initial_bait_amount(self):
        """\n        获取抛竿前的鱼饵数量\n\n        Returns:\n            int or None: 鱼饵数量，如果无法获取则返回 None\n        """
        for _ in range(10):
            if not self.worker.running:
                return
            else:
                while self.worker.paused:
                    self.worker.msleep(100)
                if self.worker._handle_runtime_popup('抛竿阶段'):
                    continue
                else:
                    bait_amount = self._read_initial_bait_amount()
                    if bait_amount is not None:
                        self.worker.log_updated.emit(f'[调试] 抛竿前鱼饵数量: {bait_amount}')
                        return bait_amount
                    else:
                        self.worker.msleep(200)
        self.worker.log_updated.emit('错误: 抛竿前无法获取鱼饵数量。')
        if cfg.get_global_setting('enable_sound_alert', False):
            self.worker.sound_alert_requested.emit('no_bait')
        self.worker.pause(reason='无法识别鱼饵数量')
    def _set_waiting_bait_baseline(self, bait_amount):
        """存储等待咬钩阶段的鱼饵数量基线。"""
        self.worker._initial_bait_for_bite = bait_amount
    def refresh_waiting_bait_baseline(self):
        """\n        从当前屏幕刷新等待咬钩阶段的鱼饵数量基线。\n\n        当脚本检测到已经处于等待状态且未经过正常抛竿验证路径时使用此方法。\n        """
        for _ in range(5):
            if not self.worker.running:
                break
            else:
                while self.worker.paused:
                    self.worker.msleep(100)
                bait_amount = self._read_initial_bait_amount()
                if bait_amount is not None:
                    self._set_waiting_bait_baseline(bait_amount)
                    return bait_amount
                else:
                    self.worker.msleep(100)
        self.worker._initial_bait_for_bite = None
    def _handle_cast_verification_timeout(self, initial_bait, cast_icon_ever_gone):
        """\n        处理抛竿验证超时的情况\n\n        Args:\n            initial_bait: 抛竿前的鱼饵数量\n            cast_icon_ever_gone: 抛竿图标是否消失过\n\n        Returns:\n            bool: False 表示需要重试\n        """
        # ***<module>.FishingService._handle_cast_verification_timeout: Failure: Different control flow
        if initial_bait is not None and (not self.worker.paused):
            final_bait = self._read_stable_bait_amount(reference_bait=initial_bait)
            if final_bait is None and isinstance(initial_bait, int) and (0 <= initial_bait < 10):
                        recovered_initial_bait = self._recover_truncated_bait_baseline(initial_bait)
                        if recovered_initial_bait is not None:
                            self.worker.log_updated.emit(f'[调试] 初始鱼饵识别疑似截断，已校正基准: {initial_bait} -> {recovered_initial_bait}')
                            initial_bait = recovered_initial_bait
                            final_bait = self._read_stable_bait_amount(reference_bait=initial_bait)
            bait_dropped, confirmed_bait = self._confirm_bait_drop(initial_bait, final_bait, confirm_delay_ms=50)
            if bait_dropped:
                self.worker.log_updated.emit(f'鱼饵减少 ({initial_bait} -> {final_bait} -> {confirmed_bait}) 但未成功进入收线，判定为鱼跑了。')
                return False
        if not self.worker.running or self.worker.paused:
            self.worker.log_updated.emit('抛竿验证期间被手动暂停或停止，重置状态。')
            return False
        else:
            if not cast_icon_ever_gone:
                bait_amount = self._read_stable_bait_amount(reference_bait=initial_bait)
                if bait_amount == 0:
                    self.worker.log_updated.emit('鱼饵用完了。')
                    self.worker.pause(reason='没有鱼饵了')
                else:
                    self.worker.log_updated.emit('检测到鱼桶已满（抛竿图标未消失）。')
                    self.worker.pause(reason='鱼桶已满')
                return False
            else:
                self.worker.log_updated.emit('抛竿验证超时，将重新尝试。')
                return False
    def _verify_cast_success(self, key, found_region, initial_bait):
        """\n        验证抛竿是否成功\n\n        Args:\n            key: 检测的按键图标\n            found_region: 抛竿图标所在区域\n            initial_bait: 抛竿前的鱼饵数量\n\n        Returns:\n            tuple: (success, cast_icon_ever_gone) - success 表示是否成功，cast_icon_ever_gone 表示抛竿图标是否消失过\n        """
        verification_start_time = time.time()
        verification_timeout = 5
        wait_bite_region = cfg.get_rect('wait_bite')
        verification_check_count = 0
        cast_icon_ever_gone = False
        self.worker.log_updated.emit(f'[诊断] 开始抛竿验证，超时时间: {verification_timeout}秒')
        while time.time() - verification_start_time < verification_timeout:
            if self.worker._handle_runtime_popup('抛竿验证'):
                verification_start_time = time.time()
                continue
            cast_icon_gone = not self.worker.vision.find_template(key, region=found_region, threshold=0.8)
            wait_icon_appeared = self.worker.vision.find_template(key, region=wait_bite_region, threshold=0.8)
            verification_check_count += 1
            if cast_icon_gone:
                cast_icon_ever_gone = True
            if cast_icon_gone and wait_icon_appeared:
                self._set_waiting_bait_baseline(initial_bait)
                self.worker.log_updated.emit('已抛竿, 进入等待咬钩状态。')
                self.worker.status_updated.emit('等待咬钩')
                return (True, cast_icon_ever_gone)
            self.worker.msleep(200)
        elapsed_time = time.time() - verification_start_time
        self.worker.log_updated.emit(f'[诊断] 抛竿验证超时。检测次数: {verification_check_count}, 耗时: {elapsed_time:.2f}秒')
        return (False, cast_icon_ever_gone)
    def cast_rod(self):
        """抛竿阶段"""
        # ***<module>.FishingService.cast_rod: Failure: Different control flow
        if not self.worker.running:
            return False
        else:
            self.worker.status_updated.emit('抛竿阶段')
            self.worker.log_updated.emit('正在寻找抛竿提示...')
            start_time = time.time()
            timeout = 10
            cast_rod_region = cfg.get_rect('cast_rod')
            cast_rod_ice_region = cfg.get_rect('cast_rod_ice')
            while time.time() - start_time < timeout:
                if not self.worker.running:
                    return False
                while self.worker.paused:
                    self.worker.msleep(100)
                if self.worker._handle_runtime_popup('抛竿阶段'):
                    start_time = time.time()
                    continue
                for key in ['F1_grayscale', 'F2_grayscale']:
                    found_region = None
                    if self.worker.vision.find_template(key, region=cast_rod_region, threshold=0.8):
                        found_region = cast_rod_region
                    else:
                        if self.worker.vision.find_template(key, region=cast_rod_ice_region, threshold=0.8):
                            found_region = cast_rod_ice_region
                    if not found_region:
                        continue
                    else:
                        self.worker.log_updated.emit('检测到抛竿提示, 准备抛竿。')
                        initial_bait_before_cast = self._get_initial_bait_amount()
                        if initial_bait_before_cast is None:
                            return False
                        else:
                            self.worker.inputs.press_mouse_button()
                        try:
                            self.worker.smart_sleep(cfg.get_preset_value('cast_time'))
                        except:
                            pass
                        self.worker.inputs.release_mouse_button()
                        if not self.worker.running or self.worker.paused:
                            return False
                        else:
                            self.worker.smart_sleep(1.0)
                            if not self.worker.running or self.worker.paused:
                                return False
                            else:
                                success, cast_icon_ever_gone = self._verify_cast_success(key, found_region, initial_bait_before_cast)
                                if success:
                                    return True
                                else:
                                    return self._handle_cast_verification_timeout(initial_bait_before_cast, cast_icon_ever_gone)
                self.worker.msleep(200)
            self.worker.log_updated.emit('抛竿超时, 未找到抛竿提示。')
            return False
    def _check_for_unhook(self, initial_bait, cast_rod_region, cast_rod_ice_region):
        """\n        检查是否错过咬钩导致鱼跑了\n\n        Args:\n            initial_bait: 初始鱼饵数量\n            cast_rod_region: 抛竿区域\n            cast_rod_ice_region: 冰钓抛竿区域\n\n        Returns:\n            bool: True 表示检测到脱钩（鱼跑了），False 表示没有脱钩\n        """
        check_bait = self._read_stable_bait_amount(reference_bait=initial_bait)
        bait_dropped, confirmed_bait = self._confirm_bait_drop(initial_bait, check_bait)
        if bait_dropped:
            for key in ['F1_grayscale', 'F2_grayscale']:
                if self.worker.vision.find_template(key, region=cast_rod_region, threshold=0.8) or self.worker.vision.find_template(key, region=cast_rod_ice_region, threshold=0.8):
                    self.worker.log_updated.emit(f'鱼饵减少 ({initial_bait} -> {check_bait} -> {confirmed_bait}) 且抛竿图标出现，错过咬钩，鱼跑了！')
                    return True
        return False
    def _get_initial_bait_for_bite(self):
        """\n        获取等待咬钩阶段的初始鱼饵数量\n\n        Returns:\n            int or None: 初始鱼饵数量，如果无法获取则返回 -1 表示将监控任意变化\n        """
        initial_bait = getattr(self.worker, '_initial_bait_for_bite', None)
        if initial_bait is not None:
            self.worker._initial_bait_for_bite = None
            self.worker.log_updated.emit(f'初始鱼饵数量: {initial_bait}')
            return initial_bait
        else:
            self.worker.log_updated.emit('抛竿阶段未获取到鱼饵数量，尝试重新获取...')
            cast_rod_region = cfg.get_rect('cast_rod')
            cast_rod_ice_region = cfg.get_rect('cast_rod_ice')
            for attempt in range(10):
                if not self.worker.running:
                    return
                else:
                    while self.worker.paused:
                        self.worker.msleep(100)
                    if self.worker._handle_runtime_popup('等待咬钩'):
                        continue
                    else:
                        initial_bait = self._read_initial_bait_amount()
                        if initial_bait is not None:
                            self.worker.log_updated.emit(f'初始鱼饵数量: {initial_bait}')
                            return initial_bait
                        else:
                            if attempt > 0 and attempt % 3 == 0:
                                    for key in ['F1_grayscale', 'F2_grayscale']:
                                        if self.worker.vision.find_template(key, region=cast_rod_region, threshold=0.8) or self.worker.vision.find_template(key, region=cast_rod_ice_region, threshold=0.8):
                                            self.worker.log_updated.emit('检测到抛竿图标，可能未抛竿成功或已超时。重置循环。')
                                            return
                            self.worker.smart_sleep(0.3)
            self.worker.log_updated.emit('警告: 无法获取初始鱼饵数量，将监控任意鱼饵变化。')
            return (-1)
    def wait_for_bite(self):
        """等待鱼儿咬钩"""
        # ***<module>.FishingService.wait_for_bite: Failure: Different control flow
        if not self.worker.running:
            return False
        else:
            self.worker.status_updated.emit('等待咬钩')
            self.worker.log_updated.emit('等待鱼饵数量减少...')
            initial_bait = self._get_initial_bait_for_bite()
            if initial_bait is None:
                return False
        timeout = 120
        start_time = time.time()
        last_known_bait = initial_bait
        consecutive_none_count = 0
        none_warning_threshold = 20
        total_none_count = 0
        total_checks = 0
        cast_rod_region = cfg.get_rect('cast_rod')
        cast_rod_ice_region = cfg.get_rect('cast_rod_ice')
        unhook_check_interval = 20
        while time.time() - start_time < timeout:
            if not self.worker.running or self.worker.paused:
                return False
            if self.worker._handle_runtime_popup('等待咬钩'):
                start_time = time.time()
                continue
            current_bait = self._read_stable_bait_amount(reference_bait=initial_bait)
            total_checks += 1
            if current_bait is None:
                consecutive_none_count += 1
                total_none_count += 1
                if consecutive_none_count in {12, 6}:
                    recovered_initial_bait = self._recover_truncated_bait_baseline(initial_bait)
                    if recovered_initial_bait is not None:
                        self.worker.log_updated.emit(f'[调试] 初始鱼饵识别疑似截断，已重设基准: {initial_bait} -> {recovered_initial_bait}')
                        initial_bait = recovered_initial_bait
                        last_known_bait = recovered_initial_bait
                        consecutive_none_count = 0
                        continue
                if consecutive_none_count == none_warning_threshold:
                    break
            else:
                consecutive_none_count = 0
                if initial_bait == (-1):
                    initial_bait = current_bait
                    last_known_bait = current_bait
                    self.worker.log_updated.emit(f'已获取基准鱼饵数量: {initial_bait}')
                    continue
                else:
                    last_known_bait = current_bait
                    if current_bait < initial_bait:
                        bait_dropped, confirm_bait = self._confirm_bait_drop(initial_bait, current_bait)
                        if bait_dropped:
                            self.worker.log_updated.emit(f'检测到鱼饵数量减少 ({initial_bait} -> {current_bait} -> {confirm_bait}), 判定为咬钩。')
                            return True
                        else:
                            self.worker.log_updated.emit(f'[调试] 疑似过渡帧，忽略 ({initial_bait} -> {current_bait} -> {confirm_bait})')
                    else:
                        if current_bait > initial_bait:
                            self.worker.log_updated.emit(f'[调试] 检测到鱼饵数量上浮，忽略 ({initial_bait} -> {current_bait})')
            if total_checks % unhook_check_interval == 0 and self._check_for_unhook(initial_bait, cast_rod_region, cast_rod_ice_region):
                return False
            self.worker.msleep(50)
        else:
            self.worker.log_updated.emit(f'等待咬钩超时。最后已知鱼饵: {last_known_bait}, 初始: {initial_bait}')
            return False
    def _resolve_smart_reel_config(self):
        smart_control_enabled = cfg.is_smart_fishing_preset()
        pull_duration = 30.0 if smart_control_enabled else float(getattr(cfg, 'reel_in_time', 30.0))
        threshold_cfg = float(getattr(cfg, 'smart_velocity_threshold', 16.0))
        return (smart_control_enabled, pull_duration, threshold_cfg)
    def _prime_gamepad_reel_input(self) -> bool:
        """Prime the first reel-in mouse press after resuming via gamepad."""
        # ***<module>.FishingService._prime_gamepad_reel_input: Failure: Different control flow
        if not getattr(self.worker, '_pending_gamepad_reel_input_prime', False):
            return True
        else:
            self.worker._pending_gamepad_reel_input_prime = False
            if not cfg.get_global_setting('enable_gamepad', False):
                return True
            else:
                self.worker.log_updated.emit('手柄模式：首次收竿前同步鼠标输入。')
                cfg.activate_game_window()
                self.worker.inputs.ensure_mouse_up()
                self.worker.inputs.press_mouse_button()
            try:
                self.worker.msleep(30)
            except:
                pass
            self.worker.inputs.release_mouse_button()
            if not self.worker.running or self.worker.paused:
                return False
            else:
                self.worker.msleep(20)
                return self.worker.running and (not self.worker.paused)
    def _confirm_reel_in_star(self, vision, star_region):
        if not vision.find_template('star_grayscale', region=star_region, threshold=0.7):
            return False
        else:
            self.worker.msleep(150)
            return bool(vision.find_template('star_grayscale', region=star_region, threshold=0.7))
    @staticmethod
    def _detect_reel_in_popup_signal(vision, shangyu_region):
        if not shangyu_region:
            return
        else:
            if vision.find_template('shangyu_grayscale', region=shangyu_region, threshold=0.8):
                return 'popup'
            else:
                return None
    @staticmethod
    def _parse_tension_status_result(result):
        if isinstance(result, (list, tuple)):
            status = result[0] if len(result) > 0 else 'unknown'
            distance = float(result[1]) if len(result) > 1 else (-999.0)
            angle = float(result[2]) if len(result) > 2 else (-999.0)
            return (status, distance, angle)
        else:
            if isinstance(result, str):
                return (result, (-999.0), (-999.0))
            else:
                return ('unknown', (-999.0), (-999.0))
    @staticmethod
    def _update_critical_tension_streak(current_streak, tension_status, elapsed_time, grace_period=0.2):
        """Ignore startup jitter and require consecutive critical readings."""
        if tension_status != 'critical' or elapsed_time < grace_period:
            return 0
        else:
            return current_streak + 1
    def _mark_reel_in_success(self, success_signal):
        self._last_reel_success_signal = success_signal
        if success_signal == 'popup':
            self.worker.log_updated.emit('检测到\'收起\'按钮，判定为上鱼成功。')
        else:
            self.worker.log_updated.emit('检测到收线成功信号，判定为上鱼成功。')
    def _is_cast_prompt_visible(self, cast_rod_region, cast_rod_ice_region):
        for key in ['F1_grayscale', 'F2_grayscale']:
            if self.worker.vision.find_template(key, region=cast_rod_region, threshold=0.8) or self.worker.vision.find_template(key, region=cast_rod_ice_region, threshold=0.8):
                return True
        return False
    def _check_reel_in_escape(self, cast_rod_region, cast_rod_ice_region):
        if not self._is_cast_prompt_visible(cast_rod_region, cast_rod_ice_region):
            return False
        else:
            self.worker.msleep(120)
            if not self._is_cast_prompt_visible(cast_rod_region, cast_rod_ice_region):
                self.worker.log_updated.emit('抛竿提示一闪而过，继续确认收线状态。')
                return False
            else:
                self.worker.log_updated.emit('收线过程中检测到抛竿提示，判定为鱼跑了！')
                self.worker.status_updated.emit('鱼跑了!')
                return True
    def reel_in(self):
        """收竿阶段"""
        if not self.worker.running:
            return False
        if not self._prime_gamepad_reel_input():
            return False
        self._last_reel_success_signal = None
        self.worker.status_updated.emit('上鱼了! 开始收竿!')
        self.worker.log_updated.emit('进入收放线循环...')
        star_region = cfg.get_rect('reel_in_star')
        shangyu_region = cfg.get_rect('shangyu')
        cast_rod_region = cfg.get_rect('cast_rod')
        cast_rod_ice_region = cfg.get_rect('cast_rod_ice')
        max_pulls = cfg.get_preset_value('max_pulls')
        attempt_index = 0
        while attempt_index < max_pulls:
            i = attempt_index
            if not self.worker.running or self.worker.paused:
                return False
            if self.worker._handle_runtime_popup('收线阶段', settle_duration=0.8):
                continue
            self.worker.log_updated.emit(f'第 {i + 1}/{max_pulls} 次尝试: 收线...')
            smart_control_enabled, pull_duration, smart_velocity_threshold = self._resolve_smart_reel_config()
            pull_start_time = time.time()
            consecutive_unknown = 0
            critical_tension_streak = 0
            velocity_interval_start_time = None
            velocity_start_angle = 0.0
            unhook_check_counter = 0
            fish_escaped_during_reel = False
            self.worker.inputs.press_mouse_button()
            while time.time() - pull_start_time < pull_duration:
                if not self.worker.running or self.worker.paused:
                    self.worker.inputs.release_mouse_button()
                    return False
                popup_check_started = time.time()
                if self.worker._handle_runtime_popup('收线阶段', settle_duration=0.8):
                    if not self.worker.running or self.worker.paused:
                        self.worker.inputs.release_mouse_button()
                        return False
                    pull_start_time += time.time() - popup_check_started
                    consecutive_unknown = 0
                    critical_tension_streak = 0
                    velocity_interval_start_time = None
                    unhook_check_counter = 0
                    self.worker.inputs.press_mouse_button()
                if smart_control_enabled:
                    tension_status, distance_to_danger, current_angle = self._parse_tension_status_result(self.worker.vision.get_tension_status())
                    current_time = time.time()
                    elapsed_time = current_time - pull_start_time
                    tension_measurement_valid = tension_status in ('safe', 'critical') and distance_to_danger >= 0.0
                    if current_angle != (-999.0) and tension_measurement_valid:
                        if velocity_interval_start_time is None:
                            velocity_interval_start_time = current_time
                            velocity_start_angle = current_angle
                        delta_time = current_time - velocity_interval_start_time
                        if delta_time >= 0.2:
                            delta_angle = current_angle - velocity_start_angle
                            if abs(delta_angle) < 100:
                                speed = delta_angle / delta_time
                                if speed > smart_velocity_threshold:
                                    break
                            velocity_interval_start_time = current_time
                            velocity_start_angle = current_angle
                    else:
                        velocity_interval_start_time = None
                    critical_tension_streak = self._update_critical_tension_streak(critical_tension_streak, tension_status, elapsed_time)
                    if tension_status == 'critical':
                        if critical_tension_streak >= 2 and i > 0:
                            self.worker.log_updated.emit(f'⚠️ 张力过高，距离危险区 {distance_to_danger:.1f}°，立即放线。')
                        if critical_tension_streak >= 2:
                            break
                    if tension_status == 'unknown':
                        consecutive_unknown += 1
                        if consecutive_unknown >= 10:
                            self.worker.log_updated.emit('连续丢失张力识别结果（指针或危险区），切换到安全放线。')
                            break
                    else:
                        consecutive_unknown = 0
                if self._confirm_reel_in_star(self.worker.vision, star_region):
                    self._mark_reel_in_success('star')
                    self.worker.inputs.release_mouse_button()
                    return True
                unhook_check_counter += 1
                if unhook_check_counter >= 4:
                    unhook_check_counter = 0
                    if self._check_reel_in_escape(cast_rod_region, cast_rod_ice_region):
                        fish_escaped_during_reel = True
                        break
                self.worker.msleep(50)
            self.worker.inputs.release_mouse_button()
            if fish_escaped_during_reel:
                return False
            self.worker.log_updated.emit('放线...')
            sleep_duration = self.worker.inputs.add_jitter(cfg.get_preset_value('release_time'))
            release_start_time = time.time()
            while time.time() - release_start_time < sleep_duration:
                if not self.worker.running or self.worker.paused:
                    return False
                popup_check_started = time.time()
                if self.worker._handle_runtime_popup('收线阶段', settle_duration=0.8):
                    if not self.worker.running or self.worker.paused:
                        return False
                    else:
                        release_start_time += time.time() - popup_check_started
                        continue
                if self._confirm_reel_in_star(self.worker.vision, star_region):
                    self._mark_reel_in_success('star')
                    return True
                success_signal = self._detect_reel_in_popup_signal(self.worker.vision, shangyu_region)
                if success_signal is not None:
                    self._mark_reel_in_success(success_signal)
                    return True
                self.worker.msleep(50)
            if self._check_reel_in_escape(cast_rod_region, cast_rod_ice_region):
                return False
            attempt_index += 1
        self.worker.log_updated.emit('达到最大拉竿次数，仍未检测到星星。')
        return False
    def record_catch(self):
        """截图识别渔获信息并输出到日志。"""
        if not self.worker.running:
            return
        self.worker.status_updated.emit('记录渔获')
        self.worker.log_updated.emit('正在识别渔获信息...')
        self.worker.smart_sleep(0.5)
        shangyu_region = cfg.get_rect('shangyu')
        for key in ['shangyu_grayscale', 'shoubing_shangyu_grayscale']:
            if self.worker.vision.find_template(key, region=shangyu_region, threshold=0.8):
                self.worker.log_updated.emit('检测到\'收起\'按钮，确认上鱼成功。')
                break
        success, catch_data = self.worker.ocr_service.recognize_catch_info(self.worker.vision, self.worker.log_updated.emit)
        if not success:
            return
        self._log_catch(catch_data)
    @staticmethod
    def _crop_image_region(image, region):
        if image is None or region is None or len(region) < 4:
            return None
        else:
            x, y, width, height = region
            if width <= 0 or height <= 0:
                return None
            else:
                img_h, img_w = image.shape[:2]
                left = max(0, x)
                top = max(0, y)
                right = min(img_w, x + width)
                bottom = min(img_h, y + height)
                if right <= left or bottom <= top:
                    return None
                return image[top:bottom, left:right]
    @staticmethod
    def _normalize_catch_capture_payload(capture_payload):
        """Return (ocr_snapshots, frames) for legacy list payloads and dict payloads."""
        if isinstance(capture_payload, dict):
            frames = [frame for frame in capture_payload.get('frames', []) if frame.get('ocr_frame') is not None]
            ocr_snapshots = capture_payload.get('ocr_snapshots', [])
            if not ocr_snapshots:
                ocr_snapshots = [frame['ocr_frame'] for frame in frames]
            return (ocr_snapshots, frames)
        else:
            if all((isinstance(item, dict) and 'ocr_frame' in item for item in capture_payload)):
                frames = list(capture_payload)
                return ([frame['ocr_frame'] for frame in frames], frames)
            else:
                ocr_snapshots = [frame for frame in capture_payload if frame is not None]
                return (ocr_snapshots, [])
    def _capture_quick_catch_snapshots(self, settle_delay: float, frame_count: int, frame_interval_ms: int):
        """Capture a small burst of OCR frames without waiting for stability."""
        ocr_area = cfg.get_rect('ocr_area')
        if not ocr_area:
            return {'ocr_snapshots': [], 'frames': []}
        payload = {'ocr_snapshots': [], 'frames': []}
        time.sleep(settle_delay)
        for _ in range(frame_count):
            full_frame = self.worker.vision.screenshot()
            if full_frame is None:
                continue
            ocr_frame = self._crop_image_region(full_frame, ocr_area)
            self._append_capture_frame(payload, full_frame, ocr_frame)
            time.sleep(frame_interval_ms / 1000.0)
        return payload
    def _recognize_catch_from_payload(self, capture_payload, ocr_service, log_callback=None):
        """优先从同帧整图裁出的 OCR 小图识别。"""
        ocr_snapshots, frames = self._normalize_catch_capture_payload(capture_payload)
        if not ocr_snapshots:
            return (False, None, None)
        else:
            if frames:
                for frame in frames:
                    success, catch_data = ocr_service.recognize_catch_info_from_images([frame['ocr_frame']], log_callback=None)
                    if success:
                        return (True, catch_data, frame.get('full_frame'))
                if log_callback:
                    log_callback('同帧渔获识别失败，回退到缓存 OCR 帧识别。')
            success, catch_data = ocr_service.recognize_catch_info_from_images(ocr_snapshots, log_callback=log_callback)
            return (success, catch_data, None)
    def _capture_catch_snapshots(self):
        """在弹窗关闭前快速捕获 OCR 帧。"""
        success_signal = self._last_reel_success_signal
        settle_delay = 0.45 if success_signal == 'popup' else 0.25
        frame_count = 3 if success_signal == 'popup' else 2
        frame_interval_ms = 100 if success_signal == 'popup' else 80
        return self._capture_quick_catch_snapshots(settle_delay, frame_count, frame_interval_ms)
    def _log_catch(self, catch_data: dict) -> list[str]:
        """校验并格式化渔获识别结果，返回要写入日志的文案。"""
        name_valid, name_error = self._validate_catch_name(catch_data)
        if not name_valid:
            return [f'渔获名称校验失败，已忽略本次识别结果: {name_error}']
        fish_name = self._resolve_catch_name(catch_data['name'], catch_data.get('canonical_name'))
        return [f'钓到鱼: {fish_name}, 重量: {catch_data["weight"]}kg, 品质: {catch_data["quality"]}']
    def _process_catch_in_background(self, capture_payload):
        """在后台线程中运行 OCR 识别，仅生成日志文案。"""
        success, catch_data, _matched_full_frame = self._recognize_catch_from_payload(capture_payload, self._async_ocr_service, log_callback=None)
        if not success:
            return {'logs': ['后台渔获识别失败。']}
        return {'logs': self._log_catch(catch_data)}
    def _dispatch_async_result(self, result):
        """立即从完成回调中发出异步捕获结果日志。"""
        for message in result.get('logs', []):
            self.worker.log_updated.emit(message)
    def _on_async_catch_done(self, future):
        """处理一个已完成的异步捕获任务。"""
        try:
            result = future.result()
        except Exception as e:
            self.worker.log_updated.emit(f'后台渔获处理异常: {type(e).__name__}: {e}')
        else:
            self._dispatch_async_result(result)
        finally:
            with self._async_futures_lock:
                if future in self._async_futures:
                    self._async_futures.remove(future)
    def _submit_async_catch_processing(self, capture_payload) -> bool:
        try:
            future = self._async_executor.submit(self._process_catch_in_background, capture_payload)
            with self._async_futures_lock:
                self._async_futures.append(future)
            future.add_done_callback(self._on_async_catch_done)
        except Exception as e:
            self.worker.log_updated.emit(f'后台任务提交失败: {type(e).__name__}: {e}')
            return False
        return True
    def drain_async_results(self):
        """轻量级清理；实际结果分发由回调驱动。"""
        with self._async_futures_lock:
            self._async_futures = [f for f in self._async_futures if not f.done()]
    def shutdown_async_processing(self, wait: bool=False):
        """关闭异步执行器以避免应用退出时残留线程。"""
        try:
            with self._async_futures_lock:
                futures = list(self._async_futures)
                self._async_futures.clear()
            for future in futures:
                if not future.done():
                    future.cancel()
            self._async_executor.shutdown(wait=wait, cancel_futures=True)
        except Exception:
            return None
    def record_catch_non_blocking(self):
        """
        非阻塞捕获入口：
        - 异步路径：快速捕获 OCR 帧并立即返回。
        - 回退路径：运行现有的同步 record_catch()。
        """
        if not self.worker.running:
            return
        self.worker.status_updated.emit('记录渔获(后台)')
        snapshots = self._capture_catch_snapshots()
        ocr_snapshots, _frames = self._normalize_catch_capture_payload(snapshots)
        if not ocr_snapshots:
            self.worker.log_updated.emit('未采集到有效渔获快照，回退到同步识别。')
            return self.record_catch()
        if self._submit_async_catch_processing(snapshots):
            return
        else:
            self.worker.log_updated.emit('后台处理启动失败，回退到同步识别。')
            return self.record_catch()
