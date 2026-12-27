// Studio-Grade Three.js Inked 3D World + `toon.ts` 2D Character Card + Sculta/Jolteon PBR 3D Engine.
// Faithfully implements the proven `claude-animated-shorts` (`cartoon-short-kit`) two-pass WebGL pipeline:
//   Pass 1: Color RenderTarget (2-step MeshToonMaterial + painted Canvas2D textures + 3D sky dome + river + NOINK toon.ts cards)
//   Pass 2: Normal + Linear Depth RenderTarget (Layer 0 world geometry ONLY — character cards live on NOINK Layer 1)
//   Pass 3: Screen-space Sobel Normal-Crease + Depth-Jump Black Ink Outline (#0b0a0c) + Bokeh Depth-of-Field + Grade
// Plus dedicated PBR 3-Point Jolteon Studio mode (`sculta_3d_studio`) with genuine parametric 3D Sculta meshes!

import * as THREE from "three";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import type { CartoonActorSpec, GenerativeScene, SceneProgramV2 } from "../ipc";
import {
  paintAwning,
  paintGrass,
  paintLabMonitor,
  paintLabPanels,
  paintPlanks,
  paintPlaster,
  paintRoof,
  paintShopSign,
  paintStone,
} from "./paintedTextures";
import {
  blinkAtFrame,
  drawContactShadow,
  drawToonCharacter,
  drawToonCloud,
  Pen,
  rad,
  type ToonCharacterOptions,
} from "./toonPenCharacters";

const NOINK_LAYER = 1;

export type WorldPresetId =
  | "cozy_town_cafe"
  | "historical_bridge"
  | "science_cleanroom"
  | "urban_rooftop"
  | "sculta_3d_studio";

export interface LightMoodConfig {
  az: number;
  el: number;
  skyTop: string;
  skyHor: string;
  fog: string;
  fogNear: number;
  fogFar: number;
  sunHex: string;
  sunIntensity: number;
  hemiSky: string;
  hemiGround: string;
  hemiIntensity: number;
  waterDeep: string;
  waterShallow: string;
  glintHex: string;
  cardTint: string;
  sat: number;
  vig: number;
  showSunDisc: boolean;
}

const LIGHT_MOODS: Record<string, LightMoodConfig> = {
  day: {
    az: 132,
    el: 48,
    skyTop: "#3e7fd2",
    skyHor: "#bfd8f2",
    fog: "#c4dbf2",
    fogNear: 58,
    fogFar: 260,
    sunHex: "#fff4e0",
    sunIntensity: 2.55,
    hemiSky: "#d8e8fc",
    hemiGround: "#aba084",
    hemiIntensity: 1.55,
    waterDeep: "#2c6c8c",
    waterShallow: "#5aaec4",
    glintHex: "#effaff",
    cardTint: "#ffffff",
    sat: 1.09,
    vig: 0.12,
    showSunDisc: false,
  },
  golden: {
    az: 14,
    el: 13,
    skyTop: "#6f6eb0",
    skyHor: "#ffc27e",
    fog: "#f2bc8c",
    fogNear: 48,
    fogFar: 220,
    sunHex: "#ffbc76",
    sunIntensity: 2.85,
    hemiSky: "#b2a8de",
    hemiGround: "#7e6052",
    hemiIntensity: 1.35,
    waterDeep: "#3d5a86",
    waterShallow: "#d99a6e",
    glintHex: "#ffe2a8",
    cardTint: "#ffe8d4",
    sat: 1.12,
    vig: 0.2,
    showSunDisc: true,
  },
  cleanroom: {
    az: 115,
    el: 58,
    skyTop: "#c4d1de",
    skyHor: "#e8eef4",
    fog: "#dfe6ee",
    fogNear: 45,
    fogFar: 180,
    sunHex: "#ffffff",
    sunIntensity: 2.25,
    hemiSky: "#f2f6fc",
    hemiGround: "#a4aebc",
    hemiIntensity: 1.48,
    waterDeep: "#365f7a",
    waterShallow: "#6fa6c7",
    glintHex: "#ffffff",
    cardTint: "#ffffff",
    sat: 1.04,
    vig: 0.1,
    showSunDisc: false,
  },
  twilight: {
    az: 25,
    el: 18,
    skyTop: "#243054",
    skyHor: "#d47e6e",
    fog: "#966672",
    fogNear: 45,
    fogFar: 195,
    sunHex: "#ffac7c",
    sunIntensity: 2.4,
    hemiSky: "#8488be",
    hemiGround: "#4f465c",
    hemiIntensity: 1.28,
    waterDeep: "#253052",
    waterShallow: "#7d5b76",
    glintHex: "#ffd6a8",
    cardTint: "#fae4da",
    sat: 1.1,
    vig: 0.22,
    showSunDisc: true,
  },
  studio_dark: {
    az: 42,
    el: 42,
    skyTop: "#171c26",
    skyHor: "#262f3f",
    fog: "#1b212d",
    fogNear: 32,
    fogFar: 110,
    sunHex: "#fff7ec",
    sunIntensity: 3.1,
    hemiSky: "#d8e6fa",
    hemiGround: "#444e60",
    hemiIntensity: 1.35,
    waterDeep: "#141923",
    waterShallow: "#1f2836",
    glintHex: "#ffffff",
    cardTint: "#ffffff",
    sat: 1.06,
    vig: 0.16,
    showSunDisc: false,
  },
};

function smoothstep(t: number): number {
  const x = Math.max(0, Math.min(1, t));
  return x * x * x * (x * (x * 6 - 15) + 10);
}

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}

