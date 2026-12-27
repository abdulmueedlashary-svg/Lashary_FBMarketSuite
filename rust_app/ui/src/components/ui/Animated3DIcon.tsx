import { useState } from "react";

export type Studio3DIconKind =
  | "aria"
  | "studio"
  | "desktop"
  | "listings"
  | "analytics"
  | "shield";

interface Animated3DIconProps {
  kind: Studio3DIconKind;
  size?: number;
  className?: string;
}

/**
 * Tactile Matte-3D Sculpted Studio Icons (6 variants).
 * Built with brushed titanium / anodized emerald layered SVG geometry + smooth CSS 3D hover tilt
 * (`perspective(420px) rotateX/Y`) — zero neon glow slop, 0% idle GPU!
 */
export function Animated3DIcon({ kind, size = 40, className = "" }: Animated3DIconProps) {
  const [tilt, setTilt] = useState({ rx: 0, ry: 0, hover: false });

  const handleMove = (e: React.MouseEvent<HTMLDivElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    const nx = (e.clientX - r.left) / r.width - 0.5;
    const ny = (e.clientY - r.top) / r.height - 0.5;
    setTilt({ rx: -ny * 14, ry: nx * 16, hover: true });
  };

  return (
    <div
      onMouseMove={handleMove}
      onMouseLeave={() => setTilt({ rx: 0, ry: 0, hover: false })}
      className={`inline-flex items-center justify-center shrink-0 select-none ${className}`}
      style={{
        width: size,
        height: size,
        perspective: "420px",
      }}
      aria-hidden="true"
    >
      <div
        className="w-full h-full flex items-center justify-center rounded-xl border border-[var(--border-strong)]"
        style={{
          background:
            "linear-gradient(155deg, var(--surface-elevated) 0%, var(--surface-muted) 100%)",
          boxShadow: tilt.hover
            ? "inset 0 1px 0 rgba(255,255,255,0.22), 0 8px 18px -6px rgba(0,0,0,0.38)"
            : "inset 0 1px 0 rgba(255,255,255,0.14), 0 3px 8px -3px rgba(0,0,0,0.26)",
          transform: `rotateX(${tilt.rx}deg) rotateY(${tilt.ry}deg) translateZ(${tilt.hover ? 4 : 0}px)`,
          transition: tilt.hover
            ? "transform 90ms ease-out, box-shadow 180ms ease"
            : "transform 340ms cubic-bezier(0.22, 1, 0.36, 1), box-shadow 220ms ease",
          transformStyle: "preserve-3d",
        }}
      >
        <svg
          width={Math.round(size * 0.62)}
          height={Math.round(size * 0.62)}
          viewBox="0 0 32 32"
          fill="none"
        >
          <defs>
            <linearGradient id={`md3d_metal_${kind}`} x1="4" y1="3" x2="28" y2="29" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#e2e8f0" />
              <stop offset="55%" stopColor="#94a3b8" />
              <stop offset="100%" stopColor="#475569" />
            </linearGradient>
            <linearGradient id={`md3d_em_${kind}`} x1="5" y1="4" x2="27" y2="28" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#34d399" />
              <stop offset="100%" stopColor="#047857" />
            </linearGradient>
          </defs>

          {kind === "aria" && (
            <g>
              {/* Isometric brushed crystal prism + emerald voice core */}
              <polygon points="16,3 28,10 16,17 4,10" fill={`url(#md3d_metal_${kind})`} opacity="0.92" />
              <polygon points="4,10 16,17 16,29 4,22" fill="#334155" />
              <polygon points="28,10 16,17 16,29 28,22" fill={`url(#md3d_em_${kind})`} />
              <circle cx="16" cy="10" r="2.6" fill="#ffffff" opacity="0.9" />
            </g>
          )}

          {kind === "studio" && (
            <g>
              {/* Layered 3D clapper/film frame + emerald play wedge */}
              <rect x="3" y="7" width="26" height="19" rx="4" fill="#1e293b" stroke={`url(#md3d_metal_${kind})`} strokeWidth="1.5" />
              <rect x="6" y="4" width="20" height="4" rx="1.5" fill={`url(#md3d_metal_${kind})`} />
              <path d="M13 12.2L21.5 16.5L13 20.8V12.2Z" fill={`url(#md3d_em_${kind})`} />
            </g>
          )}

          {kind === "desktop" && (
            <g>
              {/* Matte studio monitor + deterministic cursor node */}
              <rect x="3" y="5" width="26" height="17" rx="3.5" fill="#1e293b" stroke={`url(#md3d_metal_${kind})`} strokeWidth="1.5" />
              <rect x="11" y="25" width="10" height="2.6" rx="1.3" fill={`url(#md3d_metal_${kind})`} />
              <rect x="7" y="9" width="9" height="4" rx="1.2" fill={`url(#md3d_em_${kind})`} opacity="0.88" />
              <path d="M19 12L25 14.5L21.8 15.8L20.5 19L19 12Z" fill="#f8fafc" />
            </g>
          )}

          {kind === "listings" && (
            <g>
              {/* Stacked isometric cards */}
              <rect x="6" y="12" width="21" height="15" rx="3" fill="#334155" />
              <rect x="4" y="6" width="21" height="15" rx="3" fill="#1e293b" stroke={`url(#md3d_metal_${kind})`} strokeWidth="1.4" />
              <rect x="8" y="10" width="8" height="3" rx="1.2" fill={`url(#md3d_em_${kind})`} />
              <rect x="8" y="15" width="13" height="2" rx="1" fill="#94a3b8" opacity="0.7" />
            </g>
          )}

          {kind === "analytics" && (
            <g>
              {/* Sculpted rising bar columns */}
              <rect x="5" y="18" width="5" height="10" rx="1.5" fill="#475569" />
              <rect x="13.5" y="12" width="5" height="16" rx="1.5" fill={`url(#md3d_metal_${kind})`} />
              <rect x="22" y="5" width="5" height="23" rx="1.5" fill={`url(#md3d_em_${kind})`} />
            </g>
          )}

          {kind === "shield" && (
            <g>
              {/* Machined titanium security crest */}
              <path
                d="M16 3L26 7V15.5C26 22 21.5 26.8 16 29C10.5 26.8 6 22 6 15.5V7L16 3Z"
                fill="#1e293b"
                stroke={`url(#md3d_metal_${kind})`}
                strokeWidth="1.5"
              />
              <path
                d="M11.5 15.8L14.7 19L21 12.2"
                stroke={`url(#md3d_em_${kind})`}
                strokeWidth="2.4"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </g>
          )}
        </svg>
      </div>
    </div>
  );
}
