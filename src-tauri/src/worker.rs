use crate::core::AppCore;
use crate::input;
use rand::Rng;
use std::sync::atomic::Ordering;
use std::sync::Arc;
use std::time::{Duration, Instant};

#[derive(Clone, Copy, PartialEq, Eq)]
enum State {
    FindingPrompt,
    WaitingForBite,
    ReelingIn,
}

/// 单轮寻找抛竿提示的扫描时长（秒）；找不到就回到主循环继续重试，不自动暂停（同原版）。
const CAST_PROMPT_SCAN_SECS: f64 = 10.0;
/// 等待咬钩 60 秒仍未咬钩后主动收线，最多按住收线多久（秒）。
const REEL_BACK_TIMEOUT_SECS: f64 = 20.0;
/// 抛竿前读取鱼饵数量的最大重试次数（每次间隔 200ms）。
const BAIT_READ_MAX_ATTEMPTS: u32 = 30;
/// 连续多少次以“未知鱼饵数量”兜底抛竿后仍读不到鱼饵数量，才放弃并暂停。
const UNKNOWN_BAIT_CAST_LIMIT: u32 = 3;

struct Fisher {
    core: Arc<AppCore>,
    state: State,
    waiting_bait: Option<i32>,
    last_reel_success: Option<String>,
    cast_no_effect_streak: u32,
    /// 连续以“未知鱼饵数量(-1)”兜底抛竿的次数，成功读到鱼饵数量后清零。
    bait_unknown_cast_streak: u32,
    pending_gamepad_reel_prime: bool,
    round_catch_count: u32,
}

pub fn run_worker_loop(core: Arc<AppCore>) {
    let mut f = Fisher {
        core,
        state: State::FindingPrompt,
        waiting_bait: None,
        last_reel_success: None,
        cast_no_effect_streak: 0,
        bait_unknown_cast_streak: 0,
        pending_gamepad_reel_prime: false,
        round_catch_count: 0,
    };
    // Wait until the user resumes for the first time (and keep waiting while paused).
    while !f.core.exiting.load(Ordering::SeqCst) {
        while f.core.paused.load(Ordering::SeqCst) && !f.core.exiting.load(Ordering::SeqCst) {
            f.reset_cycle();
            f.pending_gamepad_reel_prime = false;
            std::thread::sleep(Duration::from_millis(100));
        }
        if f.core.exiting.load(Ordering::SeqCst) {
            break;
        }
        f.reset_cycle();
        // 暂停恢复后先按当前画面识别状态，避免已抛竿时又从头等待抛竿。
        f.restore_state_after_resume();
        // 与原版一致：恢复运行（或首次启动）时，如果启用了手柄，首次收竿前同步一次鼠标输入
        f.pending_gamepad_reel_prime = f
            .core
            .config
            .lock()
            .unwrap()
            .global_settings
            .enable_gamepad;
        while f.core.is_active() {
            if f.core.vision.refresh_window().hwnd == 0 {
                f.core.pause(Some("未找到游戏窗口"));
                break;
            }
            match f.state {
                State::FindingPrompt => {
                    if f.cast_rod() {
                        f.state = State::WaitingForBite;
                    }
                }
                State::WaitingForBite => {
                    if f.wait_for_bite() {
                        f.state = State::ReelingIn;
                        f.handle_reeling_state();
                    } else {
                        f.reset_cycle();
                    }
                }
                State::ReelingIn => {
                    f.handle_reeling_state();
                }
            }
            if !f.core.is_active() {
                break;
            }
            let interval = f.current_preset().map(|p| p.cycle_interval).unwrap_or(0.1);
            if !f.smart_sleep(interval) {
                break;
            }
        }
        f.reset_cycle();
        f.round_catch_count = 0;
    }
    input::mouse_up_left();
}

impl Fisher {
    fn reset_cycle(&mut self) {
        self.waiting_bait = None;
        self.state = State::FindingPrompt;
        self.cast_no_effect_streak = 0;
    }

    fn restore_state_after_resume(&mut self) {
        let start = Instant::now();
        while start.elapsed().as_secs_f64() < 1.2 {
            if !self.core.is_active() {
                return;
            }
            if self.popup_shangyu_visible() {
                self.core.log("检测到当前处于渔获弹窗，正在恢复处理...");
                if self.close_catch_popup() {
                    self.sync_state_after_catch_popup();
                } else {
                    self.reset_cycle();
                }
                return;
            }
            if self.find_any_prompt("wait_bite") {
                self.waiting_bait = self.read_initial_bait();
                self.state = State::WaitingForBite;
                self.core.log("检测到当前已抛竿，恢复等待咬钩状态。");
                self.core.set_status("等待咬钩");
                return;
            }
            if self.find_any_prompt("cast_rod") || self.find_any_prompt("cast_rod_ice") {
                self.reset_cycle();
                return;
            }
            self.msleep(120);
        }
        if self.core.is_active() {
            self.core.log("未能识别当前钓鱼状态，重新寻找抛竿提示。");
        }
        self.reset_cycle();
    }

    fn current_preset(&self) -> Option<crate::model::Preset> {
        let cfg = self.core.config.lock().unwrap();
        cfg.current().cloned()
    }

