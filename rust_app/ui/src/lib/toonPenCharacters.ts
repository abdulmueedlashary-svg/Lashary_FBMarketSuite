// Authentic `claude-animated-shorts` (`toon.ts` MIT Pen API) 2D Bean-Head Character & FX Engine.
// Design space: 600 × 1000 logical units, soles grounded at y = 975.
// Hallmarks of this proven studio cartoon look:
// - Superellipse bean heads (h/w ~0.93, narrower chin, fuller crown — NOT generic circles!)
// - Dark plum ink `#241726` with light-weighted thick-thin outlines (heavier away from key light)
// - Soft crescent shading clipped inside head/torso/hats (NO cheap cheek-blush ovals or eye glints!)
// - Stick limbs (`0.055 * headWidth`) with crisp ink-dot hands & 2-bone IK stride cycles
// - Expressive deadpan + emotional faces (16 presets), natural blinking (every 0.5–2.3s)
// - Expanded cast: Barista, Cat/Fox/Bear/Dog/Owl Bean-Head Mascots, Roman Legionnaire, Cleanroom
//   Scientist, Modern Creator, Explorer, Robot — all unified in ONE iconic studio art style!

export type P2 = [number, number];

export const INK = "#241726";
export const SKIN = "#f4d2b4";
export const WHITE = "#ffffff";
export const SH_SKIN: [number, number, number] = [0.87, 0.77, 0.77];
export const SH_CLOTH: [number, number, number] = [0.7, 0.72, 0.85];

const TAU = Math.PI * 2;
export const rad = (deg: number) => (deg * Math.PI) / 180;

function hexToRgb(h: string): [number, number, number] {
  const clean = h.replace("#", "");
  const full = clean.length === 3 ? clean.split("").map((c) => c + c).join("") : clean.slice(0, 6);
  const v = parseInt(full || "241726", 16);
  return [(v >> 16) & 255, (v >> 8) & 255, v & 255];
}

function rgbToHex(r: number, g: number, b: number): string {
  const c = (x: number) => Math.max(0, Math.min(255, Math.round(x))).toString(16).padStart(2, "0");
  return `#${c(r)}${c(g)}${c(b)}`;
}

export function mulColor(hex: string, f: [number, number, number]): string {
  const [r, g, b] = hexToRgb(hex);
  return rgbToHex(r * f[0], g * f[1], b * f[2]);
}

export function mixColor(a: string, b: string, t: number): string {
  const [r0, g0, b0] = hexToRgb(a);
  const [r1, g1, b1] = hexToRgb(b);
  return rgbToHex(r0 + (r1 - r0) * t, g0 + (g1 - g0) * t, b0 + (b1 - b0) * t);
}

function hash1(k: number, seed: number): number {
  const x = Math.sin(k * 127.1 + seed * 311.7) * 43758.5453;
  return (x - Math.floor(x)) * 2 - 1;
}

export function rotAbout(p: P2, a: number, c: P2): P2 {
  const dx = p[0] - c[0];
  const dy = p[1] - c[1];
  const ca = Math.cos(a);
  const sa = Math.sin(a);
  return [c[0] + dx * ca - dy * sa, c[1] + dx * sa + dy * ca];
}

export function curve(a: P2, c: P2, b: P2, n = 14): P2[] {
  const pts: P2[] = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    const u = 1 - t;
    pts.push([
      u * u * a[0] + 2 * u * t * c[0] + t * t * b[0],
      u * u * a[1] + 2 * u * t * c[1] + t * t * b[1],
    ]);
  }
  return pts;
}

export function rrect(x0: number, y0: number, x1: number, y1: number, r: number): P2[] {
  const rr = Math.min(r, (x1 - x0) / 2, (y1 - y0) / 2);
  const pts: P2[] = [];
  const corners: [number, number, number][] = [
    [x1 - rr, y0 + rr, -Math.PI / 2],
    [x1 - rr, y1 - rr, 0],
    [x0 + rr, y1 - rr, Math.PI / 2],
    [x0 + rr, y0 + rr, Math.PI],
  ];
  for (const [cx, cy, a0] of corners) {
    for (let i = 0; i <= 5; i++) {
      const a = a0 + (i / 5) * (Math.PI / 2);
      pts.push([cx + Math.cos(a) * rr, cy + Math.sin(a) * rr]);
    }
  }
  return pts;
}

export function ellPts(
  cx: number,
  cy: number,
  rx: number,
  ry: number,
  a0Deg = 0,
  a1Deg = 360,
  rotDeg = 0,
  n = 36,
): P2[] {
  const pts: P2[] = [];
  const rRot = rad(rotDeg);
  const ca = Math.cos(rRot);
  const sa = Math.sin(rRot);
  for (let i = 0; i <= n; i++) {
    const a = rad(a0Deg + ((a1Deg - a0Deg) * i) / n);
    const ex = Math.cos(a) * rx;
    const ey = Math.sin(a) * ry;
    pts.push([cx + ex * ca - ey * sa, cy + ex * sa + ey * ca]);
  }
  return pts;
}

export interface BlobSpec {
  a: number;
  b: number;
  nTop: number;
  nBot: number;
  egg: number;
  asym: number;
  rot: number;
  noise: number;
  seed: number;
}

/** Iconic superellipse bean head: slightly narrower chin, fuller rounded crown, subtle organic wobble. */
export function headBlob(seed = 3, rx = 118, facing = 0): BlobSpec {
  const s = (seed % 7) - 3;
  return {
    a: rx,
    b: rx * (0.93 + s * 0.008),
    nTop: 2.08,
    nBot: 2.38,
    egg: 0.085,
    asym: 0.03 * facing,
    rot: 0,
    noise: 0.007,
    seed,
  };
}

export function blobPts(cx: number, cy: number, B: BlobSpec, n = 64): P2[] {
  const pts: P2[] = [];
  const ca = Math.cos(B.rot);
  const sa = Math.sin(B.rot);
  for (let i = 0; i < n; i++) {
    const th = (i / n) * TAU;
    const ct = Math.cos(th);
    const st = Math.sin(th);
    const exp = st < 0 ? B.nTop : B.nBot;
    const p = 2 / exp;
    const x0 = Math.sign(ct) * Math.pow(Math.abs(ct), p) * B.a;
    const y0 = Math.sign(st) * Math.pow(Math.abs(st), p) * B.b;
    const eggScale = 1 - B.egg * (st > 0 ? st : st * 0.45);
    const wobble = 1 + B.noise * (hash1(i * 0.25, B.seed) * 0.7 + Math.sin(th * 3 + B.seed) * 0.3);
    const lx = (x0 * eggScale + B.asym * B.a * Math.abs(st)) * wobble;
    const ly = y0 * wobble;
    pts.push([cx + lx * ca - ly * sa, cy + lx * sa + ly * ca]);
  }
  return pts;
}

