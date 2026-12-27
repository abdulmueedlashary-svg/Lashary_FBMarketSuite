import { useEffect, useMemo, useState } from "react";
import {
  Check,
  Clock,
  Copy,
  ExternalLink,
  Flame,
  ShieldCheck,
  Sparkles,
  Tag,
  Users,
  Video,
  Zap,
  MessageSquare,
} from "lucide-react";
import { api } from "../ipc";
import type { AuthSessionDto } from "../types";
import { toast } from "../components/ui/Toaster";

interface PricingPageProps {
  auth?: AuthSessionDto | null;
  embedded?: boolean;
  onPlanChosen?: (planId: string, billingCycle: "monthly" | "annual") => void;
}

interface TierMeta {
  id: string;
  name: string;
  badge: string;
  tagline: string;
  featured?: boolean;
  monthlyPkr: number;
  baseMonthlyPkr: number;
  monthlyUsd: number;
  baseMonthlyUsd: number;
  seats: number;
  workers: number;
  highlights: string[];
}

const FALLBACK_TIERS: TierMeta[] = [
  {
    id: "go",
    name: "Go",
    badge: "Solo Starter",
    tagline: "Everything one seller needs to automate Marketplace & start creating.",
    monthlyPkr: 999,
    baseMonthlyPkr: 1249,
    monthlyUsd: 5,
    baseMonthlyUsd: 6,
    seats: 1,
    workers: 2,
    highlights: [
      "1 PC seat · 2 parallel workers",
      "Facebook Marketplace posting & schedules",
      "Aria free AI assistant + Neural Voice",
      "10 Creator Studio pure-code renders / mo",
      "1 Brand Kit · 2 social channels",
    ],
  },
  {
    id: "pro",
    name: "Pro",
    badge: "Most Popular",
    tagline: "Full velocity for serious sellers: 50x sharding, unlimited studio & 24/7 inbox.",
    featured: true,
    monthlyPkr: 2499,
    baseMonthlyPkr: 3125,
    monthlyUsd: 14,
    baseMonthlyUsd: 18,
    seats: 2,
    workers: 5,
    highlights: [
      "2 PC seats · 5 parallel workers",
      "50x Sharded Multi-Account Marketplace posting",
      "Unlimited Creator Studio (Video, 3D, PixelCore, Safe Zones)",
      "24/7 Automated Buyer Inbox Replies",
      "3 Daily Autopilot Pipelines across all 6 platforms",
      "Multi-model Swarm with automatic Backup failover",
    ],
  },
  {
    id: "pro_plus",
    name: "Pro+",
    badge: "Best for Studios",
    tagline: "High-volume content teams, Pay-Per-Call lead hunters & multi-brand sellers.",
    monthlyPkr: 4999,
    baseMonthlyPkr: 6249,
    monthlyUsd: 29,
    baseMonthlyUsd: 36,
    seats: 5,
    workers: 12,
    highlights: [
      "5 PC seats · 12 parallel workers",
      "Unlimited Daily Autopilot Pipelines & Social Channels",
      "Comment-to-DM Keyword Funnels & Evergreen Recycling",
      "Pay-Per-Call (PPC), Lead Finder & Visibility Check",
      "A/B Cover Thumbnails · 5 Brand Kits · Aria Voiceover Studio",
    ],
  },
  {
    id: "max",
    name: "Max",
    badge: "Agency Fleet",
    tagline: "Maximum scale for agencies managing client fleets and studio production.",
    monthlyPkr: 9999,
    baseMonthlyPkr: 12499,
    monthlyUsd: 59,
    baseMonthlyUsd: 74,
    seats: 15,
    workers: 30,
    highlights: [
      "15 PC seats · 30 parallel workers",
      "Dynamic Live-RAM Swarm (10–24+ AI Agents) + Skydive UIA Control",
      "Unlimited Blank Generative Canvas (Cartoons, Anime, 3D, MP4 Audio)",
      "VIP WhatsApp onboarding & priority selector updates",
      "Full Voice-to-Voice Call & Multimodal Desktop automation",
    ],
  },
];

