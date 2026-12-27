// Deterministic Canvas2D Painted Textures for MarketDesk's 3D Inked Cartoon World.
// Adapted from the proven painted-seam storybook texture methodology (paint.js):
// muted studio albedos (never neon), warm grey/beige masonry, ochre plank decks with dark seams,
// terracotta roof tiles, sunlit grass, warm European plaster, cleanroom panels, and unlit painted signage.

import * as THREE from "three";

function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t ^= t + Math.imul(t ^ (t >>> 7), 61 | t);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function makeCanvasTexture(
  w: number,
  h: number,
  draw: (g: CanvasRenderingContext2D, r: () => number, w: number, h: number) => void,
  seed = 1,
  repX = 1,
  repY = 1,
): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  const g = c.getContext("2d")!;
  draw(g, mulberry32(seed), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = THREE.RepeatWrapping;
  t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(repX, repY);
  t.anisotropy = 4;
  t.needsUpdate = true;
  return t;
}

/** Ochre painted wooden planks with grain streaks, subtle plank tone shifts, and near-black seams. */
export function paintPlanks(repX = 1, repY = 1, seed = 11, weathered = false): THREE.CanvasTexture {
  return makeCanvasTexture(
    512,
    512,
    (g, r, w, h) => {
      g.fillStyle = weathered ? "#7d5b3e" : "#bd884c";
      g.fillRect(0, 0, w, h);
      const n = 10;
      const pw = w / n;
      for (let i = 0; i < n; i++) {
        const x = i * pw;
        const d = (r() - 0.5) * 18;
        const cr = Math.min(255, Math.max(0, (weathered ? 124 : 186) + d));
        const cg = Math.min(255, Math.max(0, (weathered ? 90 : 134) + d * 0.72));
        const cb = Math.min(255, Math.max(0, (weathered ? 60 : 74) + d * 0.45));
        g.fillStyle = `rgb(${cr | 0},${cg | 0},${cb | 0})`;
        g.fillRect(x, 0, pw, h);

        // Soft hand-painted wood grain
        g.strokeStyle = weathered ? "rgba(38,24,14,0.28)" : "rgba(74,45,20,0.22)";
        g.lineWidth = 1.6;
        for (let k = 0; k < 7; k++) {
          const gx = x + (k + 0.35 + r() * 0.3) * (pw / 7);
          g.beginPath();
          g.moveTo(gx, 0);
          g.bezierCurveTo(
            gx + (r() - 0.5) * 5,
            h * 0.33,
            gx + (r() - 0.5) * 5,
            h * 0.66,
            gx,
            h,
          );
          g.stroke();
        }
        // Subtle knot
        if (r() < 0.38) {
          g.fillStyle = weathered ? "rgba(42,26,14,0.42)" : "rgba(92,56,28,0.34)";
          g.beginPath();
          g.ellipse(x + pw * (0.28 + r() * 0.44), r() * h, 4.5 + r() * 4, 9 + r() * 7, 0, 0, Math.PI * 2);
          g.fill();
        }
        // Horizontal board butt joint
        const jy = ((i * 179 + 64) % (h - 70)) + 35;
        g.fillStyle = "#2b1c12";
        g.fillRect(x, jy, pw, 2.5);
        // Dark seam between planks
        g.fillStyle = "#26180f";
        g.fillRect(x, 0, 2.4, h);
      }
      if (weathered) {
        for (let i = 0; i < 36; i++) {
          g.fillStyle = r() < 0.5 ? "rgba(56,92,42,0.44)" : "rgba(36,24,14,0.34)";
          g.beginPath();
          g.ellipse(r() * w, r() * h, 6 + r() * 14, 14 + r() * 24, (r() - 0.5) * 0.4, 0, Math.PI * 2);
          g.fill();
        }
      }
    },
    seed,
    repX,
    repY,
  );
}

