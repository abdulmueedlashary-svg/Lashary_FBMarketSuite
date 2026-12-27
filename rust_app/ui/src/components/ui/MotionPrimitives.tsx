import { useEffect, useRef, useState } from "react";
import type { ReactNode } from "react";

/**
 * Subtle tactile acoustic feedback via Web Audio API (opt-in via Settings).
 */
export function playUiChime(kind: "approve" | "complete" | "tap" = "tap") {
  try {
    const soundPref = localStorage.getItem("md_ui_sound");
    if (soundPref === "0" || soundPref === "off") return;
    const Ctx =
      window.AudioContext ||
      (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    if (!Ctx) return;
    const ctx = new Ctx();
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "sine";
    const now = ctx.currentTime;
    if (kind === "approve") {
      osc.frequency.setValueAtTime(520, now);
      osc.frequency.exponentialRampToValueAtTime(780, now + 0.11);
      gain.gain.setValueAtTime(0.035, now);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.16);
    } else if (kind === "complete") {
      osc.frequency.setValueAtTime(640, now);
      osc.frequency.exponentialRampToValueAtTime(920, now + 0.14);
      gain.gain.setValueAtTime(0.035, now);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.18);
    } else {
      osc.frequency.setValueAtTime(480, now);
      gain.gain.setValueAtTime(0.018, now);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.055);
    }
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.2);
    setTimeout(() => void ctx.close().catch(() => {}), 260);
  } catch {
    // Non-critical
  }
}

/**
 * Quiet matte card surface (zero radial cursor-glow slop).
 */
export function SpotlightCard({
  children,
  className = "",
}: {
  children: ReactNode;
  className?: string;
}) {
  return <div className={`card-surface ${className}`}>{children}</div>;
}

/**
 * Smooth tabular numeric tween for KPI figures.
 */
export function AnimatedCounter({
  value,
  suffix = "",
  prefix = "",
  decimals = 0,
  className = "",
}: {
  value: number;
  suffix?: string;
  prefix?: string;
  decimals?: number;
  className?: string;
}) {
  const [shown, setShown] = useState(value);
  const prevRef = useRef(value);

  useEffect(() => {
    const from = prevRef.current;
    const to = value;
    prevRef.current = to;
    if (from === to) {
      setShown(to);
      return;
    }
    const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches ?? false;
    if (reduced) {
      setShown(to);
      return;
    }
    const start = performance.now();
    const duration = 360;
    let raf = 0;
    const tick = (now: number) => {
      const p = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - p, 3);
      setShown(from + (to - from) * eased);
      if (p < 1) raf = requestAnimationFrame(tick);
      else setShown(to);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [value]);

  const formatted =
    decimals > 0 ? shown.toFixed(decimals) : Math.round(shown).toLocaleString();

  return (
    <span className={`tabular-nums ${className}`}>
      {prefix}
      {formatted}
      {suffix}
    </span>
  );
}

/**
 * Clean architectural circular progress indicator (single accent stroke, zero glow).
 */
export function VelocityRing({
  percent,
  size = 84,
  strokeWidth = 6,
  label,
  sublabel,
}: {
  percent: number;
  size?: number;
  strokeWidth?: number;
  label: string;
  sublabel?: string;
}) {
  const clamped = Math.max(0, Math.min(100, percent));
  const r = (size - strokeWidth) / 2;
  const c = 2 * Math.PI * r;
  const dashOffset = c * (1 - clamped / 100);

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke="var(--border-strong)"
          strokeWidth={strokeWidth}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke="var(--accent)"
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={dashOffset}
          style={{ transition: "stroke-dashoffset 450ms var(--ease-out)" }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
        <span className="text-[15px] font-mono font-medium tabular-nums leading-none">{label}</span>
        {sublabel && (
          <span className="text-[10.5px] mt-1 leading-none" style={{ color: "var(--text-muted)" }}>
            {sublabel}
          </span>
        )}
      </div>
    </div>
  );
}

/**
 * Clean tactile Voice Control Button using the transparent geometric Assistant mark
 * (zero glossy AI orbs or idle glowing rings — bars animate strictly while listening).
 */
export function LiquidVoiceOrb({
  state,
  size = 56,
  onClick,
}: {
  state: "idle" | "listening" | "thinking" | "speaking";
  size?: number;
  onClick?: () => void;
}) {
  const isListening = state === "listening";
  const isActive = state !== "idle";

  return (
    <button
      type="button"
      onClick={onClick}
      aria-label={isListening ? "Stop listening" : "Start voice command"}
      className="relative inline-flex items-center justify-center rounded-xl border transition-colors"
      style={{
        width: size,
        height: size,
        backgroundColor: isListening ? "var(--accent-soft)" : "var(--surface-elevated)",
        borderColor: isActive ? "var(--accent-border)" : "var(--border-strong)",
      }}
    >
      {isListening ? (
        <div className="flex items-center gap-1 h-5" aria-hidden="true">
          <span className="voice-bar h-3" style={{ animationDelay: "0ms" }} />
          <span className="voice-bar h-5" style={{ animationDelay: "140ms" }} />
          <span className="voice-bar h-4" style={{ animationDelay: "280ms" }} />
          <span className="voice-bar h-5" style={{ animationDelay: "180ms" }} />
          <span className="voice-bar h-3" style={{ animationDelay: "60ms" }} />
        </div>
      ) : (
        <img
          src="/brand/assistant-icon.webp"
          alt="Assistant"
          className="object-contain select-none"
          style={{ width: Math.round(size * 0.62), height: Math.round(size * 0.62) }}
          draggable={false}
        />
      )}
    </button>
  );
}
