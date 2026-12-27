import { useEffect, useState } from "react";
import { ArrowRight, Cpu, Volume2, X } from "lucide-react";
import { api, type AriaGreetingPayload, type LiveRamBudget } from "../ipc";
import { ariaAudio } from "../lib/audioPlayer";
import { Animated3DIcon } from "./ui/Animated3DIcon";

/**
 * Returning-User Welcome-Back Animated Intro (~1.75s, non-blocking).
 * Fires once per app session when the user returns to an unlocked MarketDesk workspace,
 * plays Aria's warm time-of-day neural greeting automatically, and dismisses smoothly on
 * timeout, click anywhere, or Esc.
 */
export function WelcomeBackIntro({
  open,
  userName,
  onDismiss,
}: {
  open: boolean;
  userName: string;
  onDismiss: () => void;
}) {
  const [greeting, setGreeting] = useState<AriaGreetingPayload | null>(null);
  const [ram, setRam] = useState<LiveRamBudget | null>(null);
  const [closing, setClosing] = useState(false);

  const finish = () => {
    setClosing(true);
    window.setTimeout(() => {
      onDismiss();
    }, 240);
  };

  useEffect(() => {
    if (!open) return;
    setClosing(false);
    let active = true;
    let autoTimer = 0;

    api
      .ariaGetGreeting(userName)
      .then((g) => {
        if (!active) return;
        setGreeting(g);
        ariaAudio.speakAria(g.spokenText, g.voicePreset, { smartSummary: false }).catch(() => {});
      })
      .catch(() => {});

    api
      .ramBudgetGet()
      .then((b) => {
        if (active) setRam(b);
      })
      .catch(() => {});

    autoTimer = window.setTimeout(() => {
      if (active) finish();
    }, 1850);

    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape" || e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        finish();
      }
    };
    window.addEventListener("keydown", onKey);

    return () => {
      active = false;
      window.clearTimeout(autoTimer);
      window.removeEventListener("keydown", onKey);
    };
  }, [open, userName]);

  if (!open) return null;

  const hour = new Date().getHours();
  const fallbackSalutation =
    hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
  const displayHeadline =
    greeting?.greetingText || `${fallbackSalutation}, ${userName || "welcome back"}`;

  return (
    <div
      onClick={finish}
      className={`fixed inset-0 z-[65] flex items-center justify-center p-5 transition-opacity duration-200 ${
        closing ? "opacity-0 pointer-events-none" : "opacity-100"
      }`}
      style={{
        backgroundColor: "rgba(9, 11, 14, 0.62)",
        backdropFilter: "blur(14px)",
      }}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="relative w-full max-w-[540px] rounded-2xl modal-card p-7 space-y-5 craft-modal-enter"
      >
        <button
          type="button"
          onClick={finish}
          title="Dismiss"
          className="absolute right-4 top-4 rounded-lg p-1.5 opacity-65 hover:opacity-100 transition-opacity"
          style={{ color: "var(--text-muted)" }}
        >
          <X className="h-4 w-4" />
        </button>

        <div className="flex items-center gap-4">
          <Animated3DIcon kind="aria" size={56} />
          <div className="min-w-0 space-y-1">
            <div className="type-meta" style={{ color: "var(--accent)" }}>
              MarketDesk Studio · Ready
            </div>
            <h2 className="type-page text-[22px] leading-snug">
              <span className="kt-line-clip">
                <span className="kt-line-reveal">{displayHeadline}</span>
              </span>
            </h2>
            <p className="text-[12.5px]" style={{ color: "var(--text-secondary)" }}>
              Aria, Blank Generative Canvas, and Skydive Desktop Control are online.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t hairline-divider">
          <div className="inline-flex items-center gap-2 text-[12px]" style={{ color: "var(--text-muted)" }}>
            <Cpu className="h-3.5 w-3.5" style={{ color: "var(--accent)" }} />
            <span>
              {ram
                ? `${ram.maxAiAgentSlots} dynamic AI agent slots ready (${(ram.availableRamMb / 1024).toFixed(1)} GB free)`
                : "Dynamic live-RAM AI swarm ready"}
            </span>
          </div>

          <div className="flex items-center gap-2">
            {greeting && (
              <button
                type="button"
                onClick={() =>
                  ariaAudio.speakAria(greeting.spokenText, greeting.voicePreset, { smartSummary: false }).catch(() => {})
                }
                className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[12px] btn-secondary"
              >
                <Volume2 className="h-3.5 w-3.5" style={{ color: "var(--accent)" }} />
                <span>Replay</span>
              </button>
            )}
            <button
              type="button"
              onClick={finish}
              className="inline-flex items-center gap-1.5 rounded-lg px-3.5 py-1.5 text-[12px] btn-primary"
            >
              <span>Continue</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
