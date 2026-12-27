use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{Arc, Mutex};
use std::thread;
use std::time::{Duration, Instant};

use rand::Rng;
use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AutoClickerStatus {
    pub running: bool,
    pub mode: String,
    pub action: String,
    pub interval_ms: u64,
    pub clicks_sent: u64,
    pub last_x: i32,
    pub last_y: i32,
}

pub struct AutoClickerEngine {
    running: Arc<AtomicBool>,
    session_gen: Arc<AtomicU64>,
    clicks_sent: Arc<AtomicU64>,
    config: Mutex<AutoClickerConfig>,
}

impl Drop for AutoClickerEngine {
    fn drop(&mut self) {
        self.running.store(false, Ordering::SeqCst);
        self.session_gen.fetch_add(1, Ordering::SeqCst);
    }
}

#[derive(Clone)]
struct AutoClickerConfig {
    mode: String,
    action: String,
    interval_ms: u64,
    jitter_percent: u64,
    pixel_jitter_px: i32,
    repeat_count: u64,
}

impl Default for AutoClickerEngine {
    fn default() -> Self {
        Self {
            running: Arc::new(AtomicBool::new(false)),
            session_gen: Arc::new(AtomicU64::new(0)),
            clicks_sent: Arc::new(AtomicU64::new(0)),
            config: Mutex::new(AutoClickerConfig {
                mode: "cursor".into(),
                action: "left".into(),
                interval_ms: 150,
                jitter_percent: 15,
                pixel_jitter_px: 2,
                repeat_count: 0,
            }),
        }
    }
}

impl AutoClickerEngine {
    pub fn cursor_position() -> (i32, i32) {
        #[cfg(windows)]
        {
            use windows_sys::Win32::Foundation::POINT;
            use windows_sys::Win32::UI::WindowsAndMessaging::GetCursorPos;

            let mut pt = POINT { x: 0, y: 0 };
            // SAFETY: Valid mutable pointer to stack POINT struct.
            unsafe {
                if GetCursorPos(&mut pt) != 0 {
                    return (pt.x, pt.y);
                }
            }
        }
        (0, 0)
    }

    pub fn status(&self) -> AutoClickerStatus {
        let (x, y) = Self::cursor_position();
        let cfg = self.config.lock().map(|g| g.clone()).unwrap_or(AutoClickerConfig {
            mode: "cursor".into(),
            action: "left".into(),
            interval_ms: 150,
            jitter_percent: 15,
            pixel_jitter_px: 2,
            repeat_count: 0,
        });
        AutoClickerStatus {
            running: self.running.load(Ordering::Acquire),
            mode: cfg.mode,
            action: cfg.action,
            interval_ms: cfg.interval_ms,
            clicks_sent: self.clicks_sent.load(Ordering::Acquire),
            last_x: x,
            last_y: y,
        }
    }

    pub fn stop(&self) -> AutoClickerStatus {
        self.running.store(false, Ordering::SeqCst);
        self.session_gen.fetch_add(1, Ordering::SeqCst);
        self.status()
    }