    fn jitter_range(&self) -> i32 {
        self.core.config.lock().unwrap().global_settings.jitter_range
    }

    fn add_jitter(&self, base: f64) -> f64 {
        let j = self.jitter_range();
        if j <= 0 {
            return base;
        }
        let r = j as f64 / 100.0;
        let f = rand::thread_rng().gen_range(1.0 - r..=1.0 + r);
        let v = (base * f).max(0.01);
        (v * 1000.0).round() / 1000.0
    }

    fn sleep_interruptible(&self, secs: f64) -> bool {
        if secs <= 0.0 {
            return self.core.is_active();
        }
        let end = Instant::now() + Duration::from_secs_f64(secs);
        while Instant::now() < end {
            if !self.core.is_active() {
                return false;
            }
            let rem = end.saturating_duration_since(Instant::now());
            std::thread::sleep(rem.min(Duration::from_millis(20)));
        }
        self.core.is_active()
    }

    fn smart_sleep(&self, secs: f64) -> bool {
        self.sleep_interruptible(secs)
    }

    fn msleep(&self, ms: u64) {
        let end = Instant::now() + Duration::from_millis(ms);
        while Instant::now() < end {
            if !self.core.is_active() {
                return;
            }
            std::thread::sleep(Duration::from_millis(10).min(end.saturating_duration_since(Instant::now())));
        }
    }

    fn pause_with(&self, reason: &str) {
        self.core.pause(Some(reason));
    }

    fn find_any_prompt(&self, region: &str) -> bool {
        for key in ["F1_grayscale", "F2_grayscale"] {
            if self.core.vision.find_template_region(key, region, 0.8).is_some() {
                return true;
            }
        }
        false
    }

    // ---------------- bait reading ----------------
    fn get_bait_amount(&self, expect_double_digit: bool) -> Option<i32> {
        let v = self.core.vision.get_bait_amount();
        if expect_double_digit && v.map(|x| x < 10).unwrap_or(false) {
            None
        } else {
            v
        }
    }

    fn collect_bait_readings(&self, samples: usize, interval_ms: u64, expect_double_digit: bool) -> Vec<Option<i32>> {
        let mut out = Vec::with_capacity(samples.max(1));
        for i in 0..samples.max(1) {
            out.push(self.get_bait_amount(expect_double_digit));
            if i + 1 < samples.max(1) {
                self.msleep(interval_ms);
            }
        }
        out
    }

    fn select_stable_bait(readings: &[Option<i32>], reference: Option<i32>, max_delta: i32) -> Option<i32> {
        let mut valid: Vec<i32> = readings.iter().filter_map(|v| *v).filter(|v| *v >= 0).collect();
        if valid.is_empty() {
            return None;
        }
        let ref_valid = reference.filter(|r| *r >= 0);
        if let Some(r) = ref_valid {
            valid.retain(|v| (*v - r).abs() <= max_delta);
            if valid.is_empty() {
                return None;
            }
        }
        // counts and latest indices
        let mut counts: std::collections::HashMap<i32, usize> = std::collections::HashMap::new();
        let mut latest: std::collections::HashMap<i32, usize> = std::collections::HashMap::new();
        for (idx, v) in valid.iter().enumerate() {
            *counts.entry(*v).or_insert(0) += 1;
            latest.insert(*v, idx);
        }
        let mut vals: Vec<i32> = counts.keys().cloned().collect();
        vals.sort_by_key(|v| {
            let c = counts[v] as i64;
            let ref_key = ref_valid.map(|r| (*v - r).abs()).unwrap_or(0);
            let l = latest[v] as i64;
            (-c, ref_key, -l, *v)
        });
        vals.first().cloned()
    }

    fn read_stable_bait(&self, reference: Option<i32>, samples: usize, interval_ms: u64, max_delta: i32) -> Option<i32> {
        let expect_double = reference.map(|r| r >= 11).unwrap_or(false);
        let readings = self.collect_bait_readings(samples, interval_ms, expect_double);
        Self::select_stable_bait(&readings, reference, max_delta)
    }

    fn read_initial_bait(&self) -> Option<i32> {
        let readings = self.collect_bait_readings(3, 30, false);
        let stable = Self::select_stable_bait(&readings, None, 2)?;
        if stable >= 10 {
            return Some(stable);
        }
        if !readings.iter().any(|v| v.map(|x| x >= 10).unwrap_or(false)) {
            return Some(stable);
        }
        let confirmed = self.collect_bait_readings(4, 30, true);
        Some(Self::select_stable_bait(&confirmed, None, 2).unwrap_or(stable))
    }

    fn recover_truncated_baseline(&self, initial: Option<i32>) -> Option<i32> {
        let initial = initial?;
        if !(0..10).contains(&initial) {
            return None;
        }
        let recovered = self.read_initial_bait()?;
        if recovered < 10 {
            return None;
        }
        if recovered.to_string().ends_with(&initial.to_string()) {
            Some(recovered)
        } else {
            None
        }
    }

