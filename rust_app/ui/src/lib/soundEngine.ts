/**
 * MarketDesk v2.7 Atelier — Original Sonic Identity Engine
 *
 * Generates refined, subtle, commercially original procedural acoustic cues
 * using Web Audio oscillators + warm low-pass resonators.
 * - Zero proprietary Apple audio assets.
 * - Strictly isolated from rendered/exported video/audio files.
 * - Enforces deduplication throttling, priority ordering, Quiet Mode, DND,
 *   and independent channel volume controls persisted in MarketDesk settings.
 */

export type AtelierSoundCue =
  | "startup"
  | "welcome"
  | "click"
  | "toggle_on"
  | "toggle_off"
  | "accepted"
  | "notification"
  | "message"
  | "listen_start"
  | "listen_stop"
  | "aria_complete"
  | "production_start"
  | "production_complete"
  | "render_complete"
  | "export_done"
  | "import_done"
  | "warning"
  | "error"
  | "success";

export interface SoundPreferences {
  masterVolume: number; // 0..1
  uiVolume: number; // 0..1
  notificationVolume: number; // 0..1
  voiceVolume: number; // 0..1
  previewVolume: number; // 0..1
  startupEnabled: boolean;
  interactionEnabled: boolean;
  notificationEnabled: boolean;
  voiceGreetingEnabled: boolean;
  quietMode: boolean;
  dndEnabled: boolean;
  audioDucking: boolean;
}

export const DEFAULT_SOUND_PREFS: SoundPreferences = {
  masterVolume: 0.65,
  uiVolume: 0.35,
  notificationVolume: 0.6,
  voiceVolume: 0.85,
  previewVolume: 0.75,
  startupEnabled: true,
  interactionEnabled: true,
  notificationEnabled: true,
  voiceGreetingEnabled: true,
  quietMode: false,
  dndEnabled: false,
  audioDucking: true,
};

type CueChannel = "startup" | "ui" | "notification" | "voice";

interface CueSpec {
  channel: CueChannel;
  priority: number;
  notes: { freq: number; delay: number; dur: number; gain: number; type?: OscillatorType }[];
  lowpassHz: number;
}

