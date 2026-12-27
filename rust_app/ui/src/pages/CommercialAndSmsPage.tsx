import { useEffect, useRef, useState } from "react";
import { Eye, PhoneCall, RefreshCw, Send, Volume2 } from "lucide-react";
import { api } from "../ipc";
import type { AccountSummary } from "../types";
import { useAppStore } from "../stores/appStore";
import { toast } from "../components/ui/Toaster";
import { SegmentedControl } from "../components/ui/SegmentedControl";
import { StatusPill } from "../components/ui/StatusAndSkeleton";
import { PhotoDropzone } from "../components/ui/PhotoDropzone";

export function CommercialPage({
  accounts,
  onRefresh,
}: {
  accounts: AccountSummary[];
  onRefresh?: () => Promise<void>;
}) {
  const [tab, setTab] = useState<"inbox" | "groups" | "radars" | "creator" | "video">("inbox");
  const [accountId, setAccountId] = useState(accounts[0]?.id || "");
  const [threads, setThreads] = useState<{ buyerName: string; snippet: string; listingTitle: string }[]>([]);
  const [replyBuyer, setReplyBuyer] = useState("");
  const [selectedSnippet, setSelectedSnippet] = useState("");
  const [selectedListingTitle, setSelectedListingTitle] = useState("");
  const [replyText, setReplyText] = useState("Hi! Yes, it is still available. When would you like to stop by?");
  const [draftingReply, setDraftingReply] = useState(false);
  const [groupUrl, setGroupUrl] = useState("https://www.facebook.com/groups/");
  const [groupAction, setGroupAction] = useState("join");
  const [postText, setPostText] = useState("Available now — message for local pickup.");
  const [groupImages, setGroupImages] = useState<string[]>([]);
  const [groupHistory, setGroupHistory] = useState<
    { id: string; group_url: string; post_text: string; posted_at: number; status: string }[]
  >([]);
  const [intentResult, setIntentResult] = useState<{
    intent: string;
    stage: string;
    leadScore: number;
    phone: string;
    email: string;
    isEscalated: boolean;
  } | null>(null);
  const [radarData, setRadarData] = useState<Awaited<ReturnType<typeof api.radarsSnapshot>> | null>(null);
  const [huntGroupUrl, setHuntGroupUrl] = useState("https://www.facebook.com/groups/");
  const [huntNiche, setHuntNiche] = useState("furniture, sofa, table");
  const [ghostQuery, setGhostQuery] = useState("");
  const [leadAuthor, setLeadAuthor] = useState("");
  const [leadNiche, setLeadNiche] = useState("Furniture");
  const [leadSnippet, setLeadSnippet] = useState("ISO solid wood dining table near Dallas");
  const [idLocale, setIdLocale] = useState("usa");
  const [idContact, setIdContact] = useState("");
  const [idPreview, setIdPreview] = useState<Awaited<ReturnType<typeof api.previewGeneratedIdentity>> | null>(null);
  const [videos, setVideos] = useState<{ id: string; title: string; nicheOrCategory: string; durationSeconds: number; videoPath: string; status: string }[]>([]);
  const [vidTitle, setVidTitle] = useState("Warehouse Clearance");
  const [vidImage, setVidImage] = useState("");
  const [notice, setNotice] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  const loadAux = () => {
    api.radarsSnapshot().then(setRadarData).catch(() => {});
    api.videoLibrary().then(setVideos).catch(() => {});
    api.getGroupPostsHistory().then(setGroupHistory).catch(() => {});
  };

  useEffect(() => {
    loadAux();
  }, []);

  const ensureAccount = () => {
    const id = accountId || accounts[0]?.id;
    if (!id) setNotice({ ok: false, text: "Select or add an account first." });
    return id || "";
  };

  return (
    <div className="space-y-4 max-w-[1440px]">
      <div className="rounded-xl p-3.5 card-surface flex flex-wrap items-center justify-between gap-3">
        <SegmentedControl
          value={tab}
          onChange={setTab}
          options={[
            { id: "inbox", label: "Inbox & Replies" },
            { id: "groups", label: "Group Posting" },
            { id: "radars", label: "Lead Finder & Check" },
            { id: "creator", label: "Warmup & Creator" },
            { id: "video", label: "Video & Voice" },
          ]}
        />

        <select
          value={accountId}
          onChange={(e) => setAccountId(e.target.value)}
          className="rounded-lg px-3 py-1.5 text-[12px] inset-surface outline-none"
        >
          <option value="">Select account</option>
          {accounts.map((a) => (
            <option key={a.id} value={a.id}>{a.name} ({a.status})</option>
          ))}
        </select>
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

      {tab === "inbox" && (
        <div className="grid lg:grid-cols-2 gap-4">
          <div className="rounded-xl p-5 card-surface space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-[15px] font-semibold">Marketplace Inbox</h2>
              <button
                disabled={busy}
                onClick={async () => {
                  const id = ensureAccount();
                  if (!id) return;
                  setBusy(true);
                  try {
                    const res = await api.scanAutoReplyInbox(id, false);
                    setThreads(res.threads);
                    if (res.threads[0]) {
                      setReplyBuyer(res.threads[0].buyerName);
                      setSelectedSnippet(res.threads[0].snippet);
                      setSelectedListingTitle(res.threads[0].listingTitle);
                    }
                    setNotice({ ok: true, text: res.message });
                  } catch (e) {
                    setNotice({ ok: false, text: String(e) });
                  } finally {
                    setBusy(false);
                  }
                }}
                style={{ backgroundColor: "var(--accent)" }}
                className="inline-flex items-center gap-1.5 rounded-lg text-white px-3.5 py-1.5 text-[12px] font-medium"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${busy ? "animate-spin" : ""}`} strokeWidth={1.65} /> Scan inbox
              </button>
            </div>
            <div className="space-y-2 max-h-[340px] overflow-y-auto">
              {threads.length === 0 ? (
                <div className="py-10 text-center text-[12.5px]" style={{ color: "var(--text-muted)" }}>
                  Run Scan inbox to pull active conversations from the selected store.
                </div>
              ) : (
                threads.map((t, idx) => (
                  <div
                    key={idx}
                    onClick={async () => {
                      setReplyBuyer(t.buyerName);
                      setSelectedSnippet(t.snippet);
                      setSelectedListingTitle(t.listingTitle);
                      try {
                        const res = await api.analyzeBuyerMessage(t.snippet);
                        setIntentResult(res);
                      } catch {}
                    }}
                    className={`rounded-lg p-3 inset-surface cursor-pointer space-y-1 border ${
                      replyBuyer === t.buyerName ? "" : "border-transparent"
                    }`}
                    style={replyBuyer === t.buyerName ? { borderColor: "var(--accent)" } : undefined}
                  >
                    <div className="flex justify-between text-[12.5px] font-medium">
                      <span>{t.buyerName}</span>
                      <span className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>{t.listingTitle}</span>
                    </div>
                    <div className="text-[12px]" style={{ color: "var(--text-secondary)" }}>{t.snippet}</div>
                  </div>
                ))
              )}
            </div>
            {intentResult && (
              <div className="rounded-lg p-3 inset-surface flex flex-wrap items-center justify-between gap-2 text-[11.5px]">
                <span className="font-semibold">
                  Lead Intent: {intentResult.intent} ({intentResult.stage} • Score {intentResult.leadScore})
                </span>
                <span className="font-mono" style={{ color: "var(--text-muted)" }}>
                  {intentResult.phone || intentResult.email || (intentResult.isEscalated ? "Escalated" : "No contact extracted")}
                </span>
              </div>
            )}
          </div>

          <div className="rounded-xl p-5 card-surface space-y-3">
            <h2 className="text-[15px] font-semibold">Send Reply</h2>
            <input
              value={replyBuyer}
              onChange={(e) => setReplyBuyer(e.target.value)}
              placeholder="Buyer name"
              className="w-full rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
            />
            {selectedSnippet && (
              <div className="rounded-lg px-3 py-2 text-[11.5px] inset-surface" style={{ color: "var(--text-secondary)" }}>
                <span className="font-medium" style={{ color: "var(--text-primary)" }}>
                  Buyer asked{selectedListingTitle ? ` (${selectedListingTitle})` : ""}:
                </span>{" "}
                "{selectedSnippet}"
              </div>
            )}
            <textarea rows={4} value={replyText} onChange={(e) => setReplyText(e.target.value)} className="w-full rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none" />
            <div className="flex gap-2">
              <button
                disabled={draftingReply}
                onClick={async () => {
                  setDraftingReply(true);
                  try {
                    const buyerMsg = selectedSnippet || "Hi, is this still available?";
                    const listingCtx = selectedListingTitle ? ` for "${selectedListingTitle}"` : "";
                    const draft = await api.generateAiContent(
                      `Write a short, friendly 2-sentence Facebook Marketplace seller reply to ${replyBuyer || "this buyer"}${listingCtx}. Their message was: "${buyerMsg}". Return only the plain reply message with no quotes or markdown.`,
                    );
                    if (draft.trim()) setReplyText(draft.trim().replace(/^["']|["']$/g, ""));
                  } catch (e) {
                    setNotice({ ok: false, text: String(e) });
                  } finally {
                    setDraftingReply(false);
                  }
                }}
                className="rounded-lg px-3.5 py-2 text-[12px] font-medium btn-secondary"
              >
                {draftingReply ? "Writing..." : "Draft with AI"}
              </button>
              <button
                disabled={busy || !replyBuyer.trim() || !replyText.trim()}
                onClick={async () => {
                  const id = ensureAccount();
                  if (!id) return;
                  setBusy(true);
                  try {
                    const res = await api.replyAutoReplyThread({ accountId: id, buyerName: replyBuyer, replyText });
                    const detailMsg =
                      typeof res.details === "object" && res.details && "message" in res.details
                        ? String((res.details as Record<string, unknown>).message)
                        : "Could not send reply — check that the buyer chat is visible in Marketplace Inbox.";
                    setNotice({ ok: res.ok, text: res.ok ? `Sent reply to ${replyBuyer}.` : detailMsg });
                  } catch (e) {
                    setNotice({ ok: false, text: String(e) });
                  } finally {
                    setBusy(false);
                  }
                }}
                className="inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-[12.5px] btn-primary"
              >
                <Send className="h-3.5 w-3.5" strokeWidth={1.65} /> Send reply
              </button>
            </div>
          </div>
        </div>
      )}

      {tab === "groups" && (
        <div className="grid lg:grid-cols-2 gap-4">
          <div className="rounded-xl p-5 card-surface space-y-3">
            <h2 className="text-[15px] font-semibold">Facebook Group Actions</h2>
            <div className="grid grid-cols-[1fr_150px] gap-2.5">
              <input value={groupUrl} onChange={(e) => setGroupUrl(e.target.value)} className="rounded-lg px-3 py-2 text-[12.5px] font-mono inset-surface" />
              <select value={groupAction} onChange={(e) => setGroupAction(e.target.value)} className="rounded-lg px-3 py-2 text-[12.5px] inset-surface">
                <option value="join">Join group</option>
                <option value="visit">Open group</option>
                <option value="post">Publish post</option>
                <option value="bump">Comment bump</option>
              </select>
            </div>
            {(groupAction === "post" || groupAction === "bump") && (
              <textarea
                rows={3}
                value={postText}
                onChange={(e) => setPostText(e.target.value)}
                placeholder={groupAction === "bump" ? "Comment text to bump your post..." : "Write your group post..."}
                className="w-full rounded-lg px-3 py-2 text-[12.5px] inset-surface"
              />
            )}
            {groupAction === "post" && (
              <PhotoDropzone
                paths={groupImages}
                maxFiles={10}
                onChange={setGroupImages}
                onNotify={(msg) => toast.info(msg)}
              />
            )}
            <button
              disabled={busy}
              onClick={async () => {
                const id = ensureAccount();
                if (!id) return;
                setBusy(true);
                try {
                  const res = await api.runGroupSuiteAction({
                    accountId: id,
                    groupUrl,
                    action: groupAction,
                    postText,
                    imagePaths: groupImages,
                  });
                  loadAux();
                  if (res.ok) toast.success(res.message);
                  else toast.error(res.message);
                } catch (e) {
                  toast.error(String(e));
                } finally {
                  setBusy(false);
                }
              }}
              className="inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-[12.5px] btn-primary"
            >
              <Send className="h-3.5 w-3.5" strokeWidth={1.65} /> Run action
            </button>
          </div>

          <div className="rounded-xl p-5 card-surface space-y-3">
            <h2 className="text-[15px] font-semibold">Group Post History ({groupHistory.length})</h2>
            <div className="space-y-2 max-h-[300px] overflow-y-auto">
              {groupHistory.length === 0 ? (
                <div className="py-8 text-center text-[12px]" style={{ color: "var(--text-muted)" }}>
                  Published group posts will appear here with timestamps for bump rotation.
                </div>
              ) : (
                groupHistory.slice(0, 20).map((gp) => (
                  <div key={gp.id} className="rounded-lg p-2.5 inset-surface text-[12px] space-y-0.5">
                    <div className="font-mono text-[11px] truncate" style={{ color: "var(--text-muted)" }}>
                      {gp.group_url}
                    </div>
                    <div className="truncate">{gp.post_text}</div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {tab === "radars" && (
        <div className="grid lg:grid-cols-2 gap-4">
          <div className="rounded-xl p-5 card-surface space-y-3">
            <h2 className="text-[15px] font-semibold">Group Lead Finder (Skips Admins)</h2>
            <div className="flex gap-2">
              <input value={huntGroupUrl} onChange={(e) => setHuntGroupUrl(e.target.value)} placeholder="https://www.facebook.com/groups/..." className="flex-1 rounded-lg px-3 py-2 text-[12px] font-mono inset-surface" />
              <input value={huntNiche} onChange={(e) => setHuntNiche(e.target.value)} placeholder="Keywords" className="w-[150px] rounded-lg px-3 py-2 text-[12px] inset-surface" />
              <button
                disabled={busy}
                onClick={async () => {
                  const id = ensureAccount();
                  if (!id) return;
                  setBusy(true);
                  try {
                    const res = await api.huntGroupLeadsLive({ accountId: id, groupUrl: huntGroupUrl, niche: huntNiche });
                    loadAux();
                    setNotice({ ok: true, text: `Scan complete: added ${res.added} lead(s), skipped ${res.blockedAdmins} admin/mod posts.` });
                  } catch (e) {
                    setNotice({ ok: false, text: String(e) });
                  } finally {
                    setBusy(false);
                  }
                }}
                style={{ backgroundColor: "var(--accent)" }}
                className="rounded-lg text-white px-3.5 py-2 text-[12px] font-medium shrink-0"
              >
                Scan group
              </button>
            </div>
            <div className="grid grid-cols-2 gap-2 pt-1">
              <input value={leadAuthor} onChange={(e) => setLeadAuthor(e.target.value)} placeholder="Manual buyer name" className="rounded-lg px-3 py-2 text-[12px] inset-surface" />
              <input value={leadNiche} onChange={(e) => setLeadNiche(e.target.value)} placeholder="Niche" className="rounded-lg px-3 py-2 text-[12px] inset-surface" />
            </div>
            <div className="flex gap-2">
              <input value={leadSnippet} onChange={(e) => setLeadSnippet(e.target.value)} placeholder="Intent text" className="flex-1 rounded-lg px-3 py-2 text-[12px] inset-surface" />
              <button
                onClick={async () => {
                  try {
                    await api.addHuntedLead({ authorName: leadAuthor, badgeText: "Member", sourceContext: "Manual entry", snippet: leadSnippet, niche: leadNiche });
                    loadAux();
                    setNotice({ ok: true, text: "Added lead (whitelist verified)." });
                  } catch (e) {
                    setNotice({ ok: false, text: String(e) });
                  }
                }}
                className="rounded-lg px-3.5 py-2 text-[12px] font-medium inset-surface"
              >
                Add lead
              </button>
            </div>
            <div className="space-y-1.5 max-h-[220px] overflow-y-auto">
              {(radarData?.leads || []).map((l) => (
                <div key={l.id} className="rounded-lg p-2.5 inset-surface text-[12px]">
                  <div className="font-medium">{l.authorName} • {l.nicheKeyword}</div>
                  <div style={{ color: "var(--text-secondary)" }}>{l.detectedIntentSnippet}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="space-y-4">
            <div className="rounded-xl p-5 card-surface space-y-3">
              <h2 className="text-[15px] font-semibold">Listing Visibility Check</h2>
              <div className="flex gap-2">
                <input value={ghostQuery} onChange={(e) => setGhostQuery(e.target.value)} placeholder="Listing title to check in public search" className="flex-1 rounded-lg px-3 py-2 text-[12px] inset-surface" />
                <button
                  disabled={busy}
                  onClick={async () => {
                    const id = ensureAccount();
                    if (!id || !ghostQuery.trim()) return;
                    setBusy(true);
                    try {
                      await api.auditGhostingLive(id, ghostQuery.trim(), false);
                      loadAux();
                      setNotice({ ok: true, text: `Audited index visibility for "${ghostQuery}".` });
                    } catch (e) {
                      setNotice({ ok: false, text: String(e) });
                    } finally {
                      setBusy(false);
                    }
                  }}
                  style={{ backgroundColor: "var(--accent)" }}
                  className="inline-flex items-center gap-1.5 rounded-lg text-white px-4 py-2 text-[12px] font-medium"
                >
                  <Eye className="h-3.5 w-3.5" strokeWidth={1.65} /> Audit
                </button>
              </div>
              <div className="space-y-1.5 max-h-[150px] overflow-y-auto">
                {(radarData?.audits || []).map((a) => (
                  <div key={a.listingId} className="flex items-center justify-between rounded-lg p-2.5 inset-surface text-[12px] gap-2">
                    <span className="truncate font-medium">{a.title}</span>
                    <StatusPill tone={a.isIndexed ? "success" : "danger"}>{a.status}</StatusPill>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-xl p-5 card-surface space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-[15px] font-semibold">Buyer Follow-Up Queue</h2>
                <button
                  disabled={busy}
                  onClick={async () => {
                    const id = ensureAccount();
                    if (!id) return;
                    setBusy(true);
                    try {
                      const res = await api.dispatchRecoveryTouches(id, false);
                      loadAux();
                      setNotice({ ok: res.ok, text: res.message || `Sent ${res.dispatched} follow-up(s).` });
                    } catch (e) {
                      setNotice({ ok: false, text: String(e) });
                    } finally {
                      setBusy(false);
                    }
                  }}
                  className="rounded-lg px-3 py-1.5 text-[12px] font-medium inset-surface"
                >
                  Send due touches
                </button>
              </div>
              <div className="space-y-1.5 max-h-[120px] overflow-y-auto text-[12px]">
                {(radarData?.recoveryThreads || []).length === 0 ? (
                  <div style={{ color: "var(--text-muted)" }}>No pending buyer recovery threads.</div>
                ) : (
                  (radarData?.recoveryThreads || []).map((t) => (
                    <div key={t.threadId} className="flex items-center justify-between rounded-lg p-2.5 inset-surface">
                      <span>{t.buyerName} — {t.productTitle}</span>
                      <span className="font-mono text-[11px]">Touch {t.currentTouch}/3 ({t.status})</span>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {tab === "creator" && (
        <div className="rounded-xl p-5 card-surface space-y-4 max-w-[700px]">
          <h2 className="text-[15px] font-semibold">Account Creator & Session Warmup</h2>
          <div className="grid sm:grid-cols-[140px_1fr_auto_auto] gap-2.5">
            <select value={idLocale} onChange={(e) => setIdLocale(e.target.value)} className="rounded-lg px-3 py-2 text-[12.5px] inset-surface">
              <option value="usa">United States</option>
              <option value="canada">Canada</option>
              <option value="australia">Australia</option>
              <option value="india">India</option>
            </select>
            <input value={idContact} onChange={(e) => setIdContact(e.target.value)} placeholder="Signup phone or email" className="rounded-lg px-3 py-2 text-[12.5px] inset-surface" />
            <button
              onClick={() => api.previewGeneratedIdentity(idLocale, "random").then(setIdPreview)}
              className="rounded-lg px-3.5 py-2 text-[12px] font-medium inset-surface"
            >
              Generate persona
            </button>
            <button
              disabled={busy}
              onClick={async () => {
                setBusy(true);
                try {
                  const res = await api.createFbAccountCdp({ accountId: accountId || undefined, locale: idLocale, gender: "random", contact: idContact });
                  setIdPreview(res.identity);
                  if (onRefresh) await onRefresh();
                  setNotice({ ok: true, text: "Launched registration window with generated identity." });
                } catch (e) {
                  setNotice({ ok: false, text: String(e) });
                } finally {
                  setBusy(false);
                }
              }}
              style={{ backgroundColor: "var(--accent)" }}
              className="rounded-lg text-white px-4 py-2 text-[12px] font-medium"
            >
              Launch signup
            </button>
          </div>
          {idPreview && (
            <div className="rounded-lg p-4 inset-surface font-mono text-[12.5px] space-y-1">
              <div>Name: {idPreview.fullName} ({idPreview.gender})</div>
              <div>DOB: {idPreview.birthMonth}/{idPreview.birthDay}/{idPreview.birthYear}</div>
              <div>Password: {idPreview.password}</div>
            </div>
          )}
          <div className="pt-2 border-t flex items-center justify-between" style={{ borderColor: "var(--border)" }}>
            <span className="text-[12.5px]" style={{ color: "var(--text-secondary)" }}>
              Run organic browse warmup on the selected account above
            </span>
            <button
              disabled={busy}
              onClick={async () => {
                const id = ensureAccount();
                if (!id) return;
                setBusy(true);
                try {
                  const res = await api.warmupAccountLive(id, 4, false);
                  setNotice({ ok: res.ok, text: `Completed ${res.roundsCompleted} organic warmup steps.` });
                } catch (e) {
                  setNotice({ ok: false, text: String(e) });
                } finally {
                  setBusy(false);
                }
              }}
              className="rounded-lg px-3.5 py-2 text-[12px] font-medium inset-surface"
            >
              Run organic warmup
            </button>
          </div>
        </div>
      )}

      {tab === "video" && (
        <div className="rounded-xl p-5 card-surface space-y-4 max-w-[760px]">
          <div className="flex items-center justify-between">
            <h2 className="text-[15px] font-semibold">Promo Video & Voice Alerts</h2>
            <StatusPill tone={radarData?.ffmpegAvailable ? "success" : "warning"}>
              {radarData?.ffmpegAvailable ? "Video maker ready" : "Needs FFmpeg installed"}
            </StatusPill>
          </div>
          {!radarData?.ffmpegAvailable && (
            <p className="text-[12px] rounded-lg px-3 py-2 inset-surface" style={{ color: "var(--text-secondary)" }}>
              To export slideshow videos, install the free FFmpeg tool on Windows and restart MarketDesk. Voice alerts work right away.
            </p>
          )}
          <div className="grid sm:grid-cols-2 gap-2.5">
            <input value={vidTitle} onChange={(e) => setVidTitle(e.target.value)} placeholder="Video title" className="rounded-lg px-3 py-2 text-[12.5px] inset-surface" />
            <div className="flex gap-1.5">
              <input value={vidImage} onChange={(e) => setVidImage(e.target.value)} placeholder="Cover photo" className="flex-1 rounded-lg px-3 py-2 text-[12px] font-mono inset-surface" />
              <button
                onClick={async () => {
                  const files = await api.pickImageFiles();
                  if (files[0]) setVidImage(files[0]);
                }}
                className="rounded-lg px-3 py-2 text-[12px] btn-secondary"
              >
                Browse
              </button>
            </div>
          </div>
          <div className="flex gap-2">
            <button
              disabled={!radarData?.ffmpegAvailable || !vidImage.trim() || busy}
              onClick={async () => {
                setBusy(true);
                try {
                  const rec = await api.renderVideoSlideshow({ title: vidTitle, niche: "Marketplace", script: "", imagePath: vidImage, durationSeconds: 8 });
                  loadAux();
                  setNotice({ ok: true, text: `Saved video to ${rec.videoPath}` });
                } catch (e) {
                  setNotice({ ok: false, text: String(e) });
                } finally {
                  setBusy(false);
                }
              }}
              className="rounded-lg px-4 py-2 text-[12.5px] btn-primary disabled:opacity-45"
            >
              Create vertical video
            </button>
            <button
              onClick={() => api.speakAlert("MarketDesk run complete.")}
              className="inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-[12px] btn-secondary"
            >
              <Volume2 className="h-3.5 w-3.5" strokeWidth={1.65} /> Test voice alert
            </button>
          </div>
          {videos.length > 0 && (
            <div className="space-y-1.5">
              {videos.map((v) => (
                <div key={v.id} className="rounded-lg p-2.5 inset-surface text-[12px] font-mono">
                  {v.title} ({v.durationSeconds}s) → {v.videoPath}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export function SmsPage() {
  const { sms, setSms } = useAppStore();
  const [busy, setBusy] = useState(false);
  const [autoPoll, setAutoPoll] = useState(false);
  const pollRef = useRef(0);

  useEffect(() => {
    if (!autoPoll || !sms.orderId || sms.otp) return;
    const token = ++pollRef.current;
    const timer = window.setInterval(async () => {
      if (pollRef.current !== token) return;
      try {
        const r = await api.smsCheckCode(sms.orderId, sms.apiKey || undefined);
        if (r.ready && r.code) {
          setSms({ otp: r.code });
          setAutoPoll(false);
          toast.success(`Received SMS code: ${r.code}`);
        }
      } catch {}
    }, 6000);
    return () => window.clearInterval(timer);
  }, [autoPoll, sms.orderId, sms.otp, sms.apiKey, setSms]);

  return (
    <div className="rounded-xl p-6 card-surface space-y-5 max-w-[740px]">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-[16px] font-semibold flex items-center gap-2">
            <PhoneCall className="h-4 w-4" style={{ color: "var(--text-muted)" }} strokeWidth={1.65} /> SMS Verification
          </h2>
          <p className="text-[12.5px]" style={{ color: "var(--text-secondary)" }}>
            Uses your saved SMS API key or an override below. Active order and OTP persist across tab switches.
          </p>
        </div>
        {sms.orderId && (
          <StatusPill tone={sms.otp ? "success" : "warning"}>{sms.otp ? "OTP Received" : "Awaiting SMS"}</StatusPill>
        )}
      </div>

      <div className="grid sm:grid-cols-3 gap-3">
        <input
          type="password"
          value={sms.apiKey}
          onChange={(e) => setSms({ apiKey: e.target.value })}
          placeholder="API key override"
          className="rounded-lg px-3 py-2 text-[12.5px] font-mono inset-surface"
        />
        <input
          value={sms.country}
          onChange={(e) => setSms({ country: e.target.value })}
          placeholder="Country (US, UK)"
          className="rounded-lg px-3 py-2 text-[12.5px] font-mono inset-surface"
        />
        <input
          value={sms.service}
          onChange={(e) => setSms({ service: e.target.value })}
          placeholder="Service (fb)"
          className="rounded-lg px-3 py-2 text-[12.5px] font-mono inset-surface"
        />
      </div>

      <div className="flex flex-wrap gap-2">
        <button
          disabled={busy}
          onClick={async () => {
            setBusy(true);
            try {
              const r = await api.smsGetBalance(sms.apiKey || undefined);
              if (r.ok) toast.success(`SMS Balance: $${r.balance.toFixed(2)}`);
              else toast.error(r.message);
            } catch (e) {
              toast.error(String(e));
            } finally {
              setBusy(false);
            }
          }}
          className="rounded-lg px-4 py-2 text-[12.5px] btn-secondary"
        >
          Check balance
        </button>
        <button
          disabled={busy}
          onClick={async () => {
            setBusy(true);
            try {
              const r = await api.smsOrderNumber(sms.service, sms.country, sms.apiKey || undefined);
              if (r.ok) {
                pollRef.current += 1;
                setSms({ orderId: r.orderId, phone: r.rawPhone, otp: "" });
                setAutoPoll(true);
                toast.success(r.message);
              } else {
                toast.error(r.message);
              }
            } catch (e) {
              toast.error(String(e));
            } finally {
              setBusy(false);
            }
          }}
          className="rounded-lg px-4 py-2 text-[12.5px] btn-primary"
        >
          Order number
        </button>
        {sms.orderId && (
          <>
            <button
              disabled={busy}
              onClick={async () => {
                setBusy(true);
                try {
                  const r = await api.smsCheckCode(sms.orderId, sms.apiKey || undefined);
                  if (r.ready) {
                    setSms({ otp: r.code });
                    setAutoPoll(false);
                    toast.success(`Received code: ${r.code}`);
                  } else {
                    toast.info(r.message);
                  }
                } catch (e) {
                  toast.error(String(e));
                } finally {
                  setBusy(false);
                }
              }}
              className="rounded-lg px-4 py-2 text-[12.5px] btn-secondary"
            >
              Check code
            </button>
            {!sms.otp && (
              <button
                type="button"
                onClick={() => setAutoPoll((v) => !v)}
                className="rounded-lg px-3.5 py-2 text-[12px] btn-secondary"
              >
                {autoPoll ? "Stop auto-check" : "Auto-check every 6s"}
              </button>
            )}
          </>
        )}
      </div>

      {(sms.phone || sms.otp) && (
        <div className="rounded-lg p-4 inset-surface space-y-1.5 font-mono text-[12.5px]">
          {sms.phone && (
            <div className="flex items-center justify-between">
              <span>
                Number: {sms.phone} (Order {sms.orderId})
              </span>
              <button
                onClick={async () => {
                  await navigator.clipboard.writeText(sms.phone);
                  toast.success("Copied phone number.");
                }}
                style={{ color: "var(--accent)" }}
                className="text-[11.5px] hover:underline"
              >
                Copy number
              </button>
            </div>
          )}
          {sms.otp && (
            <div className="text-emerald-600 dark:text-emerald-400 font-semibold text-[15px]">
              OTP: {sms.otp}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
