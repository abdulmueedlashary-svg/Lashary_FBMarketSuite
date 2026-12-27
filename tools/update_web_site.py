"""Update web/product_site/ with v2.0 features, live screenshot showcase, and download CTAs."""

from pathlib import Path

SITE_DIR = Path("G:/Saas Softwares/Lashary_FBMarketSuite/web/product_site")
CSS_PATH = SITE_DIR / "css" / "styles.css"
HTML_PATH = SITE_DIR / "index.html"
JS_PATH = SITE_DIR / "js" / "main.js"

# 1. Update CSS
css_content = CSS_PATH.read_text(encoding="utf-8")

showcase_css = """
/* =============================================================
   OmniSeller v2.0 Live UI Showcase & Download Banner Styles
   ============================================================= */

.showcase-container {
  max-width: 1200px;
  margin: 0 auto;
}

.showcase-tabs {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 32px;
}

.showcase-tab-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 10px 20px;
  border-radius: var(--radius-full);
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  color: var(--text-secondary);
  font-size: 13.5px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
}

.showcase-tab-btn:hover {
  border-color: rgba(255, 255, 255, 0.25);
  color: #FFFFFF;
}

.showcase-tab-btn.active {
  background: rgba(240, 106, 56, 0.15);
  border-color: #F06A38;
  color: #F06A38;
  box-shadow: 0 0 20px rgba(240, 106, 56, 0.25);
}

.showcase-window {
  background: #0D0E12;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  overflow: hidden;
  box-shadow: 0 24px 64px rgba(0, 0, 0, 0.8), 0 0 0 1px rgba(255, 255, 255, 0.05);
  transition: border-color 0.3s ease;
}

.showcase-window:hover {
  border-color: rgba(240, 106, 56, 0.4);
}

.showcase-titlebar {
  background: #14171E;
  border-bottom: 1px solid #222631;
  padding: 12px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.showcase-window-dots {
  display: flex;
  align-items: center;
  gap: 8px;
}

.showcase-dot {
  width: 11px;
  height: 11px;
  border-radius: 50%;
}

.dot-red { background: #EF4444; }
.dot-yellow { background: #F59E0B; }
.dot-green { background: #10B981; }

.showcase-window-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
  font-family: var(--font-mono);
}

.showcase-pane {
  display: none;
  animation: fadeIn 0.25s ease forwards;
}

.showcase-pane.active {
  display: block;
}

.showcase-img {
  width: 100%;
  height: auto;
  display: block;
}

.showcase-caption {
  padding: 18px 24px;
  background: #14171E;
  border-top: 1px solid #222631;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
}

.showcase-caption-text {
  font-size: 14px;
  color: var(--text-secondary);
}

.showcase-caption-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
  font-weight: 700;
  padding: 4px 10px;
  border-radius: var(--radius-full);
  background: rgba(240, 106, 56, 0.12);
  color: #F06A38;
  border: 1px solid rgba(240, 106, 56, 0.3);
}

/* Download CTA Banner */
.download-banner-card {
  background: linear-gradient(135deg, rgba(20, 23, 30, 0.95) 0%, rgba(13, 14, 18, 0.98) 100%);
  border: 1px solid rgba(240, 106, 56, 0.35);
  border-radius: var(--radius-lg);
  padding: 40px;
  text-align: center;
  box-shadow: 0 16px 48px rgba(0, 0, 0, 0.6), 0 0 32px rgba(240, 106, 56, 0.15);
  position: relative;
  overflow: hidden;
  margin: 60px 0;
}

.download-banner-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 2px;
  background: linear-gradient(90deg, transparent, #F06A38, transparent);
}

.download-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 4px 14px;
  border-radius: var(--radius-full);
  background: rgba(16, 185, 129, 0.12);
  color: #10B981;
  border: 1px solid rgba(16, 185, 129, 0.3);
  font-size: 12px;
  font-weight: 700;
  margin-bottom: 16px;
}

.download-banner-title {
  font-size: clamp(24px, 3.5vw, 36px);
  font-weight: 900;
  letter-spacing: -1px;
  margin-bottom: 12px;
  color: #FFFFFF;
}

.download-banner-desc {
  font-size: 15px;
  color: var(--text-secondary);
  max-width: 680px;
  margin: 0 auto 28px;
}

.download-specs-strip {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 20px;
  flex-wrap: wrap;
  font-size: 12.5px;
  color: var(--text-muted);
  margin-top: 20px;
}

.download-specs-strip span {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(6px); }
  to { opacity: 1; transform: translateY(0); }
}
"""

