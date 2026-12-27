// Procedural Cartoon Character, Natural Backdrop, 3D Studio & Motion Graphics Renderer.
// Powers MarketDesk's Blank-First Live-Drawing Generative Canvas (`GenerativeCanvasStage.tsx`).
// - Strict `textBaseline = "top"` measured layout -> ZERO badge/headline overlaps!
// - Progressive live drawing (`revealOpsCount`) so users watch agents sketch backdrop -> props ->
//   animated cartoon characters -> typography -> captions directly onto a blank canvas!
// - Natural daylight / editorial palettes (ZERO neon AI-slop glow washes!).

import type {
  CartoonActorSpec,
  GenerativeScene,
  ScenePalette,
  SceneProgramV2,
  ScenePropSpec,
} from "../ipc";

function easeOutExpo(t: number): number {
  return t >= 1 ? 1 : 1 - Math.pow(2, -10 * t);
}

function easeOutBack(t: number): number {
  const x = Math.max(0, Math.min(1, t));
  const c1 = 1.70158;
  const c3 = c1 + 1;
  return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
}

export function drawRoundedRect(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  r: number,
) {
  const rad = Math.max(0, Math.min(r, w / 2, h / 2));
  ctx.beginPath();
  ctx.moveTo(x + rad, y);
  ctx.arcTo(x + w, y, x + w, y + h, rad);
  ctx.arcTo(x + w, y + h, x, y + h, rad);
  ctx.arcTo(x, y + h, x, y, rad);
  ctx.arcTo(x, y, x + w, y, rad);
  ctx.closePath();
}

function wrapTextLines(ctx: CanvasRenderingContext2D, text: string, maxW: number, maxLines = 3): string[] {
  const words = text.split(/\s+/).filter(Boolean);
  const lines: string[] = [];
  let cur = "";
  for (const w of words) {
    const test = cur ? `${cur} ${w}` : w;
    if (ctx.measureText(test).width > maxW && cur) {
      lines.push(cur);
      cur = w;
      if (lines.length >= maxLines) break;
    } else {
      cur = test;
    }
  }
  if (cur && lines.length < maxLines) lines.push(cur);
  return lines;
}

function drawBackdrop(
  ctx: CanvasRenderingContext2D,
  w: number,
  h: number,
  style: string,
  pal: ScenePalette,
  t: number,
  alpha: number,
) {
  ctx.save();
  ctx.globalAlpha = alpha;

  // Sky / wall vertical gradient
  const grad = ctx.createLinearGradient(0, 0, 0, h);
  if (style === "warm_daylight" || style === "cozy_cafe") {
    grad.addColorStop(0, pal.skyTopHex || "#fff4e4");
    grad.addColorStop(0.65, pal.skyBottomHex || "#fde6c4");
    grad.addColorStop(1, pal.groundHex || "#e6c39c");
  } else if (style === "golden_sunset") {
    grad.addColorStop(0, "#2f3654");
    grad.addColorStop(0.55, "#c97b5d");
    grad.addColorStop(1, "#f2c38f");
  } else if (style === "warm_paper" || style === "comic_halftone") {
    grad.addColorStop(0, "#faf8f4");
    grad.addColorStop(1, "#ece6db");
  } else if (style === "night_sky") {
    grad.addColorStop(0, "#10141f");
    grad.addColorStop(0.7, "#1b2438");
    grad.addColorStop(1, "#131722");
  } else {
    // Editorial graphite or studio_3d (natural crisp matte charcoal — no neon blob!)
    grad.addColorStop(0, pal.backgroundHex || "#13161b");
    grad.addColorStop(1, pal.surfaceHex || "#1b1f27");
  }
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, w, h);

  // Subtle architectural / comic detail
  if (style === "warm_daylight" || style === "cozy_cafe") {
    // Rolling soft hills + warm ground plane
    ctx.fillStyle = style === "cozy_cafe" ? "#d9b589" : "#cde2b8";
    ctx.beginPath();
    ctx.moveTo(0, h * 0.72);
    ctx.quadraticCurveTo(w * 0.28, h * 0.63, w * 0.56, h * 0.71);
    ctx.quadraticCurveTo(w * 0.82, h * 0.77, w, h * 0.68);
    ctx.lineTo(w, h);
    ctx.lineTo(0, h);
    ctx.closePath();
    ctx.fill();

    // Foreground ground floor
    ctx.fillStyle = pal.groundHex || "#c69c6d";
    ctx.fillRect(0, h * 0.77, w, h * 0.23);
    ctx.strokeStyle = "rgba(42, 30, 20, 0.12)";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(0, h * 0.77);
    ctx.lineTo(w, h * 0.77);
    ctx.stroke();
  } else if (style === "comic_halftone") {
    // Crisp halftone dot pattern + diagonal ink action speed lines
    ctx.fillStyle = "rgba(24, 24, 27, 0.065)";
    const step = Math.max(14, Math.round(Math.min(w, h) * 0.032));
    for (let y = step / 2; y < h; y += step) {
      for (let x = step / 2; x < w; x += step) {
        ctx.beginPath();
        ctx.arc(x, y, 2.2, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    // Comic outer border frame
    ctx.strokeStyle = "#18181b";
    ctx.lineWidth = Math.max(3, Math.round(Math.min(w, h) * 0.008));
    ctx.strokeRect(w * 0.04, h * 0.04, w * 0.92, h * 0.92);
  } else {
    // Subtle studio architectural rule grid (never loud)
    ctx.strokeStyle = "rgba(255,255,255,0.035)";
    ctx.lineWidth = 1;
    const gridStep = Math.round(Math.min(w, h) / 8);
    for (let x = gridStep; x < w; x += gridStep) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, h);
      ctx.stroke();
    }
    // Soft directional top-left studio key light (warm white, zero neon)
    const keyX = w * (0.24 + 0.06 * Math.sin(t * 0.5));
    const keyGrad = ctx.createRadialGradient(keyX, h * 0.14, 12, keyX, h * 0.14, Math.max(w, h) * 0.75);
    keyGrad.addColorStop(0, "rgba(255, 250, 242, 0.07)");
    keyGrad.addColorStop(1, "rgba(0, 0, 0, 0)");
    ctx.fillStyle = keyGrad;
    ctx.fillRect(0, 0, w, h);
  }

  ctx.restore();
}

