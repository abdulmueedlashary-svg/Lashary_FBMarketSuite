import { useEffect, useRef, useState } from "react";
import { Download, Pause, Play, Sparkles, Maximize2 } from "lucide-react";
import { Output, Mp4OutputFormat, BufferTarget, CanvasSource } from "mediabunny";
import type { CodeStudioProject, SwarmCursorEvent } from "../ipc";
import { api } from "../ipc";
import { AgentCursorStage, type CursorActor } from "./AgentCursorStage";
import { GenerativeCanvasStage } from "./GenerativeCanvasStage";
import { toast } from "./ui/Toaster";

interface CodeMediaRendererProps {
  project: CodeStudioProject;
  playing?: boolean;
  onTogglePlay?: () => void;
  cursors?: (SwarmCursorEvent | CursorActor)[];
  compact?: boolean;
  onExported?: (savedPath: string, ext: string) => void;
  onOpenFullscreen?: () => void;
}

function easeOutExpo(t: number): number {
  return t >= 1 ? 1 : 1 - Math.pow(2, -10 * t);
}

function springSettle(t: number): number {
  const x = Math.max(0, Math.min(1, t));
  return 1 - Math.exp(-6.5 * x) * Math.cos(10.5 * x);
}

function drawRoundedRect(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  r: number,
) {
  const rad = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + rad, y);
  ctx.arcTo(x + w, y, x + w, y + h, rad);
  ctx.arcTo(x + w, y + h, x, y + h, rad);
  ctx.arcTo(x, y + h, x, y, rad);
  ctx.arcTo(x, y, x + w, y, rad);
  ctx.closePath();
}

function wrapLines(ctx: CanvasRenderingContext2D, text: string, maxW: number): string[] {
  const words = text.split(/\s+/).filter(Boolean);
  const lines: string[] = [];
  let current = "";
  for (const w of words) {
    const test = current ? `${current} ${w}` : w;
    if (ctx.measureText(test).width > maxW && current) {
      lines.push(current);
      current = w;
    } else {
      current = test;
    }
  }
  if (current) lines.push(current);
  return lines.slice(0, 3);
}