export function thickAngle(lightRad: number): number {
  return lightRad + Math.PI;
}

export function lidOf(blink: number): number {
  return Math.max(0, Math.min(1, blink));
}

export function blinkAtFrame(frame: number, seed: number): number {
  const per = 42 + ((seed * 17) % 33);
  const ph = (frame + seed * 13) % per;
  return ph < 2 ? 0.55 : ph < 4 ? 1 : 0;
}

/** Canvas2D Pen API modeled directly on `claude-animated-shorts/vendor/toon.ts`. */
export class Pen {
  public g: CanvasRenderingContext2D;
  public rot: [number, number, number, number?, number?] | null = null;

  constructor(g: CanvasRenderingContext2D) {
    this.g = g;
  }

  private withTransform(fn: () => void) {
    const g = this.g;
    if (!this.rot) {
      fn();
      return;
    }
    const [a, cx, cy, dx = 0, dy = 0] = this.rot;
    g.save();
    g.translate(cx + dx, cy + dy);
    g.rotate(a);
    g.translate(-cx, -cy);
    fn();
    g.restore();
  }

  private trace(pts: P2[], close = true) {
    const g = this.g;
    if (pts.length === 0) return;
    g.beginPath();
    g.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) {
      g.lineTo(pts[i][0], pts[i][1]);
    }
    if (close) g.closePath();
  }

  public poly(pts: P2[], fill: string | null = null, sw = 0, sc = INK) {
    this.withTransform(() => {
      const g = this.g;
      this.trace(pts, true);
      if (fill) {
        g.fillStyle = fill;
        g.fill();
      }
      if (sw > 0) {
        g.strokeStyle = sc;
        g.lineWidth = sw;
        g.lineJoin = "round";
        g.lineCap = "round";
        g.stroke();
      }
    });
  }

  public stroke(pts: P2[], sw: number, sc = INK) {
    this.withTransform(() => {
      const g = this.g;
      this.trace(pts, false);
      g.strokeStyle = sc;
      g.lineWidth = sw;
      g.lineJoin = "round";
      g.lineCap = "round";
      g.stroke();
    });
  }

  public band(pts: P2[], fill: string, w: number, border = 2, cap: CanvasLineCap = "round") {
    this.withTransform(() => {
      const g = this.g;
      g.lineJoin = "round";
      g.lineCap = cap;
      if (border > 0) {
        this.trace(pts, false);
        g.strokeStyle = INK;
        g.lineWidth = w + border * 2;
        g.stroke();
      }
      this.trace(pts, false);
      g.strokeStyle = fill;
      g.lineWidth = w;
      g.stroke();
    });
  }

  public dot(x: number, y: number, r: number, fill = INK) {
    this.withTransform(() => {
      const g = this.g;
      g.fillStyle = fill;
      g.beginPath();
      g.arc(x, y, Math.max(0.5, r), 0, TAU);
      g.fill();
    });
  }

  public ell(
    cx: number,
    cy: number,
    rx: number,
    ry: number,
    fill: string | null = null,
    sw = 0,
    a0 = 0,
    a1 = 360,
    rotDeg = 0,
    sc = INK,
  ) {
    const pts = ellPts(cx, cy, rx, ry, a0, a1, rotDeg, 32);
    this.poly(pts, fill, sw, sc);
  }

  public clip(pts: P2[], fn: () => void) {
    this.withTransform(() => {
      const g = this.g;
      g.save();
      this.trace(pts, true);
      g.clip();
      const savedRot = this.rot;
      this.rot = null;
      fn();
      this.rot = savedRot;
      g.restore();
    });
  }

  /** Soft directional gradient fill (clothes, capes, shields). */
  public gradFill(pts: P2[], litCol: string, shadeCol: string, lightRad: number) {
    this.withTransform(() => {
      const g = this.g;
      let minX = Infinity;
      let maxX = -Infinity;
      let minY = Infinity;
      let maxY = -Infinity;
      for (const [x, y] of pts) {
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
        if (y < minY) minY = y;
        if (y > maxY) maxY = y;
      }
      const cx = (minX + maxX) / 2;
      const cy = (minY + maxY) / 2;
      const span = Math.max(maxX - minX, maxY - minY) * 0.6;
      const lx = Math.cos(lightRad) * span;
      const ly = Math.sin(lightRad) * span;
      const grad = g.createLinearGradient(cx + lx, cy + ly, cx - lx, cy - ly);
      grad.addColorStop(0, litCol);
      grad.addColorStop(0.62, litCol);
      grad.addColorStop(1, shadeCol);
      this.trace(pts, true);
      g.fillStyle = grad;
      g.fill();
    });
  }

  /** Painted crescent shadow clipped inside a bean head / helmet / torso (signature `toon.ts` look!). */
  public shadedFill(
    pts: P2[],
    litCol: string,
    shadeCol: string,
    lightRad: number,
    radius: number,
    softness = 0.25,
  ) {
    this.poly(pts, litCol, 0);
    this.clip(pts, () => {
      const g = this.g;
      // Compute center
      let cx = 0;
      let cy = 0;
      for (const [x, y] of pts) {
        cx += x;
        cy += y;
      }
      cx /= pts.length || 1;
      cy /= pts.length || 1;
      const offX = -Math.cos(lightRad) * radius * (0.28 + softness * 0.22);
      const offY = -Math.sin(lightRad) * radius * (0.28 + softness * 0.22);
      // Paint crescent on shadow side by filling shaded copy then masking lit interior
      g.save();
      g.fillStyle = shadeCol;
      g.fillRect(cx - radius * 2.2, cy - radius * 2.2, radius * 4.4, radius * 4.4);
      g.fillStyle = litCol;
      g.beginPath();
      g.ellipse(
        cx - offX * 0.85,
        cy - offY * 0.85,
        radius * 0.96,
        radius * 0.96,
        0,
        0,
        TAU,
      );
      g.fill();
      g.restore();
    });
  }

  /** Light-weighted plum `#241726` outline ring — thicker on the bottom/shadow side! */
  public inkRing(pts: P2[], baseWidth: number, thickDirRad: number) {
    this.withTransform(() => {
      const g = this.g;
      if (pts.length < 3) return;
      g.lineCap = "round";
      g.lineJoin = "round";
      g.strokeStyle = INK;
      const tx = Math.cos(thickDirRad);
      const ty = Math.sin(thickDirRad);
      // Center for outward normal estimate
      let cx = 0;
      let cy = 0;
      for (const [x, y] of pts) {
        cx += x;
        cy += y;
      }
      cx /= pts.length;
      cy /= pts.length;

      for (let i = 0; i < pts.length; i++) {
        const a = pts[i];
        const b = pts[(i + 1) % pts.length];
        const mx = (a[0] + b[0]) * 0.5 - cx;
        const my = (a[1] + b[1]) * 0.5 - cy;
        const l = Math.hypot(mx, my) || 1;
        const dot = (mx / l) * tx + (my / l) * ty;
        const weight = baseWidth * (0.8 + 0.55 * Math.max(0, (dot + 1) * 0.5));
        g.lineWidth = weight;
        g.beginPath();
        g.moveTo(a[0], a[1]);
        g.lineTo(b[0], b[1]);
        g.stroke();
      }
    });
  }
}