const COMPARISON_ROWS: { category: string; feature: string; go: string; pro: string; pro_plus: string; max: string }[] = [
  { category: "Marketplace", feature: "PC Seats & Parallel Workers", go: "1 PC · 2 workers", pro: "2 PCs · 5 workers", pro_plus: "5 PCs · 12 workers", max: "15 PCs · 30 workers" },
  { category: "Marketplace", feature: "50x Sharded Multi-Account Campaigns", go: "Standard", pro: "Included", pro_plus: "Included", max: "Priority Fleet" },
  { category: "Marketplace", feature: "2026 Stealth CDP & F2 Instant Renew", go: "Included", pro: "Included", pro_plus: "Included", max: "Included" },
  { category: "Aria & AI", feature: "Aria Companion + Expressive Neural Voice", go: "Included", pro: "Included", pro_plus: "Included", max: "Included" },
  { category: "Aria & AI", feature: "Real Low → Max Thinking + Saved State", go: "Included", pro: "Included", pro_plus: "Included", max: "Included" },
  { category: "Aria & AI", feature: "Multi-Agent Swarm + Backup Failover", go: "Single Worker", pro: "Parent + Backup", pro_plus: "Live-RAM (10+)", max: "Live-RAM (24+)" },
  { category: "Aria & AI", feature: "Skydive Windows UIA Computer Use", go: "Screen Vision", pro: "Guided Control", pro_plus: "Autonomous Mode", max: "Fleet Autonomous" },
  { category: "Aria & AI", feature: "Voice-to-Voice Call & Multimodal Vision", go: "Voice Summary", pro: "Live Voice Call", pro_plus: "Live Voice Call", max: "Unlimited" },
  { category: "Creator Studio", feature: "Blank Generative Canvas (Cartoons, 3D, Audio MP4)", go: "10 / month", pro: "Unlimited", pro_plus: "Unlimited", max: "Unlimited" },
  { category: "Creator Studio", feature: "3D Studio Turntable & PixelCore Motion", go: "Preview", pro: "Included", pro_plus: "Included", max: "+ Blender Bridge" },
  { category: "Autopilot", feature: "Daily 6-Platform Social Autopilot Pipelines", go: "2 channels", pro: "3 pipelines", pro_plus: "Unlimited", max: "Unlimited" },
  { category: "Autopilot", feature: "24/7 Automated Buyer Inbox Replies", go: "Manual assist", pro: "Included", pro_plus: "+ Comment-to-DM", max: "+ Fleet Routing" },
  { category: "Growth", feature: "Pay-Per-Call (PPC), Lead Finder & SMS", go: "—", pro: "Starter", pro_plus: "Full Suite", max: "Full Suite" },
];

function formatCountdown(secs: number): string {
  const s = Math.max(0, Math.floor(secs));
  const h = String(Math.floor(s / 3600)).padStart(2, "0");
  const m = String(Math.floor((s % 3600) / 60)).padStart(2, "0");
  const rem = String(s % 60).padStart(2, "0");
  return `${h}:${m}:${rem}`;
}