function drawFrameToCanvas(
  ctx: CanvasRenderingContext2D,
  w: number,
  h: number,
  project: CodeStudioProject,
  elapsedSec: number,
  includeSafeZone: boolean,
) {
  const accent = project.accentHex || "#10B981";
  const scenes = project.scenes && project.scenes.length > 0 ? project.scenes : [
    {
      id: "default",
      role: "hook",
      headline: project.title,
      subline: project.priceTag,
      badge: "FEATURED",
      durationSecs: 3,
      transition: "blur_resolve",
      cameraZoom: 1.04,
    },
  ];
  const totalDur = Math.max(
    1,
    scenes.reduce((acc, s) => acc + Math.max(1.2, s.durationSecs || 2.8), 0),
  );
  const loopT = project.outputKind === "image" ? 1.15 : elapsedSec % totalDur;

  let sceneIdx = 0;
  let localT = loopT;
  let accDur = 0;
  for (let i = 0; i < scenes.length; i++) {
    const d = Math.max(1.2, scenes[i].durationSecs || 2.8);
    if (loopT < accDur + d || i === scenes.length - 1) {
      sceneIdx = i;
      localT = Math.max(0, loopT - accDur);
      break;
    }
    accDur += d;
  }
  const beat = scenes[sceneIdx];
  const beatDur = Math.max(1.2, beat.durationSecs || 2.8);
  const beatPct = Math.min(1, localT / beatDur);
  const enter = easeOutExpo(Math.min(1, localT / 0.58));

  // 1. Studio Obsidian Backdrop + Subtle Key Light Sweep
  ctx.fillStyle = project.bgHex || "#0D0F12";
  ctx.fillRect(0, 0, w, h);

  const sweepX = w * (0.28 + 0.44 * (0.5 + 0.5 * Math.sin(elapsedSec * 0.7)));
  const sweepY = h * (0.22 + 0.12 * Math.cos(elapsedSec * 0.5));
  const bgGlow = ctx.createRadialGradient(sweepX, sweepY, 10, sweepX, sweepY, Math.max(w, h) * 0.75);
  bgGlow.addColorStop(0, `${accent}30`);
  bgGlow.addColorStop(0.45, `${accent}0d`);
  bgGlow.addColorStop(1, "rgba(13,15,18,0)");
  ctx.fillStyle = bgGlow;
  ctx.fillRect(0, 0, w, h);

  // Subtle architectural grid lines
  ctx.strokeStyle = "rgba(255,255,255,0.035)";
  ctx.lineWidth = 1;
  const gridStep = Math.max(16, Math.round(Math.min(w, h) / 9));
  for (let gx = gridStep; gx < w; gx += gridStep) {
    ctx.beginPath();
    ctx.moveTo(gx, 0);
    ctx.lineTo(gx, h);
    ctx.stroke();
  }

  // 2. Engine-Specific Centerpiece Visual
  const cx = w * 0.5;
  const cy = h * (project.aspectRatio === "16:9" ? 0.46 : 0.43);
  const scaleUnit = Math.min(w, h);

  if (project.engine === "sculta_3d") {
    // Sculta + Jolteon 3-Point PBR Studio Turntable
    const rot = elapsedSec * (project.lighting?.orbitSpeed || 0.65) * 1.4;
    const pedW = scaleUnit * 0.52;
    const pedH = scaleUnit * 0.14;
    const floorY = cy + scaleUnit * 0.16;

    // Glossy Floor Reflection
    const floorGrad = ctx.createRadialGradient(cx, floorY, 6, cx, floorY, pedW * 0.95);
    floorGrad.addColorStop(0, `${accent}44`);
    floorGrad.addColorStop(0.6, "rgba(255,255,255,0.05)");
    floorGrad.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = floorGrad;
    ctx.beginPath();
    ctx.ellipse(cx, floorY + pedH * 0.35, pedW * 0.82, pedH * 0.72, 0, 0, Math.PI * 2);
    ctx.fill();

    // Rotating Studio Pedestal Disk
    ctx.fillStyle = "#191e26";
    ctx.strokeStyle = `${accent}99`;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.ellipse(cx, floorY, pedW * 0.52, pedH * 0.48, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    // Parametric 3D Rotating Isometric Product Prism with Rim Specular
    const bw = scaleUnit * 0.24;
    const bh = scaleUnit * 0.26;
    const bob = Math.sin(elapsedSec * 2.1) * (scaleUnit * 0.015);
    const cosR = Math.cos(rot);
    const sinR = Math.sin(rot);
    const dx1 = cosR * bw * 0.62;
    const dx2 = -sinR * bw * 0.62;
    const topY = floorY - bh - scaleUnit * 0.04 + bob;
    const botY = floorY - scaleUnit * 0.03 + bob;

    // Left lit face
    ctx.beginPath();
    ctx.moveTo(cx, topY + 24);
    ctx.lineTo(cx + dx1, topY);
    ctx.lineTo(cx + dx1, botY - 22);
    ctx.lineTo(cx, botY);
    ctx.closePath();
    const f1 = ctx.createLinearGradient(cx, topY, cx + dx1, botY);
    f1.addColorStop(0, "#2f3745");
    f1.addColorStop(1, "#151921");
    ctx.fillStyle = f1;
    ctx.fill();
    ctx.strokeStyle = `${accent}aa`;
    ctx.lineWidth = 1.5;
    ctx.stroke();

    // Right rim-lit face
    ctx.beginPath();
    ctx.moveTo(cx, topY + 24);
    ctx.lineTo(cx + dx2, topY);
    ctx.lineTo(cx + dx2, botY - 22);
    ctx.lineTo(cx, botY);
    ctx.closePath();
    const f2 = ctx.createLinearGradient(cx, topY, cx + dx2, botY);
    f2.addColorStop(0, accent);
    f2.addColorStop(1, "#0f172a");
    ctx.fillStyle = f2;
    ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,0.28)";
    ctx.stroke();

    // Top specular plane
    ctx.beginPath();
    ctx.moveTo(cx, topY + 24);
    ctx.lineTo(cx + dx1, topY);
    ctx.lineTo(cx + dx1 + dx2, topY - 24);
    ctx.lineTo(cx + dx2, topY);
    ctx.closePath();
    ctx.fillStyle = "#3f4959";
    ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,0.35)";
    ctx.stroke();
  } else if (project.engine === "pixelcore") {
    // PixelCore WebGL2-Style Normal-Mapped Lit Pixel Matrix
    const cols = 12;
    const rows = 12;
    const cell = Math.max(8, Math.floor((scaleUnit * 0.44) / cols));
    const gridW = cols * cell;
    const gridH = rows * cell;
    const startX = cx - gridW / 2;
    const startY = cy - gridH / 2 - scaleUnit * 0.04;
    const lightX = startX + gridW * (0.5 + 0.45 * Math.cos(elapsedSec * 2.2));
    const lightY = startY + gridH * (0.5 + 0.45 * Math.sin(elapsedSec * 1.7));

    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        // Stylized symmetric emblem pattern
        const distC = Math.abs(c - (cols - 1) / 2);
        const distR = Math.abs(r - (rows - 1) / 2);
        const activePx = distC + distR < 6.4 && !(distC < 1.2 && distR < 1.2);
        if (!activePx) continue;
        const px = startX + c * cell;
        const py = startY + r * cell;
        const dx = px + cell / 2 - lightX;
        const dy = py + cell / 2 - lightY;
        const dist = Math.hypot(dx, dy);
        const spec = Math.max(0.18, 1 - dist / (gridW * 0.85));
        ctx.fillStyle = spec > 0.72 ? "#ffffff" : accent;
        ctx.globalAlpha = 0.32 + spec * 0.68;
        ctx.fillRect(px + 1, py + 1, cell - 2, cell - 2);
      }
    }
    ctx.globalAlpha = 1;
  } else {
    // make-the-film & editorial_poster: Sculptural Glass Feature Card with Camera Zoom
    const cardW = w * (project.aspectRatio === "16:9" ? 0.56 : 0.82);
    const cardH = h * (project.aspectRatio === "16:9" ? 0.46 : 0.34);
    const zoom = 0.96 + 0.05 * springSettle(Math.min(1, localT / 0.85));
    ctx.save();
    ctx.translate(cx, cy - h * 0.03);
    ctx.scale(zoom, zoom);
    drawRoundedRect(ctx, -cardW / 2, -cardH / 2, cardW, cardH, 22);
    const cardGrad = ctx.createLinearGradient(-cardW / 2, -cardH / 2, cardW / 2, cardH / 2);
    cardGrad.addColorStop(0, "rgba(255,255,255,0.08)");
    cardGrad.addColorStop(1, "rgba(255,255,255,0.02)");
    ctx.fillStyle = cardGrad;
    ctx.fill();
    ctx.strokeStyle = `${accent}55`;
    ctx.lineWidth = 1.5;
    ctx.stroke();

    // Accent specular top edge
    ctx.fillStyle = accent;
    drawRoundedRect(ctx, -cardW * 0.38, -cardH / 2 + 16, cardW * 0.28 * enter, 4, 2);
    ctx.fill();
    ctx.restore();
  }

  // 3. Strictly Measured Top-Baseline Editorial Typography (ZERO badge/headline overlap!)
  const padX = w * 0.085;
  const maxTextW = w - padX * 2;
  let textCursorY = project.aspectRatio === "16:9" ? h * 0.1 : h * 0.09;

  ctx.save();
  ctx.textBaseline = "top";
  ctx.textAlign = "start";

  // Top Badge Pill
  if (beat.badge) {
    ctx.globalAlpha = enter;
    const badgeFont = Math.max(10, Math.round(scaleUnit * 0.022));
    ctx.font = `600 ${badgeFont}px "JetBrains Mono Variable", monospace`;
    const badgeW = Math.min(maxTextW, ctx.measureText(beat.badge).width + 24);
    const badgeH = badgeFont + 12;
    drawRoundedRect(ctx, padX, textCursorY, badgeW, badgeH, 999);
    ctx.fillStyle = "rgba(255,255,255,0.09)";
    ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,0.18)";
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.fillStyle = "#f4f6f9";
    ctx.fillText(beat.badge, padX + 12, textCursorY + 6, badgeW - 24);
    textCursorY += badgeH + Math.max(12, Math.round(scaleUnit * 0.02));
  }

  // Kinetic Masked Headline
  const headSize = Math.round(scaleUnit * (project.aspectRatio === "16:9" ? 0.062 : 0.066));
  const headLineH = Math.round(headSize * 1.18);
  ctx.font = `700 ${headSize}px "Plus Jakarta Sans Variable", "Segoe UI", sans-serif`;
  const lines = wrapLines(ctx, beat.headline || project.title, maxTextW);
  lines.forEach((line, idx) => {
    const lineEnter = easeOutExpo(Math.max(0, Math.min(1, (localT - idx * 0.09) / 0.52)));
    ctx.save();
    ctx.globalAlpha = lineEnter;
    ctx.fillStyle = "#f4f6f9";
    ctx.fillText(line, padX, textCursorY + (1 - lineEnter) * 14, maxTextW);
    ctx.restore();
    textCursorY += headLineH;
  });

  // Subline & Price Anchor
  const subSize = Math.round(scaleUnit * 0.03);
  ctx.font = `500 ${subSize}px "Instrument Sans Variable", "Segoe UI", sans-serif`;
  ctx.fillStyle = "rgba(240,242,245,0.78)";
  ctx.globalAlpha = easeOutExpo(Math.max(0, Math.min(1, (localT - 0.16) / 0.5)));
  const subTxt = beat.subline || project.priceTag;
  if (subTxt) {
    ctx.fillText(subTxt, padX, textCursorY + 8, maxTextW);
  }
  ctx.restore();
  ctx.globalAlpha = 1;

  // 4. Word-by-Word Kinetic Captions Overlay
  if (project.captionStyle !== "off" && project.outputKind !== "image") {
    const words = (project.voiceoverScript || project.title).split(/\s+/).filter(Boolean);
    if (words.length > 0) {
      const wordIdx = Math.floor((loopT / totalDur) * words.length) % words.length;
      const chunkStart = Math.max(0, wordIdx - 1);
      const chunk = words.slice(chunkStart, chunkStart + 3).join(" ");
      const capY = h * (project.aspectRatio === "16:9" ? 0.8 : 0.76);
      const capSize = Math.round(scaleUnit * (project.captionStyle === "bold_pop" ? 0.046 : 0.036));
      ctx.font = `700 ${capSize}px "Plus Jakarta Sans Variable", sans-serif`;
      const tw = ctx.measureText(chunk).width + 32;
      const th = capSize + 20;
      drawRoundedRect(ctx, cx - tw / 2, capY - th / 2, tw, th, 12);
      ctx.fillStyle = project.captionStyle === "bold_pop" ? accent : "rgba(13,15,18,0.82)";
      ctx.fill();
      ctx.strokeStyle = "rgba(255,255,255,0.18)";
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.fillStyle = "#ffffff";
      ctx.textAlign = "center";
      ctx.fillText(chunk, cx, capY + capSize * 0.34);
      ctx.textAlign = "start";
    }
  }

  // 5. Scene Timeline Indicator Dots
  if (project.outputKind !== "image" && scenes.length > 1) {
    const barW = w * 0.42;
    const segW = (barW - (scenes.length - 1) * 6) / scenes.length;
    const barX = cx - barW / 2;
    const barY = h - Math.max(44, Math.round(scaleUnit * 0.082));
    scenes.forEach((_, idx) => {
      const x = barX + idx * (segW + 6);
      ctx.fillStyle = "rgba(255,255,255,0.16)";
      drawRoundedRect(ctx, x, barY, segW, 3.5, 2);
      ctx.fill();
      const fillRatio = idx < sceneIdx ? 1 : idx === sceneIdx ? beatPct : 0;
      if (fillRatio > 0) {
        ctx.fillStyle = accent;
        drawRoundedRect(ctx, x, barY, segW * fillRatio, 3.5, 2);
        ctx.fill();
      }
    });
  }

  // 6. Platform Safe Zone Guides (Preview Only — Never Baked Into Final Export!)
  if (includeSafeZone && project.safeZone && project.safeZone !== "clean") {
    ctx.save();
    ctx.strokeStyle = "rgba(245, 158, 11, 0.55)";
    ctx.setLineDash([6, 6]);
    ctx.lineWidth = 1.5;
    const topSafe = h * 0.13;
    const botSafe = h * 0.2;
    const rightSafe = project.safeZone === "tiktok" ? w * 0.16 : w * 0.12;
    ctx.strokeRect(w * 0.05, topSafe, w - w * 0.05 - rightSafe, h - topSafe - botSafe);
    ctx.setLineDash([]);
    ctx.fillStyle = "rgba(245, 158, 11, 0.85)";
    ctx.font = `600 ${Math.max(10, Math.round(scaleUnit * 0.02))}px "JetBrains Mono Variable", monospace`;
    ctx.fillText(`${project.safeZone.toUpperCase()} SAFE ZONE`, w * 0.06, topSafe - 8);
    ctx.restore();
  }

  // 7. MANDATORY Bottom Code Provenance Stamp (NEVER "AI Image")
  const stampText = project.provenanceLabel || "Generated purely with code";
  const stampFont = Math.max(10, Math.round(scaleUnit * 0.02));
  ctx.font = `500 ${stampFont}px "Instrument Sans Variable", sans-serif`;
  ctx.fillStyle = "rgba(255,255,255,0.52)";
  ctx.textAlign = "center";
  ctx.fillText(stampText, cx, h - Math.max(14, Math.round(scaleUnit * 0.026)));
  ctx.textAlign = "start";
}

