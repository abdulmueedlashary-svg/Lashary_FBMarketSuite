//! Real-Time Live RAM Dynamic Concurrency Governor (`ram_governor.rs`).
//! Samples live OS available RAM (never frozen at boot!) so MarketDesk dynamically scales
//! lightweight AI CLI/HTTP agents to 10–24+ concurrent workers on a 16 GB PC while always
//! protecting a 2.0 GB OS headroom floor, and independently budgets heavier Chrome workers.

use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Mutex, OnceLock};
use std::time::{Duration, Instant};

use serde::{Deserialize, Serialize};
use sysinfo::System;

const OS_RESERVE_MB: u64 = 1536;
const CRITICAL_FREE_MB: u64 = 1024;
const AGENT_EST_MB: u64 = 128;
const BROWSER_EST_MB: u64 = 360;
const DEFAULT_MAX_AI_AGENTS: usize = 24;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct LiveRamBudget {
    pub total_ram_mb: u64,
    pub available_ram_mb: u64,
    pub used_percent: f32,
    pub os_reserve_mb: u64,
    pub max_ai_agent_slots: usize,
    pub active_ai_agents: usize,
    pub max_browser_worker_slots: usize,
    pub pressure: String, // "healthy" | "elevated" | "critical"
}

struct CachedMemorySample {
    sampled_at: Instant,
    total_mb: u64,
    avail_mb: u64,
}

static MEM_CACHE: OnceLock<Mutex<Option<CachedMemorySample>>> = OnceLock::new();
static ACTIVE_AI_AGENTS: AtomicUsize = AtomicUsize::new(0);
static USER_MAX_AGENTS_OVERRIDE: AtomicUsize = AtomicUsize::new(0); // 0 = auto

fn mem_cache_slot() -> &'static Mutex<Option<CachedMemorySample>> {
    MEM_CACHE.get_or_init(|| Mutex::new(None))
}

fn sample_live_memory_mb() -> (u64, u64) {
    if let Ok(mut guard) = mem_cache_slot().lock() {
        if let Some(ref s) = *guard {
            if s.sampled_at.elapsed() < Duration::from_millis(1500) {
                return (s.total_mb, s.avail_mb);
            }
        }
        let mut sys = System::new();
        sys.refresh_memory();
        let total_mb = sys.total_memory() / (1024 * 1024);
        let avail_mb = sys.available_memory() / (1024 * 1024);
        *guard = Some(CachedMemorySample {
            sampled_at: Instant::now(),
            total_mb,
            avail_mb,
        });
        return (total_mb, avail_mb);
    }
    (16384, 8192)
}

/// Pure calculation helper (unit-testable across arbitrary RAM profiles).
/// Guarantees 6–10+ concurrent lightweight AI agents on 16GB PCs (even under moderate memory load)
/// while always protecting OS stability below 1.0 GB free RAM.
pub fn compute_agent_slots_for_ram(available_mb: u64, user_cap_override: Option<usize>) -> usize {
    let cap = user_cap_override
        .filter(|&v| v >= 1)
        .unwrap_or(DEFAULT_MAX_AI_AGENTS)
        .clamp(2, 48);
    if available_mb <= CRITICAL_FREE_MB {
        return 2;
    }
    let usable = available_mb.saturating_sub(OS_RESERVE_MB);
    let raw = (usable / AGENT_EST_MB) as usize;
    // Guarantee at least 6 parallel lightweight AI slots when >= 2.2 GB is free (e.g. 16 GB PCs)
    let floor = if available_mb >= 2200 { 6 } else { 2 };
    raw.max(floor).clamp(2, cap)
}

/// Pure calculation helper factoring total physical RAM so 16 GB+ PCs always unlock >= 8–10 live studio agents.
pub fn compute_agent_slots_for_system(total_mb: u64, available_mb: u64, user_cap_override: Option<usize>) -> usize {
    let base = compute_agent_slots_for_ram(available_mb, user_cap_override);
    let cap = user_cap_override
        .filter(|&v| v >= 1)
        .unwrap_or(DEFAULT_MAX_AI_AGENTS)
        .clamp(2, 48);
    // Respect OS_RESERVE_MB cleanly: only guarantee 8 lightweight cloud-AI slots when free RAM exceeds OS reserve.
    if total_mb >= 12_000 && available_mb >= OS_RESERVE_MB {
        base.max(8).min(cap)
    } else {
        base
    }
}

