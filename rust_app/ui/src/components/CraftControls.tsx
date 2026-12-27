import { Check, Copy } from "lucide-react";
import { useState } from "react";

export function CraftCheckbox({
  checked,
  onChange,
  label,
}: {
  checked: boolean;
  onChange: (next: boolean) => void;
  label: string;
}) {
  return (
    <button
      type="button"
      role="checkbox"
      aria-checked={checked}
      onClick={() => onChange(!checked)}
      className="inline-flex items-center gap-2 text-[12.5px] select-none group"
    >
      <span
        className="craft-checkbox"
        data-checked={checked ? "true" : "false"}
      >
        <svg viewBox="0 0 16 16" className="h-3.5 w-3.5 fill-none stroke-white" strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round">
          <path d="M3.5 8.5 6.5 11.5 12.5 4.8" className="craft-check-path" data-checked={checked ? "true" : "false"} />
        </svg>
      </span>
      <span style={{ color: "var(--text-secondary)" }} className="group-hover:opacity-90">
        {label}
      </span>
    </button>
  );
}

export function CraftCopyButton({
  value,
  label = "Copy",
  copiedLabel = "Copied",
  className = "",
}: {
  value: string;
  label?: string;
  copiedLabel?: string;
  className?: string;
}) {
  const [copied, setCopied] = useState(false);

  return (
    <button
      type="button"
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(value);
          setCopied(true);
          setTimeout(() => setCopied(false), 1800);
        } catch {}
      }}
      className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-[11.5px] font-medium inset-surface ${className}`}
    >
      {copied ? (
        <Check className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" strokeWidth={2} />
      ) : (
        <Copy className="h-3.5 w-3.5" style={{ color: "var(--text-muted)" }} strokeWidth={1.65} />
      )}
      <span>{copied ? copiedLabel : label}</span>
    </button>
  );
}
