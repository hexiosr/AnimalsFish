# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\workers.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import time
from PySide6.QtCore import QThread, Signal, Slot
from src.vision import vision
from src.inputs import InputActions
from src.config import cfg
from src.services.ocr_service import OCRService
from src.services.state_machine import FishingStateMachine
from src.services.fishing_service import FishingService
class FishingWorker(QThread):
    """自动化钓鱼逻辑的核心线程。"""
    log_updated = Signal(str)
    status_updated = Signal(str)
    def __init__(self):
        super().__init__()
        self.ocr_service = OCRService()
        self.state_machine = FishingStateMachine()
        self.fishing_service = FishingService(self)
        self.running = False
        self.paused = True
        self.inputs = InputActions()
        self.vision = vision
        self._pending_gamepad_reel_input_prime = False
    def _warm_up_catch_ocr(self):
        """Warm up catch OCR services during startup to avoid first-use stalls."""
        self.log_updated.emit('启动预热中...')
        warm_up_success = True
        try:
            self.ocr_service.warm_up()
        except Exception as e:
            warm_up_success = False
            self.log_updated.emit(f'启动预热：同步渔获 OCR 预热失败: {type(e).__name__}: {e}')
        if not self.running:
            return
        try:
            self.fishing_service.warm_up_async_catch_ocr()
        except Exception as e:
            warm_up_success = False
            self.log_updated.emit(f'启动预热：后台渔获 OCR 预热失败: {type(e).__name__}: {e}')
        if warm_up_success:
            self.log_updated.emit('启动预热完成！开钓！！！')
        else:
            self.log_updated.emit('启动预热未完全完成：未预热的 OCR 会在首次使用时按需初始化')
    def run(self):
        """QThread 的入口点，包含主循环。"""
        self.running = True
        self.log_updated.emit('正在检测游戏窗口...')
        if cfg.update_game_window():
            self.log_updated.emit(f'游戏窗口: {cfg.screen_width}x{cfg.screen_height}')
        else:
            self.log_updated.emit('⚠️ 未找到游戏窗口，使用全屏模式')
        self._warm_up_catch_ocr()
        while self.running:
            while self.paused and self.running:
                self.fishing_service.drain_async_results()
                self.msleep(100)
            if not self.running:
                return
        self.log_updated.emit('开始自动化钓鱼...')
        if cfg.activate_game_window():
            self.log_updated.emit('已激活游戏窗口')
        self._pending_gamepad_reel_input_prime = cfg.get_global_setting('enable_gamepad', False)
        self.status_updated.emit('运行中')
        while self.running:
            while self.paused:
                if not self.running:
                    break
                self.fishing_service.drain_async_results()
                self.msleep(100)
            if not self.running:
                break
            self.fishing_service.drain_async_results()
            try:
                if self.state_machine.is_finding_prompt():
                    if self.fishing_service.cast_rod():
                        self.state_machine.transition_to_waiting()
                else:
                    if self.state_machine.is_waiting_for_bite():
                        self._handle_waiting_for_bite_state()
                    else:
                        if self.state_machine.is_reeling_in():
                            self._handle_reeling_state()
            except KeyboardInterrupt:
                self.log_updated.emit('收到用户中断信号')
                self.pause('用户中断')
            except Exception as e:
                error_msg = f'发生错误：{type(e).__name__}: {e}'
                self.log_updated.emit(error_msg)
                print(f'[FishingWorker] {error_msg}')
                self.pause()
                self.status_updated.emit(f'错误：{e}, 已暂停')
            self.fishing_service.drain_async_results()
            self.smart_sleep(cfg.get_preset_value('cycle_interval'))
        self.log_updated.emit('自动化钓鱼已停止。')
    def _find_any_template(self, keys, region, threshold=0.8):
        """Return True if any template in the region matches."""
        for key in keys:
            if self.vision.find_template(key, region=region, threshold=threshold):
                return True
        return False
    def _reset_fishing_cycle(self):
        """Reset cycle state and clear any stale bait baseline."""
        self._initial_bait_for_bite = None
        self.state_machine.reset()
    def _handle_waiting_for_bite_state(self):
        """Wait for a bite and start reeling in immediately once confirmed."""
        if not self.fishing_service.wait_for_bite():
            self._reset_fishing_cycle()
            return
        else:
            self.state_machine.transition_to_reeling()
            self._handle_reeling_state()
    def _handle_reeling_state(self):
        """Run the reel-in flow and post-catch handling."""
        reel_in_finished = self.fishing_service.reel_in()
        if not reel_in_finished:
            self._reset_fishing_cycle()
            return
        else:
            self.fishing_service.record_catch_non_blocking()
            self.log_updated.emit('收起渔获, 准备下一轮。')
            popup_closed = self._close_catch_popup()
            if popup_closed:
                self._sync_state_after_catch_popup()
    def _close_catch_popup(self):
        """
        关闭上鱼弹窗。

        点击后先等待界面结算，避免弹窗刚关闭时又补点一轮左键，
        导致主界面收到多余点击并误触发再次抛竿。
        """
        max_close_attempts = 10
        shangyu_region = cfg.get_rect('shangyu')
        wait_bite_region = cfg.get_rect('wait_bite')
        cast_rod_region = cfg.get_rect('cast_rod')
        cast_rod_ice_region = cfg.get_rect('cast_rod_ice')
        prompt_keys = ['F1_grayscale', 'F2_grayscale']
        popup_keys = ['shangyu_grayscale', 'shoubing_shangyu_grayscale']
        for close_attempt in range(max_close_attempts):
            if not self.running or self.paused:
                return False
            else:
                if not self._find_any_template(popup_keys, shangyu_region):
                    if close_attempt > 0:
                        self.log_updated.emit('渔获弹窗已关闭')
                    return True
                else:
                    self.msleep(100)
                    self.inputs.left_click()
                    settle_deadline = time.time() + 0.8
                    while time.time() < settle_deadline:
                        if not self.running or self.paused:
                            return False
                        if not self._find_any_template(popup_keys, shangyu_region):
                            self.log_updated.emit('渔获弹窗已关闭')
                            return True
                        if self._find_any_template(prompt_keys, wait_bite_region):
                            self.log_updated.emit('检测到已进入等待咬钩界面，停止额外点击')
                            return True
                        if self._find_any_template(prompt_keys, cast_rod_region) or self._find_any_template(prompt_keys, cast_rod_ice_region):
                            self.log_updated.emit('检测到抛竿提示已恢复，停止额外点击')
                            return True
                        self.msleep(100)
        if self.running and (not self.paused):
                self.log_updated.emit('警告: 渔获弹窗可能未完全关闭，继续下一轮')
        return False
    def _sync_state_after_catch_popup(self):
        """关窗后等待钓鱼 UI 稳定，再决定是回到抛竿还是继续等待咬钩。"""
        wait_bite_region = cfg.get_rect('wait_bite')
        cast_rod_region = cfg.get_rect('cast_rod')
        cast_rod_ice_region = cfg.get_rect('cast_rod_ice')
        prompt_keys = ['F1_grayscale', 'F2_grayscale']
        sync_deadline = time.time() + max(1.2, cfg.get_preset_value('cast_time') + 0.8)
        stable_prompt_checks = 0
        while time.time() < sync_deadline:
            if not self.running or self.paused:
                return None
            if self._find_any_template(prompt_keys, wait_bite_region):
                self.fishing_service.refresh_waiting_bait_baseline()
                self.log_updated.emit('检测到已抛竿，直接进入等待咬钩状态')
                self.state_machine.transition_to_waiting()
                return
            if self._find_any_template(prompt_keys, cast_rod_region) or self._find_any_template(prompt_keys, cast_rod_ice_region):
                stable_prompt_checks += 1
                if stable_prompt_checks >= 3:
                    self._reset_fishing_cycle()
                    return
            else:
                stable_prompt_checks = 0
            self.msleep(100)
        self._reset_fishing_cycle()
    def pause(self, reason: str=None):
        """
        暂停线程并重置状态
        :param reason: 暂停的具体原因，如果不为None，将显示此状态，否则显示默认的"已暂停"
        """
        self.paused = True
        self._reset_fishing_cycle()
        self._pending_gamepad_reel_input_prime = False
        self.inputs.ensure_mouse_up()
        status_text = f'已暂停: {reason}' if reason else '已暂停'
        self.status_updated.emit(status_text)
        self.log_updated.emit(f'脚本暂停，原因: {status_text}，状态已重置，已强制松开鼠标。')
    def resume(self):
        """恢复线程。"""
        self.paused = False
        self._pending_gamepad_reel_input_prime = cfg.get_global_setting('enable_gamepad', False)
        self.status_updated.emit('运行中')
        self.log_updated.emit('自动化已恢复。')
        if cfg.activate_game_window():
            self.log_updated.emit('已激活游戏窗口')
    def stop(self, reason: str=None, wait_for_async: bool=False):
        """
        安全地停止线程
        :param reason: 停止的具体原因，将作为最终状态显示在GUI上
        """
        self.running = False
        self._pending_gamepad_reel_input_prime = False
        self.inputs.ensure_mouse_up()
        self.fishing_service.shutdown_async_processing(wait=wait_for_async)
        final_status = reason if reason else '已停止'
        self.status_updated.emit(f'{final_status}')
        self.log_updated.emit(f'收到停止信号, 原因: {final_status}')
    def smart_sleep(self, duration):
        """可中断的睡眠函数，能够及时响应停止/暂停信号。"""
        end_time = time.time() + duration
        while self.running and time.time() < end_time:
            if self.paused:
                return False
            sleep_time = min(0.1, end_time - time.time())
            if sleep_time > 0:
                time.sleep(sleep_time)
        return self.running and (not self.paused)
    @Slot(str)
    def update_preset(self, preset_name):
        """线程安全的槽函数，用于更新配置预设。"""
        try:
            self.log_updated.emit(f'接收到预设更改请求: {preset_name}')
            cfg.load_preset(preset_name)
            self.log_updated.emit(f'配置预设 \'{preset_name}\' 已成功加载。')
        except Exception as e:
            self.log_updated.emit(f'错误：加载预设 \'{preset_name}\' 失败: {e}')
    @Slot()
    def reset_runtime_states(self):
        """安全重置运行时状态。"""
        self._initial_bait_for_bite = None
        self.inputs.ensure_mouse_up()
        self._reset_fishing_cycle()
        self.log_updated.emit('运行状态已重置。')
    def _wait_for_popup_clear(self, timeout=5):
        """等待弹窗清除"""
        popup_region = cfg.get_rect('popup_exclamation')
        start_time = time.time()
        while self.running and time.time() - start_time < timeout:
            if not self.vision.find_template_popup('exclamation_grayscale', region=popup_region, threshold=0.7):
                return True
            self.msleep(200)
        return False
    def _is_runtime_popup_active(self):
        popup_region = cfg.get_rect('popup_exclamation')
        return self.vision.find_template_popup('exclamation_grayscale', region=popup_region, threshold=0.7)
    def _handle_runtime_popup(self, context: str, settle_duration: float=0.8):
        """Yield the current fishing action while the popup worker clears the dialog."""
        if not self._is_runtime_popup_active():
            return False
        else:
            self.inputs.ensure_mouse_up()
            self.log_updated.emit(f'{context}过程中检测到加时/AFK弹窗，等待处理...')
            if not self._wait_for_popup_clear(timeout=10):
                self.log_updated.emit('等待弹窗清除超时')
            if self.running and (not self.paused) and (settle_duration > 0):
                        self.smart_sleep(settle_duration)
            if self.running and (not self.paused):
                self.log_updated.emit(f'{context}已恢复，继续钓鱼。')
            return True