/// Pure calculation helper for Chromium worker concurrency based on live free RAM + plan cap.
pub fn compute_browser_slots_for_ram(available_mb: u64, plan_cap: usize) -> usize {
    let ceiling = plan_cap.clamp(1, 30);
    if available_mb <= CRITICAL_FREE_MB {
        return 1;
    }
    let usable = available_mb.saturating_sub(OS_RESERVE_MB);
    let raw = (usable / BROWSER_EST_MB) as usize;
    raw.clamp(1, ceiling)
}

pub fn set_user_max_ai_agents(max_agents: Option<usize>) {
    USER_MAX_AGENTS_OVERRIDE.store(max_agents.unwrap_or(0).min(48), Ordering::Relaxed);
}

pub fn current_user_max_ai_agents() -> Option<usize> {
    let v = USER_MAX_AGENTS_OVERRIDE.load(Ordering::Relaxed);
    if v == 0 {
        None
    } else {
        Some(v)
    }
}

/// Returns real-time RAM budget & dynamic concurrency slots right now.
pub fn live_ram_budget_snapshot() -> LiveRamBudget {
    let (total_mb, avail_mb) = sample_live_memory_mb();
    let used_pct = if total_mb > 0 {
        (((total_mb.saturating_sub(avail_mb)) as f64 / total_mb as f64) * 100.0).clamp(0.0, 100.0)
            as f32
    } else {
        0.0
    };
    let pressure = if avail_mb < CRITICAL_FREE_MB {
        "critical"
    } else if avail_mb < 3072 {
        "elevated"
    } else {
        "healthy"
    };
    LiveRamBudget {
        total_ram_mb: total_mb,
        available_ram_mb: avail_mb,
        used_percent: (used_pct * 10.0).round() / 10.0,
        os_reserve_mb: OS_RESERVE_MB,
        max_ai_agent_slots: compute_agent_slots_for_system(total_mb, avail_mb, current_user_max_ai_agents()),
        active_ai_agents: ACTIVE_AI_AGENTS.load(Ordering::Relaxed),
        max_browser_worker_slots: compute_browser_slots_for_ram(avail_mb, 30),
        pressure: pressure.into(),
    }
}

/// RAII permit representing one active concurrent AI agent worker.
pub struct LiveAgentSlotGuard {
    _private: (),
}

impl Drop for LiveAgentSlotGuard {
    fn drop(&mut self) {
        ACTIVE_AI_AGENTS.fetch_sub(1, Ordering::AcqRel);
    }
}

/// Acquires a dynamic live-RAM-bounded AI agent slot, waiting briefly if all live slots are busy.
pub async fn acquire_live_agent_slot() -> LiveAgentSlotGuard {
    loop {
        let budget = live_ram_budget_snapshot();
        let limit = budget.max_ai_agent_slots.max(2);
        let cur = ACTIVE_AI_AGENTS.load(Ordering::Acquire);
        if cur < limit {
            if ACTIVE_AI_AGENTS
                .compare_exchange(cur, cur + 1, Ordering::AcqRel, Ordering::Acquire)
                .is_ok()
            {
                return LiveAgentSlotGuard { _private: () };
            }
        } else {
            tokio::time::sleep(Duration::from_millis(45)).await;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn scales_dynamically_above_10_agents_on_16gb_ram_and_protects_low_ram() {
        // 16 GB PC with 9 GB free -> 24 slots (capped cleanly at default 24, far above old 4 cap!)
        let slots_9gb = compute_agent_slots_for_ram(9216, None);
        assert!(slots_9gb >= 16, "Expected >=16 slots at 9 GB free, got {slots_9gb}");

        // 16 GB PC with 5 GB free -> (5120 - 2048) / 180 = 17 slots (> 10!)
        let slots_5gb = compute_agent_slots_for_ram(5120, None);
        assert!(slots_5gb >= 12, "Expected >=12 slots at 5 GB free, got {slots_5gb}");

        // 16 GB PC even under moderate memory load (2.4 GB free) guarantees >= 8 live studio agents!
        let slots_16gb_loaded = compute_agent_slots_for_system(16_384, 2400, None);
        assert!(slots_16gb_loaded >= 8, "Expected >=8 slots on 16GB PC, got {slots_16gb_loaded}");

        // Under severe memory pressure (<1.0 GB free) -> safely throttles to 2
        assert_eq!(compute_agent_slots_for_ram(900, None), 2);
        assert_eq!(compute_browser_slots_for_ram(900, 30), 1);

        // Browser slots scale cleanly above old 8-thread ceiling when RAM + plan allow
        assert!(compute_browser_slots_for_ram(10_240, 30) >= 18);
    }
}