interface FaceDef {
  eye: [string, string];
  brow: [number, number];
  mouth: string;
}

export const FACES: Record<string, FaceDef> = {
  neutral: { eye: ["dot", "dot"], brow: [0, 0], mouth: "dash" },
  stern: { eye: ["lid", "lid"], brow: [5, -2], mouth: "frown" },
  stubborn: { eye: ["lid", "lid"], brow: [6, -3], mouth: "frown" },
  smile: { eye: ["dot", "dot"], brow: [-2, 1], mouth: "smile" },
  happy: { eye: ["arc", "arc"], brow: [-3, 2], mouth: "grin" },
  grin: { eye: ["arc", "arc"], brow: [-2, 2], mouth: "grin" },
  laugh: { eye: ["arc", "arc"], brow: [-4, 2], mouth: "open_smile" },
  shock: { eye: ["wide", "wide"], brow: [-6, 4], mouth: "o" },
  surprised: { eye: ["wide", "wide"], brow: [-5, 4], mouth: "o" },
  nervous: { eye: ["dot", "dot"], brow: [-4, 3], mouth: "wavy" },
  shy: { eye: ["lid", "lid"], brow: [-3, 2], mouth: "small_smile" },
  squint: { eye: ["slit", "slit"], brow: [4, -2], mouth: "dash" },
  snore: { eye: ["dash", "dash"], brow: [0, -1], mouth: "o" },
  thinking: { eye: ["dot", "lid"], brow: [-3, 3], mouth: "dash" },
  excited: { eye: ["wide", "wide"], brow: [-4, 3], mouth: "open_smile" },
  talking: { eye: ["dot", "dot"], brow: [-2, 1], mouth: "talk" },
  angry: { eye: ["lid", "lid"], brow: [8, -4], mouth: "frown" },
};