function lerp3(
  a: [number, number, number],
  b: [number, number, number],
  t: number,
): [number, number, number] {
  return [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
}

/** Resolves the right 3D world preset from a `SceneProgramV2` (supports both explicit worldPreset and prompt inference!). */
export function resolveWorldPreset(program: SceneProgramV2): WorldPresetId {
  const explicit = (program as SceneProgramV2 & { worldPreset?: string }).worldPreset?.toLowerCase();
  if (
    explicit === "cozy_town_cafe" ||
    explicit === "historical_bridge" ||
    explicit === "science_cleanroom" ||
    explicit === "urban_rooftop" ||
    explicit === "sculta_3d_studio"
  ) {
    return explicit;
  }
  const niche = (program.niche || "").toLowerCase();
  const text = `${program.title} ${program.prompt}`.toLowerCase();
  if (niche === "studio_3d") return "sculta_3d_studio";
  if (niche === "anime_comic") return "urban_rooftop";
  if (
    text.includes("roman") ||
    text.includes("soldier") ||
    text.includes("bridge") ||
    text.includes("empire") ||
    text.includes("knight") ||
    text.includes("history") ||
    text.includes("medieval") ||
    text.includes("war") ||
    text.includes("king")
  ) {
    return "historical_bridge";
  }
  if (
    text.includes("laser") ||
    text.includes("chip") ||
    text.includes("science") ||
    text.includes("lab") ||
    text.includes("robot") ||
    text.includes("space") ||
    text.includes("atom") ||
    text.includes("physics") ||
    text.includes("ai ") ||
    text.includes("tech") ||
    niche === "youtube_doc"
  ) {
    return "science_cleanroom";
  }
  return "cozy_town_cafe";
}

function inferActorRole(
  actor: CartoonActorSpec,
  world: WorldPresetId,
  promptText: string,
): ToonCharacterOptions["role"] {
  const sp = (actor.species || "").toLowerCase();
  const txt = `${actor.name || ""} ${promptText}`.toLowerCase();
  if (
    /\b(madara|uchiha|naruto|sasuke|goku|anime|warrior|samurai|shinobi|ninja|hero|knight|sensei)\b/.test(
      txt,
    )
  ) {
    return "warrior";
  }
  if (sp === "cat" || txt.includes("cat") || txt.includes("kitten") || txt.includes("whisker")) return "cat";
  if (sp === "fox") return "fox";
  if (sp === "bear" || sp === "panda") return "bear";
  if (sp === "dog" || sp === "puppy") return "dog";
  if (sp === "owl") return "owl";
  if (sp === "robot_cute" || sp === "robot") return "robot_cute";
  if (world === "historical_bridge") return txt.includes("old") ? "old_legion" : "legion";
  if (world === "science_cleanroom") return "scientist";
  if (world === "cozy_town_cafe") return "barista";
  return "creator";
}

function inferLightMood(scene: GenerativeScene, world: WorldPresetId, sceneIdx: number): LightMoodConfig {
  if (world === "sculta_3d_studio") return LIGHT_MOODS.studio_dark;
  if (world === "science_cleanroom") return LIGHT_MOODS.cleanroom;
  if (world === "urban_rooftop") return LIGHT_MOODS.twilight;
  const bd = (scene.backdropStyle || "").toLowerCase();
  if (bd === "golden_sunset" || sceneIdx === 2) return LIGHT_MOODS.golden;
  if (bd === "night_sky") return LIGHT_MOODS.twilight;
  return LIGHT_MOODS.day;
}

// ---------- Normal + Linear Depth Override Material (Pass 2 for Ink + DOF) ----------
const ND_VERT = `
  varying vec3 vNormalView;
  varying float vDepth;
  void main() {
    vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
    vNormalView = normalize(normalMatrix * normal);
    vDepth = -mvPos.z;
    gl_Position = projectionMatrix * mvPos;
  }
`;

const ND_FRAG = `
  uniform float uFar;
  varying vec3 vNormalView;
  varying float vDepth;
  void main() {
    vec3 n = normalize(vNormalView) * 0.5 + 0.5;
    float d = clamp(vDepth / uFar, 0.0, 1.0);
    gl_FragColor = vec4(n, d);
  }
`;

// ---------- Post-Processing Shader: Black Ink Outlines + Bokeh DOF + Grade (Pass 3) ----------
// World renders with black ink + bokeh DOF; `NOINK` 2D toon.ts character cards composite razor-sharp in Pass 4!
const POST_VERT = `
  varying vec2 vUv;
  void main() {
    vUv = uv;
    gl_Position = vec4(position.xy, 0.0, 1.0);
  }
`;

const POST_FRAG = `
  uniform sampler2D uColor;
  uniform sampler2D uND;
  uniform vec2 uRes;
  uniform float uFar;
  uniform float uFocus;
  uniform float uCInf;
  uniform float uInkOn;
  uniform float uSat;
  uniform float uVig;
  uniform float uFlash;
  uniform vec3 uFogCol;
  varying vec2 vUv;

  float depthAt(vec2 uv) {
    return texture2D(uND, clamp(uv, vec2(0.001), vec2(0.999))).a * uFar;
  }

  vec3 normAt(vec2 uv) {
    return texture2D(uND, clamp(uv, vec2(0.001), vec2(0.999))).rgb * 2.0 - 1.0;
  }

  float edgeAt(vec2 uv) {
    if (uInkOn < 0.5) return 0.0;
    float d0 = depthAt(uv);
    if (d0 >= uFar * 0.96) return 0.0;
    float scale = max(1.0, uRes.y / 640.0);
    float radPx = mix(1.75, 1.05, clamp((d0 - 5.0) / 70.0, 0.0, 1.0)) * scale;
    vec2 px = radPx / uRes;

    vec3 n0 = normAt(uv);
    float dMax = 0.0;
    float nMax = 0.0;
    vec2 offs[8];
    offs[0] = vec2( 1.0,  0.0);
    offs[1] = vec2(-1.0,  0.0);
    offs[2] = vec2( 0.0,  1.0);
    offs[3] = vec2( 0.0, -1.0);
    offs[4] = vec2( 0.7,  0.7);
    offs[5] = vec2(-0.7,  0.7);
    offs[6] = vec2( 0.7, -0.7);
    offs[7] = vec2(-0.7, -0.7);

    for (int i = 0; i < 8; i++) {
      vec2 suv = uv + offs[i] * px;
      float d1 = depthAt(suv);
      float rel = abs(d1 - d0) / max(d0, 1.5);
      dMax = max(dMax, rel);
      if (d1 < uFar * 0.95) {
        vec3 n1 = normAt(suv);
        nMax = max(nMax, 1.0 - max(0.0, dot(n0, n1)));
      }
    }

    float eDepth = smoothstep(0.036, 0.105, dMax);
    float eNorm = smoothstep(0.26, 0.58, nMax) * 0.8;
    float e = max(eDepth, eNorm);
    float farFade = 1.0 - smoothstep(140.0, uFar * 0.92, d0) * 0.45;
    return clamp(e * farFade, 0.0, 1.0);
  }

  vec3 sampleInked(vec2 uv) {
    vec3 col = texture2D(uColor, clamp(uv, vec2(0.001), vec2(0.999))).rgb;
    float e = edgeAt(uv);
    float d0 = depthAt(uv);
    vec3 inkCol = mix(vec3(0.043, 0.039, 0.052), uFogCol * 0.42, smoothstep(75.0, 220.0, d0) * 0.32);
    return mix(col, inkCol, e * 0.9);
  }

  void main() {
    vec3 baseCol = sampleInked(vUv);
    vec3 outCol = baseCol;

    // 16-tap Vogel Bokeh Depth-of-Field on World Background (characters stay 100% razor sharp in Pass 4!)
    if (uCInf > 0.4) {
      float d0 = depthAt(vUv);
      float coc = abs(d0 - uFocus) / max(d0, 1.5) * uCInf * (uRes.y / 960.0);
      coc = clamp(coc, 0.0, 9.0);
      if (coc > 0.65) {
        vec3 acc = baseCol;
        float wSum = 1.0;
        for (int i = 1; i <= 16; i++) {
          float fi = float(i);
          float r = sqrt(fi / 16.0) * coc;
          float ang = fi * 2.3999632;
          vec2 duv = vec2(cos(ang), sin(ang)) * r / uRes;
          vec2 suv = clamp(vUv + duv, vec2(0.002), vec2(0.998));
          float ds = depthAt(suv);
          float w = (ds + 0.6 >= d0) ? 1.0 : 0.35;
          acc += sampleInked(suv) * w;
          wSum += w;
        }
        outCol = acc / wSum;
      }
    }

    float luma = dot(outCol, vec3(0.2126, 0.7152, 0.0722));
    outCol = mix(vec3(luma), outCol, uSat);
    vec2 dv = vUv - 0.5;
    float vig = 1.0 - dot(dv, dv) * uVig * 1.5;
    outCol *= clamp(vig, 0.7, 1.0);
    outCol = mix(outCol, vec3(1.0), clamp(uFlash, 0.0, 1.0));
    gl_FragColor = vec4(outCol, 1.0);
  }
`;

// ---------- Sky Dome Shader ----------
const SKY_VERT = `
  varying vec3 vDir;
  void main() {
    vDir = normalize(position);
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;

const SKY_FRAG = `
  uniform vec3 uTop;
  uniform vec3 uHor;
  uniform vec3 uSunDir;
  uniform float uShowSun;
  varying vec3 vDir;
  void main() {
    float h = clamp(vDir.y * 1.65, 0.0, 1.0);
    vec3 col = mix(uHor, uTop, pow(h, 0.72));
    if (uShowSun > 0.5) {
      float sd = max(0.0, dot(normalize(vDir), normalize(uSunDir)));
      col += vec3(1.0, 0.86, 0.62) * smoothstep(0.992, 0.9985, sd) * 1.1;
      col += vec3(1.0, 0.78, 0.52) * pow(sd, 18.0) * 0.35;
    }
    gl_FragColor = vec4(col, 1.0);
  }
`;

// ---------- Flowing Animated River Water Shader ----------
const WATER_VERT = `
  varying vec2 vUv;
  varying vec3 vWorld;
  void main() {
    vUv = uv;
    vec4 wp = modelMatrix * vec4(position, 1.0);
    vWorld = wp.xyz;
    gl_Position = projectionMatrix * viewMatrix * wp;
  }
`;

const WATER_FRAG = `
  uniform float uTime;
  uniform vec3 uDeep;
  uniform vec3 uShallow;
  uniform vec3 uGlint;
  varying vec2 vUv;
  varying vec3 vWorld;
  void main() {
    float flow = vWorld.z * 0.28 - uTime * 0.95;
    float wave = sin(flow + sin(vWorld.x * 0.45) * 1.6) * 0.5 + 0.5;
    float streak = smoothstep(0.76, 0.92, sin(vWorld.z * 0.7 - uTime * 1.4 + vWorld.x * 0.35));
    float bank = smoothstep(0.0, 0.25, abs(vUv.x - 0.5) * 2.0);
    vec3 col = mix(uDeep, uShallow, 0.32 + wave * 0.38 + bank * 0.22);
    col = mix(col, uGlint, streak * 0.48);
    gl_FragColor = vec4(col, 1.0);
  }
`;

interface CardSlot {
  mesh: THREE.Mesh;
  shadow: THREE.Mesh;
  canvas: HTMLCanvasElement;
  ctx: CanvasRenderingContext2D;
  tex: THREE.CanvasTexture;
  lastKey: string;
}

export class ClaudeCartoon3DEngine {
  private renderer: THREE.WebGLRenderer;
  private scene: THREE.Scene;
  private camera: THREE.PerspectiveCamera;
  private colorRT: THREE.WebGLRenderTarget;
  private ndRT: THREE.WebGLRenderTarget;
  private ndMat: THREE.ShaderMaterial;
  private postScene: THREE.Scene;
  private postCam: THREE.OrthographicCamera;
  private postMat: THREE.ShaderMaterial;

  private sunLight: THREE.DirectionalLight;
  private hemiLight: THREE.HemisphereLight;
  private fillLight: THREE.PointLight;
  private rimLight: THREE.DirectionalLight;
  private skyMat: THREE.ShaderMaterial;
  private waterMat: THREE.ShaderMaterial;
  private toonGrad: THREE.DataTexture;
  private studioEnvRT: THREE.WebGLRenderTarget;
  private skyMesh: THREE.Mesh;

  private worldGroup: THREE.Group;
  private actorGroup: THREE.Group;
  private propGroup: THREE.Group;
  private cloudGroup: THREE.Group;

  private cardSlots: CardSlot[] = [];
  private contactShadowTex: THREE.CanvasTexture;
  private ownedTextures: THREE.Texture[] = [];
  private ownedGeos: THREE.BufferGeometry[] = [];
  private ownedMats: THREE.Material[] = [];

  private currentWorldKey = "";
  private activeWorldPreset: WorldPresetId = "cozy_town_cafe";
  private heroMeshGroup: THREE.Group | null = null;
  private width = 480;
  private height = 854;
  private disposed = false;

  constructor(canvas: HTMLCanvasElement, w: number, h: number) {
    this.width = Math.max(240, w);
    this.height = Math.max(240, h);

    this.renderer = new THREE.WebGLRenderer({
      canvas,
      antialias: true,
      alpha: false,
      preserveDrawingBuffer: true,
      powerPreference: "high-performance",
    });
    this.renderer.setPixelRatio(1);
    this.renderer.setSize(this.width, this.height, false);
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.NeutralToneMapping;
    this.renderer.toneMappingExposure = 1.02;

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(38, this.width / this.height, 0.25, 360);
    this.camera.layers.enable(0);
    this.camera.layers.enable(NOINK_LAYER);

    // Render targets for 2-pass Ink + Bokeh DOF
    this.colorRT = new THREE.WebGLRenderTarget(this.width, this.height, {
      minFilter: THREE.LinearFilter,
      magFilter: THREE.LinearFilter,
      format: THREE.RGBAFormat,
      samples: 2,
    });
    this.ndRT = new THREE.WebGLRenderTarget(this.width, this.height, {
      minFilter: THREE.NearestFilter,
      magFilter: THREE.NearestFilter,
      format: THREE.RGBAFormat,
    });

    this.ndMat = new THREE.ShaderMaterial({
      vertexShader: ND_VERT,
      fragmentShader: ND_FRAG,
      uniforms: { uFar: { value: 260 } },
    });

    this.postScene = new THREE.Scene();
    this.postCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.postMat = new THREE.ShaderMaterial({
      vertexShader: POST_VERT,
      fragmentShader: POST_FRAG,
      uniforms: {
        uColor: { value: this.colorRT.texture },
        uND: { value: this.ndRT.texture },
        uRes: { value: new THREE.Vector2(this.width, this.height) },
        uFar: { value: 260 },
        uFocus: { value: 8.5 },
        uCInf: { value: 6.5 },
        uInkOn: { value: 1.0 },
        uSat: { value: 1.09 },
        uVig: { value: 0.16 },
        uFlash: { value: 0.0 },
        uFogCol: { value: new THREE.Color("#c4dbf2") },
      },
      depthWrite: false,
      depthTest: false,
    });
    const postGeo = new THREE.PlaneGeometry(2, 2);
    this.postScene.add(new THREE.Mesh(postGeo, this.postMat));

    // 2-step bright storybook cel ramp (warm sunlit shadows, ZERO crushed blacks!)
    const gradData = new Uint8Array([188, 188, 188, 255, 255, 255, 255, 255]);
    this.toonGrad = new THREE.DataTexture(gradData, 2, 1, THREE.RGBAFormat);
    this.toonGrad.minFilter = THREE.NearestFilter;
    this.toonGrad.magFilter = THREE.NearestFilter;
    this.toonGrad.generateMipmaps = false;
    this.toonGrad.needsUpdate = true;

    // Pre-bake Studio Lightbox Environment for gleaming Sculta + Jolteon PBR metals & glass!
    const pmrem = new THREE.PMREMGenerator(this.renderer);
    this.studioEnvRT = pmrem.fromScene(new RoomEnvironment(), 0.04);
    pmrem.dispose();

    // Sky Dome (Layer 0 background, excluded from ND pass via depth)
    this.skyMat = new THREE.ShaderMaterial({
      vertexShader: SKY_VERT,
      fragmentShader: SKY_FRAG,
      side: THREE.BackSide,
      depthWrite: false,
      uniforms: {
        uTop: { value: new THREE.Color("#3e7fd2") },
        uHor: { value: new THREE.Color("#bfd8f2") },
        uSunDir: { value: new THREE.Vector3(0.4, 0.5, 0.7) },
        uShowSun: { value: 0.0 },
      },
    });
    this.skyMesh = new THREE.Mesh(new THREE.SphereGeometry(290, 24, 16), this.skyMat);
    this.skyMesh.layers.set(0);
    this.scene.add(this.skyMesh);

    // Water Shader Material
    this.waterMat = new THREE.ShaderMaterial({
      vertexShader: WATER_VERT,
      fragmentShader: WATER_FRAG,
      uniforms: {
        uTime: { value: 0 },
        uDeep: { value: new THREE.Color("#2c6c8c") },
        uShallow: { value: new THREE.Color("#5aaec4") },
        uGlint: { value: new THREE.Color("#effaff") },
      },
    });

    // 3-Point Studio + Sun Lighting Rig
    this.hemiLight = new THREE.HemisphereLight("#c8dcf6", "#8d8266", 1.15);
    this.scene.add(this.hemiLight);

    this.sunLight = new THREE.DirectionalLight("#fff2dc", 2.35);
    this.sunLight.position.set(-22, 30, 18);
    this.sunLight.castShadow = true;
    this.sunLight.shadow.mapSize.set(1024, 1024);
    this.sunLight.shadow.camera.near = 2;
    this.sunLight.shadow.camera.far = 120;
    const ext = 24;
    this.sunLight.shadow.camera.left = -ext;
    this.sunLight.shadow.camera.right = ext;
    this.sunLight.shadow.camera.top = ext;
    this.sunLight.shadow.camera.bottom = -ext;
    this.sunLight.shadow.bias = -0.0006;
    this.scene.add(this.sunLight);
    this.scene.add(this.sunLight.target);

    this.fillLight = new THREE.PointLight("#d8e8ff", 0.0, 40);
    this.fillLight.position.set(6, 5, 8);
    this.scene.add(this.fillLight);

    this.rimLight = new THREE.DirectionalLight("#10b981", 0.0);
    this.rimLight.position.set(10, 7, -12);
    this.scene.add(this.rimLight);

    this.worldGroup = new THREE.Group();
    this.propGroup = new THREE.Group();
    this.actorGroup = new THREE.Group();
    this.cloudGroup = new THREE.Group();
    this.scene.add(this.worldGroup, this.propGroup, this.actorGroup, this.cloudGroup);

    // Pre-build contact shadow texture
    const shC = document.createElement("canvas");
    shC.width = 128;
    shC.height = 128;
    drawContactShadow(new Pen(shC.getContext("2d")!), "#403848");
    this.contactShadowTex = new THREE.CanvasTexture(shC);
    this.contactShadowTex.colorSpace = THREE.SRGBColorSpace;
  }

  public resize(w: number, h: number) {
    if (this.disposed) return;
    const nw = Math.max(240, Math.round(w));
    const nh = Math.max(240, Math.round(h));
    if (nw === this.width && nh === this.height) return;
    this.width = nw;
    this.height = nh;
    this.renderer.setSize(nw, nh, false);
    this.camera.aspect = nw / nh;
    this.camera.updateProjectionMatrix();
    this.colorRT.setSize(nw, nh);
    this.ndRT.setSize(nw, nh);
    this.postMat.uniforms.uRes.value.set(nw, nh);
  }

  private trackGeo<T extends THREE.BufferGeometry>(g: T): T {
    this.ownedGeos.push(g);
    return g;
  }

  private trackMat<T extends THREE.Material>(m: T): T {
    this.ownedMats.push(m);
    return m;
  }

  private trackTex<T extends THREE.Texture>(t: T): T {
    this.ownedTextures.push(t);
    return t;
  }

  private toonMat(color: string | number, map?: THREE.Texture): THREE.MeshToonMaterial {
    return this.trackMat(
      new THREE.MeshToonMaterial({
        color,
        map: map || null,
        gradientMap: this.toonGrad,
      }),
    );
  }

  private clearWorld() {
    while (this.worldGroup.children.length > 0) this.worldGroup.remove(this.worldGroup.children[0]);
    while (this.propGroup.children.length > 0) this.propGroup.remove(this.propGroup.children[0]);
    while (this.cloudGroup.children.length > 0) this.cloudGroup.remove(this.cloudGroup.children[0]);
    this.heroMeshGroup = null;

    for (const g of this.ownedGeos) g.dispose();
    for (const m of this.ownedMats) m.dispose();
    for (const t of this.ownedTextures) t.dispose();
    this.ownedGeos = [];
    this.ownedMats = [];
    this.ownedTextures = [];
  }

  private addHouse(
    parent: THREE.Group,
    x: number,
    y: number,
    z: number,
    w: number,
    h: number,
    d: number,
    plasterHex: string,
    rotY = 0,
    seed = 1,
  ) {
    const g = new THREE.Group();
    g.position.set(x, y, z);
    g.rotation.y = rotY;

    const wallTex = this.trackTex(paintPlaster(plasterHex, 1, 1, seed));
    const roofTex = this.trackTex(paintRoof(2, 2, seed + 5));
    const wallMat = this.toonMat("#ffffff", wallTex);
    const roofMat = this.toonMat("#ffffff", roofTex);
    const trimMat = this.toonMat("#6a584a");
    const winMat = this.toonMat("#39506a");

    // Stone plinth
    const plinth = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(w + 0.35, 0.7, d + 0.35)), this.toonMat("#9a9285"));
    plinth.position.y = 0.35;
    plinth.castShadow = true;
    plinth.receiveShadow = true;
    g.add(plinth);

    // Main facade
    const body = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(w, h, d)), wallMat);
    body.position.y = h / 2 + 0.5;
    body.castShadow = true;
    body.receiveShadow = true;
    g.add(body);

    // Pitched hip/gable roof
    const roof = new THREE.Mesh(this.trackGeo(new THREE.ConeGeometry(Math.max(w, d) * 0.78, h * 0.48, 4)), roofMat);
    roof.position.y = h + 0.5 + h * 0.24;
    roof.rotation.y = Math.PI / 4;
    roof.castShadow = true;
    g.add(roof);

    // Chimney
    const chim = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(0.65, 1.5, 0.65)), this.toonMat("#a86552"));
    chim.position.set(w * 0.24, h + 1.4, -d * 0.15);
    g.add(chim);

    // Windows with shutters
    for (const sx of [-w * 0.24, w * 0.24]) {
      const win = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(0.95, 1.15, 0.14)), winMat);
      win.position.set(sx, h * 0.62 + 0.4, d / 2 + 0.04);
      g.add(win);
      const sill = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(1.18, 0.16, 0.24)), trimMat);
      sill.position.set(sx, h * 0.62 - 0.22, d / 2 + 0.08);
      g.add(sill);
    }

    // Door
    const door = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(1.25, 2.25, 0.16)), trimMat);
    door.position.set(0, 1.6, d / 2 + 0.05);
    g.add(door);

    parent.add(g);
  }

  private addTree(parent: THREE.Group, x: number, y: number, z: number, scale = 1, cypress = false) {
    const g = new THREE.Group();
    g.position.set(x, y, z);
    const trunk = new THREE.Mesh(
      this.trackGeo(new THREE.CylinderGeometry(0.22 * scale, 0.34 * scale, 2.2 * scale, 8)),
      this.toonMat("#6f4d34"),
    );
    trunk.position.y = 1.1 * scale;
    trunk.castShadow = true;
    g.add(trunk);

    if (cypress) {
      const crown = new THREE.Mesh(
        this.trackGeo(new THREE.ConeGeometry(0.95 * scale, 4.4 * scale, 9)),
        this.toonMat("#4e7c3e"),
      );
      crown.position.y = 3.5 * scale;
      crown.castShadow = true;
      g.add(crown);
    } else {
      const fMat = this.toonMat("#5e9944");
      for (const [ox, oy, oz, r] of [
        [0, 2.8, 0, 1.35],
        [-0.75, 2.35, 0.35, 0.95],
        [0.72, 2.45, -0.25, 1.0],
      ]) {
        const puff = new THREE.Mesh(this.trackGeo(new THREE.IcosahedronGeometry(r * scale, 1)), fMat);
        puff.position.set(ox * scale, oy * scale, oz * scale);
        puff.castShadow = true;
        g.add(puff);
      }
    }
    parent.add(g);
  }

  private addClouds() {
    for (let i = 0; i < 6; i++) {
      const c = document.createElement("canvas");
      c.width = 600;
      c.height = 300;
      drawToonCloud(new Pen(c.getContext("2d")!), i + 1);
      const tex = this.trackTex(new THREE.CanvasTexture(c));
      tex.colorSpace = THREE.SRGBColorSpace;
      const mat = this.trackMat(
        new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, opacity: 0.92 }),
      );
      const mesh = new THREE.Mesh(this.trackGeo(new THREE.PlaneGeometry(18, 9)), mat);
      mesh.position.set(-48 + i * 20, 24 + (i % 3) * 5, -62 - (i % 2) * 24);
      mesh.layers.set(0);
      this.cloudGroup.add(mesh);
    }
  }

  private buildWorld(program: SceneProgramV2) {
    const preset = resolveWorldPreset(program);
    const objShape = program.scenes?.[0]?.object3dShape || "product_box";
    const key = `${preset}|${program.title}|${objShape}|${program.palette?.primaryHex || ""}`;
    if (this.currentWorldKey === key) return;
    this.currentWorldKey = key;
    this.activeWorldPreset = preset;
    this.clearWorld();

    const accent = program.palette?.primaryHex || "#10b981";

    if (preset === "sculta_3d_studio") {
      // === REAL SCULTA + JOLTEON + BONEDRY PBR 3D STUDIO ===
      const floorGeo = this.trackGeo(new THREE.CylinderGeometry(18, 18, 0.4, 48));
      const floorMat = this.trackMat(
        new THREE.MeshStandardMaterial({
          color: "#151922",
          roughness: 0.34,
          metalness: 0.45,
        }),
      );
      const floor = new THREE.Mesh(floorGeo, floorMat);
      floor.position.y = -0.2;
      floor.receiveShadow = true;
      this.worldGroup.add(floor);

      // Brushed aluminum turntable pedestal
      const pedGeo = this.trackGeo(new THREE.CylinderGeometry(2.65, 2.95, 0.42, 48));
      const pedMat = this.trackMat(
        new THREE.MeshStandardMaterial({
          color: "#222936",
          roughness: 0.25,
          metalness: 0.82,
        }),
      );
      const ped = new THREE.Mesh(pedGeo, pedMat);
      ped.position.y = 0.21;
      ped.receiveShadow = true;
      ped.castShadow = true;
      this.worldGroup.add(ped);

      // Subtle architectural emerald accent ring on pedestal bevel
      const ring = new THREE.Mesh(
        this.trackGeo(new THREE.TorusGeometry(2.68, 0.035, 16, 64)),
        this.trackMat(
          new THREE.MeshStandardMaterial({
            color: accent,
            emissive: accent,
            emissiveIntensity: 0.65,
            roughness: 0.2,
            metalness: 0.7,
          }),
        ),
      );
      ring.rotation.x = Math.PI / 2;
      ring.position.y = 0.42;
      this.worldGroup.add(ring);

      // Studio cyclorama backdrop ribs
      for (let i = -3; i <= 3; i++) {
        const rib = new THREE.Mesh(
          this.trackGeo(new THREE.BoxGeometry(0.12, 9, 0.25)),
          this.trackMat(new THREE.MeshStandardMaterial({ color: "#1e2430", roughness: 0.7, metalness: 0.3 })),
        );
        rib.position.set(i * 2.4, 4.5, -8.5);
        this.worldGroup.add(rib);
      }

      // Parametric Sculta Hero 3D Assembly
      const hero = new THREE.Group();
      hero.position.set(0, 1.75, 0);
      this.heroMeshGroup = hero;

      const metalMat = this.trackMat(
        new THREE.MeshStandardMaterial({ color: "#b8c4d4", roughness: 0.22, metalness: 0.9 }),
      );
      const accentMat = this.trackMat(
        new THREE.MeshStandardMaterial({ color: accent, roughness: 0.28, metalness: 0.72 }),
      );
      const darkGlassMat = this.trackMat(
        new THREE.MeshPhysicalMaterial({
          color: "#11161f",
          roughness: 0.12,
          metalness: 0.25,
          clearcoat: 1.0,
          clearcoatRoughness: 0.08,
        }),
      );

      const promptLow = `${program.title} ${program.prompt}`.toLowerCase();
      if (
        /\b(madara|uchiha|naruto|sasuke|goku|anime|warrior|samurai|shinobi|ninja|knight|hero|character|portrait|fighter)\b/.test(
          promptLow,
        )
      ) {
        // Stylized Anime Warrior / Shinobi Armored 3D Sculpt (Crimson Armor + Obsidian Hair + Glowing Crimson Eyes + Katana!)
        const armorMat = this.trackMat(
          new THREE.MeshStandardMaterial({ color: "#9e1c24", roughness: 0.26, metalness: 0.68 }),
        );
        const obsidianMat = this.trackMat(
          new THREE.MeshStandardMaterial({ color: "#151722", roughness: 0.36, metalness: 0.42 }),
        );
        const skinMat = this.trackMat(
          new THREE.MeshStandardMaterial({ color: "#e5c2ad", roughness: 0.52, metalness: 0.05 }),
        );
        const crimsonGlowMat = this.trackMat(
          new THREE.MeshStandardMaterial({
            color: "#ff2438",
            emissive: "#ff1e32",
            emissiveIntensity: 2.2,
            roughness: 0.15,
            metalness: 0.2,
          }),
        );

        // Armored torso + layered samurai breastplates
        const torso = new THREE.Mesh(this.trackGeo(new THREE.CylinderGeometry(0.68, 0.56, 1.4, 32)), obsidianMat);
        torso.scale.set(1.15, 1.0, 0.72);
        torso.position.y = -0.58;
        torso.castShadow = true;
        hero.add(torso);

        for (const py of [-0.9, -0.55, -0.2]) {
          const plate = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(1.28, 0.26, 0.26)), armorMat);
          plate.position.set(0, py, 0.36);
          plate.castShadow = true;
          hero.add(plate);
        }

        // Layered samurai shoulder pauldrons
        for (const sx of [-0.95, 0.95]) {
          const pauldron = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(0.56, 0.34, 0.76)), armorMat);
          pauldron.position.set(sx, 0.04, 0.05);
          pauldron.rotation.z = -sx * 0.28;
          pauldron.castShadow = true;
          hero.add(pauldron);
        }

        // Sculpted head + glowing crimson eyes
        const head = new THREE.Mesh(this.trackGeo(new THREE.SphereGeometry(0.45, 32, 24)), skinMat);
        head.scale.set(0.92, 1.08, 0.96);
        head.position.set(0, 0.56, 0.06);
        head.castShadow = true;
        hero.add(head);

        for (const ex of [-0.15, 0.15]) {
          const eye = new THREE.Mesh(this.trackGeo(new THREE.SphereGeometry(0.062, 16, 16)), crimsonGlowMat);
          eye.position.set(ex, 0.6, 0.45);
          hero.add(eye);
        }

        // Dramatic wild spiky hair silhouette
        const spikes: [number, number, number, number, number, number, number, number][] = [
          [0, 0.98, -0.14, -0.45, 0, 0, 0.52, 0.96],
          [-0.4, 0.88, -0.12, -0.25, 0, 0.48, 0.36, 0.88],
          [0.4, 0.88, -0.12, -0.25, 0, -0.48, 0.36, 0.88],
          [-0.55, 0.5, -0.18, -0.15, 0, 0.68, 0.32, 0.94],
          [0.55, 0.5, -0.18, -0.15, 0, -0.68, 0.32, 0.94],
          [0, 0.35, -0.36, -0.62, 0, 0, 0.64, 1.18],
        ];
        for (const [hx, hy, hz, rx, ry, rz, rad1, len] of spikes) {
          const spike = new THREE.Mesh(this.trackGeo(new THREE.ConeGeometry(rad1, len, 14)), obsidianMat);
          spike.position.set(hx, hy, hz);
          spike.rotation.set(rx, ry, rz);
          spike.castShadow = true;
          hero.add(spike);
        }

        // Steel katana across back + crimson aura halo
        const blade = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(0.08, 2.9, 0.04)), metalMat);
        blade.position.set(0.68, 0.32, -0.46);
        blade.rotation.z = -0.56;
        blade.castShadow = true;
        hero.add(blade);

        const halo = new THREE.Mesh(this.trackGeo(new THREE.TorusGeometry(1.56, 0.036, 16, 64)), crimsonGlowMat);
        halo.position.set(0, 0.35, -0.52);
        hero.add(halo);
      } else if (objShape === "sleek_phone" || /\b(phone|iphone|smartphone|mobile)\b/.test(promptLow)) {
        const frame = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(1.42, 2.86, 0.18)), metalMat);
        frame.castShadow = true;
        hero.add(frame);
        const screen = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(1.3, 2.7, 0.195)), darkGlassMat);
        hero.add(screen);
        const uiBar = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(0.75, 0.14, 0.205)), accentMat);
        uiBar.position.y = 0.72;
        hero.add(uiBar);
        for (const [cx, cy] of [
          [-0.3, 0.85],
          [-0.3, 0.45],
          [0.08, 0.65],
        ]) {
          const lens = new THREE.Mesh(this.trackGeo(new THREE.CylinderGeometry(0.15, 0.15, 0.1, 20)), metalMat);
          lens.rotation.x = Math.PI / 2;
          lens.position.set(cx, cy, -0.11);
          hero.add(lens);
        }
      } else if (objShape === "car_silhouette" || /\b(car|sedan|coupe|suv|vehicle|auto)\b/.test(promptLow)) {
        const chassis = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(3.4, 0.72, 1.55)), accentMat);
        chassis.position.y = -0.35;
        chassis.castShadow = true;
        hero.add(chassis);
        const cabin = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(1.85, 0.62, 1.32)), darkGlassMat);
        cabin.position.set(-0.15, 0.24, 0);
        cabin.castShadow = true;
        hero.add(cabin);
        for (const wx of [-1.08, 1.08]) {
          for (const wz of [-0.76, 0.76]) {
            const wheel = new THREE.Mesh(this.trackGeo(new THREE.CylinderGeometry(0.38, 0.38, 0.24, 24)), darkGlassMat);
            wheel.rotation.x = Math.PI / 2;
            wheel.position.set(wx, -0.72, wz);
            wheel.castShadow = true;
            hero.add(wheel);
            const hub = new THREE.Mesh(this.trackGeo(new THREE.CylinderGeometry(0.2, 0.2, 0.26, 16)), metalMat);
            hub.rotation.x = Math.PI / 2;
            hub.position.set(wx, -0.72, wz);
            hero.add(hub);
          }
        }
      } else if (promptLow.includes("gear") || promptLow.includes("mech") || promptLow.includes("sculta")) {
        // Meshing Sculta involute spur gear pair!
        const makeGear = (teeth: number, radOut: number, mat: THREE.Material) => {
          const g = new THREE.Group();
          const disc = new THREE.Mesh(this.trackGeo(new THREE.CylinderGeometry(radOut * 0.84, radOut * 0.84, 0.34, 32)), mat);
          disc.rotation.x = Math.PI / 2;
          disc.castShadow = true;
          g.add(disc);
          for (let i = 0; i < teeth; i++) {
            const a = (i / teeth) * Math.PI * 2;
            const tooth = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(0.22, 0.36, 0.34)), mat);
            tooth.position.set(Math.cos(a) * radOut * 0.92, Math.sin(a) * radOut * 0.92, 0);
            tooth.rotation.z = a + Math.PI / 2;
            tooth.castShadow = true;
            g.add(tooth);
          }
          return g;
        };
        const g1 = makeGear(14, 1.25, metalMat);
        g1.position.set(-0.78, 0, 0);
        g1.name = "gearA";
        const g2 = makeGear(10, 0.92, accentMat);
        g2.position.set(1.22, 0.28, 0);
        g2.name = "gearB";
        hero.add(g1, g2);
      } else if (promptLow.includes("coffee") || promptLow.includes("mug") || promptLow.includes("cafe")) {
        // Ceramic Sculta Mug + Arc Handle + Steam Ring
        const cup = new THREE.Mesh(
          this.trackGeo(new THREE.CylinderGeometry(0.88, 0.72, 1.55, 32)),
          this.trackMat(new THREE.MeshStandardMaterial({ color: "#d4734d", roughness: 0.42, metalness: 0.1 })),
        );
        cup.castShadow = true;
        hero.add(cup);
        const coffeeTop = new THREE.Mesh(
          this.trackGeo(new THREE.CylinderGeometry(0.76, 0.76, 0.08, 32)),
          this.trackMat(new THREE.MeshStandardMaterial({ color: "#3d2214", roughness: 0.15, metalness: 0.1 })),
        );
        coffeeTop.position.y = 0.75;
        hero.add(coffeeTop);
        const handle = new THREE.Mesh(
          this.trackGeo(new THREE.TorusGeometry(0.46, 0.11, 14, 28, Math.PI)),
          this.trackMat(new THREE.MeshStandardMaterial({ color: "#d4734d", roughness: 0.42 })),
        );
        handle.rotation.z = -Math.PI / 2;
        handle.position.set(0.82, 0.02, 0);
        hero.add(handle);
      } else if (/\b(headphone|headphones|earbud|audio|podcast)\b/.test(promptLow)) {
        const band = new THREE.Mesh(this.trackGeo(new THREE.TorusGeometry(1.02, 0.09, 18, 48, Math.PI)), metalMat);
        band.position.y = 0.2;
        hero.add(band);
        for (const ex of [-1.02, 1.02]) {
          const cup = new THREE.Mesh(this.trackGeo(new THREE.CylinderGeometry(0.42, 0.42, 0.32, 32)), accentMat);
          cup.rotation.z = Math.PI / 2;
          cup.position.set(ex, 0.05, 0);
          cup.castShadow = true;
          hero.add(cup);
        }
      } else if (/\b(rocket|spaceship|spacecraft|drone|jet|ufo)\b/.test(promptLow)) {
        const hull = new THREE.Mesh(this.trackGeo(new THREE.ConeGeometry(0.62, 2.5, 32)), metalMat);
        hull.rotation.z = -0.22;
        hull.castShadow = true;
        hero.add(hull);
        const wingRing = new THREE.Mesh(this.trackGeo(new THREE.TorusGeometry(1.15, 0.07, 16, 48)), accentMat);
        wingRing.rotation.x = Math.PI / 2;
        wingRing.position.y = -0.35;
        hero.add(wingRing);
      } else {
        // Sculpted Architectural Crystal + Orbital Rings + Metallic Spheres
        const core = new THREE.Mesh(this.trackGeo(new THREE.OctahedronGeometry(1.12, 0)), accentMat);
        core.castShadow = true;
        hero.add(core);
        const orbit = new THREE.Mesh(this.trackGeo(new THREE.TorusGeometry(1.62, 0.06, 16, 48)), metalMat);
        orbit.rotation.x = Math.PI / 3;
        hero.add(orbit);
        const sat = new THREE.Mesh(this.trackGeo(new THREE.SphereGeometry(0.28, 24, 24)), metalMat);
        sat.position.set(1.62, 0.45, 0);
        sat.castShadow = true;
        hero.add(sat);
      }
      this.propGroup.add(hero);
      return;
    }

    if (preset === "science_cleanroom") {
      // === ASML CLEANROOM LAB 3D INKED WORLD ===
      const floorTex = this.trackTex(paintLabPanels(4, 4, 91));
      const floor = new THREE.Mesh(this.trackGeo(new THREE.PlaneGeometry(40, 32)), this.toonMat("#ffffff", floorTex));
      floor.rotation.x = -Math.PI / 2;
      floor.receiveShadow = true;
      this.worldGroup.add(floor);

      const wallTex = this.trackTex(paintLabPanels(5, 2, 92));
      const backWall = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(36, 12, 0.6)), this.toonMat("#ffffff", wallTex));
      backWall.position.set(0, 6, -7.5);
      backWall.receiveShadow = true;
      this.worldGroup.add(backWall);

      // Wall Diagnostic Monitors (Unlit so text stays razor readable!)
      for (let i = -1; i <= 1; i++) {
        const monTex = this.trackTex(paintLabMonitor(`LAB-0${i + 2}`, accent));
        const frame = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(4.2, 2.5, 0.25)), this.toonMat("#394454"));
        frame.position.set(i * 5.6, 5.2, -7.05);
        this.worldGroup.add(frame);
        const screen = new THREE.Mesh(
          this.trackGeo(new THREE.PlaneGeometry(3.8, 2.15)),
          this.trackMat(new THREE.MeshBasicMaterial({ map: monTex })),
        );
        screen.position.set(i * 5.6, 5.2, -6.9);
        screen.layers.set(NOINK_LAYER);
        this.worldGroup.add(screen);
      }

      // Equipment Server Racks
      for (const sx of [-7.5, -4.8, 4.8, 7.5]) {
        const rack = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(1.6, 3.6, 1.3)), this.toonMat("#5e6d80"));
        rack.position.set(sx, 1.8, -5.0);
        rack.castShadow = true;
        rack.receiveShadow = true;
        this.worldGroup.add(rack);
        const strip = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(1.1, 0.28, 0.12)), this.toonMat(accent));
        strip.position.set(sx, 2.9, -4.3);
        this.worldGroup.add(strip);
      }

      // Centerpiece Chamber & Animated Glowing Core (like molten tin droplet / atomic chamber!)
      const ped = new THREE.Mesh(this.trackGeo(new THREE.CylinderGeometry(1.5, 1.75, 0.9, 16)), this.toonMat("#495566"));
      ped.position.set(2.4, 0.45, -1.6);
      ped.castShadow = true;
      this.propGroup.add(ped);

      const coreGroup = new THREE.Group();
      coreGroup.position.set(2.4, 2.1, -1.6);
      const orb = new THREE.Mesh(
        this.trackGeo(new THREE.SphereGeometry(0.58, 20, 20)),
        this.toonMat("#f2b646"),
      );
      const ring = new THREE.Mesh(this.trackGeo(new THREE.TorusGeometry(0.95, 0.08, 12, 32)), this.toonMat("#5aaec4"));
      ring.rotation.x = Math.PI / 2.4;
      coreGroup.add(orb, ring);
      this.heroMeshGroup = coreGroup;
      this.propGroup.add(coreGroup);
      return;
    }

    if (preset === "urban_rooftop") {
      // === ANIME / COMIC INKED ROOFTOP SKYLINE WORLD ===
      const deckTex = this.trackTex(paintStone(4, 4, 71));
      const roofDeck = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(18, 2.0, 14)), this.toonMat("#9ea4b2", deckTex));
      roofDeck.position.set(0, -1.0, 0);
      roofDeck.receiveShadow = true;
      this.worldGroup.add(roofDeck);

      // Parapet wall
      const parapet = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(18, 0.9, 0.5)), this.toonMat("#767e90"));
      parapet.position.set(0, 0.45, -6.75);
      parapet.castShadow = true;
      this.worldGroup.add(parapet);

      // Water tower prop
      const wt = new THREE.Mesh(this.trackGeo(new THREE.CylinderGeometry(1.4, 1.4, 2.6, 12)), this.toonMat("#7d6254"));
      wt.position.set(-5.8, 3.2, -4.5);
      wt.castShadow = true;
      this.worldGroup.add(wt);
      const wtRoof = new THREE.Mesh(this.trackGeo(new THREE.ConeGeometry(1.6, 1.1, 12)), this.toonMat("#4e4652"));
      wtRoof.position.set(-5.8, 5.05, -4.5);
      this.worldGroup.add(wtRoof);

      // Stylized inked city skyline towers behind
      const towerSpecs: [number, number, number, number, string][] = [
        [-22, -26, 6.5, 22, "#353e58"],
        [-13, -32, 7.5, 29, "#2d354d"],
        [-3, -38, 8.2, 36, "#3a4562"],
        [8, -30, 7.0, 26, "#313a52"],
        [18, -26, 6.8, 21, "#3b4560"],
      ];
      for (const [tx, tz, tw, th, col] of towerSpecs) {
        const b = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(tw, th, tw)), this.toonMat(col));
        b.position.set(tx, th / 2 - 12, tz);
        this.worldGroup.add(b);
      }
      this.addClouds();
      return;
    }

    if (preset === "historical_bridge") {
      // === ICONIC `cartoon-short-kit` BRIDGE + RIVER + HILLS + VILLAGE ===
      const grassTex = this.trackTex(paintGrass(8, 8, 31));
      const plankTex = this.trackTex(paintPlanks(4, 2, 12, false));
      const stoneTex = this.trackTex(paintStone(2, 2, 24));
      const rottenTex = this.trackTex(paintPlanks(1, 2, 19, true));

      // Flowing river plane
      const water = new THREE.Mesh(this.trackGeo(new THREE.PlaneGeometry(42, 120)), this.waterMat);
      water.rotation.x = -Math.PI / 2;
      water.position.set(0, -4.2, -8);
      this.worldGroup.add(water);

      // Left & right grassy riverbanks
      for (const side of [-1, 1]) {
        const bank = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(46, 5.4, 96)), this.toonMat("#ffffff", grassTex));
        bank.position.set(side * 34, -2.7, -8);
        bank.receiveShadow = true;
        this.worldGroup.add(bank);
      }

      // Rolling green hills in the distance (signature silhouette!)
      for (const [hx, hy, hz, rx, ry, rz] of [
        [-28, -2, -52, 28, 16, 18],
        [24, -2, -58, 34, 19, 20],
        [0, -4, -76, 48, 24, 22],
      ]) {
        const hill = new THREE.Mesh(this.trackGeo(new THREE.SphereGeometry(1, 20, 14)), this.toonMat("#6da64a"));
        hill.scale.set(rx, ry, rz);
        hill.position.set(hx, hy, hz);
        this.worldGroup.add(hill);
      }

      // Wooden bridge deck spanning X = -14..14 at Y = 0
      const deck = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(28, 0.55, 5.4)), this.toonMat("#ffffff", plankTex));
      deck.position.set(0, -0.28, 0);
      deck.receiveShadow = true;
      deck.castShadow = true;
      this.worldGroup.add(deck);

      // Bridge railings + posts
      for (const rz of [-2.55, 2.55]) {
        const rail = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(28, 0.22, 0.22)), this.toonMat("#8d5d36"));
        rail.position.set(0, 1.15, rz);
        rail.castShadow = true;
        this.worldGroup.add(rail);
        for (let px = -12; px <= 12; px += 3) {
          const post = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(0.26, 1.35, 0.26)), this.toonMat("#7a4e2c"));
          post.position.set(px, 0.62, rz);
          post.castShadow = true;
          this.worldGroup.add(post);
        }
      }

      // Stone bridge towers / abutments
      for (const sx of [-13.5, 13.5]) {
        const tower = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(2.6, 8.6, 6.2)), this.toonMat("#ffffff", stoneTex));
        tower.position.set(sx, 0.4, 0);
        tower.castShadow = true;
        tower.receiveShadow = true;
        this.worldGroup.add(tower);
      }

      // Weathered timber trestle supports beneath bridge
      for (let tx = -8; tx <= 8; tx += 4) {
        for (const tz of [-1.8, 1.8]) {
          const leg = new THREE.Mesh(this.trackGeo(new THREE.CylinderGeometry(0.28, 0.34, 4.6, 8)), this.toonMat("#ffffff", rottenTex));
          leg.position.set(tx, -2.5, tz);
          this.worldGroup.add(leg);
        }
      }

      // Hilltop classical temple + village houses + cypress trees
      this.addHouse(this.worldGroup, -19, 0, -10, 6.8, 4.6, 5.4, "#eadfcd", 0.3, 101);
      this.addHouse(this.worldGroup, 19, 0, -14, 7.2, 5.0, 5.6, "#e6c9a8", -0.35, 102);
      this.addTree(this.worldGroup, -16, 0, -5, 1.15, true);
      this.addTree(this.worldGroup, 16, 0, -8, 1.25, true);
      this.addTree(this.worldGroup, -24, 0, -18, 1.4, false);
      this.addTree(this.worldGroup, 24, 0, -20, 1.3, false);
      this.addClouds();
      return;
    }

    // === DEFAULT: COZY SUNLIT TOWN CAFE & PLAZA (`cozy_town_cafe`) ===
    const grassTex = this.trackTex(paintGrass(8, 8, 37));
    const plankTex = this.trackTex(paintPlanks(3, 3, 15, false));
    const stoneTex = this.trackTex(paintStone(3, 3, 25));
    const awningTex = this.trackTex(paintAwning(accent === "#10b981" ? "#c8523d" : accent, "#f8efe0"));

    // Sunlit green meadow base
    const ground = new THREE.Mesh(this.trackGeo(new THREE.PlaneGeometry(180, 180)), this.toonMat("#ffffff", grassTex));
    ground.rotation.x = -Math.PI / 2;
    ground.position.y = -0.18;
    ground.receiveShadow = true;
    this.worldGroup.add(ground);

    // Flowing canal river on the right side
    const river = new THREE.Mesh(this.trackGeo(new THREE.PlaneGeometry(16, 130)), this.waterMat);
    river.rotation.x = -Math.PI / 2;
    river.position.set(17, -0.06, -12);
    this.worldGroup.add(river);

    // Warm ochre wooden cafe terrace plaza where characters stand & act (Y = 0)
    const terrace = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(14, 0.36, 11)), this.toonMat("#ffffff", plankTex));
    terrace.position.set(0, -0.18, 0.5);
    terrace.receiveShadow = true;
    this.worldGroup.add(terrace);

    // Stone cobblestone street border
    const curb = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(15.2, 0.24, 12.2)), this.toonMat("#ffffff", stoneTex));
    curb.position.set(0, -0.24, 0.5);
    curb.receiveShadow = true;
    this.worldGroup.add(curb);

    // Hero Cafe Building right behind terrace with striped awning + unlit painted shop sign!
    const cafeW = 8.4;
    const cafeH = 5.2;
    const cafeD = 5.6;
    const cafeWall = new THREE.Mesh(
      this.trackGeo(new THREE.BoxGeometry(cafeW, cafeH, cafeD)),
      this.toonMat("#ffffff", this.trackTex(paintPlaster("#f0e3ce", 2, 1, 44))),
    );
    cafeWall.position.set(0, cafeH / 2, -6.2);
    cafeWall.castShadow = true;
    cafeWall.receiveShadow = true;
    this.worldGroup.add(cafeWall);

    const cafeRoof = new THREE.Mesh(
      this.trackGeo(new THREE.ConeGeometry(6.4, 2.8, 4)),
      this.toonMat("#ffffff", this.trackTex(paintRoof(2, 2, 55))),
    );
    cafeRoof.position.set(0, cafeH + 1.4, -6.2);
    cafeRoof.rotation.y = Math.PI / 4;
    cafeRoof.castShadow = true;
    this.worldGroup.add(cafeRoof);

    // Striped Cafe Awning
    const awning = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(7.6, 0.22, 2.3)), this.toonMat("#ffffff", awningTex));
    awning.position.set(0, 3.15, -2.55);
    awning.rotation.x = 0.28;
    awning.castShadow = true;
    this.worldGroup.add(awning);

    // Unlit readable Cafe Sign (exact `claude-animated-shorts` unlit sign rule!)
    const signTex = this.trackTex(paintShopSign(program.title || "WHISKER'S CAFE", accent));
    const signBoard = new THREE.Mesh(
      this.trackGeo(new THREE.PlaneGeometry(4.6, 1.35)),
      this.trackMat(new THREE.MeshBasicMaterial({ map: signTex })),
    );
    signBoard.position.set(0, 4.35, -3.32);
    signBoard.layers.set(NOINK_LAYER);
    this.worldGroup.add(signBoard);

    // Cozy Cafe Outdoor Counter + Espresso Machine + Bistro Tables
    const counter = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(3.2, 1.15, 0.95)), this.toonMat("#9c6b43"));
    counter.position.set(-2.3, 0.58, -1.65);
    counter.castShadow = true;
    counter.receiveShadow = true;
    this.propGroup.add(counter);

    const machine = new THREE.Mesh(this.trackGeo(new THREE.BoxGeometry(0.82, 0.65, 0.62)), this.toonMat("#b6bfc9"));
    machine.position.set(-2.9, 1.48, -1.65);
    machine.castShadow = true;
    this.propGroup.add(machine);

    for (const [tx, tz] of [
      [2.6, -1.4],
      [3.3, 1.2],
    ]) {
      const top = new THREE.Mesh(this.trackGeo(new THREE.CylinderGeometry(0.75, 0.75, 0.12, 18)), this.toonMat("#f3e7d2"));
      top.position.set(tx, 1.05, tz);
      top.castShadow = true;
      const leg = new THREE.Mesh(this.trackGeo(new THREE.CylinderGeometry(0.08, 0.12, 1.05, 8)), this.toonMat("#3a3238"));
      leg.position.set(tx, 0.52, tz);
      this.propGroup.add(top, leg);
    }

    // Neighboring European village houses + rolling inked hills + trees + clouds!
    this.addHouse(this.worldGroup, -12.5, 0, -9.5, 6.4, 5.6, 5.2, "#e5c5a3", 0.25, 201);
    this.addHouse(this.worldGroup, 11.5, 0, -11.5, 6.8, 6.2, 5.4, "#dce2d4", -0.22, 202);
    this.addHouse(this.worldGroup, -17, 0, -21, 7.6, 6.8, 6.0, "#e9d8c0", 0.15, 203);

    for (const [hx, hy, hz, rx, ry, rz] of [
      [-26, -2, -46, 26, 15, 16],
      [22, -2, -50, 30, 17, 18],
      [0, -4, -68, 44, 22, 20],
    ]) {
      const hill = new THREE.Mesh(this.trackGeo(new THREE.SphereGeometry(1, 20, 14)), this.toonMat("#6ea74b"));
      hill.scale.set(rx, ry, rz);
      hill.position.set(hx, hy, hz);
      this.worldGroup.add(hill);
    }

    this.addTree(this.worldGroup, -8.5, 0, -3.5, 1.1, false);
    this.addTree(this.worldGroup, 7.8, 0, -4.2, 1.2, true);
    this.addTree(this.worldGroup, 9.4, 0, -2.5, 0.95, false);
    this.addTree(this.worldGroup, -14, 0, -16, 1.35, true);
    this.addClouds();
  }

  private ensureCardSlot(idx: number): CardSlot {
    while (this.cardSlots.length <= idx) {
      const c = document.createElement("canvas");
      c.width = 600;
      c.height = 1000;
      const ctx = c.getContext("2d")!;
      const tex = new THREE.CanvasTexture(c);
      tex.colorSpace = THREE.SRGBColorSpace;
      tex.minFilter = THREE.LinearFilter;
      tex.magFilter = THREE.LinearFilter;
      const mat = new THREE.MeshBasicMaterial({
        map: tex,
        transparent: true,
        alphaTest: 0.08,
        side: THREE.DoubleSide,
      });
      const geo = new THREE.PlaneGeometry(1.5, 2.5);
      // Pivot at sole (y = 975 / 1000 from top -> +0.025 from bottom -> shift geometry up by +1.1875)
      geo.translate(0, 1.1875, 0);
      const mesh = new THREE.Mesh(geo, mat);
      mesh.layers.set(NOINK_LAYER);
      mesh.renderOrder = 2;

      const shMat = new THREE.MeshBasicMaterial({
        map: this.contactShadowTex,
        transparent: true,
        blending: THREE.MultiplyBlending,
        premultipliedAlpha: true,
        depthWrite: false,
      });
      const sh = new THREE.Mesh(new THREE.PlaneGeometry(1.45, 1.45), shMat);
      sh.rotation.x = -Math.PI / 2;
      sh.position.y = 0.02;
      sh.layers.set(NOINK_LAYER);

      this.actorGroup.add(mesh, sh);
      this.cardSlots.push({ mesh, shadow: sh, canvas: c, ctx, tex, lastKey: "" });
    }
    return this.cardSlots[idx];
  }

  private applyMood(mood: LightMoodConfig) {
    this.skyMat.uniforms.uTop.value.set(mood.skyTop);
    this.skyMat.uniforms.uHor.value.set(mood.skyHor);
    this.skyMat.uniforms.uShowSun.value = mood.showSunDisc ? 1.0 : 0.0;

    const azR = rad(mood.az);
    const elR = rad(mood.el);
    const sd = new THREE.Vector3(
      Math.cos(elR) * Math.sin(azR),
      Math.sin(elR),
      Math.cos(elR) * Math.cos(azR),
    );
    this.skyMat.uniforms.uSunDir.value.copy(sd);
    this.sunLight.position.copy(sd).multiplyScalar(38);
    this.sunLight.color.set(mood.sunHex);
    this.sunLight.intensity = mood.sunIntensity;

    this.hemiLight.color.set(mood.hemiSky);
    this.hemiLight.groundColor.set(mood.hemiGround);
    this.hemiLight.intensity = mood.hemiIntensity;

    if (this.activeWorldPreset === "sculta_3d_studio") {
      this.scene.environment = this.studioEnvRT.texture;
      this.fillLight.intensity = 3.2;
      this.rimLight.intensity = 2.6;
      this.postMat.uniforms.uInkOn.value = 0.0; // Pure PBR studio lighting (no cartoon ink lines)
    } else {
      this.scene.environment = null;
      this.fillLight.intensity = 0.0;
      this.rimLight.intensity = 0.0;
      this.postMat.uniforms.uInkOn.value = 1.0; // Authentic Claude Animated Shorts black ink pass!
    }

    this.scene.fog = new THREE.Fog(mood.fog, mood.fogNear, mood.fogFar);
    this.waterMat.uniforms.uDeep.value.set(mood.waterDeep);
    this.waterMat.uniforms.uShallow.value.set(mood.waterShallow);
    this.waterMat.uniforms.uGlint.value.set(mood.glintHex);
    this.postMat.uniforms.uFogCol.value.set(mood.fog);
    this.postMat.uniforms.uSat.value = mood.sat;
    this.postMat.uniforms.uVig.value = mood.vig;
  }

  /**
   * Renders one studio-grade 3D inked frame at `elapsedSec` for the given `SceneProgramV2`.
   */
  public renderFrame(
    program: SceneProgramV2,
    elapsedSec: number,
    opts?: { revealStage?: number; activeSceneOverride?: number | null },
  ) {
    if (this.disposed) return;
    this.buildWorld(program);

    const reveal = opts?.revealStage ?? 1;
    const scenes = program.scenes && program.scenes.length > 0 ? program.scenes : [];
    const totalDur = Math.max(
      1,
      scenes.reduce((a, s) => a + Math.max(2.0, s.durationSecs || 3.4), 0),
    );
    const loopT = program.outputKind === "image" ? 1.4 : elapsedSec % totalDur;

    let sceneIdx = 0;
    let localT = loopT;
    let sceneDur = 3.4;
    if (typeof opts?.activeSceneOverride === "number" && scenes[opts.activeSceneOverride]) {
      sceneIdx = opts.activeSceneOverride;
      sceneDur = Math.max(2.0, scenes[sceneIdx].durationSecs || 3.4);
      localT = elapsedSec % sceneDur;
    } else if (scenes.length > 0) {
      let acc = 0;
      for (let i = 0; i < scenes.length; i++) {
        const d = Math.max(2.0, scenes[i].durationSecs || 3.4);
        if (loopT < acc + d || i === scenes.length - 1) {
          sceneIdx = i;
          sceneDur = d;
          localT = Math.max(0, loopT - acc);
          break;
        }
        acc += d;
      }
    }

    const scene = scenes[sceneIdx] || ({} as GenerativeScene);
    const scenePct = Math.max(0, Math.min(1, localT / Math.max(0.5, sceneDur)));
    const glide = smoothstep(scenePct);
    const mood = inferLightMood(scene, this.activeWorldPreset, sceneIdx);
    this.applyMood(mood);

    // Progressive Live-Draw Visibility (Agents build world -> props -> actors live on canvas!)
    this.worldGroup.visible = reveal >= 0.14;
    this.propGroup.visible = reveal >= 0.34;
    this.actorGroup.visible = reveal >= 0.5;
    this.cloudGroup.visible = reveal >= 0.2;

    // Animate water & clouds
    this.waterMat.uniforms.uTime.value = elapsedSec;
    this.cloudGroup.children.forEach((ch, idx) => {
      ch.position.x += Math.sin(elapsedSec * 0.2 + idx) * 0.002;
      ch.lookAt(this.camera.position);
    });

    // Animate 3D studio / cleanroom hero centerpiece
    if (this.heroMeshGroup) {
      if (this.activeWorldPreset === "sculta_3d_studio") {
        this.heroMeshGroup.rotation.y = elapsedSec * 0.72;
        this.heroMeshGroup.position.y = 1.78 + Math.sin(elapsedSec * 2.1) * 0.1;
        const gA = this.heroMeshGroup.getObjectByName("gearA");
        const gB = this.heroMeshGroup.getObjectByName("gearB");
        if (gA) gA.rotation.z = elapsedSec * 1.4;
        if (gB) gB.rotation.z = -elapsedSec * 1.96;
      } else {
        this.heroMeshGroup.rotation.y = elapsedSec * 1.1;
        this.heroMeshGroup.position.y = 2.1 + Math.sin(elapsedSec * 2.6) * 0.14;
      }
    }

    // === Gliding Catmull-Rom / Smootherstep Camera Choreography (Zero Frozen Holds!) ===
    let camPos: [number, number, number];
    let camLook: [number, number, number];
    let fov = 38;
    let rollDeg = 0;
    let dofFocus = 8.0;
    let dofCInf = 6.5;

    if (this.activeWorldPreset === "sculta_3d_studio") {
      const ang = elapsedSec * 0.32 + sceneIdx * 0.9;
      const dist = lerp(6.8, 5.4, glide);
      camPos = [Math.sin(ang) * dist, lerp(3.1, 2.4, glide), Math.cos(ang) * dist];
      camLook = [0, 1.55, 0];
      fov = lerp(38, 34, glide);
      dofFocus = Math.hypot(camPos[0], camPos[1] - 1.55, camPos[2]);
      dofCInf = 4.2;
    } else if (sceneIdx % 3 === 0) {
      // Shot 1: Hero Establishing -> Smooth Pull-Back framing character, cafe/bridge & inked skyline!
      camPos = lerp3([0.35, 2.15, 6.3], [4.2, 3.3, 10.2], glide);
      camLook = lerp3([0.0, 2.05, -1.2], [0.15, 2.1, -1.8], glide);
      fov = lerp(38, 44, glide);
      dofFocus = Math.hypot(camPos[0], camPos[1] - 1.75, camPos[2]);
      dofCInf = lerp(8.5, 2.5, glide);
    } else if (sceneIdx % 3 === 1) {
      // Shot 2: Intimate Medium Glide with Creamy Background Bokeh DOF (characters stay razor-sharp in Pass 4!)
      camPos = lerp3([-3.0, 2.1, 6.0], [-2.0, 2.05, 5.0], glide);
      camLook = lerp3([0.2, 1.75, -0.5], [0.05, 1.8, -0.2], glide);
      fov = lerp(38, 35, glide);
      rollDeg = lerp(-1.2, 1.0, glide);
      dofFocus = Math.hypot(camPos[0] - 0.1, camPos[1] - 1.7, camPos[2]);
      dofCInf = 8.5;
    } else {
      // Shot 3: Dramatic Golden-Hour / Low-Angle Push-In with subtle roll
      camPos = lerp3([3.4, 1.95, 6.8], [2.0, 2.0, 5.1], glide);
      camLook = lerp3([0.0, 1.85, -0.6], [0.0, 1.8, -0.2], glide);
      fov = lerp(40, 35, glide);
      rollDeg = lerp(0, -2.8, glide);
      dofFocus = Math.hypot(camPos[0], camPos[1] - 1.8, camPos[2]);
      dofCInf = 7.2;
    }

    // Subtle transition flash at start of cut (0.14s)
    const flash = sceneIdx > 0 && localT < 0.14 ? (1 - localT / 0.14) * 0.35 : 0;

    this.camera.fov = fov;
    this.camera.position.set(camPos[0], camPos[1], camPos[2]);
    this.camera.lookAt(camLook[0], camLook[1], camLook[2]);
    if (Math.abs(rollDeg) > 0.01) {
      this.camera.rotateZ(rad(rollDeg));
    }
    this.camera.updateProjectionMatrix();

    this.postMat.uniforms.uFocus.value = dofFocus;
    this.postMat.uniforms.uCInf.value = dofCInf;
    this.postMat.uniforms.uFlash.value = flash;

    // === Update 2D `toon.ts` Character Billboard Cards on NOINK Layer ===
    const actors: CartoonActorSpec[] =
      this.activeWorldPreset === "sculta_3d_studio"
        ? []
        : scene.actors && scene.actors.length > 0
          ? scene.actors
          : [
              {
                id: "hero_auto",
                name: "Hero",
                species:
                  this.activeWorldPreset === "cozy_town_cafe"
                    ? "cat"
                    : this.activeWorldPreset === "historical_bridge"
                      ? "human"
                      : "human",
                primaryHex: program.palette?.primaryHex || "#e69454",
                accentHex: "#f4ead8",
                x: 0.5,
                y: 0.65,
                scale: 1,
                pose: sceneIdx === 1 ? "walk" : "wave",
                expression: sceneIdx === 2 ? "excited" : "smile",
                speechBubble: "",
              },
            ];

    const frameNum = Math.floor(elapsedSec * 30);
    for (let i = 0; i < this.cardSlots.length; i++) {
      const active = i < actors.length;
      this.cardSlots[i].mesh.visible = active;
      this.cardSlots[i].shadow.visible = active;
    }

    actors.forEach((act, idx) => {
      const slot = this.ensureCardSlot(idx);
      slot.mesh.visible = true;
      slot.shadow.visible = true;

      const role = inferActorRole(act, this.activeWorldPreset, `${program.title} ${program.prompt}`);
      const isWalking = act.pose === "walk";
      const isJumping = act.pose === "jump";
      const stepQ = isWalking ? Math.round(((elapsedSec * 1.35) % 1) * 12) / 12 : 0;
      const waveQ = Math.round(((elapsedSec * 1.1) % 1) * 10) / 10;
      const talkQ = program.outputKind !== "image" ? Math.round(((elapsedSec * 2.2) % 1) * 8) / 8 : 0;
      const blink = blinkAtFrame(frameNum, 3 + idx * 7);
      const headTilt = Math.round(Math.sin(elapsedSec * 2.1 + idx) * 3.5);
      const bob = isJumping ? Math.abs(Math.sin(elapsedSec * 5.0)) * 0.14 : Math.sin(elapsedSec * 3.0) * 0.014;

      const leftArm: ToonCharacterOptions["leftArm"] =
        role === "legion" || role === "old_legion"
          ? "shield"
          : role === "cat" || role === "barista"
            ? "cup"
            : act.pose === "present"
              ? "hip"
              : "hang";
      const rightArm: ToonCharacterOptions["rightArm"] =
        role === "legion" || role === "old_legion"
          ? "spear"
          : act.pose === "wave" || act.pose === "excited"
            ? "wave"
            : act.pose === "present"
              ? "point"
              : "wave";

      const drawKey = `${role}|${act.primaryHex}|${act.expression}|${blink}|${stepQ}|${waveQ}|${talkQ}|${headTilt}|${leftArm}|${rightArm}`;
      if (slot.lastKey !== drawKey) {
        slot.lastKey = drawKey;
        slot.ctx.clearRect(0, 0, 600, 1000);
        const pen = new Pen(slot.ctx);
        drawToonCharacter(pen, {
          role,
          primaryHex: act.primaryHex,
          accentHex: act.accentHex,
          expr:
            program.outputKind !== "image" && act.expression === "happy" && Math.floor(elapsedSec * 2) % 2 === 0
              ? "talking"
              : act.expression || "smile",
          blink,
          look: Math.sin(elapsedSec * 0.8 + idx) * 0.35,
          facing: idx % 2 === 0 ? 0.25 : -0.3,
          seed: 3 + idx * 11,
          leftArm,
          rightArm,
          headTilt,
          bob: Math.round(bob * 100) / 100,
          step: stepQ,
          wavePhase: waveQ,
          talkPhase: talkQ,
        });
        slot.tex.needsUpdate = true;
      }

      // World placement + walk glide
      const spreadX = actors.length === 1 ? 0 : (idx - (actors.length - 1) / 2) * 2.1;
      const walkSlide = isWalking ? Math.sin(elapsedSec * 0.8 + idx) * 0.85 : 0;
      const wx = spreadX + walkSlide + ((act.x ?? 0.5) - 0.5) * 2.8;
      const wz = idx === 0 ? 0.35 : -0.65 - idx * 0.35;
      const scale = Math.max(0.75, Math.min(1.35, act.scale || 1.0));

      slot.mesh.position.set(wx, isJumping ? Math.abs(Math.sin(elapsedSec * 5.0)) * 0.38 : 0, wz);
      slot.mesh.scale.set(scale, scale, scale);
      // Y-axis cylindrical billboard facing camera (never tilts awkwardly upward!)
      slot.mesh.lookAt(this.camera.position.x, slot.mesh.position.y, this.camera.position.z);
      (slot.mesh.material as THREE.MeshBasicMaterial).color.set(mood.cardTint);

      slot.shadow.position.set(wx, 0.02, wz);
      slot.shadow.scale.set(scale, scale, 1);
    });

    // === PASS 1: World Color RenderTarget (Layer 0 ONLY -> sky + buildings + hills + water!) ===
    this.scene.overrideMaterial = null;
    this.camera.layers.set(0);
    this.renderer.autoClear = true;
    this.renderer.setRenderTarget(this.colorRT);
    this.renderer.clear();
    this.renderer.render(this.scene, this.camera);

    // === PASS 2: World Normal + Linear Depth RenderTarget (Layer 0 ONLY, sky & clouds hidden so depth=far!) ===
    this.skyMesh.visible = false;
    const prevCloudsVis = this.cloudGroup.visible;
    this.cloudGroup.visible = false;
    this.scene.overrideMaterial = this.ndMat;
    this.renderer.setRenderTarget(this.ndRT);
    this.renderer.setClearColor(0x8080ff, 1);
    this.renderer.clear();
    this.renderer.render(this.scene, this.camera);
    this.scene.overrideMaterial = null;
    this.skyMesh.visible = true;
    this.cloudGroup.visible = prevCloudsVis;

    // === PASS 3: Ink Outline + Creamy Bokeh Depth-of-Field + Grade on World Background ===
    this.renderer.setRenderTarget(null);
    this.renderer.render(this.postScene, this.postCam);

    // === PASS 4: Composite `NOINK_LAYER` (Razor-Sharp `toon.ts` Bean-Head Characters + Unlit Signs + Clouds!) ===
    this.camera.layers.set(NOINK_LAYER);
    this.renderer.autoClear = false;
    this.renderer.clearDepth();
    this.renderer.render(this.scene, this.camera);
    this.renderer.autoClear = true;
    this.camera.layers.enable(0);
    this.camera.layers.enable(NOINK_LAYER);
  }

  public dispose() {
    if (this.disposed) return;
    this.disposed = true;
    this.clearWorld();
    for (const s of this.cardSlots) {
      s.tex.dispose();
      s.mesh.geometry.dispose();
      (s.mesh.material as THREE.Material).dispose();
      s.shadow.geometry.dispose();
      (s.shadow.material as THREE.Material).dispose();
    }
    this.cardSlots = [];
    this.contactShadowTex.dispose();
    this.toonGrad.dispose();
    this.studioEnvRT.dispose();
    this.colorRT.dispose();
    this.ndRT.dispose();
    this.ndMat.dispose();
    this.postMat.dispose();
    this.skyMat.dispose();
    this.waterMat.dispose();
    this.renderer.dispose();
  }
}
