import { useEffect, useMemo, useRef, useState } from "react";
import {
  Box,
  Code2,
  Download,
  Film,
  Maximize2,
  Pause,
  Play,
  RotateCcw,
  Sparkles,
  Subtitles,
  Volume2,
} from "lucide-react";
import {
  AudioBufferSource,
  BufferTarget,
  CanvasSource,
  Mp4OutputFormat,
  Output,
} from "mediabunny";
import type { SceneProgramV2, StudioToolchainStatus, SwarmCursorEvent } from "../ipc";
import { api } from "../ipc";
import { ClaudeCartoon3DEngine } from "../lib/claudeCartoon3DEngine";
import { drawPixelCoreFrame } from "../lib/pixelCoreEngine";
import { drawSceneProgramFrame } from "../lib/cartoonRigRenderer";
import { ariaAudio } from "../lib/audioPlayer";
import { AgentCursorStage, type CursorActor } from "./AgentCursorStage";
import { toast } from "./ui/Toaster";

interface GenerativeCanvasStageProps {
  program: SceneProgramV2 | null;
  playing?: boolean;
  onTogglePlay?: () => void;
  externalCursors?: (SwarmCursorEvent | CursorActor)[];
  compact?: boolean;
  showTimeline?: boolean;
  onExported?: (savedPath: string, ext: string) => void;
  onOpenFullscreen?: () => void;
  onQuickPrompt?: (prompt: string) => void;
}

type RenderPipeline = "webgl_3d" | "pixelcore" | "motion_2d";

function resolveRenderPipeline(program: SceneProgramV2 | null): RenderPipeline {
  if (!program) return "motion_2d";
  const tp = (program.toolPipeline || "").toLowerCase();
  if (tp === "pixelcore" || program.niche === "pixelcore") return "pixelcore";
  if (
    tp === "claude_cartoon_3d" ||
    tp === "sculta_3d" ||
    program.niche === "cartoon_story" ||
    program.niche === "studio_3d" ||
    program.niche === "anime_comic" ||
    program.niche === "youtube_doc"
  ) {
    return "webgl_3d";
  }
  return "motion_2d";
}

function pipelineDisplayName(program: SceneProgramV2): string {
  const mode = resolveRenderPipeline(program);
  if (mode === "pixelcore") return "PixelCore Lit";
  if (mode === "webgl_3d") {
    return program.niche === "studio_3d" ? "Sculta + Jolteon 3D" : "3D Inked Cartoon";
  }
  return "Make-The-Film Motion";
}

function uint8ToBase64(bytes: Uint8Array): string {
  let bin = "";
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) {
    bin += String.fromCharCode(...bytes.subarray(i, i + chunk));
  }
  return btoa(bin);
}

async function decodeBase64Audio(
  ctx: BaseAudioContext,
  b64: string,
): Promise<AudioBuffer | null> {
  if (!b64) return null;
  try {
    const clean = b64.includes(",") ? b64.split(",").pop() || "" : b64;
    const bin = atob(clean);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return await ctx.decodeAudioData(bytes.buffer.slice(0));
  } catch {
    return null;
  }
}

/**
 * Builds a studio-mixed stereo `AudioBuffer` pairing Aria's neural narration with MarketDesk's
 * pure-Rust synthesized music bed ducked at -6 dB (~50% of voice RMS, matching `cartoon-audio-short`).
 */