class PopupWorker(QThread):
    """一个专门用于在后台检测和处理游戏弹窗的独立工作线程。"""
    log_updated = Signal(str)
    def __init__(self):
        super().__init__()
        self.running = False
        self.vision = vision
        self.inputs = InputActions()
    def run(self):
        """QThread 的入口点，包含主循环，持续检测弹窗。"""
        self.running = True
        self.log_updated.emit('弹窗处理服务已启动。')
        minimized_log_printed = False
        while self.running:
            try:
                cfg.update_game_window()
                if cfg.screen_width <= 0 or cfg.screen_height <= 0:
                    if not minimized_log_printed:
                        self.log_updated.emit('检测到游戏窗口最小化，已暂停检测，等待窗口恢复...')
                        minimized_log_printed = True
                    self.msleep(1000)
                    continue
                if minimized_log_printed:
                    self.log_updated.emit('游戏窗口已恢复，继续检测弹窗。')
                    minimized_log_printed = False
                popup_region = cfg.get_rect('popup_exclamation')
                if self.vision.find_template_popup('exclamation_grayscale', region=popup_region, threshold=0.7):
                    self.log_updated.emit('检测到弹窗（加时/AFK），正在处理...')
                    if cfg.get_global_setting('enable_jiashi', True):
                        target_x, target_y = cfg.get_center_anchored_pos(cfg.BTN_JIASHI_YES)
                        self.log_updated.emit("已自动点击'是'。")
                    else:
                        target_x, target_y = cfg.get_center_anchored_pos(cfg.BTN_JIASHI_NO)
                        self.log_updated.emit("已自动点击'否'。")
                    self.inputs.click(target_x + cfg.window_offset_x, target_y + cfg.window_offset_y)
                    self.msleep(1000)
                self.msleep(500)
            except Exception as e:
                error_msg = str(e)
                if 'ScreenShotError' in error_msg or '_thread._local' in error_msg:
                    break
                elif 'KeyboardInterrupt' in error_msg:
                    break
                else:
                    self.log_updated.emit(f'[弹窗处理服务] 发生错误：{type(e).__name__}: {e}')
        self.log_updated.emit('弹窗处理服务已停止。')
    def stop(self):
        """安全地停止线程。"""
        self.running = False
        self.log_updated.emit('收到停止弹窗处理服务的信号。')
