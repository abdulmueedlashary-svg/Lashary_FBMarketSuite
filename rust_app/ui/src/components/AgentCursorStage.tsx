import { useEffect, useRef, useState } from "react";
import type { SwarmCursorEvent } from "../ipc";

export interface CursorActor {
  agentName: string;
  color: string;
  x: number; // 0..1 normalized anchor on stage
  y: number; // 0..1 normalized anchor on stage
  thinking: boolean;
  stepText: string;
  progress?: number;
  active: boolean;
  backupPromoted?: boolean;
}

interface AgentCursorStageProps {
  cursors: (SwarmCursorEvent | CursorActor)[];
  surfaceFilter?: string;
  className?: string;
}

/**
 * Unclipped GPU-Gliding Multiplayer Agent Cursors (`Aria`, `Kira`, `Nova`, `Atlas`, `Milo`, `Sora`).
 * v2.5.0:
 * - ZERO progress bars (`42%` progress bar removed permanently!)
 * - `ResizeObserver` pixel-accurate `transform: translate3d(px, py, 0)` spring glide
 * - Automatic edge-flip pill when `x > 0.65` so cursor pills NEVER clip off right/bottom edges
 * - `overflow-visible` full-stage overlay so cursors are NEVER trapped inside small cards
 */
export function AgentCursorStage({
  cursors,
  surfaceFilter,
  className = "",
}: AgentCursorStageProps) {
  const stageRef = useRef<HTMLDivElement | null>(null);
  const [box, setBox] = useState({ w: 0, h: 0 });

  useEffect(() => {
    const el = stageRef.current;
    if (!el) return;
    const measure = () => {
      const r = el.getBoundingClientRect();
      setBox((prev) =>
        Math.abs(prev.w - r.width) > 1 || Math.abs(prev.h - r.height) > 1
          ? { w: r.width, h: r.height }
          : prev,
      );
    };
    measure();
    if (typeof ResizeObserver === "undefined") return;
    const obs = new ResizeObserver(measure);
    obs.observe(el);
    return () => obs.disconnect();
  }, []);

  const visible = cursors.filter((c) => {
    if (!c.active) return false;
    if (surfaceFilter && "surface" in c && c.surface && c.surface !== surfaceFilter) {
      return false;
    }
    return true;
  });

  if (visible.length === 0) return null;

  return (
    <div
      ref={stageRef}
      className={`pointer-events-none absolute inset-0 overflow-visible z-30 ${className}`}
      aria-live="polite"
    >
      {visible.map((c) => {
        const nx = Math.max(0.05, Math.min(0.94, c.x ?? 0.5));
        const ny = Math.max(0.06, Math.min(0.92, c.y ?? 0.5));
        const px = box.w > 0 ? Math.round(nx * box.w) : 0;
        const py = box.h > 0 ? Math.round(ny * box.h) : 0;
        const flipLeft = nx > 0.65;
        const flipUp = ny > 0.84;
        const cleanName = c.agentName.replace(/[/\\]/g, "").trim() || "Aria";

        const style: React.CSSProperties =
          box.w > 0
            ? {
                left: 0,
                top: 0,
                transform: `translate3d(${px}px, ${py}px, 0)`,
                transition: "transform 760ms cubic-bezier(0.22, 1, 0.36, 1)",
              }
            : {
                left: `${Math.round(nx * 100)}%`,
                top: `${Math.round(ny * 100)}%`,
                transform: "translate3d(-2px, -2px, 0)",
                transition:
                  "left 760ms cubic-bezier(0.22, 1, 0.36, 1), top 760ms cubic-bezier(0.22, 1, 0.36, 1)",
              };

        return (
          <div key={cleanName} className="agent-cursor-node will-change-transform" style={style}>
            {/* Subtle target anchor ring */}
            <span
              className="absolute -left-1.5 -top-1.5 h-3 w-3 rounded-full opacity-40"
              style={{
                border: `1.5px solid ${c.color}`,
                backgroundColor: `${c.color}1e`,
              }}
            />

            {/* Crisp 18px Multiplayer Pointer */}
            <svg
              width="18"
              height="18"
              viewBox="0 0 18 18"
              fill="none"
              className="drop-shadow-[0_2px_5px_rgba(0,0,0,0.4)]"
              aria-hidden="true"
            >
              <path
                d="M2.2 1.8L15.4 7.4L9.5 9.6L7.3 15.6L2.2 1.8Z"
                fill={c.color}
                stroke="#ffffff"
                strokeWidth="1.35"
                strokeLinejoin="round"
              />
            </svg>

            {/* Auto-Edge-Flipped Name + Tiny 4-Dot Thinking Indicator + Step Text */}
            <div
              className={`absolute flex items-center gap-1.5 rounded-full px-2.5 py-1 whitespace-nowrap shadow-md ${
                flipLeft ? "right-4" : "left-4"
              } ${flipUp ? "bottom-4" : "top-3"}`}
              style={{
                backgroundColor: c.color,
                color: "#ffffff",
                boxShadow: "0 4px 12px -2px rgba(0, 0, 0, 0.38)",
              }}
            >
              <span className="text-[11px] font-semibold tracking-tight leading-none">
                {cleanName}
              </span>
              {c.thinking && (
                <span className="agent-4dot-grid text-white/95" aria-label="Working">
                  <span className="agent-4dot-pip" />
                  <span className="agent-4dot-pip" />
                  <span className="agent-4dot-pip" />
                  <span className="agent-4dot-pip" />
                </span>
              )}
              {c.stepText && (
                <span className="text-[10.5px] font-medium text-white/95 leading-none max-w-[210px] truncate">
                  {c.stepText}
                </span>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