function drawFaceFront(
  p: Pen,
  cx: number,
  hc: number,
  W: number,
  expr: string,
  facing: number,
  look: number,
  lid: number,
  skin: string,
  talkPhase = 0,
  animalNose?: "cat" | "dog" | "fox" | "bear" | "owl" | null,
) {
  const u = W / 100;
  const f = FACES[expr] || FACES.neutral;
  const ox = cx + facing * 7 * u;
  const eyeGap = 13.5 * u; // ~0.27 W apart per style bible
  const eyeY = hc - 4 * u;
  const lk = look * 3.5 * u;

  for (let idx = 0; idx < 2; idx++) {
    const s = idx === 0 ? -1 : 1;
    const ex = ox + s * eyeGap;
    const et = lid > 0.72 ? "dash" : f.eye[idx];

    if (et === "dash" || et === "slit") {
      p.stroke(
        [
          [ex - 7.5 * u, eyeY],
          [ex + 7.5 * u, eyeY],
        ],
        et === "slit" ? 4.2 * u : 3.2 * u,
        INK,
      );
    } else if (et === "arc") {
      p.stroke(
        curve([ex - 8 * u, eyeY + 2 * u], [ex, eyeY - 9 * u], [ex + 8 * u, eyeY + 2 * u]),
        3.6 * u,
        INK,
      );
    } else if (et === "wide") {
      p.ell(ex, eyeY, 9.5 * u, 11 * u, WHITE, 3 * u);
      p.dot(ex + lk * 0.5, eyeY, 3.8 * u, INK);
    } else if (et === "lid") {
      // Deadpan half-lidded signature eye (like Roman soldier in stills.jpg!)
      p.ell(ex, eyeY, 8 * u, 5.5 * u, WHITE, 0);
      p.dot(ex + lk, eyeY + 1 * u, 3.6 * u, INK);
      // Upper lid cut
      p.poly(
        [
          [ex - 9.5 * u, eyeY - 9 * u],
          [ex + 9.5 * u, eyeY - 9 * u],
          [ex + 9.5 * u, eyeY - 0.5 * u],
          [ex - 9.5 * u, eyeY - 0.5 * u],
        ],
        skin,
        0,
      );
      p.stroke(
        [
          [ex - 9.5 * u, eyeY - 0.5 * u],
          [ex + 9.5 * u, eyeY - 0.5 * u],
        ],
        3.4 * u,
        INK,
      );
    } else {
      // Clean solid dark-plum dot eye (no white specular glints!)
      const h = Math.max(1.5, (1 - lid * 0.8) * 5.6 * u);
      p.ell(ex + lk * 0.4, eyeY, 4.4 * u, h, INK, 0);
    }

    // Expressive brows
    const tilt = f.brow[0] * s;
    const raise = f.brow[1];
    const by = eyeY - 13 * u - raise * u;
    p.stroke(
      [
        [ex - 8 * u, by - tilt * 0.45 * u],
        [ex + 8 * u, by + tilt * 0.45 * u],
      ],
      3.4 * u,
      INK,
    );
  }

  // Optional clean inked snout/beak for bean-head mascots
  const mouthY = hc + 18 * u;
  if (animalNose === "cat" || animalNose === "fox") {
    p.poly(
      [
        [ox - 4.5 * u, hc + 7 * u],
        [ox + 4.5 * u, hc + 7 * u],
        [ox, hc + 12 * u],
      ],
      "#3a222a",
      1.6 * u,
    );
    // Clean minimal whisker ticks
    for (const s of [-1, 1]) {
      p.stroke([[ox + s * 22 * u, hc + 9 * u], [ox + s * 36 * u, hc + 6 * u]], 2 * u, INK);
      p.stroke([[ox + s * 22 * u, hc + 14 * u], [ox + s * 35 * u, hc + 15 * u]], 2 * u, INK);
    }
  } else if (animalNose === "bear" || animalNose === "dog") {
    p.ell(ox, hc + 13 * u, 16 * u, 11 * u, mixColor(skin, WHITE, 0.45), 2.2 * u);
    p.ell(ox, hc + 8.5 * u, 6.5 * u, 4.5 * u, INK, 0);
  } else if (animalNose === "owl") {
    p.poly(
      [
        [ox - 6 * u, hc + 5 * u],
        [ox + 6 * u, hc + 5 * u],
        [ox, hc + 16 * u],
      ],
      "#e2a63b",
      2.6 * u,
    );
  }

  // Mouth
  const m = f.mouth;
  if (m === "frown") {
    p.stroke(curve([ox - 9 * u, mouthY + 4 * u], [ox, mouthY - 5 * u], [ox + 9 * u, mouthY + 4 * u]), 3.4 * u, INK);
  } else if (m === "smile" || m === "small_smile") {
    const mw = m === "small_smile" ? 6.5 : 10;
    p.stroke(curve([ox - mw * u, mouthY - 2 * u], [ox, mouthY + 7 * u], [ox + mw * u, mouthY - 2 * u]), 3.3 * u, INK);
  } else if (m === "grin") {
    const gp = [
      ...curve([ox - 12 * u, mouthY - 2 * u], [ox, mouthY + 11 * u], [ox + 12 * u, mouthY - 2 * u]),
      [ox - 12 * u, mouthY - 2 * u] as P2,
    ];
    p.poly(gp, WHITE, 3.2 * u);
  } else if (m === "open_smile") {
    const gp = [
      ...curve([ox - 13 * u, mouthY - 3 * u], [ox, mouthY + 14 * u], [ox + 13 * u, mouthY - 3 * u]),
      [ox - 13 * u, mouthY - 3 * u] as P2,
    ];
    p.poly(gp, "#6e2632", 3.2 * u);
  } else if (m === "o") {
    p.ell(ox, mouthY + 2 * u, 6.5 * u, 8 * u, "#5a1e28", 3 * u);
  } else if (m === "wavy") {
    p.stroke(
      [
        [ox - 10 * u, mouthY + 1 * u],
        [ox - 4 * u, mouthY - 2 * u],
        [ox + 3 * u, mouthY + 2 * u],
        [ox + 10 * u, mouthY - 1 * u],
      ],
      3 * u,
      INK,
    );
  } else if (m === "talk") {
    const open = 2.5 + Math.abs(Math.sin(talkPhase * 12)) * 6.5;
    p.ell(ox, mouthY + 1 * u, 8 * u, open * u, "#6e2632", 3 * u);
  } else {
    p.stroke(
      [
        [ox - 8 * u, mouthY],
        [ox + 8 * u, mouthY],
      ],
      3.3 * u,
      INK,
    );
  }
}

export interface ToonCharacterOptions {
  role?:
    | "barista"
    | "legion"
    | "old_legion"
    | "scientist"
    | "creator"
    | "toga"
    | "worker"
    | "warrior"
    | "cat"
    | "fox"
    | "bear"
    | "dog"
    | "owl"
    | "robot_cute";
  primaryHex?: string;
  accentHex?: string;
  expr?: string;
  blink?: number;
  look?: number;
  facing?: number;
  seed?: number;
  leftArm?: "hang" | "wave" | "point" | "up" | "hip" | "shield" | "cup" | "reach" | "cross";
  rightArm?: "hang" | "wave" | "point" | "up" | "hip" | "spear" | "cup" | "reach" | "cross";
  tilt?: number;
  headTilt?: number;
  bob?: number;
  step?: number;
  wavePhase?: number;
  talkPhase?: number;
  lightRad?: number;
}

/**
 * Draws a full studio-grade `toon.ts` character onto a 600 × 1000 logical Canvas2D Pen.
 * Feet rest cleanly on `y = 975` for seamless grounding in Three.js 3D worlds!
 */