const CUE_LIBRARY: Record<AtelierSoundCue, CueSpec> = {
  startup: {
    channel: "startup",
    priority: 3,
    lowpassHz: 2400,
    notes: [
      { freq: 392.0, delay: 0.0, dur: 0.28, gain: 0.14, type: "sine" },
      { freq: 493.88, delay: 0.09, dur: 0.32, gain: 0.12, type: "triangle" },
      { freq: 587.33, delay: 0.18, dur: 0.42, gain: 0.13, type: "sine" },
    ],
  },
  welcome: {
    channel: "startup",
    priority: 3,
    lowpassHz: 2200,
    notes: [
      { freq: 440.0, delay: 0.0, dur: 0.22, gain: 0.12, type: "sine" },
      { freq: 659.25, delay: 0.11, dur: 0.36, gain: 0.11, type: "sine" },
    ],
  },
  click: {
    channel: "ui",
    priority: 1,
    lowpassHz: 1800,
    notes: [{ freq: 720, delay: 0.0, dur: 0.032, gain: 0.055, type: "triangle" }],
  },
  toggle_on: {
    channel: "ui",
    priority: 1,
    lowpassHz: 2100,
    notes: [
      { freq: 520, delay: 0.0, dur: 0.045, gain: 0.06, type: "sine" },
      { freq: 690, delay: 0.035, dur: 0.06, gain: 0.06, type: "sine" },
    ],
  },
  toggle_off: {
    channel: "ui",
    priority: 1,
    lowpassHz: 1700,
    notes: [
      { freq: 610, delay: 0.0, dur: 0.045, gain: 0.055, type: "sine" },
      { freq: 450, delay: 0.035, dur: 0.06, gain: 0.05, type: "sine" },
    ],
  },
  accepted: {
    channel: "ui",
    priority: 2,
    lowpassHz: 2200,
    notes: [
      { freq: 523.25, delay: 0.0, dur: 0.09, gain: 0.08, type: "sine" },
      { freq: 659.25, delay: 0.06, dur: 0.14, gain: 0.08, type: "sine" },
    ],
  },
  notification: {
    channel: "notification",
    priority: 3,
    lowpassHz: 2600,
    notes: [
      { freq: 587.33, delay: 0.0, dur: 0.14, gain: 0.12, type: "sine" },
      { freq: 880.0, delay: 0.09, dur: 0.22, gain: 0.1, type: "triangle" },
    ],
  },
  message: {
    channel: "notification",
    priority: 2,
    lowpassHz: 2200,
    notes: [{ freq: 660.0, delay: 0.0, dur: 0.11, gain: 0.09, type: "sine" }],
  },
  listen_start: {
    channel: "voice",
    priority: 3,
    lowpassHz: 2400,
    notes: [
      { freq: 493.88, delay: 0.0, dur: 0.07, gain: 0.09, type: "sine" },
      { freq: 739.99, delay: 0.055, dur: 0.11, gain: 0.09, type: "sine" },
    ],
  },
  listen_stop: {
    channel: "voice",
    priority: 3,
    lowpassHz: 1900,
    notes: [
      { freq: 659.25, delay: 0.0, dur: 0.06, gain: 0.08, type: "sine" },
      { freq: 440.0, delay: 0.05, dur: 0.1, gain: 0.075, type: "sine" },
    ],
  },
  aria_complete: {
    channel: "voice",
    priority: 2,
    lowpassHz: 2400,
    notes: [
      { freq: 587.33, delay: 0.0, dur: 0.1, gain: 0.085, type: "sine" },
      { freq: 783.99, delay: 0.075, dur: 0.18, gain: 0.08, type: "sine" },
    ],
  },
  production_start: {
    channel: "notification",
    priority: 3,
    lowpassHz: 2100,
    notes: [
      { freq: 329.63, delay: 0.0, dur: 0.14, gain: 0.11, type: "triangle" },
      { freq: 493.88, delay: 0.08, dur: 0.18, gain: 0.1, type: "sine" },
    ],
  },
  production_complete: {
    channel: "notification",
    priority: 4,
    lowpassHz: 2800,
    notes: [
      { freq: 523.25, delay: 0.0, dur: 0.14, gain: 0.12, type: "sine" },
      { freq: 659.25, delay: 0.08, dur: 0.16, gain: 0.11, type: "sine" },
      { freq: 783.99, delay: 0.16, dur: 0.28, gain: 0.12, type: "triangle" },
    ],
  },
  render_complete: {
    channel: "notification",
    priority: 4,
    lowpassHz: 2600,
    notes: [
      { freq: 440.0, delay: 0.0, dur: 0.13, gain: 0.11, type: "sine" },
      { freq: 554.37, delay: 0.09, dur: 0.16, gain: 0.11, type: "sine" },
      { freq: 659.25, delay: 0.18, dur: 0.28, gain: 0.11, type: "sine" },
    ],
  },
  export_done: {
    channel: "notification",
    priority: 3,
    lowpassHz: 2500,
    notes: [
      { freq: 523.25, delay: 0.0, dur: 0.11, gain: 0.1, type: "sine" },
      { freq: 783.99, delay: 0.08, dur: 0.2, gain: 0.1, type: "sine" },
    ],
  },
  import_done: {
    channel: "ui",
    priority: 2,
    lowpassHz: 2200,
    notes: [{ freq: 622.25, delay: 0.0, dur: 0.1, gain: 0.075, type: "sine" }],
  },
  warning: {
    channel: "notification",
    priority: 4,
    lowpassHz: 1800,
    notes: [
      { freq: 440.0, delay: 0.0, dur: 0.12, gain: 0.11, type: "triangle" },
      { freq: 415.3, delay: 0.12, dur: 0.16, gain: 0.1, type: "triangle" },
    ],
  },
  error: {
    channel: "notification",
    priority: 5,
    lowpassHz: 1500,
    notes: [
      { freq: 311.13, delay: 0.0, dur: 0.13, gain: 0.12, type: "triangle" },
      { freq: 246.94, delay: 0.11, dur: 0.2, gain: 0.11, type: "sine" },
    ],
  },
  success: {
    channel: "ui",
    priority: 2,
    lowpassHz: 2400,
    notes: [
      { freq: 523.25, delay: 0.0, dur: 0.1, gain: 0.09, type: "sine" },
      { freq: 659.25, delay: 0.07, dur: 0.15, gain: 0.09, type: "sine" },
    ],
  },
};

class AtelierSoundEngine {
  private ctx: AudioContext | null = null;
  private prefs: SoundPreferences = { ...DEFAULT_SOUND_PREFS };
  private lastPlayedMs = new Map<AtelierSoundCue, number>();
  private lastAnyPlayedMs = 0;
  private lastPriority = 0;

