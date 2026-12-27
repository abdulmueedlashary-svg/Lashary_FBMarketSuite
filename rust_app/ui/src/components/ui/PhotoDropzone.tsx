import { useEffect, useState } from "react";
import { convertFileSrc } from "@tauri-apps/api/core";
import { getCurrentWebview } from "@tauri-apps/api/webview";
import { FolderPlus, ImagePlus, Shuffle, Star, Trash2, UploadCloud } from "lucide-react";
import { api } from "../../ipc";

const IMAGE_EXT_RE = /\.(jpe?g|png|webp|bmp)$/i;

export function PhotoDropzone({
  paths,
  maxFiles = 20,
  onChange,
  onNotify,
}: {
  paths: string[];
  maxFiles?: number;
  onChange: (nextPaths: string[]) => void;
  onNotify?: (msg: string) => void;
}) {
  const [dragging, setDragging] = useState(false);

  useEffect(() => {
    let mounted = true;
    let unlisten: (() => void) | undefined;
    getCurrentWebview()
      .onDragDropEvent((event) => {
        if (!mounted) return;
        const p = event.payload;
        if (p.type === "enter" || p.type === "over") {
          setDragging(true);
        } else if (p.type === "leave") {
          setDragging(false);
        } else if (p.type === "drop") {
          setDragging(false);
          const valid = (p.paths || []).filter((f) => IMAGE_EXT_RE.test(f));
          if (valid.length > 0) {
            const merged = Array.from(new Set([...paths, ...valid])).slice(0, maxFiles);
            onChange(merged);
            onNotify?.(`Added ${valid.length} photo(s) via drag & drop.`);
          }
        }
      })
      .then((fn) => {
        unlisten = fn;
      })
      .catch(() => {});
    return () => {
      mounted = false;
      if (unlisten) unlisten();
    };
  }, [paths, maxFiles, onChange, onNotify]);

  const handlePick = async () => {
    try {
      const picked = await api.pickImageFiles();
      if (picked.length > 0) {
        const merged = Array.from(new Set([...paths, ...picked])).slice(0, maxFiles);
        onChange(merged);
        onNotify?.(`Added ${picked.length} photo(s).`);
      }
    } catch (e) {
      onNotify?.(String(e));
    }
  };

  const handlePickFolder = async (e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      const scanned = await api.scanFolderImages();
      if (scanned.length > 0) {
        const merged = Array.from(new Set([...paths, ...scanned])).slice(0, maxFiles);
        onChange(merged);
        onNotify?.(`Added ${scanned.length} naturally-sorted photo(s) from folder.`);
      }
    } catch (err) {
      onNotify?.(String(err));
    }
  };

  const handleShuffle = () => {
    if (paths.length < 2) return;
    const copy = [...paths];
    for (let i = copy.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    onChange(copy);
    onNotify?.("Shuffled photo order.");
  };

  const handleSetCover = (idx: number) => {
    if (idx <= 0 || idx >= paths.length) return;
    const picked = paths[idx];
    const next = [picked, ...paths.filter((_, i) => i !== idx)];
    onChange(next);
    onNotify?.("Updated cover photo.");
  };

  return (
    <div className="space-y-2.5">
      <div
        role="button"
        tabIndex={0}
        onClick={handlePick}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            handlePick();
          }
        }}
        style={
          dragging
            ? { borderColor: "var(--accent)", backgroundColor: "var(--accent-soft)" }
            : undefined
        }
        className="rounded-xl p-4 inset-surface border-dashed cursor-pointer flex flex-wrap items-center justify-between gap-3 transition-colors"
      >
        <div className="flex items-center gap-3">
          <div
            className="h-9 w-9 rounded-lg flex items-center justify-center shrink-0"
            style={{ backgroundColor: "var(--accent-soft)", color: "var(--accent)" }}
          >
            {dragging ? (
              <UploadCloud className="h-4 w-4" strokeWidth={1.75} />
            ) : (
              <ImagePlus className="h-4 w-4" strokeWidth={1.75} />
            )}
          </div>
          <div>
            <div className="text-[12.5px] font-medium">
              {dragging ? "Drop images to attach" : "Drop photos here or click to browse"}
            </div>
            <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>
              JPG, PNG, WEBP • up to {maxFiles} photos ({paths.length} attached)
            </div>
          </div>
        </div>
        <div className="flex items-center gap-1.5 shrink-0">
          <button
            type="button"
            onClick={handlePickFolder}
            className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-[11.5px] btn-secondary"
            title="Import all photos from a folder in natural order"
          >
            <FolderPlus className="h-3.5 w-3.5" /> Add Folder
          </button>
          <span className="rounded-lg px-3 py-1.5 text-[11.5px] btn-secondary">Browse</span>
        </div>
      </div>

      {paths.length > 0 && (
        <div className="space-y-2">
          <div className="flex items-center justify-between text-[11px]" style={{ color: "var(--text-muted)" }}>
            <span>First photo is your Cover Image. Hover any photo to set as cover or remove.</span>
            <div className="flex items-center gap-2">
              {paths.length > 1 && (
                <button
                  type="button"
                  onClick={handleShuffle}
                  className="inline-flex items-center gap-1 hover:underline"
                  style={{ color: "var(--text-secondary)" }}
                >
                  <Shuffle className="h-3 w-3" /> Shuffle
                </button>
              )}
              <button
                type="button"
                onClick={() => {
                  onChange([]);
                  onNotify?.("Cleared photo pool.");
                }}
                className="inline-flex items-center gap-1 text-red-500 hover:underline"
              >
                <Trash2 className="h-3 w-3" /> Clear Pool
              </button>
            </div>
          </div>
          <div className="grid grid-cols-4 sm:grid-cols-6 md:grid-cols-8 gap-2">
            {paths.map((p, idx) => {
              const thumbSrc = /^https?:\/\//i.test(p) ? p : convertFileSrc(p);
              return (
                <div
                  key={`${p}-${idx}`}
                  className="group relative aspect-square rounded-lg overflow-hidden inset-surface"
                  style={idx === 0 ? { outline: "2px solid var(--accent)" } : undefined}
                  title={p}
                >
                  <img
                    src={thumbSrc}
                    alt={`Listing media ${idx + 1}`}
                    loading="lazy"
                    className="h-full w-full object-cover"
                  />
                  {idx === 0 && (
                    <span className="absolute bottom-1 left-1 rounded px-1.5 py-0.5 text-[9.5px] font-semibold bg-black/75 text-white">
                      Cover
                    </span>
                  )}
                  {idx > 0 && (
                    <button
                      type="button"
                      onClick={() => handleSetCover(idx)}
                      title="Set as Cover"
                      aria-label={`Set image ${idx + 1} as cover`}
                      className="opacity-0 group-hover:opacity-100 transition-opacity absolute top-1 left-1 rounded-md bg-black/75 text-amber-300 p-1"
                    >
                      <Star className="h-3 w-3" strokeWidth={2} />
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => onChange(paths.filter((_, i) => i !== idx))}
                    aria-label={`Remove image ${idx + 1}`}
                    className="opacity-0 group-hover:opacity-100 transition-opacity absolute top-1 right-1 rounded-md bg-black/75 text-white p-1"
                  >
                    <Trash2 className="h-3 w-3" strokeWidth={1.75} />
                  </button>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