export function PricingPage({ auth, embedded = false, onPlanChosen }: PricingPageProps) {
  const [billing, setBilling] = useState<"monthly" | "annual">("monthly");
  const [currency, setCurrency] = useState<"PKR" | "USD">("PKR");
  const [promoInput, setPromoInput] = useState("");
  const [appliedCode, setAppliedCode] = useState("FLASH20");
  const [appliedDiscount, setAppliedDiscount] = useState(20);
  const [promoMsg, setPromoMsg] = useState("24h Launch Flash Drop active");
  const [promoErr, setPromoErr] = useState("");
  const [remainingSecs, setRemainingSecs] = useState(23 * 3600 + 48 * 60 + 12);
  const [livePlans, setLivePlans] = useState<TierMeta[]>(FALLBACK_TIERS);
  const [weeklyVolume, setWeeklyVolume] = useState(40);
  const [showMatrix, setShowMatrix] = useState(!embedded);
  const [activatingId, setActivatingId] = useState<string | null>(null);

  const loadOffers = async (code?: string) => {
    try {
      const bundle = await api.getOffers(code);
      setRemainingSecs(bundle.remainingSecs > 60 ? bundle.remainingSecs : 85_400);
      setAppliedCode(bundle.appliedCode || "FLASH20");
      setAppliedDiscount(bundle.appliedDiscountPercent || 20);
      setPromoMsg(bundle.appliedReason || "24h Launch Flash Drop");
      setPromoErr(bundle.promoError || "");
      if (bundle.plans && bundle.plans.length > 0) {
        const merged = FALLBACK_TIERS.map((fb) => {
          const match = bundle.plans.find((p) => p.id === fb.id);
          if (!match) return fb;
          return {
            ...fb,
            name: match.name || fb.name,
            monthlyPkr: match.finalMonthlyPkr,
            baseMonthlyPkr: match.baseMonthlyPkr,
            monthlyUsd: match.finalMonthlyUsd,
            baseMonthlyUsd: match.baseMonthlyUsd,
            seats: match.seats || fb.seats,
            workers: match.concurrentThreads || fb.workers,
          };
        });
        setLivePlans(merged);
      }
    } catch {
      // keep smooth fallback catalog offline
    }
  };

  useEffect(() => {
    void loadOffers();
  }, []);

  useEffect(() => {
    const id = window.setInterval(() => {
      setRemainingSecs((prev) => (prev > 0 ? prev - 1 : 24 * 3600));
    }, 1000);
    return () => window.clearInterval(id);
  }, []);

  const hoursSavedPerWeek = useMemo(() => Math.max(4, Math.round(weeklyVolume * 0.42)), [weeklyVolume]);

  const computeDisplayedPrice = (t: TierMeta) => {
    const isAnnual = billing === "annual";
    const factor = isAnnual ? 0.65 : 1.0; // Save 35% on annual billing
    if (currency === "PKR") {
      const price = isAnnual
        ? Math.max(499, Math.round((t.monthlyPkr * factor) / 10) * 10 - 1)
        : t.monthlyPkr;
      const regular = t.baseMonthlyPkr;
      const annualSave = Math.max(0, (regular - price) * 12);
      return {
        label: `Rs. ${price.toLocaleString()}`,
        strike: `Rs. ${regular.toLocaleString()}`,
        saveNote: isAnnual
          ? `Save Rs. ${annualSave.toLocaleString()}/yr`
          : `Save Rs. ${Math.max(0, regular - price).toLocaleString()}/mo`,
      };
    }
    const price = Math.max(3, Math.round(t.monthlyUsd * factor));
    const regular = t.baseMonthlyUsd;
    return {
      label: `$${price}`,
      strike: `$${regular}`,
      saveNote: isAnnual
        ? `Save $${Math.max(0, (regular - price) * 12)}/yr`
        : `Save $${Math.max(0, regular - price)}/mo`,
    };
  };

  const buildWhatsappMessage = (tier: TierMeta) => {
    const p = computeDisplayedPrice(tier);
    const email = auth?.user?.email || "New Customer";
    const hwid = auth?.hwid || "Pending Device ID";
    return `Hi Lashary Softwares! I want to activate MarketDesk ${tier.name} (${billing === "annual" ? "Annual -35%" : "Monthly"}) at ${p.label}/mo using code ${appliedCode}.\nAccount: ${email}\nDevice ID: ${hwid}`;
  };

  const handleActivate = async (tier: TierMeta) => {
    setActivatingId(tier.id);
    try {
      if (auth?.signedIn) {
        await api.selectPlan(tier.id, billing).catch(() => {});
      }
      onPlanChosen?.(tier.id, billing);
      const msg = buildWhatsappMessage(tier);
      const url = `https://wa.me/923347881924?text=${encodeURIComponent(msg)}`;
      await api.openExternalUrl(url);
      toast.success(`Opening WhatsApp to activate MarketDesk ${tier.name}.`);
    } catch (e) {
      toast.error(String(e));
    } finally {
      setActivatingId(null);
    }
  };

  const handleCopyDetails = async (tier: TierMeta) => {
    try {
      await navigator.clipboard.writeText(buildWhatsappMessage(tier));
      toast.success(`Copied ${tier.name} activation message.`);
    } catch {
      toast.error("Could not copy to clipboard.");
    }
  };

  return (
    <div className={`w-full ${embedded ? "space-y-6" : "mx-auto max-w-[1260px] space-y-8 pb-12"}`}>
      {/* 24h Launch Flash Drop Ribbon (hidden when embedded inside Activation modal which already shows the top bar) */}
      {!embedded && (
        <div className="craft-sale-ribbon rounded-xl px-4 py-2.5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 text-[12.5px] font-semibold">
            <Flame size={15} className="shrink-0" />
            <span>
              {appliedDiscount}% OFF Launch Drop — Code <span className="font-mono underline">{appliedCode}</span> ({promoMsg})
            </span>
          </div>
          <div className="flex items-center gap-1.5 rounded-full bg-black/25 px-3 py-1 font-mono text-[12px] font-semibold tabular-nums">
            <Clock size={12} />
            <span>Ends in {formatCountdown(remainingSecs)}</span>
          </div>
        </div>
      )}

      {/* Editorial Header + Switchers */}
      <div className="flex flex-col gap-5 md:flex-row md:items-end md:justify-between">
        <div className="max-w-[640px] space-y-2">
          <h1 className={embedded ? "type-page" : "type-hero"}>
            <span className="kt-line-clip">
              <span className="kt-line-reveal">Simple plans built to</span>
            </span>
            <span className="kt-line-clip">
              <span className="kt-line-reveal kt-stagger-2">
                <span className="md-highlight">pay for themselves</span> on day one.
              </span>
            </span>
          </h1>
          <p className="type-body">
            Every tier includes MarketDesk desktop automation, Aria's warm neural voice, and local privacy on your own PC.
          </p>
        </div>

        {/* Billing + Currency Controls */}
        <div className="flex flex-wrap items-center gap-2.5">
          <div className="inline-flex items-center rounded-xl p-1 inset-surface">
            <button
              type="button"
              onClick={() => setBilling("monthly")}
              className={`rounded-lg px-3 py-1.5 text-[12.5px] font-medium ${
                billing === "monthly" ? "btn-primary" : ""
              }`}
            >
              Monthly
            </button>
            <button
              type="button"
              onClick={() => setBilling("annual")}
              className={`rounded-lg px-3 py-1.5 text-[12.5px] font-medium inline-flex items-center gap-1.5 ${
                billing === "annual" ? "btn-primary" : ""
              }`}
            >
              <span>Annual</span>
              <span className="rounded-full bg-white/15 px-1.5 py-0.5 font-mono text-[10px]">-35%</span>
            </button>
          </div>

          <div className="inline-flex items-center rounded-xl p-1 inset-surface">
            <button
              type="button"
              onClick={() => setCurrency("PKR")}
              className={`rounded-lg px-2.5 py-1.5 font-mono text-[12px] font-medium ${
                currency === "PKR" ? "card-surface" : ""
              }`}
            >
              PKR
            </button>
            <button
              type="button"
              onClick={() => setCurrency("USD")}
              className={`rounded-lg px-2.5 py-1.5 font-mono text-[12px] font-medium ${
                currency === "USD" ? "card-surface" : ""
              }`}
            >
              USD
            </button>
          </div>
        </div>
      </div>

      {/* Promo Code Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl px-4 py-3 inset-surface">
        <div className="flex items-center gap-2 text-[12.5px]" style={{ color: "var(--text-secondary)" }}>
          <Tag size={14} style={{ color: "var(--accent)" }} />
          <span>Have a creator, switcher, or agency code? Unlock up to 50% OFF:</span>
        </div>
        <div className="flex items-center gap-2">
          <input
            value={promoInput}
            onChange={(e) => setPromoInput(e.target.value.toUpperCase())}
            placeholder="Try FLASH20, VIP35, SWITCH50"
            className="w-52 rounded-lg px-3 py-1.5 font-mono text-[12px] card-surface"
          />
          <button
            type="button"
            onClick={() => void loadOffers(promoInput.trim() || "FLASH20")}
            className="rounded-lg px-3.5 py-1.5 text-[12px] btn-secondary"
          >
            Apply Code
          </button>
        </div>
        {promoErr && <div className="w-full text-[12px] text-red-500">{promoErr}</div>}
      </div>

      {/* 4-Tier Commercial Ladder: Go · Pro (Hero) · Pro+ · Max */}
      <div
        className={`grid grid-cols-1 gap-4 items-stretch ${
          embedded ? "md:grid-cols-2" : "md:grid-cols-2 xl:grid-cols-4"
        }`}
      >
        {livePlans.map((tier) => {
          const p = computeDisplayedPrice(tier);
          const isCurrent =
            auth?.user?.planName?.toLowerCase() === tier.name.toLowerCase() ||
            auth?.user?.planName?.toLowerCase() === tier.id;
          return (
            <div
              key={tier.id}
              className={`relative flex flex-col justify-between rounded-2xl p-5 card-surface ${
                tier.featured ? "ring-1 ring-[var(--accent)] xl:-translate-y-1.5" : ""
              }`}
              style={
                tier.featured
                  ? {
                      borderColor: "var(--accent)",
                      boxShadow: "inset 0 1px 0 var(--top-highlight), 0 14px 32px -18px rgba(0,0,0,0.45)",
                    }
                  : undefined
              }
            >
              <div className="space-y-4">
                <div className="flex items-center justify-between gap-2">
                  <h2 className="font-display text-[20px] font-semibold tracking-tight">
                    {tier.name}
                  </h2>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                      tier.featured ? "btn-primary" : "inset-surface"
                    }`}
                  >
                    {isCurrent ? "Current Plan" : tier.badge}
                  </span>
                </div>

                <p className="text-[12.5px] leading-relaxed min-h-[38px]" style={{ color: "var(--text-secondary)" }}>
                  {tier.tagline}
                </p>

                <div className="border-t pt-4 hairline-divider">
                  <div className="flex items-baseline gap-1.5 whitespace-nowrap">
                    <span
                      key={`${tier.id}-${billing}-${currency}-${appliedCode}`}
                      className={`font-mono font-semibold tracking-tight kt-roll-digit ${
                        embedded ? "text-[26px]" : "text-[28px]"
                      }`}
                    >
                      {p.label}
                    </span>
                    <span className="text-[12px] shrink-0" style={{ color: "var(--text-muted)" }}>
                      / mo
                    </span>
                  </div>
                  <div className="mt-1 flex flex-wrap items-center gap-2 text-[11.5px]">
                    <span className="line-through font-mono" style={{ color: "var(--text-muted)" }}>
                      {p.strike}
                    </span>
                    <span className="font-semibold" style={{ color: "var(--accent)" }}>
                      {p.saveNote}
                    </span>
                  </div>
                </div>

                <ul className="space-y-2 pt-1">
                  {tier.highlights.map((feat) => (
                    <li key={feat} className="flex items-start gap-2 text-[12.5px] leading-snug">
                      <Check size={14} className="mt-0.5 shrink-0" style={{ color: "var(--accent)" }} />
                      <span>{feat}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="mt-6 space-y-2">
                <button
                  type="button"
                  disabled={activatingId === tier.id}
                  onClick={() => void handleActivate(tier)}
                  className={`w-full inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-[13px] ${
                    tier.featured ? "btn-primary" : "btn-secondary"
                  }`}
                >
                  <span>{activatingId === tier.id ? "Opening WhatsApp..." : `Choose ${tier.name}`}</span>
                  <ExternalLink size={13} />
                </button>
                <button
                  type="button"
                  onClick={() => void handleCopyDetails(tier)}
                  className="w-full inline-flex items-center justify-center gap-1.5 rounded-lg py-1.5 text-[11.5px] opacity-75 hover:opacity-100"
                  style={{ color: "var(--text-secondary)" }}
                >
                  <Copy size={11} />
                  <span>Copy WhatsApp order details</span>
                </button>
              </div>
            </div>
          );
        })}
      </div>

      {/* Interactive ROI / Time Saved Slider + Bento Proof Grid */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12 scroll-reveal">
        <div className="lg:col-span-5 rounded-2xl p-5 card-surface flex flex-col justify-between gap-4">
          <div className="space-y-1.5">
            <div className="inline-flex items-center gap-1.5 text-[12px] font-medium" style={{ color: "var(--accent)" }}>
              <Zap size={13} />
              <span>Interactive Time-Saved Calculator</span>
            </div>
            <h3 className="type-section">See how much work MarketDesk takes off your hands</h3>
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between text-[12.5px]">
              <span style={{ color: "var(--text-secondary)" }}>Listings + Promo Videos / week</span>
              <span className="font-mono font-semibold tabular-nums">{weeklyVolume} / wk</span>
            </div>
            <input
              type="range"
              min={10}
              max={200}
              step={5}
              value={weeklyVolume}
              onChange={(e) => setWeeklyVolume(Number(e.target.value))}
              className="w-full accent-[var(--accent)]"
            />
          </div>

          <div className="flex items-center justify-between rounded-xl px-4 py-3 inset-surface">
            <div>
              <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>Estimated manual work saved</div>
              <div className="font-mono text-[22px] font-semibold tabular-nums" style={{ color: "var(--accent)" }}>
                ~{hoursSavedPerWeek} hrs / week
              </div>
            </div>
            <div className="text-right text-[12px] max-w-[170px]" style={{ color: "var(--text-secondary)" }}>
              Recommended tier:{" "}
              <strong className="text-[var(--text)]">
                {weeklyVolume >= 120 ? "Max" : weeklyVolume >= 60 ? "Pro+" : weeklyVolume >= 25 ? "Pro" : "Go"}
              </strong>
            </div>
          </div>
        </div>

        <div className="lg:col-span-7 grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div className="rounded-2xl p-4 card-surface space-y-2">
            <Video size={17} style={{ color: "var(--accent)" }} />
            <div className="font-display text-[14px] font-semibold">Zero-FFmpeg MP4 Studio</div>
            <p className="text-[12px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>
              Create 9:16 Reels, 3D Studio turntables, and PixelCore promos right on your PC — stamped cleanly with code provenance.
            </p>
          </div>
          <div className="rounded-2xl p-4 card-surface space-y-2">
            <MessageSquare size={17} style={{ color: "var(--accent)" }} />
            <div className="font-display text-[14px] font-semibold">24/7 Smart Auto-Inbox</div>
            <p className="text-[12px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>
              Answers buyer inquiries and triggers Comment-to-DM funnels automatically without slowing down your computer.
            </p>
          </div>
          <div className="rounded-2xl p-4 card-surface space-y-2">
            <Users size={17} style={{ color: "var(--accent)" }} />
            <div className="font-display text-[14px] font-semibold">6-Platform Daily Autopilot</div>
            <p className="text-[12px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>
              Set your topic or inventory once — auto-creates and schedules across Facebook, Instagram, YouTube Shorts, TikTok & X.
            </p>
          </div>
        </div>
      </div>

      {/* Expandable Full Comparison Matrix */}
      <div className="rounded-2xl card-surface overflow-hidden scroll-reveal">
        <button
          type="button"
          onClick={() => setShowMatrix((v) => !v)}
          className="flex w-full items-center justify-between px-5 py-4 text-left hover:bg-[var(--surface-muted)]"
        >
          <div className="flex items-center gap-2">
            <Sparkles size={15} style={{ color: "var(--accent)" }} />
            <span className="font-display text-[14.5px] font-semibold">Full Feature Comparison</span>
          </div>
          <span className="text-[12px]" style={{ color: "var(--text-muted)" }}>
            {showMatrix ? "Hide table" : "Compare all tiers"}
          </span>
        </button>

        {showMatrix && (
          <div className="overflow-x-auto border-t hairline-divider">
            <table className="w-full text-left border-collapse text-[12.5px]">
              <thead className="table-head sticky top-0">
                <tr>
                  <th className="px-4 py-3">Capability</th>
                  <th className="px-4 py-3">Go</th>
                  <th className="px-4 py-3" style={{ color: "var(--accent)" }}>Pro ★</th>
                  <th className="px-4 py-3">Pro+</th>
                  <th className="px-4 py-3">Max</th>
                </tr>
              </thead>
              <tbody>
                {COMPARISON_ROWS.map((row) => (
                  <tr key={row.feature} className="table-row">
                    <td className="px-4 py-2.5 font-medium">{row.feature}</td>
                    <td className="px-4 py-2.5" style={{ color: "var(--text-secondary)" }}>{row.go}</td>
                    <td className="px-4 py-2.5 font-medium">{row.pro}</td>
                    <td className="px-4 py-2.5" style={{ color: "var(--text-secondary)" }}>{row.pro_plus}</td>
                    <td className="px-4 py-2.5" style={{ color: "var(--text-secondary)" }}>{row.max}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Trust Strip */}
      <div className="flex flex-wrap items-center justify-center gap-6 pt-2 text-[12px]" style={{ color: "var(--text-muted)" }}>
        <span className="inline-flex items-center gap-1.5">
          <ShieldCheck size={14} style={{ color: "var(--accent)" }} />
          Runs 100% locally on your Windows PC
        </span>
        <span>Instant WhatsApp activation</span>
        <span>24-Hour Free Trial included</span>
      </div>
    </div>
  );
}
