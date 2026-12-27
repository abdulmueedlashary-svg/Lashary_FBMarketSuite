import { useEffect, useState } from "react";
import { ArrowRight, CheckCircle2, Volume2, X } from "lucide-react";
import { api, type AriaGreetingPayload } from "../ipc";
import { AgentCursorStage, type CursorActor } from "./AgentCursorStage";
import { ariaAudio } from "../lib/audioPlayer";

type SysReq = Awaited<ReturnType<typeof api.getSystemRequirements>>;

const INTRO_CURSORS: CursorActor[] = [
  {
    agentName: "Aria",
    color: "#10B981",
    x: 0.24,
    y: 0.34,
    thinking: true,
    stepText: "Preparing your studio desk",
    progress: 45,
    active: true,
  },
  {
    agentName: "Kira",
    color: "#F43F5E",
    x: 0.68,
    y: 0.56,
    thinking: true,
    stepText: "Drawing blank generative canvas",
    progress: 72,
    active: true,
  },
  {
    agentName: "Atlas",
    color: "#F59E0B",
    x: 0.48,
    y: 0.24,
    thinking: false,
    stepText: "Windows UIA map calibrated",
    progress: 92,
    active: true,
  },
];

/**
 * 3-Beat Apple Keynote Kinetic First-Launch Intro:
 * Beat 0 — Emerald `M` architectural clip-path reveal over crisp film grain
 * Beat 1 — Fanned 3D interactive showcase deck with gliding named Agent Cursors (`Aria`, `Kira`, `Atlas`)
 * Beat 2 — Warm time-of-day Aria Neural Voice welcome + concise 3-pillar ready strip
 */