  constructor() {
    this.hydrateFromLocal();
  }

  private hydrateFromLocal() {
    try {
      const raw = localStorage.getItem("md_atelier_sound_prefs");
      if (raw) {
        const parsed = JSON.parse(raw);
        this.prefs = { ...DEFAULT_SOUND_PREFS, ...parsed };
      }
    } catch {
      // ignore
    }
  }

  public syncFromSettings(settings: Record<string, unknown> | null | undefined) {
    if (!settings) return;
    const sp = settings.atelier_sound_prefs as Partial<SoundPreferences> | undefined;
    if (sp && typeof sp === "object") {
      this.prefs = { ...DEFAULT_SOUND_PREFS, ...sp };
    }
    if (typeof settings.quiet_mode === "boolean") this.prefs.quietMode = settings.quiet_mode;
    if (typeof settings.dnd_enabled === "boolean") this.prefs.dndEnabled = settings.dnd_enabled;
    try {
      localStorage.setItem("md_atelier_sound_prefs", JSON.stringify(this.prefs));
    } catch {}
  }

  public getPrefs(): SoundPreferences {
    return { ...this.prefs };
  }

  public setPrefs(next: Partial<SoundPreferences>): SoundPreferences {
    this.prefs = { ...this.prefs, ...next };
    try {
      localStorage.setItem("md_atelier_sound_prefs", JSON.stringify(this.prefs));
    } catch {}
    return { ...this.prefs };
  }

  public resetPrefs(): SoundPreferences {
    this.prefs = { ...DEFAULT_SOUND_PREFS };
    try {
      localStorage.setItem("md_atelier_sound_prefs", JSON.stringify(this.prefs));
    } catch {}
    return { ...this.prefs };
  }

  private ensureContext(): AudioContext | null {
    if (typeof window === "undefined") return null;
    if (!this.ctx) {
      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      if (!AudioCtx) return null;
      this.ctx = new AudioCtx();
    }
    if (this.ctx.state === "suspended") {
      this.ctx.resume().catch(() => {});
    }
    return this.ctx;
  }

  public play(cue: AtelierSoundCue, forcePreview = false) {
    const spec = CUE_LIBRARY[cue];
    if (!spec) return;

    if (!forcePreview) {
      if (this.prefs.quietMode || this.prefs.masterVolume <= 0.01) return;
      if (this.prefs.dndEnabled && spec.channel === "notification") return;
      if (spec.channel === "startup" && !this.prefs.startupEnabled) return;
      if (spec.channel === "ui" && !this.prefs.interactionEnabled) return;
      if (spec.channel === "notification" && !this.prefs.notificationEnabled) return;
    }

    const nowMs = Date.now();
    const prevCueMs = this.lastPlayedMs.get(cue) || 0;
    if (!forcePreview && nowMs - prevCueMs < 80) return;
    if (!forcePreview && nowMs - this.lastAnyPlayedMs < 45 && spec.priority <= this.lastPriority) return;
    this.lastPlayedMs.set(cue, nowMs);
    this.lastAnyPlayedMs = nowMs;
    this.lastPriority = spec.priority;

    const chanVol =
      spec.channel === "ui"
        ? this.prefs.uiVolume
        : spec.channel === "notification"
        ? this.prefs.notificationVolume
        : spec.channel === "voice"
        ? this.prefs.voiceVolume
        : this.prefs.notificationVolume;
    const effectiveGain = Math.max(0.02, this.prefs.masterVolume * (forcePreview ? Math.max(0.45, chanVol) : chanVol));

    const ctx = this.ensureContext();
    if (!ctx) return;

    const now = ctx.currentTime + 0.005;
    const filter = ctx.createBiquadFilter();
    filter.type = "lowpass";
    filter.frequency.setValueAtTime(spec.lowpassHz, now);
    filter.connect(ctx.destination);

    for (const n of spec.notes) {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = n.type || "sine";
      osc.frequency.setValueAtTime(n.freq, now + n.delay);
      const peak = Math.min(0.28, n.gain * effectiveGain);
      gain.gain.setValueAtTime(0.0001, now + n.delay);
      gain.gain.exponentialRampToValueAtTime(peak, now + n.delay + 0.012);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + n.delay + n.dur);
      osc.connect(gain);
      gain.connect(filter);
      osc.start(now + n.delay);
      osc.stop(now + n.delay + n.dur + 0.02);
    }
  }
}

export const atelierSound = new AtelierSoundEngine();