/** Warm grey/beige cut masonry stone blocks (saturation controlled per Claude cartoon bible). */
export function paintStone(repX = 1, repY = 1, seed = 23): THREE.CanvasTexture {
  return makeCanvasTexture(
    512,
    512,
    (g, r, w, h) => {
      g.fillStyle = "#b8b0a1";
      g.fillRect(0, 0, w, h);
      const rows = 9;
      const rh = h / rows;
      for (let j = 0; j < rows; j++) {
        const y = j * rh;
        const off = (j % 2) * 44;
        for (let x = -off; x < w; ) {
          const bw = 72 + r() * 58;
          const v = 166 + (r() - 0.5) * 28;
          g.fillStyle = `rgb(${(v + 7) | 0},${(v + 2) | 0},${(v - 9) | 0})`;
          g.fillRect(x + 2, y + 2, bw - 3.5, rh - 3.5);
          // Subtle warm sunlit stone bevel on top edge
          g.fillStyle = "rgba(255,248,236,0.16)";
          g.fillRect(x + 3, y + 3, bw - 6, 4);
          // Mortar line
          g.strokeStyle = "#524c44";
          g.lineWidth = 2.4;
          g.strokeRect(x + 1, y + 1, bw - 2, rh - 2);
          x += bw;
        }
      }
    },
    seed,
    repX,
    repY,
  );
}

/** Sunlit painted meadow grass with clustered organic blades (never noisy speckle). */
export function paintGrass(repX = 6, repY = 6, seed = 37): THREE.CanvasTexture {
  return makeCanvasTexture(
    512,
    512,
    (g, r, w, h) => {
      g.fillStyle = "#76b04b";
      g.fillRect(0, 0, w, h);
      for (let i = 0; i < 60; i++) {
        g.fillStyle = r() < 0.5 ? "rgba(148,198,84,0.28)" : "rgba(74,126,52,0.24)";
        g.beginPath();
        g.ellipse(r() * w, r() * h, 26 + r() * 52, 16 + r() * 34, r() * Math.PI, 0, Math.PI * 2);
        g.fill();
      }
      for (let i = 0; i < 120; i++) {
        const bx = r() * w;
        const by = r() * h;
        g.strokeStyle = r() < 0.5 ? "#578c38" : "#96cb60";
        g.lineWidth = 2.2;
        g.beginPath();
        g.moveTo(bx, by);
        g.lineTo(bx + (r() - 0.5) * 8, by - 9 - r() * 10);
        g.stroke();
      }
    },
    seed,
    repX,
    repY,
  );
}

/** Muted storybook European stucco plaster facade (cream, ochre, blush, or terracotta tint). */
export function paintPlaster(baseHex = "#eadfcd", repX = 1, repY = 1, seed = 41): THREE.CanvasTexture {
  return makeCanvasTexture(
    256,
    256,
    (g, r, w, h) => {
      g.fillStyle = baseHex;
      g.fillRect(0, 0, w, h);
      for (let i = 0; i < 42; i++) {
        g.fillStyle = r() < 0.5 ? "rgba(255,250,242,0.18)" : "rgba(110,88,64,0.11)";
        g.beginPath();
        g.ellipse(r() * w, r() * h, 18 + r() * 34, 14 + r() * 28, r() * Math.PI, 0, Math.PI * 2);
        g.fill();
      }
    },
    seed,
    repX,
    repY,
  );
}

/** Overlapping Mediterranean/European terracotta roof tiles with crisp inked courses. */
export function paintRoof(repX = 2, repY = 2, seed = 53): THREE.CanvasTexture {
  return makeCanvasTexture(
    256,
    256,
    (g, r, w, h) => {
      g.fillStyle = "#b85a3a";
      g.fillRect(0, 0, w, h);
      const rows = 8;
      const cols = 8;
      const rw = w / cols;
      const rh = h / rows;
      for (let j = 0; j < rows; j++) {
        for (let i = 0; i < cols; i++) {
          const x = i * rw + (j % 2 ? rw * 0.5 : 0) - rw * 0.5;
          const y = j * rh;
          const shift = (r() - 0.5) * 18;
          g.fillStyle = `rgb(${(184 + shift) | 0},${(88 + shift * 0.5) | 0},${(56 + shift * 0.35) | 0})`;
          g.beginPath();
          g.roundRect(x + 1, y + 1, rw - 2, rh - 2, [2, 2, 10, 10]);
          g.fill();
          g.strokeStyle = "#4d2116";
          g.lineWidth = 2;
          g.stroke();
        }
      }
    },
    seed,
    repX,
    repY,
  );
}

