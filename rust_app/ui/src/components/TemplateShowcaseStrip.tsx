import { useEffect, useState } from "react";
import { Film, Box, Grid, Image as ImageIcon, ArrowUpRight, Sparkles } from "lucide-react";
import { api, type ShowcaseTemplateCard } from "../ipc";

interface TemplateShowcaseStripProps {
  templates?: ShowcaseTemplateCard[];
  maxItems?: number;
  compact?: boolean;
  onSelectTemplate: (tpl: ShowcaseTemplateCard) => void;
  onFillFromListing?: (tpl: ShowcaseTemplateCard) => void;
}

const FALLBACK_TEMPLATES: ShowcaseTemplateCard[] = [
  {
    id: "cartoon_story",
    name: "Cartoon Character Story",
    category: "Cartoon",
    aspectRatio: "9:16",
    engine: "cartoon_story",
    outputKind: "video",
    tagline: "Expressive vector characters with blinking eyes & speech bubbles.",
    accentHex: "#E67E45",
    sampleHeadline: "Morning at Whisker's Cafe",
    samplePrice: "Episode 1 • Animated Short",
    sampleBadge: "CARTOON",
  },
  {
    id: "motion_explainer",
    name: "Kinetic Motion Explainer",
    category: "Motion",
    aspectRatio: "16:9",
    engine: "motion_explainer",
    outputKind: "video",
    tagline: "Editorial motion graphics with diagrams & clean pacing.",
    accentHex: "#10B981",
    sampleHeadline: "How Smart Workflows Scale",
    samplePrice: "3-Step Visual Guide",
    sampleBadge: "EXPLAINER",
  },
  {
    id: "anime_comic",
    name: "Anime & Comic Panels",
    category: "Anime",
    aspectRatio: "9:16",
    engine: "anime_comic",
    outputKind: "video",
    tagline: "Bold ink panels, halftone paper texture & camera snaps.",
    accentHex: "#D97706",
    sampleHeadline: "Midnight Rooftop Dash",
    samplePrice: "Chapter 01 • Comic Motion",
    sampleBadge: "COMIC",
  },
  {
    id: "studio_3d_turntable",
    name: "3D Studio Showcase",
    category: "3D Studio",
    aspectRatio: "1:1",
    engine: "sculta_3d",
    outputKind: "video",
    tagline: "Rotating studio geometry with natural 3-point lighting.",
    accentHex: "#10B981",
    sampleHeadline: "Sculpted Titanium Showcase",
    samplePrice: "360° Studio Orbit",
    sampleBadge: "3D STUDIO",
  },
];

function EngineIcon({ engine }: { engine: string }) {
  if (engine === "sculta_3d") return <Box size={13} />;
  if (engine === "pixelcore") return <Grid size={13} />;
  if (engine === "editorial_poster") return <ImageIcon size={13} />;
  return <Film size={13} />;
}

/**
 * Curated live-hover mini Showcase Templates gallery (0% idle GPU — only animates on hover).
 */
export function TemplateShowcaseStrip({
  templates,
  maxItems = 10,
  compact = false,
  onSelectTemplate,
  onFillFromListing,
}: TemplateShowcaseStripProps) {
  const [items, setItems] = useState<ShowcaseTemplateCard[]>(templates || FALLBACK_TEMPLATES);
  const [hoveredId, setHoveredId] = useState<string | null>(null);

  useEffect(() => {
    if (templates && templates.length > 0) {
      setItems(templates);
      return;
    }
    api
      .studioTemplates()
      .then((res) => {
        if (res && res.length > 0) setItems(res);
      })
      .catch(() => {});
  }, [templates]);

  const shown = items.slice(0, maxItems);

  return (
    <div
      className={`grid gap-3 ${
        compact
          ? "grid-cols-2 lg:grid-cols-4"
          : "grid-cols-1 sm:grid-cols-2 lg:grid-cols-4"
      }`}
    >
      {shown.map((tpl) => {
        const isHover = hoveredId === tpl.id;
        return (
          <div
            key={tpl.id}
            onMouseEnter={() => setHoveredId(tpl.id)}
            onMouseLeave={() => setHoveredId(null)}
            className="group relative flex flex-col overflow-hidden rounded-xl card-surface hover:border-[var(--border-strong)]"
            style={{
              transform: isHover ? "translateY(-2px)" : "translateY(0)",
            }}
          >
            {/* Clean Matte Architectural Mini-Preview Stage (zero neon radial blobs!) */}
            <button
              type="button"
              onClick={() => onSelectTemplate(tpl)}
              className="relative h-28 w-full overflow-hidden bg-[#14171d] text-left p-3 flex flex-col justify-between border-b border-[var(--border)]"
            >
              <div className="relative flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1 rounded-md px-2 py-0.5 font-mono text-[10px] font-medium text-white/90 bg-white/10 border border-white/15">
                  <EngineIcon engine={tpl.engine} />
                  <span>{tpl.aspectRatio}</span>
                </span>
                <span className="font-mono text-[9.5px] text-white/55">{tpl.sampleBadge}</span>
              </div>

              <div className="relative">
                <div
                  className="font-display text-[13px] font-semibold leading-snug text-white transition-transform duration-200 line-clamp-2"
                  style={{
                    transform: isHover ? "translate3d(2px, -1px, 0)" : "translate3d(0, 0, 0)",
                  }}
                >
                  {tpl.sampleHeadline}
                </div>
                <div className="mt-0.5 text-[10.5px] text-white/60 truncate">{tpl.samplePrice}</div>
              </div>

              {/* Quiet top-hairline accent indicator on hover */}
              <div
                className="absolute bottom-0 left-0 h-[2px] transition-[width] duration-250"
                style={{
                  width: isHover ? "100%" : "0%",
                  backgroundColor: "var(--accent)",
                }}
              />
            </button>

            <div className="flex flex-1 flex-col justify-between p-3 gap-2">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <span className="text-[12.5px] font-semibold leading-snug">{tpl.name}</span>
                  <span className="text-[10.5px] shrink-0 pt-0.5" style={{ color: "var(--text-muted)" }}>
                    {tpl.category}
                  </span>
                </div>
                {!compact && (
                  <p className="mt-1 text-[11.5px] leading-snug line-clamp-2" style={{ color: "var(--text-secondary)" }}>
                    {tpl.tagline}
                  </p>
                )}
              </div>

              <div className="flex items-center gap-1.5 pt-1">
                <button
                  type="button"
                  onClick={() => onSelectTemplate(tpl)}
                  className="flex-1 inline-flex items-center justify-center gap-1 rounded-lg px-2.5 py-1.5 text-[11.5px] btn-secondary"
                >
                  <span>Use Template</span>
                  <ArrowUpRight size={12} />
                </button>
                {onFillFromListing && (
                  <button
                    type="button"
                    onClick={() => onFillFromListing(tpl)}
                    className="inline-flex items-center justify-center rounded-lg px-2 py-1.5 text-[11.5px] btn-secondary"
                    title="Fill automatically from your latest listing"
                  >
                    <Sparkles size={12} style={{ color: "var(--accent)" }} />
                  </button>
                )}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