if ".showcase-container" not in css_content:
    css_content += "\n" + showcase_css
    CSS_PATH.write_text(css_content, encoding="utf-8")
    print("styles.css updated with showcase & download banner styles!")

# 2. Update JS with interactive tabs
js_content = JS_PATH.read_text(encoding="utf-8")
tab_js = """
// Showcase Tab Switching
document.querySelectorAll('.showcase-tab-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    const target = btn.getAttribute('data-target');
    if (!target) return;

    document.querySelectorAll('.showcase-tab-btn').forEach((b) => b.classList.remove('active'));
    document.querySelectorAll('.showcase-pane').forEach((p) => p.classList.remove('active'));

    btn.classList.add('active');
    const pane = document.getElementById(target);
    if (pane) pane.classList.add('active');
  });
});
"""

if "Showcase Tab Switching" not in js_content:
    js_content += "\n" + tab_js
    JS_PATH.write_text(js_content, encoding="utf-8")
    print("main.js updated with showcase tab switching logic!")

# 3. Update HTML
html_content = HTML_PATH.read_text(encoding="utf-8")

# Replace Hero section with enhanced copy, stats, and download CTA
old_hero_start = '<header class="hero">'
old_hero_end = '</header>'
hero_idx_start = html_content.find(old_hero_start)
hero_idx_end = html_content.find(old_hero_end) + len(old_hero_end)

new_hero = """<header class="hero">
    <div class="container">
      <div class="hero-pill">
        <span>⚡ OmniSeller v2.0 Production Release — 50x Thunder Blast Draft Engine</span>
      </div>
      <h1>
        The Universal <span class="gradient-text">Facebook Revenue OS</span>
      </h1>
      <p class="lead">
        Supercharged with <strong>50x Thunder Blast Draft Publishing</strong> (1 ID in ~1 minute), <strong>AI Video Studio</strong> with Veo 3 &amp; Omni Flash, <strong>Facebook Group Suite</strong> with Gemini Questionnaire Solver, and <strong>Realistic Voice Replies</strong> for Home Rentals (Voice-to-Voice Loop). Built with zero-detection sandboxing and bilingual Urdu &amp; English leasing agent personas.
      </p>

      <div class="hero-cta-group">
        <a href="#download" class="btn-primary" style="font-size: 15px; padding: 14px 28px; background: #F06A38; color: #FFFFFF;">
          <span>⚡ Download OmniSeller v2.0 (Windows x64)</span>
        </a>
        <a href="#pricing" class="btn-secondary" style="font-size: 15px; padding: 14px 28px;">
          <span>Start from $5 / mo (Rs. 1,600 PKR)</span>
        </a>
        <a href="https://wa.me/923347881924?text=I%20would%20like%20a%2024-Hour%20Free%20OmniSeller%20Demo" class="btn-secondary" style="font-size: 15px; padding: 14px 28px;" target="_blank" rel="noopener">
          <span>Claim 24h Free Demo</span>
        </a>
      </div>

      <div class="hero-stats-strip">
        <div class="stat-item">
          <span class="stat-number">50x Speed</span>
          <span class="stat-label">Thunder Blast (1 ID / Min)</span>
        </div>
        <div class="stat-item">
          <span class="stat-number">Veo 3 AI</span>
          <span class="stat-label">Video Studio &amp; Neural Voice</span>
        </div>
        <div class="stat-item">
          <span class="stat-number">Group Suite</span>
          <span class="stat-label">Gemini Solver &amp; 4h Bumps</span>
        </div>
        <div class="stat-item">
          <span class="stat-number">Rental Voice</span>
          <span class="stat-label">Voice-to-Voice Loop &amp; STT</span>
        </div>
      </div>
    </div>
  </header>"""