function drawProp(
  ctx: CanvasRenderingContext2D,
  w: number,
  h: number,
  prop: ScenePropSpec,
  t: number,
  enter: number,
) {
  const px = w * prop.x;
  const py = h * prop.y;
  const u = Math.min(w, h) * 0.14 * (prop.scale || 1) * easeOutBack(enter);
  if (u <= 1) return;

  ctx.save();
  ctx.translate(px, py);
  const ink = "#1e2024";
  ctx.lineWidth = Math.max(2, u * 0.045);
  ctx.lineCap = "round";
  ctx.lineJoin = "round";

  if (prop.kind === "sun") {
    ctx.fillStyle = prop.colorHex || "#f5b942";
    ctx.beginPath();
    ctx.arc(0, 0, u * 0.42, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "rgba(245, 185, 66, 0.48)";
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2 + t * 0.35;
      ctx.beginPath();
      ctx.moveTo(Math.cos(a) * u * 0.56, Math.sin(a) * u * 0.56);
      ctx.lineTo(Math.cos(a) * u * 0.74, Math.sin(a) * u * 0.74);
      ctx.stroke();
    }
  } else if (prop.kind === "clouds") {
    const drift = Math.sin(t * 0.6) * u * 0.2;
    ctx.translate(drift, 0);
    ctx.fillStyle = "rgba(255,255,255,0.9)";
    ctx.beginPath();
    ctx.arc(-u * 0.34, 0, u * 0.28, 0, Math.PI * 2);
    ctx.arc(0, -u * 0.14, u * 0.36, 0, Math.PI * 2);
    ctx.arc(u * 0.38, 0.02 * u, u * 0.26, 0, Math.PI * 2);
    ctx.fill();
  } else if (prop.kind === "shop_awning") {
    const aw = u * 2.2;
    const ah = u * 0.65;
    // Wooden cafe counter base
    ctx.fillStyle = "#b07d56";
    ctx.strokeStyle = ink;
    drawRoundedRect(ctx, -aw * 0.46, ah * 0.4, aw * 0.92, u * 1.1, 8);
    ctx.fill();
    ctx.stroke();
    // Striped fabric awning
    const stripes = 6;
    const sw = aw / stripes;
    for (let i = 0; i < stripes; i++) {
      ctx.fillStyle = i % 2 === 0 ? prop.colorHex || "#d95f43" : "#fff8ee";
      drawRoundedRect(ctx, -aw / 2 + i * sw, -ah * 0.5, sw + 1, ah, 6);
      ctx.fill();
      ctx.strokeStyle = ink;
      ctx.stroke();
    }
  } else if (prop.kind === "coffee_cup") {
    // Cup body
    ctx.fillStyle = "#fffaf2";
    ctx.strokeStyle = ink;
    drawRoundedRect(ctx, -u * 0.34, -u * 0.25, u * 0.68, u * 0.64, 10);
    ctx.fill();
    ctx.stroke();
    // Handle
    ctx.beginPath();
    ctx.arc(u * 0.36, u * 0.06, u * 0.17, -Math.PI / 2, Math.PI / 2);
    ctx.stroke();
    // Animated rising steam curls
    ctx.strokeStyle = "rgba(255, 255, 255, 0.78)";
    for (let s = -1; s <= 1; s++) {
      const wave = Math.sin(t * 3.2 + s * 1.4) * u * 0.08;
      ctx.beginPath();
      ctx.moveTo(s * u * 0.14, -u * 0.35);
      ctx.quadraticCurveTo(s * u * 0.14 + wave, -u * 0.58, s * u * 0.14 - wave, -u * 0.78);
      ctx.stroke();
    }
  } else if (prop.kind === "chart_bars") {
    const heights = [0.42, 0.68, 0.54, 0.92];
    const barW = u * 0.28;
    heights.forEach((hf, idx) => {
      const grow = easeOutExpo(Math.max(0, Math.min(1, enter * 1.3 - idx * 0.12)));
      const bh = u * 1.15 * hf * grow;
      const bx = -u * 0.8 + idx * (barW + u * 0.14);
      ctx.fillStyle = idx === 3 ? prop.colorHex || "#10b981" : "rgba(255,255,255,0.22)";
      drawRoundedRect(ctx, bx, u * 0.5 - bh, barW, bh, 5);
      ctx.fill();
    });
  } else if (prop.kind === "laptop") {
    ctx.fillStyle = "#262b34";
    ctx.strokeStyle = "rgba(255,255,255,0.22)";
    drawRoundedRect(ctx, -u * 0.85, -u * 0.55, u * 1.7, u * 1.05, 10);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = prop.colorHex || "#10b981";
    drawRoundedRect(ctx, -u * 0.72, -u * 0.42, u * 0.62, u * 0.16, 4);
    ctx.fill();
    ctx.fillStyle = "rgba(255,255,255,0.14)";
    drawRoundedRect(ctx, -u * 0.72, -u * 0.18, u * 1.44, u * 0.52, 6);
    ctx.fill();
  } else if (prop.kind === "stars") {
    ctx.fillStyle = "rgba(255, 248, 224, 0.72)";
    for (let i = 0; i < 6; i++) {
      const sx = Math.sin(i * 2.7) * u * 1.8;
      const sy = Math.cos(i * 1.9) * u * 0.8;
      const twinkle = 0.5 + 0.5 * Math.sin(t * 2.8 + i);
      ctx.beginPath();
      ctx.arc(sx, sy, (2 + twinkle * 2.2), 0, Math.PI * 2);
      ctx.fill();
    }
  } else if (prop.kind === "rocket") {
    const hover = Math.sin(t * 4) * u * 0.08;
    ctx.translate(0, hover);
    ctx.fillStyle = "#f4f6f9";
    ctx.strokeStyle = ink;
    ctx.beginPath();
    ctx.moveTo(0, -u * 0.72);
    ctx.quadraticCurveTo(u * 0.42, -u * 0.18, u * 0.28, u * 0.48);
    ctx.lineTo(-u * 0.28, u * 0.48);
    ctx.quadraticCurveTo(-u * 0.42, -u * 0.18, 0, -u * 0.72);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = prop.colorHex || "#e67e45";
    ctx.beginPath();
    ctx.arc(0, -u * 0.12, u * 0.16, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  }

  ctx.restore();
}

/**
 * Draws an expressive, handcrafted 2D cartoon vector character with organic silhouette,
 * animated blinking eyes, talking lip-sync bounce, waving/jumping poses, and crisp speech bubble.
 */
function drawCartoonActor(
  ctx: CanvasRenderingContext2D,
  w: number,
  h: number,
  actor: CartoonActorSpec,
  t: number,
  enter: number,
  isNarrating: boolean,
) {
  const ax = w * actor.x;
  const ay = h * actor.y;
  const u = Math.min(w, h) * 0.175 * (actor.scale || 1) * easeOutBack(enter);
  if (u <= 2) return;

  const ink = "#1e2026";
  const bodyColor = actor.primaryHex || "#e67e45";
  const bellyColor = actor.accentHex || "#fbf4e8";
  const breathe = Math.sin(t * 3.1) * u * 0.025;
  const jumpOffset =
    actor.pose === "jump"
      ? -Math.abs(Math.sin(t * 5.2)) * u * 0.26
      : actor.pose === "walk"
        ? -Math.abs(Math.sin(t * 6.0)) * u * 0.07
        : 0;

  ctx.save();
  ctx.translate(ax, ay + jumpOffset);
  ctx.lineWidth = Math.max(2.2, u * 0.036);
  ctx.strokeStyle = ink;
  ctx.lineJoin = "round";
  ctx.lineCap = "round";

  // Soft ground shadow
  ctx.save();
  ctx.translate(0, -jumpOffset);
  ctx.fillStyle = "rgba(22, 20, 18, 0.16)";
  ctx.beginPath();
  ctx.ellipse(0, u * 0.92, u * 0.62, u * 0.13, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // Animated Tail (for cat / dog / fox)
  if (actor.species === "cat" || actor.species === "fox" || actor.species === "dog") {
    const wag = Math.sin(t * 4.5) * u * 0.16;
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(u * 0.36, u * 0.56);
    ctx.quadraticCurveTo(u * 0.88, u * 0.32 + wag, u * 0.78 + wag * 0.4, -u * 0.05);
    ctx.strokeStyle = bodyColor;
    ctx.lineWidth = Math.max(8, u * 0.16);
    ctx.stroke();
    ctx.strokeStyle = ink;
    ctx.lineWidth = Math.max(2, u * 0.032);
    ctx.stroke();
    ctx.restore();
  }

  // Torso (cozy rounded pear silhouette)
  ctx.fillStyle = bodyColor;
  ctx.beginPath();
  ctx.ellipse(0, u * 0.44 + breathe * 0.5, u * 0.44, u * 0.48, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();

  // Warm Belly Patch
  ctx.fillStyle = bellyColor;
  ctx.beginPath();
  ctx.ellipse(0, u * 0.5 + breathe * 0.5, u * 0.26, u * 0.3, 0, 0, Math.PI * 2);
  ctx.fill();

  // Feet
  ctx.fillStyle = bodyColor;
  ctx.beginPath();
  ctx.ellipse(-u * 0.2, u * 0.86, u * 0.15, u * 0.09, 0, 0, Math.PI * 2);
  ctx.ellipse(u * 0.2, u * 0.86, u * 0.15, u * 0.09, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();

  // Arms (left idle/present, right waving or presenting!)
  const waveAngle =
    actor.pose === "wave" || actor.pose === "excited"
      ? -1.05 + Math.sin(t * 7.5) * 0.36
      : actor.pose === "present"
        ? -0.75
        : 0.28 + Math.sin(t * 2.5) * 0.08;

  // Left arm
  ctx.save();
  ctx.translate(-u * 0.38, u * 0.28 + breathe);
  ctx.rotate(0.32);
  ctx.fillStyle = bodyColor;
  drawRoundedRect(ctx, -u * 0.11, 0, u * 0.22, u * 0.42, u * 0.11);
  ctx.fill();
  ctx.stroke();
  ctx.restore();

  // Right arm (animated wave/present)
  ctx.save();
  ctx.translate(u * 0.38, u * 0.26 + breathe);
  ctx.rotate(waveAngle);
  ctx.fillStyle = bodyColor;
  drawRoundedRect(ctx, -u * 0.11, 0, u * 0.22, u * 0.45, u * 0.11);
  ctx.fill();
  ctx.stroke();
  ctx.restore();

  // Head group
  ctx.save();
  const headTilt = Math.sin(t * 2.2) * 0.05;
  ctx.translate(0, -u * 0.28 + breathe);
  ctx.rotate(headTilt);

  // Ears per species
  if (actor.species === "cat" || actor.species === "fox" || actor.species === "owl") {
    const earH = actor.species === "fox" ? u * 0.56 : u * 0.44;
    [-1, 1].forEach((dir) => {
      ctx.fillStyle = bodyColor;
      ctx.beginPath();
      ctx.moveTo(dir * u * 0.16, -u * 0.34);
      ctx.lineTo(dir * u * 0.48, -u * 0.34 - earH);
      ctx.lineTo(dir * u * 0.52, -u * 0.04);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      // Inner warm ear
      ctx.fillStyle = "#f6c2b4";
      ctx.beginPath();
      ctx.moveTo(dir * u * 0.24, -u * 0.28);
      ctx.lineTo(dir * u * 0.43, -u * 0.26 - earH * 0.65);
      ctx.lineTo(dir * u * 0.45, -u * 0.1);
      ctx.closePath();
      ctx.fill();
    });
  } else if (actor.species === "bear" || actor.species === "dog") {
    [-1, 1].forEach((dir) => {
      ctx.fillStyle = bodyColor;
      ctx.beginPath();
      if (actor.species === "dog") {
        ctx.ellipse(dir * u * 0.54, 0, u * 0.18, u * 0.34, dir * 0.25, 0, Math.PI * 2);
      } else {
        ctx.arc(dir * u * 0.42, -u * 0.4, u * 0.2, 0, Math.PI * 2);
      }
      ctx.fill();
      ctx.stroke();
    });
  } else if (actor.species === "robot_cute") {
    // Antenna
    ctx.beginPath();
    ctx.moveTo(0, -u * 0.5);
    ctx.lineTo(0, -u * 0.78);
    ctx.stroke();
    ctx.fillStyle = "#10b981";
    ctx.beginPath();
    ctx.arc(0, -u * 0.82, u * 0.09, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  }

  // Head shape
  ctx.fillStyle = actor.species === "robot_cute" ? "#e5e9f0" : bodyColor;
  if (actor.species === "robot_cute") {
    drawRoundedRect(ctx, -u * 0.55, -u * 0.48, u * 1.1, u * 0.92, u * 0.26);
    ctx.fill();
    ctx.stroke();
    // Visor screen
    ctx.fillStyle = "#181c24";
    drawRoundedRect(ctx, -u * 0.42, -u * 0.28, u * 0.84, u * 0.48, u * 0.14);
    ctx.fill();
  } else {
    ctx.beginPath();
    ctx.ellipse(0, 0, u * 0.54, u * 0.47, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    // Soft cheek muzzle
    ctx.fillStyle = bellyColor;
    ctx.beginPath();
    ctx.ellipse(0, u * 0.14, u * 0.32, u * 0.22, 0, 0, Math.PI * 2);
    ctx.fill();
  }

  // Periodic Blinking Eyes
  const blinkCycle = t % 3.4;
  const isBlinking = blinkCycle > 3.24;
  const eyeColor = actor.species === "robot_cute" ? "#34d399" : "#181a1f";
  [-1, 1].forEach((dir) => {
    const ex = dir * u * 0.2;
    const ey = -u * 0.06;
    if (isBlinking) {
      ctx.strokeStyle = eyeColor;
      ctx.beginPath();
      ctx.moveTo(ex - u * 0.09, ey);
      ctx.quadraticCurveTo(ex, ey + u * 0.05, ex + u * 0.09, ey);
      ctx.stroke();
    } else {
      ctx.fillStyle = eyeColor;
      ctx.beginPath();
      ctx.ellipse(ex, ey, u * 0.075, u * 0.095, 0, 0, Math.PI * 2);
      ctx.fill();
      // Expressive specular eye catchlight
      ctx.fillStyle = "#ffffff";
      ctx.beginPath();
      ctx.arc(ex - u * 0.024, ey - u * 0.032, u * 0.028, 0, Math.PI * 2);
      ctx.fill();
    }
  });

  // Warm cheek blush
  if (actor.species !== "robot_cute") {
    ctx.fillStyle = "rgba(232, 114, 114, 0.36)";
    ctx.beginPath();
    ctx.ellipse(-u * 0.32, u * 0.1, u * 0.09, u * 0.055, 0, 0, Math.PI * 2);
    ctx.ellipse(u * 0.32, u * 0.1, u * 0.09, u * 0.055, 0, 0, Math.PI * 2);
    ctx.fill();

    // Cute nose
    ctx.fillStyle = "#312422";
    ctx.beginPath();
    ctx.moveTo(-u * 0.06, u * 0.04);
    ctx.lineTo(u * 0.06, u * 0.04);
    ctx.lineTo(0, u * 0.11);
    ctx.closePath();
    ctx.fill();
  }

  // Animated Talking / Smiling Mouth (lip-sync bounce!)
  const talkOpen =
    isNarrating || actor.expression === "talking" || actor.expression === "excited"
      ? Math.max(0.03, (0.5 + 0.5 * Math.sin(t * 14.5)) * u * 0.11)
      : 0;
  ctx.strokeStyle = actor.species === "robot_cute" ? "#34d399" : ink;
  if (talkOpen > u * 0.035) {
    ctx.fillStyle = "#d96b6b";
    ctx.beginPath();
    ctx.ellipse(0, u * 0.21, u * 0.095, talkOpen, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  } else {
    ctx.beginPath();
    ctx.arc(0, u * 0.14, u * 0.11, 0.2 * Math.PI, 0.8 * Math.PI);
    ctx.stroke();
  }

  ctx.restore(); // end head

  // Crisp Speech Bubble above character (when present)
  if (actor.speechBubble && actor.speechBubble.trim()) {
    const bubbleFont = Math.max(12, Math.round(Math.min(w, h) * 0.03));
    ctx.font = `600 ${bubbleFont}px "Plus Jakarta Sans Variable", "Segoe UI", sans-serif`;
    const bw = Math.min(w * 0.56, ctx.measureText(actor.speechBubble).width + 32);
    const bh = bubbleFont + 22;
    const bx = Math.max(-ax + 16, Math.min(w - ax - bw - 16, -bw / 2 + u * 0.35));
    const by = -u * 1.35 - bh;

    ctx.fillStyle = "#ffffff";
    ctx.strokeStyle = ink;
    ctx.lineWidth = 2;
    drawRoundedRect(ctx, bx, by, bw, bh, 14);
    ctx.fill();
    ctx.stroke();

    // Pointer triangle
    ctx.beginPath();
    ctx.moveTo(bx + bw * 0.35, by + bh - 1);
    ctx.lineTo(bx + bw * 0.26, by + bh + 12);
    ctx.lineTo(bx + bw * 0.46, by + bh - 1);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = "#18191d";
    ctx.textBaseline = "top";
    ctx.fillText(actor.speechBubble, bx + 16, by + 11, bw - 32);
  }

  ctx.restore();
}

function drawStudio3DGeometry(
  ctx: CanvasRenderingContext2D,
  w: number,
  h: number,
  shape: string,
  accent: string,
  t: number,
  enter: number,
) {
  const cx = w * 0.5;
  const cy = h * 0.56;
  const u = Math.min(w, h) * 0.34 * easeOutBack(enter);
  const rot = t * 0.9;
  const floorY = cy + u * 0.42;

  ctx.save();
  // Natural soft studio contact shadow + specular pedestal
  const floorGrad = ctx.createRadialGradient(cx, floorY, 6, cx, floorY, u * 1.15);
  floorGrad.addColorStop(0, "rgba(255,255,255,0.12)");
  floorGrad.addColorStop(0.6, "rgba(255,255,255,0.03)");
  floorGrad.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = floorGrad;
  ctx.beginPath();
  ctx.ellipse(cx, floorY + u * 0.08, u * 0.95, u * 0.22, 0, 0, Math.PI * 2);
  ctx.fill();

  // Matte brushed aluminum turntable disk
  ctx.fillStyle = "#1d222b";
  ctx.strokeStyle = "rgba(255,255,255,0.16)";
  ctx.lineWidth = 1.6;
  ctx.beginPath();
  ctx.ellipse(cx, floorY, u * 0.72, u * 0.16, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();

  const bob = Math.sin(t * 2.1) * u * 0.03;

  if (shape === "sleek_phone") {
    const tilt = Math.sin(rot) * 0.28;
    const pw = u * (0.46 + 0.14 * Math.abs(Math.cos(rot)));
    const ph = u * 0.94;
    ctx.save();
    ctx.translate(cx, floorY - ph * 0.55 + bob);
    ctx.transform(1, tilt * 0.18, 0, 1, 0, 0);
    // Titanium side thickness
    ctx.fillStyle = "#485160";
    drawRoundedRect(ctx, -pw / 2 + 8, -ph / 2, pw, ph, 22);
    ctx.fill();
    // Glass display face
    const screenGrad = ctx.createLinearGradient(-pw / 2, -ph / 2, pw / 2, ph / 2);
    screenGrad.addColorStop(0, "#232a36");
    screenGrad.addColorStop(0.5, "#151921");
    screenGrad.addColorStop(1, "#0d1016");
    ctx.fillStyle = screenGrad;
    ctx.strokeStyle = "rgba(255,255,255,0.28)";
    ctx.lineWidth = 2;
    drawRoundedRect(ctx, -pw / 2, -ph / 2, pw, ph, 22);
    ctx.fill();
    ctx.stroke();
    // Accent emerald specular bar inside screen
    ctx.fillStyle = accent;
    drawRoundedRect(ctx, -pw * 0.26, -ph * 0.38, pw * 0.52, 6, 3);
    ctx.fill();
    ctx.restore();
  } else if (shape === "car_silhouette") {
    const cw = u * 1.25;
    const ch = u * 0.44;
    ctx.save();
    ctx.translate(cx, floorY - ch * 0.58 + bob * 0.4);
    ctx.fillStyle = "#2b323e";
    ctx.strokeStyle = "rgba(255,255,255,0.28)";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(-cw * 0.48, ch * 0.24);
    ctx.lineTo(-cw * 0.36, -ch * 0.12);
    ctx.lineTo(-cw * 0.14, -ch * 0.45);
    ctx.lineTo(cw * 0.22, -ch * 0.42);
    ctx.lineTo(cw * 0.46, -ch * 0.04);
    ctx.lineTo(cw * 0.49, ch * 0.24);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    // Wheels
    [-cw * 0.28, cw * 0.28].forEach((wx) => {
      ctx.fillStyle = "#12151b";
      ctx.beginPath();
      ctx.arc(wx, ch * 0.24, ch * 0.22, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = accent;
      ctx.beginPath();
      ctx.arc(wx, ch * 0.24, ch * 0.11, 0, Math.PI * 2);
      ctx.stroke();
    });
    ctx.restore();
  } else if (shape === "sphere_cluster") {
    const offsets = [
      { dx: -0.28, dy: -0.34, r: 0.24, col: "#323a46" },
      { dx: 0.26, dy: -0.26, r: 0.19, col: accent },
      { dx: 0, dy: -0.54, r: 0.32, col: "#454f5e" },
    ];
    offsets.forEach((s, i) => {
      const ox = cx + Math.cos(rot + i * 2.1) * u * s.dx * 1.1;
      const oy = floorY + u * s.dy + bob * (i % 2 === 0 ? 1 : -0.7);
      const rad = u * s.r;
      const g = ctx.createRadialGradient(ox - rad * 0.35, oy - rad * 0.35, 3, ox, oy, rad);
      g.addColorStop(0, "#ffffff");
      g.addColorStop(0.28, s.col);
      g.addColorStop(1, "#111419");
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(ox, oy, rad, 0, Math.PI * 2);
      ctx.fill();
    });
  } else {
    // Rotating architectural titanium prism / product box
    const dx1 = Math.cos(rot) * u * 0.44;
    const dx2 = -Math.sin(rot) * u * 0.44;
    const topY = floorY - u * 0.72 + bob;
    const botY = floorY - u * 0.08 + bob;

    // Left matte face
    ctx.beginPath();
    ctx.moveTo(cx, topY + 20);
    ctx.lineTo(cx + dx1, topY);
    ctx.lineTo(cx + dx1, botY - 20);
    ctx.lineTo(cx, botY);
    ctx.closePath();
    ctx.fillStyle = "#2d3440";
    ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,0.22)";
    ctx.stroke();

    // Right accent refracted face
    ctx.beginPath();
    ctx.moveTo(cx, topY + 20);
    ctx.lineTo(cx + dx2, topY);
    ctx.lineTo(cx + dx2, botY - 20);
    ctx.lineTo(cx, botY);
    ctx.closePath();
    const g2 = ctx.createLinearGradient(cx, topY, cx + dx2, botY);
    g2.addColorStop(0, accent);
    g2.addColorStop(1, "#142224");
    ctx.fillStyle = g2;
    ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,0.24)";
    ctx.stroke();

    // Top brushed face
    ctx.beginPath();
    ctx.moveTo(cx, topY + 20);
    ctx.lineTo(cx + dx1, topY);
    ctx.lineTo(cx + dx1 + dx2, topY - 20);
    ctx.lineTo(cx + dx2, topY);
    ctx.closePath();
    ctx.fillStyle = "#414a59";
    ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,0.34)";
    ctx.stroke();
  }

  ctx.restore();
}

function drawMusicVisualizer(
  ctx: CanvasRenderingContext2D,
  w: number,
  h: number,
  accent: string,
  bpm: number,
  t: number,
  enter: number,
) {
  const cx = w * 0.5;
  const cy = h * 0.56;
  const u = Math.min(w, h) * 0.34;
  const beatPhase = ((t * bpm) / 60) % 1;
  const pulse = Math.exp(-beatPhase * 4.5);

  ctx.save();
  // Subtle concentric acoustic rings
  ctx.strokeStyle = `${accent}44`;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(cx, cy, u * (0.58 + pulse * 0.08), 0, Math.PI * 2);
  ctx.stroke();

  // 24 symmetric audio spectrum bars
  const bars = 24;
  const totalW = w * 0.72;
  const gap = 5;
  const bw = Math.max(4, (totalW - (bars - 1) * gap) / bars);
  const startX = cx - totalW / 2;
  for (let i = 0; i < bars; i++) {
    const norm = Math.abs(i - (bars - 1) / 2) / (bars / 2);
    const wave = 0.25 + 0.75 * Math.abs(Math.sin(t * 5.2 + i * 0.55) * Math.cos(t * 2.1 - i * 0.22));
    const bh = Math.max(10, u * 0.95 * (1 - norm * 0.55) * (0.55 + pulse * 0.45) * wave * enter);
    ctx.fillStyle = i % 3 === 0 ? accent : "rgba(244, 246, 249, 0.75)";
    drawRoundedRect(ctx, startX + i * (bw + gap), cy - bh / 2, bw, bh, bw / 2);
    ctx.fill();
  }
  ctx.restore();
}

/**
 * Renders one frame of a `SceneProgramV2` onto any 2D canvas (preview or HD MP4 export).
 * Uses strict `textBaseline = "top"` measured stacking so badges, headlines, sublines,
 * and captions NEVER overlap or clip!
 */
export function drawSceneProgramFrame(
  ctx: CanvasRenderingContext2D,
  w: number,
  h: number,
  program: SceneProgramV2,
  elapsedSec: number,
  opts?: {
    revealStage?: number; // 0..1 progressive drawing stage during live generation (1 = complete)
    activeSceneOverride?: number | null;
    loadedImage?: HTMLImageElement | null;
  },
) {
  const reveal = opts?.revealStage ?? 1;
  const scenes = program.scenes.length > 0 ? program.scenes : [];
  if (scenes.length === 0) {
    ctx.fillStyle = "#111317";
    ctx.fillRect(0, 0, w, h);
    return;
  }

  const totalDur = Math.max(
    1,
    scenes.reduce((a, s) => a + Math.max(1.5, s.durationSecs || 3.2), 0),
  );
  const loopT = program.outputKind === "image" ? 1.2 : elapsedSec % totalDur;

  let sceneIdx = 0;
  let localT = loopT;
  if (typeof opts?.activeSceneOverride === "number" && scenes[opts.activeSceneOverride]) {
    sceneIdx = opts.activeSceneOverride;
    localT = elapsedSec % Math.max(1.5, scenes[sceneIdx].durationSecs || 3.2);
  } else {
    let acc = 0;
    for (let i = 0; i < scenes.length; i++) {
      const d = Math.max(1.5, scenes[i].durationSecs || 3.2);
      if (loopT < acc + d || i === scenes.length - 1) {
        sceneIdx = i;
        localT = Math.max(0, loopT - acc);
        break;
      }
      acc += d;
    }
  }

  const scene: GenerativeScene = scenes[sceneIdx];
  const enter = easeOutExpo(Math.min(1, localT / 0.55));
  const scaleUnit = Math.min(w, h);
  const isLightBackdrop =
    scene.backdropStyle === "warm_daylight" ||
    scene.backdropStyle === "cozy_cafe" ||
    scene.backdropStyle === "warm_paper" ||
    scene.backdropStyle === "comic_halftone";

  // 0. Blank Studio Canvas Paper Base (visible as agents progressively paint on top!)
  ctx.fillStyle = "#111317";
  ctx.fillRect(0, 0, w, h);

  // 1. Backdrop (revealed at >= 0.14)
  if (reveal >= 0.14) {
    const bdAlpha = Math.min(1, (reveal - 0.14) / 0.18);
    drawBackdrop(ctx, w, h, scene.backdropStyle, program.palette, elapsedSec, bdAlpha);
  }

  // Optional photographic reference plate (Pinterest or user photo)
  if (reveal >= 0.25 && opts?.loadedImage && opts.loadedImage.complete && opts.loadedImage.naturalWidth > 0) {
    const img = opts.loadedImage;
    const plateW = w * 0.78;
    const plateH = h * 0.36;
    const px = (w - plateW) / 2;
    const py = h * 0.42;
    ctx.save();
    drawRoundedRect(ctx, px, py, plateW, plateH, 16);
    ctx.clip();
    const ratio = Math.max(plateW / img.naturalWidth, plateH / img.naturalHeight);
    const dw = img.naturalWidth * ratio;
    const dh = img.naturalHeight * ratio;
    ctx.drawImage(img, px + (plateW - dw) / 2, py + (plateH - dh) / 2, dw, dh);
    ctx.restore();
    ctx.strokeStyle = "rgba(255,255,255,0.16)";
    ctx.lineWidth = 1.5;
    drawRoundedRect(ctx, px, py, plateW, plateH, 16);
    ctx.stroke();
  }

  // 2. Props (revealed at >= 0.32)
  if (reveal >= 0.32) {
    const propEnter = Math.min(1, enter * Math.min(1, (reveal - 0.32) / 0.22));
    for (const prop of scene.props) {
      drawProp(ctx, w, h, prop, elapsedSec, propEnter);
    }
  }

  // 3. Niche Centerpiece: Cartoon Actors OR 3D Studio Geometry OR Music Visualizer (revealed at >= 0.48)
  if (reveal >= 0.48) {
    const actorEnter = Math.min(1, enter * Math.min(1, (reveal - 0.48) / 0.22));
    if (program.niche === "studio_3d" || (scene.object3dShape && scene.object3dShape !== "none")) {
      drawStudio3DGeometry(
        ctx,
        w,
        h,
        scene.object3dShape || "product_box",
        program.palette.primaryHex || "#10b981",
        elapsedSec,
        actorEnter,
      );
    } else if (program.niche === "music_visualizer") {
      drawMusicVisualizer(
        ctx,
        w,
        h,
        program.palette.primaryHex || "#10b981",
        program.bpm || 120,
        elapsedSec,
        actorEnter,
      );
    }
    for (const actor of scene.actors) {
      drawCartoonActor(ctx, w, h, actor, elapsedSec, actorEnter, program.outputKind !== "image");
    }
  }

  // 4. Strictly Measured Top-Baseline Editorial Typography (ZERO overlap guaranteed!)
  if (reveal >= 0.72) {
    const textAlpha = Math.min(1, (reveal - 0.72) / 0.18) * enter;
    const padX = w * 0.075;
    const maxTextW = w - padX * 2;
    let cursorY = h * (program.aspectRatio === "16:9" ? 0.085 : 0.075);

    ctx.save();
    ctx.globalAlpha = textAlpha;
    ctx.textBaseline = "top";
    ctx.textAlign = "start";

    // Top Badge Pill
    if (scene.badge && scene.badge.trim()) {
      const badgeFont = Math.max(10, Math.round(scaleUnit * 0.022));
      ctx.font = `600 ${badgeFont}px "JetBrains Mono Variable", "Consolas", monospace`;
      const badgeW = Math.min(maxTextW, ctx.measureText(scene.badge).width + 22);
      const badgeH = badgeFont + 12;
      drawRoundedRect(ctx, padX, cursorY, badgeW, badgeH, 999);
      ctx.fillStyle = isLightBackdrop ? "rgba(24, 24, 27, 0.08)" : "rgba(255, 255, 255, 0.09)";
      ctx.fill();
      ctx.strokeStyle = isLightBackdrop ? "rgba(24, 24, 27, 0.18)" : "rgba(255, 255, 255, 0.18)";
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.fillStyle = isLightBackdrop ? "#1e1f24" : "#f4f6f9";
      ctx.fillText(scene.badge.toUpperCase(), padX + 11, cursorY + 6, badgeW - 22);
      cursorY += badgeH + Math.max(12, Math.round(scaleUnit * 0.02));
    }

    // Headline (stacked cleanly below badge via cursorY!)
    const headFont = Math.max(18, Math.round(scaleUnit * (program.aspectRatio === "16:9" ? 0.056 : 0.064)));
    const headLineH = Math.round(headFont * 1.18);
    ctx.font = `700 ${headFont}px "Plus Jakarta Sans Variable", "Segoe UI", sans-serif`;
    const headLines = wrapTextLines(ctx, scene.title || program.title, maxTextW, 2);
    ctx.fillStyle = isLightBackdrop ? "#18191d" : "#f5f7fa";
    for (const line of headLines) {
      ctx.fillText(line, padX, cursorY, maxTextW);
      cursorY += headLineH;
    }

    // Subline / Caption (stacked cleanly below headline!)
    if (scene.caption && scene.caption.trim()) {
      cursorY += Math.max(6, Math.round(scaleUnit * 0.012));
      const subFont = Math.max(12, Math.round(scaleUnit * 0.029));
      ctx.font = `500 ${subFont}px "Instrument Sans Variable", "Segoe UI", sans-serif`;
      ctx.fillStyle = isLightBackdrop ? "rgba(24, 25, 29, 0.72)" : "rgba(244, 246, 249, 0.76)";
      const subLines = wrapTextLines(ctx, scene.caption, maxTextW, 2);
      for (const line of subLines) {
        ctx.fillText(line, padX, cursorY, maxTextW);
        cursorY += Math.round(subFont * 1.3);
      }
    }
    ctx.restore();
  }

  // 5. Crisp Bottom Subtitle Caption Pill (video mode only, revealed >= 0.88)
  if (reveal >= 0.88 && program.outputKind !== "image" && scene.narration) {
    const words = scene.narration.split(/\s+/).filter(Boolean);
    if (words.length > 0) {
      const beatDur = Math.max(1.5, scene.durationSecs || 3.2);
      const wIdx = Math.min(words.length - 1, Math.floor((localT / beatDur) * words.length));
      const start = Math.max(0, wIdx - 2);
      const chunk = words.slice(start, start + 5).join(" ");
      const capFont = Math.max(11, Math.round(scaleUnit * 0.028));
      ctx.save();
      ctx.font = `600 ${capFont}px "Instrument Sans Variable", "Segoe UI", sans-serif`;
      ctx.textBaseline = "top";
      ctx.textAlign = "center";
      const tw = Math.min(w * 0.86, ctx.measureText(chunk).width + 28);
      const th = capFont + 16;
      const capY = h - Math.max(62, Math.round(scaleUnit * 0.13));
      drawRoundedRect(ctx, w / 2 - tw / 2, capY, tw, th, 10);
      ctx.fillStyle = "rgba(17, 19, 23, 0.84)";
      ctx.fill();
      ctx.strokeStyle = "rgba(255,255,255,0.14)";
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.fillStyle = "#f5f7fa";
      ctx.fillText(chunk, w / 2, capY + 8, tw - 20);
      ctx.restore();
    }
  }

  // 6. Mandatory Clean Provenance Footer ("Generated purely with code")
  const stampFont = Math.max(9, Math.round(scaleUnit * 0.019));
  ctx.save();
  ctx.font = `500 ${stampFont}px "Instrument Sans Variable", "Segoe UI", sans-serif`;
  ctx.textBaseline = "top";
  ctx.textAlign = "center";
  ctx.fillStyle = isLightBackdrop ? "rgba(24,25,29,0.5)" : "rgba(255,255,255,0.46)";
  ctx.fillText(
    program.provenanceLabel || "Generated purely with code",
    w / 2,
    h - Math.max(20, Math.round(scaleUnit * 0.036)),
  );
  ctx.restore();
}
