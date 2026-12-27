import { useEffect, useMemo, useRef, useState } from "react";
import { listen } from "@tauri-apps/api/event";
import {
  AlertCircle,
  ArrowUpRight,
  Bot,
  Brain,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Copy,
  Film,
  Image as ImageIcon,
  ListChecks,
  Mic,
  MicOff,
  Monitor,
  Music,
  PanelRight,
  Paperclip,
  Phone,
  PhoneOff,
  Pin,
  Play,
  Plus,
  RefreshCw,
  Search,
  Send,
  Sparkles,
  Square,
  Trash2,
  Volume2,
  VolumeX,
  Wrench,
  X,
} from "lucide-react";
import {
  api,
  type AgenticPlanSpec,
  type AriaToolSpec,
  type AriaTurnStepEvent,
  type AssistantThreadSummary,
  type AudioInspectionReport,
  type CliEngineStatus,
  type CliModelInfo,
  type CodeStudioProject,
  type ComputerUseRunReport,
  type ContextUsageTelemetry,
  type CreativeDirectionPrompt,
  type PinterestVisualPin,
  type SceneProgramV2,
  type SwarmCursorEvent,
  type ThreadMessage,
  type VideoInspectionReport,
} from "../ipc";
import { RichMessage } from "./ui/RichMessage";
import { AgentCursorStage } from "./AgentCursorStage";
import { AriaContextInspector } from "./AriaContextInspector";
import { CreativeDirectionCard } from "./CreativeDirectionCard";
import { CodeMediaRenderer } from "./CodeMediaRenderer";
import { GenerativeCanvasStage } from "./GenerativeCanvasStage";
import { SkydiveControlHud } from "./SkydiveControlHud";
import { useStudioAgentSwarm } from "../hooks/useStudioAgentSwarm";
import { ariaAudio } from "../lib/audioPlayer";
import { VoiceCallController, type VoiceCallPhase } from "../lib/voiceCallClient";
import { toast } from "./ui/Toaster";

type TurnResponse = Awaited<ReturnType<typeof api.deskpilotSendTurn>>;
type PendingPlan = NonNullable<TurnResponse["pendingPlan"]>;
type AgentMode = "chat" | "plan" | "autonomous";
type VoiceMode = "off" | "smart" | "call";

interface ChatEntry {
  id: string;
  role: "user" | "assistant";
  text: string;
  timestamp: string;
  pinned?: boolean;
  usedModel?: string;
  usedEffort?: string;
  thinkingSummary?: string | null;
  activeParent?: string;
  backupPromoted?: boolean;
  toolTrace?: TurnResponse["toolTrace"];
  pendingPlan?: PendingPlan | null;
  agenticPlan?: AgenticPlanSpec | null;
  computerUseReport?: ComputerUseRunReport | null;
  pinterestPins?: PinterestVisualPin[];
  uiaWindowTitle?: string | null;
  screenPreviewDataUrl?: string | null;
  studioProject?: CodeStudioProject | null;
  sceneProgram?: SceneProgramV2 | null;
  videoReport?: VideoInspectionReport | null;
  audioReport?: AudioInspectionReport | null;
  blenderPreviewDataUrl?: string | null;
  blenderOutputPath?: string | null;
  spokenSummary?: string;
  usedProvider?: string;
  creativeQuestions?: CreativeDirectionPrompt | null;
  contextUsage?: ContextUsageTelemetry | null;
  studioJobId?: string | null;
}

function isDesktopControlPrompt(text: string, mode: AgentMode): boolean {
  if (mode !== "autonomous") return false;
  const l = text.trim().toLowerCase();
  // Never trigger Desktop Operator HUD on creative, studio, web, or slash commands!
  if (
    l.startsWith("/cartoon") ||
    l.startsWith("/3d") ||
    l.startsWith("/anime") ||
    l.startsWith("/video") ||
    l.startsWith("/blender") ||
    l.startsWith("/image") ||
    l.startsWith("/pixel") ||
    l.startsWith("/motion") ||
    l.startsWith("/web") ||
    l.startsWith("/pinterest") ||
    l.startsWith("/tools") ||
    l.startsWith("/score") ||
    l.startsWith("/stats") ||
    l.includes("cartoon") ||
    l.includes("video") ||
    l.includes("3d") ||
    l.includes("blender") ||
    l.includes("[specs:")
  ) {
    return false;
  }
  return (
    l.startsWith("/pc") ||
    l.includes("screen") ||
    l.includes("click") ||
    l.includes("open ") ||
    l.includes("desktop") ||
    l.includes("window") ||
    l.includes("type ") ||
    l.includes("browser")
  );
}

const SLASH_COMMANDS = [
  { cmd: "/cartoon ", label: "Create 3D inked cartoon story", hint: "3D Cartoon" },
  { cmd: "/3d ", label: "Build Sculta PBR 3D showcase", hint: "Sculta 3D" },
  { cmd: "/blender ", label: "Render HD still in local Blender", hint: "Blender 3D" },
  { cmd: "/pixel ", label: "Create lit PixelCore art scene", hint: "PixelCore" },
  { cmd: "/video ", label: "Create motion explainer video", hint: "Live Canvas" },
  { cmd: "/anime ", label: "Create anime warrior / comic short", hint: "Comic Ink" },
  { cmd: "/image ", label: "Design editorial HD poster", hint: "HD PNG" },
  { cmd: "/web ", label: "Search live web facts & research", hint: "Live Web" },
  { cmd: "/pinterest ", label: "Find visual inspiration & palettes", hint: "Pinterest" },
  { cmd: "/windows", label: "List my open desktop apps", hint: "Windows" },
  { cmd: "/pc ", label: "Run guarded Skydive desktop action", hint: "Windows UIA" },
  { cmd: "/plan ", label: "Draft a structured multi-step plan", hint: "Agentic Plan" },
  { cmd: "/score ", label: "Score listing title | desc | price", hint: "Copy Lab" },
  { cmd: "/50x ", label: "Plan 50x sharded Marketplace listings", hint: "Commerce" },
  { cmd: "/tools", label: "Show all live Aria tools & engines", hint: "Toolbox" },
  { cmd: "/stats", label: "Show my 30-day results", hint: "Analytics" },
];

const TOOL_CATEGORY_LABELS: { id: string; label: string }[] = [
  { id: "all", label: "All" },
  { id: "studio", label: "Studio & 3D" },
  { id: "research", label: "Web Research" },
  { id: "desktop", label: "Desktop & Files" },
  { id: "growth", label: "Autopilot & Growth" },
  { id: "commerce", label: "Commerce" },
  { id: "system", label: "System" },
];

const EFFORT_LABELS: Record<string, string> = {
  low: "Low",
  medium: "Medium",
  high: "High",
  xhigh: "XHigh",
  max: "Max",
};

function pickHighestOrSavedEffort(
  model: CliModelInfo | undefined,
  savedMap: Record<string, string>,
  fallbackSaved?: string,
): string {
  if (!model) return fallbackSaved || "";
  const effs = model.supportedEfforts || [];
  if (effs.length === 0) return "";
  const perModel = savedMap[model.id];
  if (perModel && effs.includes(perModel)) return perModel;
  // Always default to MAX available thinking depth for every model!
  return effs[effs.length - 1] || model.defaultEffort || "";
}

interface DeskPilotPanelProps {
  embedded?: boolean;
  userName?: string;
  onClose?: () => void;
  onLaunched?: () => void;
  onOpenInCreatorStudio?: (proj: CodeStudioProject) => void;
}

