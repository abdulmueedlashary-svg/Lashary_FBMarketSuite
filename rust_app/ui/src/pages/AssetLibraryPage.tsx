import { useEffect, useMemo, useState } from "react";
import { convertFileSrc } from "@tauri-apps/api/core";
import {
  Box,
  Download,
  FileText,
  Film,
  FolderOpen,
  Globe,
  Grid,
  Image as ImageIcon,
  List,
  Music,
  Plus,
  RefreshCw,
  Search,
  Star,
  Trash2,
} from "lucide-react";
import {
  api,
  type AssetLibraryRecord,
  type DownloadRecord,
  type PolyHavenAssetSummary,
} from "../ipc";
import { atelierSound } from "../lib/soundEngine";
import { toast } from "../components/ui/Toaster";

export function AssetLibraryPage() {
  const [tab, setTab] = useState<"local" | "polyhaven" | "downloads">("local");
  const [viewMode, setViewMode] = useState<"grid" | "list">("grid");
  const [assets, setAssets] = useState<AssetLibraryRecord[]>([]);
  const [downloads, setDownloads] = useState<DownloadRecord[]>([]);
  const [polyResults, setPolyResults] = useState<PolyHavenAssetSummary[]>([]);
  const [query, setQuery] = useState("");
  const [typeFilter, setTypeFilter] = useState("all");
  const [polyQuery, setPolyQuery] = useState("wood");
  const [polyType, setPolyType] = useState("all");
  const [polyBusy, setPolyBusy] = useState(false);

  const loadLocal = async () => {
    try {
      const [aList, dList] = await Promise.all([
        api.atelierAssetsList(),
        api.atelierDownloadsList(),
      ]);
      setAssets(aList);
      setDownloads(dList);
    } catch {}
  };

  useEffect(() => {
    loadLocal();
  }, []);

  const handleSearchPolyHaven = async () => {
    setPolyBusy(true);
    try {
      const res = await api.atelierPolyhavenSearch(polyQuery, polyType, 24);
      setPolyResults(res);
      if (res.length === 0) toast.info("No matching CC0 assets found on Poly Haven.");
    } catch (e) {
      toast.error(String(e));
    } finally {
      setPolyBusy(false);
    }
  };

  const handleImportLocalAsset = async () => {
    try {
      const picked = await api.mediaPickAnyFile();
      if (!picked) return;
      const name = picked.split(/[\\/]/).pop() || "Imported Asset";
      const ext = name.split(".").pop()?.toLowerCase() || "";
      const assetType = ["mp4", "webm", "mov"].includes(ext)
        ? "video"
        : ["png", "jpg", "jpeg", "webp"].includes(ext)
        ? "image"
        : ["wav", "mp3", "ogg", "flac"].includes(ext)
        ? "audio"
        : ["blend", "glb", "gltf", "fbx", "obj"].includes(ext)
        ? "model_3d"
        : "document";
      await api.atelierAssetUpsert({
        id: "",
        name,
        assetType,
        filePath: picked,
        thumbnailPath: assetType === "image" ? picked : "",
        sha256: "",
        sizeBytes: 0,
        folder: "Imported",
        tags: [ext || "file"],
        favorite: false,
        sourceProvider: "local",
        author: "User Imported",
        license: "User Owned",
        commercialAllowed: true,
        attribution: "",
        usedByProjects: [],
        createdAt: "",
      });
      atelierSound.play("import_done");
      toast.success(`Added ${name} to Universal Library.`);
      loadLocal();
    } catch (e) {
      toast.error(String(e));
    }
  };

  const handleDeleteAsset = async (asset: AssetLibraryRecord) => {
    try {
      await api.atelierAssetDelete(asset.id, false);
      atelierSound.play("click");
      toast.success(`Removed ${asset.name} from Library.`);
      loadLocal();
    } catch (err) {
      const msg = String(err);
      if (msg.includes("referenced by")) {
        if (window.confirm(`${msg}\n\nForce remove anyway?`)) {
          await api.atelierAssetDelete(asset.id, true).catch(() => {});
          loadLocal();
        }
      } else {
        toast.error(msg);
      }
    }
  };

  const handleToggleFavorite = async (asset: AssetLibraryRecord) => {
    try {
      await api.atelierAssetUpsert({ ...asset, favorite: !asset.favorite });
      atelierSound.play("click");
      loadLocal();
    } catch (e) {
      toast.error(String(e));
    }
  };

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return assets.filter((a) => {
      if (typeFilter !== "all" && a.assetType !== typeFilter) return false;
      if (q && !`${a.name} ${a.folder} ${a.license} ${a.tags.join(" ")}`.toLowerCase().includes(q)) return false;
      return true;
    });
  }, [assets, query, typeFilter]);

  const iconForType = (t: string) => {
    if (t === "video") return <Film className="h-4 w-4" />;
    if (t === "image") return <ImageIcon className="h-4 w-4" />;
    if (t === "audio") return <Music className="h-4 w-4" />;
    if (t === "model_3d" || t === "hdri" || t === "material") return <Box className="h-4 w-4" />;
    return <FileText className="h-4 w-4" />;
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-[22px] font-semibold tracking-tight" style={{ color: "var(--text)" }}>
            Universal Project &amp; Asset Library
          </h1>
          <p className="text-[13px] mt-0.5" style={{ color: "var(--text-secondary)" }}>
            Verified provenance, license tracking, usage-reference protection, CC0 Poly Haven discovery, and SHA-256 Download Manager.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleImportLocalAsset}
            className="inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-[12.5px] font-semibold"
            style={{ backgroundColor: "var(--accent)", color: "#ffffff" }}
          >
            <Plus className="h-3.5 w-3.5" />
            <span>Import Asset</span>
          </button>
          <button
            type="button"
            onClick={loadLocal}
            className="inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-[12.5px] border"
            style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)", color: "var(--text)" }}
          >
            <RefreshCw className="h-3.5 w-3.5" />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {/* Sub-navigation tabs */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-1.5 rounded-xl p-1 border" style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}>
          {(
            [
              { id: "local", label: `My Assets (${assets.length})` },
              { id: "polyhaven", label: "Poly Haven CC0 Catalog" },
              { id: "downloads", label: `Downloads (${downloads.length})` },
            ] as const
          ).map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setTab(t.id)}
              className="rounded-lg px-3 py-1.5 text-[12.5px] font-medium"
              style={{
                backgroundColor: tab === t.id ? "var(--accent)" : "transparent",
                color: tab === t.id ? "#ffffff" : "var(--text-secondary)",
              }}
            >
              {t.label}
            </button>
          ))}
        </div>

        {tab === "local" && (
          <div className="flex items-center gap-2">
            <div className="relative">
              <Search className="h-3.5 w-3.5 absolute left-2.5 top-1/2 -translate-y-1/2" style={{ color: "var(--text-muted)" }} />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search assets, tags, license..."
                className="rounded-lg pl-8 pr-3 py-1.5 text-[12.5px] border w-56"
                style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)", color: "var(--text)" }}
              />
            </div>
            <select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              className="rounded-lg px-2.5 py-1.5 text-[12.5px] border"
              style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)", color: "var(--text)" }}
            >
              <option value="all">All Types</option>
              <option value="video">Video</option>
              <option value="image">Image</option>
              <option value="audio">Audio</option>
              <option value="model_3d">3D Model</option>
              <option value="material">Material</option>
            </select>
            <button
              type="button"
              onClick={() => setViewMode(viewMode === "grid" ? "list" : "grid")}
              className="rounded-lg p-2 border"
              style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)", color: "var(--text)" }}
              aria-label="Toggle grid or list view"
            >
              {viewMode === "grid" ? <List className="h-4 w-4" /> : <Grid className="h-4 w-4" />}
            </button>
          </div>
        )}
      </div>

      {tab === "local" && (
        filtered.length === 0 ? (
          <div
            className="rounded-2xl border p-12 text-center space-y-1.5"
            style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
          >
            <Box className="h-7 w-7 mx-auto opacity-35" style={{ color: "var(--text-muted)" }} />
            <div className="text-[14px] font-medium" style={{ color: "var(--text)" }}>
              No assets registered yet
            </div>
            <p className="text-[12.5px]" style={{ color: "var(--text-muted)" }}>
              Completed Cinema productions, Video Editor exports, and imported files appear here with full provenance.
            </p>
          </div>
        ) : (
          <div className={viewMode === "grid" ? "grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4" : "space-y-2"}>
            {filtered.map((a) => (
              <div
                key={a.id}
                className="rounded-2xl border overflow-hidden flex flex-col"
                style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
              >
                {viewMode === "grid" && (
                  <div
                    className="h-36 flex items-center justify-center overflow-hidden border-b"
                    style={{ backgroundColor: "var(--inset)", borderColor: "var(--border)" }}
                  >
                    {a.thumbnailPath ? (
                      <img src={convertFileSrc(a.thumbnailPath)} alt={a.name} className="w-full h-full object-cover" />
                    ) : (
                      <div style={{ color: "var(--text-muted)" }}>{iconForType(a.assetType)}</div>
                    )}
                  </div>
                )}
                <div className="p-3.5 space-y-2 flex-1 flex flex-col justify-between">
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <div className="text-[13px] font-semibold truncate" style={{ color: "var(--text)" }}>
                        {a.name}
                      </div>
                      <button
                        type="button"
                        onClick={() => handleToggleFavorite(a)}
                        className="shrink-0"
                        style={{ color: a.favorite ? "#f59e0b" : "var(--text-muted)" }}
                        aria-label="Toggle favorite"
                      >
                        <Star className="h-4 w-4" fill={a.favorite ? "#f59e0b" : "none"} />
                      </button>
                    </div>
                    <div className="text-[11px] mt-0.5" style={{ color: "var(--text-secondary)" }}>
                      {a.folder} · {a.license} · {a.commercialAllowed ? "Commercial OK" : "Check License"}
                    </div>
                    {a.usedByProjects.length > 0 && (
                      <div className="text-[10.5px] mt-1 font-mono" style={{ color: "var(--accent)" }}>
                        Referenced by {a.usedByProjects.length} project(s)
                      </div>
                    )}
                  </div>
                  <div className="flex items-center justify-between gap-2 pt-1 border-t" style={{ borderColor: "var(--border)" }}>
                    <span className="text-[10.5px] font-mono" style={{ color: "var(--text-muted)" }}>
                      {a.sizeBytes > 0 ? `${(a.sizeBytes / 1024).toFixed(0)} KB` : a.assetType}
                    </span>
                    <div className="flex items-center gap-1">
                      <button
                        type="button"
                        onClick={() => api.atelierOpenFolder(a.filePath).catch(() => {})}
                        className="rounded-lg p-1.5 border"
                        style={{ borderColor: "var(--border)", color: "var(--text)" }}
                        title="Open containing folder"
                      >
                        <FolderOpen className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteAsset(a)}
                        className="rounded-lg p-1.5 border"
                        style={{ borderColor: "var(--border)", color: "var(--text-secondary)" }}
                        title="Remove asset"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )
      )}

      {tab === "polyhaven" && (
        <div className="space-y-4">
          <div
            className="rounded-2xl border p-4 flex flex-wrap items-center justify-between gap-3"
            style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
          >
            <div className="flex flex-wrap items-center gap-2">
              <input
                type="text"
                value={polyQuery}
                onChange={(e) => setPolyQuery(e.target.value)}
                placeholder="Search CC0 HDRIs, wood, stone, foliage..."
                className="rounded-lg px-3 py-1.5 border text-[13px] w-64"
                style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
              />
              <select
                value={polyType}
                onChange={(e) => setPolyType(e.target.value)}
                className="rounded-lg px-2.5 py-1.5 border text-[12.5px]"
                style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
              >
                <option value="all">All Categories</option>
                <option value="hdris">HDRIs</option>
                <option value="textures">PBR Textures</option>
                <option value="models">3D Models</option>
              </select>
              <button
                type="button"
                disabled={polyBusy}
                onClick={handleSearchPolyHaven}
                className="inline-flex items-center gap-1.5 rounded-xl px-4 py-1.5 text-[12.5px] font-semibold"
                style={{ backgroundColor: "var(--accent)", color: "#ffffff" }}
              >
                <Globe className="h-3.5 w-3.5" />
                <span>{polyBusy ? "Searching..." : "Search Poly Haven"}</span>
              </button>
            </div>
            <span className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
              Powered by Poly Haven · All assets CC0 1.0 Universal
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
            {polyResults.map((p) => (
              <div
                key={p.id}
                className="rounded-xl border p-3 space-y-2"
                style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
              >
                <div className="text-[13px] font-semibold truncate" style={{ color: "var(--text)" }}>
                  {p.name}
                </div>
                <div className="text-[11px]" style={{ color: "var(--text-secondary)" }}>
                  {p.assetType} · {p.license}
                </div>
                <div className="flex flex-wrap gap-1">
                  {p.tags.slice(0, 4).map((t) => (
                    <span
                      key={t}
                      className="rounded px-1.5 py-0.5 text-[10px]"
                      style={{ backgroundColor: "var(--surface-muted)", color: "var(--text-muted)" }}
                    >
                      {t}
                    </span>
                  ))}
                </div>
                <button
                  type="button"
                  onClick={() => api.openExternalUrl(`https://polyhaven.com/a/${p.id}`).catch(() => {})}
                  className="w-full rounded-lg px-2.5 py-1.5 text-[11.5px] font-medium border"
                  style={{ borderColor: "var(--border)", color: "var(--text)" }}
                >
                  Inspect on Poly Haven
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === "downloads" && (
        <div
          className="rounded-2xl border overflow-hidden"
          style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
        >
          <div className="px-4 py-3 border-b flex items-center justify-between" style={{ borderColor: "var(--border)" }}>
            <div className="flex items-center gap-2 text-[13.5px] font-semibold" style={{ color: "var(--text)" }}>
              <Download className="h-4 w-4" style={{ color: "var(--accent)" }} />
              <span>Centralized Verified Download Manager</span>
            </div>
            <span className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
              HTTPS-only · SHA-256 verified before rename
            </span>
          </div>
          {downloads.length === 0 ? (
            <div className="p-10 text-center text-[12.5px]" style={{ color: "var(--text-muted)" }}>
              No downloads yet. MarketDesk never downloads gigabyte dependencies without asking first.
            </div>
          ) : (
            <div className="divide-y" style={{ borderColor: "var(--border)" }}>
              {downloads.map((d) => (
                <div key={d.id} className="p-4 flex items-center justify-between gap-4">
                  <div className="min-w-0">
                    <div className="text-[13px] font-medium truncate" style={{ color: "var(--text)" }}>
                      {d.name}
                    </div>
                    <div className="text-[11px] font-mono truncate" style={{ color: "var(--text-muted)" }}>
                      {d.status} · {(d.downloadedBytes / 1024).toFixed(0)} KB · sha256: {d.actualSha256.slice(0, 16) || "pending"}
                    </div>
                  </div>
                  {d.status === "completed" && (
                    <button
                      type="button"
                      onClick={() => api.atelierOpenFolder(d.destPath).catch(() => {})}
                      className="rounded-lg px-2.5 py-1 text-[11.5px] border"
                      style={{ borderColor: "var(--border)", color: "var(--text)" }}
                    >
                      Open Folder
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
