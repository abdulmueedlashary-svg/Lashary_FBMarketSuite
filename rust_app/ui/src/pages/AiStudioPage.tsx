import { useEffect, useState } from "react";
import { convertFileSrc } from "@tauri-apps/api/core";
import { Camera, FolderOpen, ImagePlus, MessageSquare, PackageCheck, SearchCheck } from "lucide-react";
import { api } from "../ipc";
import type { DuplicateScanReport, ListingQualityScore } from "../types";
import { toast } from "../components/ui/Toaster";
import { StatusPill } from "../components/ui/StatusAndSkeleton";
import { RichMessage } from "../components/ui/RichMessage";

type ListingPkg = Awaited<ReturnType<typeof api.aiGenerateListing>>;
type ModelOption = { id: string; label: string };

export function AiStudioPage({ onRefresh }: { onRefresh?: () => Promise<void> }) {
  const [topic, setTopic] = useState("Solid Oak 6-Person Dining Table");
  const [category, setCategory] = useState("Furniture");
  const [condition, setCondition] = useState("Like New");
  const [price, setPrice] = useState("420");
  const [notes, setNotes] = useState("Clean hardwood finish, includes 4 chairs, smoke-free home.");
  const [modelOverride, setModelOverride] = useState("");
  const [models, setModels] = useState<ModelOption[]>([]);
  const [pkg, setPkg] = useState<ListingPkg | null>(null);
  const [photoFiles, setPhotoFiles] = useState<string[]>([]);

  const [imgPrompt, setImgPrompt] = useState("Mid-century walnut coffee table in a bright modern living room");
  const [imgEngine, setImgEngine] = useState("auto");
  const [generatedImgs, setGeneratedImgs] = useState<string[]>([]);

  const [commentTopic, setCommentTopic] = useState("Living room sectional sofa deal");
  const [commentTone, setCommentTone] = useState("friendly");
  const [comments, setComments] = useState<string[]>([]);

  const [spintax, setSpintax] = useState("{Brand New|Mint Condition|Like New} {Solid Oak|Walnut} Dining Table — {Fast Pickup|Local Delivery}");
  const [spunList, setSpunList] = useState<string[]>([]);
  const [fontInput, setFontInput] = useState("Local Delivery Available Today");
  const [fonts, setFonts] = useState<Record<string, string>>({});
  const [scoreTitle, setScoreTitle] = useState("2022 Honda Civic Touring Sedan");
  const [scorePrice, setScorePrice] = useState("21500");
  const [scoreDesc, setScoreDesc] = useState("Single owner clean title vehicle with full service history and heated leather seats.");
  const [scoreResult, setScoreResult] = useState<ListingQualityScore | null>(null);
  const [scanFolder, setScanFolder] = useState("");
  const [dupReport, setDupReport] = useState<DuplicateScanReport | null>(null);
  const [sourceImg, setSourceImg] = useState("");
  const [watermarkText, setWatermarkText] = useState("");
  const [varResult, setVarResult] = useState("");
  const [aiPrompt, setAiPrompt] = useState("Write 5 Facebook Marketplace titles for a 3-piece sectional sofa in Dallas TX.");
  const [aiOutput, setAiOutput] = useState("");

  const [busy, setBusy] = useState(false);

  useEffect(() => {
    Promise.all([
      api.cliDiscoverModels("opencode").catch(() => []),
      api.aiFetchModels().catch(() => []),
    ]).then(([cliModels, cloudModels]) => {
      const seen = new Set<string>();
      const merged: ModelOption[] = [];
      for (const m of cliModels) {
        if (!seen.has(m.id)) {
          seen.add(m.id);
          merged.push({
            id: m.id,
            label: `${m.displayName || m.id}${m.isFree ? " (Free)" : ""}`,
          });
        }
      }
      for (const m of cloudModels) {
        if (!seen.has(m.id)) {
          seen.add(m.id);
          merged.push({ id: m.id, label: m.displayName || m.id });
        }
      }
      setModels(merged);
    });
  }, []);

  const savePkgAsGroup = async () => {
    if (!pkg) return;
    try {
      const grpName = `AI - ${pkg.title.slice(0, 32)}`;
      await api.saveListingGroup(grpName, {
        listing_type: "item",
        mode: "standard",
        standard: {
          titles: pkg.titles,
          min_price: pkg.suggestedPrice,
          category: pkg.category,
          condition: pkg.condition,
          description: pkg.description,
          tags: pkg.tags,
          locations: pkg.locations,
          images: photoFiles.length > 0 ? photoFiles : generatedImgs,
        },
      });
      await onRefresh?.();
      toast.success(`Saved '${grpName}' to My Listings.`);
    } catch (e) {
      toast.error(String(e));
    }
  };

  return (
    <div className="space-y-4 max-w-[1440px]">
      <div className="grid lg:grid-cols-2 gap-4">
        <div className="rounded-xl p-5 card-surface space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-[14.5px] font-semibold flex items-center gap-1.5">
              <PackageCheck className="h-4 w-4" style={{ color: "var(--text-muted)" }} strokeWidth={1.65} />
              Creative Studio — Listing Builder
            </h2>
            <select
              value={modelOverride}
              onChange={(e) => setModelOverride(e.target.value)}
              className="rounded-lg px-2.5 py-1 text-[11.5px] inset-surface outline-none max-w-[230px]"
            >
              <option value="">Use Free Default AI (OpenCode)</option>
              {models.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.label}
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-2.5">
            <input
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="Product title / topic"
              className="col-span-2 rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
            />
            <input
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              placeholder="Category"
              className="rounded-lg px-3 py-2 text-[12px] inset-surface outline-none"
            />
            <div className="grid grid-cols-2 gap-2">
              <select
                value={condition}
                onChange={(e) => setCondition(e.target.value)}
                className="rounded-lg px-2.5 py-2 text-[12px] inset-surface outline-none"
              >
                <option value="New">New</option>
                <option value="Like New">Like New</option>
                <option value="Good">Good</option>
                <option value="Fair">Fair</option>
              </select>
              <input
                value={price}
                onChange={(e) => setPrice(e.target.value)}
                placeholder="$ Price"
                className="rounded-lg px-2.5 py-2 text-[12px] font-mono inset-surface outline-none"
              />
            </div>
          </div>

          <textarea
            rows={2}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Seller notes or specs..."
            className="w-full rounded-lg px-3 py-2 text-[12px] inset-surface outline-none"
          />

          <div className="flex flex-wrap gap-2">
            <button
              disabled={busy}
              onClick={async () => {
                setBusy(true);
                try {
                  const res = await api.aiGenerateListing({
                    topic,
                    category,
                    condition,
                    price,
                    notes,
                    titleCount: 6,
                    modelOverride: modelOverride || undefined,
                  });
                  setPkg(res);
                  toast.success(`Generated package with ${res.usedModel} in ${res.latencyMs} ms.`);
                } catch (e) {
                  toast.error(String(e));
                } finally {
                  setBusy(false);
                }
              }}
              className="rounded-lg px-4 py-2 text-[12px] btn-primary"
            >
              Generate Listing Package
            </button>

            <button
              type="button"
              onClick={async () => {
                const picked = await api.pickImageFiles();
                if (picked.length > 0) setPhotoFiles(picked);
              }}
              className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-[12px] btn-secondary"
            >
              <FolderOpen className="h-3.5 w-3.5" strokeWidth={1.65} /> Pick Photos ({photoFiles.length})
            </button>

            <button
              disabled={busy || photoFiles.length === 0}
              onClick={async () => {
                setBusy(true);
                try {
                  const res = await api.aiPhotosToListing({
                    imagePaths: photoFiles,
                    hintCategory: category,
                    notes,
                    modelOverride: modelOverride || undefined,
                  });
                  setPkg(res);
                  toast.success(`Vision inspected ${photoFiles.length} photo(s) via ${res.usedModel} (${res.latencyMs} ms).`);
                } catch (e) {
                  toast.error(String(e));
                } finally {
                  setBusy(false);
                }
              }}
              className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-[12px] btn-secondary"
            >
              <Camera className="h-3.5 w-3.5" strokeWidth={1.65} /> Analyze Photos with AI
            </button>
          </div>

          {pkg && (
            <div className="rounded-lg p-3.5 inset-surface space-y-2 text-[12px]">
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold truncate">
                  {pkg.title} — ${pkg.suggestedPrice}
                </span>
                <button
                  onClick={savePkgAsGroup}
                  style={{ color: "var(--accent)" }}
                  className="text-[11.5px] font-medium hover:underline shrink-0"
                >
                  Save to Listings
                </button>
              </div>
              <div className="flex flex-wrap gap-1.5">
                <StatusPill tone="accent">{pkg.usedModel}</StatusPill>
                <StatusPill tone="neutral">{pkg.titles.length} titles</StatusPill>
                <StatusPill tone="neutral">{pkg.tags.length} tags</StatusPill>
              </div>
              <div className="max-h-[110px] overflow-y-auto whitespace-pre-wrap" style={{ color: "var(--text-secondary)" }}>
                {pkg.description}
              </div>
              <div className="text-[11px] font-mono truncate" style={{ color: "var(--text-muted)" }}>
                Tags: {pkg.tags.join(", ")}
              </div>
            </div>
          )}
        </div>

        <div className="rounded-xl p-5 card-surface space-y-4">
          <div className="space-y-2.5">
            <h2 className="text-[14.5px] font-semibold flex items-center gap-1.5">
              <ImagePlus className="h-4 w-4" style={{ color: "var(--text-muted)" }} strokeWidth={1.65} />
              AI Product Image Generator
            </h2>
            <div className="flex gap-2">
              <input
                value={imgPrompt}
                onChange={(e) => setImgPrompt(e.target.value)}
                placeholder="Product photography prompt..."
                className="flex-1 rounded-lg px-3 py-2 text-[12px] inset-surface outline-none"
              />
              <select
                value={imgEngine}
                onChange={(e) => setImgEngine(e.target.value)}
                className="rounded-lg px-2.5 py-2 text-[12px] inset-surface outline-none"
              >
                <option value="auto">Auto (Imagen / Flux)</option>
                <option value="nanobanana">NanoBanana Flux (Free)</option>
                <option value="imagen">Google Imagen 3</option>
                <option value="dalle">OpenAI DALL-E 3</option>
              </select>
              <button
                disabled={busy}
                onClick={async () => {
                  setBusy(true);
                  try {
                    const out = await api.aiGenerateImages(imgPrompt, imgEngine, 1);
                    setGeneratedImgs(out);
                    toast.success(`Saved ${out.length} generated photo(s).`);
                  } catch (e) {
                    toast.error(String(e));
                  } finally {
                    setBusy(false);
                  }
                }}
                className="rounded-lg px-3.5 py-2 text-[12px] btn-primary shrink-0"
              >
                Generate Image
              </button>
            </div>
            {generatedImgs.length > 0 && (
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-1">
                {generatedImgs.map((p) => (
                  <div key={p} className="rounded-lg overflow-hidden inset-surface" title={p}>
                    <img src={convertFileSrc(p)} alt="AI Generated Product" className="h-24 w-full object-cover" />
                    <div className="px-2 py-1 text-[10px] font-mono truncate">{p.split(/[\\/]/).pop()}</div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="space-y-2.5 pt-3 border-t" style={{ borderColor: "var(--border)" }}>
            <h2 className="text-[14.5px] font-semibold flex items-center gap-1.5">
              <MessageSquare className="h-4 w-4" style={{ color: "var(--text-muted)" }} strokeWidth={1.65} />
              AI Engagement Comments
            </h2>
            <div className="flex gap-2">
              <input
                value={commentTopic}
                onChange={(e) => setCommentTopic(e.target.value)}
                className="flex-1 rounded-lg px-3 py-2 text-[12px] inset-surface outline-none"
              />
              <select
                value={commentTone}
                onChange={(e) => setCommentTone(e.target.value)}
                className="rounded-lg px-2.5 py-2 text-[12px] inset-surface outline-none"
              >
                <option value="friendly">Friendly</option>
                <option value="inquisitive">Buyer Question</option>
                <option value="urgent">Urgent Deal</option>
              </select>
              <button
                disabled={busy}
                onClick={async () => {
                  setBusy(true);
                  try {
                    const res = await api.aiGenerateComments(commentTopic, commentTone, 6);
                    setComments(res.comments);
                    toast.success(`Drafted ${res.comments.length} engagement comments.`);
                  } catch (e) {
                    toast.error(String(e));
                  } finally {
                    setBusy(false);
                  }
                }}
                className="rounded-lg px-3 py-2 text-[12px] btn-secondary shrink-0"
              >
                Draft Comments
              </button>
            </div>
            {comments.length > 0 && (
              <div className="space-y-1 max-h-[125px] overflow-y-auto">
                {comments.map((c, i) => (
                  <div key={i} className="rounded-md px-2.5 py-1 text-[11.5px] inset-surface">
                    {c}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="rounded-xl p-5 card-surface space-y-3">
          <h2 className="text-[14.5px] font-semibold">Title & Text Mixer</h2>
          <p className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
            Put word choices inside {"{Option A|Option B}"} to create fresh listing titles automatically.
          </p>
          <textarea
            rows={3}
            value={spintax}
            onChange={(e) => setSpintax(e.target.value)}
            className="w-full rounded-lg px-3 py-2 text-[12.5px] font-mono inset-surface outline-none"
          />
          <button
            onClick={() => api.spinSpintax(spintax, 6).then(setSpunList).catch((e) => toast.error(String(e)))}
            className="rounded-lg px-4 py-2 text-[12px] btn-primary"
          >
            Generate 6 variations
          </button>
          {spunList.length > 0 && (
            <div className="space-y-1.5 max-h-[160px] overflow-y-auto">
              {spunList.map((line, i) => (
                <div key={i} className="rounded-lg px-3 py-1.5 text-[12px] inset-surface">
                  {line}
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-xl p-5 card-surface space-y-3">
          <h2 className="text-[14.5px] font-semibold">Styled Text</h2>
          <input
            value={fontInput}
            onChange={(e) => setFontInput(e.target.value)}
            className="w-full rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
          />
          <button
            onClick={() => api.fancyFonts(fontInput).then(setFonts).catch((e) => toast.error(String(e)))}
            className="rounded-lg px-4 py-2 text-[12px] btn-secondary"
          >
            Convert styles
          </button>
          <div className="space-y-1.5">
            {Object.entries(fonts).map(([style, txt]) => (
              <div key={style} className="flex items-center justify-between rounded-lg px-3 py-2 text-[12.5px] inset-surface">
                <span className="truncate">{txt}</span>
                <button
                  onClick={async () => {
                    await navigator.clipboard.writeText(txt);
                    toast.success(`Copied ${style} text.`);
                  }}
                  style={{ color: "var(--accent)" }}
                  className="text-[11.5px] font-medium ml-2 shrink-0 hover:underline"
                >
                  Copy ({style})
                </button>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl p-5 card-surface space-y-3">
          <h2 className="text-[14.5px] font-semibold">Listing Policy Check</h2>
          <div className="grid grid-cols-[1fr_110px] gap-2">
            <input
              value={scoreTitle}
              onChange={(e) => setScoreTitle(e.target.value)}
              className="rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
              placeholder="Title"
            />
            <input
              value={scorePrice}
              onChange={(e) => setScorePrice(e.target.value)}
              className="rounded-lg px-3 py-2 text-[12.5px] font-mono inset-surface outline-none"
              placeholder="Price"
            />
          </div>
          <textarea
            rows={2}
            value={scoreDesc}
            onChange={(e) => setScoreDesc(e.target.value)}
            className="w-full rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
          />
          <button
            onClick={() =>
              api.scoreListing(scoreTitle, scoreDesc, scorePrice).then(setScoreResult).catch((e) => toast.error(String(e)))
            }
            className="rounded-lg px-4 py-2 text-[12px] btn-secondary"
          >
            Score listing
          </button>
          {scoreResult && (
            <div className="rounded-lg p-3 inset-surface space-y-1.5 text-[12px]">
              <div className="flex items-center justify-between font-semibold">
                <span>
                  Score: <span style={{ color: "var(--accent)" }} className="font-mono tabular-nums">{scoreResult.score}/100</span>
                </span>
                <StatusPill tone={scoreResult.score >= 75 ? "success" : scoreResult.score >= 50 ? "warning" : "danger"}>
                  Grade {scoreResult.grade}
                </StatusPill>
              </div>
              {scoreResult.warnings.map((w, i) => (
                <div key={i} className="text-amber-500">
                  • {w}
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-xl p-5 card-surface space-y-3">
          <h2 className="text-[14.5px] font-semibold">Duplicate Photo Finder & Fresh Copies</h2>
          <div className="flex gap-2">
            <input
              value={scanFolder}
              onChange={(e) => setScanFolder(e.target.value)}
              placeholder="Choose a photo folder to check for duplicate pictures"
              className="flex-1 rounded-lg px-3 py-2 text-[12px] font-mono inset-surface outline-none"
            />
            <button
              onClick={() => api.browseImageFolder().then((f) => f && setScanFolder(f))}
              className="rounded-lg px-2.5 py-2 text-[12px] btn-secondary"
              title="Browse folder"
            >
              <FolderOpen className="h-3.5 w-3.5" strokeWidth={1.65} />
            </button>
            <button
              onClick={() => api.scanDuplicateImages(scanFolder).then(setDupReport).catch((e) => toast.error(String(e)))}
              className="inline-flex items-center gap-1 rounded-lg px-3 py-2 text-[12px] btn-secondary"
            >
              <SearchCheck className="h-3.5 w-3.5" strokeWidth={1.65} /> Scan
            </button>
          </div>
          {dupReport && (
            <div className="text-[12px] rounded-lg p-2.5 inset-surface font-mono tabular-nums">
              {dupReport.scannedFiles} scanned • {dupReport.duplicateCount} duplicates
            </div>
          )}
          <div className="flex flex-wrap gap-2">
            <input
              value={sourceImg}
              onChange={(e) => setSourceImg(e.target.value)}
              placeholder="Source image path"
              className="flex-1 min-w-[160px] rounded-lg px-3 py-2 text-[12px] font-mono inset-surface outline-none"
            />
            <input
              value={watermarkText}
              onChange={(e) => setWatermarkText(e.target.value)}
              placeholder="Watermark badge (optional)"
              className="w-[175px] rounded-lg px-3 py-2 text-[12px] inset-surface outline-none"
            />
            <button
              onClick={() => api.pickImageFiles().then((f) => f[0] && setSourceImg(f[0]))}
              className="rounded-lg px-2.5 py-2 text-[12px] btn-secondary"
              title="Browse image"
            >
              <FolderOpen className="h-3.5 w-3.5" strokeWidth={1.65} />
            </button>
            <button
              onClick={() =>
                api
                  .generateImageVariations(sourceImg, 10, undefined, watermarkText)
                  .then((r) => {
                    setVarResult(`Created ${r.count} fresh photo copies in ${r.outputDir}`);
                    toast.success(`Created ${r.count} fresh photo copies.`);
                  })
                  .catch((e) => toast.error(String(e)))
              }
              className="rounded-lg px-3 py-2 text-[12px] btn-primary shrink-0"
            >
              10 fresh copies
            </button>
          </div>
          {varResult && <div className="text-[12px] text-emerald-600 dark:text-emerald-400 font-medium">{varResult}</div>}
        </div>
      </div>

      <div className="rounded-xl p-5 card-surface space-y-3">
        <h2 className="text-[14.5px] font-semibold">Quick AI Copy Writer</h2>
        <div className="flex gap-2">
          <input
            value={aiPrompt}
            onChange={(e) => setAiPrompt(e.target.value)}
            className="flex-1 rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
          />
          <button
            disabled={busy}
            onClick={async () => {
              setBusy(true);
              try {
                const out = await api.generateAiContent(aiPrompt);
                setAiOutput(out);
              } catch (e) {
                toast.error(String(e));
              } finally {
                setBusy(false);
              }
            }}
            className="rounded-lg px-4 py-2 text-[12px] btn-primary"
          >
            {busy ? "Writing..." : "Write"}
          </button>
        </div>
        {aiOutput && (
          <div className="rounded-lg p-3.5 inset-surface text-[13px]">
            <RichMessage content={aiOutput} />
          </div>
        )}
      </div>
    </div>
  );
}