    pub fn start(
        &self,
        mode: String,
        action: String,
        interval_ms: u64,
        jitter_percent: u64,
        pixel_jitter_px: i32,
        repeat_count: u64,
    ) -> AutoClickerStatus {
        if self.running.swap(true, Ordering::SeqCst) {
            return self.status();
        }
        let my_gen = self.session_gen.fetch_add(1, Ordering::SeqCst) + 1;
        self.clicks_sent.store(0, Ordering::Release);
        let anchor = Self::cursor_position();
        let cfg = AutoClickerConfig {
            mode,
            action: action.clone(),
            interval_ms: interval_ms.clamp(25, 60_000),
            jitter_percent: jitter_percent.min(50),
            pixel_jitter_px: pixel_jitter_px.clamp(0, 20),
            repeat_count,
        };
        if let Ok(mut guard) = self.config.lock() {
            *guard = cfg.clone();
        }

        let running = Arc::clone(&self.running);
        let session_gen = Arc::clone(&self.session_gen);
        let clicks_sent = Arc::clone(&self.clicks_sent);
        thread::spawn(move || {
            let mut rng = rand::rng();
            let mut sent = 0u64;
            while running.load(Ordering::Acquire) && session_gen.load(Ordering::Acquire) == my_gen {
                if is_global_stop_hotkey_pressed() {
                    running.store(false, Ordering::SeqCst);
                    break;
                }
                send_win_click(&cfg.mode, anchor, &cfg.action, cfg.pixel_jitter_px, &mut rng);
                sent += 1;
                clicks_sent.store(sent, Ordering::Release);
                if cfg.repeat_count > 0 && sent >= cfg.repeat_count {
                    running.store(false, Ordering::Release);
                    break;
                }
                let jitter_range = (cfg.interval_ms * cfg.jitter_percent) / 100;
                let delay = if jitter_range > 0 {
                    let delta = rng.random_range(0..=(jitter_range * 2));
                    cfg.interval_ms.saturating_add(delta).saturating_sub(jitter_range).max(25)
                } else {
                    cfg.interval_ms
                };
                let target = Instant::now() + Duration::from_millis(delay);
                while running.load(Ordering::Acquire)
                    && session_gen.load(Ordering::Acquire) == my_gen
                    && Instant::now() < target
                {
                    if is_global_stop_hotkey_pressed() {
                        running.store(false, Ordering::SeqCst);
                        break;
                    }
                    thread::sleep(Duration::from_millis(15));
                }
            }
        });

        self.status()
    }
}

fn is_global_stop_hotkey_pressed() -> bool {
    #[cfg(windows)]
    {
        use windows_sys::Win32::UI::Input::KeyboardAndMouse::GetAsyncKeyState;
        const VK_F6: i32 = 0x75;
        const VK_ESCAPE: i32 = 0x1B;
        // SAFETY: Stateless Win32 key-state query.
        unsafe { (GetAsyncKeyState(VK_F6) as u16 & 0x8000) != 0 || (GetAsyncKeyState(VK_ESCAPE) as u16 & 0x8000) != 0 }
    }
    #[cfg(not(windows))]
    {
        false
    }
}

fn send_win_click(mode: &str, anchor: (i32, i32), action: &str, pixel_jitter: i32, rng: &mut impl rand::Rng) {
    #[cfg(windows)]
    {
        use windows_sys::Win32::UI::Input::KeyboardAndMouse::{
            SendInput, INPUT, INPUT_0, INPUT_MOUSE, MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP,
            MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP, MOUSEINPUT,
        };
        use windows_sys::Win32::UI::WindowsAndMessaging::SetCursorPos;

        let (down_flag, up_flag) = if action.eq_ignore_ascii_case("right") {
            (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP)
        } else {
            (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP)
        };

        let dx = if pixel_jitter > 0 { rng.random_range(-pixel_jitter..=pixel_jitter) } else { 0 };
        let dy = if pixel_jitter > 0 { rng.random_range(-pixel_jitter..=pixel_jitter) } else { 0 };

        let fixed_mode = mode.eq_ignore_ascii_case("fixed");
        let base = if fixed_mode { anchor } else { AutoClickerEngine::cursor_position() };

        let mk = |flags: u32| INPUT {
            r#type: INPUT_MOUSE,
            Anonymous: INPUT_0 {
                mi: MOUSEINPUT {
                    dx: 0,
                    dy: 0,
                    mouseData: 0,
                    dwFlags: flags,
                    time: 0,
                    dwExtraInfo: 0,
                },
            },
        };

        // Anchor jitter strictly around start (fixed) or current cursor (cursor) so it never random-walks away.
        // SAFETY: Valid Win32 cursor coordinate call before click dispatch.
        unsafe {
            if dx != 0 || dy != 0 || fixed_mode {
                let _ = SetCursorPos(base.0 + dx, base.1 + dy);
            }
            let single = [mk(down_flag), mk(up_flag)];
            SendInput(single.len() as u32, single.as_ptr(), std::mem::size_of::<INPUT>() as i32);
            if action.eq_ignore_ascii_case("double") {
                thread::sleep(Duration::from_millis(5));
                SendInput(single.len() as u32, single.as_ptr(), std::mem::size_of::<INPUT>() as i32);
            }
            if !fixed_mode && (dx != 0 || dy != 0) {
                let _ = SetCursorPos(base.0, base.1);
            }
        }
    }
    #[cfg(not(windows))]
    {
        let _ = (mode, anchor, action, pixel_jitter, rng);
    }
}