export function drawToonCharacter(p: Pen, opts: ToonCharacterOptions = {}) {
  const role = opts.role || "barista";
  const seed = opts.seed ?? 3;
  const facing = opts.facing ?? 0;
  const look = opts.look ?? 0;
  const blink = opts.blink ?? 0;
  const tilt = opts.tilt ?? 0;
  const headTilt = opts.headTilt ?? 0;
  const bob = opts.bob ?? 0;
  const step = opts.step ?? 0;
  const light = opts.lightRad ?? rad(-120);
  const thick = thickAngle(light);
  const lid = lidOf(blink);

  const isCat = role === "cat";
  const isFox = role === "fox";
  const isBear = role === "bear";
  const isDog = role === "dog";
  const isOwl = role === "owl";
  const isRobot = role === "robot_cute";
  const isLegion = role === "legion" || role === "old_legion";
  const isOld = role === "old_legion";
  const isWarrior = role === "warrior";
  const isScientist = role === "scientist";
  const isBarista = role === "barista" || isCat;
  const isToga = role === "toga";

  const tunic =
    opts.primaryHex ||
    (isWarrior
      ? "#8c1d24"
      : isLegion
        ? isOld
          ? "#9c4a3c"
          : "#b8322f"
        : isScientist
          ? "#eef2f6"
          : isToga
            ? "#f1ead8"
            : isCat
              ? "#d97742"
              : isFox
                ? "#cf6838"
                : isBear
                  ? "#9e6b43"
                  : isDog
                    ? "#c88d55"
                  : isOwl
                    ? "#7d6452"
                    : isRobot
                      ? "#4d647a"
                      : "#3f7467");

  const accent = opts.accentHex || (isBarista ? "#f4ead8" : isScientist ? "#4f7fb8" : "#d9a845");
  const skin = isCat
    ? opts.primaryHex || "#e69454"
    : isFox
      ? opts.primaryHex || "#d96c38"
      : isBear
        ? opts.primaryHex || "#a67148"
        : isDog
          ? opts.primaryHex || "#d49a64"
          : isOwl
            ? "#b59678"
            : isRobot
              ? "#cfd8e3"
              : isOld
                ? "#f3d6bb"
                : SKIN;

  const H = headBlob(seed, 118, facing);
  const W = 2 * H.a;
  const HH = 2 * H.b;
  const u = W / 100;
  const sole = 975;
  const legsL = 1.38;
  const torsoL = 1.08;
  const torsoBot = sole - legsL * HH - bob * HH;
  const chin = torsoBot - torsoL * HH;
  const hc = chin - H.b;
  const hipY = torsoBot - 0.12 * HH;
  const ow = 5.1 * u;
  const cx = 300;
  const legCol = mixColor(tunic, INK, 0.58);
  const armCol = mixColor(tunic, INK, 0.45);

  p.rot = null;

  // Cape for legionnaire
  if (isLegion) {
    const capeCol = isOld ? "#6e3330" : "#8f2228";
    const cp: P2[] = [
      [cx - 0.48 * W, chin + 0.08 * HH],
      [cx + 0.48 * W, chin + 0.08 * HH],
      [cx + 0.62 * W, sole - 0.55 * HH],
      [cx + 0.18 * W, sole - 0.46 * HH],
      [cx - 0.2 * W, sole - 0.5 * HH],
      [cx - 0.62 * W, sole - 0.55 * HH],
    ];
    p.gradFill(cp, capeCol, mulColor(capeCol, [0.6, 0.6, 0.72]), light);
    p.inkRing(cp, ow * 0.8, thick);
  }

  // Animated mascot tail (behind body)
  if (isCat || isFox || isDog) {
    const wag = Math.sin((opts.wavePhase || 0) * 3.5) * 18 * u;
    const tPts = curve(
      [cx + 0.34 * W, torsoBot - 0.1 * HH],
      [cx + 0.76 * W, torsoBot - 0.32 * HH + wag],
      [cx + 0.68 * W + wag * 0.3, torsoBot - 0.68 * HH],
    );
    p.band(tPts, skin, 13 * u, 3.2 * u, "round");
  }

  // Legs (stick legs with planted boots/sandals + crisp stride cycle)
  for (const side of [-1, 1]) {
    const stride = step ? Math.sin(TAU * (step + (side > 0 ? 0.5 : 0))) : 0;
    const lift = Math.max(0, stride) * 28;
    const swingX = stride * 12 * u;
    const hx = cx + side * 16 * u;
    const fx = cx + side * 21 * u + swingX;
    const fy = sole - 4 * u - lift;
    p.stroke(
      curve([hx, hipY], [(hx + fx) / 2 + side * 2 * u, (hipY + fy) / 2], [fx, fy]),
      5.8 * u,
      legCol,
    );
    const shoeCol = isLegion ? "#7a4a2a" : "#322730";
    p.stroke(
      [
        [fx - side * 3 * u, fy],
        [fx + side * 13 * u, fy + 0.5 * u],
      ],
      7.6 * u + 3,
      INK,
    );
    p.stroke(
      [
        [fx - side * 3 * u, fy],
        [fx + side * 13 * u, fy + 0.5 * u],
      ],
      7.2 * u,
      shoeCol,
    );
  }

  // Upper body
  p.rot = tilt ? [rad(tilt), cx, hipY] : null;
  const T: BlobSpec = {
    a: (0.4 * W) / 1.06,
    b: 0.5 * (torsoBot - (chin - 0.24 * HH)),
    nTop: 2.2,
    nBot: 2.6,
    egg: 0.12,
    asym: 0.04 * facing,
    rot: 0,
    noise: 0.006,
    seed: seed + 7,
  };
  const tcx = cx + 3 * u * facing;
  const tcy = torsoBot - T.b;
  const tp = blobPts(tcx, tcy, T);

  const shoulder = (side: number): P2 => [tcx + side * 0.84 * T.a, chin + 0.12 * HH];
  const makeArm = (side: number, pose: string) => {
    const s = shoulder(side);
    const X = (k: number) => tcx + side * (T.a * 1.1 + k * u);
    const wv = opts.wavePhase || 0;
    switch (pose) {
      case "spear":
        return { pts: [s, [X(6), s[1] + 0.42 * HH], [X(10), s[1] + 0.2 * HH]] as P2[], front: false, cup: false };
      case "point":
        return { pts: [s, [X(26), s[1] - 0.02 * HH], [X(58), s[1] - 0.12 * HH]] as P2[], front: false, cup: false };
      case "up":
        return { pts: [s, [X(14), s[1] - 0.28 * HH], [X(22), s[1] - 0.72 * HH]] as P2[], front: false, cup: false };
      case "wave":
        return {
          pts: [
            s,
            [X(16), s[1] - 0.18 * HH],
            [X(28 + 11 * Math.sin(wv * 6)), s[1] - 0.62 * HH],
          ] as P2[],
          front: false,
          cup: false,
        };
      case "cup":
        return {
          pts: [s, [X(16), s[1] + 0.22 * HH], [X(32), s[1] + 0.02 * HH]] as P2[],
          front: true,
          cup: true,
        };
      case "hip":
        return {
          pts: [s, [X(20), s[1] + 0.28 * HH], [tcx + side * T.a * 0.92, torsoBot - 0.28 * HH]] as P2[],
          front: false,
          cup: false,
        };
      case "shield":
        return {
          pts: [s, [X(4), s[1] + 0.4 * HH], [tcx + side * 0.6 * T.a, torsoBot - 0.1 * HH]] as P2[],
          front: true,
          cup: false,
        };
      case "cross":
        return {
          pts: [s, [X(2), s[1] + 0.36 * HH], [tcx - side * 0.44 * T.a, s[1] + 0.3 * HH]] as P2[],
          front: true,
          cup: false,
        };
      case "reach":
        return {
          pts: [s, [X(36), s[1] - 0.08 * HH], [X(68), s[1] - 0.38 * HH]] as P2[],
          front: false,
          cup: false,
        };
      default:
        return {
          pts: [s, [X(4), s[1] + 0.46 * HH], [X(3), chin + 1.02 * HH]] as P2[],
          front: false,
          cup: false,
        };
    }
  };

  const leftPose = opts.leftArm || (isLegion ? "shield" : isBarista ? "cup" : "hang");
  const rightPose = opts.rightArm || (isLegion ? "spear" : "wave");
  const arms = [makeArm(-1, leftPose), makeArm(1, rightPose)];

  const drawArm = (a: { pts: P2[]; front: boolean; cup: boolean }) => {
    p.stroke(curve(a.pts[0], a.pts[1], a.pts[2]), 5.4 * u, armCol);
    const [hx, hy] = a.pts[2];
    p.dot(hx, hy, 5.6 * u, INK);
    if (a.cup) {
      // Crisp inked takeaway coffee cup with warm sleeve & rising steam
      p.poly(rrect(hx - 13 * u, hy - 28 * u, hx + 13 * u, hy + 2 * u, 4 * u), "#faf4ea", 2.8 * u);
      p.poly(rrect(hx - 13.5 * u, hy - 18 * u, hx + 13.5 * u, hy - 8 * u, 2 * u), "#c87b4b", 2 * u);
      p.poly(rrect(hx - 15 * u, hy - 33 * u, hx + 15 * u, hy - 26 * u, 3 * u), "#4a3328", 2.4 * u);
    }
  };

  // Spear behind body for Roman legionnaire
  if (isLegion && rightPose === "spear") {
    const [hx] = arms[1].pts[2];
    const s0: P2 = [hx + 2 * u, sole - 2 * u];
    const s1: P2 = [hx - 3 * u, 70];
    p.band([s0, s1], isOld ? "#6d5236" : "#8a5a34", 4.2 * u, 1.4 * u, "round");
    p.poly(
      [
        [s1[0] - 7 * u, s1[1] + 6 * u],
        [s1[0], s1[1] - 34 * u],
        [s1[0] + 7 * u, s1[1] + 6 * u],
        [s1[0], s1[1] + 14 * u],
      ],
      isOld ? "#8b7c6a" : "#c9cfd6",
      2 * u,
    );
  }

  for (const a of arms) if (!a.front) drawArm(a);

  // Tunic skirt for legionnaire
  if (isLegion) {
    const sk: P2[] = [
      [tcx - 0.92 * T.a, torsoBot - 0.2 * HH],
      [tcx + 0.92 * T.a, torsoBot - 0.2 * HH],
      [tcx + 1.0 * T.a, torsoBot + 0.3 * HH],
      [tcx - 1.0 * T.a, torsoBot + 0.3 * HH],
    ];
    p.gradFill(sk, tunic, mulColor(tunic, SH_CLOTH), light);
    p.poly(sk, null, ow * 0.8);
  }

  // Torso body with directional shade
  const bodyShirt = isBarista && (isCat || role === "barista") ? "#3e6958" : tunic;
  p.gradFill(tp, bodyShirt, mulColor(bodyShirt, SH_CLOTH), light);
  p.clip(tp, () => {
    if (isLegion) {
      const top = chin - 0.1 * HH;
      const bot = torsoBot - 0.25 * HH;
      for (let i = 0; i < 5; i++) {
        const y0 = top + ((bot - top) * i) / 5;
        const y1 = top + ((bot - top) * (i + 1)) / 5;
        const col = isOld ? (i % 2 ? "#8d8679" : "#9a9384") : i % 2 ? "#a7b0ba" : "#bcc4cc";
        p.poly(
          [
            [tcx - 1.5 * T.a, y0],
            [tcx + 1.5 * T.a, y0 + 3 * u],
            [tcx + 1.5 * T.a, y1 + 3 * u],
            [tcx - 1.5 * T.a, y1],
          ],
          col,
          1.8 * u,
        );
      }
      p.band(
        [
          [tcx - 1.4 * T.a, torsoBot - 0.2 * HH],
          [tcx + 1.4 * T.a, torsoBot - 0.2 * HH],
        ],
        "#7a4a2a",
        0.08 * HH,
        1.5 * u,
      );
    } else if (isBarista) {
      // Crisp barista apron with pocket + neck strap
      p.poly(
        [
          [tcx - 0.56 * T.a, chin + 0.14 * HH],
          [tcx + 0.56 * T.a, chin + 0.14 * HH],
          [tcx + 0.72 * T.a, torsoBot + 0.12 * HH],
          [tcx - 0.72 * T.a, torsoBot + 0.12 * HH],
        ],
        accent,
        2.2 * u,
      );
      p.poly(
        rrect(tcx - 0.32 * T.a, torsoBot - 0.36 * HH, tcx + 0.32 * T.a, torsoBot - 0.12 * HH, 5 * u),
        mulColor(accent, [0.92, 0.9, 0.86]),
        1.8 * u,
      );
    } else if (isScientist) {
      // Cleanroom lab coat lapel + pocket badge
      p.stroke(
        [
          [tcx, chin + 0.08 * HH],
          [tcx, torsoBot + 0.1 * HH],
        ],
        2.6 * u,
        "#68788a",
      );
      p.poly(rrect(tcx + 10 * u, chin + 0.25 * HH, tcx + 30 * u, chin + 0.38 * HH, 3 * u), accent, 1.8 * u);
    } else if (isToga) {
      p.band(
        [
          [tcx - 1.0 * T.a, chin - 0.1 * HH],
          [tcx + 1.1 * T.a, torsoBot - 0.1 * HH],
        ],
        "#6b3c8f",
        0.16 * HH,
        1.6 * u,
      );
    } else if (isRobot) {
      p.poly(rrect(tcx - 24 * u, chin + 0.24 * HH, tcx + 24 * u, chin + 0.58 * HH, 6 * u), "#25303d", 2.2 * u);
      p.dot(tcx, chin + 0.41 * HH, 7 * u, "#34d399");
    } else {
      // Crisp collar + waist belt
      p.band(
        [
          [tcx - 1.4 * T.a, torsoBot - 0.24 * HH],
          [tcx + 1.4 * T.a, torsoBot - 0.24 * HH],
        ],
        "#382e36",
        0.055 * HH,
        1.2 * u,
      );
      p.stroke(
        [
          [tcx - 0.22 * T.a, chin + 0.02 * HH],
          [tcx, chin + 0.16 * HH],
          [tcx + 0.22 * T.a, chin + 0.02 * HH],
        ],
        2.2 * u,
      );
    }
  });
  p.inkRing(tp, ow, thick);

  for (const a of arms) if (a.front) drawArm(a);

  // Roman scutum shield
  if (isLegion && leftPose === "shield") {
    const sx = tcx - 0.54 * T.a;
    const sy = torsoBot + 0.04 * HH;
    const sw = 0.35 * W;
    const sh = 0.76 * HH;
    const sp = rrect(sx - sw, sy - sh, sx + sw, sy + sh, 8 * u);
    p.gradFill(sp, "#c0302c", "#7d1d22", light);
    p.clip(sp, () => {
      p.band(
        [
          [sx - sw, sy],
          [sx + sw, sy],
        ],
        "#d9a845",
        6 * u,
        1.2 * u,
      );
      p.band(
        [
          [sx, sy - sh],
          [sx, sy + sh],
        ],
        "#d9a845",
        6 * u,
        1.2 * u,
      );
    });
    p.ell(sx, sy, 13 * u, 13 * u, "#e6c068", 2.2 * u);
    p.inkRing(sp, ow, thick);
  }

  // ---- Head (iconic superellipse bean head with light-weighted plum ink) ----
  const [cpx, cpy] = rotAbout([cx, chin], rad(tilt), [cx, hipY]);
  const Ah = tilt + headTilt;
  p.rot = Ah ? [rad(Ah), cx, chin, cpx - cx, cpy - chin] : null;

  // Animal ears / robot antenna BEHIND head
  if (isCat || isFox) {
    const earH = isFox ? 58 * u : 46 * u;
    for (const s of [-1, 1]) {
      const ear: P2[] = [
        [cx + s * 22 * u, hc - H.b * 0.78],
        [cx + s * 52 * u, hc - H.b * 0.84 - earH],
        [cx + s * 60 * u, hc - H.b * 0.22],
      ];
      p.shadedFill(ear, skin, mulColor(skin, SH_SKIN), light, 30 * u);
      p.inkRing(ear, ow * 0.85, thick);
      const inner: P2[] = [
        [cx + s * 30 * u, hc - H.b * 0.72],
        [cx + s * 48 * u, hc - H.b * 0.76 - earH * 0.62],
        [cx + s * 52 * u, hc - H.b * 0.34],
      ];
      p.poly(inner, "#e4a498", 0);
    }
  } else if (isBear) {
    for (const s of [-1, 1]) {
      const ep = ellPts(cx + s * 44 * u, hc - H.b * 0.82, 22 * u, 21 * u);
      p.shadedFill(ep, skin, mulColor(skin, SH_SKIN), light, 22 * u);
      p.inkRing(ep, ow * 0.85, thick);
      p.ell(cx + s * 44 * u, hc - H.b * 0.82, 11 * u, 11 * u, "#d4a684", 0);
    }
  } else if (isDog) {
    for (const s of [-1, 1]) {
      const ep = ellPts(cx + s * 58 * u, hc + 4 * u, 18 * u, 38 * u, 0, 360, s * 14);
      p.shadedFill(ep, mulColor(skin, [0.8, 0.75, 0.75]), mulColor(skin, [0.62, 0.58, 0.6]), light, 26 * u);
      p.inkRing(ep, ow * 0.85, thick);
    }
  } else if (isRobot) {
    p.stroke([[cx, hc - H.b], [cx, hc - H.b - 34 * u]], 4.2 * u, INK);
    p.ell(cx, hc - H.b - 38 * u, 10 * u, 10 * u, "#10b981", 3 * u);
  }

  // Roman crest behind helmet
  if (isLegion) {
    const cy0 = hc - H.b * 0.96;
    const crP = ellPts(cx, cy0 + 2 * u, 0.62 * W, 0.36 * HH, 180, 360, 0, 36);
    const crestCol = isOld ? "#8d4b3f" : "#d2372f";
    p.shadedFill(crP, crestCol, mulColor(crestCol, [0.7, 0.62, 0.72]), light, 0.6 * W, 0.3);
    p.inkRing(crP, ow * 0.85, thick);
  }

  const hp = blobPts(cx, hc, H);
  p.shadedFill(hp, skin, mulColor(skin, SH_SKIN), light, H.a);
  p.inkRing(hp, ow, thick);

  // Headgear / hair
  if (isLegion) {
    const bandY = hc - H.b * 0.42;
    const bowlCol = isOld ? "#8f8a7e" : "#aeb6bf";
    const bp = ellPts(cx, bandY, H.a * 1.05, H.b * 0.66, 180, 360, 0, 40);
    p.shadedFill(bp, bowlCol, mulColor(bowlCol, [0.62, 0.64, 0.72]), light, H.a, 0.38);
    p.inkRing(bp, ow * 0.9, thick);
    p.band(
      [
        [cx - H.a * 1.05, bandY],
        [cx + H.a * 1.05, bandY],
      ],
      isOld ? "#a88a4a" : "#d9a845",
      7 * u,
      1.8 * u,
      "round",
    );
    // Cheek guards
    for (const s of [-1, 1]) {
      const x0 = cx + s * 0.78 * H.a;
      const x1 = cx + s * 1.06 * H.a;
      const pts: P2[] = [
        [x0, bandY],
        [x1, bandY],
        [x1 - s * 4 * u, hc + H.b * 0.45],
        [x0 + s * 4 * u, hc + H.b * 0.45],
      ];
      p.shadedFill(pts, bowlCol, mulColor(bowlCol, [0.64, 0.66, 0.74]), light, 20 * u);
      p.poly(pts, null, ow * 0.75);
    }
    if (isOld) {
      const bd = blobPts(cx + 5 * u * facing, hc + 0.84 * H.b, {
        a: 0.6 * H.a,
        b: 0.72 * H.b,
        nTop: 2.4,
        nBot: 1.6,
        egg: -0.35,
        asym: 0,
        rot: 0,
        noise: 0.02,
        seed: seed + 4,
      });
      p.shadedFill(bd, "#f4f1ea", "#dcd8d2", light, 0.6 * H.a, 0.3);
      p.inkRing(bd, ow * 0.8, thick);
    }
  } else if (role === "barista" || role === "worker") {
    // Classic clean peaked barista/craftsman cap
    const bandY = hc - H.b * 0.44;
    const capCol = role === "barista" ? "#2f4f46" : "#c2733a";
    const bp = ellPts(cx, bandY, H.a * 1.03, H.b * 0.62, 180, 360, 0, 36);
    p.shadedFill(bp, capCol, mulColor(capCol, SH_CLOTH), light, H.a, 0.3);
    p.inkRing(bp, ow * 0.88, thick);
    p.band(
      [
        [cx - H.a * 1.08, bandY],
        [cx + H.a * 1.18, bandY + 2 * u],
      ],
      mulColor(capCol, [0.85, 0.85, 0.9]),
      7 * u,
      2.2 * u,
      "round",
    );
  } else if (isWarrior) {
    // Dramatic spiky anime warrior mane + crimson samurai armor collar + glowing crimson eyes!
    const maneCol = "#1a1722";
    const backSpikes: P2[] = [
      [cx - H.a * 1.38, hc + H.b * 0.62],
      [cx - H.a * 1.12, hc - H.b * 0.25],
      [cx - H.a * 1.46, hc - H.b * 0.62],
      [cx - H.a * 0.72, hc - H.b * 0.96],
      [cx - H.a * 0.22, hc - H.b * 1.32],
      [cx + H.a * 0.24, hc - H.b * 1.15],
      [cx + H.a * 0.85, hc - H.b * 1.24],
      [cx + H.a * 1.44, hc - H.b * 0.56],
      [cx + H.a * 1.16, hc - H.b * 0.16],
      [cx + H.a * 1.38, hc + H.b * 0.66],
      [cx + H.a * 0.88, hc + H.b * 0.92],
      [cx - H.a * 0.88, hc + H.b * 0.92],
    ];
    p.shadedFill(backSpikes, maneCol, "#0e0c14", light, H.a * 1.4, 0.28);
    p.inkRing(backSpikes, ow * 0.92, thick);
    // Forehead spiky bangs
    const bangs: P2[] = [
      [cx - H.a * 1.05, hc - H.b * 0.42],
      [cx - H.a * 0.55, hc - H.b * 0.12],
      [cx - H.a * 0.15, hc - H.b * 0.58],
      [cx + H.a * 0.08, hc - H.b * 0.05],
      [cx + H.a * 0.48, hc - H.b * 0.54],
      [cx + H.a * 1.04, hc - H.b * 0.36],
      [cx + H.a * 0.75, hc - H.b * 0.98],
      [cx - H.a * 0.75, hc - H.b * 0.98],
    ];
    p.poly(bangs, maneCol, ow * 0.65);
  } else if (isScientist || role === "creator" || isToga) {
    // Clean sculpted hair cap (exact `asml_tin_laser` look!)
    const hairCol = isScientist ? "#4a3222" : role === "creator" ? "#241e26" : "#3b2a20";
    const bandY = hc - H.b * 0.44;
    const hpCap = ellPts(cx, bandY, H.a * 1.03, H.b * 0.64, 180, 360, 0, 36);
    p.shadedFill(hpCap, hairCol, mulColor(hairCol, [0.75, 0.75, 0.82]), light, H.a, 0.25);
    p.inkRing(hpCap, ow * 0.85, thick);
  } else if (isCat) {
    // Tiny cute barista cap nestled between cat ears
    const capP = ellPts(cx, hc - H.b * 0.76, H.a * 0.52, H.b * 0.3, 180, 360, 0, 24);
    p.shadedFill(capP, "#2f574b", "#1e3a32", light, H.a * 0.5);
    p.inkRing(capP, ow * 0.72, thick);
  }

  // Face
  const noseType = isCat ? "cat" : isFox ? "fox" : isBear ? "bear" : isDog ? "dog" : isOwl ? "owl" : null;
  drawFaceFront(
    p,
    cx,
    hc,
    W,
    isWarrior ? "narrow" : opts.expr || "smile",
    facing,
    look,
    lid,
    skin,
    opts.talkPhase || 0,
    noseType,
  );
  if (isWarrior && lid < 0.7) {
    // Glowing crimson anime eyes accent
    const eyeY = hc - 2 * (W / 100);
    const ox = cx + facing * 14 * (W / 100);
    for (const s of [-1, 1]) {
      p.dot(ox + s * 17 * (W / 100), eyeY, 4.4 * (W / 100), "#ef233c");
      p.dot(ox + s * 17 * (W / 100), eyeY, 1.8 * (W / 100), "#111116");
    }
  }

  p.rot = null;
}

