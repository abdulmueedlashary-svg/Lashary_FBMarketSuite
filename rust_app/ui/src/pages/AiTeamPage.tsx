import { useEffect, useState } from "react";
import {
  Cpu,
  Plus,
  RefreshCw,
  Save,
  ShieldCheck,
  Trash2,
  Users,
} from "lucide-react";
import { api, type AiCrewMember, type LiveRamBudget } from "../ipc";
import { atelierSound } from "../lib/soundEngine";
import { toast } from "../components/ui/Toaster";

const FILMMAKING_ROLES = [
  "Executive Producer",
  "Film Director",
  "Assistant Director",
  "Screenwriter",
  "Technical Director",
  "Art Director",
  "Cinematographer",
  "Character Artist",
  "Animation Director",
  "Environment Artist",
  "Lighting Artist",
  "VFX Artist",
  "Sound Director",
  "Composer",
  "Film Editor",
  "Continuity Supervisor",
  "Visual Quality Inspector",
  "Render Supervisor",
];

const TEAM_PRESETS = [
  { id: "solo_creator", label: "Solo Creator", desc: "3 focused specialists (Director, Editor, Standby Supervisor)" },
  { id: "small_studio", label: "Small Studio", desc: "6 balanced specialists for fast narrative shorts" },
  { id: "full_production_crew", label: "Full Production Crew", desc: "10 studio specialists covering 3D, lighting, sound & QA" },
  { id: "high_quality", label: "High-Quality Production", desc: "10 specialists with maximum reasoning depth" },
  { id: "fast_preview", label: "Fast Preview", desc: "5 lightweight specialists tuned for rapid look-dev" },
];

const PROVIDERS = ["opencode", "agy", "openrouter", "gemini", "openai", "claude", "codex"];
const EFFORTS = ["low", "medium", "high", "xhigh", "max"];
const COLORS = ["#10B981", "#3B82F6", "#14B8A6", "#F43F5E", "#F59E0B", "#A855F7", "#EC4899", "#06B6D4", "#EAB308", "#8B5CF6"];

