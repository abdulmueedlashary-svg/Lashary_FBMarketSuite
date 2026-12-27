import type { ReactNode } from "react";

export type StatusTone = "success" | "warning" | "danger" | "neutral" | "accent";

const TONE_STYLES: Record<StatusTone, { bg: string; fg: string; dot: string }> = {
  success: {
    bg: "var(--success-soft)",
    fg: "#16a34a",
    dot: "#22c55e",
  },
  warning: {
    bg: "var(--warn-soft)",
    fg: "#d97706",
    dot: "#f59e0b",
  },
  danger: {
    bg: "var(--danger-soft)",
    fg: "#dc2626",
    dot: "#ef4444",
  },
  accent: {
    bg: "var(--accent-soft)",
    fg: "var(--accent)",
    dot: "var(--accent)",
  },
  neutral: {
    bg: "var(--surface-muted)",
    fg: "var(--text-secondary)",
    dot: "var(--text-muted)",
  },
};

export function StatusPill({
  tone = "neutral",
  pulse = false,
  children,
}: {
  tone?: StatusTone;
  pulse?: boolean;
  children: ReactNode;
}) {
  const s = TONE_STYLES[tone];
  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-md px-2 py-0.5 text-[11px] font-medium"
      style={{ backgroundColor: s.bg, color: s.fg }}
    >
      <span
        className={`h-1.5 w-1.5 rounded-full shrink-0 ${pulse ? "animate-pulse" : ""}`}
        style={{ backgroundColor: s.dot }}
      />
      <span>{children}</span>
    </span>
  );
}

export function Skeleton({ className = "h-4 w-full rounded-md" }: { className?: string }) {
  return <div className={`craft-shimmer ${className}`} aria-hidden="true" />;
}

export function SkeletonCard({ rows = 3 }: { rows?: number }) {
  return (
    <div className="rounded-xl p-5 card-surface space-y-3" aria-hidden="true">
      <Skeleton className="h-4 w-1/3 rounded" />
      {Array.from({ length: rows }).map((_, i) => (
        <Skeleton key={i} className="h-9 w-full rounded-lg" />
      ))}
    </div>
  );
}
