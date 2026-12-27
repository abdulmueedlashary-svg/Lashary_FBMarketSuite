import { useEffect, useRef, useState } from "react";
import {
  Check,
  Clock,
  Copy,
  ExternalLink,
  Flame,
  KeyRound,
  Lock,
  MailCheck,
  MonitorSmartphone,
  RefreshCw,
  ShieldAlert,
  X,
} from "lucide-react";
import { api } from "../ipc";
import { CraftCopyButton } from "../components/CraftControls";
import { PricingPage } from "./PricingPage";
import { StudioAmbientBackdrop } from "../components/ui/StudioAmbientBackdrop";
import type { AuthSessionDto } from "../types";

type OffersData = Awaited<ReturnType<typeof api.getOffers>>;

function formatCountdown(secs: number): string {
  const s = Math.max(0, Math.floor(secs));
  const hrs = Math.floor(s / 3600);
  const mins = Math.floor((s % 3600) / 60);
  const rem = s % 60;
  return `${String(hrs).padStart(2, "0")}:${String(mins).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
}

export function AuthGate({
  auth,
  onAuthUpdated,
}: {
  auth: AuthSessionDto;
  onAuthUpdated: (next: AuthSessionDto) => void;
}) {
  const [mode, setMode] = useState<"signin" | "signup">("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [busyMode, setBusyMode] = useState<"" | "form" | "google" | "action">("");
  const busy = busyMode !== "";
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [copiedHwid, setCopiedHwid] = useState(false);
  const [billingCycle, setBillingCycle] = useState<"monthly" | "annual">("monthly");
  const [offers, setOffers] = useState<OffersData | null>(null);
  const [remainingSecs, setRemainingSecs] = useState(0);
  const googleReqIdRef = useRef(0);

  useEffect(() => {
    let active = true;
    api
      .getOffers()
      .then((data) => {
        if (!active) return;
        setOffers(data);
        setRemainingSecs(Math.max(0, data.remainingSecs));
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [auth.signedIn, auth.licenseAllowed]);

  useEffect(() => {
    const id = window.setInterval(() => {
      setRemainingSecs((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => window.clearInterval(id);
  }, []);

  const copyHwid = async () => {
    await navigator.clipboard.writeText(auth.hwid);
    setCopiedHwid(true);
    setTimeout(() => setCopiedHwid(false), 1800);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (mode === "signup" && password.length < 6) {
      setError("Password must be at least 6 characters long.");
      return;
    }
    setError("");
    setInfo("");
    setBusyMode("form");
    try {
      const next =
        mode === "signin"
          ? await api.signInEmail(email, password)
          : await api.signUpEmail(email, password, displayName);
      onAuthUpdated(next);
    } catch (err) {
      setError(String(err));
    } finally {
      setBusyMode("");
    }
  };

  const handleGoogle = async () => {
    setError("");
    setInfo("");
    setBusyMode("google");
    const reqId = ++googleReqIdRef.current;
    try {
      const next = await api.signInGoogle();
      if (googleReqIdRef.current !== reqId) return;
      onAuthUpdated(next);
    } catch (err) {
      if (googleReqIdRef.current !== reqId) return;
      setError(String(err));
    } finally {
      if (googleReqIdRef.current === reqId) setBusyMode("");
    }
  };

  const handleCancelGoogle = () => {
    googleReqIdRef.current += 1;
    setBusyMode("");
    setInfo("Cancelled Google sign-in. You can retry or sign in with email below.");
  };

  const handleReset = async () => {
    if (!email.trim()) {
      setError("Enter your account email first.");
      return;
    }
    setBusyMode("action");
    try {
      const msg = await api.resetPassword(email);
      setInfo(msg);
      setError("");
    } catch (err) {
      setError(String(err));
    } finally {
      setBusyMode("");
    }
  };

  if (auth.signedIn && !auth.licenseAllowed && auth.user) {
    const needsVerification = !auth.user.emailVerified;
    const activeNeedsDevice =
      auth.user.emailVerified &&
      auth.user.status.toLowerCase() === "active" &&
      !auth.user.isExpired &&
      !auth.user.isDeviceAuthorized;

    const activePlan = offers?.plans.find((p) => p.id === (auth.user?.planId || "starter")) || offers?.plans[0];
    const finalOfferLine = activePlan
      ? billingCycle === "annual"
        ? `Rs.${activePlan.finalAnnualPkr}/yr ($${activePlan.finalAnnualUsd})`
        : `Rs.${activePlan.finalMonthlyPkr}/mo ($${activePlan.finalMonthlyUsd})`
      : "Rs.999/mo";

    const activationText =
      `Hello Lashary Softwares, please activate MarketDesk.\n` +
      `Email: ${auth.user.email}\n` +
      `Account: ${auth.user.accountId || auth.user.uid}\n` +
      `Plan: ${auth.user.planName || activePlan?.name || "Starter (Solo)"} (${billingCycle})\n` +
      `Offer: ${offers?.appliedCode || "FLASH20"} (${offers?.appliedDiscountPercent || 20}% OFF — ${finalOfferLine})\n` +
      `HWID: ${auth.hwid}`;
    const whatsappUrl = `https://wa.me/923347881924?text=${encodeURIComponent(activationText)}`;

    const handleOpenWhatsApp = async () => {
      setError("");
      try {
        await api.openExternalUrl(whatsappUrl);
        setInfo("Opened WhatsApp in your browser. If it did not launch automatically, use Copy Details below.");
      } catch (e) {
        setError(`Could not open browser automatically (${e}). Copy your activation details below and message +92 334 7881924.`);
      }
    };

    return (
      <div className="flex h-screen w-screen items-center justify-center p-4 sm:p-6 overflow-y-auto">
        <div className="w-full max-w-[920px] rounded-2xl card-surface overflow-hidden shadow-xl my-auto craft-modal-enter">
          {/* Saturated Animated Crimson Flash Drop Bar */}
          {!needsVerification && (
            <div className="craft-sale-ribbon px-5 py-2.5 flex flex-wrap items-center justify-between gap-2.5">
              <div className="flex items-center gap-2 text-[12.5px] font-bold tracking-wide">
                <Flame className="h-4 w-4 shrink-0" />
                <span>{offers?.bannerBadge || "FLASH DROP • 20% OFF — Rs. 999/mo"}</span>
                <span className="hidden sm:inline-block rounded-full bg-black/25 px-2 py-0.5 text-[10.5px] font-semibold">
                  UP TO {offers?.maxDiscountPercent || 50}% OFF WITH PROMO / VIP COHORT
                </span>
              </div>
              <div className="craft-timer-pill inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-[11.5px] font-mono font-semibold">
                <Clock className="h-3.5 w-3.5 text-red-300" />
                <span>ENDS IN {formatCountdown(remainingSecs)}</span>
              </div>
            </div>
          )}

          <div
            className="relative px-7 py-5 border-b flex items-center justify-between gap-4"
            style={{
              backgroundColor: "var(--sidebar)",
              borderColor: "var(--border)",
            }}
          >
            <div className="flex items-center gap-3.5 min-w-0">
              <div
                className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl inset-surface"
                style={{ color: "var(--accent)" }}
              >
                {needsVerification ? (
                  <MailCheck className="h-5 w-5" strokeWidth={1.65} />
                ) : (
                  <ShieldAlert className="h-5 w-5" strokeWidth={1.65} />
                )}
              </div>
              <div className="min-w-0">
                <div className="text-[11.5px] font-semibold" style={{ color: "var(--accent)" }}>
                  {needsVerification
                    ? "Email verification required"
                    : auth.user.isExpired
                      ? "Subscription expired"
                      : auth.user.status}
                </div>
                <h1 className="text-[18px] font-semibold tracking-tight truncate">
                  {needsVerification
                    ? "Verify your email address"
                    : activeNeedsDevice
                      ? "Authorize this workstation"
                      : "Device activation & subscription"}
                </h1>
              </div>
            </div>
            <button
              type="button"
              onClick={() => api.signOut().then(() => api.getSnapshot(false)).then((s) => onAuthUpdated(s.auth))}
              className="rounded-lg px-3.5 py-1.5 text-[12px] font-medium inset-surface shrink-0"
            >
              Sign out
            </button>
          </div>

          <div className="p-7 space-y-5">
            <p className="text-[13px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>
              {auth.licenseMessage}
            </p>

            <div className="grid sm:grid-cols-3 gap-3 craft-stagger">
              <div className="rounded-xl p-3.5 inset-surface space-y-0.5">
                <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>Account</div>
                <div className="font-mono text-[12.5px] font-medium truncate">{auth.user.accountId || auth.user.email}</div>
              </div>
              <div className="rounded-xl p-3.5 inset-surface space-y-0.5">
                <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>Plan / Device Seats</div>
                <div className="font-mono text-[12.5px] font-medium tabular-nums">
                  {auth.user.planName || "None"} • {auth.user.authorizedDevices.length}/{auth.user.seatLimit}
                </div>
              </div>
              <div className="rounded-xl p-3.5 inset-surface space-y-0.5">
                <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>Hardware ID</div>
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-[12px] font-medium truncate tabular-nums">{auth.hwid}</span>
                  <button type="button" onClick={copyHwid} className="rounded-md p-1 card-surface" title="Copy HWID">
                    {copiedHwid ? <Check className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" strokeWidth={2} /> : <Copy className="h-3.5 w-3.5" strokeWidth={1.65} />}
                  </button>
                </div>
              </div>
            </div>

            {error && (
              <div key={error} className="rounded-xl p-3 text-[12px] bg-red-500/10 border border-red-500/30 text-red-600 dark:text-red-400 craft-shake">
                {error}
              </div>
            )}
            {info && (
              <div className="rounded-xl p-3 text-[12px] bg-emerald-500/10 border border-emerald-500/30 text-emerald-700 dark:text-emerald-400 craft-view-enter">
                {info}
              </div>
            )}

            <div className="flex flex-wrap items-center gap-2.5">
              {needsVerification ? (
                <>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={async () => {
                      setBusyMode("action");
                      setError("");
                      try {
                        const next = await api.checkVerified();
                        onAuthUpdated(next);
                      } catch (e) {
                        setError(String(e));
                      } finally {
                        setBusyMode("");
                      }
                    }}
                    className="inline-flex items-center gap-2 rounded-lg px-4 py-2 text-[13px] font-medium btn-primary"
                  >
                    <MailCheck className="h-4 w-4" strokeWidth={1.65} />
                    I verified my email
                  </button>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={async () => {
                      setBusyMode("action");
                      try {
                        const msg = await api.resendVerification();
                        setInfo(msg);
                      } catch (e) {
                        setError(String(e));
                      } finally {
                        setBusyMode("");
                      }
                    }}
                    className="rounded-lg px-4 py-2 text-[13px] font-medium inset-surface"
                  >
                    Resend verification email
                  </button>
                </>
              ) : (
                <>
                  {activeNeedsDevice && (
                    <button
                      type="button"
                      disabled={busy}
                      onClick={async () => {
                        setBusyMode("action");
                        setError("");
                        try {
                          const next = await api.registerDevice();
                          onAuthUpdated(next);
                        } catch (e) {
                          setError(String(e));
                        } finally {
                          setBusyMode("");
                        }
                      }}
                      className="inline-flex items-center gap-2 rounded-lg px-4 py-2 text-[13px] font-medium btn-primary"
                    >
                      <MonitorSmartphone className="h-4 w-4" strokeWidth={1.65} />
                      Register this device
                    </button>
                  )}

                  <button
                    type="button"
                    onClick={handleOpenWhatsApp}
                    className="inline-flex items-center gap-2 rounded-lg px-4 py-2 text-[13px] font-medium btn-whatsapp"
                  >
                    <ExternalLink className="h-4 w-4" strokeWidth={1.65} />
                    Activate on WhatsApp
                  </button>

                  <CraftCopyButton value={activationText} label="Copy Details" copiedLabel="Copied!" className="py-2 px-3.5 text-[12.5px]" />

                  <button
                    type="button"
                    disabled={busy}
                    onClick={async () => {
                      setBusyMode("action");
                      setError("");
                      try {
                        const snap = await api.getSnapshot(true);
                        onAuthUpdated(snap.auth);
                      } catch (err) {
                        setError(String(err));
                      } finally {
                        setBusyMode("");
                      }
                    }}
                    className="inline-flex items-center gap-2 rounded-lg px-4 py-2 text-[13px] font-medium inset-surface"
                  >
                    <RefreshCw className={`h-4 w-4 ${busy ? "animate-spin" : ""}`} strokeWidth={1.65} />
                    Refresh status
                  </button>

                  {!auth.user.demoUsed && !activeNeedsDevice && (
                    <button
                      type="button"
                      disabled={busy}
                      onClick={async () => {
                        setBusyMode("action");
                        setError("");
                        try {
                          const next = await api.demoActivate(24);
                          onAuthUpdated(next);
                        } catch (err) {
                          setError(String(err));
                        } finally {
                          setBusyMode("");
                        }
                      }}
                      className="inline-flex items-center gap-2 rounded-lg px-4 py-2 text-[13px] font-medium btn-primary"
                    >
                      <KeyRound className="h-4 w-4" strokeWidth={1.65} />
                      Activate 24h demo
                    </button>
                  )}
                </>
              )}
            </div>

            {!needsVerification && (
              <div className="pt-4 border-t" style={{ borderColor: "var(--border)" }}>
                <PricingPage
                  auth={auth}
                  embedded
                  onPlanChosen={(_planId, cycle) => {
                    setBillingCycle(cycle);
                  }}
                />
              </div>
            )}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="relative grid lg:grid-cols-[1.12fr_1fr] h-screen w-screen overflow-hidden">
      <StudioAmbientBackdrop />
      <div
        className="relative z-10 hidden lg:flex flex-col justify-between p-10 border-r overflow-hidden"
        style={{ backgroundColor: "var(--sidebar)", borderColor: "var(--border)" }}
      >
        <div className="relative z-10 flex items-center gap-3">
          <img src="/brand/marketdesk-icon.webp" alt="MarketDesk" className="h-9 w-9 object-contain" />
          <div>
            <div className="font-display text-[15.5px] font-semibold tracking-tight">MarketDesk</div>
            <div className="text-[12px]" style={{ color: "var(--text-muted)" }}>
              v2.7.0 Atelier · AI Studio &amp; Autonomous Desk
            </div>
          </div>
        </div>

        <div className="relative z-10 space-y-5 max-w-[470px]">
          {remainingSecs > 0 && (
          <div
            className="inline-flex items-center gap-2 rounded-full px-3.5 py-1 text-[11.5px] font-semibold border text-red-700 dark:text-red-300"
            style={{
              backgroundColor: "rgba(220, 38, 38, 0.12)",
              borderColor: "rgba(220, 38, 38, 0.34)",
            }}
          >
            <Flame className="h-3.5 w-3.5 shrink-0 text-red-500" />
            <span>{offers?.bannerBadge || "FLASH DROP • 20% OFF — Go Rs. 999/mo"}</span>
            <span className="font-mono text-[11px] tabular-nums">• {formatCountdown(remainingSecs)}</span>
          </div>
          )}
          <h2 className="type-hero">
            <span className="kt-line-clip">
              <span className="kt-line-reveal">Create, control &amp; automate</span>
            </span>
            <span className="kt-line-clip">
              <span className="kt-line-reveal kt-stagger-2">
                <span className="md-highlight">everything</span> from one desk.
              </span>
            </span>
          </h2>
          <p className="text-[13.5px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>
            Aria voice-to-voice AI, blank generative cartoon &amp; 3D video canvas, Skydive Windows UIA desktop control, 50x Marketplace sharding, and 6-platform autopilot.
          </p>
          <div
            className="relative overflow-hidden rounded-2xl border"
            style={{ borderColor: "var(--border-strong)" }}
          >
            <img
              src="/brand/signin-hero-editorial.webp"
              alt="MarketDesk architectural studio workspace"
              className="w-full h-[228px] object-cover block"
            />
            <div
              className="pointer-events-none absolute inset-x-0 bottom-0 h-16"
              style={{
                background: "linear-gradient(to top, rgba(13,15,18,0.72), transparent)",
              }}
            />
          </div>
        </div>

        <div className="flex items-center gap-3 text-[12px]" style={{ color: "var(--text-muted)" }}>
          <div className="flex -space-x-2">
            <img src="/brand/abdul_avatar.webp" alt="Abdul Mueed Lashary" className="h-6 w-6 rounded-full object-cover ring-1 ring-black/20" />
            <img src="/brand/aswad_avatar.webp" alt="Aswad Ammar Lashary" className="h-6 w-6 rounded-full object-cover ring-1 ring-black/20" />
          </div>
          <span>Lashary Softwares</span>
        </div>
      </div>

      <div className="flex items-center justify-center p-8 overflow-y-auto">
        <div className="w-full max-w-[390px] space-y-5 craft-modal-enter">
          <div>
            <h1 className="text-[22px] font-semibold tracking-tight">
              {mode === "signin" ? "Sign in to MarketDesk" : "Create MarketDesk account"}
            </h1>
            <p className="text-[13px] mt-1" style={{ color: "var(--text-secondary)" }}>
              Connect your workspace license to continue.
            </p>
          </div>

          <div className="space-y-2">
            <button
              type="button"
              disabled={busy}
              onClick={handleGoogle}
              className="flex w-full items-center justify-center gap-2.5 rounded-lg py-2.5 px-4 text-[13px] font-medium card-surface card-interactive"
            >
              <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" className="shrink-0">
                <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
                <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
                <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"/>
                <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"/>
              </svg>
              {busyMode === "google" ? "Waiting for Google in browser..." : "Continue with Google"}
            </button>
            {busyMode === "google" && (
              <button
                type="button"
                onClick={handleCancelGoogle}
                className="flex w-full items-center justify-center gap-1.5 rounded-lg py-1.5 px-3 text-[12px] btn-secondary"
              >
                <X className="h-3.5 w-3.5" /> Cancel Google sign-in
              </button>
            )}
          </div>

          <div className="flex items-center gap-3 text-[11.5px]" style={{ color: "var(--text-muted)" }}>
            <div className="h-px flex-1" style={{ backgroundColor: "var(--border)" }} />
            or use email
            <div className="h-px flex-1" style={{ backgroundColor: "var(--border)" }} />
          </div>

          <form onSubmit={handleSubmit} className="space-y-3.5">
            {mode === "signup" && (
              <div>
                <label className="block text-[12px] font-medium mb-1">Name</label>
                <input
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="Business or operator name"
                  className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
                />
              </div>
            )}
            <div>
              <label className="block text-[12px] font-medium mb-1">Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="operator@company.com"
                className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
              />
            </div>
            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="text-[12px] font-medium">Password</label>
                {mode === "signin" && (
                  <button type="button" onClick={handleReset} style={{ color: "var(--accent)" }} className="text-[11.5px] hover:underline">
                    Reset password
                  </button>
                )}
              </div>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
              />
            </div>

            {error && (
              <div key={error} className="rounded-lg p-3 text-[12px] bg-red-500/10 border border-red-500/30 text-red-600 dark:text-red-400 craft-shake">
                {error}
              </div>
            )}
            {info && (
              <div className="rounded-lg p-3 text-[12px] bg-emerald-500/10 border border-emerald-500/30 text-emerald-700 dark:text-emerald-400 craft-view-enter">
                {info}
              </div>
            )}

            <button
              type="submit"
              disabled={busy}
              className="flex w-full items-center justify-center gap-2 rounded-lg py-2.5 text-[13px] font-medium btn-primary"
            >
              <Lock className="h-4 w-4" strokeWidth={1.65} />
              {busyMode === "form"
                ? mode === "signin"
                  ? "Signing in..."
                  : "Creating account..."
                : mode === "signin"
                  ? "Sign in"
                  : "Create account"}
            </button>
          </form>

          <div className="space-y-2 text-center text-[12.5px]" style={{ color: "var(--text-secondary)" }}>
            <div>
              {mode === "signin" ? "No account yet? " : "Already registered? "}
              <button
                type="button"
                onClick={() => {
                  setMode(mode === "signin" ? "signup" : "signin");
                  setError("");
                }}
                style={{ color: "var(--accent)" }}
                className="font-medium hover:underline"
              >
                {mode === "signin" ? "Create account" : "Sign in"}
              </button>
            </div>
            <div>
              <button
                type="button"
                onClick={() =>
                  api
                    .openExternalUrl(
                      "https://wa.me/923347881924?text=Hello%20Lashary%20Softwares%2C%20I%20need%20help%20signing%20in%20to%20MarketDesk.",
                    )
                    .catch(() => {})
                }
                className="inline-flex items-center gap-1 text-[11.5px] hover:underline"
                style={{ color: "var(--text-muted)" }}
              >
                <ExternalLink className="h-3 w-3" /> Need help? Chat on WhatsApp
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