export function AiTeamPage() {
  const [crew, setCrew] = useState<AiCrewMember[]>([]);
  const [ram, setRam] = useState<LiveRamBudget | null>(null);
  const [selectedId, setSelectedId] = useState<string>("");
  const [draft, setDraft] = useState<AiCrewMember | null>(null);
  const [busy, setBusy] = useState(false);

  const load = async () => {
    try {
      const [list, budget] = await Promise.all([
        api.atelierAiCrewList(),
        api.ramBudgetGet().catch(() => null),
      ]);
      setCrew(list);
      if (budget) setRam(budget);
      if (list.length > 0 && !selectedId) {
        setSelectedId(list[0].id);
        setDraft(list[0]);
      }
    } catch (e) {
      toast.error(String(e));
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleSelect = (m: AiCrewMember) => {
    setSelectedId(m.id);
    setDraft({ ...m });
    atelierSound.play("click");
  };

  const handleAddMember = () => {
    const idx = crew.length % COLORS.length;
    const fresh: AiCrewMember = {
      id: "",
      name: `Specialist ${crew.length + 1}`,
      avatar: "spark",
      color: COLORS[idx],
      role: FILMMAKING_ROLES[crew.length % FILMMAKING_ROLES.length],
      provider: "opencode",
      model: "auto",
      effort: "high",
      skills: ["production"],
      permissions: ["read_project"],
      assignedProject: "",
      budgetMb: 256,
      fallbackProvider: "openrouter",
      active: true,
      isStandbySupervisor: false,
      updatedAt: "",
    };
    setSelectedId("__new__");
    setDraft(fresh);
  };

  const handleSave = async () => {
    if (!draft || !draft.name.trim()) {
      toast.error("Crew member name is required.");
      return;
    }
    setBusy(true);
    try {
      const updated = await api.atelierAiCrewUpsert(draft);
      setCrew(updated);
      const saved = updated.find((c) => c.name === draft.name) || updated[0];
      if (saved) {
        setSelectedId(saved.id);
        setDraft(saved);
      }
      atelierSound.play("success");
      toast.success(`Saved crew member ${draft.name}.`);
    } catch (e) {
      toast.error(String(e));
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async (id: string) => {
    setBusy(true);
    try {
      const updated = await api.atelierAiCrewDelete(id);
      setCrew(updated);
      setSelectedId(updated[0]?.id || "");
      setDraft(updated[0] || null);
      atelierSound.play("click");
      toast.success("Crew member removed.");
    } catch (e) {
      toast.error(String(e));
    } finally {
      setBusy(false);
    }
  };

  const handlePreset = async (presetId: string) => {
    setBusy(true);
    try {
      const updated = await api.atelierAiCrewApplyPreset(presetId);
      setCrew(updated);
      setSelectedId(updated[0]?.id || "");
      setDraft(updated[0] || null);
      atelierSound.play("accepted");
      toast.success("Applied team preset.");
    } catch (e) {
      toast.error(String(e));
    } finally {
      setBusy(false);
    }
  };

  const activeCount = crew.filter((c) => c.active).length;

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-[22px] font-semibold tracking-tight" style={{ color: "var(--text)" }}>
            AI Development Team
          </h1>
          <p className="text-[13px] mt-1" style={{ color: "var(--text-secondary)" }}>
            Configure your production crew, roles, AI providers, reasoning effort, permissions, and standby supervisor failover.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={load}
            className="inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-[12.5px] font-medium border"
            style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)", color: "var(--text)" }}
          >
            <RefreshCw className="h-3.5 w-3.5" />
            <span>Refresh</span>
          </button>
          <button
            type="button"
            onClick={handleAddMember}
            className="inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-[12.5px] font-semibold"
            style={{ backgroundColor: "var(--accent)", color: "#ffffff" }}
          >
            <Plus className="h-3.5 w-3.5" />
            <span>Add Specialist</span>
          </button>
        </div>
      </div>

      {/* Resource Concurrency Separation Banner */}
      <div
        className="rounded-2xl p-4 border flex flex-wrap items-center justify-between gap-4"
        style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
      >
        <div className="flex items-center gap-3">
          <div
            className="h-10 w-10 rounded-xl flex items-center justify-center"
            style={{ backgroundColor: "var(--accent-soft)", color: "var(--accent)" }}
          >
            <Cpu className="h-5 w-5" />
          </div>
          <div>
            <div className="text-[13px] font-semibold" style={{ color: "var(--text)" }}>
              Cloud AI Concurrency vs. Local Heavy Renderers
            </div>
            <div className="text-[12px]" style={{ color: "var(--text-secondary)" }}>
              {activeCount} active crew member(s) configured · Lightweight cloud AI requests scale independently from local Blender/FFmpeg processes.
            </div>
          </div>
        </div>
        {ram && (
          <div className="flex items-center gap-4 text-[12px] font-mono">
            <div>
              <span style={{ color: "var(--text-muted)" }}>RAM Free: </span>
              <span style={{ color: "var(--text)" }}>
                {(ram.availableRamMb / 1024).toFixed(1)} / {(ram.totalRamMb / 1024).toFixed(1)} GB
              </span>
            </div>
            <div>
              <span style={{ color: "var(--text-muted)" }}>Cloud AI Slots: </span>
              <span style={{ color: "var(--accent)" }}>{ram.maxAiAgentSlots}</span>
            </div>
            <div>
              <span style={{ color: "var(--text-muted)" }}>Local Renderers: </span>
              <span style={{ color: "var(--text)" }}>{Math.min(2, Math.max(1, Math.floor(ram.availableRamMb / 2500)))}</span>
            </div>
          </div>
        )}
      </div>

      {/* Team Presets */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5">
        {TEAM_PRESETS.map((p) => (
          <button
            key={p.id}
            type="button"
            disabled={busy}
            onClick={() => handlePreset(p.id)}
            className="text-left rounded-xl p-3 border transition-colors hover:border-[var(--accent-border)]"
            style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
          >
            <div className="text-[12.5px] font-semibold" style={{ color: "var(--text)" }}>
              {p.label}
            </div>
            <div className="text-[11px] mt-1 leading-snug" style={{ color: "var(--text-muted)" }}>
              {p.desc}
            </div>
          </button>
        ))}
      </div>

      {/* Roster + Inspector Split */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div
          className="lg:col-span-5 rounded-2xl border overflow-hidden"
          style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
        >
          <div className="px-4 py-3 border-b flex items-center justify-between" style={{ borderColor: "var(--border)" }}>
            <div className="flex items-center gap-2 text-[13px] font-semibold" style={{ color: "var(--text)" }}>
              <Users className="h-4 w-4" style={{ color: "var(--accent)" }} />
              <span>Crew Roster ({crew.length})</span>
            </div>
            <span className="text-[11px]" style={{ color: "var(--text-muted)" }}>
              {activeCount} Active
            </span>
          </div>
          <div className="divide-y max-h-[540px] overflow-y-auto" style={{ borderColor: "var(--border)" }}>
            {crew.map((m) => {
              const selected = selectedId === m.id;
              return (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => handleSelect(m)}
                  className="w-full px-4 py-3 text-left flex items-center justify-between gap-3 transition-colors"
                  style={{
                    backgroundColor: selected ? "var(--accent-soft)" : "transparent",
                  }}
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <span
                      className="h-8 w-8 rounded-full flex items-center justify-center text-[12px] font-bold text-white shrink-0"
                      style={{ backgroundColor: m.color }}
                    >
                      {m.name.slice(0, 2).toUpperCase()}
                    </span>
                    <div className="min-w-0">
                      <div className="flex items-center gap-1.5">
                        <span className="text-[13px] font-semibold truncate" style={{ color: "var(--text)" }}>
                          {m.name}
                        </span>
                        {m.isStandbySupervisor && (
                          <span
                            className="rounded px-1.5 py-0.5 text-[10px] font-medium"
                            style={{ backgroundColor: "var(--accent-soft)", color: "var(--accent)" }}
                          >
                            Standby Supervisor
                          </span>
                        )}
                      </div>
                      <div className="text-[11.5px] truncate" style={{ color: "var(--text-secondary)" }}>
                        {m.role} · {m.provider} ({m.effort})
                      </div>
                    </div>
                  </div>
                  <span
                    className="text-[10.5px] font-medium px-2 py-0.5 rounded-full shrink-0"
                    style={{
                      backgroundColor: m.active ? "var(--success-soft)" : "var(--surface-muted)",
                      color: m.active ? "var(--accent)" : "var(--text-muted)",
                    }}
                  >
                    {m.active ? "Active" : "Paused"}
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        <div
          className="lg:col-span-7 rounded-2xl border p-5 space-y-4"
          style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
        >
          {!draft ? (
            <div className="py-16 text-center text-[13px]" style={{ color: "var(--text-muted)" }}>
              Select a crew member or click Add Specialist.
            </div>
          ) : (
            <>
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <span
                    className="h-10 w-10 rounded-full flex items-center justify-center text-[13px] font-bold text-white"
                    style={{ backgroundColor: draft.color }}
                  >
                    {(draft.name || "AI").slice(0, 2).toUpperCase()}
                  </span>
                  <div>
                    <h2 className="text-[15px] font-semibold" style={{ color: "var(--text)" }}>
                      {draft.name || "New Specialist"}
                    </h2>
                    <div className="text-[12px]" style={{ color: "var(--text-muted)" }}>
                      {draft.role}
                    </div>
                  </div>
                </div>
                {draft.id && (
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => handleDelete(draft.id)}
                    className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-[12px] border"
                    style={{ borderColor: "var(--border)", color: "var(--text-secondary)" }}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    <span>Remove</span>
                  </button>
                )}
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                <label className="space-y-1 text-[12px]">
                  <span style={{ color: "var(--text-secondary)" }}>Crew Member Name</span>
                  <input
                    type="text"
                    value={draft.name}
                    onChange={(e) => setDraft({ ...draft, name: e.target.value })}
                    className="w-full rounded-lg px-3 py-2 border text-[13px]"
                    style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
                  />
                </label>

                <label className="space-y-1 text-[12px]">
                  <span style={{ color: "var(--text-secondary)" }}>Production Role</span>
                  <select
                    value={draft.role}
                    onChange={(e) => setDraft({ ...draft, role: e.target.value })}
                    className="w-full rounded-lg px-3 py-2 border text-[13px]"
                    style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
                  >
                    {FILMMAKING_ROLES.map((r) => (
                      <option key={r} value={r}>
                        {r}
                      </option>
                    ))}
                  </select>
                </label>

                <label className="space-y-1 text-[12px]">
                  <span style={{ color: "var(--text-secondary)" }}>AI Provider</span>
                  <select
                    value={draft.provider}
                    onChange={(e) => setDraft({ ...draft, provider: e.target.value })}
                    className="w-full rounded-lg px-3 py-2 border text-[13px]"
                    style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
                  >
                    {PROVIDERS.map((p) => (
                      <option key={p} value={p}>
                        {p}
                      </option>
                    ))}
                  </select>
                </label>

                <label className="space-y-1 text-[12px]">
                  <span style={{ color: "var(--text-secondary)" }}>Model Identifier</span>
                  <input
                    type="text"
                    value={draft.model}
                    onChange={(e) => setDraft({ ...draft, model: e.target.value })}
                    placeholder="auto"
                    className="w-full rounded-lg px-3 py-2 border text-[13px] font-mono"
                    style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
                  />
                </label>

                <label className="space-y-1 text-[12px]">
                  <span style={{ color: "var(--text-secondary)" }}>Reasoning Effort</span>
                  <select
                    value={draft.effort}
                    onChange={(e) => setDraft({ ...draft, effort: e.target.value })}
                    className="w-full rounded-lg px-3 py-2 border text-[13px]"
                    style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
                  >
                    {EFFORTS.map((ef) => (
                      <option key={ef} value={ef}>
                        {ef}
                      </option>
                    ))}
                  </select>
                </label>

                <label className="space-y-1 text-[12px]">
                  <span style={{ color: "var(--text-secondary)" }}>Fallback Provider</span>
                  <select
                    value={draft.fallbackProvider}
                    onChange={(e) => setDraft({ ...draft, fallbackProvider: e.target.value })}
                    className="w-full rounded-lg px-3 py-2 border text-[13px]"
                    style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
                  >
                    {PROVIDERS.map((p) => (
                      <option key={p} value={p}>
                        {p}
                      </option>
                    ))}
                  </select>
                </label>
              </div>

              <div className="space-y-1.5">
                <div className="text-[12px]" style={{ color: "var(--text-secondary)" }}>
                  Cursor Color
                </div>
                <div className="flex flex-wrap gap-2">
                  {COLORS.map((hex) => (
                    <button
                      key={hex}
                      type="button"
                      onClick={() => setDraft({ ...draft, color: hex })}
                      className="h-6 w-6 rounded-full border-2 transition-transform"
                      style={{
                        backgroundColor: hex,
                        borderColor: draft.color === hex ? "var(--text)" : "transparent",
                        transform: draft.color === hex ? "scale(1.12)" : "scale(1)",
                      }}
                      aria-label={`Select color ${hex}`}
                    />
                  ))}
                </div>
              </div>

              <label className="block space-y-1 text-[12px]">
                <span style={{ color: "var(--text-secondary)" }}>Skills (comma-separated)</span>
                <input
                  type="text"
                  value={draft.skills.join(", ")}
                  onChange={(e) =>
                    setDraft({
                      ...draft,
                      skills: e.target.value
                        .split(",")
                        .map((s) => s.trim())
                        .filter(Boolean),
                    })
                  }
                  className="w-full rounded-lg px-3 py-2 border text-[12.5px]"
                  style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
                />
              </label>

              <div className="flex flex-wrap items-center gap-5 pt-1 text-[12.5px]">
                <label className="inline-flex items-center gap-2 cursor-pointer" style={{ color: "var(--text)" }}>
                  <input
                    type="checkbox"
                    checked={draft.active}
                    onChange={(e) => setDraft({ ...draft, active: e.target.checked })}
                  />
                  <span>Active on production crew</span>
                </label>
                <label className="inline-flex items-center gap-2 cursor-pointer" style={{ color: "var(--text)" }}>
                  <input
                    type="checkbox"
                    checked={draft.isStandbySupervisor}
                    onChange={(e) => setDraft({ ...draft, isStandbySupervisor: e.target.checked })}
                  />
                  <ShieldCheck className="h-3.5 w-3.5" style={{ color: "var(--accent)" }} />
                  <span>Standby Failover Supervisor</span>
                </label>
              </div>

              <div className="pt-2 flex justify-end">
                <button
                  type="button"
                  disabled={busy}
                  onClick={handleSave}
                  className="inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-[13px] font-semibold"
                  style={{ backgroundColor: "var(--accent)", color: "#ffffff" }}
                >
                  <Save className="h-4 w-4" />
                  <span>{busy ? "Saving..." : "Save Specialist"}</span>
                </button>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
