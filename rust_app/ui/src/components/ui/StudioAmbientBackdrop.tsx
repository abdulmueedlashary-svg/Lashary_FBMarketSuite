import { useEffect, useRef } from "react";

/**
 * Architectural Studio Ambient Lighting (`StudioAmbientBackdrop`).
 *
 * Calibrated physical desktop-studio lighting — NOT generic AI neon-blob gradients:
 * 1. Soft overhead studio skylight cone (`studio-skylight`) with calibrated deep-emerald
 *    architectural bounce and neutral cool-slate counterweight.
 * 2. Ultra-fine architectural drafting grid (`studio-grid-veil`) revealed ONLY inside the
 *    upper light pool (radially masked out to zero below so 80% of the canvas stays calm).
 * 3. Smooth spring-interpolated pointer studio lamp (`--spot-x`, `--spot-y`) using RAF
 *    without React re-renders (0% CPU when idle, automatically paused for reduced-motion).
 */
export function StudioAmbientBackdrop() {
  const layerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = layerRef.current;
    if (!el) return;
    if (
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches
    ) {
      return;
    }

    let targetX = 0.56;
    let targetY = 0.16;
    let curX = targetX;
    let curY = targetY;
    let rafId = 0;

    const tick = () => {
      const dx = targetX - curX;
      const dy = targetY - curY;
      curX += dx * 0.085;
      curY += dy * 0.085;
      el.style.setProperty("--spot-x", `${(curX * 100).toFixed(2)}%`);
      el.style.setProperty("--spot-y", `${(curY * 100).toFixed(2)}%`);
      if (Math.abs(dx) > 0.0012 || Math.abs(dy) > 0.0012) {
        rafId = window.requestAnimationFrame(tick);
      } else {
        rafId = 0;
      }
    };

    const onMove = (e: PointerEvent) => {
      const w = window.innerWidth || 1;
      const h = window.innerHeight || 1;
      targetX = Math.max(0.05, Math.min(0.95, e.clientX / w));
      targetY = Math.max(0.04, Math.min(0.92, e.clientY / h));
      if (!rafId) {
        rafId = window.requestAnimationFrame(tick);
      }
    };

    window.addEventListener("pointermove", onMove, { passive: true });
    return () => {
      window.removeEventListener("pointermove", onMove);
      if (rafId) window.cancelAnimationFrame(rafId);
    };
  }, []);

  return (
    <div
      ref={layerRef}
      aria-hidden="true"
      className="studio-ambient-backdrop pointer-events-none fixed inset-0 z-0 overflow-hidden select-none"
    >
      {/* Layer 1: Calibrated Overhead Softbox & Architectural Emerald Bounce */}
      <div className="studio-skylight" />
      {/* Layer 2: Masked Fine Drafting Grid Caught Only Inside the Upper Light Pool */}
      <div className="studio-grid-veil" />
      {/* Layer 3: Subtle Spring-Damped Interactive Studio Lamp */}
      <div className="studio-pointer-lamp" />
      {/* Layer 4: Optical Rim Specular Arc at Top Edge */}
      <div className="studio-top-caustic" />
    </div>
  );
}
