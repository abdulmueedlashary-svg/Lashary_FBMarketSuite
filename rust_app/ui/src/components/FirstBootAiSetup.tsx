import { useEffect, useRef, useState } from "react";
import {
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Copy,
  ExternalLink,
  Loader2,
  RefreshCw,
} from "lucide-react";
import { api } from "../ipc";
import type { CliEngineStatus } from "../ipc";
import { toast } from "./ui/Toaster";
import { playUiChime } from "./ui/MotionPrimitives";

interface FirstBootAiSetupProps {
  open: boolean;
  onComplete: () => void;
  onSkipOffline?: () => void;
}

export function FirstBootAiSetup({ open, onComplete, onSkipOffline }: FirstBootAiSetupProps) {
  const [engines, setEngines] = useState<CliEngineStatus[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyEngine, setBusyEngine] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState("");
  const [showMore, setShowMore] = useState(false);
  const [showTech, setShowTech] = useState(false);
  const [pendingCodeEngine, setPendingCodeEngine] = useState<string | null>(null);
  const [codeInput, setCodeInput] = useState("");
  const [deviceCode, setDeviceCode] = useState<string | null>(null);
  const [authUrl, setAuthUrl] = useState<string | null>(null);
  const pollRef = useRef<number | null>(null);

  const refresh = async () => {
    try {
      const list = await api.cliDetectAll();
      setEngines(list);
      return list;
    } catch {
      return [];
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!open) return;
    setLoading(true);
    void refresh();
    return () => {
      if (pollRef.current) window.clearInterval(pollRef.current);
    };
  }, [open]);

  if (!open) return null;

  const opencode = engines.find((e) => e.id === "opencode");
  const others = engines.filter((e) => e.id !== "opencode");
  const anyConnected = engines.some((e) => e.signedIn);

  const beginPollingAuth = (engineId: string) => {
    if (pollRef.current) window.clearInterval(pollRef.current);
    let tries = 0;
    pollRef.current = window.setInterval(async () => {
      tries += 1;
      const list = await refresh();
      const target = list.find((e) => e.id === engineId);
      if (target?.signedIn) {
        if (pollRef.current) window.clearInterval(pollRef.current);
        pollRef.current = null;
        await api.cliSetActive(engineId);
        setBusyEngine(null);
        setDeviceCode(null);
        setAuthUrl(null);
        setPendingCodeEngine(null);
        setStatusMessage("");
        playUiChime("complete");
        toast.success(`${target.name} is connected and ready.`);
      } else if (tries >= 60) {
        if (pollRef.current) window.clearInterval(pollRef.current);
        pollRef.current = null;
        setBusyEngine(null);
      }
    }, 2200);
  };

  const handleConnect = async (engineId: string) => {
    setBusyEngine(engineId);
    setDeviceCode(null);
    setAuthUrl(null);
    setPendingCodeEngine(null);
    const label = engines.find((e) => e.id === engineId)?.name || engineId;
    setStatusMessage(`Setting up ${label} silently in the background...`);
    try {
      const res = await api.cliStartLogin(engineId);
      if (!res.ok) {
        setStatusMessage(res.message);
        if (res.authUrl) setAuthUrl(res.authUrl);
        setBusyEngine(null);
        return;
      }
      if (res.alreadySignedIn) {
        await api.cliSetActive(engineId);
        await refresh();
        setBusyEngine(null);
        setStatusMessage("");
        playUiChime("complete");
        toast.success(`${label} connected.`);
        return;
      }
      setStatusMessage(res.message);
      if (res.deviceCode) setDeviceCode(res.deviceCode);
      if (res.authUrl) setAuthUrl(res.authUrl);
      if (res.needsCodeInput) {
        setPendingCodeEngine(engineId);
        setBusyEngine(null);
      } else {
        beginPollingAuth(engineId);
      }
    } catch (e) {
      setStatusMessage(String(e));
      setBusyEngine(null);
    }
  };

  const handleSubmitCode = async () => {
    if (!pendingCodeEngine || !codeInput.trim()) return;
    setBusyEngine(pendingCodeEngine);
    try {
      const msg = await api.cliSubmitLoginCode(pendingCodeEngine, codeInput.trim());
      toast.success(msg);
      setCodeInput("");
      setPendingCodeEngine(null);
      await api.cliSetActive(pendingCodeEngine);
      await refresh();
      playUiChime("complete");
    } catch (e) {
      toast.error(String(e));
    } finally {
      setBusyEngine(null);
    }
  };

  const finishSetup = async (preferredEngine?: string) => {
    const pick =
      preferredEngine ||
      engines.find((e) => e.id === "opencode" && e.signedIn)?.id ||
      engines.find((e) => e.signedIn)?.id ||
      "opencode";
    try {
      await api.cliSetActive(pick);
    } catch {
      // ignore offline
    }
    localStorage.setItem("md_ai_setup_seen", "1");
    playUiChime("approve");
    onComplete();
  };

  return (
    <div className="fixed inset-0 z-[105] modal-backdrop flex items-center justify-center p-4 overflow-y-auto">
      <div className="w-full max-w-[620px] rounded-2xl modal-card overflow-hidden">
        <div className="relative px-7 pt-7 pb-5 border-b" style={{ borderColor: "var(--border)" }}>
          <div className="relative z-10 flex items-center gap-3.5">
            <img
              src="/brand/marketdesk-icon.webp"
              alt="MarketDesk"
              className="h-11 w-11 object-contain select-none"
              draggable={false}
            />
            <div>
              <h1 className="type-page text-[22px]">Connect your free AI assistant</h1>
              <p className="type-caption mt-0.5">
                Start writing listings and answering buyers in seconds —{" "}
                <span className="md-highlight">no API key needed</span>.
              </p>
            </div>
          </div>
        </div>

        <div className="p-7 space-y-5">
          {/* Primary Default Recommended Engine: OpenCode */}
          <div
            className="rounded-xl p-5 border space-y-4"
            style={{
              backgroundColor: "var(--surface)",
              borderColor: opencode?.signedIn ? "var(--accent-border)" : "var(--border-strong)",
            }}
          >
            <div className="flex items-start justify-between gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="type-section text-[16px]">OpenCode Free AI</h2>
                  <span className="md-highlight text-[11.5px]">Recommended</span>
                </div>
                <p className="type-caption mt-1">
                  Built-in free AI models with 1-click browser sign-in. Everything installs quietly in
                  the background with no terminal windows.
                </p>
              </div>
              {opencode?.signedIn && (
                <span className="inline-flex items-center gap-1.5 text-[12px] font-medium text-emerald-500 shrink-0">
                  <CheckCircle2 className="h-4 w-4" />
                  Connected
                </span>
              )}
            </div>

            {opencode?.signedIn ? (
              <div className="flex items-center justify-between gap-3 pt-1">
                <span className="text-[13px]" style={{ color: "var(--text-secondary)" }}>
                  Signed in as <strong style={{ color: "var(--text)" }}>{opencode.accountLabel || "OpenCode Free"}</strong>
                </span>
                <button
                  type="button"
                  onClick={() => void finishSetup("opencode")}
                  className="rounded-lg px-5 py-2.5 text-[13.5px] btn-primary"
                >
                  Continue to MarketDesk
                </button>
              </div>
            ) : (
              <div className="flex flex-wrap items-center gap-2.5">
                <button
                  type="button"
                  disabled={loading || busyEngine !== null}
                  onClick={() => void handleConnect("opencode")}
                  className="rounded-lg px-5 py-2.5 text-[13.5px] btn-primary inline-flex items-center gap-2"
                >
                  {busyEngine === "opencode" && <Loader2 className="h-4 w-4 animate-spin" />}
                  {busyEngine === "opencode" ? "Connecting in background..." : "Sign in with OpenCode (Free)"}
                </button>
                <button
                  type="button"
                  onClick={() => void refresh()}
                  className="rounded-lg px-3 py-2.5 text-[12.5px] btn-secondary inline-flex items-center gap-1.5"
                >
                  <RefreshCw className="h-3.5 w-3.5" />
                  Check status
                </button>
              </div>
            )}
          </div>

          {/* Active sign-in guidance / device code / code input */}
          {(statusMessage || deviceCode || pendingCodeEngine) && (
            <div className="rounded-xl p-4 inset-surface space-y-3">
              {statusMessage && (
                <p className="text-[13px]" style={{ color: "var(--text)" }}>
                  {statusMessage}
                </p>
              )}
              {deviceCode && (
                <div className="flex items-center justify-between gap-3 rounded-lg px-3.5 py-2.5 border" style={{ borderColor: "var(--border)", backgroundColor: "var(--surface)" }}>
                  <div>
                    <p className="type-meta">Your sign-in code</p>
                    <p className="font-mono text-[18px] font-medium tracking-wider">{deviceCode}</p>
                  </div>
                  <button
                    type="button"
                    onClick={() => {
                      void navigator.clipboard?.writeText(deviceCode);
                      toast.success("Code copied.");
                    }}
                    className="rounded-lg px-3 py-1.5 text-[12px] btn-secondary inline-flex items-center gap-1.5"
                  >
                    <Copy className="h-3.5 w-3.5" />
                    Copy code
                  </button>
                </div>
              )}
              {authUrl && (
                <button
                  type="button"
                  onClick={() => void api.openExternalUrl(authUrl)}
                  className="inline-flex items-center gap-1.5 text-[12.5px] font-medium hover:underline"
                  style={{ color: "var(--accent)" }}
                >
                  <ExternalLink className="h-3.5 w-3.5" />
                  Open sign-in page in browser
                </button>
              )}
              {pendingCodeEngine && (
                <div className="flex items-center gap-2 pt-1">
                  <input
                    value={codeInput}
                    onChange={(e) => setCodeInput(e.target.value)}
                    type={pendingCodeEngine === "grok" ? "password" : "text"}
                    placeholder={
                      pendingCodeEngine === "grok"
                        ? "Paste your xAI key (xai-...)"
                        : "Paste verification code from browser"
                    }
                    className="flex-1 rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
                  />
                  <button
                    type="button"
                    disabled={!codeInput.trim() || busyEngine !== null}
                    onClick={() => void handleSubmitCode()}
                    className="rounded-lg px-4 py-2 text-[13px] btn-primary"
                  >
                    Connect
                  </button>
                </div>
              )}
            </div>
          )}

          {/* Collapsible More AI Options (Antigravity, Claude Code, Codex, Gemini, Grok) */}
          <div className="border-t pt-4" style={{ borderColor: "var(--border)" }}>
            <button
              type="button"
              onClick={() => setShowMore((v) => !v)}
              className="flex items-center gap-1.5 text-[13px] font-medium hover:opacity-80"
              style={{ color: "var(--text-secondary)" }}
            >
              {showMore ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
              More AI options (Antigravity, Claude, Codex, Gemini, Grok)
            </button>

            {showMore && (
              <div className="mt-3 grid sm:grid-cols-2 gap-2.5">
                {others.map((eng) => (
                  <div
                    key={eng.id}
                    className="rounded-xl p-3.5 border flex flex-col justify-between gap-2.5"
                    style={{
                      backgroundColor: "var(--surface)",
                      borderColor: eng.signedIn ? "var(--accent-border)" : "var(--border)",
                    }}
                  >
                    <div>
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-[13.5px] font-medium">{eng.name}</span>
                        {eng.signedIn ? (
                          <span className="text-[11.5px] text-emerald-500 font-medium">Ready</span>
                        ) : eng.installed ? (
                          <span className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
                            Installed
                          </span>
                        ) : (
                          <span className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
                            Optional
                          </span>
                        )}
                      </div>
                      <p className="text-[12px] mt-1 leading-snug" style={{ color: "var(--text-secondary)" }}>
                        {eng.tagline}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      {eng.signedIn ? (
                        <button
                          type="button"
                          onClick={() => void finishSetup(eng.id)}
                          className="w-full rounded-lg px-3 py-1.5 text-[12px] btn-primary"
                        >
                          Use {eng.name}
                        </button>
                      ) : (
                        <button
                          type="button"
                          disabled={busyEngine !== null}
                          onClick={() => void handleConnect(eng.id)}
                          className="w-full rounded-lg px-3 py-1.5 text-[12px] btn-secondary inline-flex items-center justify-center gap-1.5"
                        >
                          {busyEngine === eng.id && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                          {eng.authKind === "api_key"
                            ? "Connect key"
                            : eng.installed
                              ? "Sign in"
                              : "Install & sign in"}
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Footer: Continue (if any connected), Skip Offline, Quiet Technical Info */}
          <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t" style={{ borderColor: "var(--border)" }}>
            <button
              type="button"
              onClick={() => setShowTech((v) => !v)}
              className="text-[12px] hover:underline"
              style={{ color: "var(--text-muted)" }}
            >
              {showTech ? "Hide technical info" : "Technical info"}
            </button>

            <div className="flex items-center gap-3">
              {!anyConnected && onSkipOffline && (
                <button
                  type="button"
                  onClick={() => {
                    localStorage.setItem("md_ai_setup_seen", "1");
                    onSkipOffline();
                  }}
                  className="text-[12.5px] hover:underline"
                  style={{ color: "var(--text-muted)" }}
                >
                  Skip for now (offline)
                </button>
              )}
              {anyConnected && (
                <button
                  type="button"
                  onClick={() => void finishSetup()}
                  className="rounded-lg px-4 py-2 text-[13px] btn-primary"
                >
                  Open MarketDesk
                </button>
              )}
            </div>
          </div>

          {showTech && (
            <div className="rounded-lg p-3 inset-surface text-[11.5px] font-mono space-y-1" style={{ color: "var(--text-muted)" }}>
              {engines.map((e) => (
                <div key={e.id} className="flex items-center justify-between gap-2">
                  <span>{e.name}</span>
                  <span>
                    {e.installed ? "Detected" : "Not installed"} · {e.signedIn ? "Signed in" : "Not signed in"}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