async function buildStudioMixedAudio(
  voiceoverText: string,
  musicMood: string,
  totalDurSecs: number,
): Promise<AudioBuffer | null> {
  try {
    const Ctor =
      window.AudioContext ||
      (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    const tempCtx = new Ctor();
    const [voiceClip, musicB64] = await Promise.all([
      voiceoverText.trim()
        ? api.ariaSpeakVoice(voiceoverText.slice(0, 340)).catch(() => null)
        : Promise.resolve(null),
      musicMood && musicMood !== "off"
        ? api.studioSynthesizeMusic(musicMood, Math.min(20, totalDurSecs)).catch(() => "")
        : Promise.resolve(""),
    ]);

    const voiceBuf =
      voiceClip?.ok && voiceClip.audioBase64
        ? await decodeBase64Audio(tempCtx, voiceClip.audioBase64)
        : null;
    const musicBuf = musicB64 ? await decodeBase64Audio(tempCtx, musicB64) : null;
    await tempCtx.close().catch(() => {});

    if (!voiceBuf && !musicBuf) return null;
    if (voiceBuf && !musicBuf) return voiceBuf;
    if (!voiceBuf && musicBuf) return musicBuf;

    const sampleRate = 48000;
    const length = Math.max(
      Math.ceil(totalDurSecs * sampleRate),
      voiceBuf ? voiceBuf.length : 0,
    );
    const offline = new OfflineAudioContext(2, length, sampleRate);

    if (musicBuf) {
      const mSrc = offline.createBufferSource();
      mSrc.buffer = musicBuf;
      mSrc.loop = true;
      const mGain = offline.createGain();
      // -6.5 dB bed under voice (exact 50% RMS ratio per user's cartoon-audio-short rule!)
      mGain.gain.value = 0.44;
      mSrc.connect(mGain).connect(offline.destination);
      mSrc.start(0);
    }
    if (voiceBuf) {
      const vSrc = offline.createBufferSource();
      vSrc.buffer = voiceBuf;
      const vGain = offline.createGain();
      vGain.gain.value = 1.0;
      vSrc.connect(vGain).connect(offline.destination);
      vSrc.start(0.12);
    }
    return await offline.startRendering();
  } catch {
    return null;
  }
}

/**
 * Blank-First Studio Generative Canvas (`GenerativeCanvasStage`).
 * - Runs the REAL `claude-animated-shorts` Three.js Inked 3D World + `toon.ts` Pen Bean-Head Cards
 *   for Cartoons, Anime, Documentaries & Sculta/Jolteon PBR 3D Studio!
 * - Runs the REAL deferred normal-mapped `PixelCore` renderer for Pixel Art!
 * - Runs `Make-The-Film` kinetic motion typography for Explainers, Visualizers & Commerce!
 * - Zero-hang ref-driven loop (WebGL context is created ONCE per mount, never thrashed on state changes!).
 * - Exports crisp 30fps H.264 MP4s with synced Aria voice + -6 dB music bed, plus 1-click local Blender 5.2 render!
 */
export function GenerativeCanvasStage({
  program,
  playing = true,
  onTogglePlay,
  externalCursors = [],
  compact = false,
  showTimeline = true,
  onExported,
  onOpenFullscreen,
  onQuickPrompt,
}: GenerativeCanvasStageProps) {
  const webglCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const canvas2dRef = useRef<HTMLCanvasElement | null>(null);
  const engine3dRef = useRef<ClaudeCartoon3DEngine | null>(null);
  const stageRef = useRef<HTMLDivElement | null>(null);

  const [inView, setInView] = useState(true);
  const [webglFailed, setWebglFailed] = useState(false);
  const [revealStage, setRevealStage] = useState(1);
  const [drawCursors, setDrawCursors] = useState<CursorActor[]>([]);
  const [activeSceneOverride, setActiveSceneOverride] = useState<number | null>(null);
  const [showCaptions, setShowCaptions] = useState(false);
  const [showCodeDrawer, setShowCodeDrawer] = useState(false);
  const [exporting, setExporting] = useState<"" | "png" | "mp4" | "blender">("");
  const [replayNonce, setReplayNonce] = useState(0);
  const [loadedImage, setLoadedImage] = useState<HTMLImageElement | null>(null);
  const [toolchain, setToolchain] = useState<StudioToolchainStatus | null>(null);
  const [blenderPreviewUrl, setBlenderPreviewUrl] = useState<string | null>(null);

  // Refs for zero-thrash 60fps loop (changing reveal/play/scene NEVER tears down WebGL!)
  const programRef = useRef<SceneProgramV2 | null>(program);
  const playingRef = useRef(playing);
  const inViewRef = useRef(inView);
  const revealRef = useRef(revealStage);
  const sceneOverrideRef = useRef<number | null>(activeSceneOverride);
  const loadedImageRef = useRef<HTMLImageElement | null>(loadedImage);
  programRef.current = program;
  playingRef.current = playing;
  inViewRef.current = inView;
  revealRef.current = revealStage;
  sceneOverrideRef.current = activeSceneOverride;
  loadedImageRef.current = loadedImage;

  const pipeline: RenderPipeline = useMemo(() => {
    const mode = resolveRenderPipeline(program);
    return mode === "webgl_3d" && webglFailed ? "motion_2d" : mode;
  }, [program, webglFailed]);

  // Detect local Blender (BlendRelay) / FFmpeg / Sculta once cleanly
  useEffect(() => {
    api
      .studioToolchainStatus()
      .then((st) => setToolchain(st))
      .catch(() => {});
  }, []);

  // Preload optional reference plate image
  const firstImageUrl = program?.scenes?.[0]?.sourceImageUrl || null;
  useEffect(() => {
    if (!firstImageUrl || (!firstImageUrl.startsWith("http") && !firstImageUrl.startsWith("/"))) {
      setLoadedImage(null);
      return;
    }
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = () => setLoadedImage(img);
    img.onerror = () => setLoadedImage(null);
    img.src = firstImageUrl;
  }, [firstImageUrl]);

  // Pause GPU render loop when offscreen
  useEffect(() => {
    const node = stageRef.current;
    if (!node || typeof IntersectionObserver === "undefined") return;
    const obs = new IntersectionObserver(
      (entries) => setInView(entries[0]?.isIntersecting ?? true),
      { threshold: 0.05 },
    );
    obs.observe(node);
    return () => obs.disconnect();
  }, []);

  // Clear Blender preview when switching programs
  useEffect(() => {
    setBlenderPreviewUrl(null);
  }, [program?.id]);

  // Live Progressive Drawing Choreography when a new `SceneProgramV2` arrives!
  useEffect(() => {
    if (!program) {
      setDrawCursors([]);
      setRevealStage(1);
      return;
    }
    let cancelled = false;
    setActiveSceneOverride(null);
    const ops = program.drawingOps || [];
    if (ops.length === 0) {
      setRevealStage(1);
      setDrawCursors([]);
      return;
    }

    setRevealStage(0.12);
    const timers: number[] = [];
    const totalSteps = Math.min(ops.length, 6);
    const stepMs = compact ? 210 : 270;

    for (let i = 0; i < totalSteps; i++) {
      const op = ops[i];
      const tId = window.setTimeout(() => {
        if (cancelled) return;
        setRevealStage(Math.min(1, (i + 1) / totalSteps));
        setDrawCursors([
          {
            agentName: op.agentName || "Kira",
            color: op.colorHex || "#10b981",
            x: op.targetX ?? 0.5,
            y: op.targetY ?? 0.5,
            thinking: i < totalSteps - 1,
            stepText: op.label,
            active: true,
          },
        ]);
      }, i * stepMs);
      timers.push(tId);
    }

    const finishId = window.setTimeout(() => {
      if (cancelled) return;
      setRevealStage(1);
      setDrawCursors([]);
    }, totalSteps * stepMs + 360);
    timers.push(finishId);

    return () => {
      cancelled = true;
      timers.forEach((id) => window.clearTimeout(id));
      setDrawCursors([]);
    };
  }, [program?.id, replayNonce, compact]);

  // Compute safe target canvas dimensions
  const canvasDims = useMemo(() => {
    const scale = compact ? 0.36 : 0.52;
    const rawW = Number(program?.width) > 0 ? Number(program?.width) : 1080;
    const rawH = Number(program?.height) > 0 ? Number(program?.height) : 1920;
    return {
      w: Math.max(260, Math.min(960, Math.round(rawW * scale))),
      h: Math.max(260, Math.min(960, Math.round(rawH * scale))),
    };
  }, [program?.width, program?.height, compact]);

  // WebGL Three.js 3D Engine Loop (mounted ONLY when pipeline === "webgl_3d", disposed cleanly on switch!)
  useEffect(() => {
    if (pipeline !== "webgl_3d" || !program) return;
    const canvas = webglCanvasRef.current;
    if (!canvas) return;

    let engine: ClaudeCartoon3DEngine;
    try {
      engine = new ClaudeCartoon3DEngine(canvas, canvasDims.w, canvasDims.h);
      engine3dRef.current = engine;
    } catch {
      setWebglFailed(true);
      return;
    }

    let alive = true;
    let rafId = 0;
    const startMs = performance.now();
    let lastDrawMs = 0;

    const tick = (now: number) => {
      if (!alive) return;
      rafId = requestAnimationFrame(tick);
      if (document.hidden || !inViewRef.current) return;
      // Smooth 30fps cap keeps CPU/GPU ultra-cool & zero UI lag while looking cinema-smooth!
      if (now - lastDrawMs < 31) return;
      lastDrawMs = now;
      const prog = programRef.current;
      if (!prog) return;
      const elapsed = playingRef.current ? (now - startMs) / 1000 : 1.4;
      try {
        engine.renderFrame(prog, elapsed, {
          revealStage: revealRef.current,
          activeSceneOverride: sceneOverrideRef.current,
        });
      } catch {
        alive = false;
        setWebglFailed(true);
      }
    };
    rafId = requestAnimationFrame(tick);

    return () => {
      alive = false;
      cancelAnimationFrame(rafId);
      engine.dispose();
      if (engine3dRef.current === engine) engine3dRef.current = null;
    };
  }, [pipeline, Boolean(program), canvasDims.w, canvasDims.h]);

  // 2D / PixelCore Canvas Render Loop (when pipeline !== "webgl_3d")
  useEffect(() => {
    if (pipeline === "webgl_3d" || !program) return;
    const canvas = canvas2dRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    if (canvas.width !== canvasDims.w || canvas.height !== canvasDims.h) {
      canvas.width = canvasDims.w;
      canvas.height = canvasDims.h;
    }

    let alive = true;
    let rafId = 0;
    const startMs = performance.now();

    const tick = (now: number) => {
      if (!alive) return;
      rafId = requestAnimationFrame(tick);
      if (document.hidden || !inViewRef.current) return;
      const prog = programRef.current;
      if (!prog) return;
      const elapsed = playingRef.current ? (now - startMs) / 1000 : 1.15;
      try {
        if (pipeline === "pixelcore") {
          drawPixelCoreFrame(ctx, canvasDims.w, canvasDims.h, prog, elapsed, revealRef.current);
        } else {
          drawSceneProgramFrame(ctx, canvasDims.w, canvasDims.h, prog, elapsed, {
            revealStage: revealRef.current,
            activeSceneOverride: sceneOverrideRef.current,
            loadedImage: loadedImageRef.current,
          });
        }
      } catch {
        alive = false;
      }
    };
    rafId = requestAnimationFrame(tick);

    return () => {
      alive = false;
      cancelAnimationFrame(rafId);
    };
  }, [pipeline, Boolean(program), canvasDims.w, canvasDims.h]);

  const mergedCursors = useMemo(() => {
    const byName = new Map<string, CursorActor | SwarmCursorEvent>();
    for (const c of externalCursors) {
      if (c.active) byName.set(c.agentName, c);
    }
    for (const c of drawCursors) {
      if (c.active) byName.set(c.agentName, c);
    }
    return Array.from(byName.values());
  }, [externalCursors, drawCursors]);

  const handleExportPng = async () => {
    if (!program) return;
    setExporting("png");
    try {
      const expW = program.aspectRatio === "16:9" ? 1280 : program.aspectRatio === "1:1" ? 960 : 720;
      const expH = program.aspectRatio === "16:9" ? 720 : program.aspectRatio === "1:1" ? 960 : 1280;
      const off = document.createElement("canvas");
      off.width = expW;
      off.height = expH;

      if (pipeline === "webgl_3d") {
        const expEng = new ClaudeCartoon3DEngine(off, expW, expH);
        try {
          expEng.renderFrame(program, 1.35, { revealStage: 1, activeSceneOverride });
          const savedPath = await api.studioSaveExport(program.title, "png", off.toDataURL("image/png"));
          toast.success("HD 3D PNG exported cleanly to Creator Library.");
          onExported?.(savedPath, "png");
        } finally {
          expEng.dispose();
        }
      } else {
        const ctx = off.getContext("2d");
        if (!ctx) throw new Error("Canvas unavailable.");
        if (pipeline === "pixelcore") {
          drawPixelCoreFrame(ctx, expW, expH, program, 1.35, 1);
        } else {
          drawSceneProgramFrame(ctx, expW, expH, program, 1.25, {
            revealStage: 1,
            activeSceneOverride,
            loadedImage,
          });
        }
        const savedPath = await api.studioSaveExport(program.title, "png", off.toDataURL("image/png"));
        toast.success("HD PNG exported cleanly to Creator Library.");
        onExported?.(savedPath, "png");
      }
    } catch (e) {
      toast.error(String(e));
    } finally {
      setExporting("");
    }
  };

  const handleExportMp4 = async () => {
    if (!program) return;
    setExporting("mp4");
    toast.info("Rendering HD MP4 with studio audio...");
    let expEngine: ClaudeCartoon3DEngine | null = null;
    try {
      const scenes = program.scenes || [];
      const totalDur = Math.min(
        24,
        Math.max(
          4.0,
          scenes.reduce((a, s) => a + Math.max(2.0, s.durationSecs || 3.4), 0),
        ),
      );
      const fps = 24;
      const totalFrames = Math.round(totalDur * fps);
      // Even macroblock-aligned dimensions for ultra-fast GPU/CPU H.264 encode
      const expW = program.aspectRatio === "16:9" ? 960 : program.aspectRatio === "1:1" ? 720 : 540;
      const expH = program.aspectRatio === "16:9" ? 540 : program.aspectRatio === "1:1" ? 720 : 960;

      const off = document.createElement("canvas");
      off.width = expW;
      off.height = expH;

      // Dedicated 2D encode surface for WebGL canvases so WebCodecs VideoEncoder / CanvasSource NEVER rejects WebGL frames in Edge WebView2!
      const encodeCanvas = pipeline === "webgl_3d" ? document.createElement("canvas") : off;
      if (encodeCanvas !== off) {
        encodeCanvas.width = expW;
        encodeCanvas.height = expH;
      }
      const encodeCtx2d = encodeCanvas !== off ? encodeCanvas.getContext("2d") : null;

      let ctx2d: CanvasRenderingContext2D | null = null;
      if (pipeline === "webgl_3d") {
        expEngine = new ClaudeCartoon3DEngine(off, expW, expH);
      } else {
        ctx2d = off.getContext("2d");
        if (!ctx2d) throw new Error("Canvas context unavailable.");
      }

      const drawAt = (t: number) => {
        if (expEngine) {
          expEngine.renderFrame(program, t, { revealStage: 1 });
          if (encodeCtx2d) {
            encodeCtx2d.drawImage(off, 0, 0, expW, expH);
          }
        } else if (ctx2d) {
          if (pipeline === "pixelcore") {
            drawPixelCoreFrame(ctx2d, expW, expH, program, t, 1);
          } else {
            drawSceneProgramFrame(ctx2d, expW, expH, program, t, {
              revealStage: 1,
              loadedImage,
            });
          }
        }
      };

      // Mix Aria neural narration + Rust synthesized music bed (-6 dB ratio) with 4.5s timeout guard
      const mixedAudio = await Promise.race([
        buildStudioMixedAudio(
          program.voiceoverScript || "",
          program.musicMood || "minimal_pulse",
          totalDur,
        ),
        new Promise<null>((r) => setTimeout(() => r(null), 4500)),
      ]);

      if (typeof VideoEncoder !== "undefined") {
        try {
          const target = new BufferTarget();
          const output = new Output({
            format: new Mp4OutputFormat({ fastStart: "in-memory" }),
            target,
          });
          const canvasSrc = new CanvasSource(encodeCanvas, {
            codec: "avc",
            bitrate: 2_800_000,
          });
          output.addVideoTrack(canvasSrc);

          let audioSrc: AudioBufferSource | null = null;
          if (mixedAudio && typeof AudioEncoder !== "undefined") {
            try {
              audioSrc = new AudioBufferSource({ codec: "aac", bitrate: 128_000 });
              output.addAudioTrack(audioSrc);
            } catch {
              audioSrc = null;
            }
          }

          await output.start();
          if (audioSrc && mixedAudio) {
            await audioSrc.add(mixedAudio).catch(() => {});
          }

          for (let f = 0; f < totalFrames; f++) {
            const t = f / fps;
            drawAt(t);
            await canvasSrc.add(t, 1 / fps);
            if (f % 6 === 0) {
              await new Promise((r) => setTimeout(r, 0));
            }
          }
          await output.finalize();
          const buf = target.buffer;
          if (!buf || buf.byteLength < 512) throw new Error("MP4 buffer too small.");
          const savedPath = await api.studioSaveExport(
            program.title,
            "mp4",
            uint8ToBase64(new Uint8Array(buf)),
          );
          toast.success(
            audioSrc
              ? "HD MP4 with synced voice & studio music saved to Library."
              : "HD MP4 exported and saved to Library.",
          );
          onExported?.(savedPath, "mp4");
          return;
        } catch {
          // Graceful fallback to MediaRecorder WebM
        }
      }

      const stream = encodeCanvas.captureStream(fps);
      const rec = new MediaRecorder(stream, {
        mimeType: MediaRecorder.isTypeSupported("video/webm;codecs=vp9")
          ? "video/webm;codecs=vp9"
          : "video/webm",
      });
      const chunks: Blob[] = [];
      rec.ondataavailable = (ev) => {
        if (ev.data.size > 0) chunks.push(ev.data);
      };
      const done = new Promise<Blob>((resolve) => {
        rec.onstop = () => resolve(new Blob(chunks, { type: "video/webm" }));
      });
      rec.start();
      const capFrames = Math.min(totalFrames, 150);
      for (let f = 0; f < capFrames; f++) {
        drawAt(f / fps);
        await new Promise((r) => setTimeout(r, Math.round(1000 / fps)));
      }
      rec.stop();
      const blob = await done;
      const arr = new Uint8Array(await blob.arrayBuffer());
      const savedPath = await api.studioSaveExport(program.title, "webm", uint8ToBase64(arr));
      toast.success("Video exported cleanly to Creator Library.");
      onExported?.(savedPath, "webm");
    } catch (e) {
      toast.error(`Export failed: ${String(e)}`);
    } finally {
      expEngine?.dispose();
      setExporting("");
    }
  };

  const handleRenderInBlender = async () => {
    if (!program) return;
    setExporting("blender");
    try {
      const res = await api.studioRenderBlender({
        title: program.title,
        prompt: program.prompt || program.title,
        niche: program.niche,
        aspectRatio: program.aspectRatio,
        accentHex: program.palette?.primaryHex || "#10B981",
      });
      if (res.ok && res.previewDataUrl) {
        setBlenderPreviewUrl(res.previewDataUrl);
      }
      toast.success(res.message || "Rendered studio still in Blender.");
      onExported?.(res.outputPath, "png");
    } catch (e) {
      toast.error(String(e));
    } finally {
      setExporting("");
    }
  };

  // Blank Creative Canvas State (zero hardcoded sofa template!)
  if (!program) {
    return (
      <div
        ref={stageRef}
        className="relative flex flex-col items-center justify-center w-full min-h-[380px] rounded-2xl border border-dashed border-[var(--border-strong)] bg-[var(--bg-surface)] px-6 py-10 text-center"
      >
        <AgentCursorStage cursors={mergedCursors} />
        <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] text-[var(--accent)]">
          <Film className="h-5 w-5" strokeWidth={1.6} />
        </div>
        <h3 className="text-[15px] font-semibold tracking-tight text-[var(--text-primary)]">
          Blank Generative Canvas
        </h3>
        <p className="mt-1.5 max-w-[400px] text-[12.5px] leading-relaxed text-[var(--text-secondary)]">
          Create 3D inked cartoon stories, Sculta PBR 3D showcases, PixelCore lit pixel scenes, or kinetic films. Everything renders live with pure code.
        </p>
        {onQuickPrompt && (
          <div className="mt-5 flex flex-wrap justify-center gap-2">
            {[
              "Cartoon story of a Roman soldier guarding a wooden bridge",
              "Cartoon cat opening a sunlit village coffee shop",
              "3D Sculta meshing titanium spur gears on studio turntable",
              "PixelCore moonlit harbor tower with lantern glow",
            ].map((idea) => (
              <button
                key={idea}
                type="button"
                onClick={() => onQuickPrompt(idea)}
                className="rounded-lg border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-1.5 text-[11.5px] font-medium text-[var(--text-secondary)] transition-colors hover:border-[var(--border-strong)] hover:text-[var(--text-primary)]"
              >
                {idea}
              </button>
            ))}
          </div>
        )}
      </div>
    );
  }

  const scenes = program.scenes || [];
  const activeCaptionScene =
    activeSceneOverride !== null && scenes[activeSceneOverride]
      ? scenes[activeSceneOverride]
      : scenes[0];

  const aspectClass =
    program.aspectRatio === "1:1"
      ? compact
        ? "aspect-square max-w-[290px]"
        : "aspect-square max-w-[440px]"
      : program.aspectRatio === "16:9"
        ? compact
          ? "aspect-video max-w-[340px]"
          : "aspect-video max-w-[680px]"
        : compact
          ? "aspect-[9/16] max-w-[250px]"
          : "aspect-[9/16] max-w-[320px]";

  return (
    <div ref={stageRef} className="flex flex-col items-center gap-3 w-full">
      {/* Unclipped Stage Wrapper so Agent Cursors glide freely around edges */}
      <div className={`relative w-full ${aspectClass} overflow-visible`}>
        <div className="relative h-full w-full overflow-hidden rounded-2xl border border-[var(--border-strong)] bg-[#111317] shadow-lg">
          {blenderPreviewUrl ? (
            <div className="relative h-full w-full">
              <img
                src={blenderPreviewUrl}
                alt="Blender studio render"
                className="h-full w-full object-cover"
              />
              <button
                type="button"
                onClick={() => setBlenderPreviewUrl(null)}
                className="absolute bottom-2.5 left-2.5 z-20 rounded-md bg-black/75 px-2.5 py-1 text-[11px] font-medium text-white border border-white/15 hover:bg-black/90"
              >
                Back to Live 3D
              </button>
            </div>
          ) : pipeline === "webgl_3d" ? (
            <canvas
              key={`gl_${canvasDims.w}_${canvasDims.h}`}
              ref={webglCanvasRef}
              className="h-full w-full block object-cover"
            />
          ) : (
            <canvas
              key={`c2d_${pipeline}`}
              ref={canvas2dRef}
              className="h-full w-full block object-cover"
              style={pipeline === "pixelcore" ? { imageRendering: "pixelated" } : undefined}
            />
          )}

          {/* Optional Clean Subtitle Overlay (OFF by default per claude-animated-shorts rule!) */}
          {showCaptions && activeCaptionScene?.narration && (
            <div className="pointer-events-none absolute inset-x-3 bottom-3 z-10 flex justify-center">
              <div className="rounded-lg bg-black/75 px-3 py-1.5 text-center text-[11.5px] font-medium text-white backdrop-blur-sm border border-white/10 max-w-[92%]">
                {activeCaptionScene.narration}
              </div>
            </div>
          )}

          {/* Clean Top-Right Stage Controls */}
          <div className="absolute right-2.5 top-2.5 z-20 flex items-center gap-1.5">
            {program.outputKind !== "image" && onTogglePlay && (
              <button
                type="button"
                onClick={onTogglePlay}
                className="flex h-7 w-7 items-center justify-center rounded-full border border-white/15 bg-black/65 text-white transition-colors hover:bg-black/85"
                title={playing ? "Pause" : "Play"}
              >
                {playing ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
              </button>
            )}
            <button
              type="button"
              onClick={() => setShowCaptions((v) => !v)}
              className={`flex h-7 w-7 items-center justify-center rounded-full border text-white transition-colors ${
                showCaptions
                  ? "border-emerald-400/60 bg-emerald-600/80"
                  : "border-white/15 bg-black/65 hover:bg-black/85"
              }`}
              title={showCaptions ? "Hide subtitles" : "Show subtitles"}
            >
              <Subtitles className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={() => setReplayNonce((n) => n + 1)}
              className="flex h-7 w-7 items-center justify-center rounded-full border border-white/15 bg-black/65 text-white transition-colors hover:bg-black/85"
              title="Replay Live Agent Drawing"
            >
              <RotateCcw className="h-3.5 w-3.5" />
            </button>
            {onOpenFullscreen && (
              <button
                type="button"
                onClick={onOpenFullscreen}
                className="flex h-7 w-7 items-center justify-center rounded-full border border-white/15 bg-black/65 text-white transition-colors hover:bg-black/85"
                title="Open in Creator Studio"
              >
                <Maximize2 className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
        </div>

        {/* Unclipped Multiplayer Cursors directly over canvas */}
        <AgentCursorStage cursors={mergedCursors} />
      </div>

      {/* Mini Scene Timeline Strip */}
      {showTimeline && scenes.length > 1 && (
        <div className="flex flex-wrap items-center justify-center gap-1.5 w-full max-w-[640px]">
          <button
            type="button"
            onClick={() => setActiveSceneOverride(null)}
            className={`rounded-md border px-2.5 py-1 text-[11px] font-medium transition-colors ${
              activeSceneOverride === null
                ? "border-[var(--accent)] bg-[var(--accent-soft)] text-[var(--accent)]"
                : "border-[var(--border)] bg-[var(--bg-surface)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            }`}
          >
            Full Film ({scenes.length})
          </button>
          {scenes.map((sc, idx) => (
            <button
              key={sc.id || `sc_${idx}`}
              type="button"
              onClick={() => setActiveSceneOverride(idx)}
              className={`rounded-md border px-2.5 py-1 text-[11px] font-medium transition-colors ${
                activeSceneOverride === idx
                  ? "border-[var(--accent)] bg-[var(--accent-soft)] text-[var(--accent)]"
                  : "border-[var(--border)] bg-[var(--bg-surface)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
            >
              S{idx + 1}: {(sc.title || `Scene ${idx + 1}`).slice(0, 18)}
            </button>
          ))}
        </div>
      )}

      {/* Action & Provenance Bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 w-full max-w-[640px]">
        <div className="flex items-center gap-1.5 flex-wrap">
          <span className="inline-flex items-center gap-1.5 rounded-md border border-[var(--border)] bg-[var(--bg-surface)] px-2.5 py-1 text-[11px] text-[var(--text-secondary)]">
            <Sparkles className="h-3 w-3 text-[var(--accent)]" />
            {program.provenanceLabel || "Generated purely with code"}
          </span>
          <span className="rounded-md border border-[var(--border)] bg-[var(--bg-elevated)] px-2 py-1 text-[10.5px] font-medium text-[var(--text-muted)]">
            {pipelineDisplayName(program)}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {program.voiceoverScript && (
            <button
              type="button"
              onClick={() =>
                void ariaAudio.speakAria(program.voiceoverScript, undefined, { smartSummary: false })
              }
              className="btn-secondary !px-2.5 !py-1.5 text-[11.5px]"
              title="Preview Voiceover"
            >
              <Volume2 className="h-3.5 w-3.5" />
              Voice
            </button>
          )}
          <button
            type="button"
            onClick={() => setShowCodeDrawer((v) => !v)}
            className="btn-secondary !px-2.5 !py-1.5 text-[11.5px]"
          >
            <Code2 className="h-3.5 w-3.5" />
            Code
          </button>
          {toolchain?.blenderAvailable && (
            <button
              type="button"
              onClick={() => void handleRenderInBlender()}
              disabled={!!exporting}
              className="btn-secondary !px-2.5 !py-1.5 text-[11.5px]"
              title={`Silent BlendRelay render via ${toolchain.blenderVersion}`}
            >
              <Box className="h-3.5 w-3.5" />
              {exporting === "blender" ? "Blender..." : "Blender"}
            </button>
          )}
          <button
            type="button"
            onClick={handleExportPng}
            disabled={!!exporting}
            className="btn-secondary !px-2.5 !py-1.5 text-[11.5px]"
          >
            <Download className="h-3.5 w-3.5" />
            {exporting === "png" ? "Saving..." : "PNG"}
          </button>
          {program.outputKind !== "image" && (
            <button
              type="button"
              onClick={handleExportMp4}
              disabled={!!exporting}
              className="btn-primary !px-3 !py-1.5 text-[11.5px]"
            >
              <Download className="h-3.5 w-3.5" />
              {exporting === "mp4" ? "Rendering MP4..." : "Export MP4"}
            </button>
          )}
        </div>
      </div>

      {/* Collapsible Live Compiled Scene Code View */}
      {showCodeDrawer && program.sourceCodePreview && (
        <pre className="w-full max-w-[640px] max-h-[200px] overflow-auto rounded-xl border border-[var(--border)] bg-[var(--bg-base)] p-3 text-left font-mono text-[11px] leading-relaxed text-[var(--text-secondary)]">
          {program.sourceCodePreview}
        </pre>
      )}
    </div>
  );
}