    fn confirm_bait_drop(&self, initial: Option<i32>, observed: Option<i32>, delay_ms: u64) -> (bool, Option<i32>) {
        let (Some(initial), Some(observed)) = (initial, observed) else { return (false, None) };
        if initial < 0 || observed >= initial {
            return (false, None);
        }
        self.msleep(delay_ms);
        let confirmed = self.read_stable_bait(Some(initial), 3, 20, 2);
        let dropped = match confirmed {
            Some(c) => {
                let d1 = initial - observed;
                let d2 = initial - c;
                (1..=2).contains(&d1) && (1..=2).contains(&d2)
            }
            None => false,
        };
        (dropped, confirmed)
    }

    // ---------------- popup runtime ----------------
    fn handle_runtime_popup(&mut self, context: &str, settle_duration: f64) -> bool {
        let Some(rect) = self.core.vision.rect("popup_exclamation") else { return false };
        let active_popup = self
            .core
            .vision
            .find_template_with_score("exclamation_grayscale", Some(rect), true, 0.7)
            .is_some();
        if !active_popup {
            return false;
        }
        input::mouse_up_left();
        self.core.log(format!("{context}过程中检测到加时/AFK弹窗，等待处理..."));
        let start = Instant::now();
        let mut cleared = false;
        while self.core.is_active() && start.elapsed().as_secs_f64() < 10.0 {
            if self
                .core
                .vision
                .find_template_with_score("exclamation_grayscale", Some(rect), true, 0.7)
                .is_none()
            {
                cleared = true;
                break;
            }
            std::thread::sleep(Duration::from_millis(200));
        }
        if !cleared {
            self.core.log("等待弹窗清除超时");
        }
        if self.core.is_active() && settle_duration > 0.0 {
            self.smart_sleep(settle_duration);
        }
        if self.core.is_active() {
            self.core.log(format!("{context}已恢复，继续钓鱼。"));
        }
        true
    }

    // ---------------- cast ----------------
    fn get_initial_bait_for_cast(&mut self) -> Option<i32> {
        for attempt in 0..BAIT_READ_MAX_ATTEMPTS {
            if self.core.exiting.load(Ordering::SeqCst) {
                return None;
            }
            while self.core.paused.load(Ordering::SeqCst) && !self.core.exiting.load(Ordering::SeqCst) {
                std::thread::sleep(Duration::from_millis(100));
            }
            if self.core.exiting.load(Ordering::SeqCst) {
                return None;
            }
            if self.handle_runtime_popup("抛竿阶段", 0.8) {
                continue;
            }
            if let Some(bait) = self.read_initial_bait() {
                self.core.log(format!("[调试] 抛竿前鱼饵数量: {bait}"));
                self.bait_unknown_cast_streak = 0;
                return Some(bait);
            }
            // 多次读不到时若抛竿提示已消失（角色离开/界面变化），交回主循环重新判断，不在这里暂停
            if attempt >= 3 && !(self.find_any_prompt("cast_rod") || self.find_any_prompt("cast_rod_ice")) {
                self.core.log("等待识别鱼饵数量期间抛竿提示消失，重新寻找抛竿提示。");
                return None;
            }
            self.msleep(200);
        }
        // 兜底：不因读不到鱼饵数量直接暂停，以“未知鱼饵数量(-1)”继续抛竿，等待咬钩阶段再自动获取基准
        self.bait_unknown_cast_streak = self.bait_unknown_cast_streak.saturating_add(1);
        if self.bait_unknown_cast_streak >= UNKNOWN_BAIT_CAST_LIMIT {
            self.bait_unknown_cast_streak = 0;
            self.core.log("错误: 抛竿前无法获取鱼饵数量。");
            self.pause_with("无法识别鱼饵数量");
            return None;
        }
        self.core.log(format!(
            "警告: 抛竿前无法识别鱼饵数量（连续第 {}/{} 次），跳过鱼饵基准直接抛竿，等待咬钩阶段会自动重试获取基准。",
            self.bait_unknown_cast_streak, UNKNOWN_BAIT_CAST_LIMIT
        ));
        Some(-1)
    }

    fn verify_cast_success(&mut self, key: &str, found_region: &str, initial_bait: i32) -> (bool, bool, bool) {
        let mut start = Instant::now();
        let timeout = 5.0f64;
        let mut checks = 0;
        let mut cast_icon_ever_gone = false;
        let mut next_bucket_check = 0.5f64;
        self.core.log("[诊断] 开始抛竿验证，超时时间: 5秒");
        while start.elapsed().as_secs_f64() < timeout {
            if !self.core.is_active() {
                return (false, cast_icon_ever_gone, false);
            }
            if self.handle_runtime_popup("抛竿验证", 0.8) {
                start = Instant::now();
                continue;
            }
            let cast_gone = self.core.vision.find_template_region(key, found_region, 0.8).is_none();
            let wait_appeared = self.core.vision.find_template_region(key, "wait_bite", 0.8).is_some();
            checks += 1;
            if cast_gone {
                cast_icon_ever_gone = true;
            }
            if cast_gone && wait_appeared {
                self.waiting_bait = Some(initial_bait);
                self.core.log("已抛竿, 进入等待咬钩状态。");
                self.core.set_status("等待咬钩");
                return (true, cast_icon_ever_gone, false);
            }
            let elapsed = start.elapsed().as_secs_f64();
            if !cast_gone && elapsed >= next_bucket_check {
                next_bucket_check = elapsed + 2.0;
                if self.detect_bucket_full() {
                    return (false, cast_icon_ever_gone, true);
                }
                if !self.core.is_active() {
                    return (false, cast_icon_ever_gone, false);
                }
            }
            self.msleep(200);
        }
        let elapsed = start.elapsed().as_secs_f64();
        self.core.log(format!("[诊断] 抛竿验证超时。检测次数: {checks}, 耗时: {elapsed:.2}秒"));
        (false, cast_icon_ever_gone, false)
    }

