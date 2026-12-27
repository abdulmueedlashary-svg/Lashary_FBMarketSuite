import { useEffect, useMemo, useState } from "react";
import { listen } from "@tauri-apps/api/event";
import type { CursorActor } from "../components/AgentCursorStage";
import type { SwarmCursorEvent } from "../ipc";

export interface CursorDisplayPreferences {
  visible: boolean;
  showLabels: boolean;
  size: "sm" | "md" | "lg";
}

export function loadCursorPrefs(): CursorDisplayPreferences {
  try {
    const raw = localStorage.getItem("md_atelier_cursor_prefs");
    if (raw) {
      const p = JSON.parse(raw);
      return {
        visible: p.visible !== false,
        showLabels: p.showLabels !== false,
        size: p.size === "sm" || p.size === "lg" ? p.size : "md",
      };
    }
  } catch {}
  return { visible: true, showLabels: true, size: "md" };
}

export function saveCursorPrefs(next: CursorDisplayPreferences) {
  try {
    localStorage.setItem("md_atelier_cursor_prefs", JSON.stringify(next));
  } catch {}
}

/**
 * MarketDesk v2.7 Atelier — Honest Event-Driven AI Activity Cursors.
 *
 * Strictly renders cursors from genuine Rust backend `swarm://cursor` events
 * emitted by active tasks (Blender scene build, frame render, Visual QA inspection,
 * FFmpeg assembly, or active Aria tool turns).
 *
 * ZERO fake sine-wave intervals and ZERO invented worker thoughts when idle.
 */
export function useStudioAgentSwarm(opts: {
  enabled: boolean;
  active?: boolean;
  desiredCount?: number;
  topic?: string;
  presetName?: string;
  musicName?: string;
  surface?: string;
}) {
  const { enabled, surface = "creator_studio" } = opts;
  const [rustCursors, setRustCursors] = useState<Record<string, SwarmCursorEvent & { receivedAt: number }>>({});

  useEffect(() => {
    if (!enabled) {
      setRustCursors({});
      return;
    }
    let unlisten: (() => void) | null = null;
    listen<SwarmCursorEvent>("swarm://cursor", (ev) => {
      const p = ev.payload;
      if (!p?.agentName) return;
      if (surface && p.surface && p.surface !== surface) return;
      setRustCursors((prev) => {
        if (!p.active) {
          const next = { ...prev };
          delete next[p.agentName];
          return next;
        }
        return { ...prev, [p.agentName]: { ...p, receivedAt: Date.now() } };
      });
    })
      .then((fn) => {
        unlisten = fn;
      })
      .catch(() => {});

    // Automatically expire stale cursor events after 45s without a heartbeat so stuck cursors never linger.
    const sweep = window.setInterval(() => {
      const now = Date.now();
      setRustCursors((prev) => {
        let changed = false;
        const next: typeof prev = {};
        for (const [k, v] of Object.entries(prev)) {
          if (now - v.receivedAt < 45_000) {
            next[k] = v;
          } else {
            changed = true;
          }
        }
        return changed ? next : prev;
      });
    }, 5000);

    return () => {
      if (unlisten) unlisten();
      window.clearInterval(sweep);
    };
  }, [enabled, surface]);

  const cursors: CursorActor[] = useMemo(() => {
    const prefs = loadCursorPrefs();
    if (!enabled || !prefs.visible) return [];
    return Object.values(rustCursors)
      .filter((r) => r.active)
      .map((r) => ({
        agentName: r.agentName,
        color: r.color || "#10B981",
        x: Math.max(0.06, Math.min(0.92, r.x)),
        y: Math.max(0.08, Math.min(0.88, r.y)),
        thinking: Boolean(r.thinking),
        stepText: prefs.showLabels ? r.stepText : "",
        active: true,
        backupPromoted: Boolean(r.backupPromoted),
      }));
  }, [enabled, rustCursors]);

  return {
    cursors,
    agentCount: cursors.length,
  };
}
