import { useCallback, useEffect, useState } from "react";
import {
  Bell,
  Bot,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Download,
  FolderOpen,
  Play,
  Power,
  RefreshCw,
  RotateCcw,
  Save,
  Search,
  Sparkles,
  Trash2,
  Volume2,
} from "lucide-react";
import {
  api,
  type AutoInboxConfig,
  type LiveRamBudget,
  type ProtectedMemoryStore,
  type VoicePresetInfo,
} from "../ipc";
import { ariaAudio } from "../lib/audioPlayer";
import { atelierSound, DEFAULT_SOUND_PREFS } from "../lib/soundEngine";
import { LEGAL_POLICY_VERSION } from "../data/policies";
import { toast } from "../components/ui/Toaster";
import { StatusPill } from "../components/ui/StatusAndSkeleton";

type AtelierUpdateCheck = Awaited<ReturnType<typeof api.atelierCheckUpdates>>;

type ModelInfo = Awaited<ReturnType<typeof api.aiFetchModels>>[number];
type BenchmarkRes = Awaited<ReturnType<typeof api.aiTestBenchmark>>;

const GEMINI_DEFAULT_PRESETS: { id: string; label: string }[] = [
  { id: "gemini-flash-latest", label: "Gemini Flash Latest (Default)" },
  { id: "gemini-flash-lite-latest", label: "Gemini Flash-Lite Latest (Fast)" },
  { id: "gemini-3-flash-preview", label: "Gemini 3 Flash Preview" },
  { id: "gemini-3.1-flash-lite-preview", label: "Gemini 3.1 Flash-Lite Preview" },
  { id: "gemini-3.1-pro-preview", label: "Gemini 3.1 Pro Preview" },
  { id: "gemini-pro-latest", label: "Gemini Pro Latest" },
  { id: "gemini-2.5-flash-lite", label: "Gemini 2.5 Flash-Lite" },
];

const OPENAI_DEFAULT_PRESETS: { id: string; label: string }[] = [
  { id: "gpt-4o-mini", label: "GPT-4o Mini (Default)" },
  { id: "gpt-4o", label: "GPT-4o (Vision & Reasoning)" },
  { id: "gpt-4.1-mini", label: "GPT-4.1 Mini" },
];

