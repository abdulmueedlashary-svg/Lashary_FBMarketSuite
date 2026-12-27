import { useEffect, useMemo, useState } from "react";
import { convertFileSrc } from "@tauri-apps/api/core";
import {
  Download,
  Film,
  FolderOpen,
  Lock,
  Music,
  Play,
  Plus,
  Redo2,
  Save,
  Scissors,
  Sliders,
  Trash2,
  Type,
  Undo2,
  Unlock,
  Volume2,
  VolumeX,
} from "lucide-react";
import {
  api,
  type KineticTitlePreset,
  type MediaValidationReport,
  type StudioMusicTrackInfo,
  type TimelineClip,
  type TimelineTrack,
} from "../ipc";
import { atelierSound } from "../lib/soundEngine";
import { toast } from "../components/ui/Toaster";

function initialTracks(): TimelineTrack[] {
  return [
    { id: "v1", name: "Video 1", kind: "video", locked: false, muted: false, solo: false, visible: true, clips: [] },
    { id: "a1", name: "Audio / Score", kind: "audio", locked: false, muted: false, solo: false, visible: true, clips: [] },
    { id: "t1", name: "Kinetic Titles", kind: "title", locked: false, muted: false, solo: false, visible: true, clips: [] },
  ];
}

export function VideoEditorPage() {
  const [subTab, setSubTab] = useState<"editor" | "audio">("editor");
  const [timelineId, setTimelineId] = useState("");
  const [title, setTitle] = useState("Untitled Atelier Cut");
  const [width, setWidth] = useState(1280);
  const [height, setHeight] = useState(720);
  const [fps, setFps] = useState(24);
  const [format, setFormat] = useState<"mp4" | "webm" | "mov" | "wav">("mp4");
  const [crf, setCrf] = useState(19);
  const [tracks, setTracks] = useState<TimelineTrack[]>(initialTracks);
  const [undoStack, setUndoStack] = useState<TimelineTrack[][]>([]);
  const [redoStack, setRedoStack] = useState<TimelineTrack[][]>([]);
  const [selectedClipId, setSelectedClipId] = useState<string>("");
  const [playheadSec, setPlayheadSec] = useState(0);
  const [titlePresets, setTitlePresets] = useState<KineticTitlePreset[]>([]);
  const [rendering, setRendering] = useState(false);
  const [lastValidation, setLastValidation] = useState<MediaValidationReport | null>(null);

  // Audio Studio state
  const [musicTracks, setMusicTracks] = useState<StudioMusicTrackInfo[]>([]);
  const [audioTrackId, setAudioTrackId] = useState("cinema_epic");
  const [audioDur, setAudioDur] = useState(15);
  const [audioUrl, setAudioUrl] = useState("");
  const [audioWavPath, setAudioWavPath] = useState("");
  const [synthBusy, setSynthBusy] = useState(false);

  useEffect(() => {
    api.atelierEditorTitlePresets().then(setTitlePresets).catch(() => {});
    api.openfieldMusicTracks().then(setMusicTracks).catch(() => {});
    api
      .atelierEditorTimelinesList()
      .then((list) => {
        if (list.length > 0) {
          const latest = list[0];
          setTimelineId(latest.id);
          setTitle(latest.title);
          setWidth(latest.width || 1280);
          setHeight(latest.height || 720);
          setFps(latest.fps || 24);
          if (Array.isArray(latest.tracks) && latest.tracks.length > 0) {
            setTracks(latest.tracks);
          }
        }
      })
      .catch(() => {});
  }, []);

  const commitTracks = (next: TimelineTrack[]) => {
    setUndoStack((u) => [...u.slice(-24), tracks]);
    setRedoStack([]);
    setTracks(next);
  };

  const handleUndo = () => {
    if (undoStack.length === 0) return;
    const prev = undoStack[undoStack.length - 1];
    setRedoStack((r) => [...r, tracks]);
    setUndoStack((u) => u.slice(0, -1));
    setTracks(prev);
    atelierSound.play("click");
  };

  const handleRedo = () => {
    if (redoStack.length === 0) return;
    const next = redoStack[redoStack.length - 1];
    setUndoStack((u) => [...u, tracks]);
    setRedoStack((r) => r.slice(0, -1));
    setTracks(next);
    atelierSound.play("click");
  };

  const totalDuration = useMemo(() => {
    let maxEnd = 0;
    for (const tr of tracks) {
      for (const c of tr.clips) {
        const end = c.timelineStart + Math.max(0.25, (c.sourceOut - c.sourceIn) / Math.max(0.25, c.speed));
        if (end > maxEnd) maxEnd = end;
      }
    }
    return Math.max(10, Math.ceil(maxEnd + 2));
  }, [tracks]);

  const selectedClip = useMemo(() => {
    for (const tr of tracks) {
      const f = tr.clips.find((c) => c.id === selectedClipId);
      if (f) return { track: tr, clip: f };
    }
    return null;
  }, [tracks, selectedClipId]);

  const handleImportMedia = async (kind: "video" | "audio") => {
    try {
      const picked = await api.mediaPickAnyFile();
      if (!picked) return;
      const name = picked.split(/[\\/]/).pop() || "Media Clip";
      let dur = kind === "video" ? 6.0 : 12.0;
      try {
        const info = await api.atelierMediaValidate(picked);
        if (info.durationSecs > 0.25) dur = Number(info.durationSecs.toFixed(2));
      } catch {}

      const next = tracks.map((tr) => {
        if (tr.kind !== kind || tr.locked) return tr;
        const start = tr.clips.reduce(
          (mx, c) => Math.max(mx, c.timelineStart + (c.sourceOut - c.sourceIn) / Math.max(0.25, c.speed)),
          0,
        );
        const clip: TimelineClip = {
          id: `clip_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
          name,
          trackType: kind,
          sourcePath: picked,
          sourceIn: 0,
          sourceOut: dur,
          timelineStart: Number(start.toFixed(2)),
          speed: 1.0,
          volume: 1.0,
          fadeIn: 0.25,
          fadeOut: 0.25,
          transitionIn: tr.clips.length > 0 && kind === "video" ? "dissolve" : "none",
          transitionDur: 0.5,
          brightness: 0,
          contrast: 1,
          saturation: 1,
          titleText: "",
          titlePreset: "",
        };
        setSelectedClipId(clip.id);
        return { ...tr, clips: [...tr.clips, clip] };
      });
      commitTracks(next);
      atelierSound.play("import_done");
      toast.success(`Imported ${name} (${dur}s) onto ${kind} track.`);
    } catch (e) {
      toast.error(String(e));
    }
  };

  const handleAddKineticTitle = (preset: KineticTitlePreset) => {
    const next = tracks.map((tr) => {
      if (tr.kind !== "title" || tr.locked) return tr;
      const clip: TimelineClip = {
        id: `title_${Date.now()}`,
        name: preset.name,
        trackType: "title",
        sourcePath: "",
        sourceIn: 0,
        sourceOut: 4,
        timelineStart: Number(playheadSec.toFixed(2)),
        speed: 1,
        volume: 1,
        fadeIn: 0.3,
        fadeOut: 0.3,
        transitionIn: "fade",
        transitionDur: 0.3,
        brightness: 0,
        contrast: 1,
        saturation: 1,
        titleText: title || "MarketDesk Atelier",
        titlePreset: preset.id,
      };
      setSelectedClipId(clip.id);
      return { ...tr, clips: [...tr.clips, clip] };
    });
    commitTracks(next);
    atelierSound.play("click");
  };

  const updateSelectedClip = (patch: Partial<TimelineClip>) => {
    if (!selectedClip) return;
    const next = tracks.map((tr) =>
      tr.id !== selectedClip.track.id
        ? tr
        : { ...tr, clips: tr.clips.map((c) => (c.id === selectedClip.clip.id ? { ...c, ...patch } : c)) },
    );
    commitTracks(next);
  };

  const handleSplitSelected = () => {
    if (!selectedClip) return;
    const c = selectedClip.clip;
    const speed = Math.max(0.25, c.speed);
    const dur = (c.sourceOut - c.sourceIn) / speed;
    const splitAt =
      playheadSec > c.timelineStart + 0.15 && playheadSec < c.timelineStart + dur - 0.15
        ? playheadSec
        : c.timelineStart + dur * 0.5;
    const offset = splitAt - c.timelineStart;
    if (offset <= 0.08 || offset >= dur - 0.08) {
      toast.error("Clip is too short to split.");
      return;
    }
    const splitSrc = Number((c.sourceIn + offset * speed).toFixed(2));
    const left: TimelineClip = { ...c, sourceOut: splitSrc };
    const right: TimelineClip = {
      ...c,
      id: `clip_${Date.now()}`,
      name: `${c.name} (Part 2)`,
      sourceIn: splitSrc,
      timelineStart: Number(splitAt.toFixed(2)),
      transitionIn: "none",
    };
    const next = tracks.map((tr) =>
      tr.id !== selectedClip.track.id
        ? tr
        : { ...tr, clips: tr.clips.flatMap((item) => (item.id === c.id ? [left, right] : [item])) },
    );
    commitTracks(next);
    atelierSound.play("click");
    toast.success("Clip split non-destructively.");
  };

  const handleDeleteSelected = () => {
    if (!selectedClip) return;
    const next = tracks.map((tr) =>
      tr.id !== selectedClip.track.id
        ? tr
        : { ...tr, clips: tr.clips.filter((c) => c.id !== selectedClip.clip.id) },
    );
    commitTracks(next);
    setSelectedClipId("");
    atelierSound.play("click");
  };

  const handleSaveTimeline = async () => {
    try {
      const saved = await api.atelierEditorTimelineSave({
        id: timelineId,
        projectId: "",
        title: title.trim() || "Untitled Atelier Cut",
        width,
        height,
        fps,
        durationSecs: totalDuration,
        tracks,
        markers: [],
        exportSettings: { format, crf },
        revision: 1,
        updatedAt: "",
      });
      setTimelineId(saved.id);
      atelierSound.play("success");
      toast.success("Timeline project saved to SQLite.");
    } catch (e) {
      toast.error(String(e));
    }
  };

  const handleExportOtio = async () => {
    try {
      const otio = await api.atelierEditorExportOtio({
        id: timelineId || "tl_export",
        title,
        width,
        height,
        fps,
        format,
        crf,
        tracks,
      });
      const blob = new Blob([JSON.stringify(otio, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${title.replace(/\W+/g, "_") || "timeline"}.otio`;
      a.click();
      URL.revokeObjectURL(url);
      atelierSound.play("export_done");
      toast.success("Exported OpenTimelineIO (.otio) interchange file.");
    } catch (e) {
      toast.error(String(e));
    }
  };

  const handleRenderExport = async () => {
    if (rendering) return;
    setRendering(true);
    atelierSound.play("production_start");
    try {
      const report = await api.atelierEditorRenderTimeline({
        id: timelineId || "tl_render",
        title,
        width,
        height,
        fps,
        format,
        crf,
        tracks,
      });
      setLastValidation(report);
      if (report.ok) {
        atelierSound.play("render_complete");
        toast.success(report.summary);
      } else {
        atelierSound.play("error");
        toast.error(report.summary);
      }
    } catch (e) {
      atelierSound.play("error");
      toast.error(String(e));
    } finally {
      setRendering(false);
    }
  };

  const handleSynthAudio = async () => {
    setSynthBusy(true);
    try {
      const res = await api.openfieldRenderMusic(audioTrackId, audioDur);
      setAudioWavPath(res.wavPath);
      setAudioUrl(res.dataUrl || convertFileSrc(res.wavPath));
      atelierSound.play("success");
      toast.success(`Rendered ${res.durationSecs}s '${res.trackName}' WAV stem.`);
    } catch (e) {
      toast.error(String(e));
    } finally {
      setSynthBusy(false);
    }
  };

  const handleSendStemToTimeline = () => {
    if (!audioWavPath) return;
    const next = tracks.map((tr) => {
      if (tr.kind !== "audio") return tr;
      const clip: TimelineClip = {
        id: `aud_${Date.now()}`,
        name: `Score: ${audioTrackId}`,
        trackType: "audio",
        sourcePath: audioWavPath,
        sourceIn: 0,
        sourceOut: audioDur,
        timelineStart: 0,
        speed: 1,
        volume: 0.85,
        fadeIn: 0.5,
        fadeOut: 1.0,
        transitionIn: "none",
        transitionDur: 0,
        brightness: 0,
        contrast: 1,
        saturation: 1,
        titleText: "",
        titlePreset: "",
      };
      return { ...tr, clips: [...tr.clips, clip] };
    });
    commitTracks(next);
    setSubTab("editor");
    atelierSound.play("import_done");
    toast.success("Audio stem placed on Audio track.");
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-[22px] font-semibold tracking-tight" style={{ color: "var(--text)" }}>
            Video Editor &amp; Audio Studio
          </h1>
          <p className="text-[13px] mt-0.5" style={{ color: "var(--text-secondary)" }}>
            Non-destructive multi-track editing powered by FFmpeg filter graphs, OpenTimelineIO interchange, and verified decode checks.
          </p>
        </div>
        <div className="flex items-center gap-1.5 rounded-xl p-1 border" style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}>
          <button
            type="button"
            onClick={() => setSubTab("editor")}
            className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[12.5px] font-medium"
            style={{
              backgroundColor: subTab === "editor" ? "var(--accent)" : "transparent",
              color: subTab === "editor" ? "#ffffff" : "var(--text-secondary)",
            }}
          >
            <Film className="h-3.5 w-3.5" />
            <span>Video Editor</span>
          </button>
          <button
            type="button"
            onClick={() => setSubTab("audio")}
            className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[12.5px] font-medium"
            style={{
              backgroundColor: subTab === "audio" ? "var(--accent)" : "transparent",
              color: subTab === "audio" ? "#ffffff" : "var(--text-secondary)",
            }}
          >
            <Music className="h-3.5 w-3.5" />
            <span>Audio Studio</span>
          </button>
        </div>
      </div>

      {subTab === "audio" ? (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <div
            className="lg:col-span-7 rounded-2xl border p-5 space-y-4"
            style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
          >
            <h2 className="text-[15px] font-semibold" style={{ color: "var(--text)" }}>
              Royalty-Free Procedural Score &amp; Underscore Synthesizer (Up to 10 min)
            </h2>
            <p className="text-[12.5px]" style={{ color: "var(--text-secondary)" }}>
              Pure-Rust 24 kHz PCM16 compositions isolated strictly from desktop UI notification sounds.
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              {musicTracks.map((mt) => {
                const active = audioTrackId === mt.id;
                return (
                  <button
                    key={mt.id}
                    type="button"
                    onClick={() => setAudioTrackId(mt.id)}
                    className="text-left rounded-xl p-3 border transition-colors"
                    style={{
                      backgroundColor: active ? "var(--accent-soft)" : "var(--surface-elevated)",
                      borderColor: active ? "var(--accent-border)" : "var(--border)",
                    }}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[13px] font-semibold" style={{ color: "var(--text)" }}>
                        {mt.name}
                      </span>
                      <span className="text-[11px] font-mono" style={{ color: "var(--text-muted)" }}>
                        {mt.bpm} BPM
                      </span>
                    </div>
                    <div className="text-[11.5px] mt-1" style={{ color: "var(--text-secondary)" }}>
                      {mt.description}
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          <div
            className="lg:col-span-5 rounded-2xl border p-5 space-y-4"
            style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
          >
            <h3 className="text-[14px] font-semibold" style={{ color: "var(--text)" }}>
              Render &amp; Audition Stem
            </h3>
            <label className="block space-y-1 text-[12px]">
              <span style={{ color: "var(--text-secondary)" }}>Duration (seconds — 2s to 600s)</span>
              <input
                type="number"
                min={2}
                max={600}
                value={audioDur}
                onChange={(e) => setAudioDur(Number(e.target.value))}
                className="w-full rounded-lg px-3 py-2 border font-mono text-[13px]"
                style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
              />
            </label>
            <button
              type="button"
              disabled={synthBusy}
              onClick={handleSynthAudio}
              className="w-full inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-[13px] font-semibold"
              style={{ backgroundColor: "var(--accent)", color: "#ffffff" }}
            >
              <Play className="h-4 w-4" />
              <span>{synthBusy ? "Synthesizing WAV..." : "Synthesize Studio WAV"}</span>
            </button>
            {audioUrl && (
              <div className="space-y-3 pt-2 border-t" style={{ borderColor: "var(--border)" }}>
                <audio controls src={audioUrl} className="w-full" />
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={handleSendStemToTimeline}
                    className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-xl px-3 py-2 text-[12px] font-medium border"
                    style={{ borderColor: "var(--accent-border)", color: "var(--accent)", backgroundColor: "var(--accent-soft)" }}
                  >
                    <Plus className="h-3.5 w-3.5" />
                    <span>Add to Video Timeline</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => api.atelierOpenFolder(audioWavPath).catch(() => {})}
                    className="inline-flex items-center gap-1 rounded-xl px-3 py-2 text-[12px] border"
                    style={{ borderColor: "var(--border)", color: "var(--text)" }}
                  >
                    <FolderOpen className="h-3.5 w-3.5" />
                    <span>Folder</span>
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      ) : (
        <>
          {/* Transport & Export Bar */}
          <div
            className="rounded-2xl border p-3.5 flex flex-wrap items-center justify-between gap-3"
            style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
          >
            <div className="flex flex-wrap items-center gap-2">
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                className="rounded-lg px-3 py-1.5 border text-[13px] font-medium w-52"
                style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
                aria-label="Timeline title"
              />
              <button
                type="button"
                onClick={() => handleImportMedia("video")}
                className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[12px] font-medium border"
                style={{ borderColor: "var(--border)", color: "var(--text)", backgroundColor: "var(--surface-elevated)" }}
              >
                <Plus className="h-3.5 w-3.5" />
                <span>Import Video/Image</span>
              </button>
              <button
                type="button"
                onClick={() => handleImportMedia("audio")}
                className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[12px] font-medium border"
                style={{ borderColor: "var(--border)", color: "var(--text)", backgroundColor: "var(--surface-elevated)" }}
              >
                <Music className="h-3.5 w-3.5" />
                <span>Import Audio</span>
              </button>
              <button
                type="button"
                disabled={undoStack.length === 0}
                onClick={handleUndo}
                className="rounded-lg p-1.5 border disabled:opacity-40"
                style={{ borderColor: "var(--border)", color: "var(--text)" }}
                title="Undo"
                aria-label="Undo"
              >
                <Undo2 className="h-4 w-4" />
              </button>
              <button
                type="button"
                disabled={redoStack.length === 0}
                onClick={handleRedo}
                className="rounded-lg p-1.5 border disabled:opacity-40"
                style={{ borderColor: "var(--border)", color: "var(--text)" }}
                title="Redo"
                aria-label="Redo"
              >
                <Redo2 className="h-4 w-4" />
              </button>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <select
                value={format}
                onChange={(e) => setFormat(e.target.value as "mp4" | "webm" | "mov" | "wav")}
                className="rounded-lg px-2.5 py-1.5 border text-[12px]"
                style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
              >
                <option value="mp4">MP4 (H.264/AAC)</option>
                <option value="webm">WebM (VP9/Opus)</option>
                <option value="mov">MOV</option>
                <option value="wav">WAV Audio Only</option>
              </select>
              <button
                type="button"
                onClick={handleSaveTimeline}
                className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[12px] font-medium border"
                style={{ borderColor: "var(--border)", color: "var(--text)" }}
              >
                <Save className="h-3.5 w-3.5" />
                <span>Save</span>
              </button>
              <button
                type="button"
                onClick={handleExportOtio}
                className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[12px] font-medium border"
                style={{ borderColor: "var(--border)", color: "var(--text)" }}
              >
                <Download className="h-3.5 w-3.5" />
                <span>.OTIO</span>
              </button>
              <button
                type="button"
                disabled={rendering}
                onClick={handleRenderExport}
                className="inline-flex items-center gap-1.5 rounded-lg px-4 py-1.5 text-[12.5px] font-semibold disabled:opacity-50"
                style={{ backgroundColor: "var(--accent)", color: "#ffffff" }}
              >
                <Film className="h-3.5 w-3.5" />
                <span>{rendering ? "Rendering & Verifying..." : "Render Export"}</span>
              </button>
            </div>
          </div>

          {/* Preview + Clip Inspector */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            <div
              className="lg:col-span-7 rounded-2xl border p-4 space-y-3"
              style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
            >
              <div className="flex items-center justify-between text-[12px]" style={{ color: "var(--text-secondary)" }}>
                <span>Preview Monitor ({width}×{height} · {fps} fps)</span>
                <span className="font-mono">Playhead: {playheadSec.toFixed(2)}s / {totalDuration}s</span>
              </div>
              {lastValidation?.ok && lastValidation.path ? (
                <video
                  key={lastValidation.path}
                  src={convertFileSrc(lastValidation.path)}
                  controls
                  className="w-full rounded-xl aspect-video bg-black border"
                  style={{ borderColor: "var(--border)" }}
                />
              ) : selectedClip?.clip.sourcePath && selectedClip.clip.trackType === "video" ? (
                <video
                  key={selectedClip.clip.sourcePath}
                  src={convertFileSrc(selectedClip.clip.sourcePath)}
                  controls
                  className="w-full rounded-xl aspect-video bg-black border"
                  style={{ borderColor: "var(--border)" }}
                />
              ) : (
                <div
                  className="w-full rounded-xl aspect-video flex flex-col items-center justify-center border gap-2"
                  style={{ backgroundColor: "var(--inset)", borderColor: "var(--border)" }}
                >
                  <Film className="h-8 w-8 opacity-35" style={{ color: "var(--text-muted)" }} />
                  <div className="text-[12.5px]" style={{ color: "var(--text-muted)" }}>
                    Import clips or render a Cinema Studio shot to preview &amp; cut on the timeline.
                  </div>
                </div>
              )}
              {lastValidation && (
                <div
                  className="rounded-xl px-3 py-2 text-[12px] flex items-center justify-between gap-2 border"
                  style={{
                    backgroundColor: lastValidation.ok ? "var(--success-soft)" : "var(--danger-soft)",
                    borderColor: "var(--border)",
                    color: "var(--text)",
                  }}
                >
                  <span>{lastValidation.summary}</span>
                  {lastValidation.ok && (
                    <button
                      type="button"
                      onClick={() => api.atelierOpenFolder(lastValidation.path).catch(() => {})}
                      className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium border"
                      style={{ borderColor: "var(--border)" }}
                    >
                      <FolderOpen className="h-3 w-3" />
                      <span>Open</span>
                    </button>
                  )}
                </div>
              )}
              <input
                type="range"
                min={0}
                max={totalDuration}
                step={0.1}
                value={playheadSec}
                onChange={(e) => setPlayheadSec(Number(e.target.value))}
                className="w-full accent-emerald-500"
                aria-label="Timeline playhead scrub"
              />
            </div>

            {/* Clip Properties + Kinetic Typography */}
            <div
              className="lg:col-span-5 rounded-2xl border p-4 space-y-4"
              style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-1.5 text-[13px] font-semibold" style={{ color: "var(--text)" }}>
                  <Sliders className="h-4 w-4" style={{ color: "var(--accent)" }} />
                  <span>{selectedClip ? `Clip: ${selectedClip.clip.name}` : "Inspector & Kinetic Titles"}</span>
                </div>
                {selectedClip && (
                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={handleSplitSelected}
                      className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-[11px] border"
                      style={{ borderColor: "var(--border)", color: "var(--text)" }}
                    >
                      <Scissors className="h-3 w-3" />
                      <span>Split</span>
                    </button>
                    <button
                      type="button"
                      onClick={handleDeleteSelected}
                      className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-[11px] border"
                      style={{ borderColor: "var(--border)", color: "var(--text-secondary)" }}
                    >
                      <Trash2 className="h-3 w-3" />
                      <span>Remove</span>
                    </button>
                  </div>
                )}
              </div>

              {selectedClip ? (
                <div className="grid grid-cols-2 gap-2.5 text-[12px]">
                  <label className="space-y-1">
                    <span style={{ color: "var(--text-secondary)" }}>Trim In (s)</span>
                    <input
                      type="number"
                      step={0.1}
                      min={0}
                      value={selectedClip.clip.sourceIn}
                      onChange={(e) => updateSelectedClip({ sourceIn: Number(e.target.value) })}
                      className="w-full rounded-lg px-2.5 py-1.5 border font-mono"
                      style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
                    />
                  </label>
                  <label className="space-y-1">
                    <span style={{ color: "var(--text-secondary)" }}>Trim Out (s)</span>
                    <input
                      type="number"
                      step={0.1}
                      min={0.25}
                      value={selectedClip.clip.sourceOut}
                      onChange={(e) => updateSelectedClip({ sourceOut: Number(e.target.value) })}
                      className="w-full rounded-lg px-2.5 py-1.5 border font-mono"
                      style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
                    />
                  </label>
                  <label className="space-y-1">
                    <span style={{ color: "var(--text-secondary)" }}>Speed ({selectedClip.clip.speed}x)</span>
                    <input
                      type="range"
                      min={0.25}
                      max={3}
                      step={0.05}
                      value={selectedClip.clip.speed}
                      onChange={(e) => updateSelectedClip({ speed: Number(e.target.value) })}
                      className="w-full accent-emerald-500"
                    />
                  </label>
                  <label className="space-y-1">
                    <span style={{ color: "var(--text-secondary)" }}>Transition In</span>
                    <select
                      value={selectedClip.clip.transitionIn}
                      onChange={(e) => updateSelectedClip({ transitionIn: e.target.value })}
                      className="w-full rounded-lg px-2 py-1.5 border"
                      style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
                    >
                      <option value="none">Cut</option>
                      <option value="fade">Fade</option>
                      <option value="dissolve">Cross Dissolve</option>
                      <option value="wipeleft">Wipe Left</option>
                      <option value="slideup">Slide Up</option>
                    </select>
                  </label>
                  {selectedClip.clip.trackType === "title" ? (
                    <label className="col-span-2 space-y-1">
                      <span style={{ color: "var(--text-secondary)" }}>Title Text</span>
                      <input
                        type="text"
                        value={selectedClip.clip.titleText}
                        onChange={(e) => updateSelectedClip({ titleText: e.target.value })}
                        className="w-full rounded-lg px-2.5 py-1.5 border"
                        style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
                      />
                    </label>
                  ) : (
                    <>
                      <label className="space-y-1">
                        <span style={{ color: "var(--text-secondary)" }}>Contrast ({selectedClip.clip.contrast})</span>
                        <input
                          type="range"
                          min={0.6}
                          max={1.6}
                          step={0.05}
                          value={selectedClip.clip.contrast}
                          onChange={(e) => updateSelectedClip({ contrast: Number(e.target.value) })}
                          className="w-full accent-emerald-500"
                        />
                      </label>
                      <label className="space-y-1">
                        <span style={{ color: "var(--text-secondary)" }}>Saturation ({selectedClip.clip.saturation})</span>
                        <input
                          type="range"
                          min={0}
                          max={2}
                          step={0.05}
                          value={selectedClip.clip.saturation}
                          onChange={(e) => updateSelectedClip({ saturation: Number(e.target.value) })}
                          className="w-full accent-emerald-500"
                        />
                      </label>
                    </>
                  )}
                </div>
              ) : (
                <div className="space-y-2">
                  <div className="text-[12px]" style={{ color: "var(--text-secondary)" }}>
                    Click a kinetic typography preset to add an editable title overlay at the playhead:
                  </div>
                  <div className="grid grid-cols-1 gap-1.5 max-h-[240px] overflow-y-auto">
                    {titlePresets.map((p) => (
                      <button
                        key={p.id}
                        type="button"
                        onClick={() => handleAddKineticTitle(p)}
                        className="text-left rounded-lg px-3 py-2 border flex items-center justify-between gap-2 hover:border-[var(--accent-border)]"
                        style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)" }}
                      >
                        <div>
                          <div className="text-[12px] font-medium flex items-center gap-1.5" style={{ color: "var(--text)" }}>
                            <Type className="h-3.5 w-3.5" style={{ color: "var(--accent)" }} />
                            <span>{p.name}</span>
                          </div>
                          <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                            {p.description}
                          </div>
                        </div>
                        <Plus className="h-3.5 w-3.5 shrink-0" style={{ color: "var(--text-muted)" }} />
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Multi-Track Timeline */}
          <div
            className="rounded-2xl border overflow-hidden"
            style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
          >
            <div className="divide-y" style={{ borderColor: "var(--border)" }}>
              {tracks.map((tr) => (
                <div key={tr.id} className="grid grid-cols-12 min-h-[68px]">
                  <div
                    className="col-span-3 sm:col-span-2 p-3 border-r flex flex-col justify-between"
                    style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)" }}
                  >
                    <div className="text-[12px] font-semibold truncate" style={{ color: "var(--text)" }}>
                      {tr.name}
                    </div>
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() =>
                          commitTracks(tracks.map((x) => (x.id === tr.id ? { ...x, locked: !x.locked } : x)))
                        }
                        className="rounded p-1 border"
                        style={{ borderColor: "var(--border)", color: tr.locked ? "var(--accent)" : "var(--text-muted)" }}
                        title={tr.locked ? "Unlock track" : "Lock track"}
                      >
                        {tr.locked ? <Lock className="h-3 w-3" /> : <Unlock className="h-3 w-3" />}
                      </button>
                      {tr.kind === "audio" && (
                        <button
                          type="button"
                          onClick={() =>
                            commitTracks(tracks.map((x) => (x.id === tr.id ? { ...x, muted: !x.muted } : x)))
                          }
                          className="rounded p-1 border"
                          style={{ borderColor: "var(--border)", color: tr.muted ? "#ef4444" : "var(--text-muted)" }}
                          title={tr.muted ? "Unmute track" : "Mute track"}
                        >
                          {tr.muted ? <VolumeX className="h-3 w-3" /> : <Volume2 className="h-3 w-3" />}
                        </button>
                      )}
                    </div>
                  </div>
                  <div className="col-span-9 sm:col-span-10 p-2.5 flex items-center gap-2 overflow-x-auto">
                    {tr.clips.length === 0 ? (
                      <span className="text-[11.5px] px-2" style={{ color: "var(--text-muted)" }}>
                        Empty {tr.kind} track
                      </span>
                    ) : (
                      tr.clips.map((c) => {
                        const sel = selectedClipId === c.id;
                        const dur = Math.max(0.25, (c.sourceOut - c.sourceIn) / Math.max(0.25, c.speed));
                        return (
                          <button
                            key={c.id}
                            type="button"
                            onClick={() => setSelectedClipId(c.id)}
                            className="shrink-0 rounded-lg px-3 py-2 text-left border transition-colors"
                            style={{
                              minWidth: `${Math.min(320, Math.max(110, dur * 24))}px`,
                              backgroundColor: sel ? "var(--accent-soft)" : "var(--surface-elevated)",
                              borderColor: sel ? "var(--accent)" : "var(--border-strong)",
                            }}
                          >
                            <div className="text-[12px] font-medium truncate" style={{ color: "var(--text)" }}>
                              {c.trackType === "title" ? c.titleText || c.name : c.name}
                            </div>
                            <div className="text-[10.5px] font-mono" style={{ color: "var(--text-muted)" }}>
                              {dur.toFixed(1)}s · {c.speed}x
                            </div>
                          </button>
                        );
                      })
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