/** Soft cartoon cloud card (600 × 300). */
export function drawToonCloud(p: Pen, seed = 1) {
  const blobs: [number, number, number][] = [
    [150, 190, 82],
    [250, 148, 108],
    [362, 158, 96],
    [452, 194, 72],
    [300, 208, 92],
  ];
  for (const [x, y, r] of blobs) {
    p.ell(x + ((seed * 37) % 20) - 10, y, r, r * 0.8, "#ffffff", 0);
  }
  p.ell(300, 232, 232, 42, "#ffffff", 0);
}

/** Tight ground contact shadow (128 × 128 multiply canvas). */
export function drawContactShadow(p: Pen, col = "#443d4c") {
  const g = p.g;
  g.fillStyle = WHITE;
  g.fillRect(0, 0, 128, 128);
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 62);
  gr.addColorStop(0, col);
  gr.addColorStop(0.45, mixColor(col, WHITE, 0.25));
  gr.addColorStop(0.75, mixColor(col, WHITE, 0.72));
  gr.addColorStop(1, WHITE);
  g.fillStyle = gr;
  g.fillRect(0, 0, 128, 128);
}

/** Impact comic star burst FX card (500 × 500, t in 0..1). */
export function drawFxBurst(p: Pen, t: number, col = "#fff3b0") {
  const c = 250;
  const e = 1 - Math.pow(1 - Math.max(0, Math.min(1, t)), 3);
  for (let i = 0; i < 10; i++) {
    const a = rad(i * 36 + 7 * (i % 2));
    const ra = 40 + 190 * e * (0.75 + 0.25 * (i % 2));
    p.poly(
      [
        [c + 20 * Math.cos(a + 0.18), c + 20 * Math.sin(a + 0.18)],
        [c + ra * Math.cos(a), c + ra * Math.sin(a)],
        [c + 20 * Math.cos(a - 0.18), c + 20 * Math.sin(a - 0.18)],
      ],
      col,
      Math.max(3, 8 * (1 - t)),
    );
  }
}
