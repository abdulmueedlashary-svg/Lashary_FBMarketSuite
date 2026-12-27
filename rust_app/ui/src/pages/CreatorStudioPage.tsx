import { useEffect, useMemo, useRef, useState } from "react";
import { convertFileSrc } from "@tauri-apps/api/core";
import { listen } from "@tauri-apps/api/event";
import {
  Camera,
  Check,
  ChevronDown,
  ChevronUp,
  Clapperboard,
  Cpu,
  Download,
  Film,
  Flame,
  FolderOpen,
  Image as ImageIcon,
  Layers,
  Maximize2,
  Music,
  Pause,
  Play,
  Plus,
  RefreshCw,
  Sliders,
  Sparkles,
  Trash2,
  Users,
  Volume2,
  VolumeX,
  Wand2,
  X,
} from "lucide-react";
import {
  api,
  type BlenderBridgeStatus,
  type CalendarQueueItem,
  type CodeStudioProject,
  type DailyAutopilotPipeline,
  type OpenFieldCatalog,
  type OpenFieldPreset,
  type OpenFieldSceneShot,
  type SocialChannelAccount,
  type StudioCastMember,
  type StudioJobRecord,
  type StudioMusicTrackInfo,
} from "../ipc";
import type { ListingGroupSummary } from "../types";
import { GenerativeCanvasStage } from "../components/GenerativeCanvasStage";
import { useStudioAgentSwarm } from "../hooks/useStudioAgentSwarm";
import { toast } from "../components/ui/Toaster";

interface CreatorStudioPageProps {
  listingGroups?: ListingGroupSummary[];
  initialProject?: CodeStudioProject | null;
}

type OpenFieldTab =
  | "explore"
  | "video"
  | "director"
  | "stage"
  | "cast"
  | "effects"
  | "music"
  | "library"
  | "autopilot";

const ENGINES = [
  { id: "cartoon_story", label: "3D Cel Cartoon" },
  { id: "anime_comic", label: "Anime Cinema" },
  { id: "sculta_3d", label: "Sculta 3D Studio" },
  { id: "make_the_film", label: "Motion Graphics" },
  { id: "pixelcore", label: "Lit Pixel Art" },
  { id: "youtube_doc", label: "Documentary 3D" },
  { id: "commerce_reel", label: "Product Commercial" },
];

const STAGE_MOVES = [
  { id: "push-in", label: "Push in" },
  { id: "pull-back", label: "Pull back" },
  { id: "orbit-left", label: "Orbit left" },
  { id: "orbit-right", label: "Orbit right" },
  { id: "crane-up", label: "Crane up" },
  { id: "truck-left", label: "Truck left" },
  { id: "static", label: "Locked off" },
];

const QUICK_STARTERS = [
  {
    title: "Shinobi on Moonlit Bridge",
    prompt: "@Shinobi draws a gleaming katana on a misty wooden bridge at dusk, cherry petals drifting through rim light",
    engine: "anime_comic",
    preset: "orbit-left",
    aspect: "16:9",
    music: "anime_katana",
    badge: "ANIME 3D",
  },
  {
    title: "Morning at Whiskers' Cafe",
    prompt: "@Whiskers pours steaming espresso inside a sunlit neighborhood coffee shop while clouds roll across green hills",
    engine: "cartoon_story",
    preset: "push-in",
    aspect: "16:9",
    music: "lofi_coffee",
    badge: "CARTOON",
  },
  {
    title: "Centurion Bridge Patrol",
    prompt: "@Marcus stands resolute guarding an ancient oak river bridge at golden hour as mist lifts from the water",
    engine: "cartoon_story",
    preset: "crane-up",
    aspect: "16:9",
    music: "cinema_epic",
    badge: "STORY SHORT",
  },
  {
    title: "Flagship Hardware Reveal",
    prompt: "Precision matte titanium smart device rotating on an obsidian studio plinth with rimmed studio glass reflections",
    engine: "sculta_3d",
    preset: "dolly-zoom",
    aspect: "16:9",
    music: "apple_keynote",
    badge: "STAGE 3D",
  },
];

function computeEraPreview(year: number): { decade: string; grain: string; sat: string; mood: string } {
  if (year < 1968) return { decade: "1960s", grain: "6%", sat: "130%", mood: "Dye-transfer warmth & painted skies" };
  if (year < 1978) return { decade: "1970s", grain: "8.5%", sat: "74%", mood: "Warm faded film, lifted blacks" };
  if (year < 1988) return { decade: "1980s", grain: "5%", sat: "128%", mood: "Punchy color & highlight diffusion" };
  if (year < 1998) return { decade: "1990s", grain: "4.5%", sat: "94%", mood: "Analog print texture, emerald shadows" };
  if (year < 2008) return { decade: "2000s", grain: "3.5%", sat: "55%", mood: "Bleach-bypass steel contrast" };
  if (year < 2018) return { decade: "2010s", grain: "1.2%", sat: "105%", mood: "Digital cinema teal & amber" };
  return { decade: "2020s", grain: "0%", sat: "108%", mood: "Clean 2026 HDR cinema sensor" };
}

