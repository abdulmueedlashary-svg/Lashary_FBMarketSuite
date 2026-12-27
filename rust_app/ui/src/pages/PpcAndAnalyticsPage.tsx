import { useCallback, useEffect, useRef, useState } from "react";
import {
  BarChart3,
  BookOpen,
  Bug,
  FileText,
  HelpCircle,
  MessageSquare,
  Play,
  Plus,
  RefreshCw,
  Save,
  Send,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { api } from "../ipc";
import { OPERATOR_GUIDES } from "../data/policies";
import { CraftCheckbox } from "../components/CraftControls";
import type { AccountSummary, ListingGroupSummary } from "../types";
import { toast } from "../components/ui/Toaster";
import { SegmentedControl } from "../components/ui/SegmentedControl";
import { StatusPill } from "../components/ui/StatusAndSkeleton";

const FALLBACK_PPC_NICHES = [
  { id: "auto_insurance", displayName: "Auto Insurance", minPayoutUsd: 18, maxPayoutUsd: 45 },
  { id: "roofing_repair", displayName: "Roofing & Storm Repair", minPayoutUsd: 35, maxPayoutUsd: 95 },
  { id: "hvac_emergency", displayName: "HVAC Emergency Repair", minPayoutUsd: 28, maxPayoutUsd: 75 },
  { id: "plumbing_24h", displayName: "24/7 Emergency Plumbing", minPayoutUsd: 25, maxPayoutUsd: 70 },
  { id: "solar_install", displayName: "Residential Solar", minPayoutUsd: 40, maxPayoutUsd: 110 },
  { id: "auto_glass", displayName: "Auto Glass & Windshield", minPayoutUsd: 15, maxPayoutUsd: 38 },
];

export function PpcAndEngagementPage({
  accounts,
  onRefresh,
}: {
  accounts: AccountSummary[];
  onRefresh?: () => Promise<void>;
}) {
  const [subtab, setSubtab] = useState<"ppc" | "engagement">("ppc");
  const [ppcData, setPpcData] = useState<Awaited<ReturnType<typeof api.ppcListState>> | null>(null);
  const [nicheId, setNicheId] = useState("auto_insurance");
  const [campName, setCampName] = useState("");
  const [phonesRaw, setPhonesRaw] = useState("(214) 555-0148");
  const [locsRaw, setLocsRaw] = useState("Dallas, TX; Houston, TX");
  const [adCity, setAdCity] = useState("Dallas, TX");
  const [generatedAd, setGeneratedAd] = useState<{
    title: string;
    description: string;
    phone: string;
    suggestedPayout: string;
  } | null>(null);
  const [callerPhone, setCallerPhone] = useState("(214) 555-0192");
  const [callSecs, setCallSecs] = useState(110);

  const [engAccId, setEngAccId] = useState(accounts[0]?.id || "");
  const [engUrl, setEngUrl] = useState("https://www.facebook.com/");
  const [likePost, setLikePost] = useState(true);
  const [commentPost, setCommentPost] = useState(false);
  const [commentText, setCommentText] = useState("Looks great!");
  const [browseReels, setBrowseReels] = useState(true);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<{ ok: boolean; text: string } | null>(null);

  const refreshPpc = useCallback(() => {
    api.ppcListState().then(setPpcData).catch(() => {});
  }, []);

  useEffect(() => {
    refreshPpc();
  }, [refreshPpc]);

  return (
    <div className="space-y-4 max-w-[1440px]">
      <div className="rounded-xl p-3.5 card-surface flex flex-wrap items-center justify-between gap-3">
        <SegmentedControl
          value={subtab}
          onChange={setSubtab}
          options={[
            { id: "ppc", label: "Pay-Per-Call Campaigns" },
            { id: "engagement", label: "Organic Engagement Bot" },
          ]}
        />
        <button
          onClick={refreshPpc}
          className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[12px] btn-secondary"
        >
          <RefreshCw className="h-3.5 w-3.5" strokeWidth={1.65} /> Refresh
        </button>
      </div>

      {notice && (
        <div
          className={`rounded-lg px-4 py-2.5 text-[12.5px] border ${
            notice.ok ? "inset-surface" : "bg-red-500/10 border-red-500/30 text-red-500"
          }`}
        >
          {notice.text}
        </div>
      )}

      {subtab === "ppc" && (
        <div className="space-y-4">
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            <div className="rounded-xl p-4 card-surface">
              <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
                Tracked PPC Revenue
              </div>
              <div className="text-[22px] font-semibold tabular-nums mt-1">
                ${(ppcData?.summary.totalRevenueUsd ?? 0).toFixed(2)}
              </div>
            </div>
            <div className="rounded-xl p-4 card-surface">
              <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
                Total Calls
              </div>
              <div className="text-[22px] font-semibold tabular-nums mt-1">
                {ppcData?.summary.totalCalls ?? 0}
              </div>
            </div>
            <div className="rounded-xl p-4 card-surface">
              <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
                Qualified Calls
              </div>
              <div className="text-[22px] font-semibold tabular-nums mt-1">
                {ppcData?.summary.qualifiedCalls ?? 0}
              </div>
            </div>
            <div className="rounded-xl p-4 card-surface">
              <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
                Qualification Rate
              </div>
              <div className="text-[22px] font-semibold tabular-nums mt-1">
                {ppcData?.summary.qualificationRatePct ?? 0}%
              </div>
            </div>
          </div>

          <div className="grid lg:grid-cols-2 gap-4">
            <div className="rounded-xl p-5 card-surface space-y-3">
              <h2 className="text-[15px] font-semibold">Create PPC Campaign</h2>
              <div className="grid grid-cols-2 gap-2.5">
                <select
                  value={nicheId}
                  onChange={(e) => setNicheId(e.target.value)}
                  className="rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
                >
                  {((ppcData?.niches?.length ?? 0) > 0 ? ppcData!.niches : FALLBACK_PPC_NICHES).map((n) => (
                    <option key={n.id} value={n.id}>
                      {n.displayName} (${n.minPayoutUsd}–${n.maxPayoutUsd})
                    </option>
                  ))}
                </select>
                <input
                  value={campName}
                  onChange={(e) => setCampName(e.target.value)}
                  placeholder="Campaign title"
                  className="rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
                />
              </div>
              <input
                value={phonesRaw}
                onChange={(e) => setPhonesRaw(e.target.value)}
                placeholder="Tracking numbers (comma or semicolon separated)"
                className="w-full rounded-lg px-3 py-2 text-[12.5px] font-mono inset-surface outline-none"
              />
              <input
                value={locsRaw}
                onChange={(e) => setLocsRaw(e.target.value)}
                placeholder="Target cities (e.g. Dallas, TX; Austin, TX)"
                className="w-full rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
              />
              <div className="flex gap-2">
                <button
                  disabled={busy}
                  onClick={async () => {
                    setBusy(true);
                    try {
                      await api.ppcCreateCampaign({
                        nicheId,
                        name: campName,
                        phoneNumbers: phonesRaw.split(/[,;]/).map((s) => s.trim()).filter(Boolean),
                        targetLocations: locsRaw.split(/[,;]/).map((s) => s.trim()).filter(Boolean),
                        notes: "",
                      });
                      setCampName("");
                      refreshPpc();
                      setNotice({ ok: true, text: "Saved Pay-Per-Call campaign." });
                    } catch (e) {
                      setNotice({ ok: false, text: String(e) });
                    } finally {
                      setBusy(false);
                    }
                  }}
                  style={{ backgroundColor: "var(--accent)" }}
                  className="inline-flex items-center gap-1.5 rounded-lg text-white px-4 py-2 text-[12.5px] font-medium"
                >
                  <Plus className="h-3.5 w-3.5" strokeWidth={1.65} /> Save campaign
                </button>
                <button
                  onClick={async () => {
                    try {
                      const ad = await api.ppcGenerateAd({
                        nicheId,
                        phone: phonesRaw.split(/[,;]/)[0]?.trim() || "",
                        targetCity: adCity,
                      });
                      setGeneratedAd(ad);
                    } catch (e) {
                      setNotice({ ok: false, text: String(e) });
                    }
                  }}
                  className="rounded-lg px-3.5 py-2 text-[12.5px] font-medium inset-surface"
                >
                  Generate ad copy
                </button>
              </div>
              {generatedAd && (
                <div className="rounded-lg p-3.5 inset-surface space-y-1.5 text-[12px]">
                  <div className="flex items-center justify-between font-semibold">
                    <span>{generatedAd.title}</span>
                    <span className="font-mono text-[11px]" style={{ color: "var(--text-muted)" }}>
                      {generatedAd.suggestedPayout}
                    </span>
                  </div>
                  <div className="flex gap-2 items-center">
                    <input
                      value={adCity}
                      onChange={(e) => setAdCity(e.target.value)}
                      className="rounded px-2 py-1 text-[11.5px] card-surface border outline-none"
                      style={{ borderColor: "var(--border)" }}
                    />
                    <span className="font-mono text-[11.5px]">{generatedAd.phone}</span>
                  </div>
                  <pre className="whitespace-pre-wrap font-sans text-[12px]" style={{ color: "var(--text-secondary)" }}>
                    {generatedAd.description}
                  </pre>
                  <div className="pt-1 flex justify-end">
                    <button
                      type="button"
                      onClick={async () => {
                        try {
                          const gName = `PPC - ${generatedAd.title.slice(0, 32)}`;
                          await api.saveListingGroup(gName, {
                            listing_type: "service",
                            mode: "standard",
                            standard: {
                              titles: [generatedAd.title],
                              min_price: "0",
                              category: "Services",
                              condition: "New",
                              description: generatedAd.description,
                              locations: [adCity || "Dallas, TX"],
                              service_phone: generatedAd.phone,
                              images: [],
                            },
                          });
                          await onRefresh?.();
                          toast.success(`Saved "${gName}" to My Listings.`);
                        } catch (e) {
                          toast.error(String(e));
                        }
                      }}
                      className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[11.5px] btn-primary"
                    >
                      <Save className="h-3.5 w-3.5" /> Save Ad to My Listings
                    </button>
                  </div>
                </div>
              )}
            </div>

            <div className="rounded-xl p-5 card-surface space-y-3">
              <div className="flex flex-wrap items-end justify-between gap-2">
                <h2 className="text-[15px] font-semibold">
                  Active Campaigns ({ppcData?.campaigns.length ?? 0})
                </h2>
                <div className="flex items-end gap-2 text-[11px]">
                  <label className="space-y-0.5">
                    <span className="block" style={{ color: "var(--text-muted)" }}>Caller #</span>
                    <input
                      value={callerPhone}
                      onChange={(e) => setCallerPhone(e.target.value)}
                      placeholder="Caller #"
                      className="w-[126px] rounded-md px-2 py-1 text-[11.5px] font-mono inset-surface outline-none"
                    />
                  </label>
                  <label className="space-y-0.5">
                    <span className="block" style={{ color: "var(--text-muted)" }}>Duration (s)</span>
                    <input
                      type="number"
                      min={10}
                      value={callSecs}
                      onChange={(e) => setCallSecs(Number(e.target.value) || 90)}
                      className="w-[72px] rounded-md px-2 py-1 text-[11.5px] font-mono inset-surface outline-none"
                      title="Duration (seconds)"
                    />
                  </label>
                </div>
              </div>
              <div className="space-y-2 max-h-[360px] overflow-y-auto">
                {(ppcData?.campaigns ?? []).length === 0 ? (
                  <div className="py-10 text-center text-[12.5px]" style={{ color: "var(--text-muted)" }}>
                    No PPC campaigns yet. Create one to start tracking phone conversions.
                  </div>
                ) : (
                  (ppcData?.campaigns ?? []).map((c) => (
                    <div key={c.id} className="rounded-lg p-3 inset-surface space-y-1.5">
                      <div className="flex items-center justify-between gap-2">
                        <div>
                          <div className="text-[13px] font-semibold">{c.name}</div>
                          <div className="text-[11.5px] font-mono" style={{ color: "var(--text-muted)" }}>
                            {c.phoneNumbers.join(", ") || "No phone"} • {c.qualifiedCalls}/{c.totalCalls} qualified • $
                            {c.totalRevenueUsd.toFixed(2)}
                          </div>
                        </div>
                        <div className="flex items-center gap-1.5">
                          <button
                            onClick={async () => {
                              try {
                                await api.ppcRecordCall({
                                  campaignId: c.id,
                                  callerPhone,
                                  durationSecs: callSecs,
                                });
                                refreshPpc();
                                setNotice({ ok: true, text: `Recorded call (${callSecs}s) on ${c.name}.` });
                              } catch (e) {
                                setNotice({ ok: false, text: String(e) });
                              }
                            }}
                            className="rounded-md px-2.5 py-1 text-[11px] font-medium card-surface border"
                            style={{ borderColor: "var(--border)" }}
                          >
                            Log Call
                          </button>
                          <button
                            onClick={async () => {
                              await api.ppcDeleteCampaign(c.id);
                              refreshPpc();
                            }}
                            className="p-1.5 rounded-md hover:text-red-500"
                            title="Delete campaign"
                          >
                            <Trash2 className="h-3.5 w-3.5" strokeWidth={1.65} />
                          </button>
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {subtab === "engagement" && (
        <div className="rounded-xl p-5 card-surface space-y-3 max-w-[760px]">
          <h2 className="text-[15px] font-semibold">Organic Feed Activity & Warmup</h2>
          <p className="text-[12.5px]" style={{ color: "var(--text-secondary)" }}>
            Scrolls your Facebook feed naturally, likes a post, leaves an optional comment, and watches Reels for a few seconds to keep your account healthy.
          </p>
          <select
            value={engAccId}
            onChange={(e) => setEngAccId(e.target.value)}
            className="w-full rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
          >
            <option value="">Select account</option>
            {accounts.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name} ({a.status})
              </option>
            ))}
          </select>
          <input
            value={engUrl}
            onChange={(e) => setEngUrl(e.target.value)}
            placeholder="https://www.facebook.com/"
            className="w-full rounded-lg px-3 py-2 text-[12.5px] font-mono inset-surface outline-none"
          />
          <div className="flex flex-wrap gap-5 text-[12.5px]">
            <CraftCheckbox checked={likePost} onChange={setLikePost} label="Like visible feed post" />
            <CraftCheckbox checked={commentPost} onChange={setCommentPost} label="Leave positive comment" />
            <CraftCheckbox checked={browseReels} onChange={setBrowseReels} label="Browse Reels (12s)" />
          </div>
          {commentPost && (
            <input
              value={commentText}
              onChange={(e) => setCommentText(e.target.value)}
              placeholder="Comment text"
              className="w-full rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
            />
          )}
          <button
            disabled={busy}
            onClick={async () => {
              const id = engAccId || accounts[0]?.id;
              if (!id) {
                setNotice({ ok: false, text: "Select or add an account first." });
                return;
              }
              setBusy(true);
              try {
                const res = await api.runOrganicEngagement({
                  accountId: id,
                  targetUrl: engUrl,
                  likeEnabled: likePost,
                  commentEnabled: commentPost,
                  commentText,
                  browseReels,
                });
                const msg =
                  typeof res.message === "string" && res.message.trim()
                    ? res.message
                    : "Finished organic engagement session.";
                setNotice({ ok: true, text: msg });
              } catch (e) {
                setNotice({ ok: false, text: String(e) });
              } finally {
                setBusy(false);
              }
            }}
            style={{ backgroundColor: "var(--accent)" }}
            className="inline-flex items-center gap-1.5 rounded-lg text-white px-4 py-2 text-[12.5px] font-medium"
          >
            <Send className="h-3.5 w-3.5" strokeWidth={1.65} /> Run organic engagement
          </button>
        </div>
      )}
    </div>
  );
}

type MetricKey = "views" | "listingsPublished" | "inquiries" | "phonesCaptured";

export function AnalyticsAndInventoryPage({
  listingGroups,
}: {
  listingGroups: ListingGroupSummary[];
}) {
  const [summary, setSummary] = useState<Awaited<ReturnType<typeof api.getAnalyticsSummary>> | null>(null);
  const [metric, setMetric] = useState<MetricKey>("listingsPublished");
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  const load = useCallback(() => {
    api.getAnalyticsSummary().then(setSummary).catch(() => {});
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const recent = summary?.recentDaily ?? [];
  const maxVal = Math.max(1, ...recent.map((d) => Number(d[metric] || 0)));
  const activeDay = hoverIdx !== null ? recent[hoverIdx] : recent[recent.length - 1];

  const W = 720;
  const H = 160;
  const padX = 24;
  const padY = 18;
  const innerW = W - padX * 2;
  const innerH = H - padY * 2;

  const points = recent
    .map((d, i) => {
      const x = recent.length > 1 ? padX + (i / (recent.length - 1)) * innerW : W / 2;
      const val = Number(d[metric] || 0);
      const y = padY + innerH - (val / maxVal) * innerH;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");

  return (
    <div className="space-y-4 max-w-[1440px]">
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
        <div className="rounded-xl p-4 card-surface">
          <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
            30d Published
          </div>
          <div className="text-[22px] font-semibold tabular-nums mt-1">{summary?.totalPublished ?? 0}</div>
          <div className="text-[11px] font-mono" style={{ color: "var(--text-muted)" }}>
            Growth {summary?.growthPct ?? 0}%
          </div>
        </div>
        <div className="rounded-xl p-4 card-surface">
          <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
            30d Views
          </div>
          <div className="text-[22px] font-semibold tabular-nums mt-1">{summary?.totalViews ?? 0}</div>
        </div>
        <div className="rounded-xl p-4 card-surface">
          <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
            Buyer Inquiries
          </div>
          <div className="text-[22px] font-semibold tabular-nums mt-1">{summary?.totalInquiries ?? 0}</div>
        </div>
        <div className="rounded-xl p-4 card-surface">
          <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
            Phones Captured
          </div>
          <div className="text-[22px] font-semibold tabular-nums mt-1">{summary?.totalPhones ?? 0}</div>
        </div>
        <div className="rounded-xl p-4 card-surface">
          <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
            View → Lead Rate
          </div>
          <div className="text-[22px] font-semibold tabular-nums mt-1">{summary?.conversionRatePct ?? 0}%</div>
        </div>
      </div>

      <div className="rounded-xl p-5 card-surface space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-[15px] font-semibold flex items-center gap-2">
              <BarChart3 className="h-4 w-4" style={{ color: "var(--text-muted)" }} strokeWidth={1.65} /> 14-Day Funnel Trend
            </h2>
            {activeDay && (
              <div className="text-[11.5px] font-mono tabular-nums mt-0.5" style={{ color: "var(--text-muted)" }}>
                {activeDay.date} • {activeDay.listingsPublished} published • {activeDay.views} views • {activeDay.inquiries} inquiries • {activeDay.phonesCaptured} phones
              </div>
            )}
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <SegmentedControl
              size="sm"
              value={metric}
              onChange={setMetric}
              options={[
                { id: "views", label: "Views" },
                { id: "listingsPublished", label: "Published" },
                { id: "inquiries", label: "Inquiries" },
                { id: "phonesCaptured", label: "Phones" },
              ]}
            />
            <button onClick={load} className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[12px] btn-secondary">
              <RefreshCw className="h-3.5 w-3.5" strokeWidth={1.65} /> Refresh
            </button>
          </div>
        </div>

        <div className="w-full overflow-x-auto">
          {recent.length === 0 ? (
            <div className="py-12 text-center text-[12.5px] rounded-xl inset-surface" style={{ color: "var(--text-muted)" }}>
              No daily trend data yet — start posting or syncing inquiries to watch your 14-day funnel chart populate automatically.
            </div>
          ) : (
            <svg viewBox={`0 0 ${W} ${H + 22}`} className="w-full h-[185px] select-none">
            {[0.25, 0.5, 0.75, 1].map((frac) => {
              const y = padY + innerH * (1 - frac);
              return (
                <line
                  key={frac}
                  x1={padX}
                  x2={W - padX}
                  y1={y}
                  y2={y}
                  stroke="var(--border)"
                  strokeDasharray="3 4"
                />
              );
            })}
            {recent.length > 1 && (
              <polyline
                fill="none"
                stroke="var(--accent)"
                strokeWidth="2.2"
                strokeLinejoin="round"
                strokeLinecap="round"
                points={points}
                opacity="0.85"
              />
            )}
            {recent.map((d, i) => {
              const x = recent.length > 1 ? padX + (i / (recent.length - 1)) * innerW : W / 2;
              const val = Number(d[metric] || 0);
              const barH = Math.max(3, (val / maxVal) * innerH);
              const y = padY + innerH - barH;
              const isHover = hoverIdx === i;
              return (
                <g
                  key={d.date}
                  onMouseEnter={() => setHoverIdx(i)}
                  onMouseLeave={() => setHoverIdx(null)}
                  className="cursor-pointer"
                >
                  <rect
                    x={x - 14}
                    y={padY}
                    width={28}
                    height={innerH + 20}
                    fill="transparent"
                  />
                  <rect
                    x={x - 8}
                    y={y}
                    width={16}
                    height={barH}
                    rx={4}
                    fill="var(--accent)"
                    opacity={isHover ? 0.9 : 0.25}
                  />
                  <circle
                    cx={x}
                    cy={y}
                    r={isHover ? 4.5 : 3}
                    fill="var(--surface)"
                    stroke="var(--accent)"
                    strokeWidth="2"
                  />
                  <text
                    x={x}
                    y={H + 14}
                    textAnchor="middle"
                    fontSize="9.5"
                    fontFamily="ui-monospace, monospace"
                    fill={isHover ? "var(--text)" : "var(--text-muted)"}
                  >
                    {d.date.slice(5)}
                  </text>
                </g>
              );
            })}
            </svg>
          )}
        </div>
      </div>

      <div className="rounded-xl p-5 card-surface space-y-3">
        <h2 className="text-[15px] font-semibold">My Listing Groups ({listingGroups.length})</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-[12.5px]">
            <thead>
              <tr className="border-b text-[11.5px]" style={{ borderColor: "var(--border)", color: "var(--text-muted)" }}>
                <th className="py-2 pr-3 font-medium">Catalog Group</th>
                <th className="py-2 pr-3 font-medium">Type</th>
                <th className="py-2 pr-3 font-medium">SKUs / Titles</th>
                <th className="py-2 pr-3 font-medium">Cities / States</th>
                <th className="py-2 pr-3 font-medium">Media Assets</th>
                <th className="py-2 font-medium text-right">Updated</th>
              </tr>
            </thead>
            <tbody>
              {listingGroups.map((g) => (
                <tr key={g.name} className="border-b last:border-0" style={{ borderColor: "var(--border)" }}>
                  <td className="py-2 pr-3 font-medium">{g.name}</td>
                  <td className="py-2 pr-3 font-mono text-[11.5px]">{g.listingType}</td>
                  <td className="py-2 pr-3 tabular-nums">{g.titleCount}</td>
                  <td className="py-2 pr-3 tabular-nums">{g.locationCount}</td>
                  <td className="py-2 pr-3 tabular-nums">{g.imageCount}</td>
                  <td className="py-2 text-right font-mono text-[11px] tabular-nums" style={{ color: "var(--text-muted)" }}>
                    {(g.updatedAt || "").slice(0, 19).replace("T", " ") || "Ready"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

export function SupportAndGuidePage({
  userDisplayName,
  onReplayIntro,
  onOpenPolicies,
}: {
  userDisplayName: string;
  onReplayIntro?: () => void;
  onOpenPolicies?: () => void;
}) {
  const [messages, setMessages] = useState<
    { id: string; text: string; sender: string; senderName: string; timestamp: string }[]
  >([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [bugType, setBugType] = useState("user_bug_report");
  const [bugSummary, setBugSummary] = useState("");
  const [bugNotes, setBugNotes] = useState("");
  const [sendingBug, setSendingBug] = useState(false);
  const [openGuideId, setOpenGuideId] = useState(OPERATOR_GUIDES[0].id);
  const scrollEndRef = useRef<HTMLDivElement | null>(null);

  const loadMsgs = useCallback(() => {
    api
      .supportListMessages()
      .then((rows) => {
        setMessages(rows);
        setErr("");
      })
      .catch((e) => setErr(String(e)));
  }, []);

  useEffect(() => {
    loadMsgs();
  }, [loadMsgs]);

  useEffect(() => {
    scrollEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length]);

  const sendDraft = async () => {
    if (busy || !draft.trim()) return;
    setBusy(true);
    try {
      await api.supportSendMessage(draft, userDisplayName || "Customer");
      setDraft("");
      loadMsgs();
      toast.success("Sent message to support.");
    } catch (e) {
      const msg = String(e);
      setErr(msg);
      toast.error(msg);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="grid lg:grid-cols-2 gap-4 max-w-[1440px]">
      <div className="rounded-xl p-5 card-surface flex flex-col space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-[15px] font-semibold flex items-center gap-2">
            <MessageSquare className="h-4 w-4" style={{ color: "var(--text-muted)" }} strokeWidth={1.65} /> In-App Support Thread
          </h2>
          <button onClick={loadMsgs} className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11.5px] btn-secondary">
            <RefreshCw className="h-3 w-3" strokeWidth={1.65} /> Refresh
          </button>
        </div>
        {err && <div className="text-[12px] text-red-500">{err}</div>}
        <div className="flex-1 min-h-[280px] max-h-[380px] overflow-y-auto space-y-2 rounded-lg p-3 inset-surface">
          {messages.length === 0 ? (
            <div className="py-12 text-center text-[12.5px]" style={{ color: "var(--text-muted)" }}>
              No messages yet. Ask a setup or licensing question below to message Lashary Softwares support directly.
            </div>
          ) : (
            messages.map((m) => {
              const isCustomer = m.sender === "customer" || m.sender === "user";
              return (
                <div
                  key={m.id}
                  className={`rounded-lg p-2.5 text-[12.5px] ${
                    isCustomer ? "card-surface border ml-8" : "bg-blue-500/10 mr-8"
                  }`}
                  style={{ borderColor: "var(--border)" }}
                >
                  <div className="flex justify-between text-[10.5px] mb-0.5" style={{ color: "var(--text-muted)" }}>
                    <span>{isCustomer ? m.senderName || userDisplayName || "You" : "Support Team"}</span>
                    <span className="font-mono">{m.timestamp.slice(0, 16).replace("T", " ")}</span>
                  </div>
                  <div>{m.text}</div>
                </div>
              );
            })
          )}
          <div ref={scrollEndRef} />
        </div>
        <div className="flex gap-2">
          <input
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                void sendDraft();
              }
            }}
            placeholder="Write a message to support... (Press Enter to send)"
            className="flex-1 rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
          />
          <button
            disabled={busy || !draft.trim()}
            onClick={() => void sendDraft()}
            className="inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-[12.5px] btn-primary"
          >
            <Send className="h-3.5 w-3.5" strokeWidth={1.65} /> Send
          </button>
        </div>
      </div>

      <div className="rounded-xl p-5 card-surface space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-[15px] font-semibold flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-emerald-400" strokeWidth={1.65} /> Quick Guides &amp; Help
          </h2>
          <div className="flex items-center gap-2">
            {onReplayIntro && (
              <button
                type="button"
                onClick={onReplayIntro}
                className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[11.5px] btn-secondary"
              >
                <Play className="h-3 w-3 text-emerald-400" /> Replay Welcome
              </button>
            )}
            {onOpenPolicies && (
              <button
                type="button"
                onClick={onOpenPolicies}
                className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[11.5px] btn-secondary"
              >
                <FileText className="h-3 w-3" /> Terms &amp; Privacy
              </button>
            )}
          </div>
        </div>

        <div className="space-y-2">
          {OPERATOR_GUIDES.map((g) => {
            const expanded = openGuideId === g.id;
            return (
              <div key={g.id} className="rounded-xl inset-surface overflow-hidden">
                <button
                  type="button"
                  onClick={() => setOpenGuideId(expanded ? "" : g.id)}
                  className="w-full px-3.5 py-2.5 flex items-center justify-between gap-2 text-left"
                >
                  <div className="min-w-0">
                    <div className="text-[12.5px] font-semibold flex items-center gap-2">
                      <HelpCircle className="h-3.5 w-3.5 text-emerald-400 shrink-0" />
                      <span className="truncate">{g.title}</span>
                    </div>
                    <div className="text-[11px] truncate" style={{ color: "var(--text-muted)" }}>
                      {g.category} • {g.duration} — {g.summary}
                    </div>
                  </div>
                  <span className="text-[11px] font-mono" style={{ color: "var(--text-muted)" }}>
                    {expanded ? "Hide" : "Read"}
                  </span>
                </button>
                {expanded && (
                  <ol className="px-4 pb-3 pt-1 space-y-1.5 text-[12px] list-decimal list-inside border-t" style={{ borderColor: "var(--border)", color: "var(--text-secondary)" }}>
                    {g.steps.map((st, idx) => (
                      <li key={idx} className="leading-relaxed">
                        {st}
                      </li>
                    ))}
                  </ol>
                )}
              </div>
            );
          })}
        </div>

        {/* Feedback & Problem Report Form */}
        <div className="pt-3 border-t space-y-2.5" style={{ borderColor: "var(--border)" }}>
          <div className="text-[13px] font-semibold flex items-center gap-1.5">
            <Bug className="h-4 w-4 text-emerald-400" />
            Report a Problem or Suggest a Feature
          </div>
          <div className="grid sm:grid-cols-[170px_1fr] gap-2">
            <select
              value={bugType}
              onChange={(e) => setBugType(e.target.value)}
              className="rounded-lg px-2.5 py-2 text-[12px] inset-surface outline-none"
            >
              <option value="user_bug_report">Something didn't work</option>
              <option value="cdp_selector_miss">Facebook page changed</option>
              <option value="agent_feature_request">Feature idea</option>
            </select>
            <input
              value={bugSummary}
              onChange={(e) => setBugSummary(e.target.value)}
              placeholder="Short summary (e.g. Mileage box didn't fill on Vehicle form)"
              className="rounded-lg px-3 py-2 text-[12px] inset-surface outline-none"
            />
          </div>
          <textarea
            rows={2}
            value={bugNotes}
            onChange={(e) => setBugNotes(e.target.value)}
            placeholder="Tell us what happened or what would help your workflow..."
            className="w-full rounded-lg px-3 py-2 text-[12px] inset-surface outline-none"
          />
          <div className="flex items-center justify-between gap-2">
            <span className="text-[11px] flex items-center gap-1" style={{ color: "var(--text-muted)" }}>
              <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" /> Personal details &amp; passwords are never sent
            </span>
            <button
              type="button"
              disabled={sendingBug || !bugSummary.trim()}
              onClick={async () => {
                setSendingBug(true);
                try {
                  const res = await api.submitBugReport({
                    errorType: bugType,
                    errorMessage: bugSummary.trim(),
                    notes: bugNotes.trim(),
                  });
                  setBugSummary("");
                  setBugNotes("");
                  toast.success(
                    `Report #${res.crashId.slice(0, 8)} sent${res.deliveredFirestore ? " — thank you!" : " (saved locally)."}`,
                  );
                } catch (e) {
                  toast.error(String(e));
                } finally {
                  setSendingBug(false);
                }
              }}
              className="inline-flex items-center gap-1.5 rounded-lg px-3.5 py-1.5 text-[12px] btn-primary"
            >
              <Send className="h-3.5 w-3.5" /> {sendingBug ? "Sending..." : "Send Feedback"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