if hero_idx_start != -1 and hero_idx_end != -1:
    html_content = html_content[:hero_idx_start] + new_hero + html_content[hero_idx_end:]

# Add UI Showcase Section directly after Hero Section
showcase_html = """
  <!-- Interactive Live UI Showcase Section -->
  <section id="showcase" class="section" style="padding-top: 40px; padding-bottom: 60px;">
    <div class="container showcase-container">
      <div class="section-header" style="margin-bottom: 36px;">
        <div class="section-tag" style="color: #F06A38;">Live Production Interface</div>
        <h2 class="section-title">Engineered for Relentless Commercial Velocity</h2>
        <p class="section-desc">Inspect OmniSeller v2.0 in action. Solid dark Apple/Linear UI, real-time hardware telemetry, Veo 3 video creation, group automation, and voice-to-voice leasing agents.</p>
      </div>

      <div class="showcase-tabs">
        <button type="button" class="showcase-tab-btn active" data-target="pane-telemetry">
          <span>⚡ Command Center &amp; Telemetry</span>
        </button>
        <button type="button" class="showcase-tab-btn" data-target="pane-video">
          <span>🎬 AI Video Studio (Veo 3)</span>
        </button>
        <button type="button" class="showcase-tab-btn" data-target="pane-groups">
          <span>👥 Facebook Group Suite</span>
        </button>
        <button type="button" class="showcase-tab-btn" data-target="pane-voice">
          <span>🎙️ Rental Voice &amp; STT Loop</span>
        </button>
      </div>

      <div class="showcase-window">
        <div class="showcase-titlebar">
          <div class="showcase-window-dots">
            <div class="showcase-dot dot-red"></div>
            <div class="showcase-dot dot-yellow"></div>
            <div class="showcase-dot dot-green"></div>
          </div>
          <div class="showcase-window-title">OmniSeller v2.0 — Production Fleet Console</div>
          <div style="font-size: 11px; color: #10B981; font-weight: 700;">● 60 FPS SOLID DARK</div>
        </div>

        <!-- Pane 1: Telemetry Dashboard -->
        <div class="showcase-pane active" id="pane-telemetry">
          <img src="assets/telemetry_dashboard_dark.png" alt="OmniSeller v2.0 Command Center and Hardware Telemetry" class="showcase-img" />
          <div class="showcase-caption">
            <div class="showcase-caption-text">
              <strong>Hardware &amp; Subsystem Telemetry:</strong> Real-time 50x Thunder Blast Draft velocity (1 ID in ~1 minute), 180 MB RAM footprint, zero-stutter direct DOM dispatch, and residential SOCKS5 health monitoring.
            </div>
            <div class="showcase-caption-badge">50x THUNDER BLAST ACTIVE</div>
          </div>
        </div>

        <!-- Pane 2: AI Video Studio -->
        <div class="showcase-pane" id="pane-video">
          <img src="assets/ai_video_studio_dark.png" alt="OmniSeller AI Video Studio and Veo 3 Generation" class="showcase-img" />
          <div class="showcase-caption">
            <div class="showcase-caption-text">
              <strong>AI Video Studio &amp; Veo 3 Engine:</strong> Generate viral 9:16 vertical Reels and 16:9 product videos with Veo 3 / Omni Flash, high-fidelity English &amp; Pakistani Urdu neural voiceovers, and 1-click marketplace attachment.
            </div>
            <div class="showcase-caption-badge">VEO 3 &amp; NEURAL TTS</div>
          </div>
        </div>

        <!-- Pane 3: Group Suite -->
        <div class="showcase-pane" id="pane-groups">
          <img src="assets/group_suite_dark.png" alt="OmniSeller Facebook Group Suite and Client Radar" class="showcase-img" />
          <div class="showcase-caption">
            <div class="showcase-caption-text">
              <strong>Facebook Group Suite &amp; Client Radar:</strong> Auto Group Joiner with Gemini Entry Questionnaire Solver, multi-group commercial posting, automated 4-hour bump schedule, and high-intent buyer hunting with Admin Whitelist Defense.
            </div>
            <div class="showcase-caption-badge">GEMINI SOLVER &amp; 4H BUMPS</div>
          </div>
        </div>

        <!-- Pane 4: Rental Voice -->
        <div class="showcase-pane" id="pane-voice">
          <img src="assets/rental_voice_dark.png" alt="OmniSeller Realistic Rental Voice and Voice-to-Voice Loop" class="showcase-img" />
          <div class="showcase-caption">
            <div class="showcase-caption-text">
              <strong>Rental Voice &amp; Voice-to-Voice Loop:</strong> Autonomous real estate leasing agent that transcribes incoming buyer audio notes via Gemini STT and replies back with authentic neural voice notes and spoken prices in English &amp; Urdu.
            </div>
            <div class="showcase-caption-badge">VOICE-TO-VOICE LEASING AGENT</div>
          </div>
        </div>
      </div>
    </div>
  </section>
"""