export function FirstLaunchIntro({
  open,
  userName,
  onComplete,
}: {
  open: boolean;
  userName: string;
  onComplete: () => void;
}) {
  const [beat, setBeat] = useState<0 | 1 | 2>(0);
  const [sysReq, setSysReq] = useState<SysReq | null>(null);
  const [greeting, setGreeting] = useState<AriaGreetingPayload | null>(null);
  const [spokeOnce, setSpokeOnce] = useState(false);

  useEffect(() => {
    if (!open) return;
    setBeat(0);
    setSpokeOnce(false);
    api.getSystemRequirements().then(setSysReq).catch(() => {});
    api.ariaGetGreeting(userName).then(setGreeting).catch(() => {});

    const t1 = window.setTimeout(() => setBeat(1), 1150);
    const t2 = window.setTimeout(() => setBeat(2), 2750);
    return () => {
      window.clearTimeout(t1);
      window.clearTimeout(t2);
    };
  }, [open, userName]);

  useEffect(() => {
    if (open && beat === 2 && greeting && !spokeOnce) {
      setSpokeOnce(true);
      ariaAudio.speakAria(greeting.spokenText, greeting.voicePreset).catch(() => {});
    }
  }, [open, beat, greeting, spokeOnce]);

  if (!open) return null;

  const finish = () => {
    ariaAudio.stop();
    onComplete();
  };

  return (
    <div className="fixed inset-0 z-[70] flex items-center justify-center modal-backdrop p-5">
      <div className="relative w-full max-w-[780px] rounded-2xl modal-card overflow-hidden">
        <button
          type="button"
          onClick={finish}
          title="Skip intro"
          className="absolute right-4 top-4 z-30 inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[12px] btn-secondary"
        >
          Skip <X className="h-3.5 w-3.5" />
        </button>

        {beat === 0 && (
          <div className="relative min-h-[370px] px-8 py-16 flex flex-col items-center justify-center text-center space-y-6 bg-[#0d0f12] text-white">
            <div className="relative h-20 w-20 rounded-2xl flex items-center justify-center border border-white/15 bg-white/[0.04]">
              <img src="/brand/marketdesk-icon.webp" alt="MarketDesk" className="h-12 w-12 object-contain" />
            </div>
            <div className="space-y-2">
              <h1 className="type-hero text-white">
                <span className="kt-line-clip">
                  <span className="kt-line-reveal">MarketDesk</span>
                </span>
              </h1>
              <p className="text-[13px] text-white/60 kt-line-reveal kt-stagger-2">
                Crafted by Lashary Softwares
              </p>
            </div>
          </div>
        )}

        {beat === 1 && (
          <div className="relative min-h-[370px] px-8 py-14 bg-[#0d0f12] text-white flex flex-col justify-center overflow-visible">
            <AgentCursorStage cursors={INTRO_CURSORS} />
            <div className="relative z-10 text-center space-y-2 mb-7">
              <h2 className="font-display text-[24px] font-semibold tracking-tight text-white">
                <span className="kt-line-clip">
                  <span className="kt-line-reveal">Create. Control. Automate. Together.</span>
                </span>
              </h2>
              <p className="text-[13px] text-white/60">
                Aria, live generative video canvas, and autonomous desktop tools in one workspace.
              </p>
            </div>

            {/* Fanned 3-Card Showcase Deck */}
            <div className="relative z-10 grid grid-cols-3 gap-3 max-w-[620px] mx-auto w-full">
              {[
                { title: "Generative Canvas", badge: "Cartoons & 3D", accent: "#10B981", rot: "-2deg" },
                { title: "Skydive Desktop", badge: "UIA Control Map", accent: "#F59E0B", rot: "0deg" },
                { title: "50x Listings + Inbox", badge: "6 Platforms", accent: "#3B82F6", rot: "2deg" },
              ].map((card) => (
                <div
                  key={card.title}
                  className="rounded-xl border border-white/12 bg-white/[0.04] p-4 space-y-3"
                  style={{ transform: `rotate(${card.rot})` }}
                >
                  <span
                    className="inline-block rounded-full px-2 py-0.5 font-mono text-[10px] font-semibold"
                    style={{ backgroundColor: `${card.accent}24`, color: card.accent }}
                  >
                    {card.badge}
                  </span>
                  <div className="font-display text-[14px] font-semibold text-white">{card.title}</div>
                  <div className="h-1.5 w-16 rounded-full" style={{ backgroundColor: card.accent }} />
                </div>
              ))}
            </div>
          </div>
        )}

        {beat === 2 && (
          <div className="min-h-[370px] p-7 flex flex-col justify-between space-y-5 craft-view-enter">
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-center gap-3.5">
                <img
                  src="/brand/marketdesk-icon.webp"
                  alt="MarketDesk"
                  className="h-11 w-11 object-contain"
                  draggable={false}
                />
                <div>
                  <h2 className="type-page text-[22px]">
                    <span className="kt-line-clip">
                      <span className="kt-line-reveal">
                        {greeting?.greetingText || `Welcome back, ${userName || "Seller"}`}
                      </span>
                    </span>
                  </h2>
                  <p className="text-[13px]" style={{ color: "var(--text-secondary)" }}>
                    Aria is ready with voice-to-voice calls, generative video studio, and Windows UIA control.
                  </p>
                </div>
              </div>

              {greeting && (
                <button
                  type="button"
                  onClick={() => ariaAudio.speakAria(greeting.spokenText, greeting.voicePreset).catch(() => {})}
                  className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[12px] btn-secondary shrink-0 mr-14"
                >
                  <Volume2 size={13} style={{ color: "var(--accent)" }} />
                  <span>Replay Aria</span>
                </button>
              )}
            </div>

            <div className="grid sm:grid-cols-3 gap-3 border-t pt-4 hairline-divider">
              <div className="space-y-1">
                <div className="text-[13.5px] font-semibold">Aria Voice &amp; Desktop</div>
                <p className="text-[12px]" style={{ color: "var(--text-secondary)" }}>
                  Press <kbd className="kbd-cap">Ctrl+Shift+Space</kbd> for live voice calls, screen Q&amp;A, or Skydive automation.
                </p>
              </div>
              <div className="space-y-1">
                <div className="text-[13.5px] font-semibold">Blank Generative Canvas</div>
                <p className="text-[12px]" style={{ color: "var(--text-secondary)" }}>
                  Create cartoons, anime panels, motion explainers, 3D renders, and audio-muxed MP4 videos live.
                </p>
              </div>
              <div className="space-y-1">
                <div className="text-[13.5px] font-semibold">Commerce &amp; Autopilot</div>
                <p className="text-[12px]" style={{ color: "var(--text-secondary)" }}>
                  Run multi-account Marketplace posting, 24/7 buyer inbox replies, and daily social schedules quietly.
                </p>
              </div>
            </div>

            {sysReq && (
              <div className="flex items-center gap-2 rounded-xl px-4 py-2.5 inset-surface text-[12.5px]">
                <CheckCircle2 className="h-4 w-4 shrink-0" style={{ color: "var(--accent)" }} />
                <span>
                  Your PC is ready for up to <strong>{sysReq.recommendedMaxWorkers}</strong> parallel accounts smoothly.
                </span>
              </div>
            )}

            <div className="flex items-center justify-between pt-1">
              <span className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
                MarketDesk v2.6.0 · Lashary Softwares
              </span>
              <button
                type="button"
                onClick={finish}
                className="inline-flex items-center gap-2 rounded-xl px-5 py-2.5 text-[13px] btn-primary"
              >
                Enter Workspace <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