    fn handle_cast_verification_timeout(&mut self, mut initial_bait: Option<i32>, cast_icon_ever_gone: bool) -> bool {
        if let Some(init) = initial_bait {
            if self.core.is_active() {
                let mut final_bait = self.read_stable_bait(Some(init), 3, 20, 2);
                if final_bait.is_none() && (0..10).contains(&init) {
                    if let Some(recovered) = self.recover_truncated_baseline(Some(init)) {
                        self.core.log(format!("[调试] 初始鱼饵识别疑似截断，已校正基准: {init} -> {recovered}"));
                        initial_bait = Some(recovered);
                        final_bait = self.read_stable_bait(Some(recovered), 3, 20, 2);
                    }
                }
                let (dropped, confirmed) = self.confirm_bait_drop(initial_bait, final_bait, 50);
                if dropped {
                    self.core.log(format!(
                        "鱼饵减少 ({:?} -> {:?} -> {:?}) 但未成功进入收线，判定为鱼跑了。",
                        initial_bait, final_bait, confirmed
                    ));
                    return false;
                }
            }
        }
        if !self.core.is_active() {
            self.core.log("抛竿验证期间被手动暂停或停止，重置状态。");
            return false;
        }
        if !cast_icon_ever_gone {
            let bait = self.read_stable_bait(initial_bait, 3, 20, 2);
            if bait == Some(0) {
                self.cast_no_effect_streak = 0;
                self.core.log("鱼饵用完了。");
                self.pause_with("没有鱼饵了");
            } else if self.detect_bucket_full() {
                self.cast_no_effect_streak = 0;
                self.core.log("检测到游戏提示：鱼桶满了，无法钓鱼。");
                self.pause_with("鱼桶已满");
            } else {
                self.cast_no_effect_streak = self.cast_no_effect_streak.saturating_add(1);
                if self.cast_no_effect_streak >= 3 {
                    self.core.log("连续 3 次抛竿未生效，请检查鱼桶是否已满、鱼饵或游戏状态。");
                    self.cast_no_effect_streak = 0;
                    self.pause_with("连续抛竿未生效");
                } else {
                    self.core.log(format!(
                        "未检测到“鱼桶满了，无法钓鱼”提示，抛竿未生效（第 {}/3 次），将重新尝试。",
                        self.cast_no_effect_streak
                    ));
                }
            }
            false
        } else {
            self.core.log("抛竿验证超时，将重新尝试。");
            false
        }
    }

    fn detect_bucket_full(&self) -> bool {
        let Some(img) = self.core.vision.full_screenshot() else {
            return false;
        };
        match self.core.ocr.detect_bucket_full(&img) {
            Ok(hit) => hit,
            Err(e) => {
                self.core.log(format!("[诊断] 检查“鱼桶满了，无法钓鱼”提示失败: {e}"));
                false
            }
        }
    }