export function CreatorStudioPage({ initialProject }: CreatorStudioPageProps) {
  const [tab, setTab] = useState<OpenFieldTab>(initialProject ? "video" : "explore");
  const [catalog, setCatalog] = useState<OpenFieldCatalog | null>(null);
  const [cast, setCast] = useState<StudioCastMember[]>([]);
  const [jobs, setJobs] = useState<StudioJobRecord[]>([]);
  const [exportsList, setExportsList] = useState<
    { name: string; path: string; ext: string; kind: string; sizeBytes: number; provenanceLabel: string }[]
  >([]);
  const [ramSlots, setRamSlots] = useState<number>(8);
  const [ramLabel, setRamLabel] = useState<string>("");
  const [blenderReady, setBlenderReady] = useState<boolean>(false);

  // Video & Director rail controls
  const [videoMode, setVideoMode] = useState<"video" | "loop" | "image">("video");
  const [prompt, setPrompt] = useState(
    initialProject?.title ||
      "@Marcus stands on a sunlit oak bridge scanning the valley below while mist rises off the river",
  );
  const [presetId, setPresetId] = useState("push-in");
  const [presetDrawerOpen, setPresetDrawerOpen] = useState(false);
  const [presetCatFilter, setPresetCatFilter] = useState<"all" | "camera" | "epic" | "vfx" | "mood">("all");
  const [engine, setEngine] = useState(initialProject?.engine || "cartoon_story");
  const [aspectRatio, setAspectRatio] = useState<"16:9" | "9:16" | "1:1">(
    (initialProject?.aspectRatio as "16:9" | "9:16" | "1:1") || "16:9",
  );
  const [durationSecs, setDurationSecs] = useState<number>(10);
  const [withSound, setWithSound] = useState<boolean>(true);
  const [musicTrackId, setMusicTrackId] = useState<string>("lofi_coffee");
  const [renderBlenderHero, setRenderBlenderHero] = useState<boolean>(false);
  const [startImagePath, setStartImagePath] = useState<string | null>(initialProject?.sourceImagePath || null);
  const [endImagePath, setEndImagePath] = useState<string | null>(null);

  // Director controls
  const [directorMode, setDirectorMode] = useState<"director_frame" | "director_shot" | "director_scene">(
    "director_scene",
  );
  const [directorPicks, setDirectorPicks] = useState<Record<string, string>>({
    genre: "cinema",
    camera: "alexa35",
    framing: "wide",
    light: "golden",
    film: "vision3",
    look: "cel3d",
    grade: "teal_amber",
  });
  const [openAxis, setOpenAxis] = useState<string>("genre");
  const [eraEnabled, setEraEnabled] = useState<boolean>(true);
  const [eraYear, setEraYear] = useState<number>(2026);
  const [speedRamp, setSpeedRamp] = useState<string>("linear");
  const [shots, setShots] = useState<OpenFieldSceneShot[]>([]);
  const [planningShots, setPlanningShots] = useState(false);

  // Stage 3D genuine Blender IPC controls
  const [focalLengthMm, setFocalLengthMm] = useState<number>(35);
  const [blenderStatus, setBlenderStatus] = useState<BlenderBridgeStatus | null>(null);
  const [blenderPreviewUrl, setBlenderPreviewUrl] = useState<string>("");
  const [blenderHierarchy, setBlenderHierarchy] = useState<{ name: string; type: string; location?: number[] }[]>([]);
  const [blenderSunIntensity, setBlenderSunIntensity] = useState<number>(3.8);
  const [blenderExposure, setBlenderExposure] = useState<number>(0.15);
  const [blenderBlendPath, setBlenderBlendPath] = useState<string>("");
  const [showHistoryDrawer, setShowHistoryDrawer] = useState<boolean>(false);

  // Active stage viewer & audio player
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null);
  const [fallbackProject, setFallbackProject] = useState<CodeStudioProject | null>(initialProject || null);
  const [fullscreenJob, setFullscreenJob] = useState<StudioJobRecord | null>(null);
  const [showSwarmCursors, setShowSwarmCursors] = useState<boolean>(true);
  const [submitting, setSubmitting] = useState(false);
  const [blenderBusy, setBlenderBusy] = useState(false);

  // Music audition player (real audible pure-Rust WAV playback!)
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const [playingTrackId, setPlayingTrackId] = useState<string | null>(null);
  const [loadingTrackId, setLoadingTrackId] = useState<string | null>(null);
  const [cachedMusicUrls, setCachedMusicUrls] = useState<Record<string, string>>({});

  // Cast creation state
  const [newCastHandle, setNewCastHandle] = useState("");
  const [newCastName, setNewCastName] = useState("");
  const [newCastSpecies, setNewCastSpecies] = useState("warrior");
  const [newCastKind, setNewCastKind] = useState<"character" | "prop" | "place">("character");
  const [newCastDesc, setNewCastDesc] = useState("");
  const [newCastColor, setNewCastColor] = useState("#10B981");

  // Autopilot & channels state
  const [pipelines, setPipelines] = useState<DailyAutopilotPipeline[]>([]);
  const [channels, setChannels] = useState<SocialChannelAccount[]>([]);
  const [calendar, setCalendar] = useState<CalendarQueueItem[]>([]);
  const [pipeName, setPipeName] = useState("Daily AI Shorts Channel");
  const [pipeTopic, setPipeTopic] = useState("Cinematic animated story shorts with free studio score");
  const [pipePlatform, setPipePlatform] = useState("youtube_shorts");

  // Initial load + live persistent Rust event subscription (`studio://job-updated`)
  useEffect(() => {
    api.openfieldCatalog().then(setCatalog).catch(() => {});
    api.openfieldCastList().then(setCast).catch(() => {});
    api
      .openfieldJobsList()
      .then((list) => {
        setJobs(list);
        if (!initialProject && list.length > 0) {
          setSelectedJobId(list[0].id);
        }
      })
      .catch(() => {});
    api.studioListExports().then(setExportsList).catch(() => {});
    api
      .ramBudgetGet()
      .then((b) => {
        setRamSlots(Math.max(6, Math.min(10, b.maxAiAgentSlots || 8)));
        setRamLabel(`${(b.availableRamMb / 1024).toFixed(1)}/${(b.totalRamMb / 1024).toFixed(0)} GB free`);
      })
      .catch(() => {});
    api
      .studioToolchainStatus()
      .then((st) => setBlenderReady(st.blenderAvailable))
      .catch(() => {});
    api
      .atelierBlenderStatus()
      .then((st) => {
        setBlenderStatus(st);
        if (st.installed) setBlenderReady(true);
      })
      .catch(() => {});
    api.autopilotPipelinesList().then(setPipelines).catch(() => {});
    api.socialChannelsList().then(setChannels).catch(() => {});
    api.calendarQueueList().then(setCalendar).catch(() => {});

    let unlisten: (() => void) | null = null;
    listen<StudioJobRecord>("studio://job-updated", (ev) => {
      const updated = ev.payload;
      if (!updated?.id) return;
      setJobs((prev) => {
        const idx = prev.findIndex((j) => j.id === updated.id);
        if (idx >= 0) {
          const next = [...prev];
          next[idx] = updated;
          return next;
        }
        return [updated, ...prev];
      });
      if (updated.status === "done") {
        setSelectedJobId((cur) => cur || updated.id);
        if (updated.musicDataUrl) {
          setCachedMusicUrls((m) => ({ ...m, [updated.musicTrackId]: updated.musicDataUrl! }));
        }
        api.studioListExports().then(setExportsList).catch(() => {});
      }
    })
      .then((fn) => {
        unlisten = fn;
      })
      .catch(() => {});

    return () => {
      if (unlisten) unlisten();
      if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current = null;
      }
    };
  }, []);

  useEffect(() => {
    if (initialProject) {
      setFallbackProject(initialProject);
      setTab("video");
    }
  }, [initialProject]);

  const activeJobs = useMemo(
    () => jobs.filter((j) => j.status === "queued" || j.status === "running"),
    [jobs],
  );

  const selectedJob = useMemo(
    () => jobs.find((j) => j.id === selectedJobId) || jobs[0] || null,
    [jobs, selectedJobId],
  );

  const currentProject: CodeStudioProject | null = selectedJob?.project || fallbackProject;

  const activePreset: OpenFieldPreset = useMemo(() => {
    const list = catalog?.presets || [];
    return (
      list.find((p) => p.id === presetId) || {
        id: "push-in",
        name: "Dolly In",
        category: "camera",
        text: "Slow, steady camera dolly pushing in towards the subject.",
        accentHex: "#10B981",
        secondaryHex: "#064E3B",
      }
    );
  }, [catalog, presetId]);

  const activeMusicTrack: StudioMusicTrackInfo | undefined = useMemo(
    () => catalog?.musicTracks.find((t) => t.id === musicTrackId),
    [catalog, musicTrackId],
  );

  // 6–10 live smoothly moving studio agents (NEVER frozen at 2!)
  const { cursors: liveCursors, agentCount } = useStudioAgentSwarm({
    enabled: showSwarmCursors,
    active: activeJobs.length > 0 || tab === "video" || tab === "director" || tab === "stage",
    desiredCount: ramSlots,
    topic: selectedJob?.title || prompt || "Cinema Short",
    presetName: activePreset.name,
    musicName: activeMusicTrack?.name || "Lo-Fi Rhodes",
    surface: "creator_studio",
  });

  async function auditionMusicTrack(trackId: string) {
    if (playingTrackId === trackId) {
      audioRef.current?.pause();
      setPlayingTrackId(null);
      return;
    }
    try {
      setLoadingTrackId(trackId);
      let url = cachedMusicUrls[trackId];
      if (!url) {
        const rendered = await api.openfieldRenderMusic(trackId, 12);
        url = rendered.dataUrl;
        setCachedMusicUrls((prev) => ({ ...prev, [trackId]: url }));
      }
      if (!audioRef.current) {
        audioRef.current = new Audio();
      }
      audioRef.current.pause();
      audioRef.current.src = url;
      audioRef.current.volume = 0.72;
      audioRef.current.onended = () => setPlayingTrackId(null);
      await audioRef.current.play();
      setPlayingTrackId(trackId);
    } catch (e) {
      toast.error(String(e));
    } finally {
      setLoadingTrackId(null);
    }
  }

  async function handleGenerate(overrides?: Partial<{
    prompt: string;
    mode: string;
    engine: string;
    presetId: string;
    aspectRatio: "16:9" | "9:16" | "1:1";
    musicTrackId: string;
  }>) {
    const finalPrompt = (overrides?.prompt ?? prompt).trim();
    if (!finalPrompt) {
      toast.error("Describe your shot or pick a starter first.");
      return;
    }
    setSubmitting(true);
    try {
      const targetMode =
        overrides?.mode ||
        (tab === "director" ? directorMode : tab === "stage" ? "stage_3d" : videoMode);
      const job = await api.openfieldJobSubmit({
        prompt: finalPrompt,
        mode: targetMode,
        engine: overrides?.engine || (tab === "stage" ? "sculta_3d" : engine),
        presetId: overrides?.presetId || presetId,
        aspectRatio: overrides?.aspectRatio || aspectRatio,
        durationSecs,
        musicTrackId: overrides?.musicTrackId || musicTrackId,
        withSound,
        eraYear: tab === "director" && eraEnabled ? eraYear : 2026,
        speedRamp,
        directorPicks: tab === "director" ? directorPicks : {},
        shots: tab === "director" && directorMode === "director_scene" ? shots : [],
        focalLengthMm,
        startImagePath,
        endImagePath: videoMode === "loop" ? startImagePath : endImagePath,
        renderBlenderHero,
      });
      setSelectedJobId(job.id);
      setJobs((prev) => [job, ...prev.filter((j) => j.id !== job.id)]);
      if (tab === "explore" || tab === "effects") setTab("video");
      toast.success(
        `Queued across ${job.activeAgentCount} studio agents — safe to switch tabs or minimize!`,
      );
    } catch (e) {
      toast.error(String(e));
    } finally {
      setSubmitting(false);
    }
  }

  async function handlePlanShots() {
    if (!prompt.trim()) {
      toast.error("Write a short scene idea first.");
      return;
    }
    setPlanningShots(true);
    try {
      const planned = await api.openfieldPlanShots(prompt, 4);
      setShots(planned);
      toast.success(`Planned ${planned.length} connected director shots.`);
    } catch (e) {
      toast.error(String(e));
    } finally {
      setPlanningShots(false);
    }
  }

  async function handlePickFrame(role: "start" | "end") {
    try {
      const files = await api.pickImageFiles();
      if (files && files[0]) {
        if (role === "start") setStartImagePath(files[0]);
        else setEndImagePath(files[0]);
      }
    } catch {}
  }

  async function handleConnectBlenderBridge() {
    setBlenderBusy(true);
    try {
      await api.atelierBlenderRpc("ping", {});
      const st = await api.atelierBlenderStatus();
      setBlenderStatus(st);
      setBlenderReady(st.installed);
      const hierRes = await api.atelierBlenderRpc("scene_hierarchy", {}).catch(() => ({ objects: [] }));
      setBlenderHierarchy(
        Array.isArray(hierRes.objects)
          ? (hierRes.objects as { name: string; type: string; location?: number[] }[])
          : [],
      );
      toast.success(`Blender ${st.version} supervised IPC bridge connected on port ${st.port}.`);
    } catch (e) {
      toast.error(String(e));
    } finally {
      setBlenderBusy(false);
    }
  }

  async function handleBuildBlenderBridgeScene() {
    setBlenderBusy(true);
    try {
      const res = await api.atelierBlenderRpc("build_cinematic_scene", {
        engine: "BLENDER_EEVEE",
        width: 960,
        height: 540,
        fps: 24,
        frameCount: 48,
        focalLengthMm,
        sunIntensity: blenderSunIntensity,
        exposure: blenderExposure,
      });
      const st = await api.atelierBlenderStatus().catch(() => null);
      if (st) setBlenderStatus(st);
      const bp = String(res.blendPath || st?.blendPath || "");
      if (bp) setBlenderBlendPath(bp);
      const hierRes = await api.atelierBlenderRpc("scene_hierarchy", {}).catch(() => ({ objects: [] }));
      setBlenderHierarchy(
        Array.isArray(hierRes.objects)
          ? (hierRes.objects as { name: string; type: string; location?: number[] }[])
          : [],
      );
      const preview = await api.atelierBlenderRpc("render_preview", {
        width: 960,
        height: 540,
        frame: 24,
      });
      const outPath = String(preview.outputPath || "");
      if (outPath) {
        setBlenderPreviewUrl(`${convertFileSrc(outPath)}?t=${Date.now()}`);
      }
      toast.success("Built genuine 3D Blender scene & captured live viewport preview.");
    } catch (e) {
      toast.error(String(e));
    } finally {
      setBlenderBusy(false);
    }
  }

  async function handleBlenderApplyAndCapture() {
    setBlenderBusy(true);
    try {
      await api.atelierBlenderRpc("set_camera", { focalLengthMm });
      await api.atelierBlenderRpc("set_lighting", {
        sunIntensity: blenderSunIntensity,
        exposure: blenderExposure,
      });
      const preview = await api.atelierBlenderRpc("render_preview", {
        width: 960,
        height: 540,
        frame: 24,
      });
      const outPath = String(preview.outputPath || "");
      if (outPath) {
        setBlenderPreviewUrl(`${convertFileSrc(outPath)}?t=${Date.now()}`);
      }
      const hierRes = await api.atelierBlenderRpc("scene_hierarchy", {}).catch(() => ({ objects: [] }));
      setBlenderHierarchy(
        Array.isArray(hierRes.objects)
          ? (hierRes.objects as { name: string; type: string; location?: number[] }[])
          : [],
      );
      toast.success(`Updated Blender camera (${focalLengthMm}mm) & lighting, captured real preview.`);
    } catch (e) {
      toast.error(String(e));
    } finally {
      setBlenderBusy(false);
    }
  }

  async function handleRenderBlenderNow() {
    setBlenderBusy(true);
    try {
      const out = await api.studioRenderBlender({
        title: selectedJob?.title || prompt.slice(0, 36) || "MarketDesk 3D Stage",
        prompt: prompt || "Hero 3D studio render",
        niche: engine,
        aspectRatio,
        accentHex: activePreset.accentHex,
      });
      if (out.ok) {
        toast.success(`Rendered HD still with ${out.engineUsed} and saved to Library.`);
        api.studioListExports().then(setExportsList).catch(() => {});
      } else {
        toast.error(out.message || "Blender render failed.");
      }
    } catch (e) {
      toast.error(String(e));
    } finally {
      setBlenderBusy(false);
    }
  }

  async function handleSaveCast() {
    if (!newCastHandle.trim() || !newCastName.trim()) {
      toast.error("Enter both a @handle and character name.");
      return;
    }
    try {
      const updated = await api.openfieldCastUpsert({
        id: "",
        handle: newCastHandle.replace(/^@/, "").trim(),
        name: newCastName.trim(),
        kind: newCastKind,
        species: newCastSpecies,
        description: newCastDesc.trim() || `${newCastName.trim()} stylized studio character`,
        accentHex: newCastColor,
        referenceImage: null,
        createdAt: "",
      });
      setCast(updated);
      setNewCastHandle("");
      setNewCastName("");
      setNewCastDesc("");
      toast.success(`Saved @${newCastHandle.replace(/^@/, "")} to your Cast library.`);
    } catch (e) {
      toast.error(String(e));
    }
  }

  async function handleSavePipeline() {
    if (!pipeName.trim() || !pipeTopic.trim()) return;
    try {
      const saved = await api.autopilotPipelineSave({
        id: `pipe_${Date.now()}`,
        name: pipeName.trim(),
        enabled: true,
        sourceMode: "topic",
        topic: pipeTopic.trim(),
        engine,
        outputKind: "video",
        targetPlatforms: [pipePlatform],
        postsPerDay: 1,
        postTimeLocal: "11:00",
        approvalMode: "review",
        commentDmKeyword: "INFO",
        commentDmReply: "Thanks for reaching out! Details sent.",
        evergreenRecycle: true,
        aiEffort: "max",
        lastRunAt: "",
        totalGenerated: 0,
      });
      setPipelines(saved);
      toast.success("Daily Content Autopilot saved.");
    } catch (e) {
      toast.error(String(e));
    }
  }

  function applyGenreDefaults(genreId: string) {
    const defaults = catalog?.genreDefaults[genreId] || {};
    setDirectorPicks((prev) => ({
      ...prev,
      ...defaults,
      genre: genreId,
    }));
  }

  const eraPreview = computeEraPreview(eraYear);
  const filteredPresets = useMemo(() => {
    const all = catalog?.presets || [];
    if (presetCatFilter === "all") return all;
    return all.filter((p) => p.category === presetCatFilter);
  }, [catalog, presetCatFilter]);

  return (
    <div className="flex flex-col h-full min-h-[calc(100vh-52px)] select-none" style={{ color: "var(--text)" }}>
      {/* Atelier Cinema Studio Bar */}
      <header
        className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 px-5 py-3 border-b atelier-glass"
        style={{ borderColor: "var(--border)" }}
      >
        <div className="flex items-center gap-4 min-w-0">
          <div className="flex items-center gap-2 shrink-0">
            <span
              className="h-7 w-7 rounded-lg flex items-center justify-center border"
              style={{
                backgroundColor: "var(--accent-soft)",
                borderColor: "var(--accent-border)",
                color: "var(--accent)",
              }}
            >
              <Clapperboard className="w-4 h-4" />
            </span>
            <div className="leading-tight">
              <div className="text-[13px] font-semibold tracking-tight">Cinema Studio</div>
              <div className="text-[10px]" style={{ color: "var(--text-muted)" }}>
                Atelier Blender &amp; OpenField Engine
              </div>
            </div>
          </div>

          <nav className="flex items-center gap-1 overflow-x-auto no-scrollbar">
            {(
              [
                ["explore", "Explore"],
                ["video", "Video"],
                ["director", "Director"],
                ["stage", "Stage 3D"],
                ["cast", "Cast (@)"],
                ["effects", "Effects"],
                ["music", "Music"],
                ["library", "Library"],
                ["autopilot", "Autopilot"],
              ] as [OpenFieldTab, string][]
            ).map(([id, label]) => (
              <button
                key={id}
                onClick={() => setTab(id)}
                className={`px-3 py-1.5 rounded-lg text-[12px] font-medium transition-all whitespace-nowrap ${
                  tab === id ? "btn-primary" : "nav-item"
                }`}
              >
                {label}
              </button>
            ))}
          </nav>
        </div>

        <div className="flex items-center gap-2">
          {activeJobs.length > 0 && (
            <div
              className="flex items-center gap-2 px-3 py-1 rounded-full text-[11px] font-medium border"
              style={{
                backgroundColor: "var(--accent-soft)",
                borderColor: "var(--accent-border)",
                color: "var(--accent)",
              }}
            >
              <span className="h-2 w-2 rounded-full animate-pulse" style={{ backgroundColor: "var(--accent)" }} />
              <span>{activeJobs.length} running in background</span>
            </div>
          )}

          {(tab === "video" || tab === "director" || tab === "stage") && (
            <button
              type="button"
              onClick={() => setShowHistoryDrawer((v) => !v)}
              className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-medium border transition-colors ${
                showHistoryDrawer ? "btn-primary" : "inset-surface"
              }`}
              title="Toggle Studio Take History"
            >
              <Film className="w-3.5 h-3.5" />
              <span>History ({jobs.length})</span>
            </button>
          )}

          <button
            onClick={() => setShowSwarmCursors((v) => !v)}
            className="flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-medium inset-surface"
            style={{ color: showSwarmCursors && agentCount > 0 ? "var(--accent)" : "var(--text-secondary)" }}
            title="Show real backend crew cursors during active execution"
          >
            <Users className="w-3.5 h-3.5" />
            <span>{agentCount > 0 ? `${agentCount} Active Crew` : "Crew Idle"}</span>
          </button>

          {ramLabel && (
            <span
              className="hidden xl:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full inset-surface text-[11px]"
              style={{ color: "var(--text-secondary)" }}
            >
              <Cpu className="w-3 h-3" />
              {ramLabel}
            </span>
          )}
        </div>
      </header>

      {/* TAB 1: EXPLORE BENTO HUB (OpenField / Higgsfield Editorial Landing) */}
      {tab === "explore" && (
        <div className="p-6 max-w-[1440px] w-full mx-auto space-y-8 overflow-y-auto">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <div className="text-[11px] uppercase tracking-[0.16em] text-emerald-400/90 font-semibold">
                MarketDesk OpenField Studio
              </div>
              <h1 className="text-2xl sm:text-3xl font-semibold tracking-tight text-white mt-1">
                Direct, light, score & film right on your PC.
              </h1>
            </div>
            <button
              onClick={() => setTab("video")}
              className="px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold text-[12.5px] flex items-center gap-2 transition-colors"
            >
              <Sparkles className="w-4 h-4" />
              Open Video Studio
            </button>
          </div>

          {/* 4-Card Higgsfield / OpenField Bento Hero */}
          <div className="grid grid-cols-1 md:grid-cols-12 gap-4">
            <button
              onClick={() => setTab("stage")}
              className="md:col-span-5 group relative h-[270px] rounded-2xl overflow-hidden text-left p-6 border border-white/[0.09] bg-gradient-to-br from-[#16202A] via-[#0E1319] to-[#080A0D] hover:border-emerald-400/40 transition-all"
            >
              <div className="absolute inset-0 bg-[radial-gradient(circle_at_72%_28%,rgba(16,185,129,0.22),transparent_58%)] group-hover:opacity-100 opacity-80 transition-opacity" />
              <div className="relative z-10 h-full flex flex-col justify-between">
                <span className="inline-flex w-fit items-center gap-1.5 px-2.5 py-1 rounded-full bg-white/[0.08] text-[10.5px] font-medium text-emerald-300">
                  <Layers className="w-3 h-3" /> 14mm–85mm Virtual Lens + Blender 5
                </span>
                <div>
                  <div className="text-[40px] leading-none font-black tracking-tight text-white uppercase">
                    STAGE 3D
                  </div>
                  <p className="text-[12.5px] text-slate-300/90 mt-2 max-w-[320px]">
                    Block 3D worlds, pick camera moves, dial focal length and shoot PBR stills or animated cuts.
                  </p>
                </div>
              </div>
            </button>

            <button
              onClick={() => setTab("director")}
              className="md:col-span-4 group relative h-[270px] rounded-2xl overflow-hidden text-left p-6 border border-white/[0.09] bg-gradient-to-br from-[#231914] via-[#13100E] to-[#080A0D] hover:border-amber-400/40 transition-all"
            >
              <div className="absolute inset-0 bg-[radial-gradient(circle_at_78%_24%,rgba(245,158,11,0.22),transparent_58%)]" />
              <div className="relative z-10 h-full flex flex-col justify-between">
                <span className="inline-flex w-fit items-center gap-1.5 px-2.5 py-1 rounded-full bg-white/[0.08] text-[10.5px] font-medium text-amber-300">
                  <Sliders className="w-3 h-3" /> 7 Axes · Era 1960–2026 · Multi-Shot
                </span>
                <div>
                  <div className="text-[38px] leading-none font-black tracking-tight text-white uppercase">
                    DIRECTOR
                  </div>
                  <p className="text-[12.5px] text-slate-300/90 mt-2">
                    Pick Genre, Camera, Light, Film Stock & Speed Ramps — plan multi-shot sequences in one cut.
                  </p>
                </div>
              </div>
            </button>

            <div className="md:col-span-3 flex flex-col gap-4">
              <button
                onClick={() => setTab("video")}
                className="flex-1 group relative rounded-2xl overflow-hidden text-left p-5 border border-white/[0.09] bg-gradient-to-br from-[#131A26] to-[#090B0E] hover:border-sky-400/40 transition-all"
              >
                <div className="text-[10px] uppercase tracking-wider text-sky-400 font-semibold">28 Motion Presets</div>
                <div className="text-2xl font-black tracking-tight text-white uppercase mt-1">VIDEO</div>
                <p className="text-[11.5px] text-slate-400 mt-1">
                  Dolly, Orbit, FPV, VFX, @Cast & background renders.
                </p>
              </button>
              <button
                onClick={() => setTab("music")}
                className="flex-1 group relative rounded-2xl overflow-hidden text-left p-5 border border-white/[0.09] bg-gradient-to-br from-[#1E1424] to-[#090B0E] hover:border-pink-400/40 transition-all"
              >
                <div className="text-[10px] uppercase tracking-wider text-pink-400 font-semibold">8 Free Code Tracks</div>
                <div className="text-2xl font-black tracking-tight text-white uppercase mt-1">MUSIC</div>
                <p className="text-[11.5px] text-slate-400 mt-1">
                  Pure-Rust Lo-Fi, Cinema Strings, Koto & Synthwave beds.
                </p>
              </button>
            </div>
          </div>

          {/* Curated 1-Click Cinema Starters */}
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-[13px] font-semibold uppercase tracking-[0.12em] text-slate-400">
                One-Click Studio Starters
              </h2>
              <button
                onClick={() => setTab("cast")}
                className="text-[12px] text-emerald-400 hover:text-emerald-300 font-medium"
              >
                Manage @Cast ({cast.length}) →
              </button>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
              {QUICK_STARTERS.map((st) => (
                <div
                  key={st.title}
                  className="p-4 rounded-2xl bg-white/[0.025] border border-white/[0.07] hover:border-emerald-400/35 transition-all flex flex-col justify-between gap-3"
                >
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <span className="px-2 py-0.5 rounded-md bg-white/[0.06] text-[10px] font-semibold text-emerald-300">
                        {st.badge}
                      </span>
                      <span className="text-[10.5px] text-slate-500">{st.aspect}</span>
                    </div>
                    <div className="text-[14px] font-semibold text-white mt-2.5">{st.title}</div>
                    <p className="text-[11.5px] text-slate-400 mt-1 line-clamp-3 leading-relaxed">
                      {st.prompt}
                    </p>
                  </div>
                  <button
                    onClick={() => {
                      setPrompt(st.prompt);
                      setEngine(st.engine);
                      setPresetId(st.preset);
                      setAspectRatio(st.aspect as "16:9");
                      setMusicTrackId(st.music);
                      setTab("video");
                      void handleGenerate({
                        prompt: st.prompt,
                        engine: st.engine,
                        presetId: st.preset,
                        aspectRatio: st.aspect as "16:9",
                        musicTrackId: st.music,
                      });
                    }}
                    className="w-full py-2 rounded-xl bg-white/[0.06] hover:bg-emerald-500 hover:text-slate-950 text-[12px] font-semibold text-white transition-colors flex items-center justify-center gap-1.5"
                  >
                    <Play className="w-3.5 h-3.5" /> Film This Now
                  </button>
                </div>
              ))}
            </div>
          </div>

          {/* Recent Studio Takes */}
          {jobs.length > 0 && (
            <div className="space-y-3">
              <h2 className="text-[13px] font-semibold uppercase tracking-[0.12em] text-slate-400">
                Recent Studio Takes ({jobs.length})
              </h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
                {jobs.slice(0, 8).map((j) => (
                  <button
                    key={j.id}
                    onClick={() => {
                      setSelectedJobId(j.id);
                      setTab("video");
                    }}
                    className="p-3.5 rounded-2xl bg-white/[0.025] border border-white/[0.07] hover:border-white/25 text-left transition-all"
                  >
                    <div className="flex items-center justify-between gap-2 text-[10.5px]">
                      <span className="text-emerald-400 font-medium">{j.presetName}</span>
                      <span className="text-slate-500">{j.aspectRatio} · {j.durationSecs}s</span>
                    </div>
                    <div className="text-[13px] font-medium text-white mt-1.5 truncate">{j.title}</div>
                    <div className="text-[11px] text-slate-400 mt-1 truncate">{j.stageLabel}</div>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 2, 3, 4: VIDEO / DIRECTOR / STAGE 3D (OpenField Left Rail + Right Live Stage) */}
      {(tab === "video" || tab === "director" || tab === "stage") && (
        <div className="flex-1 grid grid-cols-1 lg:grid-cols-[360px_minmax(0,1fr)] min-h-0">
          {/* LEFT FILM CONTROL RAIL */}
          <aside className="border-r border-white/[0.08] bg-[#0B0D10]/85 p-4 overflow-y-auto space-y-4">
            {/* Mode Switch */}
            {tab === "video" && (
              <div className="grid grid-cols-3 p-1 rounded-xl bg-white/[0.04] border border-white/[0.06]">
                {(
                  [
                    ["video", "Video"],
                    ["loop", "Loop"],
                    ["image", "HD Frame"],
                  ] as ["video" | "loop" | "image", string][]
                ).map(([m, lbl]) => (
                  <button
                    key={m}
                    onClick={() => setVideoMode(m)}
                    className={`py-1.5 rounded-lg text-[11.5px] font-medium transition-colors ${
                      videoMode === m ? "bg-white/[0.12] text-white" : "text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    {lbl}
                  </button>
                ))}
              </div>
            )}

            {tab === "director" && (
              <div className="grid grid-cols-3 p-1 rounded-xl bg-white/[0.04] border border-white/[0.06]">
                {(
                  [
                    ["director_frame", "Frame"],
                    ["director_shot", "Shot"],
                    ["director_scene", "Multi-Shot"],
                  ] as ["director_frame" | "director_shot" | "director_scene", string][]
                ).map(([m, lbl]) => (
                  <button
                    key={m}
                    onClick={() => setDirectorMode(m)}
                    className={`py-1.5 rounded-lg text-[11.5px] font-medium transition-colors ${
                      directorMode === m ? "bg-white/[0.12] text-white" : "text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    {lbl}
                  </button>
                ))}
              </div>
            )}

            {/* Visual Motion Preset Hero Card (exact OpenField signature control!) */}
            {tab !== "stage" && (
              <div>
                <div className="text-[10.5px] uppercase tracking-wider text-slate-400 font-semibold mb-1.5">
                  Motion Preset
                </div>
                <button
                  onClick={() => setPresetDrawerOpen((v) => !v)}
                  className="w-full relative overflow-hidden rounded-2xl p-3.5 border border-white/[0.12] text-left transition-all hover:border-white/30"
                  style={{
                    background: `linear-gradient(135deg, ${activePreset.accentHex}38 0%, ${activePreset.secondaryHex} 100%)`,
                  }}
                >
                  <div className="flex items-center justify-between gap-2">
                    <div>
                      <div className="text-[16px] font-bold tracking-tight text-white">
                        {activePreset.name}
                      </div>
                      <div className="text-[11px] text-slate-300/90 mt-0.5 capitalize">
                        {activePreset.category} · 28 cinema presets
                      </div>
                    </div>
                    <span className="px-2.5 py-1 rounded-lg bg-black/45 border border-white/15 text-[11px] font-medium text-white flex items-center gap-1">
                      <Wand2 className="w-3 h-3" /> Change
                    </span>
                  </div>
                </button>

                {presetDrawerOpen && (
                  <div className="mt-2 p-2.5 rounded-xl bg-[#0F1217] border border-white/[0.1] space-y-2.5">
                    <div className="flex items-center gap-1 flex-wrap">
                      {(["all", "camera", "epic", "vfx", "mood"] as const).map((cat) => (
                        <button
                          key={cat}
                          onClick={() => setPresetCatFilter(cat)}
                          className={`px-2 py-0.5 rounded-md text-[10.5px] capitalize font-medium ${
                            presetCatFilter === cat
                              ? "bg-emerald-500/20 text-emerald-300"
                              : "text-slate-400 hover:text-white"
                          }`}
                        >
                          {cat}
                        </button>
                      ))}
                    </div>
                    <div className="grid grid-cols-2 gap-1.5 max-h-[210px] overflow-y-auto pr-1">
                      {filteredPresets.map((p) => (
                        <button
                          key={p.id}
                          onClick={() => {
                            setPresetId(p.id);
                            setPresetDrawerOpen(false);
                          }}
                          className={`p-2 rounded-lg text-left border transition-all ${
                            presetId === p.id
                              ? "border-emerald-400/60 bg-emerald-500/15"
                              : "border-white/[0.06] bg-white/[0.025] hover:border-white/20"
                          }`}
                        >
                          <div className="flex items-center gap-1.5">
                            <span
                              className="h-2.5 w-2.5 rounded-full shrink-0"
                              style={{ backgroundColor: p.accentHex }}
                            />
                            <span className="text-[11.5px] font-medium text-white truncate">{p.name}</span>
                          </div>
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Stage 3D Genuine Supervised Blender 5.2 LTS IPC Bridge Controls */}
            {tab === "stage" && (
              <div className="space-y-3 p-3.5 rounded-2xl card-surface">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[11px] font-semibold uppercase tracking-wider" style={{ color: "var(--text-secondary)" }}>
                    Genuine Blender 3D Bridge
                  </span>
                  <span className="text-[10.5px] font-mono" style={{ color: blenderStatus?.running ? "var(--accent)" : "var(--text-muted)" }}>
                    {blenderStatus?.running
                      ? `Connected · ${blenderStatus.version}`
                      : blenderStatus?.installed
                        ? `Ready · ${blenderStatus.version}`
                        : "Blender not detected"}
                  </span>
                </div>

                <div className="grid grid-cols-2 gap-1.5">
                  <button
                    type="button"
                    disabled={blenderBusy}
                    onClick={handleConnectBlenderBridge}
                    className="py-1.5 px-2.5 rounded-lg text-[11px] font-medium btn-secondary"
                  >
                    {blenderStatus?.running ? "Refresh Hierarchy" : "Connect Bridge"}
                  </button>
                  <button
                    type="button"
                    disabled={blenderBusy}
                    onClick={handleBuildBlenderBridgeScene}
                    className="py-1.5 px-2.5 rounded-lg text-[11px] font-semibold btn-primary"
                  >
                    Build 3D Scene
                  </button>
                </div>

                <div className="flex flex-wrap gap-1.5">
                  {STAGE_MOVES.map((m) => (
                    <button
                      key={m.id}
                      onClick={() => setPresetId(m.id)}
                      className={`px-2.5 py-1 rounded-lg text-[11px] font-medium border transition-colors ${
                        presetId === m.id ? "btn-primary" : "inset-surface"
                      }`}
                    >
                      {m.label}
                    </button>
                  ))}
                </div>

                <div className="space-y-2 pt-1">
                  <div>
                    <div className="flex items-center justify-between text-[11px] mb-1">
                      <span style={{ color: "var(--text-secondary)" }}>Lens Focal Length</span>
                      <span className="font-mono font-semibold">{focalLengthMm}mm</span>
                    </div>
                    <input
                      type="range"
                      min={14}
                      max={85}
                      value={focalLengthMm}
                      onChange={(e) => setFocalLengthMm(Number(e.target.value))}
                      className="w-full accent-[var(--accent)]"
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-[11px]">
                    <label className="space-y-0.5">
                      <span style={{ color: "var(--text-muted)" }}>Sun Intensity ({blenderSunIntensity.toFixed(1)})</span>
                      <input
                        type="range"
                        min={0.2}
                        max={8}
                        step={0.1}
                        value={blenderSunIntensity}
                        onChange={(e) => setBlenderSunIntensity(Number(e.target.value))}
                        className="w-full accent-[var(--accent)]"
                      />
                    </label>
                    <label className="space-y-0.5">
                      <span style={{ color: "var(--text-muted)" }}>Exposure ({blenderExposure.toFixed(2)})</span>
                      <input
                        type="range"
                        min={-2}
                        max={2}
                        step={0.05}
                        value={blenderExposure}
                        onChange={(e) => setBlenderExposure(Number(e.target.value))}
                        className="w-full accent-[var(--accent)]"
                      />
                    </label>
                  </div>
                  <div className="grid grid-cols-2 gap-1.5">
                    <button
                      type="button"
                      disabled={blenderBusy}
                      onClick={handleBlenderApplyAndCapture}
                      className="py-1.5 px-2.5 rounded-lg text-[11px] font-medium btn-secondary"
                    >
                      {blenderBusy ? "Capturing..." : "Apply & Capture"}
                    </button>
                    <button
                      type="button"
                      disabled={!blenderBlendPath}
                      onClick={() =>
                        api.atelierBlenderOpenGui(blenderBlendPath).catch((e) => toast.error(String(e)))
                      }
                      className="py-1.5 px-2.5 rounded-lg text-[11px] font-medium btn-secondary disabled:opacity-45"
                    >
                      Open in Blender
                    </button>
                  </div>
                  {blenderHierarchy.length > 0 && (
                    <div className="rounded-lg p-2 inset-surface max-h-[110px] overflow-y-auto space-y-0.5 text-[10.5px] font-mono">
                      <div className="font-sans font-semibold mb-1" style={{ color: "var(--text-secondary)" }}>
                        Scene Objects ({blenderHierarchy.length})
                      </div>
                      {blenderHierarchy.slice(0, 18).map((obj) => (
                        <div key={obj.name} className="flex justify-between gap-2 truncate">
                          <span className="truncate">{obj.name}</span>
                          <span style={{ color: "var(--text-muted)" }}>{obj.type}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Prompt Box + @Cast Chips */}
            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <label className="text-[10.5px] uppercase tracking-wider text-slate-400 font-semibold">
                  Scene Prompt
                </label>
                <span className="text-[10.5px] text-slate-500">Type @ for Cast</span>
              </div>
              <textarea
                rows={4}
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder="Describe who, where, and what happens. Click @Cast pills below to insert characters..."
                className="w-full rounded-xl bg-[#0F1217] border border-white/[0.1] focus:border-emerald-400/60 focus:outline-none px-3 py-2.5 text-[12.5px] text-slate-100 placeholder:text-slate-500 resize-none leading-relaxed"
              />
              {cast.length > 0 && (
                <div className="flex items-center gap-1.5 flex-wrap pt-0.5">
                  {cast.slice(0, 6).map((c) => (
                    <button
                      key={c.id}
                      onClick={() =>
                        setPrompt((prev) =>
                          prev.includes(`@${c.handle}`) ? prev : `@${c.handle} ${prev}`.trim(),
                        )
                      }
                      className="px-2 py-0.5 rounded-full text-[10.5px] font-medium bg-white/[0.05] hover:bg-white/[0.12] border border-white/[0.08] text-slate-200 flex items-center gap-1"
                    >
                      <span
                        className="h-2 w-2 rounded-full"
                        style={{ backgroundColor: c.accentHex }}
                      />
                      @{c.handle}
                    </button>
                  ))}
                </div>
              )}
            </div>

            {/* Start / End Reference Frames */}
            {tab === "video" && (
              <div className="grid grid-cols-2 gap-2">
                <button
                  onClick={() => handlePickFrame("start")}
                  className="px-2.5 py-2 rounded-xl border border-dashed border-white/[0.14] hover:border-emerald-400/45 bg-white/[0.02] text-[11px] text-slate-300 flex items-center justify-center gap-1.5 truncate"
                >
                  <ImageIcon className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                  <span className="truncate">
                    {startImagePath ? startImagePath.split(/[\\/]/).pop() : "Start Frame"}
                  </span>
                </button>
                <button
                  onClick={() => handlePickFrame("end")}
                  className="px-2.5 py-2 rounded-xl border border-dashed border-white/[0.14] hover:border-emerald-400/45 bg-white/[0.02] text-[11px] text-slate-300 flex items-center justify-center gap-1.5 truncate"
                >
                  <ImageIcon className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                  <span className="truncate">
                    {videoMode === "loop"
                      ? "Locked = Start"
                      : endImagePath
                        ? endImagePath.split(/[\\/]/).pop()
                        : "End Frame"}
                  </span>
                </button>
              </div>
            )}

            {/* 7 Director Axes + Era Scrubber + Speed Ramp (Director tab) */}
            {tab === "director" && catalog && (
              <div className="space-y-2.5">
                {catalog.directorAxes.map((axis) => {
                  const picked = directorPicks[axis.id] || "auto";
                  const pickedLabel = axis.options.find((o) => o.id === picked)?.label || "Auto";
                  const isOpen = openAxis === axis.id;
                  return (
                    <div
                      key={axis.id}
                      className="rounded-xl bg-white/[0.025] border border-white/[0.08] overflow-hidden"
                    >
                      <button
                        onClick={() => setOpenAxis(isOpen ? "" : axis.id)}
                        className="w-full px-3 py-2 flex items-center justify-between text-[12px]"
                      >
                        <span className="text-slate-300 font-medium">{axis.label}</span>
                        <span className="flex items-center gap-1.5 text-emerald-300 text-[11px]">
                          {pickedLabel}
                          {isOpen ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                        </span>
                      </button>
                      {isOpen && (
                        <div className="px-2.5 pb-2.5 flex flex-wrap gap-1.5">
                          {axis.options.map((opt) => (
                            <button
                              key={opt.id}
                              onClick={() => {
                                if (axis.id === "genre" && opt.id !== "auto") {
                                  applyGenreDefaults(opt.id);
                                } else {
                                  setDirectorPicks((p) => ({ ...p, [axis.id]: opt.id }));
                                }
                              }}
                              className={`px-2 py-1 rounded-lg text-[11px] font-medium transition-colors ${
                                picked === opt.id
                                  ? "bg-emerald-500 text-slate-950"
                                  : "bg-white/[0.05] text-slate-300 hover:bg-white/[0.1]"
                              }`}
                            >
                              {opt.label}
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  );
                })}

                {/* Era Scrubber 1960–2026 */}
                <div className="p-3 rounded-xl bg-white/[0.025] border border-white/[0.08] space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-[11.5px] font-medium text-slate-200">
                      Film Era ({eraEnabled ? eraYear : "Off"})
                    </span>
                    <button
                      onClick={() => setEraEnabled((v) => !v)}
                      className={`px-2 py-0.5 rounded-md text-[10.5px] font-medium ${
                        eraEnabled ? "bg-amber-500/20 text-amber-300" : "bg-white/[0.06] text-slate-400"
                      }`}
                    >
                      {eraEnabled ? eraPreview.decade : "Disabled"}
                    </button>
                  </div>
                  {eraEnabled && (
                    <>
                      <input
                        type="range"
                        min={1960}
                        max={2026}
                        value={eraYear}
                        onChange={(e) => setEraYear(Number(e.target.value))}
                        className="w-full accent-amber-400"
                      />
                      <div className="text-[10.5px] text-slate-400">
                        {eraPreview.mood} · Grain {eraPreview.grain} · Sat {eraPreview.sat}
                      </div>
                    </>
                  )}
                </div>

                {/* Speed Ramp */}
                <div className="space-y-1.5">
                  <div className="text-[10.5px] uppercase tracking-wider text-slate-400 font-semibold">
                    Speed Ramp
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {catalog.speedRamps.map((r) => (
                      <button
                        key={r.id}
                        onClick={() => setSpeedRamp(r.id)}
                        title={r.note}
                        className={`px-2.5 py-1 rounded-lg text-[11px] font-medium border ${
                          speedRamp === r.id
                            ? "bg-emerald-500/20 border-emerald-400/45 text-emerald-300"
                            : "bg-white/[0.03] border-white/[0.07] text-slate-300"
                        }`}
                      >
                        {r.label}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* Engine, Aspect Ratio, Duration & Real Free Music Track */}
            <div className="space-y-3 pt-1 border-t border-white/[0.06]">
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold">
                    Render Engine
                  </label>
                  <select
                    value={engine}
                    onChange={(e) => setEngine(e.target.value)}
                    className="mt-1 w-full rounded-lg bg-[#0F1217] border border-white/[0.1] px-2.5 py-1.5 text-[11.5px] text-slate-100"
                  >
                    {ENGINES.map((e) => (
                      <option key={e.id} value={e.id}>
                        {e.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold">
                    Aspect & Length
                  </label>
                  <div className="mt-1 flex gap-1">
                    {(["16:9", "9:16", "1:1"] as const).map((ar) => (
                      <button
                        key={ar}
                        onClick={() => setAspectRatio(ar)}
                        className={`flex-1 py-1.5 rounded-lg text-[11px] font-medium border ${
                          aspectRatio === ar
                            ? "bg-white/[0.12] border-white/25 text-white"
                            : "bg-[#0F1217] border-white/[0.08] text-slate-400"
                        }`}
                      >
                        {ar}
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              {/* Unrestricted Custom Duration Pills + Input (2s to 12 hours) */}
              <div className="space-y-1.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[11px]" style={{ color: "var(--text-secondary)" }}>
                    Duration (Unrestricted)
                  </span>
                  <div className="flex items-center gap-1">
                    {[10, 30, 120, 600].map((sec) => (
                      <button
                        key={sec}
                        type="button"
                        onClick={() => setDurationSecs(sec)}
                        className={`px-2 py-0.5 rounded-md text-[10.5px] font-medium ${
                          durationSecs === sec ? "btn-primary" : "inset-surface"
                        }`}
                      >
                        {sec < 60 ? `${sec}s` : `${sec / 60}m`}
                      </button>
                    ))}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <input
                    type="number"
                    min={2}
                    max={43200}
                    value={durationSecs}
                    onChange={(e) => setDurationSecs(Math.max(2, Math.min(43200, Number(e.target.value) || 10)))}
                    className="w-24 rounded-lg px-2.5 py-1 text-[11.5px] font-mono inset-surface"
                  />
                  <span className="text-[10.5px]" style={{ color: "var(--text-muted)" }}>
                    sec ({(durationSecs * 24).toLocaleString()} frames @ 24fps)
                  </span>
                </div>
              </div>

              {/* Free Built-in Procedural Music Track Picker + Live Audition */}
              <div className="p-2.5 rounded-xl bg-white/[0.03] border border-white/[0.08] space-y-2">
                <div className="flex items-center justify-between">
                  <span className="flex items-center gap-1.5 text-[11.5px] font-medium text-slate-200">
                    <Music className="w-3.5 h-3.5 text-emerald-400" />
                    Free Studio Soundtrack
                  </span>
                  <button
                    onClick={() => setWithSound((v) => !v)}
                    className={`px-2 py-0.5 rounded-md text-[10.5px] font-medium flex items-center gap-1 ${
                      withSound ? "bg-emerald-500/20 text-emerald-300" : "bg-white/[0.06] text-slate-400"
                    }`}
                  >
                    {withSound ? <Volume2 className="w-3 h-3" /> : <VolumeX className="w-3 h-3" />}
                    {withSound ? "On" : "Muted"}
                  </button>
                </div>
                {withSound && (
                  <div className="flex items-center gap-1.5">
                    <select
                      value={musicTrackId}
                      onChange={(e) => setMusicTrackId(e.target.value)}
                      className="flex-1 rounded-lg bg-[#0B0D10] border border-white/[0.1] px-2 py-1.5 text-[11.5px] text-slate-100"
                    >
                      {(catalog?.musicTracks || []).map((t) => (
                        <option key={t.id} value={t.id}>
                          {t.name} ({t.bpm} BPM)
                        </option>
                      ))}
                    </select>
                    <button
                      onClick={() => auditionMusicTrack(musicTrackId)}
                      disabled={loadingTrackId === musicTrackId}
                      className="px-2.5 py-1.5 rounded-lg bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-400/35 text-emerald-300 text-[11px] font-medium flex items-center gap-1 shrink-0"
                    >
                      {playingTrackId === musicTrackId ? (
                        <>
                          <Pause className="w-3 h-3" /> Stop
                        </>
                      ) : (
                        <>
                          <Play className="w-3 h-3" /> Play
                        </>
                      )}
                    </button>
                  </div>
                )}
              </div>

              {blenderReady && (
                <label className="flex items-center justify-between text-[11.5px] text-slate-300 cursor-pointer px-1">
                  <span>Also render HD Blender 5 hero still</span>
                  <input
                    type="checkbox"
                    checked={renderBlenderHero}
                    onChange={(e) => setRenderBlenderHero(e.target.checked)}
                    className="accent-emerald-500"
                  />
                </label>
              )}
            </div>

            {/* Primary GENERATE CTA */}
            <div className="space-y-2 pt-1">
              {tab === "director" && directorMode === "director_scene" && (
                <button
                  onClick={handlePlanShots}
                  disabled={planningShots}
                  className="w-full py-2 rounded-xl bg-white/[0.07] hover:bg-white/[0.12] border border-white/[0.1] text-white text-[12px] font-semibold flex items-center justify-center gap-1.5"
                >
                  <Film className="w-3.5 h-3.5" />
                  {planningShots ? "Planning Shot List..." : "Plan 4-Shot Sequence"}
                </button>
              )}
              <button
                onClick={() => handleGenerate()}
                disabled={submitting}
                className="w-full py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 disabled:opacity-60 text-slate-950 font-bold text-[13px] tracking-tight flex items-center justify-center gap-2 shadow-[0_8px_24px_-6px_rgba(16,185,129,0.45)] transition-all"
              >
                <Sparkles className="w-4 h-4" />
                {submitting
                  ? "Starting Background Render..."
                  : tab === "director" && directorMode === "director_scene"
                    ? "Shoot Multi-Shot Cut"
                    : tab === "stage"
                      ? `Film Stage (${focalLengthMm}mm)`
                      : "GENERATE"}
              </button>
              {tab === "stage" && blenderReady && (
                <button
                  onClick={handleRenderBlenderNow}
                  disabled={blenderBusy}
                  className="w-full py-2 rounded-xl bg-white/[0.06] hover:bg-white/[0.11] border border-white/[0.1] text-slate-200 text-[12px] font-medium flex items-center justify-center gap-1.5"
                >
                  <Camera className="w-3.5 h-3.5 text-amber-400" />
                  {blenderBusy ? "Rendering in Blender 5..." : "Render Blender 5 PBR Still"}
                </button>
              )}
            </div>
          </aside>

          {/* RIGHT MAIN CINEMA STAGE & PERSISTENT HISTORY */}
          <section className="p-5 overflow-y-auto space-y-5 min-w-0">
            {/* Multi-Shot Editable Storyboard Strip (Director Multi-Shot Mode) */}
            {tab === "director" && directorMode === "director_scene" && shots.length > 0 && (
              <div className="p-4 rounded-2xl bg-white/[0.025] border border-white/[0.08] space-y-3">
                <div className="flex items-center justify-between">
                  <div className="text-[12px] font-semibold text-white">
                    Director Shot List ({shots.length} cuts · {shots.reduce((s, x) => s + x.seconds, 0)}s)
                  </div>
                  <button
                    onClick={() =>
                      setShots((prev) => [
                        ...prev,
                        {
                          id: `shot_${prev.length + 1}`,
                          framing: "medium",
                          moveId: "push-in",
                          action: "Follow-up hero reaction beat.",
                          seconds: 3,
                          ramp: "linear",
                        },
                      ])
                    }
                    className="px-2.5 py-1 rounded-lg bg-white/[0.06] hover:bg-white/[0.12] text-[11px] text-slate-200 flex items-center gap-1"
                  >
                    <Plus className="w-3 h-3" /> Add Shot
                  </button>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-2.5">
                  {shots.map((sh, i) => (
                    <div
                      key={sh.id}
                      className="p-3 rounded-xl bg-[#0C0F14] border border-white/[0.08] space-y-2"
                    >
                      <div className="flex items-center justify-between text-[11px]">
                        <span className="font-semibold text-emerald-400">Shot {i + 1}</span>
                        <span className="text-slate-400">
                          {sh.framing} · {sh.moveId} · {sh.seconds}s
                        </span>
                      </div>
                      <textarea
                        rows={2}
                        value={sh.action}
                        onChange={(e) =>
                          setShots((prev) =>
                            prev.map((item, idx) =>
                              idx === i ? { ...item, action: e.target.value } : item,
                            ),
                          )
                        }
                        className="w-full rounded-lg bg-black/40 border border-white/[0.07] px-2 py-1.5 text-[11.5px] text-slate-200 resize-none"
                      />
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Active Background Job Status Banner (clear confirmation that tab-switch/X won't kill it!) */}
            {selectedJob && (selectedJob.status === "queued" || selectedJob.status === "running") && (
              <div className="p-3.5 rounded-2xl bg-emerald-500/10 border border-emerald-400/35 flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <RefreshCw className="w-4 h-4 text-emerald-400 animate-spin shrink-0" />
                  <div>
                    <div className="text-[12.5px] font-semibold text-white">
                      {selectedJob.stageLabel} ({selectedJob.progress}%)
                    </div>
                    <div className="text-[11px] text-emerald-200/80">
                      Running safely in the Rust background engine across {selectedJob.activeAgentCount} agents — switching tabs or minimizing will NOT cancel or lose your video.
                    </div>
                  </div>
                </div>
                <div className="w-44 h-1.5 rounded-full bg-black/40 overflow-hidden">
                  <div
                    className="h-full bg-emerald-400 transition-all duration-300"
                    style={{ width: `${selectedJob.progress}%` }}
                  />
                </div>
              </div>
            )}

            {/* Primary Live Cinema Canvas Stage with 6–10 Gliding Specialist Agents */}
            <div className="rounded-2xl border border-white/[0.09] bg-[#0B0E13] overflow-hidden">
              <div className="px-4 py-2.5 border-b border-white/[0.07] flex flex-wrap items-center justify-between gap-2 bg-white/[0.02]">
                <div className="flex items-center gap-2.5 min-w-0">
                  <span className="h-2 w-2 rounded-full bg-emerald-400" />
                  <span className="text-[12.5px] font-semibold text-white truncate">
                    {selectedJob?.title || currentProject?.title || "Live Cinema Stage"}
                  </span>
                  {selectedJob && (
                    <span className="px-2 py-0.5 rounded-md bg-white/[0.06] text-[10.5px] text-slate-300">
                      {selectedJob.presetName} · {selectedJob.focalLengthMm}mm · {selectedJob.aspectRatio}
                    </span>
                  )}
                </div>

                <div className="flex items-center gap-1.5">
                  {selectedJob?.musicDataUrl && (
                    <button
                      onClick={() => auditionMusicTrack(selectedJob.musicTrackId)}
                      className="px-2.5 py-1 rounded-lg bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-400/35 text-emerald-300 text-[11px] font-medium flex items-center gap-1.5"
                    >
                      {playingTrackId === selectedJob.musicTrackId ? (
                        <>
                          <Pause className="w-3 h-3" /> Pause Score
                        </>
                      ) : (
                        <>
                          <Music className="w-3 h-3" /> Play Free Music
                        </>
                      )}
                    </button>
                  )}
                  {selectedJob && (
                    <button
                      onClick={() => setFullscreenJob(selectedJob)}
                      className="px-2.5 py-1 rounded-lg bg-white/[0.06] hover:bg-white/[0.12] text-slate-200 text-[11px] font-medium flex items-center gap-1"
                    >
                      <Maximize2 className="w-3 h-3" /> Cinema Viewer
                    </button>
                  )}
                </div>
              </div>

              <div className="relative p-4 flex justify-center bg-[#07090C]">
                {tab === "stage" && blenderPreviewUrl ? (
                  <div className="w-full max-w-[920px] space-y-2">
                    <div className="flex items-center justify-between text-[11px] text-slate-300 px-1">
                      <span className="inline-flex items-center gap-1.5 font-medium text-emerald-400">
                        <Camera className="w-3.5 h-3.5" />
                        Live Blender {blenderStatus?.version || "5.2"} Viewport Render ({focalLengthMm}mm · Sun {blenderSunIntensity.toFixed(1)})
                      </span>
                      <button
                        type="button"
                        onClick={() => setBlenderPreviewUrl("")}
                        className="text-slate-400 hover:text-white underline"
                      >
                        Switch to Procedural Stage
                      </button>
                    </div>
                    <img
                      src={blenderPreviewUrl}
                      alt="Genuine Blender 3D Viewport Preview"
                      className="w-full max-h-[520px] object-contain rounded-xl border border-white/10 bg-black"
                    />
                  </div>
                ) : currentProject?.sceneProgram ? (
                  <div className="w-full max-w-[920px]">
                    <GenerativeCanvasStage
                      program={currentProject.sceneProgram}
                      externalCursors={liveCursors}
                      showTimeline
                      onOpenFullscreen={selectedJob ? () => setFullscreenJob(selectedJob) : undefined}
                      onExported={(savedPath) => {
                        toast.success(`Exported & saved to Library: ${savedPath.split(/[\\/]/).pop()}`);
                        api.studioListExports().then(setExportsList).catch(() => {});
                      }}
                    />
                  </div>
                ) : (
                  <div className="py-20 text-center space-y-3 max-w-md">
                    <div className="mx-auto h-12 w-12 rounded-2xl bg-emerald-500/10 border border-emerald-400/30 flex items-center justify-center text-emerald-400">
                      <Clapperboard className="w-6 h-6" />
                    </div>
                    <div className="text-[15px] font-semibold text-white">
                      Your Cinema Stage is ready
                    </div>
                    <p className="text-[12px] text-slate-400 leading-relaxed">
                      Pick a Motion Preset on the left, build a live Blender 3D scene in Stage 3D, or launch a full checkpointed production in Active Productions.
                    </p>
                  </div>
                )}
              </div>
            </div>

            {/* Persistent Take History Grid — Hidden by default so Viewport stays maximal; toggle via History button */}
            {showHistoryDrawer && (
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-[12px] font-semibold uppercase tracking-[0.12em] text-slate-400">
                  Studio History ({jobs.length} saved takes)
                </h3>
                <span className="text-[11px] text-slate-500">
                  Persisted automatically across tab switches & restarts
                </span>
              </div>

              {jobs.length === 0 ? (
                <div className="p-6 rounded-2xl border border-dashed border-white/[0.08] text-center text-[12px] text-slate-500">
                  No studio takes yet — hit GENERATE on the left to create your first film with free music.
                </div>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-3">
                  {jobs.map((j) => {
                    const isSelected = selectedJob?.id === j.id;
                    return (
                      <div
                        key={j.id}
                        onClick={() => setSelectedJobId(j.id)}
                        className={`group p-3.5 rounded-2xl border cursor-pointer transition-all ${
                          isSelected
                            ? "bg-emerald-500/[0.08] border-emerald-400/50"
                            : "bg-white/[0.025] border-white/[0.07] hover:border-white/20"
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2 text-[10.5px]">
                          <span
                            className={`px-2 py-0.5 rounded-md font-medium ${
                              j.status === "done"
                                ? "bg-emerald-500/15 text-emerald-300"
                                : j.status === "error"
                                  ? "bg-rose-500/15 text-rose-300"
                                  : "bg-amber-500/15 text-amber-300"
                            }`}
                          >
                            {j.status === "done" ? j.presetName : `${j.progress}% · ${j.status}`}
                          </span>
                          <div className="flex items-center gap-1.5 text-slate-500">
                            <span>{j.aspectRatio} · {j.durationSecs}s</span>
                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                api.openfieldJobDelete(j.id).then(setJobs).catch(() => {});
                              }}
                              className="opacity-0 group-hover:opacity-100 hover:text-rose-400 transition-opacity p-0.5"
                              title="Delete take"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        </div>
                        <div className="text-[13px] font-semibold text-white mt-2 truncate">{j.title}</div>
                        <p className="text-[11px] text-slate-400 mt-1 line-clamp-2">{j.stageLabel}</p>
                        <div className="mt-2.5 flex items-center justify-between text-[10.5px] text-slate-500">
                          <span>{j.engine.replace("_", " ")} · {j.musicTrackId.replace("_", " ")}</span>
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              setSelectedJobId(j.id);
                              setFullscreenJob(j);
                            }}
                            className="text-emerald-400 hover:text-emerald-300 font-medium"
                          >
                            Inspect →
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
            )}
          </section>
        </div>
      )}

      {/* TAB 5: CAST (@MENTION CHARACTERS, PROPS & PLACES) */}
      {tab === "cast" && (
        <div className="p-6 max-w-[1280px] w-full mx-auto grid grid-cols-1 lg:grid-cols-[360px_1fr] gap-6 overflow-y-auto">
          <div className="p-5 rounded-2xl bg-white/[0.025] border border-white/[0.08] space-y-3 h-fit">
            <h2 className="text-[15px] font-semibold text-white">Create @Cast Member</h2>
            <p className="text-[11.5px] text-slate-400">
              Save characters, props, or locations once — mention <code className="text-emerald-300">@Handle</code> in any Video or Director prompt to keep visual continuity automatically.
            </p>
            <input
              value={newCastHandle}
              onChange={(e) => setNewCastHandle(e.target.value)}
              placeholder="@Handle (e.g. Samurai)"
              className="w-full rounded-xl bg-[#0D1015] border border-white/[0.1] px-3 py-2 text-[12.5px] text-white"
            />
            <input
              value={newCastName}
              onChange={(e) => setNewCastName(e.target.value)}
              placeholder="Display Name (e.g. Kenji the Ronin)"
              className="w-full rounded-xl bg-[#0D1015] border border-white/[0.1] px-3 py-2 text-[12.5px] text-white"
            />
            <div className="grid grid-cols-2 gap-2">
              <select
                value={newCastKind}
                onChange={(e) => setNewCastKind(e.target.value as "character" | "prop" | "place")}
                className="rounded-xl bg-[#0D1015] border border-white/[0.1] px-2.5 py-2 text-[12px] text-white"
              >
                <option value="character">Character</option>
                <option value="prop">Prop</option>
                <option value="place">Location / Set</option>
              </select>
              <select
                value={newCastSpecies}
                onChange={(e) => setNewCastSpecies(e.target.value)}
                className="rounded-xl bg-[#0D1015] border border-white/[0.1] px-2.5 py-2 text-[12px] text-white"
              >
                <option value="warrior">Warrior / Anime</option>
                <option value="human">Human</option>
                <option value="cat">Cartoon Cat</option>
                <option value="dog">Cartoon Dog</option>
                <option value="bear">Cartoon Bear</option>
                <option value="robot">Cute Robot</option>
                <option value="object">3D Product</option>
              </select>
            </div>
            <textarea
              rows={3}
              value={newCastDesc}
              onChange={(e) => setNewCastDesc(e.target.value)}
              placeholder="Visual appearance, wardrobe, signature props & lighting notes..."
              className="w-full rounded-xl bg-[#0D1015] border border-white/[0.1] px-3 py-2 text-[12px] text-white resize-none"
            />
            <div className="flex items-center justify-between">
              <span className="text-[11.5px] text-slate-400">Signature Accent</span>
              <input
                type="color"
                value={newCastColor}
                onChange={(e) => setNewCastColor(e.target.value)}
                className="h-7 w-12 rounded cursor-pointer bg-transparent"
              />
            </div>
            <button
              onClick={handleSaveCast}
              className="w-full py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold text-[12.5px]"
            >
              Save to Cast
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 h-fit">
            {cast.map((m) => (
              <div
                key={m.id}
                className="p-4 rounded-2xl bg-white/[0.025] border border-white/[0.08] flex flex-col justify-between gap-3"
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold text-white"
                      style={{ backgroundColor: m.accentHex }}
                    >
                      @{m.handle}
                    </span>
                    <button
                      onClick={() => api.openfieldCastDelete(m.id).then(setCast).catch(() => {})}
                      className="text-slate-500 hover:text-rose-400 p-1"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                  <div className="text-[14px] font-semibold text-white mt-2">{m.name}</div>
                  <div className="text-[10.5px] uppercase tracking-wider text-slate-500 mt-0.5">
                    {m.kind} · {m.species}
                  </div>
                  <p className="text-[12px] text-slate-300 mt-2 leading-relaxed">{m.description}</p>
                </div>
                <button
                  onClick={() => {
                    setPrompt(`@${m.handle} steps into the spotlight with dramatic studio rim lighting`);
                    setTab("video");
                  }}
                  className="w-full py-1.5 rounded-lg bg-white/[0.06] hover:bg-white/[0.12] text-[11.5px] font-medium text-emerald-300"
                >
                  Use @{m.handle} in Video Studio →
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 6: EFFECTS (ALL 28 OPENFIELD CAMERA & VFX MOTION PRESETS) */}
      {tab === "effects" && catalog && (
        <div className="p-6 max-w-[1440px] w-full mx-auto space-y-5 overflow-y-auto">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-xl font-semibold text-white">28 Motion & VFX Presets</h2>
              <p className="text-[12px] text-slate-400">
                Click any OpenField camera move, epic stunt, particle VFX, or cinema mood to arm it instantly.
              </p>
            </div>
            <div className="flex gap-1.5">
              {(["all", "camera", "epic", "vfx", "mood"] as const).map((cat) => (
                <button
                  key={cat}
                  onClick={() => setPresetCatFilter(cat)}
                  className={`px-3 py-1.5 rounded-lg text-[11.5px] font-medium capitalize ${
                    presetCatFilter === cat
                      ? "bg-emerald-500 text-slate-950"
                      : "bg-white/[0.05] text-slate-300 hover:bg-white/[0.1]"
                  }`}
                >
                  {cat}
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3.5">
            {filteredPresets.map((p) => (
              <button
                key={p.id}
                onClick={() => {
                  setPresetId(p.id);
                  setTab("video");
                  toast.success(`Armed '${p.name}' motion preset.`);
                }}
                className="group relative h-[142px] rounded-2xl p-4 border border-white/[0.09] hover:border-white/30 text-left flex flex-col justify-between overflow-hidden transition-all"
                style={{
                  background: `linear-gradient(135deg, ${p.accentHex}34 0%, ${p.secondaryHex} 100%)`,
                }}
              >
                <span className="w-fit px-2 py-0.5 rounded-md bg-black/40 text-[10px] uppercase tracking-wider text-slate-200 font-semibold">
                  {p.category}
                </span>
                <div>
                  <div className="text-[16px] font-bold text-white">{p.name}</div>
                  <p className="text-[11px] text-slate-200/80 line-clamp-2 mt-1">
                    {p.text || "Free natural motion guided entirely by your prompt."}
                  </p>
                </div>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* TAB 7: PURE-RUST ROYALTY-FREE PROCEDURAL MUSIC STUDIO */}
      {tab === "music" && catalog && (
        <div className="p-6 max-w-[1280px] w-full mx-auto space-y-5 overflow-y-auto">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-xl font-semibold text-white">Royalty-Free Pure-Code Music Studio</h2>
              <p className="text-[12px] text-slate-400">
                8 original multi-instrument compositions synthesized directly in Rust (chords, Rhodes, strings, koto, bass & drums) — 100% free, zero copyright claims, auto-mixed into your studio videos.
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {catalog.musicTracks.map((tr) => {
              const isPlaying = playingTrackId === tr.id;
              const isSelected = musicTrackId === tr.id;
              return (
                <div
                  key={tr.id}
                  className={`p-4 rounded-2xl border transition-all flex items-center justify-between gap-4 ${
                    isSelected
                      ? "bg-emerald-500/[0.08] border-emerald-400/45"
                      : "bg-white/[0.025] border-white/[0.08]"
                  }`}
                >
                  <div className="min-w-0 space-y-1">
                    <div className="flex items-center gap-2">
                      <span
                        className="h-2.5 w-2.5 rounded-full shrink-0"
                        style={{ backgroundColor: tr.accentHex }}
                      />
                      <span className="text-[14px] font-semibold text-white truncate">{tr.name}</span>
                      <span className="px-2 py-0.5 rounded-md bg-white/[0.06] text-[10px] text-slate-300">
                        {tr.genre} · {tr.bpm} BPM
                      </span>
                    </div>
                    <p className="text-[11.5px] text-slate-400 leading-relaxed">{tr.description}</p>
                  </div>

                  <div className="flex items-center gap-2 shrink-0">
                    <button
                      onClick={() => auditionMusicTrack(tr.id)}
                      disabled={loadingTrackId === tr.id}
                      className="px-3 py-2 rounded-xl bg-white/[0.08] hover:bg-white/[0.15] text-white text-[12px] font-medium flex items-center gap-1.5"
                    >
                      {isPlaying ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
                      {loadingTrackId === tr.id ? "Synth..." : isPlaying ? "Stop" : "Play"}
                    </button>
                    <button
                      onClick={() => {
                        setMusicTrackId(tr.id);
                        setWithSound(true);
                        toast.success(`Selected '${tr.name}' for your next video.`);
                      }}
                      className={`px-3 py-2 rounded-xl text-[12px] font-semibold ${
                        isSelected
                          ? "bg-emerald-500 text-slate-950"
                          : "bg-emerald-500/15 text-emerald-300 hover:bg-emerald-500/25"
                      }`}
                    >
                      {isSelected ? <Check className="w-4 h-4" /> : "Use"}
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* TAB 8: EXPORTED LIBRARY */}
      {tab === "library" && (
        <div className="p-6 max-w-[1280px] w-full mx-auto space-y-4 overflow-y-auto">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-xl font-semibold text-white">Creator Library ({exportsList.length})</h2>
              <p className="text-[12px] text-slate-400">
                Every exported MP4, WebM, HD PNG poster, and Blender 5 render saved locally on your PC.
              </p>
            </div>
            <button
              onClick={() => api.studioListExports().then(setExportsList).catch(() => {})}
              className="px-3 py-1.5 rounded-lg bg-white/[0.06] hover:bg-white/[0.1] text-[12px] text-slate-200 flex items-center gap-1.5"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Refresh
            </button>
          </div>

          {exportsList.length === 0 ? (
            <div className="p-10 rounded-2xl border border-dashed border-white/[0.08] text-center text-[12.5px] text-slate-500">
              No exported files yet. Generate a video in Video Studio and click Export MP4 or Render Blender Still.
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3.5">
              {exportsList.map((f) => (
                <div
                  key={f.path}
                  className="p-4 rounded-2xl bg-white/[0.025] border border-white/[0.08] flex items-center justify-between gap-3"
                >
                  <div className="min-w-0">
                    <div className="text-[13px] font-medium text-white truncate">{f.name}</div>
                    <div className="text-[11px] text-slate-400 mt-0.5">
                      {f.ext.toUpperCase()} · {(f.sizeBytes / 1024).toFixed(0)} KB · {f.provenanceLabel}
                    </div>
                  </div>
                  <button
                    onClick={() =>
                      api
                        .studioDeleteExport(f.path)
                        .then(() => api.studioListExports().then(setExportsList))
                        .catch((e) => toast.error(String(e)))
                    }
                    className="p-2 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-rose-500/10"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* TAB 9: DAILY CONTENT AUTOPILOT */}
      {tab === "autopilot" && (
        <div className="p-6 max-w-[1280px] w-full mx-auto grid grid-cols-1 lg:grid-cols-[360px_1fr] gap-6 overflow-y-auto">
          <div className="p-5 rounded-2xl bg-white/[0.025] border border-white/[0.08] space-y-3 h-fit">
            <div className="flex items-center gap-2 text-emerald-400 text-[12px] font-semibold">
              <Flame className="w-4 h-4" /> Daily Content Autopilot
            </div>
            <input
              value={pipeName}
              onChange={(e) => setPipeName(e.target.value)}
              placeholder="Pipeline name"
              className="w-full rounded-xl bg-[#0D1015] border border-white/[0.1] px-3 py-2 text-[12.5px] text-white"
            />
            <textarea
              rows={3}
              value={pipeTopic}
              onChange={(e) => setPipeTopic(e.target.value)}
              placeholder="Daily theme or niche..."
              className="w-full rounded-xl bg-[#0D1015] border border-white/[0.1] px-3 py-2 text-[12px] text-white resize-none"
            />
            <select
              value={pipePlatform}
              onChange={(e) => setPipePlatform(e.target.value)}
              className="w-full rounded-xl bg-[#0D1015] border border-white/[0.1] px-3 py-2 text-[12px] text-white"
            >
              <option value="youtube_shorts">YouTube Shorts</option>
              <option value="instagram">Instagram Reels</option>
              <option value="tiktok">TikTok</option>
              <option value="facebook_page">Facebook Reels & Pages</option>
              <option value="x">X (Twitter)</option>
            </select>
            <button
              onClick={handleSavePipeline}
              className="w-full py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold text-[12.5px]"
            >
              Save Daily Autopilot
            </button>
            <div className="text-[11px] text-slate-500">
              Connected social channels: {channels.length} · Scheduled calendar items: {calendar.length}
            </div>
          </div>

          <div className="space-y-3">
            {pipelines.length === 0 ? (
              <div className="p-8 rounded-2xl border border-dashed border-white/[0.08] text-center text-[12px] text-slate-500">
                No daily autopilot pipelines yet. Create one on the left to auto-generate daily videos & free music on schedule.
              </div>
            ) : (
              pipelines.map((p) => (
                <div
                  key={p.id}
                  className="p-4 rounded-2xl bg-white/[0.025] border border-white/[0.08] flex items-center justify-between gap-4"
                >
                  <div>
                    <div className="text-[14px] font-semibold text-white">{p.name}</div>
                    <p className="text-[12px] text-slate-400 mt-0.5">{p.topic}</p>
                    <div className="text-[11px] text-emerald-400 mt-1">
                      {p.targetPlatforms.join(", ")} · {p.postsPerDay}/day at {p.postTimeLocal}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() =>
                        api
                          .autopilotScheduleWeek(p.id)
                          .then((c) => {
                            setCalendar(c);
                            toast.success("Scheduled 7 days of studio posts.");
                          })
                          .catch((e) => toast.error(String(e)))
                      }
                      className="px-3 py-1.5 rounded-lg bg-emerald-500/15 text-emerald-300 text-[11.5px] font-medium"
                    >
                      Schedule 7 Days
                    </button>
                    <button
                      onClick={() => api.autopilotPipelineDelete(p.id).then(setPipelines).catch(() => {})}
                      className="p-2 text-slate-400 hover:text-rose-400"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* OPENFIELD FULLSCREEN CINEMA VIEWER MODAL (matching director-scene.png right-side inspector!) */}
      {fullscreenJob && (
        <div className="fixed inset-0 z-50 bg-black/92 backdrop-blur-xl flex flex-col lg:flex-row">
          <div className="flex-1 flex flex-col items-center justify-center p-6 relative min-w-0">
            <button
              onClick={() => setFullscreenJob(null)}
              className="absolute top-4 left-4 px-3 py-1.5 rounded-xl bg-white/[0.08] hover:bg-white/[0.15] text-white text-[12px] font-medium flex items-center gap-1.5"
            >
              <X className="w-4 h-4" /> Close Viewer
            </button>
            {fullscreenJob.project?.sceneProgram && (
              <div className="w-full max-w-[920px]">
                <GenerativeCanvasStage
                  program={fullscreenJob.project.sceneProgram}
                  externalCursors={liveCursors}
                  showTimeline
                />
              </div>
            )}
          </div>

          <aside className="w-full lg:w-[340px] border-l border-white/[0.09] bg-[#0B0D10] p-5 overflow-y-auto space-y-4">
            <div>
              <div className="text-[10.5px] uppercase tracking-wider text-emerald-400 font-semibold">
                {fullscreenJob.presetName} · {fullscreenJob.aspectRatio} · {fullscreenJob.durationSecs}s
              </div>
              <h3 className="text-[16px] font-semibold text-white mt-1">{fullscreenJob.title}</h3>
              <div className="text-[11px] text-slate-500 mt-1">{fullscreenJob.provenanceLabel}</div>
            </div>

            <div className="p-3 rounded-xl bg-white/[0.03] border border-white/[0.07] space-y-1.5">
              <div className="text-[10.5px] uppercase tracking-wider text-slate-400 font-semibold">
                Compiled Direction
              </div>
              <p className="text-[11.5px] text-slate-300 leading-relaxed">
                {fullscreenJob.compiledPrompt}
              </p>
            </div>

            <div className="grid grid-cols-2 gap-2 text-[11.5px]">
              <div className="p-2.5 rounded-xl bg-white/[0.03] border border-white/[0.07]">
                <div className="text-slate-500 text-[10px]">Lens</div>
                <div className="text-white font-semibold mt-0.5">{fullscreenJob.focalLengthMm}mm</div>
              </div>
              <div className="p-2.5 rounded-xl bg-white/[0.03] border border-white/[0.07]">
                <div className="text-slate-500 text-[10px]">Speed Ramp</div>
                <div className="text-white font-semibold mt-0.5 capitalize">{fullscreenJob.speedRamp}</div>
              </div>
              <div className="p-2.5 rounded-xl bg-white/[0.03] border border-white/[0.07]">
                <div className="text-slate-500 text-[10px]">Soundtrack</div>
                <div className="text-white font-semibold mt-0.5 truncate">
                  {fullscreenJob.musicTrackId.replace("_", " ")}
                </div>
              </div>
              <div className="p-2.5 rounded-xl bg-white/[0.03] border border-white/[0.07]">
                <div className="text-slate-500 text-[10px]">Agents Used</div>
                <div className="text-emerald-300 font-semibold mt-0.5">
                  {fullscreenJob.activeAgentCount} Specialists
                </div>
              </div>
            </div>

            {fullscreenJob.shots.length > 0 && (
              <div className="space-y-1.5">
                <div className="text-[10.5px] uppercase tracking-wider text-slate-400 font-semibold">
                  Shot Breakdown ({fullscreenJob.shots.length})
                </div>
                {fullscreenJob.shots.map((s, idx) => (
                  <div
                    key={s.id}
                    className="p-2.5 rounded-lg bg-white/[0.025] border border-white/[0.06] text-[11px]"
                  >
                    <div className="text-emerald-400 font-medium">
                      Shot {idx + 1} · {s.framing} · {s.moveId} ({s.seconds}s)
                    </div>
                    <div className="text-slate-300 mt-0.5">{s.action}</div>
                  </div>
                ))}
              </div>
            )}

            <div className="space-y-2 pt-2">
              {fullscreenJob.musicDataUrl && (
                <button
                  onClick={() => auditionMusicTrack(fullscreenJob.musicTrackId)}
                  className="w-full py-2 rounded-xl bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-400/35 text-emerald-300 text-[12px] font-medium flex items-center justify-center gap-1.5"
                >
                  <Music className="w-3.5 h-3.5" />
                  {playingTrackId === fullscreenJob.musicTrackId ? "Pause Free Soundtrack" : "Play Free Soundtrack"}
                </button>
              )}
              <button
                onClick={() => {
                  setPrompt(fullscreenJob.prompt);
                  setPresetId(fullscreenJob.presetId);
                  setEngine(fullscreenJob.engine);
                  setFullscreenJob(null);
                  setTab("video");
                  toast.success("Loaded settings into Video Studio — tweak or hit GENERATE.");
                }}
                className="w-full py-2 rounded-xl bg-white/[0.08] hover:bg-white/[0.14] text-white text-[12px] font-semibold flex items-center justify-center gap-1.5"
              >
                <RefreshCw className="w-3.5 h-3.5" /> Recreate / Remix
              </button>
              {fullscreenJob.blenderStillPath && (
                <div className="p-2.5 rounded-xl bg-amber-500/10 border border-amber-400/30 text-[11px] text-amber-200 flex items-center gap-2">
                  <Download className="w-3.5 h-3.5 shrink-0" />
                  <span className="truncate">Blender Still: {fullscreenJob.blenderStillPath.split(/[\\/]/).pop()}</span>
                </div>
              )}
            </div>
          </aside>
        </div>
      )}
    </div>
  );
}