if 'id="showcase"' not in html_content:
    # Insert right after </header>
    h_end = html_content.find("</header>") + len("</header>")
    html_content = html_content[:h_end] + "\n" + showcase_html + html_content[h_end:]

# Update Feature Cards to reflect the 6 next-gen engines
features_start = '<div class="feature-grid">'
features_end = '</div>\n    </div>\n  </section>'
f_idx_start = html_content.find(features_start)
f_idx_end = html_content.find(features_end, f_idx_start)

new_features = """<div class="feature-grid">
        <div class="feature-card">
          <div class="feature-icon" style="background: rgba(240, 106, 56, 0.12); color: #F06A38; border-color: rgba(240, 106, 56, 0.3);">⚡</div>
          <h3>50x Thunder Blast Draft Publishing</h3>
          <p>Direct DOM injection eliminates artificial keystroke lags, completing all listing drafts for a full Facebook ID in ~1 minute. Intercepts heavy video and font bloat for zero PC stutter.</p>
          <span class="feature-badge" style="background: rgba(240, 106, 56, 0.15); color: #F06A38;">50x Velocity</span>
        </div>

        <div class="feature-card">
          <div class="feature-icon" style="background: rgba(168, 85, 247, 0.12); color: #A855F7; border-color: rgba(168, 85, 247, 0.3);">🎬</div>
          <h3>AI Video Studio (Veo 3 &amp; Omni Flash)</h3>
          <p>Converts static item photos into cinematic 9:16 vertical Reels and commercial videos. Muxes Microsoft Edge &amp; Gemini Neural Voice narration in English &amp; Urdu with 1-click listing attachment.</p>
          <span class="feature-badge" style="background: rgba(168, 85, 247, 0.15); color: #A855F7;">Viral Video</span>
        </div>

        <div class="feature-card">
          <div class="feature-icon" style="background: rgba(16, 185, 129, 0.12); color: #10B981; border-color: rgba(16, 185, 129, 0.3);">👥</div>
          <h3>Auto Group Joiner &amp; Gemini Solver</h3>
          <p>Discovers and joins high-traffic buy/sell groups. Gemini Flash AI automatically solves entry questionnaires, rules agreements, and verification prompts with zero manual typing.</p>
          <span class="feature-badge">AI Entry Solver</span>
        </div>

        <div class="feature-card">
          <div class="feature-icon" style="background: rgba(59, 130, 246, 0.12); color: #3B82F6; border-color: rgba(59, 130, 246, 0.3);">🔁</div>
          <h3>Group Multi-Poster &amp; 4h Bump Loop</h3>
          <p>Broadcasts listings across dozens of groups simultaneously. Automatically posts humanized bump comments every 4 hours to keep your products ranked at the top of group feeds.</p>
          <span class="feature-badge">Feed Dominance</span>
        </div>

        <div class="feature-card">
          <div class="feature-icon" style="background: rgba(240, 106, 56, 0.12); color: #F06A38; border-color: rgba(240, 106, 56, 0.3);">🎙️</div>
          <h3>Rental Voice &amp; Voice-to-Voice Loop</h3>
          <p>Transcribes incoming buyer voice notes with Gemini STT and replies back with authentic neural leasing agent voice notes in English (Jenny/Guy) and Urdu (Uzma/Asad) with natural spoken pricing.</p>
          <span class="feature-badge" style="background: rgba(240, 106, 56, 0.15); color: #F06A38;">Neural Leasing Agent</span>
        </div>

        <div class="feature-card">
          <div class="feature-icon" style="background: rgba(0, 229, 153, 0.12); color: #00E599; border-color: rgba(0, 229, 153, 0.3);">📞</div>
          <h3>Pay-Per-Call Affiliate Matrix</h3>
          <p>Pre-vetted $40–$160 payout campaigns across Auto Insurance, ACA Healthcare, Roofing, and Solar. Rotates dynamic phone lines and delivers instant Telegram buyer notifications.</p>
          <span class="feature-badge">$40–$160 / Call</span>
        </div>
      </div>"""