function uint8ToBase64(bytes: Uint8Array): string {
  let bin = "";
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) {
    bin += String.fromCharCode(...bytes.subarray(i, i + chunk));
  }
  return btoa(bin);
}

/**
 * Live 60fps Pure-Code Motion/3D/Pixel Renderer with WebCodecs + `mediabunny` H.264 MP4 export,
 * MediaRecorder fallback, HD PNG export, multiplayer Agent Cursors, and mandatory
 * `"Generated purely with code"` footer stamp.
 */
export function CodeMediaRenderer({
  project,
  playing = true,
  onTogglePlay,
  cursors = [],
  compact = false,
  onExported,
  onOpenFullscreen,
}: CodeMediaRendererProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [exporting, setExporting] = useState(false);
  const [exportPct, setExportPct] = useState(0);
  const [inView, setInView] = useState(true);

  // Zero-idle GPU: pause render loop when scrolled offscreen or app minimized
  useEffect(() => {
    const node = containerRef.current;
    if (!node || typeof IntersectionObserver === "undefined") return;
    const obs = new IntersectionObserver(
      (entries) => setInView(entries[0]?.isIntersecting ?? true),
      { threshold: 0.05 },
    );
    obs.observe(node);
    return () => obs.disconnect();
  }, []);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    // Preview resolution scaled cleanly for buttery 60fps
    const scale = compact ? 0.32 : 0.5;
    const baseW = Number(project.width) > 0 ? Number(project.width) : 720;
    const baseH = Number(project.height) > 0 ? Number(project.height) : 1280;
    const cw = Math.max(240, Math.round(baseW * scale));
    const ch = Math.max(240, Math.round(baseH * scale));
    if (canvas.width !== cw || canvas.height !== ch) {
      canvas.width = cw;
      canvas.height = ch;
    }

    let rafId = 0;
    let alive = true;
    const startMs = performance.now();

    const tick = (now: number) => {
      if (!alive) return;
      if (document.hidden || !inView) {
        rafId = requestAnimationFrame(tick);
        return;
      }
      const elapsed = playing ? (now - startMs) / 1000 : 1.15;
      try {
        drawFrameToCanvas(ctx, cw, ch, project, elapsed, !compact);
      } catch {
        return;
      }
      if (playing && project.outputKind !== "image") {
        rafId = requestAnimationFrame(tick);
      }
    };
    rafId = requestAnimationFrame(tick);
    return () => {
      alive = false;
      cancelAnimationFrame(rafId);
    };
  }, [project, playing, compact, inView]);

  const handleExportPng = async () => {
    setExporting(true);
    setExportPct(40);
    try {
      const off = document.createElement("canvas");
      off.width = project.width;
      off.height = project.height;
      const ctx = off.getContext("2d");
      if (!ctx) throw new Error("Canvas unavailable.");
      drawFrameToCanvas(ctx, off.width, off.height, project, 1.25, false);
      const dataUrl = off.toDataURL("image/png");
      setExportPct(85);
      const savedPath = await api.studioSaveExport(project.title, "png", dataUrl);
      setExportPct(100);
      toast.success("HD PNG saved cleanly to Creator Library.");
      onExported?.(savedPath, "png");
    } catch (e) {
      toast.error(String(e));
    } finally {
      setExporting(false);
      setExportPct(0);
    }
  };

  const handleExportVideoMp4 = async () => {
    setExporting(true);
    setExportPct(5);
    try {
      const totalDur = Math.min(
        10,
        Math.max(
          3.5,
          project.scenes.reduce((a, s) => a + (s.durationSecs || 2.8), 0),
        ),
      );
      const fps = 30;
      const totalFrames = Math.round(totalDur * fps);
      const expW = project.aspectRatio === "16:9" ? 1280 : 720;
      const expH = project.aspectRatio === "1:1" ? 720 : project.aspectRatio === "16:9" ? 720 : 1280;

      const off = document.createElement("canvas");
      off.width = expW;
      off.height = expH;
      const ctx = off.getContext("2d");
      if (!ctx) throw new Error("Canvas context unavailable.");

      // Primary: Zero-FFmpeg GPU WebCodecs H.264 `.mp4` via `mediabunny`
      if (typeof VideoEncoder !== "undefined") {
        try {
          const target = new BufferTarget();
          const output = new Output({
            format: new Mp4OutputFormat({ fastStart: "in-memory" }),
            target,
          });
          const canvasSrc = new CanvasSource(off, {
            codec: "avc",
            bitrate: 2_800_000,
          });
          output.addVideoTrack(canvasSrc);
          await output.start();

          for (let f = 0; f < totalFrames; f++) {
            const t = f / fps;
            drawFrameToCanvas(ctx, expW, expH, project, t, false);
            await canvasSrc.add(t, 1 / fps);
            if (f % 8 === 0) {
              setExportPct(Math.round((f / totalFrames) * 86));
              await new Promise((r) => setTimeout(r, 0));
            }
          }
          await output.finalize();
          const buf = target.buffer;
          if (!buf || buf.byteLength < 512) {
            throw new Error("MP4 buffer too small.");
          }
          setExportPct(94);
          const b64 = uint8ToBase64(new Uint8Array(buf));
          const savedPath = await api.studioSaveExport(project.title, "mp4", b64);
          setExportPct(100);
          toast.success("H.264 MP4 exported (zero FFmpeg) and saved to Library.");
          onExported?.(savedPath, "mp4");
          return;
        } catch {
          // Gracefully fall back to MediaRecorder WebM below
        }
      }

      // Fallback: Browser MediaRecorder WebM
      const stream = off.captureStream(fps);
      const rec = new MediaRecorder(stream, {
        mimeType: MediaRecorder.isTypeSupported("video/webm;codecs=vp9")
          ? "video/webm;codecs=vp9"
          : "video/webm",
      });
      const chunks: Blob[] = [];
      rec.ondataavailable = (ev) => {
        if (ev.data.size > 0) chunks.push(ev.data);
      };
      const donePromise = new Promise<Blob>((resolve) => {
        rec.onstop = () => resolve(new Blob(chunks, { type: "video/webm" }));
      });
      rec.start();
      for (let f = 0; f < Math.min(totalFrames, 120); f++) {
        drawFrameToCanvas(ctx, expW, expH, project, f / fps, false);
        setExportPct(Math.round((f / Math.min(totalFrames, 120)) * 88));
        await new Promise((r) => setTimeout(r, Math.round(1000 / fps)));
      }
      rec.stop();
      const blob = await donePromise;
      const arr = new Uint8Array(await blob.arrayBuffer());
      const savedPath = await api.studioSaveExport(project.title, "webm", uint8ToBase64(arr));
      setExportPct(100);
      toast.success("Video exported and saved to Library.");
      onExported?.(savedPath, "webm");
    } catch (e) {
      toast.error(`Export failed: ${String(e)}`);
    } finally {
      setExporting(false);
      setExportPct(0);
    }
  };

  const aspectClass =
    project.aspectRatio === "1:1"
      ? "aspect-square max-w-[440px]"
      : project.aspectRatio === "16:9"
        ? "aspect-video max-w-[640px]"
        : "aspect-[9/16] max-w-[310px]";

  if (project.sceneProgram) {
    return (
      <GenerativeCanvasStage
        program={project.sceneProgram}
        playing={playing}
        onTogglePlay={onTogglePlay}
        externalCursors={cursors}
        compact={compact}
        onExported={onExported}
        onOpenFullscreen={onOpenFullscreen}
      />
    );
  }

  return (
    <div ref={containerRef} className="flex flex-col items-center gap-3 w-full">
      <div
        className={`relative w-full overflow-hidden rounded-2xl border border-[var(--border-strong)] bg-[#0d0f12] shadow-2xl ${aspectClass}`}
      >
        <canvas ref={canvasRef} className="block h-full w-full object-contain" />
        <AgentCursorStage cursors={cursors} />

        {/* Subtle Floating Playback Controls */}
        {!compact && (
          <div className="absolute right-2.5 top-2.5 flex items-center gap-1.5 z-10">
            {project.outputKind !== "image" && onTogglePlay && (
              <button
                type="button"
                onClick={onTogglePlay}
                className="flex h-8 w-8 items-center justify-center rounded-full liquid-dock text-white"
                title={playing ? "Pause preview (Space)" : "Play preview (Space)"}
              >
                {playing ? <Pause size={13} /> : <Play size={13} />}
              </button>
            )}
            {onOpenFullscreen && (
              <button
                type="button"
                onClick={onOpenFullscreen}
                className="flex h-8 w-8 items-center justify-center rounded-full liquid-dock text-white"
                title="Expand preview"
              >
                <Maximize2 size={13} />
              </button>
            )}
          </div>
        )}
      </div>

      {/* Mandatory Provenance Pill & Export Action Bar */}
      {!compact && (
        <div className="flex flex-wrap items-center justify-between gap-2 w-full max-w-[640px] px-1">
          <div className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-medium inset-surface">
            <Sparkles size={11} style={{ color: "var(--accent)" }} />
            <span>{project.provenanceLabel || "Generated purely with code"}</span>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={exporting}
              onClick={handleExportPng}
              className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[12px] btn-secondary"
            >
              <Download size={13} />
              <span>Export HD PNG</span>
            </button>
            {project.outputKind !== "image" && (
              <button
                type="button"
                disabled={exporting}
                onClick={handleExportVideoMp4}
                className="inline-flex items-center gap-1.5 rounded-lg px-3.5 py-1.5 text-[12px] btn-primary"
              >
                <Download size={13} />
                <span>{exporting ? `Exporting ${exportPct}%` : "Export MP4"}</span>
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