export function SettingsPage({
  settings,
  dark,
  onToggleTheme,
  onSaved,
}: {
  settings: Record<string, unknown>;
  dark: boolean;
  onToggleTheme: () => void;
  onSaved: () => Promise<void>;
}) {
  const [aiProvider, setAiProvider] = useState(String(settings.ai_provider || "gemini"));
  const [aiModel, setAiModel] = useState(String(settings.ai_model || "gemini-flash-latest"));
  const [geminiKey, setGeminiKey] = useState(String(settings.gemini_api_key || ""));
  const [openaiKey, setOpenaiKey] = useState(String(settings.openai_api_key || ""));
  const [smsKey, setSmsKey] = useState(String(settings.sms_api_key || ""));
  const [chromePath, setChromePath] = useState(String(settings.custom_chrome_path || ""));
  const [globalProxy, setGlobalProxy] = useState(String(settings.global_proxy || ""));
  const [tgToken, setTgToken] = useState(String(settings.telegram_bot_token || ""));
  const [tgChatId, setTgChatId] = useState(String(settings.telegram_chat_id || ""));
  const [webhookUrl, setWebhookUrl] = useState(String(settings.webhook_url || ""));
  const [minimizeToTray, setMinimizeToTray] = useState(
    settings.minimize_to_tray === undefined ? true : Boolean(settings.minimize_to_tray),
  );
  const [windowMode, setWindowMode] = useState(
    String(settings.browser_window_mode || "visible_background"),
  );
  const [lowRamMode, setLowRamMode] = useState(
    settings.low_ram_mode === undefined ? true : Boolean(settings.low_ram_mode),
  );
  const [offersGithubUrl, setOffersGithubUrl] = useState(
    String(settings.offers_github_url || ""),
  );
  const [telemetryOptIn, setTelemetryOptIn] = useState(
    settings.telemetry_opted_in === undefined ? true : Boolean(settings.telemetry_opted_in),
  );
  const [telemetryServerUrl, setTelemetryServerUrl] = useState(
    String(settings.telemetry_server_url || ""),
  );
  const [deskpilotAutoExec, setDeskpilotAutoExec] = useState(
    Boolean(settings.deskpilot_auto_execute),
  );
  const [uiSoundOn, setUiSoundOn] = useState(() => {
    try {
      const val = localStorage.getItem("md_ui_sound");
      return val !== "0" && val !== "off";
    } catch {
      return true;
    }
  });
  const [welcomeBackEnabled, setWelcomeBackEnabled] = useState(
    settings.welcome_back_enabled === undefined ? true : Boolean(settings.welcome_back_enabled),
  );
  const [groqApiKey, setGroqApiKey] = useState(String(settings.groq_api_key || ""));
  const [ramBudget, setRamBudget] = useState<LiveRamBudget | null>(null);
  const [customMaxAgents, setCustomMaxAgents] = useState<number>(0);
  const [dirty, setDirty] = useState(false);

  // MarketDesk v2.7 Atelier — Searchable Settings, Appearance Accessibility, Sonic Identity, Notifications & Updates
  const [searchQuery, setSearchQuery] = useState("");
  const [uiDensity, setUiDensity] = useState(String(settings.ui_density || "comfortable"));
  const [uiFontScale, setUiFontScale] = useState(String(settings.ui_font_scale || "100"));
  const [reducedMotion, setReducedMotion] = useState(Boolean(settings.reduced_motion));
  const [reducedTransparency, setReducedTransparency] = useState(Boolean(settings.reduced_transparency));

  const [soundMaster, setSoundMaster] = useState(Number(settings.sound_master_volume ?? 0.65));
  const [soundUi, setSoundUi] = useState(Number(settings.sound_ui_volume ?? 0.4));
  const [soundNotif, setSoundNotif] = useState(Number(settings.sound_notification_volume ?? 0.65));
  const [soundVoice, setSoundVoice] = useState(Number(settings.sound_voice_volume ?? 0.9));
  const [soundPreview, setSoundPreview] = useState(Number(settings.sound_preview_volume ?? 0.85));
  const [soundStartup, setSoundStartup] = useState(settings.sound_startup !== false);
  const [soundInteraction, setSoundInteraction] = useState(settings.sound_interaction !== false);
  const [soundNotifToggle, setSoundNotifToggle] = useState(settings.sound_notification !== false);
  const [soundVoiceGreeting, setSoundVoiceGreeting] = useState(settings.sound_voice_greeting !== false);
  const [soundQuietMode, setSoundQuietMode] = useState(Boolean(settings.sound_quiet_mode));
  const [soundDnd, setSoundDnd] = useState(Boolean(settings.sound_dnd));

  const [winToastsOn, setWinToastsOn] = useState(settings.notifications_windows_toasts !== false);
  const [notifPrivacyMask, setNotifPrivacyMask] = useState(Boolean(settings.notifications_privacy_mask));
  const [quietHoursStart, setQuietHoursStart] = useState(String(settings.notifications_quiet_start || ""));
  const [quietHoursEnd, setQuietHoursEnd] = useState(String(settings.notifications_quiet_end || ""));

  const [checkingUpdate, setCheckingUpdate] = useState(false);
  const [updateInfo, setUpdateInfo] = useState<AtelierUpdateCheck | null>(null);

  const [models, setModels] = useState<ModelInfo[]>([]);
  const [benchmark, setBenchmark] = useState<BenchmarkRes | null>(null);
  const [fetchingModels, setFetchingModels] = useState(false);
  const [testing, setTesting] = useState(false);
  const [saving, setSaving] = useState(false);
  const [showAdvanced, setShowAdvanced] = useState(false);

  // MarketDesk v2.4.0 — Aria Neural Voice, Windows Autostart, 24/7 Auto-Inbox & Personal Memory
  const [voicePresets, setVoicePresets] = useState<VoicePresetInfo[]>([]);
  const [voicePreset, setVoicePreset] = useState("aria_soft");
  const [previewingVoice, setPreviewingVoice] = useState(false);
  const [autostartOn, setAutostartOn] = useState(false);
  const [autoInbox, setAutoInbox] = useState<AutoInboxConfig>({
    enabled: false,
    intervalMinutes: 5,
    accountIds: [],
    tone: "warm_friendly",
    maxRepliesPerThreadHour: 2,
    commentToDmEnabled: true,
    lastCheckAt: "",
    totalAutoReplied: 0,
  });
  const [memoryStore, setMemoryStore] = useState<ProtectedMemoryStore | null>(null);
  const [preferredName, setPreferredName] = useState("");
  const [newPrefLabel, setNewPrefLabel] = useState("");
  const [newPrefVal, setNewPrefVal] = useState("");
  const [checkingInboxNow, setCheckingInboxNow] = useState(false);

  useEffect(() => {
    Promise.all([
      api.ariaVoicePresets().catch(() => ({ presets: [], offlinePack: { installed: false, path: "", approxSizeMb: 92 } })),
      api.autostartGet().catch(() => ({ enabled: false, command: "", supported: true })),
      api.autoInboxConfigGet().catch(() => null),
      api.ariaMemoryGet().catch(() => null),
      api.ramBudgetGet().catch(() => null),
    ]).then(([vp, as, inbox, mem, ram]) => {
      if (vp.presets.length > 0) setVoicePresets(vp.presets);
      setAutostartOn(Boolean(as.enabled));
      if (inbox) setAutoInbox(inbox);
      if (mem) {
        setMemoryStore(mem);
        setPreferredName(mem.userDisplayName || "");
        if (mem.preferredVoicePreset) setVoicePreset(mem.preferredVoicePreset);
      }
      if (ram) {
        setRamBudget(ram);
        const savedOverride = Number(settings.max_ai_agents_override || 0);
        setCustomMaxAgents(savedOverride > 0 ? savedOverride : 0);
      }
    });
  }, []);

  // Only re-hydrate from incoming snapshot if user has no unsaved local edits
  useEffect(() => {
    if (dirty) return;
    const prov = String(settings.ai_provider || "gemini");
    setAiProvider(prov);
    setAiModel(
      String(
        settings.ai_model || (prov === "openai" ? "gpt-4o-mini" : "gemini-flash-latest"),
      ),
    );
    setGeminiKey(String(settings.gemini_api_key || ""));
    setOpenaiKey(String(settings.openai_api_key || ""));
    setSmsKey(String(settings.sms_api_key || ""));
    setChromePath(String(settings.custom_chrome_path || ""));
    setGlobalProxy(String(settings.global_proxy || ""));
    setTgToken(String(settings.telegram_bot_token || ""));
    setTgChatId(String(settings.telegram_chat_id || ""));
    setWebhookUrl(String(settings.webhook_url || ""));
    setMinimizeToTray(settings.minimize_to_tray === undefined ? true : Boolean(settings.minimize_to_tray));
    setWindowMode(String(settings.browser_window_mode || "visible_background"));
    setLowRamMode(settings.low_ram_mode === undefined ? true : Boolean(settings.low_ram_mode));
    setOffersGithubUrl(String(settings.offers_github_url || ""));
    setTelemetryOptIn(
      settings.telemetry_opted_in === undefined ? true : Boolean(settings.telemetry_opted_in),
    );
    setTelemetryServerUrl(String(settings.telemetry_server_url || ""));
    setDeskpilotAutoExec(Boolean(settings.deskpilot_auto_execute));
    setWelcomeBackEnabled(
      settings.welcome_back_enabled === undefined ? true : Boolean(settings.welcome_back_enabled),
    );
    setGroqApiKey(String(settings.groq_api_key || ""));
  }, [settings, dirty]);

  const loadModels = useCallback(
    async (prov: string, explicitKey?: string, showMsg = false) => {
      setFetchingModels(true);
      try {
        const cleanKey = explicitKey && !explicitKey.includes("[redacted]") ? explicitKey : undefined;
        const list = await api.aiFetchModels(prov, cleanKey);
        setModels(list);
        if (showMsg) {
          toast.success(`Loaded ${list.length} active ${prov === "openai" ? "OpenAI" : "Gemini"} model(s).`);
        }
      } catch (err) {
        if (showMsg) toast.error(String(err));
      } finally {
        setFetchingModels(false);
      }
    },
    [],
  );

  useEffect(() => {
    loadModels(aiProvider, undefined, false);
  }, [aiProvider, loadModels]);

  const activeKeyForProvider = aiProvider === "openai" ? openaiKey : geminiKey;
  const fallbackPresets = aiProvider === "openai" ? OPENAI_DEFAULT_PRESETS : GEMINI_DEFAULT_PRESETS;
  const dropdownOptions =
    models.length > 0
      ? models.map((m) => ({
          id: m.id,
          label: `${m.displayName || m.id}${m.liveVerified ? " (Live)" : ""}`,
        }))
      : fallbackPresets;

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.saveSettings({
        ai_provider: aiProvider,
        ai_model: aiModel,
        gemini_api_key: geminiKey,
        openai_api_key: openaiKey,
        sms_api_key: smsKey,
        custom_chrome_path: chromePath,
        global_proxy: globalProxy,
        telegram_bot_token: tgToken,
        telegram_chat_id: tgChatId,
        webhook_url: webhookUrl,
        minimize_to_tray: minimizeToTray,
        browser_window_mode: windowMode,
        low_ram_mode: lowRamMode,
        offers_github_url: offersGithubUrl.trim(),
        telemetry_opted_in: telemetryOptIn,
        telemetry_server_url: telemetryServerUrl.trim(),
        deskpilot_auto_execute: deskpilotAutoExec,
        welcome_back_enabled: welcomeBackEnabled,
        groq_api_key: groqApiKey,
        theme: dark ? "dark" : "light",
        ui_density: uiDensity,
        ui_font_scale: uiFontScale,
        reduced_motion: reducedMotion,
        reduced_transparency: reducedTransparency,
        sound_master_volume: soundMaster,
        sound_ui_volume: soundUi,
        sound_notification_volume: soundNotif,
        sound_voice_volume: soundVoice,
        sound_preview_volume: soundPreview,
        sound_startup: soundStartup,
        sound_interaction: soundInteraction,
        sound_notification: soundNotifToggle,
        sound_voice_greeting: soundVoiceGreeting,
        sound_quiet_mode: soundQuietMode,
        sound_dnd: soundDnd,
        notifications_windows_toasts: winToastsOn,
        notifications_privacy_mask: notifPrivacyMask,
        notifications_quiet_start: quietHoursStart.trim(),
        notifications_quiet_end: quietHoursEnd.trim(),
      });
      atelierSound.setPrefs({
        masterVolume: soundMaster,
        uiVolume: soundUi,
        notificationVolume: soundNotif,
        voiceVolume: soundVoice,
        previewVolume: soundPreview,
        startupEnabled: soundStartup,
        interactionEnabled: soundInteraction,
        notificationEnabled: soundNotifToggle,
        voiceGreetingEnabled: soundVoiceGreeting,
        quietMode: soundQuietMode,
        dndEnabled: soundDnd,
      });
      await api.syncLegalConsent(LEGAL_POLICY_VERSION, telemetryOptIn).catch(() => {});
      setDirty(false);
      await onSaved();
      atelierSound.play("success");
      toast.success("Settings saved.");
    } catch (err) {
      toast.error(String(err));
    } finally {
      setSaving(false);
    }
  };

  const handleTestAi = async () => {
    setTesting(true);
    try {
      const keyArg = activeKeyForProvider.includes("[redacted]") ? undefined : activeKeyForProvider;
      const res = await api.aiTestBenchmark(aiProvider, keyArg, aiModel);
      setBenchmark(res);
      if (res.discoveredModels.length > 0) setModels(res.discoveredModels);
      if (res.ok && res.bestModel) {
        setAiModel(res.bestModel);
        setDirty(false);
        await onSaved();
        toast.success(res.message);
      } else {
        toast.error(res.message);
      }
    } catch (err) {
      toast.error(`AI benchmark failed: ${err}`);
    } finally {
      setTesting(false);
    }
  };

  const markDirty =
    <T,>(setter: (v: T) => void) =>
    (val: T) => {
      setDirty(true);
      setter(val);
    };

  const q = searchQuery.trim().toLowerCase();
  const matchesSection = (keywords: string) => !q || keywords.toLowerCase().includes(q);

  return (
    <form onSubmit={handleSave} className="rounded-xl p-6 card-surface space-y-5 max-w-[920px]">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="type-section">Settings</h2>
            {dirty && <StatusPill tone="warning">Unsaved changes</StatusPill>}
          </div>
          <p className="text-[12.5px] mt-0.5" style={{ color: "var(--text-secondary)" }}>
            Personalize Atelier appearance, original sound identity, notifications, Aria voice, posting &amp; updates.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="h-3.5 w-3.5 absolute left-2.5 top-2.5" style={{ color: "var(--text-muted)" }} />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search settings..."
              className="rounded-lg pl-8 pr-3 py-1.5 text-[12px] inset-surface outline-none w-48"
            />
          </div>
          <button
            type="button"
            onClick={onToggleTheme}
            className="rounded-lg px-3.5 py-2 text-[12px] btn-secondary"
          >
            Theme: {dark ? "Dark" : "Light"}
          </button>
        </div>
      </div>

      {/* Appearance & Accessibility (Atelier v2.7) */}
      {matchesSection("appearance theme dark light density font scale accessibility reduced motion transparency glass") && (
        <div className="rounded-xl p-5 inset-surface space-y-4">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4" style={{ color: "var(--accent)" }} />
            <div className="font-display text-[14.5px] font-semibold">Appearance &amp; Accessibility</div>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 text-[12px]">
            <label className="space-y-1">
              <span className="block font-medium" style={{ color: "var(--text-muted)" }}>UI Density</span>
              <select
                value={uiDensity}
                onChange={(e) => {
                  const v = e.target.value;
                  document.documentElement.dataset.density = v;
                  markDirty(setUiDensity)(v);
                }}
                className="w-full rounded-lg px-3 py-2 card-surface"
              >
                <option value="compact">Compact</option>
                <option value="comfortable">Comfortable (Default)</option>
                <option value="spacious">Spacious</option>
              </select>
            </label>
            <label className="space-y-1">
              <span className="block font-medium" style={{ color: "var(--text-muted)" }}>Font Scaling</span>
              <select
                value={uiFontScale}
                onChange={(e) => {
                  const v = e.target.value;
                  document.documentElement.dataset.fontScale = v;
                  markDirty(setUiFontScale)(v);
                }}
                className="w-full rounded-lg px-3 py-2 card-surface"
              >
                <option value="90">90% Small</option>
                <option value="100">100% Standard</option>
                <option value="110">110% Large</option>
                <option value="120">120% Extra Large</option>
              </select>
            </label>
            <div className="flex items-center justify-between gap-2 rounded-lg px-3 py-2 card-surface">
              <span>Reduced Motion</span>
              <button
                type="button"
                role="switch"
                aria-checked={reducedMotion}
                onClick={() => {
                  const next = !reducedMotion;
                  document.documentElement.dataset.reducedMotion = next ? "true" : "false";
                  markDirty(setReducedMotion)(next);
                }}
                className={`rounded-md px-2.5 py-1 text-[11.5px] font-medium ${reducedMotion ? "btn-primary" : "btn-secondary"}`}
              >
                {reducedMotion ? "On" : "Off"}
              </button>
            </div>
            <div className="flex items-center justify-between gap-2 rounded-lg px-3 py-2 card-surface">
              <span>Opaque Surfaces</span>
              <button
                type="button"
                role="switch"
                aria-checked={reducedTransparency}
                onClick={() => {
                  const next = !reducedTransparency;
                  document.documentElement.dataset.reducedTransparency = next ? "true" : "false";
                  markDirty(setReducedTransparency)(next);
                }}
                className={`rounded-md px-2.5 py-1 text-[11.5px] font-medium ${reducedTransparency ? "btn-primary" : "btn-secondary"}`}
              >
                {reducedTransparency ? "On" : "Off"}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* MarketDesk Original Sonic Identity & Audio Mixer */}
      {matchesSection("sound audio volume sonic quiet mode dnd do not disturb notification chime startup sound preview") && (
        <div className="rounded-xl p-5 inset-surface space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <Volume2 className="h-4 w-4" style={{ color: "var(--accent)" }} />
              <div>
                <div className="font-display text-[14.5px] font-semibold">MarketDesk Sonic Identity</div>
                <div className="text-[11.5px]" style={{ color: "var(--text-secondary)" }}>
                  Restrained original interface cues kept strictly separate from exported cinema audio.
                </div>
              </div>
            </div>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => atelierSound.play("startup", true)}
                className="rounded-lg px-2.5 py-1.5 text-[11.5px] btn-secondary"
              >
                Preview Startup
              </button>
              <button
                type="button"
                onClick={() => atelierSound.play("production_complete", true)}
                className="rounded-lg px-2.5 py-1.5 text-[11.5px] btn-secondary"
              >
                Preview Render Done
              </button>
              <button
                type="button"
                onClick={() => {
                  markDirty(setSoundMaster)(0.65);
                  markDirty(setSoundUi)(0.4);
                  markDirty(setSoundNotif)(0.65);
                  markDirty(setSoundVoice)(0.9);
                  markDirty(setSoundPreview)(0.85);
                  markDirty(setSoundStartup)(true);
                  markDirty(setSoundInteraction)(true);
                  markDirty(setSoundNotifToggle)(true);
                  markDirty(setSoundVoiceGreeting)(true);
                  markDirty(setSoundQuietMode)(false);
                  markDirty(setSoundDnd)(false);
                  atelierSound.setPrefs({ ...DEFAULT_SOUND_PREFS });
                  toast.info("Sound preferences reset to restrained defaults.");
                }}
                className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-[11.5px] btn-secondary"
              >
                <RotateCcw className="h-3 w-3" /> Reset
              </button>
            </div>
          </div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-3 text-[11.5px]">
            {[
              { label: "Master", val: soundMaster, set: setSoundMaster },
              { label: "Interface", val: soundUi, set: setSoundUi },
              { label: "Notifications", val: soundNotif, set: setSoundNotif },
              { label: "Aria Voice", val: soundVoice, set: setSoundVoice },
              { label: "Studio Preview", val: soundPreview, set: setSoundPreview },
            ].map((s) => (
              <div key={s.label} className="rounded-lg p-2.5 card-surface space-y-1">
                <div className="flex justify-between">
                  <span>{s.label}</span>
                  <span className="font-mono tabular-nums">{Math.round(s.val * 100)}%</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={1}
                  step={0.05}
                  value={s.val}
                  onChange={(e) => {
                    const n = Number(e.target.value);
                    markDirty(s.set)(n);
                    atelierSound.setPrefs({ masterVolume: s.label === "Master" ? n : soundMaster });
                  }}
                  className="w-full accent-[var(--accent)]"
                />
              </div>
            ))}
          </div>

          <div className="grid sm:grid-cols-3 gap-2.5 text-[12px]">
            {[
              { label: "Startup Sound", val: soundStartup, set: setSoundStartup },
              { label: "Interaction Sounds", val: soundInteraction, set: setSoundInteraction },
              { label: "Notification Chimes", val: soundNotifToggle, set: setSoundNotifToggle },
              { label: "Voice Greeting", val: soundVoiceGreeting, set: setSoundVoiceGreeting },
              { label: "Quiet Mode (Mute UI)", val: soundQuietMode, set: setSoundQuietMode },
              { label: "Do Not Disturb", val: soundDnd, set: setSoundDnd },
            ].map((t) => (
              <div key={t.label} className="flex items-center justify-between rounded-lg px-3 py-2 card-surface">
                <span>{t.label}</span>
                <button
                  type="button"
                  role="switch"
                  aria-checked={t.val}
                  onClick={() => markDirty(t.set)(!t.val)}
                  className={`rounded-md px-2.5 py-0.5 text-[11px] font-medium ${t.val ? "btn-primary" : "btn-secondary"}`}
                >
                  {t.val ? "On" : "Off"}
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Windows System Notifications & Privacy */}
      {matchesSection("notifications toast windows quiet hours privacy mask alerts") && (
        <div className="rounded-xl p-5 inset-surface space-y-3.5">
          <div className="flex items-center gap-2">
            <Bell className="h-4 w-4" style={{ color: "var(--accent)" }} />
            <div className="font-display text-[14.5px] font-semibold">Notifications &amp; Privacy</div>
          </div>
          <div className="grid sm:grid-cols-2 gap-3 text-[12px]">
            <div className="flex items-center justify-between rounded-lg px-3 py-2.5 card-surface">
              <div>
                <div className="font-medium">Windows System Toasts</div>
                <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>Native taskbar notifications for renders &amp; errors</div>
              </div>
              <button
                type="button"
                role="switch"
                aria-checked={winToastsOn}
                onClick={() => markDirty(setWinToastsOn)(!winToastsOn)}
                className={`rounded-md px-2.5 py-1 text-[11.5px] font-medium ${winToastsOn ? "btn-primary" : "btn-secondary"}`}
              >
                {winToastsOn ? "On" : "Off"}
              </button>
            </div>
            <div className="flex items-center justify-between rounded-lg px-3 py-2.5 card-surface">
              <div>
                <div className="font-medium">Hide Sensitive Body on Lock Screen</div>
                <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>Masks inbox &amp; private project titles in OS toasts</div>
              </div>
              <button
                type="button"
                role="switch"
                aria-checked={notifPrivacyMask}
                onClick={() => markDirty(setNotifPrivacyMask)(!notifPrivacyMask)}
                className={`rounded-md px-2.5 py-1 text-[11.5px] font-medium ${notifPrivacyMask ? "btn-primary" : "btn-secondary"}`}
              >
                {notifPrivacyMask ? "Masked" : "Full"}
              </button>
            </div>
            <label className="space-y-1">
              <span className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>Quiet Hours Start (24h HH:MM, optional)</span>
              <input
                type="text"
                value={quietHoursStart}
                onChange={(e) => markDirty(setQuietHoursStart)(e.target.value)}
                placeholder="e.g. 22:00"
                className="w-full rounded-lg px-3 py-1.5 font-mono card-surface"
              />
            </label>
            <label className="space-y-1">
              <span className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>Quiet Hours End (24h HH:MM, optional)</span>
              <input
                type="text"
                value={quietHoursEnd}
                onChange={(e) => markDirty(setQuietHoursEnd)(e.target.value)}
                placeholder="e.g. 07:00"
                className="w-full rounded-lg px-3 py-1.5 font-mono card-surface"
              />
            </label>
          </div>
        </div>
      )}

      {/* Software Updates & Version Verification */}
      {matchesSection("updates version release notes download sha256 about licenses") && (
        <div className="rounded-xl p-5 inset-surface space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="font-display text-[14.5px] font-semibold">MarketDesk v2.7.0 Atelier · Updates</div>
              <div className="text-[11.5px]" style={{ color: "var(--text-secondary)" }}>
                Checks Lashary release manifest with SHA-256 verification and never interrupts active renders.
              </div>
            </div>
            <button
              type="button"
              disabled={checkingUpdate}
              onClick={async () => {
                setCheckingUpdate(true);
                try {
                  const res = await api.atelierCheckUpdates();
                  setUpdateInfo(res);
                  if (res.updateAvailable) {
                    toast.info(`Update v${res.version || "new"} available.`);
                  } else {
                    toast.success(`MarketDesk v${res.currentVersion} is up to date.`);
                  }
                } catch (e) {
                  toast.error(String(e));
                } finally {
                  setCheckingUpdate(false);
                }
              }}
              className="inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-[12px] btn-secondary"
            >
              <Download className="h-3.5 w-3.5" />
              <span>{checkingUpdate ? "Checking..." : "Check for Updates"}</span>
            </button>
          </div>
          {updateInfo && (
            <div className="rounded-lg p-3 card-surface text-[12px] space-y-1">
              <div className="flex items-center justify-between">
                <span className="font-medium">
                  Installed: v{updateInfo.currentVersion} · Latest: v{updateInfo.version || updateInfo.currentVersion}
                </span>
                <StatusPill tone={updateInfo.updateAvailable ? "warning" : "success"}>
                  {updateInfo.updateAvailable ? "Update Available" : "Up to Date"}
                </StatusPill>
              </div>
              {updateInfo.releaseNotes && updateInfo.releaseNotes.length > 0 && (
                <div style={{ color: "var(--text-secondary)" }}>{updateInfo.releaseNotes.join(" · ")}</div>
              )}
              {updateInfo.note && (
                <div style={{ color: "var(--text-secondary)" }}>{updateInfo.note}</div>
              )}
              {updateInfo.sha256 && (
                <div className="font-mono text-[10.5px] truncate" style={{ color: "var(--text-muted)" }}>
                  SHA-256: {updateInfo.sha256} · {updateInfo.signed ? "Authenticode Signed" : "Unsigned Dev/Direct Build"}
                </div>
              )}
              {updateInfo.updateAvailable && updateInfo.downloadUrl && (
                <button
                  type="button"
                  onClick={() => api.openExternalUrl(updateInfo.downloadUrl!).catch(() => {})}
                  className="text-[11.5px] font-medium hover:underline pt-1"
                  style={{ color: "var(--accent)" }}
                >
                  Open official download page
                </button>
              )}
            </div>
          )}
        </div>
      )}

      {/* Aria Voice, Windows Startup & 24/7 Auto-Inbox Studio Panel */}
      {matchesSection("aria voice greeting windows startup autostart inbox memory preferences") && (
      <div className="rounded-xl p-5 inset-surface space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="font-display text-[14.5px] font-semibold">Aria Voice &amp; Personal Greeting</div>
            <div className="text-[12px]" style={{ color: "var(--text-secondary)" }}>
              Natural expressive voice with soft pauses — greets you by name when MarketDesk starts.
            </div>
          </div>
          <button
            type="button"
            disabled={previewingVoice}
            onClick={async () => {
              setPreviewingVoice(true);
              try {
                const nm = preferredName.trim() || "friend";
                await ariaAudio.speakAria(
                  `Good evening, ${nm}... it's really nice to see you back. Everything is ready whenever you'd like to begin.`,
                  voicePreset,
                );
              } catch (err) {
                toast.error(String(err));
              } finally {
                setTimeout(() => setPreviewingVoice(false), 2600);
              }
            }}
            className="inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-[12px] btn-primary"
          >
            <Volume2 className="h-3.5 w-3.5" />
            <span>{previewingVoice ? "Speaking..." : "Preview Voice"}</span>
          </button>
        </div>

        <div className="grid sm:grid-cols-2 gap-3">
          <div className="space-y-1">
            <label className="text-[11.5px] font-medium" style={{ color: "var(--text-muted)" }}>
              Voice Style
            </label>
            <select
              value={voicePreset}
              onChange={async (e) => {
                const next = e.target.value;
                setVoicePreset(next);
                await api.ariaMemoryUpsert("preference", "voice_preset", next).catch(() => {});
                toast.success("Aria voice updated.");
              }}
              className="w-full rounded-lg px-3 py-2 text-[12.5px] card-surface"
            >
              {(voicePresets.length > 0
                ? voicePresets
                : [
                    { id: "aria_soft", label: "Aria — Soft & Expressive (Default)" },
                    { id: "aria_warm", label: "Aria — Warm & Caring" },
                    { id: "aria_whisper", label: "Aria — Quiet Whisper" },
                    { id: "hana_sweet", label: "Hana — Bright Anime-Style" },
                    { id: "yuki_bilingual", label: "Yuki — Soft Japanese-Inflected" },
                  ]
              ).map((v) => (
                <option key={v.id} value={v.id}>
                  {v.label}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-1">
            <label className="text-[11.5px] font-medium" style={{ color: "var(--text-muted)" }}>
              What should Aria call you?
            </label>
            <div className="flex gap-1.5">
              <input
                value={preferredName}
                onChange={(e) => setPreferredName(e.target.value)}
                placeholder="Your name (e.g. Mueed)"
                className="flex-1 rounded-lg px-3 py-2 text-[12.5px] card-surface"
              />
              <button
                type="button"
                onClick={async () => {
                  const updated = await api.ariaMemoryUpsert("preference", "display_name", preferredName);
                  setMemoryStore(updated);
                  toast.success("Aria will greet you with your saved name.");
                }}
                className="rounded-lg px-3 py-2 text-[12px] btn-secondary"
              >
                Save
              </button>
            </div>
          </div>
        </div>

        {/* Start with Windows */}
        <div className="flex items-center justify-between gap-3 pt-3 border-t" style={{ borderColor: "var(--border)" }}>
          <div className="flex items-start gap-2.5">
            <Power className="h-4 w-4 mt-0.5 shrink-0" style={{ color: "var(--accent)" }} />
            <div>
              <div className="text-[13px] font-medium">Start quietly with Windows</div>
              <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
                Launches cleanly in your System Tray when Windows starts so Aria can greet you and run schedules.
              </div>
            </div>
          </div>
          <button
            type="button"
            role="switch"
            aria-checked={autostartOn}
            onClick={async () => {
              try {
                const st = await api.autostartSet(!autostartOn);
                setAutostartOn(st.enabled);
                toast.success(st.enabled ? "MarketDesk will start quietly with Windows." : "Windows startup turned off.");
              } catch (err) {
                toast.error(String(err));
              }
            }}
            className={`rounded-lg px-3.5 py-1.5 text-[12px] font-medium shrink-0 ${
              autostartOn ? "btn-primary" : "btn-secondary"
            }`}
          >
            {autostartOn ? "On" : "Off"}
          </button>
        </div>

        {/* 24/7 Automated Buyer Inbox */}
        <div className="space-y-3 pt-3 border-t" style={{ borderColor: "var(--border)" }}>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-start gap-2.5">
              <Bot className="h-4 w-4 mt-0.5 shrink-0" style={{ color: "var(--accent)" }} />
              <div>
                <div className="text-[13px] font-medium">24/7 Smart Auto-Inbox Replies</div>
                <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
                  Checks Facebook buyer messages automatically and sends warm replies without changing your chat model.
                </div>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={checkingInboxNow}
                onClick={async () => {
                  setCheckingInboxNow(true);
                  try {
                    const res = await api.autoInboxRunOnce();
                    toast.success(`Inbox check finished (${res.replied} new reply sent).`);
                  } catch (err) {
                    toast.error(String(err));
                  } finally {
                    setCheckingInboxNow(false);
                  }
                }}
                className="inline-flex items-center gap-1 rounded-lg px-3 py-1.5 text-[12px] btn-secondary"
              >
                <Play className="h-3 w-3" />
                <span>{checkingInboxNow ? "Checking..." : "Check Now"}</span>
              </button>
              <button
                type="button"
                role="switch"
                aria-checked={autoInbox.enabled}
                onClick={async () => {
                  const next = await api.autoInboxConfigSave({ ...autoInbox, enabled: !autoInbox.enabled });
                  setAutoInbox(next);
                  toast.success(next.enabled ? "24/7 Auto-Inbox enabled." : "Auto-Inbox paused.");
                }}
                className={`rounded-lg px-3.5 py-1.5 text-[12px] font-medium shrink-0 ${
                  autoInbox.enabled ? "btn-primary" : "btn-secondary"
                }`}
              >
                {autoInbox.enabled ? "On" : "Off"}
              </button>
            </div>
          </div>

          <div className="grid sm:grid-cols-2 gap-2.5 text-[12px]">
            <label className="flex items-center justify-between gap-2 rounded-lg px-3 py-2 card-surface">
              <span>Check every</span>
              <select
                value={autoInbox.intervalMinutes}
                onChange={async (e) => {
                  const next = await api.autoInboxConfigSave({
                    ...autoInbox,
                    intervalMinutes: Number(e.target.value),
                  });
                  setAutoInbox(next);
                }}
                className="bg-transparent font-mono font-medium focus:outline-none"
              >
                <option value={3}>3 min</option>
                <option value={5}>5 min</option>
                <option value={10}>10 min</option>
                <option value={15}>15 min</option>
              </select>
            </label>
            <label className="flex items-center justify-between gap-2 rounded-lg px-3 py-2 card-surface">
              <span>Reply tone</span>
              <select
                value={autoInbox.tone}
                onChange={async (e) => {
                  const next = await api.autoInboxConfigSave({ ...autoInbox, tone: e.target.value });
                  setAutoInbox(next);
                }}
                className="bg-transparent font-medium focus:outline-none"
              >
                <option value="warm_friendly">Warm &amp; Friendly</option>
                <option value="concise_pro">Short &amp; Direct</option>
                <option value="closer">Sales Closer</option>
              </select>
            </label>
          </div>
        </div>

        {/* What Aria Remembers (User Preferences Only) */}
        <div className="space-y-2.5 pt-3 border-t" style={{ borderColor: "var(--border)" }}>
          <div className="text-[13px] font-medium">What Aria Remembers About You</div>
          <div className="flex flex-wrap gap-2">
            <input
              value={newPrefLabel}
              onChange={(e) => setNewPrefLabel(e.target.value)}
              placeholder="Topic (e.g. Store City)"
              className="w-40 rounded-lg px-2.5 py-1.5 text-[12px] card-surface"
            />
            <input
              value={newPrefVal}
              onChange={(e) => setNewPrefVal(e.target.value)}
              placeholder="Detail (e.g. Dallas pickup only, cash or Zelle)"
              className="flex-1 min-w-[200px] rounded-lg px-2.5 py-1.5 text-[12px] card-surface"
            />
            <button
              type="button"
              onClick={async () => {
                if (!newPrefLabel.trim() || !newPrefVal.trim()) return;
                const updated = await api.ariaMemoryUpsert("preference", newPrefLabel.trim(), newPrefVal.trim());
                setMemoryStore(updated);
                setNewPrefLabel("");
                setNewPrefVal("");
                toast.success("Saved to Aria's memory.");
              }}
              className="rounded-lg px-3 py-1.5 text-[12px] btn-secondary"
            >
              Remember
            </button>
          </div>
          {memoryStore && memoryStore.preferences.length > 0 && (
            <div className="space-y-1.5">
              {memoryStore.preferences.map((pref) => (
                <div key={pref.id} className="flex items-center justify-between gap-2 rounded-lg px-3 py-1.5 card-surface text-[12px]">
                  <div className="min-w-0 truncate">
                    <span className="font-semibold">{pref.label}:</span>{" "}
                    <span style={{ color: "var(--text-secondary)" }}>{pref.value}</span>
                  </div>
                  <button
                    type="button"
                    onClick={async () => {
                      const updated = await api.ariaMemoryDelete(pref.id);
                      setMemoryStore(updated);
                    }}
                    className="p-1 opacity-65 hover:opacity-100 hover:text-red-500"
                    title="Forget"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
      )}

      {/* Everyday Posting & Browser Settings */}
      {matchesSection("facebook browser window ram memory system tray posting background") && (
      <div className="rounded-lg p-4 inset-surface space-y-3.5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="text-[13px] font-medium">Facebook Browser Window</div>
            <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
              Keep Facebook visible in the background so you can keep using your PC without interruptions.
            </div>
          </div>
          <select
            value={windowMode}
            onChange={(e) => markDirty(setWindowMode)(e.target.value)}
            className="rounded-lg px-3 py-1.5 text-[12px] card-surface outline-none"
          >
            <option value="visible_background">Background Window (Recommended)</option>
            <option value="visible_split">Split Screen</option>
            <option value="headless">Hidden</option>
          </select>
        </div>

        <div className="flex items-center justify-between gap-3 pt-3 border-t" style={{ borderColor: "var(--border)" }}>
          <div>
            <div className="text-[13px] font-medium">Light Memory Mode</div>
            <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
              Uses much less PC memory while posting listings by skipping heavy page extras.
            </div>
          </div>
          <button
            type="button"
            role="switch"
            aria-checked={lowRamMode}
            onClick={() => markDirty(setLowRamMode)(!lowRamMode)}
            className={`rounded-lg px-3.5 py-1.5 text-[12px] font-medium shrink-0 ${
              lowRamMode ? "btn-primary" : "btn-secondary"
            }`}
          >
            {lowRamMode ? "On" : "Off"}
          </button>
        </div>

        <div className="flex items-center justify-between gap-3 pt-3 border-t" style={{ borderColor: "var(--border)" }}>
          <div>
            <div className="text-[13px] font-medium">Keep running in System Tray</div>
            <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
              Keeps your scheduled posts running quietly in the taskbar corner when you close the window.
            </div>
          </div>
          <button
            type="button"
            role="switch"
            aria-checked={minimizeToTray}
            onClick={() => markDirty(setMinimizeToTray)(!minimizeToTray)}
            className={`rounded-lg px-3.5 py-1.5 text-[12px] font-medium shrink-0 ${
              minimizeToTray ? "btn-primary" : "btn-secondary"
            }`}
          >
            {minimizeToTray ? "On" : "Off"}
          </button>
        </div>
      </div>
      )}

      {/* Assistant & App Preferences */}
      {matchesSection("assistant batch approval telemetry anonymous report welcome intro ram concurrency agents") && (
      <div className="rounded-lg p-4 inset-surface space-y-3.5">
        <div className="flex items-center justify-between gap-3">
          <div>
            <div className="text-[13px] font-medium">Assistant Batch Approval</div>
            <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
              Ask you to click Approve before starting a bulk posting batch (recommended for safety).
            </div>
          </div>
          <button
            type="button"
            role="switch"
            aria-checked={deskpilotAutoExec}
            onClick={() => markDirty(setDeskpilotAutoExec)(!deskpilotAutoExec)}
            className={`rounded-lg px-3.5 py-1.5 text-[12px] font-medium shrink-0 ${
              deskpilotAutoExec ? "btn-primary" : "btn-secondary"
            }`}
          >
            {deskpilotAutoExec ? "Auto-Start" : "Ask First"}
          </button>
        </div>

        <div className="flex items-center justify-between gap-3 pt-3 border-t" style={{ borderColor: "var(--border)" }}>
          <div>
            <div className="text-[13px] font-medium">Send Anonymous Problem Reports</div>
            <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
              Helps us fix Facebook layout changes faster. Passwords and personal info are never included.
            </div>
          </div>
          <button
            type="button"
            role="switch"
            aria-checked={telemetryOptIn}
            onClick={() => markDirty(setTelemetryOptIn)(!telemetryOptIn)}
            className={`rounded-lg px-3.5 py-1.5 text-[12px] font-medium shrink-0 ${
              telemetryOptIn ? "btn-primary" : "btn-secondary"
            }`}
          >
            {telemetryOptIn ? "On" : "Off"}
          </button>
        </div>

        <div className="flex items-center justify-between gap-3 pt-3 border-t" style={{ borderColor: "var(--border)" }}>
          <div>
            <div className="text-[13px] font-medium">Returning-User Welcome-Back Intro</div>
            <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
              Shows a brief ~1.7s animated studio welcome with Aria&apos;s voice greeting when you open MarketDesk.
            </div>
          </div>
          <button
            type="button"
            role="switch"
            aria-checked={welcomeBackEnabled}
            onClick={() => markDirty(setWelcomeBackEnabled)(!welcomeBackEnabled)}
            className={`rounded-lg px-3.5 py-1.5 text-[12px] font-medium shrink-0 ${
              welcomeBackEnabled ? "btn-primary" : "btn-secondary"
            }`}
          >
            {welcomeBackEnabled ? "On" : "Off"}
          </button>
        </div>

        <div className="space-y-2.5 pt-3 border-t" style={{ borderColor: "var(--border)" }}>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="text-[13px] font-medium">Dynamic Live-RAM AI Agent Concurrency</div>
              <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
                {ramBudget
                  ? `${ramBudget.maxAiAgentSlots} concurrent AI agents active (${(ramBudget.availableRamMb / 1024).toFixed(1)} GB free / ${(ramBudget.totalRamMb / 1024).toFixed(1)} GB total, ${(ramBudget.osReserveMb / 1024).toFixed(1)} GB OS reserve).`
                  : "Automatically scales concurrent AI workers to your PC's live available memory (10–24+ on 16 GB RAM)."}
              </div>
            </div>
            <span className="font-mono text-[12px] font-semibold tabular-nums" style={{ color: "var(--accent)" }}>
              {customMaxAgents === 0 ? `Auto (${ramBudget?.maxAiAgentSlots ?? 12})` : `${customMaxAgents} max`}
            </span>
          </div>
          <div className="flex items-center gap-3">
            <input
              type="range"
              min={0}
              max={32}
              step={2}
              value={customMaxAgents}
              onChange={async (e) => {
                const next = Number(e.target.value);
                setCustomMaxAgents(next);
                try {
                  const updated = await api.ramMaxAgentsSet(next === 0 ? null : next);
                  setRamBudget(updated);
                } catch (err) {
                  toast.error(String(err));
                }
              }}
              className="flex-1 accent-[var(--accent)]"
            />
            <button
              type="button"
              onClick={async () => {
                setCustomMaxAgents(0);
                const updated = await api.ramMaxAgentsSet(null).catch(() => null);
                if (updated) setRamBudget(updated);
                toast.success("Switched AI concurrency to Dynamic Live-RAM Auto.");
              }}
              className="rounded-lg px-2.5 py-1 text-[11.5px] btn-secondary shrink-0"
            >
              Auto RAM
            </button>
          </div>
        </div>

        <div className="flex items-center justify-between gap-3 pt-3 border-t" style={{ borderColor: "var(--border)" }}>
          <div>
            <div className="text-[13px] font-medium">Subtle Button &amp; Completion Sounds</div>
            <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
              Soft feedback sounds when voice mode starts or a posting run finishes.
            </div>
          </div>
          <button
            type="button"
            role="switch"
            aria-checked={uiSoundOn}
            onClick={() => {
              const next = !uiSoundOn;
              setUiSoundOn(next);
              markDirty(setSoundInteraction)(next);
              try {
                localStorage.setItem("md_ui_sound", next ? "1" : "0");
              } catch {
                // ignore
              }
            }}
            className={`rounded-lg px-3.5 py-1.5 text-[12px] font-medium shrink-0 ${
              uiSoundOn ? "btn-primary" : "btn-secondary"
            }`}
          >
            {uiSoundOn ? "On" : "Muted"}
          </button>
        </div>
      </div>
      )}

      {/* Quiet Advanced & Technical Disclosure */}
      <div className="rounded-xl inset-surface overflow-hidden">
        <button
          type="button"
          onClick={() => setShowAdvanced((v) => !v)}
          className="w-full px-4 py-3 flex items-center justify-between text-[12px] font-medium"
          style={{ color: "var(--text-muted)" }}
        >
          <span className="inline-flex items-center gap-1.5">
            {showAdvanced ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
            Technical info &amp; advanced (optional API keys, custom browser, webhooks)
          </span>
          <span className="font-mono text-[11px]">{showAdvanced ? "Hide" : "Show"}</span>
        </button>

        {showAdvanced && (
          <div className="p-4 pt-2 space-y-4 border-t" style={{ borderColor: "var(--border)" }}>
            <div className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="text-[12.5px] font-semibold">Optional Cloud AI Fallback</div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    disabled={fetchingModels}
                    onClick={() => loadModels(aiProvider, activeKeyForProvider, true)}
                    className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-[11.5px] btn-secondary"
                  >
                    <RefreshCw className={`h-3 w-3 ${fetchingModels ? "animate-spin" : ""}`} strokeWidth={1.65} />
                    Refresh models
                  </button>
                  <button
                    type="button"
                    disabled={testing}
                    onClick={handleTestAi}
                    className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-[11.5px] btn-secondary"
                  >
                    <CheckCircle2 className="h-3 w-3" strokeWidth={1.65} />
                    {testing ? "Testing..." : "Test key"}
                  </button>
                </div>
              </div>

              <div className="grid sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11.5px] font-medium mb-1">Cloud provider</label>
                  <select
                    value={aiProvider}
                    onChange={(e) => {
                      const next = e.target.value;
                      setDirty(true);
                      setAiProvider(next);
                      setAiModel(next === "openai" ? "gpt-4o-mini" : "gemini-flash-latest");
                      setBenchmark(null);
                    }}
                    className="w-full rounded-lg px-3 py-2 text-[12.5px] card-surface outline-none"
                  >
                    <option value="gemini">Google Gemini</option>
                    <option value="openai">OpenAI</option>
                  </select>
                </div>
                <div>
                  <label className="block text-[11.5px] font-medium mb-1">Fallback model</label>
                  <select
                    value={dropdownOptions.some((o) => o.id === aiModel) ? aiModel : "__custom__"}
                    onChange={(e) => {
                      if (e.target.value !== "__custom__") markDirty(setAiModel)(e.target.value);
                    }}
                    className="w-full rounded-lg px-3 py-2 text-[12.5px] card-surface outline-none"
                  >
                    {dropdownOptions.map((m) => (
                      <option key={m.id} value={m.id}>
                        {m.label}
                      </option>
                    ))}
                    {!dropdownOptions.some((o) => o.id === aiModel) && (
                      <option value="__custom__">Custom: {aiModel}</option>
                    )}
                  </select>
                </div>
              </div>

              {benchmark && (
                <div className="rounded-lg p-3 card-surface text-[12px] space-y-1.5">
                  <div className="flex items-center justify-between font-medium">
                    <span>
                      Fastest active: <code className="font-mono">{benchmark.bestModel}</code>
                    </span>
                    <span className="font-mono text-[11px]" style={{ color: "var(--text-muted)" }}>
                      {benchmark.latencyMs} ms
                    </span>
                  </div>
                </div>
              )}

              <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
                <div>
                  <label className="block text-[11.5px] font-medium mb-1">Gemini API key</label>
                  <input
                    type="password"
                    value={geminiKey}
                    onChange={(e) => markDirty(setGeminiKey)(e.target.value)}
                    placeholder="Optional"
                    className="w-full rounded-lg px-3 py-2 text-[12px] font-mono card-surface"
                  />
                </div>
                <div>
                  <label className="block text-[11.5px] font-medium mb-1">OpenAI API key</label>
                  <input
                    type="password"
                    value={openaiKey}
                    onChange={(e) => markDirty(setOpenaiKey)(e.target.value)}
                    placeholder="Optional"
                    className="w-full rounded-lg px-3 py-2 text-[12px] font-mono card-surface"
                  />
                </div>
                <div>
                  <label className="block text-[11.5px] font-medium mb-1">Groq Whisper STT key (Voice Call)</label>
                  <input
                    type="password"
                    value={groqApiKey}
                    onChange={(e) => markDirty(setGroqApiKey)(e.target.value)}
                    placeholder="Optional (Windows Speech built-in)"
                    className="w-full rounded-lg px-3 py-2 text-[12px] font-mono card-surface"
                  />
                </div>
                <div>
                  <label className="block text-[11.5px] font-medium mb-1">SMS Verification key</label>
                  <input
                    type="password"
                    value={smsKey}
                    onChange={(e) => markDirty(setSmsKey)(e.target.value)}
                    placeholder="Optional"
                    className="w-full rounded-lg px-3 py-2 text-[12px] font-mono card-surface"
                  />
                </div>
              </div>
            </div>

            <div className="grid sm:grid-cols-2 gap-3 pt-2 border-t" style={{ borderColor: "var(--border)" }}>
              <div>
                <label className="block text-[11.5px] font-medium mb-1">Custom Chrome path</label>
                <div className="flex gap-1.5">
                  <input
                    value={chromePath}
                    onChange={(e) => markDirty(setChromePath)(e.target.value)}
                    placeholder="Auto-detected"
                    className="flex-1 rounded-lg px-3 py-2 text-[12px] font-mono card-surface"
                  />
                  <button
                    type="button"
                    onClick={async () => {
                      try {
                        const picked = await api.pickBrowserExecutableFile();
                        if (picked) markDirty(setChromePath)(picked);
                      } catch (e) {
                        toast.error(String(e));
                      }
                    }}
                    className="inline-flex items-center gap-1 rounded-lg px-2.5 py-2 text-[12px] btn-secondary shrink-0"
                  >
                    <FolderOpen className="h-3.5 w-3.5" strokeWidth={1.65} /> Browse
                  </button>
                </div>
              </div>
              <div>
                <label className="block text-[11.5px] font-medium mb-1">Default proxy</label>
                <input
                  value={globalProxy}
                  onChange={(e) => markDirty(setGlobalProxy)(e.target.value)}
                  placeholder="Optional host:port:user:pass"
                  className="w-full rounded-lg px-3 py-2 text-[12px] font-mono card-surface"
                />
              </div>
            </div>

            <div className="grid sm:grid-cols-3 gap-3 pt-2 border-t" style={{ borderColor: "var(--border)" }}>
              <div>
                <label className="block text-[11.5px] font-medium mb-1">Telegram bot token</label>
                <input
                  type="password"
                  value={tgToken}
                  onChange={(e) => markDirty(setTgToken)(e.target.value)}
                  placeholder="Optional"
                  className="w-full rounded-lg px-3 py-2 text-[12px] font-mono card-surface"
                />
              </div>
              <div>
                <label className="block text-[11.5px] font-medium mb-1">Telegram chat ID</label>
                <input
                  value={tgChatId}
                  onChange={(e) => markDirty(setTgChatId)(e.target.value)}
                  placeholder="Optional"
                  className="w-full rounded-lg px-3 py-2 text-[12px] font-mono card-surface"
                />
              </div>
              <div>
                <label className="block text-[11.5px] font-medium mb-1">Completion webhook</label>
                <input
                  value={webhookUrl}
                  onChange={(e) => markDirty(setWebhookUrl)(e.target.value)}
                  placeholder="Optional https://..."
                  className="w-full rounded-lg px-3 py-2 text-[12px] font-mono card-surface"
                />
              </div>
            </div>

            <div className="grid sm:grid-cols-2 gap-3 pt-2 border-t" style={{ borderColor: "var(--border)" }}>
              <div>
                <label className="block text-[11.5px] font-medium mb-1">Custom offers URL (optional)</label>
                <input
                  value={offersGithubUrl}
                  onChange={(e) => markDirty(setOffersGithubUrl)(e.target.value)}
                  placeholder="Default"
                  className="w-full rounded-lg px-3 py-2 text-[12px] font-mono card-surface"
                />
              </div>
              <div>
                <label className="block text-[11.5px] font-medium mb-1">Custom report webhook (optional)</label>
                <input
                  value={telemetryServerUrl}
                  onChange={(e) => markDirty(setTelemetryServerUrl)(e.target.value)}
                  placeholder="Default"
                  className="w-full rounded-lg px-3 py-2 text-[12px] font-mono card-surface"
                />
              </div>
            </div>
          </div>
        )}
      </div>

      <div className="flex items-center justify-end gap-2.5 pt-1">
        <button
          type="submit"
          disabled={saving}
          className="inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-[12.5px] btn-primary"
        >
          <Save className="h-4 w-4" strokeWidth={1.65} /> {saving ? "Saving..." : "Save settings"}
        </button>
      </div>
    </form>
  );
}
