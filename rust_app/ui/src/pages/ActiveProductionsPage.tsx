import { useEffect, useMemo, useState } from "react";
import { convertFileSrc } from "@tauri-apps/api/core";
import {
  AlertTriangle,
  Box,
  CheckCircle2,
  Clapperboard,
  ExternalLink,
  Film,
  FolderOpen,
  History,
  Pause,
  Play,
  RefreshCw,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import {
  api,
  type BlenderBridgeStatus,
  type DurationWorkloadEstimate,
  type ProductionJobRecord,
  type ProductionTaskRecord,
  type QaIssueRecord,
} from "../ipc";
import { atelierSound } from "../lib/soundEngine";
import { toast } from "../components/ui/Toaster";

export function ActiveProductionsPage({ onOpenEditor }: { onOpenEditor?: () => void }) {
  const [jobs, setJobs] = useState<ProductionJobRecord[]>([]);
  const [selectedJobId, setSelectedJobId] = useState<string>("");
  const [tasks, setTasks] = useState<ProductionTaskRecord[]>([]);
  const [issues, setIssues] = useState<QaIssueRecord[]>([]);
  const [blender, setBlender] = useState<BlenderBridgeStatus | null>(null);
  const [showHistory, setShowHistory] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  // Unrestricted Cinema Launcher state (supports seconds, minutes, or hours!)
  const [title, setTitle] = useState("Marcus on Sunlit Wooden Bridge");
  const [brief, setBrief] = useState(
    "Marcus stands on a weathered sunlit wooden bridge overlooking a misty river valley at golden hour as the camera slowly dollies in.",
  );
  const [durationVal, setDurationVal] = useState<number>(4);
  const [durationUnit, setDurationUnit] = useState<"sec" | "min" | "hr">("sec");
  const [fps, setFps] = useState<number>(24);
  const [res, setRes] = useState<"1280x720" | "1920x1080" | "960x540">("1280x720");
  const [engine, setEngine] = useState<"BLENDER_EEVEE" | "CYCLES">("BLENDER_EEVEE");
  const [cameraMotion, setCameraMotion] = useState("dolly_in");
  const [musicTrackId, setMusicTrackId] = useState("cinema_epic");
  const [estimate, setEstimate] = useState<DurationWorkloadEstimate | null>(null);

  const durationSecs = useMemo(() => {
    const v = Math.max(1, Number(durationVal) || 1);
    if (durationUnit === "hr") return v * 3600;
    if (durationUnit === "min") return v * 60;
    return v;
  }, [durationVal, durationUnit]);

  const [width, height] = useMemo(() => {
    const [w, h] = res.split("x").map(Number);
    return [w || 1280, h || 720];
  }, [res]);

  const loadAll = async () => {
    try {
      const [jList, bStat, qaList] = await Promise.all([
        api.atelierProductionJobsList(50),
        api.atelierBlenderStatus().catch(() => null),
        api.atelierQaIssuesList().catch(() => []),
      ]);
      setJobs(jList);
      if (bStat) setBlender(bStat);
      setIssues(qaList);
      if (!selectedJobId && jList.length > 0) {
        setSelectedJobId(jList[0].id);
      }
    } catch {}
  };

  useEffect(() => {
    loadAll();
    let unlisten: (() => void) | null = null;
    api
      .onProductionJobUpdated((updated) => {
        setJobs((prev) => {
          const idx = prev.findIndex((j) => j.id === updated.id);
          if (idx >= 0) {
            const copy = [...prev];
            copy[idx] = updated;
            return copy;
          }
          return [updated, ...prev];
        });
      })
      .then((fn) => {
        unlisten = fn;
      })
      .catch(() => {});
    return () => {
      if (unlisten) unlisten();
    };
  }, []);

  useEffect(() => {
    api
      .atelierCinemaEstimate(durationSecs, fps, width, height, engine)
      .then(setEstimate)
      .catch(() => {});
  }, [durationSecs, fps, width, height, engine]);

  useEffect(() => {
    if (!selectedJobId) return;
    api.atelierProductionTasksList(selectedJobId).then(setTasks).catch(() => setTasks([]));
  }, [selectedJobId, jobs]);

  const activeJobs = useMemo(
    () => jobs.filter((j) => !["completed", "failed", "cancelled"].includes(j.status)),
    [jobs],
  );
  const historyJobs = useMemo(
    () => jobs.filter((j) => ["completed", "failed", "cancelled"].includes(j.status)),
    [jobs],
  );
  const selectedJob = jobs.find((j) => j.id === selectedJobId) || jobs[0] || null;
  const selectedIssues = useMemo(
    () => (selectedJob ? issues.filter((i) => i.projectId === selectedJob.projectId || i.jobId === selectedJob.id) : issues),
    [issues, selectedJob],
  );

  const handleLaunchProduction = async () => {
    if (submitting) return;
    if (!title.trim()) {
      toast.error("Give your production a title.");
      return;
    }
    if (estimate?.requiresConfirmation) {
      const ok = window.confirm(
        `${estimate.advisory}\n\nProceed with checkpointed shot-by-shot rendering?`,
      );
      if (!ok) return;
    }
    setSubmitting(true);
    atelierSound.play("production_start");
    try {
      const out = await api.atelierCinemaRunProduction({
        title: title.trim(),
        brief: brief.trim(),
        characterName: "Marcus",
        durationSecs,
        fps,
        width,
        height,
        engine,
        cameraMotion,
        focalLengthMm: 38,
        musicTrackId,
        idempotencyKey: `cinema_${title.trim().toLowerCase().replace(/\W+/g, "_")}_${durationSecs}_${res}_${Date.now()}`,
      });
      setSelectedJobId(out.job.id);
      await loadAll();
      atelierSound.play("production_complete");
      toast.success(
        out.correctionApplied
          ? `Production complete (Visual QA auto-corrected & verified): ${out.mediaValidation.summary}`
          : `Production complete: ${out.mediaValidation.summary}`,
      );
    } catch (e) {
      atelierSound.play("error");
      toast.error(String(e));
    } finally {
      setSubmitting(false);
    }
  };

  const handleSetStatus = async (job: ProductionJobRecord, nextStatus: string) => {
    if (nextStatus === "cancelled") {
      if (!window.confirm(`Cancel production "${job.title}"? Rendered frame checkpoints stay safely on disk.`)) {
        return;
      }
    }
    try {
      await api.atelierProductionJobSetStatus(
        job.id,
        nextStatus,
        nextStatus === "paused" ? "Paused by user" : nextStatus === "cancelled" ? "Cancelled by user" : "Resumed",
      );
      atelierSound.play("click");
      loadAll();
    } catch (e) {
      toast.error(String(e));
    }
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-[22px] font-semibold tracking-tight" style={{ color: "var(--text)" }}>
            Active Productions &amp; Blender Cinema Engine
          </h1>
          <p className="text-[13px] mt-1" style={{ color: "var(--text-secondary)" }}>
            Persistent DAG productions rendered through supervised Blender IPC, inspected by Continuous Visual QA, and verified via FFmpeg decode.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setShowHistory((v) => !v)}
            className="inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-[12.5px] font-medium border"
            style={{
              backgroundColor: showHistory ? "var(--accent-soft)" : "var(--surface)",
              borderColor: showHistory ? "var(--accent-border)" : "var(--border)",
              color: showHistory ? "var(--accent)" : "var(--text)",
            }}
          >
            <History className="h-3.5 w-3.5" />
            <span>History ({historyJobs.length})</span>
          </button>
          <button
            type="button"
            onClick={loadAll}
            className="inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-[12.5px] font-medium border"
            style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)", color: "var(--text)" }}
          >
            <RefreshCw className="h-3.5 w-3.5" />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {/* Supervised Blender 5.2 Bridge Status + Unrestricted Cinema Launcher */}
      <div
        className="rounded-2xl border p-5 space-y-4"
        style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <Box className="h-5 w-5" style={{ color: "var(--accent)" }} />
            <div>
              <div className="text-[14px] font-semibold" style={{ color: "var(--text)" }}>
                Launch Genuine 3D Blender Production (Unrestricted Custom Duration)
              </div>
              <div className="text-[12px]" style={{ color: "var(--text-secondary)" }}>
                {blender?.installed
                  ? `Detected ${blender.version} · IPC Bridge ${blender.running ? `connected on 127.0.0.1:${blender.port}` : "ready on demand"}`
                  : "Blender not detected on this PC — install Blender LTS to enable genuine 3D rendering."}
              </div>
            </div>
          </div>
          {estimate && (
            <div
              className="rounded-xl px-3 py-1.5 text-[11.5px] font-mono border"
              style={{
                backgroundColor: estimate.requiresConfirmation ? "var(--warn-soft)" : "var(--surface-muted)",
                borderColor: "var(--border)",
                color: "var(--text)",
              }}
            >
              {estimate.totalFrames.toLocaleString()} frames · {estimate.shotCount} shot(s) · ~
              {estimate.estimatedFrameCacheMb > 1024
                ? `${(estimate.estimatedFrameCacheMb / 1024).toFixed(1)} GB`
                : `${Math.round(estimate.estimatedFrameCacheMb)} MB`}{" "}
              cache
            </div>
          )}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-3.5">
          <label className="lg:col-span-4 space-y-1 text-[12px]">
            <span style={{ color: "var(--text-secondary)" }}>Production Title</span>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full rounded-lg px-3 py-2 border text-[13px]"
              style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
            />
          </label>
          <label className="lg:col-span-8 space-y-1 text-[12px]">
            <span style={{ color: "var(--text-secondary)" }}>Creative Brief</span>
            <input
              type="text"
              value={brief}
              onChange={(e) => setBrief(e.target.value)}
              className="w-full rounded-lg px-3 py-2 border text-[13px]"
              style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
            />
          </label>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-6 gap-3">
          <label className="space-y-1 text-[11.5px]">
            <span style={{ color: "var(--text-secondary)" }}>Custom Duration</span>
            <div className="flex gap-1">
              <input
                type="number"
                min={1}
                max={43200}
                value={durationVal}
                onChange={(e) => setDurationVal(Number(e.target.value))}
                className="w-full rounded-lg px-2.5 py-1.5 border text-[12.5px] font-mono"
                style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
              />
              <select
                value={durationUnit}
                onChange={(e) => setDurationUnit(e.target.value as "sec" | "min" | "hr")}
                className="rounded-lg px-2 py-1.5 border text-[12px]"
                style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
              >
                <option value="sec">sec</option>
                <option value="min">min</option>
                <option value="hr">hr</option>
              </select>
            </div>
          </label>

          <label className="space-y-1 text-[11.5px]">
            <span style={{ color: "var(--text-secondary)" }}>Frame Rate</span>
            <select
              value={fps}
              onChange={(e) => setFps(Number(e.target.value))}
              className="w-full rounded-lg px-2.5 py-1.5 border text-[12.5px]"
              style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
            >
              <option value={24}>24 fps (Cinema)</option>
              <option value={30}>30 fps</option>
              <option value={60}>60 fps</option>
            </select>
          </label>

          <label className="space-y-1 text-[11.5px]">
            <span style={{ color: "var(--text-secondary)" }}>Resolution</span>
            <select
              value={res}
              onChange={(e) => setRes(e.target.value as "1280x720" | "1920x1080" | "960x540")}
              className="w-full rounded-lg px-2.5 py-1.5 border text-[12.5px]"
              style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
            >
              <option value="960x540">540p Preview</option>
              <option value="1280x720">720p HD</option>
              <option value="1920x1080">1080p Full HD</option>
            </select>
          </label>

          <label className="space-y-1 text-[11.5px]">
            <span style={{ color: "var(--text-secondary)" }}>Render Engine</span>
            <select
              value={engine}
              onChange={(e) => setEngine(e.target.value as "BLENDER_EEVEE" | "CYCLES")}
              className="w-full rounded-lg px-2.5 py-1.5 border text-[12.5px]"
              style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
            >
              <option value="BLENDER_EEVEE">Blender EEVEE</option>
              <option value="CYCLES">Cycles Raytrace</option>
            </select>
          </label>

          <label className="space-y-1 text-[11.5px]">
            <span style={{ color: "var(--text-secondary)" }}>Camera Path</span>
            <select
              value={cameraMotion}
              onChange={(e) => setCameraMotion(e.target.value)}
              className="w-full rounded-lg px-2.5 py-1.5 border text-[12.5px]"
              style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
            >
              <option value="dolly_in">Dolly In</option>
              <option value="dolly_out">Dolly Out</option>
              <option value="orbit_left">Orbit Left</option>
              <option value="orbit_right">Orbit Right</option>
              <option value="crane_up">Crane Up</option>
              <option value="locked_off">Locked Off</option>
            </select>
          </label>

          <label className="space-y-1 text-[11.5px]">
            <span style={{ color: "var(--text-secondary)" }}>Score / Ambience</span>
            <select
              value={musicTrackId}
              onChange={(e) => setMusicTrackId(e.target.value)}
              className="w-full rounded-lg px-2.5 py-1.5 border text-[12.5px]"
              style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)", color: "var(--text)" }}
            >
              <option value="cinema_epic">Cinema Epic</option>
              <option value="ambient_horizon">Ambient Horizon</option>
              <option value="lofi_coffee">Lo-Fi Rhodes</option>
              <option value="noir_rain">Noir Rain</option>
            </select>
          </label>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
          <div className="text-[12px]" style={{ color: "var(--text-muted)" }}>
            {estimate?.advisory || "All workspace overlays & AI cursors are strictly excluded from exported film frames."}
          </div>
          <button
            type="button"
            disabled={submitting || !blender?.installed}
            onClick={handleLaunchProduction}
            className="inline-flex items-center gap-2 rounded-xl px-5 py-2.5 text-[13px] font-semibold disabled:opacity-50"
            style={{ backgroundColor: "var(--accent)", color: "#ffffff" }}
          >
            <Clapperboard className="h-4 w-4" />
            <span>{submitting ? "Production In Progress..." : "Start Genuine 3D Production"}</span>
          </button>
        </div>
      </div>

      {/* Large Active Production Cards */}
      <div className="space-y-3">
        <h2 className="text-[14px] font-semibold" style={{ color: "var(--text)" }}>
          {showHistory ? `Production History (${historyJobs.length})` : `Active Productions (${activeJobs.length})`}
        </h2>
        {(showHistory ? historyJobs : activeJobs.length > 0 ? activeJobs : jobs.slice(0, 4)).length === 0 ? (
          <div
            className="rounded-2xl border p-10 text-center space-y-1.5"
            style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
          >
            <Film className="h-7 w-7 mx-auto opacity-40" style={{ color: "var(--text-muted)" }} />
            <div className="text-[13.5px] font-medium" style={{ color: "var(--text)" }}>
              No active productions yet
            </div>
            <p className="text-[12px]" style={{ color: "var(--text-muted)" }}>
              Start a 3D production above to watch real Blender frames, DAG crew tasks, and Continuous Visual QA reports live.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {(showHistory ? historyJobs : activeJobs.length > 0 ? activeJobs : jobs.slice(0, 4)).map((job) => {
              const selected = selectedJob?.id === job.id;
              return (
                <div
                  key={job.id}
                  onClick={() => setSelectedJobId(job.id)}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") setSelectedJobId(job.id);
                  }}
                  className="rounded-2xl border overflow-hidden cursor-pointer transition-colors"
                  style={{
                    backgroundColor: "var(--surface)",
                    borderColor: selected ? "var(--accent-border)" : "var(--border)",
                  }}
                >
                  <div className="grid grid-cols-12">
                    <div
                      className="col-span-5 relative min-h-[150px] flex items-center justify-center overflow-hidden"
                      style={{ backgroundColor: "var(--inset)" }}
                    >
                      {job.previewPath ? (
                        <img
                          src={convertFileSrc(job.previewPath)}
                          alt={job.title}
                          className="w-full h-full object-cover"
                        />
                      ) : (
                        <Film className="h-8 w-8 opacity-30" style={{ color: "var(--text-muted)" }} />
                      )}
                      <span
                        className="absolute top-2 left-2 rounded-md px-2 py-0.5 text-[10.5px] font-semibold uppercase"
                        style={{ backgroundColor: "rgba(11,13,17,0.78)", color: "#ffffff" }}
                      >
                        {job.status}
                      </span>
                    </div>
                    <div className="col-span-7 p-4 flex flex-col justify-between gap-2.5">
                      <div>
                        <div className="text-[14px] font-semibold truncate" style={{ color: "var(--text)" }}>
                          {job.title}
                        </div>
                        <div className="text-[11.5px] mt-0.5 line-clamp-2" style={{ color: "var(--text-secondary)" }}>
                          {job.phaseLabel}
                        </div>
                      </div>
                      <div className="space-y-1.5">
                        <div className="flex items-center justify-between text-[11px] font-mono" style={{ color: "var(--text-muted)" }}>
                          <span>
                            {job.resolution} · {job.fps}fps · {job.durationSecs}s
                          </span>
                          <span>
                            {job.progressMeasured !== null
                              ? `${Math.round(job.progressMeasured)}% (${job.completedUnits}/${job.totalUnits})`
                              : "Working"}
                          </span>
                        </div>
                        <div className="h-1.5 rounded-full overflow-hidden" style={{ backgroundColor: "var(--surface-muted)" }}>
                          <div
                            className="h-full rounded-full transition-all duration-300"
                            style={{
                              width: `${Math.min(100, Math.max(4, job.progressMeasured ?? 25))}%`,
                              backgroundColor: "var(--accent)",
                            }}
                          />
                        </div>
                      </div>
                      <div className="flex items-center gap-1.5 pt-1" onClick={(e) => e.stopPropagation()}>
                        {job.status !== "completed" && job.status !== "cancelled" && (
                          <>
                            <button
                              type="button"
                              onClick={() => handleSetStatus(job, job.status === "paused" ? "queued" : "paused")}
                              className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11px] border"
                              style={{ borderColor: "var(--border)", color: "var(--text)" }}
                            >
                              {job.status === "paused" ? <Play className="h-3 w-3" /> : <Pause className="h-3 w-3" />}
                              <span>{job.status === "paused" ? "Resume" : "Pause"}</span>
                            </button>
                            <button
                              type="button"
                              onClick={() => handleSetStatus(job, "cancelled")}
                              className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11px] border"
                              style={{ borderColor: "var(--border)", color: "var(--text-secondary)" }}
                            >
                              <XCircle className="h-3 w-3" />
                              <span>Cancel</span>
                            </button>
                          </>
                        )}
                        {job.outputPath && job.status === "completed" && (
                          <>
                            <button
                              type="button"
                              onClick={() => api.atelierOpenFolder(job.outputPath).catch(() => {})}
                              className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11px] border"
                              style={{ borderColor: "var(--border)", color: "var(--text)" }}
                            >
                              <FolderOpen className="h-3 w-3" />
                              <span>Folder</span>
                            </button>
                            {onOpenEditor && (
                              <button
                                type="button"
                                onClick={onOpenEditor}
                                className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11px] font-medium"
                                style={{ backgroundColor: "var(--accent)", color: "#ffffff" }}
                              >
                                <ExternalLink className="h-3 w-3" />
                                <span>Open Editor</span>
                              </button>
                            )}
                          </>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Selected Production Inspector: Video Playback + DAG Tasks + Continuous Visual QA Register */}
      {selectedJob && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <div
            className="lg:col-span-6 rounded-2xl border p-4 space-y-3"
            style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
          >
            <div className="flex items-center justify-between">
              <div className="text-[13.5px] font-semibold" style={{ color: "var(--text)" }}>
                Verified Output &amp; Task DAG ({tasks.length})
              </div>
              <span className="text-[11px] font-mono" style={{ color: "var(--text-muted)" }}>
                {selectedJob.engine}
              </span>
            </div>
            {selectedJob.status === "completed" && selectedJob.outputPath ? (
              <video
                key={selectedJob.outputPath}
                src={convertFileSrc(selectedJob.outputPath)}
                controls
                className="w-full rounded-xl border aspect-video bg-black"
                style={{ borderColor: "var(--border)" }}
              />
            ) : selectedJob.previewPath ? (
              <img
                src={convertFileSrc(selectedJob.previewPath)}
                alt="Blender viewport"
                className="w-full rounded-xl border aspect-video object-cover"
                style={{ borderColor: "var(--border)" }}
              />
            ) : null}

            <div className="space-y-1.5">
              {tasks.map((t) => (
                <div
                  key={t.id}
                  className="rounded-lg px-3 py-2 border flex items-center justify-between gap-2 text-[12px]"
                  style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)" }}
                >
                  <div className="min-w-0">
                    <div className="font-medium truncate" style={{ color: "var(--text)" }}>
                      {t.name}
                    </div>
                    <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                      {t.role} · lease: {t.leaseOwner || "unassigned"} · retries: {t.retryCount}/{t.maxRetries}
                    </div>
                  </div>
                  <span
                    className="rounded-md px-2 py-0.5 text-[10.5px] font-semibold shrink-0"
                    style={{
                      backgroundColor: t.status === "completed" ? "var(--success-soft)" : "var(--surface-muted)",
                      color: t.status === "completed" ? "var(--accent)" : "var(--text-secondary)",
                    }}
                  >
                    {t.status}
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div
            className="lg:col-span-6 rounded-2xl border p-4 space-y-3"
            style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-[13.5px] font-semibold" style={{ color: "var(--text)" }}>
                <ShieldCheck className="h-4 w-4" style={{ color: "var(--accent)" }} />
                <span>Continuous Visual QA Issue Register ({selectedIssues.length})</span>
              </div>
            </div>
            {selectedIssues.length === 0 ? (
              <div className="py-10 text-center space-y-1">
                <CheckCircle2 className="h-6 w-6 mx-auto" style={{ color: "var(--accent)" }} />
                <div className="text-[13px] font-medium" style={{ color: "var(--text)" }}>
                  Zero open Visual QA defects
                </div>
                <p className="text-[12px]" style={{ color: "var(--text-muted)" }}>
                  All rendered frames checked for exposure, contrast, resolution, and file integrity.
                </p>
              </div>
            ) : (
              <div className="space-y-2 max-h-[420px] overflow-y-auto">
                {selectedIssues.map((iss) => (
                  <div
                    key={iss.id}
                    className="rounded-xl p-3 border space-y-1.5"
                    style={{ backgroundColor: "var(--surface-elevated)", borderColor: "var(--border)" }}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-1.5 text-[12px] font-semibold" style={{ color: "var(--text)" }}>
                        <AlertTriangle className="h-3.5 w-3.5 text-amber-500" />
                        <span>
                          {iss.id} · {iss.frameRange}
                        </span>
                      </div>
                      <span
                        className="rounded px-2 py-0.5 text-[10.5px] font-semibold uppercase"
                        style={{
                          backgroundColor: iss.state === "verified" ? "var(--success-soft)" : "var(--warn-soft)",
                          color: iss.state === "verified" ? "var(--accent)" : "#d97706",
                        }}
                      >
                        {iss.state}
                      </span>
                    </div>
                    <p className="text-[12px]" style={{ color: "var(--text-secondary)" }}>
                      {iss.description}
                    </p>
                    <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                      Assigned: <strong>{iss.assignedCrew}</strong> · Fix: {iss.proposedFix}
                    </div>
                    {iss.verificationNote && (
                      <div
                        className="text-[11px] rounded-md px-2 py-1"
                        style={{ backgroundColor: "var(--success-soft)", color: "var(--accent)" }}
                      >
                        {iss.verificationNote}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