/** Crisp cleanroom architectural panels for science/tech explainer 3D worlds (ASML style). */
export function paintLabPanels(repX = 2, repY = 2, seed = 67): THREE.CanvasTexture {
  return makeCanvasTexture(
    512,
    512,
    (g, _r, w, h) => {
      g.fillStyle = "#d5dce4";
      g.fillRect(0, 0, w, h);
      const cols = 4;
      const rows = 4;
      const cw = w / cols;
      const rh = h / rows;
      for (let j = 0; j < rows; j++) {
        for (let i = 0; i < cols; i++) {
          g.fillStyle = (i + j) % 2 === 0 ? "#dce2ea" : "#cfd7e1";
          g.fillRect(i * cw + 3, j * rh + 3, cw - 6, rh - 6);
          g.strokeStyle = "#5c6674";
          g.lineWidth = 3;
          g.strokeRect(i * cw + 2, j * rh + 2, cw - 4, rh - 4);
        }
      }
    },
    seed,
    repX,
    repY,
  );
}

/** Striped warm fabric awning texture for cozy cafe / town shop fronts. */
export function paintAwning(stripeHex = "#c8523d", creamHex = "#f8efe0"): THREE.CanvasTexture {
  return makeCanvasTexture(
    256,
    256,
    (g, _r, w, h) => {
      const stripes = 8;
      const sw = w / stripes;
      for (let i = 0; i < stripes; i++) {
        g.fillStyle = i % 2 === 0 ? stripeHex : creamHex;
        g.fillRect(i * sw, 0, sw + 1, h);
        g.fillStyle = "rgba(36,23,38,0.18)";
        g.fillRect(i * sw, 0, 2, h);
      }
      g.fillStyle = "rgba(36,23,38,0.16)";
      g.fillRect(0, h - 18, w, 18);
    },
    79,
    1,
    1,
  );
}

/** Unlit readable painted wooden shop sign (per claude-animated-shorts rule: unlit material so side sun never greys it out!). */
export function paintShopSign(label: string, accentHex = "#c8523d"): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = 512;
  c.height = 160;
  const g = c.getContext("2d")!;
  g.fillStyle = "#f7eedc";
  g.fillRect(0, 0, 512, 160);
  g.strokeStyle = "#241726";
  g.lineWidth = 10;
  g.strokeRect(8, 8, 496, 144);
  g.strokeStyle = accentHex;
  g.lineWidth = 4;
  g.strokeRect(20, 20, 472, 120);

  const clean = (label || "STUDIO CAFE").trim().slice(0, 22).toUpperCase();
  const fontSize = clean.length > 16 ? 32 : clean.length > 12 ? 36 : 42;
  g.fillStyle = "#241726";
  g.font = `800 ${fontSize}px "Plus Jakarta Sans Variable", "Segoe UI", sans-serif`;
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.fillText(clean, 256, 82, 424);

  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.needsUpdate = true;
  return t;
}

/** Unlit cleanroom monitor graphic (oscilloscope / telemetry chart). */
export function paintLabMonitor(badge = "EUV-01", accentHex = "#5aaec4"): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = 384;
  c.height = 220;
  const g = c.getContext("2d")!;
  g.fillStyle = "#2a3340";
  g.fillRect(0, 0, 384, 220);
  g.fillStyle = "#6c89a6";
  g.fillRect(16, 16, 352, 188);
  g.strokeStyle = "#1b232e";
  g.lineWidth = 6;
  g.strokeRect(16, 16, 352, 188);

  // Subtle waveform
  g.strokeStyle = "#dff1ff";
  g.lineWidth = 4;
  g.beginPath();
  for (let x = 28; x <= 356; x += 12) {
    const y = 135 + Math.sin(x * 0.06) * 26 * Math.cos(x * 0.015);
    if (x === 28) g.moveTo(x, y);
    else g.lineTo(x, y);
  }
  g.stroke();

  g.fillStyle = "#1e2733";
  g.fillRect(124, 34, 136, 40);
  g.fillStyle = accentHex;
  g.font = '700 22px "JetBrains Mono Variable", monospace';
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.fillText(badge.slice(0, 10).toUpperCase(), 192, 55);

  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.needsUpdate = true;
  return t;
}