export function DeskPilotPanel({
  embedded = false,
  userName = "",
  onClose,
  onLaunched,
  onOpenInCreatorStudio,
}: DeskPilotPanelProps) {
  const [messages, setMessages] = useState<ChatEntry[]>([]);
  const [threads, setThreads] = useState<AssistantThreadSummary[]>([]);
  const [activeThreadId, setActiveThreadId] = useState<string>(() => `th_${Date.now()}`);
  const [showThreadsRail, setShowThreadsRail] = useState(embedded);
  const [threadSearch, setThreadSearch] = useState("");
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);

  // Explicit Agent Mode (`Chat | Plan | Autonomous`), Screen & PC, and Voice modes
  const [agentMode, setAgentMode] = useState<AgentMode>("chat");
  const [allowScreen, setAllowScreen] = useState(false);
  const [voiceMode, setVoiceMode] = useState<VoiceMode>(() => {
    const saved = localStorage.getItem("md_aria_voice_mode");
    return saved === "off" || saved === "smart" ? saved : "smart";
  });
  const [voiceCallPhase, setVoiceCallPhase] = useState<VoiceCallPhase>("off");
  const [micLevel, setMicLevel] = useState(0);
  const [ariaLevel, setAriaLevel] = useState(0);
  const [singleMicListening, setSingleMicListening] = useState(false);

  const [attachedFile, setAttachedFile] = useState<string | null>(null);
  const [showSlashMenu, setShowSlashMenu] = useState(false);
  const [showToolsPopover, setShowToolsPopover] = useState(false);
  const [toolsCatFilter, setToolsCatFilter] = useState("all");
  const [toolsCatalog, setToolsCatalog] = useState<AriaToolSpec[]>([]);
  const [expandedTraceIds, setExpandedTraceIds] = useState<Record<string, boolean>>({});
  const [expandedThinkIds, setExpandedThinkIds] = useState<Record<string, boolean>>({});
  const [showContextPane, setShowContextPane] = useState(false);
  const [liveSteps, setLiveSteps] = useState<AriaTurnStepEvent[]>([]);
  const [isSkydiveTurn, setIsSkydiveTurn] = useState(false);
  const [ramAgentSlots, setRamAgentSlots] = useState(8);
  const activeThreadIdRef = useRef(activeThreadId);
  activeThreadIdRef.current = activeThreadId;

  // Persisted real CLI engine / model / per-model effort map (ALWAYS defaults to Max!)
  const [engines, setEngines] = useState<CliEngineStatus[]>([]);
  const [activeEngineId, setActiveEngineId] = useState("opencode");
  const [models, setModels] = useState<CliModelInfo[]>([]);
  const [selectedModel, setSelectedModel] = useState("");
  const [selectedEffort, setSelectedEffort] = useState("");
  const [modelEffortsMap, setModelEffortsMap] = useState<Record<string, string>>({});

  // Unclipped Live Cursors + Side Generative Canvas Stage + Skydive HUD
  const [liveCursors, setLiveCursors] = useState<SwarmCursorEvent[]>([]);
  const [activeProgram, setActiveProgram] = useState<SceneProgramV2 | null>(null);
  const [activeArtifact, setActiveArtifact] = useState<CodeStudioProject | null>(null);
  const [artifactPlaying, setArtifactPlaying] = useState(true);
  const [approvingPlanId, setApprovingPlanId] = useState<string | null>(null);
  const [skydiveReport, setSkydiveReport] = useState<ComputerUseRunReport | null>(null);
  const [activeWindowLabel, setActiveWindowLabel] = useState<string | null>(null);

  const scrollRef = useRef<HTMLDivElement | null>(null);
  const voiceCtrlRef = useRef<VoiceCallController | null>(null);
  const threadLoadSeqRef = useRef(0);
  const sendMessageRef = useRef<(overrideText?: string, overrideMode?: AgentMode) => Promise<void>>(
    async () => {},
  );

  // 1. Load persisted CLI selection, per-model effort map, threads & live cursor stream
  useEffect(() => {
    let alive = true;
    Promise.all([
      api
        .cliGetSelection()
        .catch(() => ({ engineId: "opencode", model: "", effort: "", modelEfforts: {} })),
      api.cliDetectAll().catch(() => []),
      api.ariaThreadsList().catch(() => []),
      api.ariaToolsCatalog().catch(() => []),
    ]).then(async ([sel, engList, thList, toolCat]) => {
      if (!alive) return;
      setEngines(engList);
      setThreads(thList);
      setToolsCatalog(toolCat);
      const savedEfforts = sel.modelEfforts || {};
      setModelEffortsMap(savedEfforts);

      const chosenEng = sel.engineId || engList.find((e) => e.isActive)?.id || "opencode";
      setActiveEngineId(chosenEng);

      const discovered = await api.cliDiscoverModels(chosenEng).catch(() => []);
      if (!alive) return;
      setModels(discovered);

      const matchedModel =
        discovered.find((m) => m.id === sel.model) ||
        discovered.find((m) => m.id.includes("deepseek")) ||
        discovered[0];
      if (matchedModel) {
        setSelectedModel(matchedModel.id);
        const eff = pickHighestOrSavedEffort(matchedModel, savedEfforts, sel.effort);
        setSelectedEffort(eff);
      } else {
        if (sel.model) setSelectedModel(sel.model);
        if (sel.effort) setSelectedEffort(sel.effort);
      }
    });

    api
      .ramBudgetGet()
      .then((b) => {
        if (alive) setRamAgentSlots(Math.max(6, Math.min(10, b.maxAiAgentSlots || 8)));
      })
      .catch(() => {});

    let unlisten: (() => void) | undefined;
    let unlistenStep: (() => void) | undefined;
    let unlistenThread: (() => void) | undefined;
    api
      .onSwarmCursor((ev) => {
        if (!alive) return;
        setLiveCursors((prev) => {
          const rest = prev.filter((c) => c.agentName !== ev.agentName);
          return ev.active ? [...rest, ev] : rest;
        });
      })
      .then((fn) => {
        if (alive) unlisten = fn;
        else fn();
      })
      .catch(() => {});

    listen<AriaTurnStepEvent>("aria://turn-step", (ev) => {
      if (!alive || !ev.payload) return;
      const st = ev.payload;
      setLiveSteps((prev) => {
        const idx = prev.findIndex((p) => p.stepId === st.stepId);
        if (idx >= 0) {
          const next = [...prev];
          next[idx] = st;
          return next;
        }
        return [...prev.slice(-6), st];
      });
    })
      .then((fn) => {
        if (alive) unlistenStep = fn;
        else fn();
      })
      .catch(() => {});

    listen<{ threadId: string; summaries: AssistantThreadSummary[] }>("aria://thread-updated", (ev) => {
      if (!alive || !ev.payload) return;
      if (Array.isArray(ev.payload.summaries)) {
        setThreads(ev.payload.summaries);
      }
      if (ev.payload.threadId === activeThreadIdRef.current) {
        void handleLoadThread(ev.payload.threadId);
      }
    })
      .then((fn) => {
        if (alive) unlistenThread = fn;
        else fn();
      })
      .catch(() => {});

    const unsubSpeak = ariaAudio.onSpeakingChange((speaking) => {
      if (voiceCtrlRef.current) {
        voiceCtrlRef.current.setExternalPhase(speaking ? "speaking" : "listening");
      }
    });

    return () => {
      alive = false;
      if (unlisten) unlisten();
      if (unlistenStep) unlistenStep();
      if (unlistenThread) unlistenThread();
      unsubSpeak();
      voiceCtrlRef.current?.stop();
    };
  }, []);

  // Scroll smoothly on new messages
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, busy]);

  // Esc immediately stops generation & computer control
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape" && busy) {
        e.preventDefault();
        void handleStopGeneration();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [busy]);

  const activeModelObj = useMemo(
    () => models.find((m) => m.id === selectedModel) || null,
    [models, selectedModel],
  );
  const availableEfforts = activeModelObj?.supportedEfforts || [];

  const handleEngineSwitch = async (engId: string) => {
    setActiveEngineId(engId);
    const list = await api.cliDiscoverModels(engId).catch(() => []);
    setModels(list);
    const first = list[0];
    const nextModel = first?.id || "";
    const nextEff = pickHighestOrSavedEffort(first, modelEffortsMap);
    setSelectedModel(nextModel);
    setSelectedEffort(nextEff);
    if (nextModel && nextEff) {
      setModelEffortsMap((prev) => ({ ...prev, [nextModel]: nextEff }));
    }
    await api.cliSetActive(engId, nextModel, nextEff).catch(() => {});
  };

  const handleModelChange = async (modelId: string) => {
    setSelectedModel(modelId);
    const found = models.find((m) => m.id === modelId);
    const nextEff = pickHighestOrSavedEffort(found, modelEffortsMap);
    setSelectedEffort(nextEff);
    if (modelId && nextEff) {
      setModelEffortsMap((prev) => ({ ...prev, [modelId]: nextEff }));
    }
    await api.cliSetActive(activeEngineId, modelId, nextEff).catch(() => {});
  };

  const handleEffortChange = async (eff: string) => {
    setSelectedEffort(eff);
    if (selectedModel) {
      setModelEffortsMap((prev) => ({ ...prev, [selectedModel]: eff }));
    }
    await api.cliSetActive(activeEngineId, selectedModel, eff).catch(() => {});
  };

  const handleVoiceModeSwitch = async (next: VoiceMode) => {
    if (next !== "call") {
      voiceCtrlRef.current?.stop();
      setVoiceCallPhase("off");
    }
    if (next === "off") {
      ariaAudio.stop();
    }
    setVoiceMode(next);
    if (next !== "call") {
      localStorage.setItem("md_aria_voice_mode", next);
    }

    if (next === "call") {
      if (!voiceCtrlRef.current) {
        voiceCtrlRef.current = new VoiceCallController({
          onPhaseChange: (p) => setVoiceCallPhase(p),
          onLevel: (m, a) => {
            setMicLevel(m);
            setAriaLevel(a);
          },
          onTranscript: async (text) => {
            await sendMessageRef.current(text);
          },
          onError: (err) => toast.warning(err),
        });
      }
      const ok = await voiceCtrlRef.current.start();
      if (!ok) {
        setVoiceMode("smart");
      } else {
        toast.success("Voice Call active — talk naturally anytime.");
      }
    }
  };

  const handleSingleMicCapture = async () => {
    if (voiceMode === "call") {
      await handleVoiceModeSwitch("smart");
      return;
    }
    if (singleMicListening) {
      voiceCtrlRef.current?.stop();
      setSingleMicListening(false);
      return;
    }
    const ctrl = new VoiceCallController({
      onPhaseChange: (p) => {
        if (p === "off") setSingleMicListening(false);
      },
      onLevel: (m) => setMicLevel(m),
      onTranscript: (text) => {
        setSingleMicListening(false);
        setInput((prev) => (prev ? `${prev} ${text}` : text));
      },
      onError: (err) => {
        setSingleMicListening(false);
        toast.warning(err);
      },
    });
    voiceCtrlRef.current = ctrl;
    setSingleMicListening(true);
    await ctrl.captureSingleUtterance();
  };

  const handleStopGeneration = async () => {
    ariaAudio.stop();
    try {
      await api.deskpilotStopTurn();
    } catch {
      // ignore
    }
    setBusy(false);
    setLiveCursors([]);
    toast.info("Stopped.");
  };

  const persistThread = async (nextMessages: ChatEntry[], threadId: string) => {
    if (nextMessages.length === 0) return;
    const firstUser = nextMessages.find((m) => m.role === "user")?.text || "New Conversation";
    const title = firstUser.slice(0, 44).trim() || "New Conversation";
    const serialized: ThreadMessage[] = nextMessages.slice(-40).map((m) => ({
      id: m.id,
      role: m.role,
      content: m.text,
      createdAt: m.timestamp,
      pinned: Boolean(m.pinned),
      modelUsed: m.usedModel || "",
      effortUsed: m.usedEffort || "",
      artifactJson: m.studioProject || null,
    }));
    const updated = await api
      .ariaThreadSave({
        id: threadId,
        title,
        pinned: false,
        updatedAt: new Date().toISOString(),
        messages: serialized,
      })
      .catch(() => null);
    if (updated) setThreads(updated);
  };

  const handleNewChat = () => {
    ariaAudio.stop();
    setMessages([]);
    setActiveArtifact(null);
    setActiveProgram(null);
    setSkydiveReport(null);
    setActiveWindowLabel(null);
    setAttachedFile(null);
    setActiveThreadId(`th_${Date.now()}`);
    setLiveCursors([]);
  };

  const handleLoadThread = async (threadId: string) => {
    const seq = ++threadLoadSeqRef.current;
    ariaAudio.stop();
    const rec = await api.ariaThreadGet(threadId).catch(() => null);
    if (!rec || seq !== threadLoadSeqRef.current) return;
    setActiveThreadId(rec.id);
    const restored: ChatEntry[] = (rec.messages || []).map((m) => {
      const rawArt = m.artifactJson && typeof m.artifactJson === "object" ? (m.artifactJson as Record<string, unknown>) : null;
      const isBundle = Boolean(rawArt && ("toolTrace" in rawArt || "contextUsage" in rawArt || "studioProject" in rawArt || "creativeQuestions" in rawArt));
      const studioProj = isBundle
        ? ((rawArt?.studioProject as CodeStudioProject | null) ?? null)
        : (rawArt as CodeStudioProject | null);
      const sp = isBundle
        ? ((rawArt?.sceneProgram as SceneProgramV2 | null) ?? studioProj?.sceneProgram ?? null)
        : ((studioProj?.sceneProgram as SceneProgramV2 | null) ?? null);
      return {
        id: m.id,
        role: m.role,
        text: typeof m.content === "string" ? m.content : String(m.content ?? ""),
        timestamp: m.createdAt,
        pinned: m.pinned,
        usedModel: m.modelUsed,
        usedEffort: m.effortUsed,
        usedProvider: isBundle ? ((rawArt?.usedProvider as string) || undefined) : undefined,
        thinkingSummary: isBundle ? ((rawArt?.thinkingSummary as string | null) ?? null) : null,
        toolTrace: isBundle ? ((rawArt?.toolTrace as TurnResponse["toolTrace"]) || []) : [],
        contextUsage: isBundle ? ((rawArt?.contextUsage as ContextUsageTelemetry | null) ?? null) : null,
        creativeQuestions: isBundle ? ((rawArt?.creativeQuestions as CreativeDirectionPrompt | null) ?? null) : null,
        agenticPlan: isBundle ? ((rawArt?.agenticPlan as AgenticPlanSpec | null) ?? null) : null,
        pendingPlan: isBundle ? ((rawArt?.pendingPlan as PendingPlan | null) ?? null) : null,
        blenderPreviewDataUrl: isBundle ? ((rawArt?.blenderPreviewDataUrl as string | null) ?? null) : null,
        blenderOutputPath: isBundle ? ((rawArt?.blenderOutputPath as string | null) ?? null) : null,
        studioJobId: isBundle ? ((rawArt?.studioJobId as string | null) ?? null) : null,
        studioProject: studioProj,
        sceneProgram: sp,
      };
    });
    setMessages(restored);
    const lastWithMedia = [...restored].reverse().find((m) => m.sceneProgram || m.studioProject) || null;
    setActiveArtifact(lastWithMedia?.studioProject || null);
    setActiveProgram(lastWithMedia?.sceneProgram || lastWithMedia?.studioProject?.sceneProgram || null);
  };

  const handleAttachFile = async () => {
    try {
      const picked = await api.mediaPickAnyFile();
      if (picked) {
        setAttachedFile(picked);
        toast.success(`Attached ${picked.split(/[\\/]/).pop()}`);
      }
    } catch (e) {
      toast.error(String(e));
    }
  };

  const sendMessage = async (overrideText?: string, overrideMode?: AgentMode) => {
    const text = (overrideText ?? input).trim();
    if (!text || busy) return;

    const effectiveMode = overrideMode ?? agentMode;
    setInput("");
    setShowSlashMenu(false);
    setLiveSteps([]);
    setIsSkydiveTurn(isDesktopControlPrompt(text, effectiveMode));
    setBusy(true);
    ariaAudio.stop();

    const userMsg: ChatEntry = {
      id: `u_${Date.now()}`,
      role: "user",
      text: attachedFile ? `${text}\n[Attached: ${attachedFile.split(/[\\/]/).pop()}]` : text,
      timestamp: new Date().toISOString(),
    };
    const nextList = [...messages, userMsg];
    setMessages(nextList);

    const fileToSend = attachedFile;
    setAttachedFile(null);

    try {
      const res = await api.deskpilotSendTurn({
        message: text,
        allowScreenVision: allowScreen || effectiveMode === "autonomous",
        agentMode: effectiveMode,
        engineId: activeEngineId,
        model: selectedModel || undefined,
        effort: selectedEffort || undefined,
        attachedFilePath: fileToSend || undefined,
        userDisplayName: userName || undefined,
        threadId: activeThreadId,
      });

      const assistantMsg: ChatEntry = {
        id: `a_${Date.now()}`,
        role: "assistant",
        text: res.replyMarkdown,
        timestamp: new Date().toISOString(),
        usedModel: res.usedModel,
        usedEffort: res.usedEffort,
        usedProvider: res.usedProvider,
        thinkingSummary: res.thinkingSummary,
        activeParent: res.activeParent || "Aria",
        backupPromoted: res.backupPromoted,
        toolTrace: res.toolTrace,
        pendingPlan: res.pendingPlan,
        agenticPlan: res.agenticPlan || null,
        computerUseReport: res.computerUseReport || null,
        pinterestPins: res.pinterestPins || [],
        uiaWindowTitle: res.uiaWindowTitle || null,
        screenPreviewDataUrl: res.screenPreviewDataUrl,
        studioProject: res.studioProject || null,
        sceneProgram: res.sceneProgram || res.studioProject?.sceneProgram || null,
        videoReport: res.videoReport || null,
        audioReport: res.audioReport || null,
        blenderPreviewDataUrl: res.blenderPreviewDataUrl || null,
        blenderOutputPath: res.blenderOutputPath || null,
        spokenSummary: res.spokenSummary,
        creativeQuestions: res.creativeQuestions || null,
        contextUsage: res.contextUsage || null,
        studioJobId: res.studioJobId || null,
      };
      const finalMessages = [...nextList, assistantMsg];
      setMessages(finalMessages);
      api.ariaThreadsList().then(setThreads).catch(() => {});

      if (res.uiaWindowTitle) setActiveWindowLabel(res.uiaWindowTitle);
      if (res.computerUseReport) setSkydiveReport(res.computerUseReport);

      if (res.sceneProgram) {
        setActiveProgram(res.sceneProgram);
        setActiveArtifact(res.studioProject || null);
        setArtifactPlaying(true);
      } else if (res.studioProject) {
        setActiveArtifact(res.studioProject);
        setActiveProgram(res.studioProject.sceneProgram || null);
        setArtifactPlaying(true);
      }

      if (voiceMode !== "off" && res.spokenSummary) {
        ariaAudio.speakAria(res.spokenSummary, undefined, { smartSummary: true }).catch(() => {});
      }
    } catch (err) {
      const errMsg = String(err);
      if (!errMsg.toLowerCase().includes("stopped")) {
        setMessages((prev) => [
          ...prev,
          {
            id: `e_${Date.now()}`,
            role: "assistant",
            text: `I ran into a hiccup: ${errMsg}`,
            timestamp: new Date().toISOString(),
          },
        ]);
      }
    } finally {
      setBusy(false);
      setIsSkydiveTurn(false);
      setLiveCursors([]);
    }
  };

  sendMessageRef.current = sendMessage;

  const handleApprovePlan = async (planId: string, approve: boolean) => {
    setApprovingPlanId(planId);
    try {
      const res = await api.deskpilotApprovePlan(planId, approve);
      if (res.ok && approve) {
        toast.success("Campaign launched quietly in background.");
        onLaunched?.();
      } else {
        toast.info("Campaign plan cancelled.");
      }
    } catch (e) {
      toast.error(String(e));
    } finally {
      setApprovingPlanId(null);
    }
  };

  const filteredThreads = useMemo(() => {
    const q = threadSearch.trim().toLowerCase();
    if (!q) return threads;
    return threads.filter(
      (t) => t.title.toLowerCase().includes(q) || t.preview.toLowerCase().includes(q),
    );
  }, [threads, threadSearch]);

  const activeCursors = useMemo(
    () => liveCursors.filter((c) => c.active),
    [liveCursors],
  );
  const hasSideCanvas = Boolean(activeProgram || activeArtifact);
  const { cursors: sideSwarmCursors } = useStudioAgentSwarm({
    enabled: hasSideCanvas,
    active: hasSideCanvas,
    desiredCount: ramAgentSlots,
    topic: activeProgram?.title || activeArtifact?.title || "Studio Canvas",
    presetName: "Dolly In",
    musicName: "Free Score",
    surface: "assistant",
  });
  const latestContextUsage = useMemo(() => {
    for (let i = messages.length - 1; i >= 0; i--) {
      if (messages[i].contextUsage) return messages[i].contextUsage!;
    }
    return null;
  }, [messages]);
  const latestModelUsed = useMemo(() => {
    for (let i = messages.length - 1; i >= 0; i--) {
      if (messages[i].usedModel) return messages[i].usedModel!;
    }
    return selectedModel || "Free Auto";
  }, [messages, selectedModel]);
  const latestProviderUsed = useMemo(() => {
    for (let i = messages.length - 1; i >= 0; i--) {
      if (messages[i].usedProvider) return messages[i].usedProvider!;
    }
    return activeEngineId === "opencode" ? "OpenCode API" : activeEngineId;
  }, [messages, activeEngineId]);
  const contextUsagePct = latestContextUsage?.usagePercent ?? Math.min(99, Number((((messages.length * 140) / 131072) * 100).toFixed(1)));
  const activeThreadTitle = useMemo(
    () => threads.find((t) => t.id === activeThreadId)?.title || messages.find((m) => m.role === "user")?.text.slice(0, 40) || "New Session",
    [threads, activeThreadId, messages],
  );

  return (
    <div className="flex h-full w-full min-h-0 overflow-hidden bg-[var(--bg)]">
      {/* Main Full-Bleed Conversation Column (min-w-0 prevents ANY horizontal clipping!) */}
      <div className="flex flex-1 flex-col min-w-0 min-h-0 relative overflow-x-hidden">
        {/* Clean Minimal Header Bar */}
        <div className="flex items-center justify-between gap-2 px-5 py-2.5 border-b hairline-divider liquid-glass shrink-0">
          <div className="flex items-center gap-2.5 min-w-0">
            <img src="/brand/assistant-icon.webp" alt="Aria" className="h-6 w-6 object-contain shrink-0" />
            <div className="flex items-center gap-2 min-w-0">
              <span className="font-display text-[14.5px] font-semibold">Aria</span>
              <span className="text-[11px] rounded-full px-2 py-0.5 inset-surface text-[var(--accent)]">
                {busy ? "Working" : voiceMode === "call" ? "Voice Call" : "Ready"}
              </span>
              {activeWindowLabel && allowScreen && (
                <span className="hidden xl:inline-flex items-center gap-1 rounded-full px-2 py-0.5 inset-surface text-[10.5px] text-[var(--text-secondary)] max-w-[200px] truncate">
                  <Monitor size={11} />
                  {activeWindowLabel}
                </span>
              )}
            </div>
          </div>

          <div className="flex items-center gap-1.5 shrink-0">
            {/* Screen & PC (Windows UIA Control Map) toggle */}
            <button
              type="button"
              onClick={() => setAllowScreen((v) => !v)}
              className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[11.5px] font-medium ${
                allowScreen ? "btn-primary" : "btn-secondary"
              }`}
              title="Let Aria see your active window & map Windows UIA controls"
            >
              <Monitor size={13} />
              <span className="hidden sm:inline">Screen & PC</span>
            </button>

            {/* 3-State Voice Toggle: Off | Smart Voice | Voice Call */}
            <div className="inline-flex items-center rounded-lg p-0.5 inset-surface text-[11px]">
              <button
                type="button"
                onClick={() => void handleVoiceModeSwitch("off")}
                className={`rounded-md px-2 py-1 flex items-center gap-1 ${
                  voiceMode === "off" ? "btn-secondary" : "text-[var(--text-muted)]"
                }`}
                title="Mute voice playback"
              >
                <VolumeX size={12} />
                <span className="hidden md:inline">Off</span>
              </button>
              <button
                type="button"
                onClick={() => void handleVoiceModeSwitch("smart")}
                className={`rounded-md px-2 py-1 flex items-center gap-1 ${
                  voiceMode === "smart" ? "btn-primary" : "text-[var(--text-secondary)]"
                }`}
                title="Concise natural voice summaries"
              >
                <Volume2 size={12} />
                <span className="hidden md:inline">Voice</span>
              </button>
              <button
                type="button"
                onClick={() => void handleVoiceModeSwitch(voiceMode === "call" ? "smart" : "call")}
                className={`rounded-md px-2 py-1 flex items-center gap-1 ${
                  voiceMode === "call" ? "btn-danger" : "text-[var(--text-secondary)]"
                }`}
                title="Live hands-free Voice-to-Voice Call with instant barge-in"
              >
                {voiceMode === "call" ? <PhoneOff size={12} /> : <Phone size={12} />}
                <span className="hidden md:inline">{voiceMode === "call" ? "End Call" : "Call"}</span>
              </button>
            </div>

            {/* OpenCode Desktop Context Ring Pill (opens Context Window & Token Inspector) */}
            <button
              type="button"
              onClick={() => setShowContextPane((v) => !v)}
              className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[11.5px] font-mono transition-colors ${
                showContextPane
                  ? "bg-emerald-500/15 text-emerald-300 border border-emerald-400/40"
                  : "inset-surface text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
              title="Inspect Context Window, Tokens, Reasoning & Session Ledger"
            >
              <svg width="14" height="14" viewBox="0 0 18 18" className="-rotate-90 shrink-0" aria-hidden="true">
                <circle cx="9" cy="9" r="6.5" fill="none" stroke="currentColor" strokeOpacity="0.22" strokeWidth="2.2" />
                <circle
                  cx="9"
                  cy="9"
                  r="6.5"
                  fill="none"
                  stroke="#10B981"
                  strokeWidth="2.2"
                  strokeDasharray={`${Math.max(3, Math.min(41, (contextUsagePct / 100) * 40.8))} 41`}
                  strokeLinecap="round"
                />
              </svg>
              <span>{contextUsagePct < 1 ? "<1%" : `${Math.round(contextUsagePct)}%`}</span>
            </button>

            {/* Right-Hand Chat Threads Toggle */}
            <button
              type="button"
              onClick={() => setShowThreadsRail((v) => !v)}
              className={`rounded-lg p-1.5 hidden md:inline-flex ${
                showThreadsRail ? "btn-secondary" : "inset-surface"
              }`}
              title="Toggle chat history (right panel)"
            >
              <PanelRight size={14} />
            </button>

            {onClose && (
              <button type="button" onClick={onClose} className="rounded-lg p-1.5 btn-secondary" title="Close">
                <X size={14} />
              </button>
            )}
          </div>
        </div>

        {/* Live Hands-Free Voice-to-Voice Call Strip */}
        {voiceMode === "call" && (
          <div className="shrink-0 flex items-center justify-between gap-3 px-5 py-2 border-b hairline-divider bg-[var(--bg-elevated)]">
            <div className="flex items-center gap-3">
              <div className="flex items-center gap-0.5 h-5">
                {[0.5, 0.85, 1, 0.75, 0.45].map((mul, idx) => {
                  const energy = voiceCallPhase === "speaking" ? ariaLevel : micLevel;
                  const h = Math.max(22, Math.min(100, Math.round((0.2 + energy * 0.8) * mul * 100)));
                  return (
                    <span
                      key={idx}
                      className="w-1 rounded-full transition-[height] duration-100"
                      style={{
                        height: `${h}%`,
                        backgroundColor: voiceCallPhase === "speaking" ? "var(--accent)" : "#38bdf8",
                      }}
                    />
                  );
                })}
              </div>
              <span className="text-[12px] font-medium text-[var(--text-primary)]">
                {voiceCallPhase === "listening" && "Listening — speak naturally"}
                {voiceCallPhase === "hearing" && "Hearing you..."}
                {voiceCallPhase === "transcribing" && "Transcribing voice..."}
                {voiceCallPhase === "thinking" && "Aria is thinking..."}
                {voiceCallPhase === "speaking" && "Aria is speaking — speak anytime to interrupt"}
              </span>
            </div>
            <button
              type="button"
              onClick={() => void handleVoiceModeSwitch("smart")}
              className="rounded-lg px-2.5 py-1 text-[11.5px] btn-danger"
            >
              End Call
            </button>
          </div>
        )}

        {/* Live Skydive Computer Use HUD — ONLY for genuine desktop control turns, NEVER on /cartoon or /3d! */}
        {(skydiveReport || (busy && isSkydiveTurn)) && (
          <div className="shrink-0 px-5 pt-3">
            <div className="mx-auto max-w-[820px]">
              <SkydiveControlHud
                running={busy && isSkydiveTurn}
                activeWindow={activeWindowLabel}
                report={skydiveReport}
                onAborted={() => {
                  setBusy(false);
                  setIsSkydiveTurn(false);
                }}
                onApproveConfirmation={() => {
                  const lastUser = [...messages].reverse().find((x) => x.role === "user");
                  setSkydiveReport(null);
                  if (lastUser) {
                    void sendMessage(`${lastUser.text} (Confirmed by user)`, "autonomous");
                  }
                }}
                onDismissReport={() => setSkydiveReport(null)}
              />
            </div>
          </div>
        )}

        {/* Unclipped Live Agent Cursor Overlay (ONLY when complex swarm actually emits active cursors!) */}
        {busy && activeCursors.length > 0 && !hasSideCanvas && (
          <AgentCursorStage cursors={activeCursors} surfaceFilter="assistant" />
        )}

        {/* Scrollable Message Stream */}
        <div ref={scrollRef} className="flex-1 overflow-y-auto overflow-x-hidden px-5 py-6 min-h-0 relative">
          <div className="mx-auto max-w-[820px] space-y-5 min-w-0">
            {messages.length === 0 ? (
              <div className="py-10 space-y-7">
                <div className="text-center space-y-2.5 max-w-[540px] mx-auto">
                  <img
                    src="/brand/assistant-icon.webp"
                    alt="Aria"
                    className="h-12 w-12 mx-auto object-contain"
                  />
                  <h2 className="type-page text-[24px]">
                    <span className="kt-line-clip">
                      <span className="kt-line-reveal">
                        Hi{userName ? `, ${userName}` : ""} — what shall we work on today?
                      </span>
                    </span>
                  </h2>
                  <p className="text-[13.5px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>
                    Chat naturally, draw cartoon stories and 3D videos live on a blank canvas, inspect your screen or operate Windows apps, search visual references, or automate listings.
                  </p>
                </div>

                {/* Universal Non-Restricted Starter Chips */}
                <div className="flex flex-wrap justify-center gap-2">
                  {[
                    "Make a cartoon video about a cat opening a coffee shop",
                    "/3d sleek titanium phone showcase",
                    "What am I watching on my screen right now?",
                    "/pinterest warm minimalist studio workspace",
                    "/plan Launch a weekly animated Shorts channel",
                  ].map((chip) => (
                    <button
                      key={chip}
                      type="button"
                      onClick={() => {
                        if (chip.includes("screen")) setAllowScreen(true);
                        void sendMessage(chip);
                      }}
                      className="rounded-full px-3.5 py-2 text-[12.5px] btn-secondary"
                    >
                      {chip}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((m) => (
                <div
                  key={m.id}
                  className={`group flex flex-col gap-2 min-w-0 ${
                    m.role === "user" ? "items-end" : "items-start"
                  }`}
                >
                  <div
                    className={
                      m.role === "user"
                        ? "rounded-xl px-4 py-2.5 max-w-[84%] min-w-0 break-words inset-surface text-[var(--text)]"
                        : "w-full min-w-0 break-words py-1"
                    }
                  >
                    {m.role === "user" ? (
                      <div className="space-y-1">
                        <div className="text-[13.5px] leading-relaxed whitespace-pre-wrap break-words">
                          {m.text}
                        </div>
                        <div className="flex justify-end opacity-0 group-hover:opacity-100 transition-opacity">
                          <button
                            type="button"
                            onClick={() => setInput(m.text.replace(/\n\[Attached:[^\]]+\]$/, ""))}
                            className="text-[10.5px] hover:underline"
                            style={{ color: "var(--text-muted)" }}
                            title="Load message into composer to edit & resend"
                          >
                            Edit &amp; resend
                          </button>
                        </div>
                      </div>
                    ) : (
                      <div className="space-y-3 min-w-0">
                        {/* OpenCode-Style Expandable Thinking / Reasoning Trace */}
                        {m.thinkingSummary && (
                          <div className="text-[11.5px]">
                            <button
                              type="button"
                              onClick={() =>
                                setExpandedThinkIds((prev) => ({ ...prev, [m.id]: !prev[m.id] }))
                              }
                              className="inline-flex items-center gap-1.5 text-[var(--text-muted)] hover:text-[var(--text)] transition-colors"
                            >
                              <Brain size={12} style={{ color: "var(--accent)" }} />
                              <span>Reasoning</span>
                              {expandedThinkIds[m.id] ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
                            </button>
                            {expandedThinkIds[m.id] && (
                              <div
                                className="mt-1.5 pl-3 border-l text-[12px] text-[var(--text-secondary)] whitespace-pre-wrap leading-relaxed"
                                style={{ borderColor: "var(--border-strong)" }}
                              >
                                {m.thinkingSummary}
                              </div>
                            )}
                          </div>
                        )}

                        {/* OpenCode-Style Left-Hairline Tool Steps Block (`Used N Tool ▾`) */}
                        {m.toolTrace && m.toolTrace.length > 0 && (
                          <div className="text-[12px]">
                            <button
                              type="button"
                              onClick={() =>
                                setExpandedTraceIds((prev) => ({ ...prev, [m.id]: !prev[m.id] }))
                              }
                              className="inline-flex items-center gap-1.5 text-[var(--text-muted)] hover:text-[var(--text)] transition-colors"
                            >
                              <span>
                                Used <strong className="text-[var(--text-secondary)] font-semibold">{m.toolTrace.length}</strong>{" "}
                                {m.toolTrace
                                  .slice(0, 3)
                                  .map((t) => t.friendlyLabel || t.tool.replace(/_/g, " "))
                                  .join(", ")}
                                {m.toolTrace.length > 3 ? ` +${m.toolTrace.length - 3}` : ""}
                              </span>
                              {expandedTraceIds[m.id] ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
                            </button>
                            {expandedTraceIds[m.id] && (
                              <div
                                className="mt-2 pl-3 border-l space-y-1.5 text-[11.5px]"
                                style={{ borderColor: "var(--border-strong)" }}
                              >
                                {m.toolTrace.map((t, idx) => (
                                  <div
                                    key={`${m.id}_tr_${idx}`}
                                    className="rounded-lg inset-surface px-3 py-2 flex items-start justify-between gap-3"
                                  >
                                    <div className="flex items-start gap-2 min-w-0">
                                      {t.ok ? (
                                        <Check size={12} className="mt-0.5 shrink-0 text-emerald-500" />
                                      ) : (
                                        <AlertCircle size={12} className="mt-0.5 shrink-0 text-rose-500" />
                                      )}
                                      <div className="min-w-0">
                                        <span className="font-semibold" style={{ color: "var(--text)" }}>
                                          {t.friendlyLabel || t.tool}
                                        </span>
                                        <div
                                          className="text-[11px] mt-0.5 break-words font-mono"
                                          style={{ color: "var(--text-secondary)" }}
                                        >
                                          {t.summary}
                                        </div>
                                      </div>
                                    </div>
                                    <span className="font-mono text-[10px] shrink-0" style={{ color: "var(--text-muted)" }}>
                                      {t.latencyMs}ms
                                    </span>
                                  </div>
                                ))}
                              </div>
                            )}
                          </div>
                        )}

                        <RichMessage content={m.text} />

                        {/* Codex / OpenCode-Style Interactive Video Direction Questions Card */}
                        {m.creativeQuestions && (
                          <CreativeDirectionCard
                            prompt={m.creativeQuestions}
                            disabled={busy}
                            onSubmitSpecs={(compiledPrompt) => {
                              void sendMessage(compiledPrompt);
                            }}
                          />
                        )}

                        {/* Screen Vision Preview Frame */}
                        {m.screenPreviewDataUrl && (
                          <div className="rounded-xl overflow-hidden border border-[var(--border)] bg-black/40">
                            <img
                              src={m.screenPreviewDataUrl}
                              alt="Observed screen"
                              className="max-h-[210px] w-full object-contain"
                            />
                            {m.uiaWindowTitle && (
                              <div className="px-3 py-1.5 text-[11px] text-[var(--text-secondary)] border-t border-[var(--border)] flex items-center gap-1.5">
                                <Monitor size={11} className="text-[var(--accent)]" />
                                <span className="truncate">Active Window: {m.uiaWindowTitle}</span>
                              </div>
                            )}
                          </div>
                        )}

                        {/* Structured Agentic Plan Card */}
                        {m.agenticPlan && (
                          <div className="rounded-xl p-3.5 inset-surface space-y-3">
                            <div className="flex items-center justify-between gap-2">
                              <span className="inline-flex items-center gap-1.5 font-display text-[13.5px] font-semibold">
                                <ListChecks size={14} style={{ color: "var(--accent)" }} />
                                {m.agenticPlan.goal}
                              </span>
                              <span className="text-[11px] font-mono text-[var(--text-muted)]">
                                {m.agenticPlan.steps.length} steps · up to {m.agenticPlan.estimatedAgents} agents
                              </span>
                            </div>
                            <div className="space-y-1.5">
                              {m.agenticPlan.steps.map((st) => (
                                <div
                                  key={st.index}
                                  className="flex items-start gap-2 rounded-lg border border-[var(--border)] bg-[var(--bg-surface)] px-2.5 py-2 text-[12px]"
                                >
                                  <span className="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-[var(--accent-soft)] text-[10px] font-semibold text-[var(--accent)]">
                                    {st.index}
                                  </span>
                                  <div className="min-w-0">
                                    <div className="font-medium text-[var(--text-primary)]">{st.title}</div>
                                    <div className="text-[11.5px] text-[var(--text-secondary)]">{st.detail}</div>
                                  </div>
                                </div>
                              ))}
                            </div>
                            <button
                              type="button"
                              onClick={() => void sendMessage(m.agenticPlan!.executePrompt, "autonomous")}
                              className="inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-[12.5px] btn-primary"
                            >
                              <Play size={13} />
                              <span>Execute Plan</span>
                            </button>
                          </div>
                        )}

                        {/* Pinterest Visual Reference Grid */}
                        {m.pinterestPins && m.pinterestPins.length > 0 && (
                          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                            {m.pinterestPins.slice(0, 8).map((pin) => (
                              <button
                                key={pin.id}
                                type="button"
                                onClick={() => {
                                  void sendMessage(`/video Create an editorial showcase inspired by ${pin.title}`);
                                }}
                                className="group/pin overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--bg-surface)] text-left transition-colors hover:border-[var(--border-strong)]"
                                title="Use reference in Creator Studio"
                              >
                                <div className="aspect-[4/3] w-full overflow-hidden bg-black/25">
                                  <img
                                    src={pin.imageUrl}
                                    alt={pin.title}
                                    className="h-full w-full object-cover transition-transform duration-300 group-hover/pin:scale-105"
                                  />
                                </div>
                                <div className="px-2 py-1.5 text-[10.5px] truncate text-[var(--text-secondary)] flex items-center gap-1">
                                  <ImageIcon size={10} className="shrink-0 text-[var(--accent)]" />
                                  <span className="truncate">{pin.title}</span>
                                </div>
                              </button>
                            ))}
                          </div>
                        )}

                        {/* Multimodal Video / Audio Inspection Cards */}
                        {m.videoReport && (
                          <div className="rounded-xl p-3 inset-surface text-[12px] flex items-center justify-between gap-3">
                            <div className="flex items-center gap-2.5 min-w-0">
                              <Film size={15} style={{ color: "var(--accent)" }} className="shrink-0" />
                              <div className="min-w-0">
                                <div className="font-semibold truncate">{m.videoReport.fileName}</div>
                                <div style={{ color: "var(--text-secondary)" }}>
                                  {m.videoReport.aspectRatio} · {m.videoReport.codecHint} · Best for{" "}
                                  {m.videoReport.recommendedPlatforms.slice(0, 3).join(", ")}
                                </div>
                              </div>
                            </div>
                          </div>
                        )}

                        {m.audioReport && (
                          <div className="rounded-xl p-3 inset-surface text-[12px] space-y-2">
                            <div className="flex items-center justify-between gap-2">
                              <span className="inline-flex items-center gap-1.5 font-semibold">
                                <Music size={14} style={{ color: "var(--accent)" }} />
                                {m.audioReport.fileName}
                              </span>
                              <span className="font-mono text-[11px]" style={{ color: "var(--accent)" }}>
                                {m.audioReport.durationSecs.toFixed(1)}s · ~{m.audioReport.estimatedBpm} BPM
                              </span>
                            </div>
                            <div className="flex items-end gap-1 h-7">
                              {m.audioReport.energyCurve.map((bar, i) => (
                                <div
                                  key={i}
                                  className="flex-1 rounded-sm"
                                  style={{
                                    height: `${Math.max(15, Math.round(bar * 100))}%`,
                                    backgroundColor: "var(--accent)",
                                    opacity: 0.72,
                                  }}
                                />
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Inline Blender 5.2 HD Studio Render Card */}
                        {m.blenderPreviewDataUrl && (
                          <div className="rounded-xl overflow-hidden card-surface">
                            <img
                              src={m.blenderPreviewDataUrl}
                              alt="Blender HD studio render"
                              className="max-h-[300px] w-full object-contain bg-black/50"
                            />
                            <div className="px-3 py-2 text-[11.5px] text-[var(--text-secondary)] border-t border-[var(--border)] flex flex-wrap items-center justify-between gap-2">
                              <span className="inline-flex items-center gap-1.5 font-medium" style={{ color: "var(--text)" }}>
                                <Sparkles size={12} style={{ color: "var(--accent)" }} />
                                Rendered natively in Blender · Saved to Creator Library
                              </span>
                              {m.blenderOutputPath && (
                                <span className="font-mono text-[10.5px] truncate max-w-[260px]" style={{ color: "var(--text-muted)" }}>
                                  {m.blenderOutputPath.split(/[\\/]/).pop()}
                                </span>
                              )}
                            </div>
                          </div>
                        )}

                        {/* Inline Generative Canvas / Studio Launch Card */}
                        {(m.sceneProgram || m.studioProject) && (
                          <div className="rounded-xl p-3 inset-surface flex flex-wrap items-center justify-between gap-2">
                            <div className="flex items-center gap-2 text-[12.5px] min-w-0">
                              <Sparkles size={14} style={{ color: "var(--accent)" }} className="shrink-0" />
                              <span className="font-medium truncate">
                                {m.sceneProgram?.title || m.studioProject?.title}
                              </span>
                              <span className="text-[11px] font-mono shrink-0" style={{ color: "var(--text-muted)" }}>
                                {m.sceneProgram?.aspectRatio || m.studioProject?.aspectRatio} · Generated purely with code
                              </span>
                            </div>
                            <div className="flex items-center gap-1.5">
                              <button
                                type="button"
                                onClick={() => {
                                  const nextProg = m.sceneProgram || m.studioProject?.sceneProgram || null;
                                  setActiveProgram(nextProg);
                                  setActiveArtifact(m.studioProject || null);
                                  setArtifactPlaying(true);
                                }}
                                className="rounded-lg px-2.5 py-1 text-[11.5px] btn-secondary"
                              >
                                Show Canvas
                              </button>
                              {onOpenInCreatorStudio && m.studioProject && (
                                <button
                                  type="button"
                                  onClick={() => onOpenInCreatorStudio(m.studioProject!)}
                                  className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11.5px] btn-primary"
                                >
                                  <span>Open in Studio</span>
                                  <ArrowUpRight size={11} />
                                </button>
                              )}
                            </div>
                          </div>
                        )}

                        {/* Sharded Campaign Approval Card */}
                        {m.pendingPlan && (
                          <div className="rounded-xl p-3.5 inset-surface space-y-2.5">
                            <div className="flex items-center justify-between gap-2">
                              <span className="font-display text-[13.5px] font-semibold">
                                {m.pendingPlan.campaignName}
                              </span>
                              <span className="font-mono text-[11.5px] md-highlight">
                                Safety {m.pendingPlan.safetyScore}/100
                              </span>
                            </div>
                            <div className="flex items-center gap-2">
                              <button
                                type="button"
                                disabled={approvingPlanId === m.pendingPlan.planId}
                                onClick={() => void handleApprovePlan(m.pendingPlan!.planId, true)}
                                className="inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-[12.5px] btn-primary"
                              >
                                <CheckCircle2 size={14} />
                                <span>Approve & Start</span>
                              </button>
                              <button
                                type="button"
                                onClick={() => void handleApprovePlan(m.pendingPlan!.planId, false)}
                                className="rounded-xl px-3.5 py-2 text-[12.5px] btn-secondary"
                              >
                                Cancel
                              </button>
                            </div>
                          </div>
                        )}

                        {/* Clean Subtle OpenCode Metadata & Hover Actions Row */}
                        <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-[11px]" style={{ color: "var(--text-muted)" }}>
                          <div className="flex items-center gap-2">
                            {m.usedModel && <span>{m.usedModel.split("/").pop()}</span>}
                            {m.usedEffort && m.usedEffort !== "auto" && (
                              <span className="rounded px-1.5 py-0.5 inset-surface font-mono uppercase text-[10px]">
                                {EFFORT_LABELS[m.usedEffort] || m.usedEffort}
                              </span>
                            )}
                            {m.backupPromoted && (
                              <span className="text-[10.5px]" style={{ color: "#8B5CF6" }}>
                                Seamless Sora backup
                              </span>
                            )}
                          </div>
                          <div className="flex items-center gap-1 opacity-75 group-hover:opacity-100">
                            <button
                              type="button"
                              onClick={() => {
                                navigator.clipboard.writeText(m.text).catch(() => {});
                                toast.success("Copied reply.");
                              }}
                              className="p-1 rounded hover:bg-[var(--surface-muted)]"
                              title="Copy reply"
                            >
                              <Copy size={12} />
                            </button>
                            <button
                              type="button"
                              onClick={() =>
                                ariaAudio
                                  .speakAria(m.spokenSummary || m.text, undefined, { smartSummary: true })
                                  .catch(() => {})
                              }
                              className="p-1 rounded hover:bg-[var(--surface-muted)]"
                              title="Read concise summary aloud"
                            >
                              <Volume2 size={12} />
                            </button>
                            <button
                              type="button"
                              onClick={() => {
                                const prevUser = [...messages]
                                  .slice(0, messages.indexOf(m))
                                  .reverse()
                                  .find((x) => x.role === "user");
                                if (prevUser) void sendMessage(prevUser.text);
                              }}
                              className="p-1 rounded hover:bg-[var(--surface-muted)]"
                              title="Regenerate reply"
                            >
                              <RefreshCw size={12} />
                            </button>
                            <button
                              type="button"
                              onClick={() =>
                                setMessages((prev) =>
                                  prev.map((x) => (x.id === m.id ? { ...x, pinned: !x.pinned } : x)),
                                )
                              }
                              className="p-1 rounded hover:bg-[var(--surface-muted)]"
                              title="Pin reply"
                            >
                              <Pin size={12} style={{ color: m.pinned ? "var(--accent)" : undefined }} />
                            </button>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}

            {/* Live OpenCode Streaming Tool & Working Steps (safe to switch tabs!) */}
            {busy && (
              <div className="space-y-1.5 py-1">
                {liveSteps.map((st) => (
                  <div
                    key={st.stepId}
                    className="flex items-center gap-2 text-[12px] text-[var(--text-secondary)] pl-2.5 border-l"
                    style={{ borderColor: "var(--border-strong)" }}
                  >
                    <span
                      className={`h-1.5 w-1.5 rounded-full shrink-0 ${
                        st.status === "done" ? "bg-emerald-500" : "bg-amber-500 animate-pulse"
                      }`}
                    />
                    <span className="font-medium" style={{ color: "var(--text)" }}>{st.label}</span>
                    {st.detail && <span className="text-[11px] truncate" style={{ color: "var(--text-muted)" }}>· {st.detail}</span>}
                  </div>
                ))}
                <div className="flex items-center gap-2.5 px-1 text-[12.5px] text-[var(--text-secondary)]">
                  <span className="agent-4dot-grid text-[var(--accent)]" aria-hidden="true">
                    <span className="agent-4dot-pip" />
                    <span className="agent-4dot-pip" />
                    <span className="agent-4dot-pip" />
                    <span className="agent-4dot-pip" />
                  </span>
                  <span>
                    {isSkydiveTurn
                      ? "Operating Windows UI safely..."
                      : agentMode === "plan"
                        ? "Working · Drafting structured plan..."
                        : "Working · Safe to switch tabs (saved automatically)"}
                  </span>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Pinned Composer Dock with Agent Mode Selector + Persisted Max-Default Effort Bar */}
        <div className="shrink-0 px-5 pb-4 pt-2 border-t hairline-divider liquid-glass">
          <div className="mx-auto max-w-[820px] space-y-2 relative">
            {showToolsPopover && (
              <div className="absolute bottom-full left-0 mb-2 w-full max-w-[540px] rounded-2xl p-3 modal-card z-30 space-y-2.5 shadow-2xl">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Wrench size={14} style={{ color: "var(--accent)" }} />
                    <span className="font-display text-[13px] font-semibold">
                      Aria Live Toolbox ({toolsCatalog.filter((t) => t.available).length} ready)
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setShowToolsPopover(false)}
                    className="rounded-lg p-1 hover:bg-[var(--surface-muted)]"
                  >
                    <X size={13} />
                  </button>
                </div>
                <div className="flex flex-wrap gap-1">
                  {TOOL_CATEGORY_LABELS.map((cat) => (
                    <button
                      key={cat.id}
                      type="button"
                      onClick={() => setToolsCatFilter(cat.id)}
                      className={`rounded-lg px-2.5 py-1 text-[11px] font-medium ${
                        toolsCatFilter === cat.id
                          ? "btn-primary"
                          : "inset-surface text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                      }`}
                    >
                      {cat.label}
                    </button>
                  ))}
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5 max-h-[250px] overflow-y-auto pr-0.5">
                  {toolsCatalog
                    .filter((t) => toolsCatFilter === "all" || t.category === toolsCatFilter)
                    .map((t) => (
                      <button
                        key={t.name}
                        type="button"
                        onClick={() => {
                          setInput(t.examplePrompt);
                          setShowToolsPopover(false);
                        }}
                        className="rounded-xl p-2 text-left inset-surface hover:border-[var(--border-strong)] transition-colors space-y-0.5"
                      >
                        <div className="flex items-center justify-between gap-1.5">
                          <span className="inline-flex items-center gap-1.5 text-[12px] font-medium text-[var(--text-primary)] truncate">
                            <span
                              className="h-1.5 w-1.5 rounded-full shrink-0"
                              style={{ backgroundColor: t.available ? "#10B981" : "#6B7280" }}
                            />
                            <span className="truncate">{t.friendlyName}</span>
                          </span>
                          <span
                            className="rounded px-1.5 py-0.5 text-[9.5px] font-mono shrink-0"
                            style={{ backgroundColor: "var(--surface-muted)", color: "var(--text-muted)" }}
                          >
                            {t.statusBadge}
                          </span>
                        </div>
                        <p className="text-[11px] leading-snug line-clamp-2" style={{ color: "var(--text-secondary)" }}>
                          {t.description}
                        </p>
                      </button>
                    ))}
                </div>
              </div>
            )}

            {showSlashMenu && (
              <div className="absolute bottom-full left-0 mb-2 w-full max-w-[420px] max-h-[300px] overflow-y-auto rounded-xl p-1.5 modal-card z-30">
                {SLASH_COMMANDS.map((s) => (
                  <button
                    key={s.cmd}
                    type="button"
                    onClick={() => {
                      setInput(s.cmd);
                      setShowSlashMenu(false);
                    }}
                    className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-[12.5px] hover:bg-[var(--surface-muted)]"
                  >
                    <span>
                      <strong className="font-mono" style={{ color: "var(--accent)" }}>
                        {s.cmd}
                      </strong>
                      <span className="ml-1.5">{s.label}</span>
                    </span>
                    <span className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                      {s.hint}
                    </span>
                  </button>
                ))}
              </div>
            )}

            {attachedFile && (
              <div className="inline-flex items-center gap-2 rounded-full px-3 py-1 text-[11.5px] inset-surface">
                <Paperclip size={12} style={{ color: "var(--accent)" }} />
                <span className="max-w-[260px] truncate">{attachedFile.split(/[\\/]/).pop()}</span>
                <button type="button" onClick={() => setAttachedFile(null)}>
                  <X size={12} />
                </button>
              </div>
            )}

            <div className="rounded-2xl p-2.5 liquid-dock space-y-2">
              <div className="flex items-end gap-2">
                <button
                  type="button"
                  onClick={() => void handleAttachFile()}
                  className="rounded-xl p-2 inset-surface shrink-0"
                  title="Attach video, audio, photo, or CSV"
                >
                  <Paperclip size={15} />
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setShowToolsPopover((v) => !v);
                    setShowSlashMenu(false);
                  }}
                  className={`inline-flex items-center gap-1.5 rounded-xl px-2.5 py-2 text-[11.5px] font-medium shrink-0 ${
                    showToolsPopover ? "btn-primary" : "inset-surface text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                  }`}
                  title="Browse Aria's live tools & engines"
                >
                  <Wrench size={13} />
                  <span className="hidden sm:inline">
                    Tools{toolsCatalog.length > 0 ? ` (${toolsCatalog.filter((t) => t.available).length})` : ""}
                  </span>
                </button>
                <textarea
                  rows={1}
                  value={input}
                  onChange={(e) => {
                    const v = e.target.value;
                    setInput(v);
                    setShowSlashMenu(v === "/" || (v.startsWith("/") && !v.includes(" ")));
                  }}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !e.shiftKey) {
                      e.preventDefault();
                      void sendMessage();
                    }
                  }}
                  placeholder={
                    agentMode === "autonomous"
                      ? "Tell Aria what to do on your PC (move mouse or Esc to pause)..."
                      : agentMode === "plan"
                        ? "Describe your goal and Aria will draft a step-by-step plan..."
                        : "Ask Aria anything, or type / for cartoons, 3D, Pinterest & tools..."
                  }
                  className="flex-1 bg-transparent px-1 py-1.5 text-[13.5px] resize-none focus:outline-none max-h-32"
                />
                <button
                  type="button"
                  onClick={() => void handleSingleMicCapture()}
                  className={`rounded-xl p-2 shrink-0 ${
                    singleMicListening || voiceMode === "call" ? "btn-primary" : "inset-surface"
                  }`}
                  title={singleMicListening ? "Listening..." : "Speak a message (Rust 3-tier STT)"}
                >
                  {singleMicListening ? <MicOff size={15} /> : <Mic size={15} />}
                </button>

                {busy ? (
                  <button
                    type="button"
                    onClick={() => void handleStopGeneration()}
                    className="inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-[12.5px] btn-danger shrink-0"
                    title="Stop generation (Esc)"
                  >
                    <Square size={12} fill="currentColor" />
                    <span>Stop</span>
                  </button>
                ) : (
                  <button
                    type="button"
                    disabled={!input.trim()}
                    onClick={() => void sendMessage()}
                    className="inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-[12.5px] btn-primary shrink-0"
                  >
                    <Send size={13} />
                    <span>Send</span>
                  </button>
                )}
              </div>

              {/* Agent Mode (`Chat | Plan | Autonomous`) + Engine + Model + Per-Model Max-Default Effort */}
              <div className="flex flex-wrap items-center justify-between gap-2 border-t pt-2 hairline-divider text-[11.5px]">
                <div className="flex flex-wrap items-center gap-1.5">
                  {/* Agent Mode Switcher */}
                  <div className="inline-flex items-center gap-0.5 rounded-lg p-0.5 inset-surface">
                    {(
                      [
                        ["chat", "Chat"],
                        ["plan", "Plan"],
                        ["autonomous", "Autonomous"],
                      ] as const
                    ).map(([mId, mLabel]) => (
                      <button
                        key={mId}
                        type="button"
                        onClick={() => {
                          setAgentMode(mId);
                          if (mId === "autonomous") setAllowScreen(true);
                        }}
                        className={`rounded-md px-2 py-0.5 text-[11px] font-medium inline-flex items-center gap-1 ${
                          agentMode === mId ? "btn-primary" : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                        }`}
                      >
                        {mId === "autonomous" && <Bot size={10} />}
                        {mLabel}
                      </button>
                    ))}
                  </div>

                  {engines.filter((e) => e.installed || e.id === "opencode").length > 1 && (
                    <select
                      value={activeEngineId}
                      onChange={(e) => void handleEngineSwitch(e.target.value)}
                      className="rounded-lg px-2 py-1 text-[11.5px] inset-surface"
                    >
                      {engines
                        .filter((e) => e.installed || e.id === "opencode")
                        .map((e) => (
                          <option key={e.id} value={e.id}>
                            {e.name}
                          </option>
                        ))}
                    </select>
                  )}

                  <select
                    value={selectedModel}
                    onChange={(e) => void handleModelChange(e.target.value)}
                    className="rounded-lg px-2.5 py-1 text-[11.5px] font-medium inset-surface max-w-[215px]"
                    title="Choose AI model (each model remembers its own thinking depth)"
                  >
                    {models.map((m) => (
                      <option key={m.id} value={m.id}>
                        {m.displayName} {m.isFree ? "• Free" : ""}
                      </option>
                    ))}
                  </select>

                  {availableEfforts.length > 0 && (
                    <div
                      className="inline-flex items-center gap-0.5 rounded-lg p-0.5 inset-surface"
                      title="Model thinking depth (defaults to Max, saved per model)"
                    >
                      {availableEfforts.map((eff) => (
                        <button
                          key={eff}
                          type="button"
                          onClick={() => void handleEffortChange(eff)}
                          className={`rounded-md px-2 py-0.5 text-[11px] font-medium ${
                            selectedEffort === eff ? "btn-primary" : "hover:bg-[var(--surface-elevated)]"
                          }`}
                        >
                          {EFFORT_LABELS[eff] || eff}
                        </button>
                      ))}
                    </div>
                  )}
                </div>

                <span className="text-[10.5px] hidden sm:inline" style={{ color: "var(--text-muted)" }}>
                  Per-model depth saved · Esc to stop
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Live Generative Canvas Side Stage (Visible cleanly across all desktop widths!) */}
      {hasSideCanvas && (
        <aside className="flex w-[340px] lg:w-[410px] xl:w-[460px] shrink-0 flex-col border-l hairline-divider bg-[var(--surface)] overflow-y-auto p-4 gap-4">
          <div className="flex items-center justify-between">
            <div>
              <div className="font-display text-[14px] font-semibold">Live Generative Canvas</div>
              <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                Generated purely with code
              </div>
            </div>
            <div className="flex items-center gap-1.5">
              {onOpenInCreatorStudio && activeArtifact && (
                <button
                  type="button"
                  onClick={() => onOpenInCreatorStudio(activeArtifact)}
                  className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11.5px] btn-primary"
                >
                  <span>Full Studio</span>
                  <ArrowUpRight size={11} />
                </button>
              )}
              <button
                type="button"
                onClick={() => {
                  setActiveProgram(null);
                  setActiveArtifact(null);
                }}
                className="rounded-lg p-1.5 btn-secondary"
              >
                <X size={13} />
              </button>
            </div>
          </div>

          {activeProgram ? (
            <GenerativeCanvasStage
              program={activeProgram}
              playing={artifactPlaying}
              onTogglePlay={() => setArtifactPlaying((v) => !v)}
              externalCursors={activeCursors.length >= 6 ? activeCursors : sideSwarmCursors}
              compact
              showTimeline
            />
          ) : activeArtifact ? (
            <CodeMediaRenderer
              project={activeArtifact}
              playing={artifactPlaying}
              onTogglePlay={() => setArtifactPlaying((v) => !v)}
              cursors={activeCursors.length >= 6 ? activeCursors : sideSwarmCursors}
            />
          ) : null}
        </aside>
      )}

      {/* OpenCode Desktop Context Window & Session Telemetry Split Pane */}
      {showContextPane && (
        <AriaContextInspector
          sessionTitle={activeThreadTitle}
          provider={latestProviderUsed}
          model={latestModelUsed}
          usage={latestContextUsage}
          messages={messages.map((m) => ({
            id: m.id,
            role: m.role,
            timestamp: m.timestamp,
            preview: m.text.slice(0, 120),
            fullText: m.text,
          }))}
          onClose={() => setShowContextPane(false)}
        />
      )}

      {/* RIGHT-HAND Chat Threads Rail (Moved cleanly to the right side!) */}
      {showThreadsRail && (
        <aside className="hidden md:flex w-[240px] shrink-0 flex-col border-l hairline-divider bg-[var(--sidebar)]">
          <div className="flex items-center justify-between gap-2 px-3 py-3 border-b hairline-divider">
            <button
              type="button"
              onClick={handleNewChat}
              className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-xl px-3 py-2 text-[12.5px] btn-primary"
            >
              <Plus size={14} />
              <span>New Chat</span>
            </button>
          </div>
          <div className="px-3 py-2">
            <div className="relative">
              <Search size={12} className="absolute left-2.5 top-2.5 opacity-50" />
              <input
                value={threadSearch}
                onChange={(e) => setThreadSearch(e.target.value)}
                placeholder="Search chats..."
                className="w-full rounded-lg pl-7 pr-2.5 py-1.5 text-[12px] inset-surface"
              />
            </div>
          </div>
          <div className="flex-1 overflow-y-auto px-2 pb-3 space-y-1">
            {filteredThreads.length === 0 ? (
              <p className="px-2 py-4 text-center text-[11.5px]" style={{ color: "var(--text-muted)" }}>
                Your chats with Aria appear here.
              </p>
            ) : (
              filteredThreads.map((th) => (
                <div
                  key={th.id}
                  className={`group flex items-center justify-between gap-1 rounded-xl px-2.5 py-2 cursor-pointer ${
                    activeThreadId === th.id ? "nav-item-active" : "nav-item"
                  }`}
                  onClick={() => void handleLoadThread(th.id)}
                >
                  <div className="min-w-0">
                    <div className="text-[12.5px] font-medium truncate">{th.title}</div>
                    <div className="text-[10.5px] truncate" style={{ color: "var(--text-muted)" }}>
                      {th.messageCount} messages
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={async (e) => {
                      e.stopPropagation();
                      if (!window.confirm(`Delete conversation "${th.title}"? This cannot be undone.`)) return;
                      const next = await api.ariaThreadDelete(th.id);
                      setThreads(next);
                      if (activeThreadId === th.id) handleNewChat();
                    }}
                    className="opacity-0 group-hover:opacity-100 p-1 rounded hover:text-red-500"
                    title="Delete chat"
                  >
                    <Trash2 size={12} />
                  </button>
                </div>
              ))
            )}
          </div>
        </aside>
      )}
    </div>
  );
}

export function DeskPilotDrawer({
  open,
  userName,
  onClose,
  onLaunched,
  onOpenInCreatorStudio,
}: {
  open: boolean;
  userName?: string;
  onClose: () => void;
  onLaunched?: () => void;
  onOpenInCreatorStudio?: (proj: CodeStudioProject) => void;
}) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex justify-end modal-backdrop">
      <div className="h-full w-full max-w-[960px] border-l hairline-divider bg-[var(--bg)] shadow-2xl">
        <DeskPilotPanel
          userName={userName}
          onClose={onClose}
          onLaunched={onLaunched}
          onOpenInCreatorStudio={(proj) => {
            onClose();
            onOpenInCreatorStudio?.(proj);
          }}
        />
      </div>
    </div>
  );
}
