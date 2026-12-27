import { useEffect, useRef, useState } from "react";
import {
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Copy,
  ExternalLink,
  Loader2,
  Play,
  Plus,
  RefreshCw,
  Save,
  SlidersHorizontal,
  Trash2,
} from "lucide-react";
import { api } from "../ipc";
import type { CliEngineStatus, CliModelInfo } from "../ipc";
import { toast } from "../components/ui/Toaster";
import { RichMessage } from "../components/ui/RichMessage";

type AiEnv = Awaited<ReturnType<typeof api.aiListEnvironments>>[number];

function prettyEffort(eff: string): string {
  switch (eff.toLowerCase()) {
    case "low":
      return "Low";
    case "medium":
      return "Medium";
    case "high":
      return "High";
    case "xhigh":
      return "Extra High";
    case "max":
      return "Max";
    default:
      return "Auto";
  }
}

export function AiMcpHubPage({
  settings,
  onSaved,
}: {
  settings: Record<string, unknown>;
  onSaved: () => void;
}) {
  const [engines, setEngines] = useState<CliEngineStatus[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyEngine, setBusyEngine] = useState<string | null>(null);
  const [loginNote, setLoginNote] = useState("");
  const [deviceCode, setDeviceCode] = useState<string | null>(null);
  const [authUrl, setAuthUrl] = useState<string | null>(null);
  const [codeEngine, setCodeEngine] = useState<string | null>(null);
  const [codeValue, setCodeValue] = useState("");

  // Live models + real effort test for active engine
  const [activeEngineId, setActiveEngineId] = useState<string>(
    String(settings.cli_active_engine || "opencode"),
  );
  const [models, setModels] = useState<CliModelInfo[]>([]);
  const [selectedModel, setSelectedModel] = useState<string>(
    String(settings.cli_active_model || ""),
  );
  const [selectedEffort, setSelectedEffort] = useState<string>(
    String(settings.cli_active_effort || "auto"),
  );
  const [testPrompt, setTestPrompt] = useState(
    "Give me a crisp 3-beat concept for a short animated explainer video.",
  );
  const [testReply, setTestReply] = useState<{
    content: string;
    thinkingSummary?: string | null;
    modelUsed: string;
    effortUsed: string;
    latencyMs: number;
  } | null>(null);
  const [testing, setTesting] = useState(false);

  // Collapsible sections (keep default view clean and beginner-friendly!)
  const [showMoreEngines, setShowMoreEngines] = useState(false);
  const [showWritingStyles, setShowWritingStyles] = useState(false);
  const [showApiKeys, setShowApiKeys] = useState(false);
  const [showTechInfo, setShowTechInfo] = useState(false);

  // Writing Styles (Environments) with model pinning
  const [envs, setEnvs] = useState<AiEnv[]>([]);
  const [editEnv, setEditEnv] = useState<AiEnv | null>(null);

  // Optional API keys
  const [orKey, setOrKey] = useState("");
  const [orFreeModel, setOrFreeModel] = useState(
    String(settings.openrouter_free_model || "openrouter/free"),
  );
  const [geminiKey, setGeminiKey] = useState("");
  const [geminiModel, setGeminiModel] = useState(
    String(settings.gemini_model || "gemini-flash-latest"),
  );
  const [customBaseUrl, setCustomBaseUrl] = useState(
    String(settings.custom_ai_base_url || "https://api.openai.com/v1"),
  );
  const [customApiKey, setCustomApiKey] = useState("");
  const [customModel, setCustomModel] = useState(String(settings.custom_ai_model || "gpt-4o-mini"));
  const [savingKeys, setSavingKeys] = useState(false);

  // Quiet Technical Info (External Connectors + Rule Updates)
  const [mcpStatus, setMcpStatus] = useState<Awaited<ReturnType<typeof api.mcpGetStatus>> | null>(null);
  const [syncingRules, setSyncingRules] = useState(false);

  const pollRef = useRef<number | null>(null);

  const refreshEngines = async () => {
    try {
      const list = await api.cliDetectAll();
      setEngines(list);
      const act = list.find((e) => e.isActive)?.id || "opencode";
      setActiveEngineId(act);
      return list;
    } catch {
      return [];
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void refreshEngines();
    api.aiListEnvironments().then((list) => {
      setEnvs(list);
      if (list.length > 0 && !editEnv) setEditEnv(list[0]);
    }).catch(() => {});
    return () => {
      if (pollRef.current) window.clearInterval(pollRef.current);
    };
  }, []);

  useEffect(() => {
    api
      .cliDiscoverModels(activeEngineId)
      .then((list) => {
        setModels(list);
        if (list.length > 0) {
          const keep = list.find((m) => m.id === selectedModel) || list[0];
          setSelectedModel(keep.id);
          setSelectedEffort(keep.supportedEfforts.length > 0 ? keep.defaultEffort : "auto");
        }
      })
      .catch(() => setModels([]));
  }, [activeEngineId]);

  useEffect(() => {
    if (!showTechInfo) return;
    api.mcpGetStatus().then(setMcpStatus).catch(() => {});
  }, [showTechInfo]);

  const opencode = engines.find((e) => e.id === "opencode");
  const otherEngines = engines.filter((e) => e.id !== "opencode");
  const currentModelObj = models.find((m) => m.id === selectedModel) || models[0] || null;

  const startPoll = (engineId: string) => {
    if (pollRef.current) window.clearInterval(pollRef.current);
    let tries = 0;
    pollRef.current = window.setInterval(async () => {
      tries += 1;
      const list = await refreshEngines();
      const target = list.find((e) => e.id === engineId);
      if (target?.signedIn) {
        if (pollRef.current) window.clearInterval(pollRef.current);
        pollRef.current = null;
        await api.cliSetActive(engineId);
        setBusyEngine(null);
        setLoginNote("");
        setDeviceCode(null);
        setAuthUrl(null);
        setCodeEngine(null);
        toast.success(`${target.name} is connected and set as default.`);
        onSaved();
      } else if (tries >= 60) {
        if (pollRef.current) window.clearInterval(pollRef.current);
        pollRef.current = null;
        setBusyEngine(null);
      }
    }, 2200);
  };

  const handleConnect = async (engineId: string) => {
    setBusyEngine(engineId);
    setLoginNote("Connecting silently in the background...");
    setDeviceCode(null);
    setAuthUrl(null);
    setCodeEngine(null);
    try {
      const res = await api.cliStartLogin(engineId);
      if (!res.ok) {
        setLoginNote(res.message);
        if (res.authUrl) setAuthUrl(res.authUrl);
        setBusyEngine(null);
        return;
      }
      if (res.alreadySignedIn) {
        await api.cliSetActive(engineId);
        await refreshEngines();
        setLoginNote("");
        setBusyEngine(null);
        toast.success("Connected and set as active AI.");
        onSaved();
        return;
      }
      setLoginNote(res.message);
      if (res.deviceCode) setDeviceCode(res.deviceCode);
      if (res.authUrl) setAuthUrl(res.authUrl);
      if (res.needsCodeInput) {
        setCodeEngine(engineId);
        setBusyEngine(null);
      } else {
        startPoll(engineId);
      }
    } catch (e) {
      setLoginNote(String(e));
      setBusyEngine(null);
    }
  };

  const handleSubmitCode = async () => {
    if (!codeEngine || !codeValue.trim()) return;
    setBusyEngine(codeEngine);
    try {
      const msg = await api.cliSubmitLoginCode(codeEngine, codeValue.trim());
      toast.success(msg);
      setCodeValue("");
      setCodeEngine(null);
      setLoginNote("");
      await refreshEngines();
      onSaved();
    } catch (e) {
      toast.error(String(e));
    } finally {
      setBusyEngine(null);
    }
  };

  const handleSetDefault = async (engineId: string) => {
    try {
      await api.cliSetActive(engineId);
      setActiveEngineId(engineId);
      await refreshEngines();
      toast.success("Default AI engine updated.");
      onSaved();
    } catch (e) {
      toast.error(String(e));
    }
  };

  const handleRunTest = async () => {
    if (!testPrompt.trim()) return;
    setTesting(true);
    setTestReply(null);
    try {
      const effModel =
        currentModelObj?.effortVariantMap?.[selectedEffort] || selectedModel || undefined;
      const eff =
        currentModelObj && currentModelObj.supportedEfforts.length > 0
          ? selectedEffort
          : undefined;
      await api.cliSetActive(activeEngineId, effModel, eff);
      const res = await api.cliTestPrompt({
        engineId: activeEngineId,
        model: effModel,
        effort: eff,
        prompt: testPrompt,
      });
      setTestReply(res);
      toast.success(`Reply ready in ${(res.latencyMs / 1000).toFixed(1)}s.`);
    } catch (e) {
      toast.error(String(e));
    } finally {
      setTesting(false);
    }
  };

  const handleSaveOptionalKeys = async () => {
    setSavingKeys(true);
    try {
      const patch: Record<string, unknown> = {
        openrouter_free_model: orFreeModel,
        gemini_model: geminiModel,
        custom_ai_base_url: customBaseUrl,
        custom_ai_model: customModel,
      };
      if (orKey.trim()) patch.openrouter_api_key = orKey.trim();
      if (geminiKey.trim()) patch.gemini_api_key = geminiKey.trim();
      if (customApiKey.trim()) patch.custom_ai_api_key = customApiKey.trim();
      await api.saveSettings(patch);
      setOrKey("");
      setGeminiKey("");
      setCustomApiKey("");
      toast.success("Optional AI keys saved securely on your PC.");
      onSaved();
    } catch (e) {
      toast.error(String(e));
    } finally {
      setSavingKeys(false);
    }
  };

  return (
    <div className="space-y-5 max-w-[1040px] page-enter">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="type-page text-[23px]">AI Setup</h1>
          <p className="type-caption mt-0.5">
            Connect your built-in free AI with 1 click —{" "}
            <span className="md-highlight">no API key required</span>.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void refreshEngines()}
          className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-[12.5px] btn-secondary"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {/* Primary Default Engine Card: OpenCode */}
      <div
        className="rounded-2xl p-6 card-surface space-y-4"
        style={opencode?.signedIn ? { borderColor: "var(--accent-border)" } : undefined}
      >
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1 max-w-[620px]">
            <div className="flex items-center gap-2">
              <h2 className="type-section text-[17px]">OpenCode Free AI</h2>
              <span className="md-highlight text-[11.5px]">Default &amp; Recommended</span>
              {opencode?.isActive && opencode?.signedIn && (
                <span className="inline-flex items-center gap-1 text-[12px] font-medium text-emerald-500">
                  <CheckCircle2 className="h-3.5 w-3.5" /> Active
                </span>
              )}
            </div>
            <p className="type-caption">
              Includes free built-in models for listing titles, descriptions, photo scanning, and buyer replies. Installs and connects quietly in the background.
            </p>
          </div>

          <div className="flex items-center gap-2">
            {opencode?.signedIn ? (
              !opencode.isActive ? (
                <button
                  type="button"
                  onClick={() => void handleSetDefault("opencode")}
                  className="rounded-lg px-4 py-2 text-[13px] btn-primary"
                >
                  Use as Default
                </button>
              ) : (
                <span className="rounded-lg px-3.5 py-2 text-[12.5px] inset-surface font-medium text-emerald-500">
                  Connected ({opencode.accountLabel || "Free"})
                </span>
              )
            ) : (
              <button
                type="button"
                disabled={busyEngine !== null}
                onClick={() => void handleConnect("opencode")}
                className="inline-flex items-center gap-2 rounded-lg px-4.5 py-2.5 text-[13px] btn-primary"
              >
                {busyEngine === "opencode" && <Loader2 className="h-4 w-4 animate-spin" />}
                {busyEngine === "opencode" ? "Setting up..." : "Sign in with OpenCode (Free)"}
              </button>
            )}
          </div>
        </div>

        {(loginNote || deviceCode || codeEngine) && (
          <div className="rounded-xl p-4 inset-surface space-y-3">
            {loginNote && <p className="text-[13px]">{loginNote}</p>}
            {deviceCode && (
              <div className="flex items-center justify-between gap-3 rounded-lg px-3.5 py-2 border" style={{ borderColor: "var(--border)", backgroundColor: "var(--surface)" }}>
                <span className="font-mono text-[16px] font-medium">{deviceCode}</span>
                <button
                  type="button"
                  onClick={() => {
                    void navigator.clipboard?.writeText(deviceCode);
                    toast.success("Code copied.");
                  }}
                  className="inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-[12px] btn-secondary"
                >
                  <Copy className="h-3.5 w-3.5" /> Copy
                </button>
              </div>
            )}
            {authUrl && (
              <button
                type="button"
                onClick={() => void api.openExternalUrl(authUrl)}
                className="inline-flex items-center gap-1.5 text-[12.5px] font-medium hover:underline"
                style={{ color: "var(--accent)" }}
              >
                <ExternalLink className="h-3.5 w-3.5" /> Open browser sign-in
              </button>
            )}
            {codeEngine && (
              <div className="flex items-center gap-2">
                <input
                  value={codeValue}
                  onChange={(e) => setCodeValue(e.target.value)}
                  type={codeEngine === "grok" ? "password" : "text"}
                  placeholder={codeEngine === "grok" ? "Paste xAI key..." : "Paste verification code..."}
                  className="flex-1 rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
                />
                <button
                  type="button"
                  disabled={!codeValue.trim() || busyEngine !== null}
                  onClick={() => void handleSubmitCode()}
                  className="rounded-lg px-4 py-2 text-[13px] btn-primary"
                >
                  Save &amp; Connect
                </button>
              </div>
            )}
          </div>
        )}

        {/* Active Model + Real Effort Selector + Quick Live Test */}
        <div className="pt-3 border-t space-y-3" style={{ borderColor: "var(--border)" }}>
          <div className="grid sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-[12px] font-medium mb-1" style={{ color: "var(--text-secondary)" }}>
                Default model ({engines.find((e) => e.id === activeEngineId)?.name || activeEngineId})
              </label>
              <select
                value={selectedModel}
                onChange={(e) => {
                  const id = e.target.value;
                  const found = models.find((m) => m.id === id);
                  const nextEff = found && found.supportedEfforts.length > 0 ? found.defaultEffort : "auto";
                  setSelectedModel(id);
                  setSelectedEffort(nextEff);
                  void api.cliSetActive(activeEngineId, id, nextEff).catch(() => {});
                }}
                className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
              >
                {models.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.displayName} {m.isFree ? "(Free)" : `(${m.providerGroup})`}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-[12px] font-medium mb-1" style={{ color: "var(--text-secondary)" }}>
                Thinking depth
              </label>
              {currentModelObj && currentModelObj.supportedEfforts.length > 0 ? (
                <div className="flex items-center gap-1 rounded-lg p-1 inset-surface">
                  <SlidersHorizontal className="h-3.5 w-3.5 ml-1.5 mr-1 shrink-0" style={{ color: "var(--text-muted)" }} />
                  {currentModelObj.supportedEfforts.map((eff) => {
                    const active = selectedEffort === eff;
                    return (
                      <button
                        key={eff}
                        type="button"
                        onClick={() => {
                          setSelectedEffort(eff);
                          const mapped = currentModelObj.effortVariantMap?.[eff] || selectedModel;
                          void api.cliSetActive(activeEngineId, mapped, eff).catch(() => {});
                        }}
                        className={`flex-1 rounded-md py-1 text-[12px] font-medium ${
                          active ? "btn-primary" : ""
                        }`}
                        style={!active ? { color: "var(--text-secondary)" } : undefined}
                      >
                        {prettyEffort(eff)}
                      </button>
                    );
                  })}
                </div>
              ) : (
                <div className="rounded-lg px-3 py-2 text-[12.5px] inset-surface" style={{ color: "var(--text-muted)" }}>
                  Automatic (chosen by this model)
                </div>
              )}
            </div>
          </div>

          <div className="flex gap-2">
            <input
              value={testPrompt}
              onChange={(e) => setTestPrompt(e.target.value)}
              placeholder="Try a quick test prompt..."
              className="flex-1 rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
            />
            <button
              type="button"
              disabled={testing}
              onClick={() => void handleRunTest()}
              className="inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-[13px] btn-secondary shrink-0"
            >
              {testing ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Play className="h-3.5 w-3.5" />}
              {testing ? "Testing..." : "Test AI"}
            </button>
          </div>

          {testReply && (
            <div className="rounded-xl p-4 inset-surface space-y-2">
              <RichMessage content={testReply.content} thinkingSummary={testReply.thinkingSummary} />
              <div className="type-meta pt-1 border-t" style={{ borderColor: "var(--border)" }}>
                Replied in {(testReply.latencyMs / 1000).toFixed(1)}s · {testReply.modelUsed}
                {testReply.effortUsed !== "auto" ? ` · ${prettyEffort(testReply.effortUsed)}` : ""}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Collapsible: More AI Options (Antigravity, Claude Code, Codex, Gemini CLI, Grok CLI) */}
      <div className="rounded-xl card-surface overflow-hidden">
        <button
          type="button"
          onClick={() => setShowMoreEngines((v) => !v)}
          className="w-full px-5 py-4 flex items-center justify-between text-left"
        >
          <div>
            <div className="type-section text-[15px]">More AI options</div>
            <p className="type-caption mt-0.5">
              Optional: connect Google Antigravity, Claude Code, OpenAI Codex, Gemini CLI, or Grok CLI.
            </p>
          </div>
          {showMoreEngines ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
        </button>

        {showMoreEngines && (
          <div className="px-5 pb-5 pt-1 grid sm:grid-cols-2 gap-3 border-t" style={{ borderColor: "var(--border)" }}>
            {otherEngines.map((eng) => (
              <div
                key={eng.id}
                className="rounded-xl p-4 inset-surface flex flex-col justify-between gap-3"
                style={eng.isActive && eng.signedIn ? { borderColor: "var(--accent-border)" } : undefined}
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[14px] font-semibold">{eng.name}</span>
                    {eng.isActive && eng.signedIn ? (
                      <span className="md-highlight text-[11px]">Active</span>
                    ) : eng.signedIn ? (
                      <span className="text-[11.5px] font-medium text-emerald-500">Connected</span>
                    ) : eng.installed ? (
                      <span className="type-meta">Installed</span>
                    ) : (
                      <span className="type-meta">Not installed</span>
                    )}
                  </div>
                  <p className="type-caption text-[12px] mt-1">{eng.tagline}</p>
                  {eng.accountLabel && (
                    <p className="text-[11.5px] font-mono mt-1.5" style={{ color: "var(--text-muted)" }}>
                      {eng.accountLabel}
                    </p>
                  )}
                </div>

                <div className="flex items-center gap-2">
                  {eng.signedIn ? (
                    <button
                      type="button"
                      onClick={() => void handleSetDefault(eng.id)}
                      className={`flex-1 rounded-lg px-3 py-1.5 text-[12.5px] ${
                        eng.isActive ? "btn-secondary" : "btn-primary"
                      }`}
                    >
                      {eng.isActive ? "Default engine" : "Set as default"}
                    </button>
                  ) : (
                    <button
                      type="button"
                      disabled={busyEngine !== null}
                      onClick={() => void handleConnect(eng.id)}
                      className="flex-1 rounded-lg px-3 py-1.5 text-[12.5px] btn-secondary inline-flex items-center justify-center gap-1.5"
                    >
                      {busyEngine === eng.id && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                      {eng.authKind === "api_key"
                        ? "Add xAI key"
                        : eng.installed
                          ? "Sign in"
                          : "Install & sign in"}
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Collapsible: Writing Styles & Custom Instructions (with per-style Model Pin!) */}
      <div className="rounded-xl card-surface overflow-hidden">
        <button
          type="button"
          onClick={() => setShowWritingStyles((v) => !v)}
          className="w-full px-5 py-4 flex items-center justify-between text-left"
        >
          <div>
            <div className="type-section text-[15px]">Writing styles &amp; custom rules</div>
            <p className="type-caption mt-0.5">
              Customize how MarketDesk writes titles, descriptions, and buyer replies.
            </p>
          </div>
          {showWritingStyles ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
        </button>

        {showWritingStyles && (
          <div className="px-5 pb-5 pt-3 border-t grid lg:grid-cols-[240px_1fr] gap-4" style={{ borderColor: "var(--border)" }}>
            <div className="space-y-1.5">
              <button
                type="button"
                onClick={() =>
                  setEditEnv({
                    id: `style-${Date.now()}`,
                    name: "My Custom Style",
                    description: "Friendly local seller voice",
                    systemPrompt: "Write short, honest, high-converting Marketplace listings.",
                    tone: "Friendly & Clear",
                    language: "English",
                    forbiddenWords: [],
                    skillIds: [],
                    pinnedProvider: "",
                    pinnedModel: "",
                    isDefault: false,
                  })
                }
                className="w-full inline-flex items-center justify-center gap-1.5 rounded-lg px-3 py-2 text-[12.5px] btn-secondary"
              >
                <Plus className="h-3.5 w-3.5" /> New style
              </button>
              {envs.map((env) => (
                <button
                  key={env.id}
                  type="button"
                  onClick={() => setEditEnv(env)}
                  className={`w-full text-left rounded-lg px-3 py-2 text-[12.5px] ${
                    editEnv?.id === env.id ? "nav-item-active" : "nav-item"
                  }`}
                >
                  <div className="font-medium truncate">{env.name}</div>
                  <div className="type-meta truncate">{env.tone}</div>
                </button>
              ))}
            </div>

            {editEnv && (
              <div className="space-y-3">
                <div className="grid sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[12px] font-medium mb-1">Style name</label>
                    <input
                      value={editEnv.name}
                      onChange={(e) => setEditEnv({ ...editEnv, name: e.target.value })}
                      className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-[12px] font-medium mb-1">Tone</label>
                    <input
                      value={editEnv.tone}
                      onChange={(e) => setEditEnv({ ...editEnv, tone: e.target.value })}
                      className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-[12px] font-medium mb-1">Preferred AI engine (optional)</label>
                    <select
                      value={editEnv.pinnedProvider}
                      onChange={(e) => setEditEnv({ ...editEnv, pinnedProvider: e.target.value })}
                      className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
                    >
                      <option value="">Use default AI engine</option>
                      <option value="opencode">OpenCode (Free)</option>
                      <option value="agy">Google Antigravity</option>
                      <option value="claude">Claude Code</option>
                      <option value="codex">OpenAI Codex</option>
                      <option value="gemini">Gemini CLI</option>
                      <option value="grok">Grok CLI</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-[12px] font-medium mb-1">Preferred model ID (optional)</label>
                    <input
                      value={editEnv.pinnedModel}
                      onChange={(e) => setEditEnv({ ...editEnv, pinnedModel: e.target.value })}
                      placeholder="Leave blank for engine default"
                      className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-[12px] font-medium mb-1">Writing instructions</label>
                  <textarea
                    rows={4}
                    value={editEnv.systemPrompt}
                    onChange={(e) => setEditEnv({ ...editEnv, systemPrompt: e.target.value })}
                    className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
                  />
                </div>
                <div className="flex items-center justify-between">
                  {!editEnv.isDefault ? (
                    <button
                      type="button"
                      onClick={async () => {
                        await api.aiDeleteEnvironment(editEnv.id);
                        const updated = await api.aiListEnvironments();
                        setEnvs(updated);
                        setEditEnv(updated[0] || null);
                        toast.success("Style deleted.");
                      }}
                      className="inline-flex items-center gap-1 text-[12px] text-red-500 hover:underline"
                    >
                      <Trash2 className="h-3.5 w-3.5" /> Delete
                    </button>
                  ) : (
                    <span className="type-meta">Built-in style</span>
                  )}
                  <button
                    type="button"
                    onClick={async () => {
                      const updated = await api.aiSaveEnvironment(editEnv);
                      setEnvs(updated);
                      await api.saveSettings({ ai_active_environment: editEnv.id });
                      toast.success(`Saved '${editEnv.name}' as your active writing style.`);
                      onSaved();
                    }}
                    className="inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-[13px] btn-primary"
                  >
                    <Save className="h-3.5 w-3.5" /> Save Style
                  </button>
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Collapsible: Optional API Keys */}
      <div className="rounded-xl card-surface overflow-hidden">
        <button
          type="button"
          onClick={() => setShowApiKeys((v) => !v)}
          className="w-full px-5 py-4 flex items-center justify-between text-left"
        >
          <div>
            <div className="type-section text-[15px]">Optional API keys (Not required)</div>
            <p className="type-caption mt-0.5">
              Only needed if you prefer connecting your own OpenRouter, Google Gemini, or OpenAI key.
            </p>
          </div>
          {showApiKeys ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
        </button>

        {showApiKeys && (
          <div className="px-5 pb-5 pt-3 border-t space-y-3" style={{ borderColor: "var(--border)" }}>
            <div className="grid sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-[12px] font-medium mb-1">OpenRouter key</label>
                <input
                  type="password"
                  value={orKey}
                  onChange={(e) => setOrKey(e.target.value)}
                  placeholder="sk-or-... (leave blank to keep existing)"
                  className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
                />
              </div>
              <div>
                <label className="block text-[12px] font-medium mb-1">OpenRouter model</label>
                <input
                  value={orFreeModel}
                  onChange={(e) => setOrFreeModel(e.target.value)}
                  className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
                />
              </div>
              <div>
                <label className="block text-[12px] font-medium mb-1">Google Gemini key</label>
                <input
                  type="password"
                  value={geminiKey}
                  onChange={(e) => setGeminiKey(e.target.value)}
                  placeholder="AIza... (leave blank to keep existing)"
                  className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
                />
              </div>
              <div>
                <label className="block text-[12px] font-medium mb-1">Gemini model</label>
                <input
                  value={geminiModel}
                  onChange={(e) => setGeminiModel(e.target.value)}
                  className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
                />
              </div>
              <div>
                <label className="block text-[12px] font-medium mb-1">Custom endpoint URL</label>
                <input
                  value={customBaseUrl}
                  onChange={(e) => setCustomBaseUrl(e.target.value)}
                  className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
                />
              </div>
              <div>
                <label className="block text-[12px] font-medium mb-1">Custom API key &amp; model</label>
                <div className="grid grid-cols-2 gap-2">
                  <input
                    type="password"
                    value={customApiKey}
                    onChange={(e) => setCustomApiKey(e.target.value)}
                    placeholder="Key"
                    className="rounded-lg px-2.5 py-2 text-[12.5px] inset-surface outline-none"
                  />
                  <input
                    value={customModel}
                    onChange={(e) => setCustomModel(e.target.value)}
                    placeholder="Model"
                    className="rounded-lg px-2.5 py-2 text-[12.5px] inset-surface outline-none"
                  />
                </div>
              </div>
            </div>
            <div className="flex justify-end">
              <button
                type="button"
                disabled={savingKeys}
                onClick={() => void handleSaveOptionalKeys()}
                className="rounded-lg px-4 py-2 text-[13px] btn-primary"
              >
                {savingKeys ? "Saving..." : "Save Optional Keys"}
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Quiet Technical Info disclosure */}
      <div className="pt-1">
        <button
          type="button"
          onClick={() => setShowTechInfo((v) => !v)}
          className="text-[12px] hover:underline"
          style={{ color: "var(--text-muted)" }}
        >
          {showTechInfo ? "Hide technical info" : "Technical info"}
        </button>

        {showTechInfo && (
          <div className="mt-2.5 rounded-xl p-4 card-surface space-y-3 text-[12px]">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-medium">Posting compatibility rules &amp; editor bridge</span>
              <button
                type="button"
                disabled={syncingRules}
                onClick={async () => {
                  setSyncingRules(true);
                  try {
                    const res = await api.githubRegistrySync();
                    toast.success(res.message);
                  } catch (e) {
                    toast.error(String(e));
                  } finally {
                    setSyncingRules(false);
                  }
                }}
                className="rounded-lg px-3 py-1.5 text-[12px] btn-secondary"
              >
                {syncingRules ? "Checking..." : "Check posting updates"}
              </button>
            </div>

            <div className="grid sm:grid-cols-2 gap-2 font-mono text-[11.5px]" style={{ color: "var(--text-secondary)" }}>
              {engines.map((e) => (
                <div key={e.id} className="rounded-lg px-3 py-2 inset-surface flex items-center justify-between gap-2">
                  <span>{e.name}</span>
                  <span>{e.installed ? "Detected" : "Not installed"}</span>
                </div>
              ))}
            </div>

            {mcpStatus && (
              <div className="pt-2 border-t space-y-2" style={{ borderColor: "var(--border)" }}>
                <div className="type-meta">Optional external editor connectors</div>
                <div className="flex flex-wrap gap-2">
                  {mcpStatus.clients.map((c) => (
                    <button
                      key={c.id}
                      type="button"
                      onClick={async () => {
                        try {
                          const r = await api.mcpInstallClient(c.id);
                          toast.success(r.message);
                          const st = await api.mcpGetStatus();
                          setMcpStatus(st);
                        } catch (e) {
                          toast.error(String(e));
                        }
                      }}
                      className="rounded-lg px-3 py-1.5 text-[12px] btn-secondary"
                    >
                      {c.installed ? `Linked: ${c.label}` : `Link ${c.label}`}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