if f_idx_start != -1 and f_idx_end != -1:
    html_content = html_content[:f_idx_start] + new_features + html_content[f_idx_end:]

# Add Dedicated Download Section before Pricing
download_section_html = """
  <!-- Dedicated Download Section -->
  <section id="download" class="section" style="padding-top: 30px; padding-bottom: 50px;">
    <div class="container">
      <div class="download-banner-card">
        <div class="download-pill">● OFFICIALLY CERTIFIED v2.0 PRODUCTION BUILD</div>
        <h2 class="download-banner-title">Download OmniSeller v2.0 for Windows</h2>
        <p class="download-banner-desc">
          Get the complete enterprise suite including 50x Thunder Blast Draft Listing, AI Video Studio, Facebook Group Suite, and Realistic Rental Voice Engine. 100% standalone desktop installer with isolated Chromium runtimes.
        </p>

        <div style="display: flex; align-items: center; justify-content: center; gap: 16px; flex-wrap: wrap;">
          <a href="https://lasharysoftwares.online/downloads/OmniSeller_v2.0_x64_Setup.exe" class="btn-primary" style="font-size: 16px; padding: 16px 36px; background: #F06A38; color: #FFFFFF;" download>
            <span>⚡ Download Setup (OmniSeller_v2.0_x64_Setup.exe)</span>
          </a>
          <a href="https://wa.me/923347881924?text=Hello%20Lashary%20Softwares,%20I%20downloaded%20OmniSeller%20v2.0%20and%20need%20license%20activation" class="btn-secondary" style="font-size: 15px; padding: 16px 28px;" target="_blank" rel="noopener">
            <span>Get Instant Activation Key</span>
          </a>
        </div>

        <div class="download-specs-strip">
          <span>📦 Package Size: <strong>155.5 MB</strong></span>
          <span>•</span>
          <span>💻 OS Support: <strong>Windows 10 / 11 (64-bit)</strong></span>
          <span>•</span>
          <span>🛡️ Security: <strong>DPAPI Hardware Bound &amp; SHA-256 Verified</strong></span>
          <span>•</span>
          <span>🚀 Release: <strong>v2.0.0 (October 2026)</strong></span>
        </div>
      </div>
    </div>
  </section>
"""

if 'id="download"' not in html_content:
    # Insert right before pricing section
    p_idx = html_content.find('<section id="pricing"')
    if p_idx != -1:
        html_content = html_content[:p_idx] + download_section_html + "\n" + html_content[p_idx:]

HTML_PATH.write_text(html_content, encoding="utf-8")
print("index.html successfully updated with v2.0 Hero, Showcase, Features, and Download Section!")
