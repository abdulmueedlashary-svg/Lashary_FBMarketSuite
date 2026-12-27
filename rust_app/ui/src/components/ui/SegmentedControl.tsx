import { useEffect, useRef, useState } from "react";

export interface SegmentedOption<T extends string> {
  id: T;
  label: string;
  count?: number;
}

export function SegmentedControl<T extends string>({
  options,
  value,
  onChange,
  size = "md",
}: {
  options: SegmentedOption<T>[];
  value: T;
  onChange: (next: T) => void;
  size?: "sm" | "md";
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const btnRefs = useRef<Record<string, HTMLButtonElement | null>>({});
  const [pill, setPill] = useState<{ left: number; width: number; ready: boolean }>({
    left: 0,
    width: 0,
    ready: false,
  });

  useEffect(() => {
    const update = () => {
      const container = containerRef.current;
      const activeBtn = btnRefs.current[value];
      if (!container || !activeBtn) return;
      const cRect = container.getBoundingClientRect();
      const bRect = activeBtn.getBoundingClientRect();
      setPill({
        left: bRect.left - cRect.left,
        width: bRect.width,
        ready: true,
      });
    };
    update();
    window.addEventListener("resize", update);
    return () => window.removeEventListener("resize", update);
  }, [value, options.length]);

  const pad = size === "sm" ? "px-2.5 py-1 text-[11.5px]" : "px-3.5 py-1.5 text-[12px]";

  return (
    <div
      ref={containerRef}
      role="tablist"
      className="relative inline-flex flex-wrap items-center gap-1 rounded-xl p-1 inset-surface"
    >
      {pill.ready && (
        <span
          aria-hidden="true"
          className="absolute top-1 bottom-1 rounded-lg pointer-events-none"
          style={{
            left: pill.left,
            width: pill.width,
            backgroundColor: "var(--accent)",
            boxShadow: "inset 0 1px 0 rgba(255, 255, 255, 0.2), 0 1px 2px rgba(0, 0, 0, 0.2)",
            transition: "left 220ms cubic-bezier(0.22, 1, 0.36, 1), width 220ms cubic-bezier(0.22, 1, 0.36, 1)",
          }}
        />
      )}
      {options.map((opt) => {
        const active = opt.id === value;
        return (
          <button
            key={opt.id}
            ref={(el) => {
              btnRefs.current[opt.id] = el;
            }}
            role="tab"
            type="button"
            aria-selected={active}
            onClick={() => onChange(opt.id)}
            style={active ? { color: "#ffffff" } : { color: "var(--text-secondary)" }}
            className={`relative z-10 inline-flex items-center gap-1.5 rounded-lg font-medium transition-colors ${pad} ${
              active ? "" : "hover:text-[var(--text)]"
            }`}
          >
            <span>{opt.label}</span>
            {opt.count !== undefined && (
              <span
                className="rounded-md px-1.5 py-0.2 font-mono text-[10.5px] tabular-nums"
                style={
                  active
                    ? { backgroundColor: "rgba(255,255,255,0.2)", color: "#ffffff" }
                    : { backgroundColor: "var(--surface)", color: "var(--text-muted)" }
                }
              >
                {opt.count}
              </span>
            )}
          </button>
        );
      })}
    </div>
  );
}