    fn cast_rod(&mut self) -> bool {
        if self.core.exiting.load(Ordering::SeqCst) {
            return false;
        }
        self.core.set_status("抛竿阶段");
        self.core.log("正在寻找抛竿提示...");
        let start = Instant::now();
        let timeout = CAST_PROMPT_SCAN_SECS;
        let mut start = start;
        while start.elapsed().as_secs_f64() < timeout {
            if !self.core.is_active() {
                return false;
            }
            if crate::vision::find_game_window().0.is_null() {
                self.pause_with("未找到游戏窗口");
                return false;
            }
            if self.handle_runtime_popup("抛竿阶段", 0.8) {
                start = Instant::now();
                continue;
            }
            let mut found: Option<(&'static str, &'static str)> = None;
            'outer: for key in ["F1_grayscale", "F2_grayscale"] {
                for region in ["cast_rod", "cast_rod_ice"] {
                    if self.core.vision.find_template_region(key, region, 0.8).is_some() {
                        found = Some((key, region));
                        break 'outer;
                    }
                }
            }
            if let Some((key, found_region)) = found {
                self.core.log("检测到抛竿提示, 准备抛竿。");
                let Some(initial_bait) = self.get_initial_bait_for_cast() else {
                    return false;
                };
                input::mouse_down_left();
                self.smart_sleep(self.current_preset().map(|p| p.cast_time).unwrap_or(0.1));
                input::mouse_up_left();
                if !self.core.is_active() {
                    return false;
                }
                if !self.sleep_interruptible(1.0) {
                    return false;
                }
                let (success, gone, bucket_full) = self.verify_cast_success(key, found_region, initial_bait);
                if success {
                    self.cast_no_effect_streak = 0;
                    return true;
                }
                if bucket_full {
                    self.cast_no_effect_streak = 0;
                    self.core.log("检测到游戏提示：鱼桶满了，无法钓鱼。");
                    self.pause_with("鱼桶已满");
                    return false;
                }
                return self.handle_cast_verification_timeout(Some(initial_bait), gone);
            }
            self.msleep(200);
        }
        // 与原版一致：一轮找不到抛竿提示不自动暂停，回到主循环继续重试；
        // 玩家离开（失焦暂停、WASD/摇杆持续移动暂停）仍由对应机制负责暂停。
        self.core.log("抛竿超时, 未找到抛竿提示。");
        false
    }

    // ---------------- waiting for bite ----------------
    fn check_for_unhook(&self, initial_bait: Option<i32>) -> bool {
        let check_bait = self.read_stable_bait(initial_bait, 3, 20, 2);
        let (dropped, confirmed) = self.confirm_bait_drop(initial_bait, check_bait, 30);
        if dropped {
            if self.find_any_prompt("cast_rod") || self.find_any_prompt("cast_rod_ice") {
                self.core.log(format!(
                    "鱼饵减少 ({:?} -> {:?} -> {:?}) 且抛竿图标出现，错过咬钩，鱼跑了！",
                    initial_bait, check_bait, confirmed
                ));
                return true;
            }
        }
        false
    }

    fn get_initial_bait_for_bite(&mut self) -> Option<i32> {
        // 只有真实的鱼饵数量才直接沿用；-1 表示抛竿前没读到，进入下面的重试流程再试
        if let Some(b) = self.waiting_bait.take() {
            if b >= 0 {
                self.core.log(format!("初始鱼饵数量: {b}"));
                return Some(b);
            }
        }
        self.core.log("抛竿阶段未获取到鱼饵数量，尝试重新获取...");
        for attempt in 0..10 {
            if self.core.exiting.load(Ordering::SeqCst) {
                return None;
            }
            while self.core.paused.load(Ordering::SeqCst) && !self.core.exiting.load(Ordering::SeqCst) {
                std::thread::sleep(Duration::from_millis(100));
            }
            if self.core.exiting.load(Ordering::SeqCst) {
                return None;
            }
            if self.handle_runtime_popup("等待咬钩", 0.8) {
                continue;
            }
            if let Some(b) = self.read_initial_bait() {
                self.core.log(format!("初始鱼饵数量: {b}"));
                self.bait_unknown_cast_streak = 0;
                return Some(b);
            }
            if attempt > 0 && attempt % 3 == 0 {
                if self.find_any_prompt("cast_rod") || self.find_any_prompt("cast_rod_ice") {
                    self.core.log("检测到抛竿图标，可能未抛竿成功或已超时。重置循环。");
                    return None;
                }
            }
            self.smart_sleep(0.3);
        }
        self.core.log("警告: 无法获取初始鱼饵数量，将监控任意鱼饵变化。");
        Some(-1)
    }

    fn wait_for_bite(&mut self) -> bool {
        if !self.core.is_active() {
            return false;
        }
        self.core.set_status("等待咬钩");
        self.core.log("等待鱼饵数量减少...");
        let Some(mut initial_bait) = self.get_initial_bait_for_bite() else {
            return false;
        };
        let mut start = Instant::now();
        let timeout = 60.0f64;
        let mut last_known_bait = initial_bait;
        let mut consecutive_none = 0;
        let mut none_warned = false;
        let mut total_checks = 0;
        while start.elapsed().as_secs_f64() < timeout {
            if !self.core.is_active() {
                return false;
            }
            if self.handle_runtime_popup("等待咬钩", 0.8) {
                start = Instant::now();
                continue;
            }
            let current_bait = self.read_stable_bait(Some(initial_bait), 3, 20, 2);
            total_checks += 1;
            if let Some(cur) = current_bait {
                consecutive_none = 0;
                none_warned = false;
                if initial_bait == -1 {
                    initial_bait = cur;
                    last_known_bait = cur;
                    self.bait_unknown_cast_streak = 0;
                    self.core.log(format!("已获取基准鱼饵数量: {initial_bait}"));
                    self.msleep(50);
                    continue;
                }
                last_known_bait = cur;
                if cur < initial_bait {
                    let (dropped, confirm) = self.confirm_bait_drop(Some(initial_bait), Some(cur), 30);
                    let detail = if confirm == Some(cur) {
                        format!("{} -> {}，复核一致", initial_bait, cur)
                    } else {
                        format!(
                            "{} -> {} -> {}",
                            initial_bait, cur, confirm.map(|v| v.to_string()).unwrap_or_else(|| "未识别".into())
                        )
                    };
                    if dropped {
                        self.core.log(format!(
                            "检测到鱼饵数量减少（{}），判定为咬钩。",
                            detail
                        ));
                        return true;
                    } else {
                        self.core.log(format!(
                            "[调试] 疑似过渡帧，忽略（{}）",
                            detail
                        ));
                    }
                } else if cur > initial_bait {
                    self.core.log(format!("[调试] 检测到鱼饵数量上浮，忽略 ({} -> {})", initial_bait, cur));
                }
            } else {
                consecutive_none += 1;
                if consecutive_none == 12 || consecutive_none == 6 {
                    if let Some(recovered) = self.recover_truncated_baseline(Some(initial_bait)) {
                        self.core.log(format!("[调试] 初始鱼饵识别疑似截断，已重设基准: {initial_bait} -> {recovered}"));
                        initial_bait = recovered;
                        last_known_bait = recovered;
                        consecutive_none = 0;
                        self.msleep(50);
                        continue;
                    }
                }
                if consecutive_none == 20 && !none_warned {
                    none_warned = true;
                    self.core.log("[诊断] 连续多次未识别到鱼饵数量，继续等待咬钩（最长 60 秒）。");
                }
            }
            if total_checks % 20 == 0 {
                if self.check_for_unhook(Some(initial_bait)) {
                    return false;
                }
                // 等待期间出现抛竿提示，说明鱼线已收回（手动收杆、鱼跑了或脱钩）。
                if self.find_any_prompt("cast_rod") || self.find_any_prompt("cast_rod_ice") {
                    std::thread::sleep(Duration::from_millis(120));
                    if self.find_any_prompt("cast_rod") || self.find_any_prompt("cast_rod_ice") {
                        self.core.log("等待咬钩期间检测到抛竿提示，判定鱼线已收回，重新准备下一竿。");
                        return false;
                    }
                }
            }
            self.msleep(50);
        }
        self.core.log(format!(
            "等待咬钩超时（60 秒）。最后已知鱼饵: {}, 初始: {}",
            last_known_bait, initial_bait
        ));
        if !self.core.is_active() {
            return false;
        }
        // 超时后不被动干等：直接收线，直到抛竿提示重新出现；返回 false 让主循环回到抛竿流程重新抛竿。
        self.reel_back_until_cast_prompt();
        false
    }

    /// 等待咬钩超时后的主动收线：按住左键收线，直到画面上重新出现抛竿提示。
    fn reel_back_until_cast_prompt(&mut self) -> bool {
        self.core.set_status("超时收线");
        self.core.log("等待咬钩超时，开始收线，等待抛竿提示出现...");
        let mut start = Instant::now();
        input::mouse_down_left();
        loop {
            if !self.core.is_active() {
                input::mouse_up_left();
                return false;
            }
            // 收线过程中弹出加时/AFK 弹窗：先松开鼠标交给弹窗服务处理，清除后继续收线。
            if self.handle_runtime_popup("超时收线", 0.8) {
                if !self.core.is_active() {
                    return false;
                }
                input::mouse_down_left();
                start = Instant::now();
                continue;
            }
            if self.find_any_prompt("cast_rod") || self.find_any_prompt("cast_rod_ice") {
                input::mouse_up_left();
                self.core.log("收线完成，检测到抛竿提示，准备重新抛竿。");
                return true;
            }
            if start.elapsed().as_secs_f64() >= REEL_BACK_TIMEOUT_SECS {
                input::mouse_up_left();
                self.core.log("收线超时，未检测到抛竿提示。");
                return false;
            }
            self.msleep(50);
        }
    }

    // ---------------- reel in ----------------
    fn confirm_star(&self) -> bool {
        let Some(rect) = self.core.vision.rect("reel_in_star") else { return false };
        if self.core.vision.find_template_with_score("star_grayscale", Some(rect), false, 0.7).is_none() {
            return false;
        }
        std::thread::sleep(Duration::from_millis(150));
        self.core.vision.find_template_with_score("star_grayscale", Some(rect), false, 0.7).is_some()
    }

    fn popup_shangyu_visible(&self) -> bool {
        let Some(rect) = self.core.vision.rect("shangyu") else { return false };
        for key in ["shangyu_grayscale", "shoubing_shangyu_grayscale"] {
            if self.core.vision.find_template_with_score(key, Some(rect), false, 0.8).is_some() {
                return true;
            }
        }
        false
    }

    fn check_reel_escape(&self) -> bool {
        if !(self.find_any_prompt("cast_rod") || self.find_any_prompt("cast_rod_ice")) {
            return false;
        }
        std::thread::sleep(Duration::from_millis(120));
        if !(self.find_any_prompt("cast_rod") || self.find_any_prompt("cast_rod_ice")) {
            self.core.log("抛竿提示一闪而过，继续确认收线状态。");
            return false;
        }
        self.core.log("收线过程中检测到抛竿提示，判定为鱼跑了！");
        self.core.set_status("鱼跑了!");
        true
    }

    fn prime_gamepad_reel_input(&mut self) -> bool {
        if !self.pending_gamepad_reel_prime {
            return true;
        }
        self.pending_gamepad_reel_prime = false;
        let enabled = self.core.config.lock().unwrap().global_settings.enable_gamepad;
        if !enabled {
            return true;
        }
        self.core.log("手柄模式：首次收竿前同步鼠标输入。");
        input::mouse_up_left();
        input::mouse_down_left();
        self.msleep(30);
        input::mouse_up_left();
        if !self.core.is_active() {
            return false;
        }
        std::thread::sleep(Duration::from_millis(20));
        self.core.is_active()
    }

    fn reel_in(&mut self) -> bool {
        if !self.core.is_active() {
            return false;
        }
        if !self.prime_gamepad_reel_input() {
            return false;
        }
        self.last_reel_success = None;
        self.core.set_status("上鱼了! 开始收竿!");
        self.core.log("进入收放线循环...");
        let Some(preset) = self.current_preset() else { return false };
        let smart = preset.is_smart();
        let pull_duration = if smart { 30.0 } else { preset.reel_in_time.unwrap_or(30.0) };
        let smart_threshold = preset.smart_velocity_threshold.unwrap_or(15.0);
        let release_time = preset.release_time;
        let max_pulls = preset.max_pulls.max(1);
        let mut attempt_index = 0;
        while attempt_index < max_pulls {
            if !self.core.is_active() {
                return false;
            }
            if self.handle_runtime_popup("收线阶段", 0.8) {
                continue;
            }
            self.core.log(format!("第 {}/{} 次尝试: 收线...", attempt_index + 1, max_pulls));
            let mut pull_start = Instant::now();
            let mut consecutive_unknown = 0;
            let mut critical_streak = 0;
            let mut velocity_start: Option<Instant> = None;
            let mut velocity_angle = 0.0f64;
            let mut unhook_counter = 0;
            let mut fish_escaped = false;
            input::mouse_down_left();
            while pull_start.elapsed().as_secs_f64() < pull_duration {
                if !self.core.is_active() {
                    input::mouse_up_left();
                    return false;
                }
                let popup_started = Instant::now();
                if self.handle_runtime_popup("收线阶段", 0.8) {
                    if !self.core.is_active() {
                        input::mouse_up_left();
                        return false;
                    }
                    if let Some(shifted) = pull_start.checked_add(popup_started.elapsed()) {
                        pull_start = shifted;
                    }
                    consecutive_unknown = 0;
                    critical_streak = 0;
                    velocity_start = None;
                    unhook_counter = 0;
                    input::mouse_down_left();
                }
                if smart {
                    let (status, dist, angle) = self.core.vision.get_tension_status();
                    let now = Instant::now();
                    let elapsed = pull_start.elapsed().as_secs_f64();
                    let valid = (status == "safe" || status == "critical") && dist >= 0.0;
                    if angle != -999.0 && valid {
                        if velocity_start.is_none() {
                            velocity_start = Some(now);
                            velocity_angle = angle;
                        }
                        if let Some(vs) = velocity_start {
                            let dt = now.duration_since(vs).as_secs_f64();
                            if dt >= 0.2 {
                                let delta = angle - velocity_angle;
                                if delta.abs() < 100.0 {
                                    let speed = delta / dt;
                                    if speed > smart_threshold {
                                        break;
                                    }
                                }
                                velocity_start = Some(now);
                                velocity_angle = angle;
                            }
                        }
                    } else {
                        velocity_start = None;
                    }
                    if status == "critical" && elapsed >= 0.2 {
                        critical_streak += 1;
                    } else {
                        critical_streak = 0;
                    }
                    if status == "critical" {
                        if critical_streak >= 2 && attempt_index > 0 {
                            self.core.log(format!("⚠️ 张力过高，距离危险区 {:.1}°，立即放线。", dist));
                        }
                        if critical_streak >= 2 {
                            break;
                        }
                    }
                    if status == "unknown" {
                        consecutive_unknown += 1;
                        if consecutive_unknown >= 10 {
                            self.core.log("连续丢失张力识别结果（指针或危险区），切换到安全放线。");
                            break;
                        }
                    } else {
                        consecutive_unknown = 0;
                    }
                }
                if self.confirm_star() {
                    self.last_reel_success = Some("star".into());
                    self.core.log("检测到收线成功信号，判定为上鱼成功。");
                    input::mouse_up_left();
                    return true;
                }
                unhook_counter += 1;
                if unhook_counter >= 4 {
                    unhook_counter = 0;
                    if self.check_reel_escape() {
                        fish_escaped = true;
                        break;
                    }
                }
                self.msleep(50);
            }
            input::mouse_up_left();
            if fish_escaped {
                return false;
            }
            self.core.log("放线...");
            let sleep_duration = self.add_jitter(release_time);
            let mut release_start = Instant::now();
            while release_start.elapsed().as_secs_f64() < sleep_duration {
                if !self.core.is_active() {
                    return false;
                }
                let popup_started = Instant::now();
                if self.handle_runtime_popup("收线阶段", 0.8) {
                    if !self.core.is_active() {
                        return false;
                    }
                    if let Some(shifted) = release_start.checked_add(popup_started.elapsed()) {
                        release_start = shifted;
                    }
                    continue;
                }
                if self.confirm_star() {
                    self.last_reel_success = Some("star".into());
                    self.core.log("检测到收线成功信号，判定为上鱼成功。");
                    return true;
                }
                if self.core.vision.find_template_region("shangyu_grayscale", "shangyu", 0.8).is_some() {
                    self.last_reel_success = Some("popup".into());
                    self.core.log("检测到'收起'按钮，判定为上鱼成功。");
                    return true;
                }
                self.msleep(50);
            }
            if self.check_reel_escape() {
                return false;
            }
            attempt_index += 1;
        }
        self.core.log("达到最大拉竿次数，仍未检测到星星。");
        false
    }

    // ---------------- after catch ----------------
    fn handle_reeling_state(&mut self) {
        let finished = self.reel_in();
        if !finished {
            self.reset_cycle();
            return;
        }
        self.round_catch_count = self.round_catch_count.saturating_add(1);
        let catch_index = self.round_catch_count;
        self.record_catch_non_blocking(catch_index);
        self.core.log("收起渔获, 准备下一轮。");
        let closed = self.close_catch_popup();
        if closed {
            self.sync_state_after_catch_popup();
        }
    }

    fn close_catch_popup(&mut self) -> bool {
        for attempt in 0..10 {
            if !self.core.is_active() {
                return false;
            }
            if !self.popup_shangyu_visible() {
                if attempt > 0 {
                    self.core.log("渔获弹窗已关闭");
                }
                return true;
            }
            self.msleep(100);
            input::mouse_down_left();
            std::thread::sleep(Duration::from_millis(10));
            input::mouse_up_left();
            let settle = Instant::now();
            while settle.elapsed().as_secs_f64() < 0.8 {
                if !self.core.is_active() {
                    return false;
                }
                if !self.popup_shangyu_visible() {
                    self.core.log("渔获弹窗已关闭");
                    return true;
                }
                if self.find_any_prompt("wait_bite") {
                    self.core.log("检测到已进入等待咬钩界面，停止额外点击");
                    return true;
                }
                if self.find_any_prompt("cast_rod") || self.find_any_prompt("cast_rod_ice") {
                    self.core.log("检测到抛竿提示已恢复，停止额外点击");
                    return true;
                }
                self.msleep(100);
            }
        }
        if self.core.is_active() {
            self.core.log("警告: 渔获弹窗可能未完全关闭，继续下一轮");
        }
        false
    }

    fn refresh_waiting_baseline(&mut self) {
        for _ in 0..5 {
            if !self.core.is_active() {
                break;
            }
            if let Some(b) = self.read_initial_bait() {
                self.waiting_bait = Some(b);
                return;
            }
            self.msleep(100);
        }
        self.waiting_bait = None;
    }

    fn sync_state_after_catch_popup(&mut self) {
        let cast_time = self.current_preset().map(|p| p.cast_time).unwrap_or(0.1);
        let deadline = 1.2f64.max(cast_time + 0.8);
        let start = Instant::now();
        let mut stable_checks = 0;
        while start.elapsed().as_secs_f64() < deadline {
            if !self.core.is_active() {
                return;
            }
            if self.find_any_prompt("wait_bite") {
                self.refresh_waiting_baseline();
                self.core.log("检测到已抛竿，直接进入等待咬钩状态");
                self.state = State::WaitingForBite;
                return;
            }
            if self.find_any_prompt("cast_rod") || self.find_any_prompt("cast_rod_ice") {
                stable_checks += 1;
                if stable_checks >= 3 {
                    self.reset_cycle();
                    return;
                }
            } else {
                stable_checks = 0;
            }
            self.msleep(100);
        }
        self.reset_cycle();
    }

    fn record_catch_non_blocking(&mut self, catch_index: u32) {
        if !self.core.is_active() {
            return;
        }
        self.core.set_status("记录渔获(后台)");
        let success_signal = self.last_reel_success.clone();
        let is_popup = success_signal.as_deref() == Some("popup");
        let settle_delay = if is_popup { 0.6 } else { 0.35 };
        let frame_count = if is_popup { 4 } else { 3 };
        let interval_ms = if is_popup { 100 } else { 80 };
        std::thread::sleep(Duration::from_secs_f64(settle_delay));
        let mut frames = Vec::new();
        for _ in 0..frame_count {
            if let Some(img) = self.core.vision.capture_region("ocr_area") {
                frames.push(img);
            }
            std::thread::sleep(Duration::from_millis(interval_ms));
        }
        if frames.is_empty() {
            self.core.log("未采集到有效渔获快照，回退到同步识别。");
            if let Some(img) = self.core.vision.capture_region("ocr_area") {
                frames.push(img);
            } else {
                return;
            }
        }
        let core = self.core.clone();
        std::thread::spawn(move || {
            let log_core = core.clone();
            let log_cb = move |msg: String| log_core.log(msg);
            match core.ocr.recognize_catch_frames(&frames, &log_cb) {
                Some(data) => match core.ocr.validate_catch_name(&data) {
                    Err(e) => core.log(format!("渔获名称校验失败，已忽略本次识别结果: {e}")),
                    Ok(()) => {
                        let name = if !data.canonical_name.trim().is_empty() {
                            data.canonical_name.trim().to_string()
                        } else {
                            data.name.trim().to_string()
                        };
                        // 重量识别失败时记 0.0，与其余日志里的重量写法保持一致。
                        let weight = if data.weight == 0.0 { "0.0".to_string() } else { format!("{}", data.weight) };
                        let caught_at = core.log_with_time(format!("本轮第{catch_index}条: {name}, 重量: {weight}kg, 品质: {}", data.quality));
                        core.record_catch(&name, Some(&data.quality), data.weight, &caught_at);
                    }
                },
                None => core.log("后台渔获识别失败。"),
            }
        });
    }
}