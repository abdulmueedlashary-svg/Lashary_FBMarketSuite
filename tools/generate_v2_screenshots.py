"""Generate high-resolution (1400x850) screenshots for OmniSeller v2.0.

Produces:
1. docs/screenshots/telemetry_dashboard_dark.png
2. docs/screenshots/ai_video_studio_dark.png
3. docs/screenshots/group_suite_dark.png
4. docs/screenshots/rental_voice_dark.png

Also copies each to web/product_site/assets/
"""

import os
import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path("G:/Saas Softwares/Lashary_FBMarketSuite")
SCREENSHOTS_DIR = ROOT / "docs" / "screenshots"
WEB_ASSETS_DIR = ROOT / "web" / "product_site" / "assets"

SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
WEB_ASSETS_DIR.mkdir(parents=True, exist_ok=True)

# ----------------- Color Palette (Strict Apple / Linear Solid Dark) -----------------
BG_APP = (13, 14, 18)         # #0D0E12
BG_SIDEBAR = (10, 11, 15)     # #0A0B0F
BG_CARD = (20, 23, 30)        # #14171E
BG_CARD_ALT = (24, 28, 38)    # #181C26
BG_INSET = (16, 18, 24)       # #101218
BORDER = (34, 38, 49)         # #222631
BORDER_LIGHT = (48, 54, 70)   # #303646

TEXT_WHITE = (255, 255, 255)
TEXT_MUTED = (156, 163, 175)  # #9CA3AF
TEXT_DIM = (107, 114, 128)    # #6B7280

ORANGE = (240, 106, 56)       # #F06A38 OmniSeller Brand Orange
ORANGE_BG = (45, 24, 18)
GREEN = (16, 185, 129)        # #10B981 Emerald
GREEN_BG = (16, 36, 28)
BLUE = (59, 130, 246)         # #3B82F6 Cobalt
BLUE_BG = (18, 30, 48)
AMBER = (245, 158, 11)        # #F59E0B
AMBER_BG = (42, 30, 16)
PURPLE = (168, 85, 247)       # #A855F7
PURPLE_BG = (35, 20, 48)

# ----------------- Typography -----------------
FONT_REG_10 = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 10)
FONT_REG_11 = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 11)
FONT_REG_12 = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 12)
FONT_REG_13 = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 13)
FONT_REG_14 = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 14)

FONT_SEMI_10 = ImageFont.truetype("C:/Windows/Fonts/seguisb.ttf", 10)
FONT_SEMI_11 = ImageFont.truetype("C:/Windows/Fonts/seguisb.ttf", 11)
FONT_SEMI_12 = ImageFont.truetype("C:/Windows/Fonts/seguisb.ttf", 12)
FONT_SEMI_13 = ImageFont.truetype("C:/Windows/Fonts/seguisb.ttf", 13)
FONT_SEMI_14 = ImageFont.truetype("C:/Windows/Fonts/seguisb.ttf", 14)

FONT_BOLD_10 = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 10)
FONT_BOLD_11 = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 11)
FONT_BOLD_12 = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 12)
FONT_BOLD_13 = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 13)
FONT_BOLD_14 = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14)
FONT_BOLD_16 = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 16)
FONT_BOLD_18 = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 18)
FONT_BOLD_20 = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 20)
FONT_BOLD_22 = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22)
FONT_BOLD_24 = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 24)

FONT_MONO_11 = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 11)
FONT_MONO_12 = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 12)
FONT_MONO_13 = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 13)
FONT_MONO_15 = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 15)


def create_base_canvas(active_nav_index=0):
    """Creates base 1400x850 app shell with standard sidebar and top header."""
    im = Image.new("RGB", (1400, 850), BG_APP)
    draw = ImageDraw.Draw(im)

    # 1. Sidebar Background
    sidebar_w = 230
    draw.rectangle([0, 0, sidebar_w, 850], fill=BG_SIDEBAR)
    draw.line([sidebar_w, 0, sidebar_w, 850], fill=BORDER, width=1)

    # 2. Sidebar Header: Ω Brand & Version
    draw.rounded_rectangle([20, 20, 52, 52], radius=10, fill=ORANGE)
    draw.text((29, 23), "Ω", font=FONT_BOLD_22, fill=TEXT_WHITE)
    draw.text((62, 22), "OmniSeller", font=FONT_BOLD_16, fill=TEXT_WHITE)
    draw.text((62, 40), "By Lashary Softwares", font=FONT_REG_11, fill=TEXT_DIM)

    # Version Badge
    draw.rounded_rectangle([156, 23, 214, 39], radius=6, fill=ORANGE_BG, outline=ORANGE, width=1)
    draw.text((163, 25), "v2.0 PRO", font=FONT_BOLD_10, fill=ORANGE)

    # Divider below header
    draw.line([20, 68, sidebar_w - 20, 68], fill=BORDER, width=1)

    # 3. Sidebar Nav Items
    nav_items = [
        ("Dashboard", "⚡", False),
        ("Item Listings", "📦", False),
        ("Specialized Listings", "🏠", False),
        ("AI Video Studio", "🎬", True),     # New
        ("Group Suite", "👥", True),        # New
        ("Auto-Reply / Voice", "💬", True),  # Updated
        ("Accounts Fleet", "👤", False),
        ("Pay-Per-Call", "📞", False),
        ("Campaigns & Jobs", "📊", False),
        ("Settings & API", "⚙️", False),
    ]

    y_nav = 82
    for i, (name, icon, is_new) in enumerate(nav_items):
        is_active = (i == active_nav_index)
        if is_active:
            draw.rounded_rectangle([12, y_nav, sidebar_w - 12, y_nav + 36], radius=8, fill=ORANGE_BG, outline=ORANGE, width=1)
            draw.text((24, y_nav + 8), icon, font=FONT_BOLD_14, fill=ORANGE)
            draw.text((46, y_nav + 9), name, font=FONT_BOLD_13, fill=ORANGE)
        else:
            draw.text((24, y_nav + 8), icon, font=FONT_REG_13, fill=TEXT_MUTED)
            draw.text((46, y_nav + 9), name, font=FONT_SEMI_13, fill=TEXT_MUTED)

        if is_new and not is_active:
            # "NEW" pill
            draw.rounded_rectangle([sidebar_w - 52, y_nav + 9, sidebar_w - 18, y_nav + 25], radius=4, fill=GREEN_BG, outline=GREEN, width=1)
            draw.text((sidebar_w - 47, y_nav + 10), "NEW", font=FONT_BOLD_10, fill=GREEN)

        y_nav += 42

    # Bottom Sidebar Fleet Card
    draw.rounded_rectangle([14, 760, sidebar_w - 14, 832], radius=10, fill=BG_CARD, outline=BORDER, width=1)
    draw.ellipse([26, 775, 36, 785], fill=GREEN)
    draw.text((44, 772), "Dallas Fleet HQ", font=FONT_BOLD_12, fill=TEXT_WHITE)
    draw.text((26, 792), "12 Accounts • SOCKS5 Active", font=FONT_REG_11, fill=TEXT_MUTED)
    draw.text((26, 810), "Hardware Bound Seat #1", font=FONT_REG_11, fill=ORANGE)

    # 4. Top App Bar (Header in Main Canvas)
    content_x = sidebar_w + 24
    content_w = 1400 - content_x - 24

    return im, draw, content_x, content_w


# ==============================================================================
# Screen 1: Telemetry Dashboard (Command Center & Hardware Subsystem)
# ==============================================================================
def generate_telemetry_dashboard():
    im, draw, cx, cw = create_base_canvas(active_nav_index=0)

    # Top Header Strip
    draw.text((cx, 22), "Command Center", font=FONT_BOLD_24, fill=TEXT_WHITE)
    draw.text((cx, 52), "Real-time fleet activity, 50x Thunder Blast draft velocity, and hardware telemetry.", font=FONT_REG_13, fill=TEXT_MUTED)

    # Header Badges (Right aligned)
    rx = 1376
    # Badge 1: 50x Thunder Blast
    draw.rounded_rectangle([rx - 250, 24, rx, 52], radius=8, fill=ORANGE_BG, outline=ORANGE, width=1)
    draw.text((rx - 238, 30), "⚡ 50x THUNDER BLAST DRAFT MODE", font=FONT_BOLD_11, fill=ORANGE)

    # Badge 2: Backend Connected
    draw.rounded_rectangle([rx - 410, 24, rx - 260, 52], radius=8, fill=GREEN_BG, outline=GREEN, width=1)
    draw.ellipse([rx - 398, 35, rx - 390, 43], fill=GREEN)
    draw.text((rx - 382, 30), "Backend Connected", font=FONT_BOLD_11, fill=GREEN)

    # Badge 3: Storage Free
    draw.rounded_rectangle([rx - 550, 24, rx - 420, 52], radius=8, fill=BLUE_BG, outline=BLUE, width=1)
    draw.text((rx - 540, 30), "Storage 428 GB Free", font=FONT_BOLD_11, fill=BLUE)

    # Top Row: 6 KPI Cards
    kpi_y = 80
    kpi_h = 76
    kpi_w = (cw - 50) // 6

    kpis = [
        ("Accounts Ready", "12 / 12", GREEN, "👤"),
        ("Listings Today", "184 Drafts", ORANGE, "⚡"),
        ("Published Total", "1,420 Items", GREEN, "📦"),
        ("Needs Attention", "0 Warnings", GREEN, "🛡️"),
        ("Active Workers", "4 Running", ORANGE, "⚙️"),
        ("Success Rate", "99.8%", GREEN, "📈"),
    ]

    for idx, (label, val, col, icon) in enumerate(kpis):
        x = cx + idx * (kpi_w + 10)
        draw.rounded_rectangle([x, kpi_y, x + kpi_w, kpi_y + kpi_h], radius=10, fill=BG_CARD, outline=BORDER, width=1)
        draw.text((x + 14, kpi_y + 12), icon, font=FONT_REG_14, fill=col)
        draw.text((x + 38, kpi_y + 14), label, font=FONT_SEMI_11, fill=TEXT_MUTED)
        draw.text((x + 14, kpi_y + 38), val, font=FONT_BOLD_18, fill=TEXT_WHITE)

    # Main Body: 2 Columns
    col_y = kpi_y + kpi_h + 16
    left_w = int(cw * 0.58)
    right_w = cw - left_w - 16
    right_x = cx + left_w + 16

    # ---------------- Left Col: Automation Engine & Hardware Subsystem ----------------
    # Card 1: Live Automation Engine
    ae_h = 240
    draw.rounded_rectangle([cx, col_y, cx + left_w, col_y + ae_h], radius=12, fill=BG_CARD, outline=BORDER, width=1)

    # Card Header
    draw.text((cx + 20, col_y + 16), "AUTOMATION ENGINE", font=FONT_BOLD_11, fill=ORANGE)
    draw.text((cx + 20, col_y + 34), "Multi-Tab Turbo Direct Listing & Aggressive Facebook Publishing", font=FONT_BOLD_14, fill=TEXT_WHITE)

    # Status Pill
    draw.rounded_rectangle([cx + left_w - 170, col_y + 16, cx + left_w - 20, col_y + 40], radius=6, fill=GREEN_BG, outline=GREEN, width=1)
    draw.text((cx + left_w - 156, col_y + 21), "ACTIVE • 50x SPEED", font=FONT_BOLD_10, fill=GREEN)

    # Automation Details
    draw.rounded_rectangle([cx + 20, col_y + 64, cx + left_w - 20, col_y + 140], radius=8, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((cx + 36, col_y + 76), "Active Facebook Fleet Profile:", font=FONT_REG_12, fill=TEXT_MUTED)
    draw.text((cx + 210, col_y + 76), "Dallas Commercial Motors (ID: 10084920491)", font=FONT_BOLD_12, fill=TEXT_WHITE)

    draw.text((cx + 36, col_y + 98), "Current Aggressive Pipeline:", font=FONT_REG_12, fill=TEXT_MUTED)
    draw.text((cx + 210, col_y + 98), "Publishing Draft 18 of 20 • Time Elapsed: 48.2s (1 ID in 1 Minute)", font=FONT_BOLD_12, fill=ORANGE)

    draw.text((cx + 36, col_y + 118), "Anti-Stutter Zero-Delay Engine:", font=FONT_REG_12, fill=TEXT_MUTED)
    draw.text((cx + 210, col_y + 118), "Bypassed artificial keystroke lags • Direct DOM Dispatch active", font=FONT_BOLD_12, fill=GREEN)

    # Progress bar
    draw.rounded_rectangle([cx + 20, col_y + 152, cx + left_w - 20, col_y + 162], radius=5, fill=BG_INSET)
    draw.rounded_rectangle([cx + 20, col_y + 152, cx + 20 + int((left_w - 40) * 0.90), col_y + 162], radius=5, fill=ORANGE)
    draw.text((cx + 20, col_y + 172), "Progress: 90% Complete (18/20 drafts posted)", font=FONT_SEMI_12, fill=TEXT_MUTED)
    draw.text((cx + left_w - 160, col_y + 172), "Velocity: 1.1s / draft", font=FONT_BOLD_12, fill=GREEN)

    # Action buttons
    draw.rounded_rectangle([cx + 20, col_y + 196, cx + 180, col_y + 226], radius=6, fill=ORANGE)
    draw.text((cx + 42, col_y + 202), "⚡ Boost Speed (Limit PC)", font=FONT_BOLD_11, fill=TEXT_WHITE)

    draw.rounded_rectangle([cx + 192, col_y + 196, cx + 320, col_y + 226], radius=6, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((cx + 210, col_y + 202), "Pause Automation", font=FONT_SEMI_11, fill=TEXT_MUTED)

    # Card 2: Hardware & Subsystem Telemetry (Directly under Automation Engine as requested)
    hw_y = col_y + ae_h + 16
    hw_h = 850 - hw_y - 24
    draw.rounded_rectangle([cx, hw_y, cx + left_w, hw_y + hw_h], radius=12, fill=BG_CARD, outline=BORDER, width=1)

    draw.text((cx + 20, hw_y + 16), "HARDWARE & SUB-SYSTEM TELEMETRY", font=FONT_BOLD_11, fill=BLUE)
    draw.text((cx + 20, hw_y + 34), "Real-time Resource Consumption & Maximum Performance Profiling", font=FONT_BOLD_14, fill=TEXT_WHITE)

    # 4 Subsystem Meters
    meter_w = (left_w - 60) // 2
    meter_h = 76

    # Meter 1: CPU Load
    draw.rounded_rectangle([cx + 20, hw_y + 64, cx + 20 + meter_w, hw_y + 64 + meter_h], radius=8, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((cx + 34, hw_y + 74), "CPU UTILIZATION (12 CORES)", font=FONT_BOLD_10, fill=TEXT_MUTED)
    draw.text((cx + 34, hw_y + 92), "18.4% Load", font=FONT_BOLD_18, fill=TEXT_WHITE)
    draw.text((cx + 34, hw_y + 116), "Multithreaded Turbo Active • Zero Stutter", font=FONT_REG_11, fill=GREEN)

    # Meter 2: RAM Footprint
    draw.rounded_rectangle([cx + 30 + meter_w, hw_y + 64, cx + 30 + 2 * meter_w, hw_y + 64 + meter_h], radius=8, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((cx + 44 + meter_w, hw_y + 74), "RAM FOOTPRINT", font=FONT_BOLD_10, fill=TEXT_MUTED)
    draw.text((cx + 44 + meter_w, hw_y + 92), "182 MB", font=FONT_BOLD_18, fill=TEXT_WHITE)
    draw.text((cx + 44 + meter_w, hw_y + 116), "Sandboxed Chromium V8 Engine (16 GB Free)", font=FONT_REG_11, fill=BLUE)

    # Meter 3: IPC Latency
    draw.rounded_rectangle([cx + 20, hw_y + 152, cx + 20 + meter_w, hw_y + 152 + meter_h], radius=8, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((cx + 34, hw_y + 162), "IPC HOST LATENCY", font=FONT_BOLD_10, fill=TEXT_MUTED)
    draw.text((cx + 34, hw_y + 180), "1.8 ms", font=FONT_BOLD_18, fill=TEXT_WHITE)
    draw.text((cx + 34, hw_y + 204), "High-Speed Memory IPC Socket", font=FONT_REG_11, fill=GREEN)

    # Meter 4: GPU Acceleration
    draw.rounded_rectangle([cx + 30 + meter_w, hw_y + 152, cx + 30 + 2 * meter_w, hw_y + 152 + meter_h], radius=8, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((cx + 44 + meter_w, hw_y + 162), "GPU ACCELERATION", font=FONT_BOLD_10, fill=TEXT_MUTED)
    draw.text((cx + 44 + meter_w, hw_y + 180), "DirectX 12", font=FONT_BOLD_18, fill=TEXT_WHITE)
    draw.text((cx + 44 + meter_w, hw_y + 204), "Hardware Video & Audio Muxing Ready", font=FONT_REG_11, fill=PURPLE)

    # ---------------- Right Col: Fleet Health & Real-time Live Log ----------------
    # Card 3: Fleet Health
    fh_h = 170
    draw.rounded_rectangle([right_x, col_y, right_x + right_w, col_y + fh_h], radius=12, fill=BG_CARD, outline=BORDER, width=1)
    draw.text((right_x + 20, col_y + 16), "FLEET & ANTI-DETECT DEFENSE", font=FONT_BOLD_11, fill=GREEN)
    draw.text((right_x + 20, col_y + 34), "Zero-Blue Obsidian Architecture", font=FONT_BOLD_14, fill=TEXT_WHITE)

    f_items = [
        ("Account Health Status", "100% In Good Standing", GREEN),
        ("Residential SOCKS5 Proxy Fleet", "12 IPs Active & Healthy", BLUE),
        ("Keystroke Naturalizer", "Direct Turbo DOM Mode (No Ban)", ORANGE),
        ("Browser Memory Cleanup", "Aggressive GC every 10 drafts", GREEN),
    ]

    fy = col_y + 64
    for label, val, col in f_items:
        draw.text((right_x + 20, fy), label, font=FONT_REG_12, fill=TEXT_MUTED)
        draw.text((right_x + right_w - 200, fy), val, font=FONT_BOLD_12, fill=col)
        fy += 24

    # Card 4: Real-time Telemetry & Execution Log
    log_y = col_y + fh_h + 16
    log_h = 850 - log_y - 24
    draw.rounded_rectangle([right_x, log_y, right_x + right_w, log_y + log_h], radius=12, fill=BG_CARD, outline=BORDER, width=1)
    draw.text((right_x + 20, log_y + 16), "LIVE EXECUTION TELEMETRY STREAM", font=FONT_BOLD_11, fill=TEXT_MUTED)
    draw.text((right_x + 20, log_y + 34), "Real-time High-Speed Dispatch Log", font=FONT_BOLD_14, fill=TEXT_WHITE)

    logs = [
        ("[20:41:02]", "[Thread-1]", "Draft #182 published to Dallas Marketplace (1.1s)", GREEN),
        ("[20:41:14]", "[Thread-2]", "Group bump dispatched in 'Texas Buy/Sell' (4h loop)", BLUE),
        ("[20:41:28]", "[Thread-3]", "Buyer Voice Note transcribed -> Spoken Urdu reply sent", PURPLE),
        ("[20:41:45]", "[Thread-4]", "Veo 3 video muxed & attached to 2022 Honda Civic listing", ORANGE),
        ("[20:42:01]", "[Thread-1]", "Draft #183 direct DOM filled & published (0.9s)", GREEN),
        ("[20:42:15]", "[Thread-2]", "Questionnaire auto-answered with Gemini Flash AI", BLUE),
        ("[20:42:31]", "[Thread-1]", "Draft #184 published successfully (1.0s)", GREEN),
        ("[20:42:48]", "[System]", "RAM footprint: 182 MB • CPU: 18.4% • 0 latency", TEXT_MUTED),
    ]

    ly = log_y + 66
    for t, th, msg, col in logs:
        draw.rounded_rectangle([right_x + 16, ly, right_x + right_w - 16, ly + 28], radius=6, fill=BG_INSET)
        draw.text((right_x + 24, ly + 6), t, font=FONT_MONO_11, fill=TEXT_DIM)
        draw.text((right_x + 96, ly + 6), th, font=FONT_BOLD_11, fill=col)
        draw.text((right_x + 172, ly + 6), msg[:42] + ("..." if len(msg) > 42 else ""), font=FONT_REG_11, fill=TEXT_WHITE)
        ly += 34

    out_path = SCREENSHOTS_DIR / "telemetry_dashboard_dark.png"
    im.save(out_path, quality=95)
    shutil.copy(out_path, WEB_ASSETS_DIR / "telemetry_dashboard_dark.png")
    print(f"Generated: {out_path}")


# ==============================================================================
# Screen 2: AI Video Studio & Veo 3 Engine
# ==============================================================================
def generate_ai_video_studio():
    im, draw, cx, cw = create_base_canvas(active_nav_index=3)

    # Top Header Strip
    draw.text((cx, 22), "AI Video Studio & Veo 3 Engine", font=FONT_BOLD_24, fill=TEXT_WHITE)
    draw.text((cx, 52), "Generate viral commercial showcase videos with Veo 3 / Omni Flash, Edge & Gemini Neural Voiceovers, and 1-click publishing.", font=FONT_REG_13, fill=TEXT_MUTED)

    # Header Badges
    rx = 1376
    draw.rounded_rectangle([rx - 230, 24, rx, 52], radius=8, fill=PURPLE_BG, outline=PURPLE, width=1)
    draw.text((rx - 218, 30), "🎬 VEO 3 & OMNI FLASH READY", font=FONT_BOLD_11, fill=PURPLE)

    draw.rounded_rectangle([rx - 430, 24, rx - 240, 52], radius=8, fill=ORANGE_BG, outline=ORANGE, width=1)
    draw.text((rx - 418, 30), "🎙️ URDU & ENGLISH NEURAL TTS", font=FONT_BOLD_11, fill=ORANGE)

    # 4 KPI Cards
    kpi_y = 80
    kpi_h = 76
    kpi_w = (cw - 30) // 4

    kpis = [
        ("Active Video Library", "14 Ready", GREEN, "📁"),
        ("Neural Voices", "6 High-Fidelity", ORANGE, "🎙️"),
        ("Default Aspect Ratio", "9:16 Vertical Reel", PURPLE, "📱"),
        ("Marketplace Sync", "1-Click Direct Attach", BLUE, "⚡"),
    ]

    for idx, (label, val, col, icon) in enumerate(kpis):
        x = cx + idx * (kpi_w + 10)
        draw.rounded_rectangle([x, kpi_y, x + kpi_w, kpi_y + kpi_h], radius=10, fill=BG_CARD, outline=BORDER, width=1)
        draw.text((x + 14, kpi_y + 12), icon, font=FONT_REG_14, fill=col)
        draw.text((x + 38, kpi_y + 14), label, font=FONT_SEMI_11, fill=TEXT_MUTED)
        draw.text((x + 14, kpi_y + 38), val, font=FONT_BOLD_18, fill=TEXT_WHITE)

    # Main Split View
    col_y = kpi_y + kpi_h + 16
    left_w = int(cw * 0.54)
    right_w = cw - left_w - 16
    right_x = cx + left_w + 16
    col_h = 850 - col_y - 24

    # ---------------- Left Col: Studio Video Generator Form ----------------
    draw.rounded_rectangle([cx, col_y, cx + left_w, col_y + col_h], radius=12, fill=BG_CARD, outline=BORDER, width=1)
    draw.text((cx + 20, col_y + 16), "AI VIDEO GENERATION STUDIO", font=FONT_BOLD_11, fill=ORANGE)
    draw.text((cx + 20, col_y + 34), "Configure Commercial Video Prompt & Neural Script", font=FONT_BOLD_14, fill=TEXT_WHITE)

    # Form Fields
    fy = col_y + 64

    # Title Input
    draw.text((cx + 20, fy), "Listing / Product Title", font=FONT_SEMI_12, fill=TEXT_MUTED)
    draw.rounded_rectangle([cx + 20, fy + 20, cx + left_w - 20, fy + 56], radius=6, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((cx + 32, fy + 28), "2022 Honda Civic Touring Special Edition", font=FONT_REG_13, fill=TEXT_WHITE)

    fy += 68
    # Price & City Row
    half_w = (left_w - 50) // 2
    draw.text((cx + 20, fy), "Price", font=FONT_SEMI_12, fill=TEXT_MUTED)
    draw.rounded_rectangle([cx + 20, fy + 20, cx + 20 + half_w, fy + 56], radius=6, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((cx + 32, fy + 28), "$21,500", font=FONT_BOLD_13, fill=GREEN)

    draw.text((cx + 30 + half_w, fy), "City / Target Market", font=FONT_SEMI_12, fill=TEXT_MUTED)
    draw.rounded_rectangle([cx + 30 + half_w, fy + 20, cx + left_w - 20, fy + 56], radius=6, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((cx + 42 + half_w, fy + 28), "Dallas, TX", font=FONT_REG_13, fill=TEXT_WHITE)

    fy += 68
    # Veo 3 Video Prompt
    draw.text((cx + 20, fy), "AI Visual Prompt (Veo 3 / Omni Flash Cinematic)", font=FONT_SEMI_12, fill=TEXT_MUTED)
    draw.rounded_rectangle([cx + 20, fy + 20, cx + left_w - 20, fy + 80], radius=6, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((cx + 32, fy + 28), "Cinematic commercial showcase of a pristine 2022 Honda Civic Touring", font=FONT_REG_12, fill=TEXT_WHITE)
    draw.text((cx + 32, fy + 46), "with studio lighting, metallic obsidian reflections, and smooth 360 rotating angles.", font=FONT_REG_12, fill=TEXT_WHITE)

    fy += 92
    # Spoken Script
    draw.text((cx + 20, fy), "Spoken Commercial Script (Neural TTS)", font=FONT_SEMI_12, fill=TEXT_MUTED)
    draw.rounded_rectangle([cx + left_w - 150, fy - 4, cx + left_w - 20, fy + 18], radius=4, fill=BLUE_BG, outline=BLUE, width=1)
    draw.text((cx + left_w - 142, fy), "⚡ Generate with AI", font=FONT_BOLD_10, fill=BLUE)

    draw.rounded_rectangle([cx + 20, fy + 20, cx + left_w - 20, fy + 86], radius=6, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((cx + 32, fy + 28), '"Looking for the best deal on a 2022 Honda Civic Touring? Clean condition,', font=FONT_REG_12, fill=ORANGE)
    draw.text((cx + 32, fy + 46), 'verified local availability in Dallas Texas. Tap to message and get immediate', font=FONT_REG_12, fill=ORANGE)
    draw.text((cx + 32, fy + 64), 'details and schedule your test drive today!"', font=FONT_REG_12, fill=ORANGE)

    fy += 98
    # Controls: Voice, Duration, Aspect Ratio
    draw.text((cx + 20, fy), "Neural Voice Actor", font=FONT_SEMI_12, fill=TEXT_MUTED)
    draw.rounded_rectangle([cx + 20, fy + 20, cx + 20 + half_w, fy + 56], radius=6, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((cx + 32, fy + 28), "🎙️ Jenny (English - Energetic / Commercial)", font=FONT_SEMI_12, fill=TEXT_WHITE)

    draw.text((cx + 30 + half_w, fy), "Duration & Format", font=FONT_SEMI_12, fill=TEXT_MUTED)
    # Chips for 15s, 30s, 60s
    c1_x = cx + 30 + half_w
    draw.rounded_rectangle([c1_x, fy + 20, c1_x + 60, fy + 56], radius=6, fill=ORANGE_BG, outline=ORANGE, width=1)
    draw.text((c1_x + 14, fy + 29), "15s", font=FONT_BOLD_12, fill=ORANGE)

    draw.rounded_rectangle([c1_x + 66, fy + 20, c1_x + 126, fy + 56], radius=6, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((c1_x + 80, fy + 29), "30s", font=FONT_REG_12, fill=TEXT_MUTED)

    draw.rounded_rectangle([c1_x + 132, fy + 20, c1_x + 220, fy + 56], radius=6, fill=PURPLE_BG, outline=PURPLE, width=1)
    draw.text((c1_x + 142, fy + 29), "9:16 Vertical", font=FONT_BOLD_11, fill=PURPLE)

    fy += 72
    # Submit Action Button
    draw.rounded_rectangle([cx + 20, fy, cx + left_w - 20, fy + 44], radius=8, fill=ORANGE)
    draw.text((cx + (left_w // 2) - 130, fy + 12), "🚀 GENERATE VIDEO CLIP (VEO 3 + NEURAL VOICE)", font=FONT_BOLD_12, fill=TEXT_WHITE)

    # ---------------- Right Col: Video Library & Player Showcase ----------------
    draw.rounded_rectangle([right_x, col_y, right_x + right_w, col_y + col_h], radius=12, fill=BG_CARD, outline=BORDER, width=1)
    draw.text((right_x + 20, col_y + 16), "GENERATED VIDEO SHOWCASE", font=FONT_BOLD_11, fill=GREEN)
    draw.text((right_x + 20, col_y + 34), "Ready for 1-Click Facebook Marketplace Attachment", font=FONT_BOLD_14, fill=TEXT_WHITE)

    # Card 1 in Library
    v1_y = col_y + 64
    v1_h = 240
    draw.rounded_rectangle([right_x + 16, v1_y, right_x + right_w - 16, v1_y + v1_h], radius=10, fill=BG_INSET, outline=BORDER, width=1)

    # Fake Video Thumbnail with gradient box & Play icon
    draw.rounded_rectangle([right_x + 28, v1_y + 16, right_x + 180, v1_y + 224], radius=8, fill=(18, 24, 38), outline=BORDER_LIGHT, width=1)
    draw.ellipse([right_x + 88, v1_y + 104, right_x + 120, v1_y + 136], fill=ORANGE)
    draw.polygon([(right_x + 101, v1_y + 114), (right_x + 101, v1_y + 126), (right_x + 113, v1_y + 120)], fill=TEXT_WHITE)
    draw.rounded_rectangle([right_x + 36, v1_y + 24, right_x + 76, v1_y + 40], radius=4, fill=(0, 0, 0, 180))
    draw.text((right_x + 42, v1_y + 26), "0:15", font=FONT_BOLD_10, fill=TEXT_WHITE)

    # Details on right of thumbnail
    tx = right_x + 196
    draw.text((tx, v1_y + 18), "2022 Honda Civic Touring Special", font=FONT_BOLD_14, fill=TEXT_WHITE)
    draw.rounded_rectangle([tx, v1_y + 40, tx + 72, v1_y + 56], radius=4, fill=PURPLE_BG, outline=PURPLE, width=1)
    draw.text((tx + 6, v1_y + 42), "9:16 REEL", font=FONT_BOLD_10, fill=PURPLE)

    draw.rounded_rectangle([tx + 80, v1_y + 40, tx + 180, v1_y + 56], radius=4, fill=ORANGE_BG, outline=ORANGE, width=1)
    draw.text((tx + 86, v1_y + 42), "Jenny Neural Voice", font=FONT_BOLD_10, fill=ORANGE)

    draw.text((tx, v1_y + 68), "Voiceover Script Preview:", font=FONT_SEMI_11, fill=TEXT_MUTED)
    draw.text((tx, v1_y + 84), '"Looking for the best deal on a 2022 Honda Civic', font=FONT_REG_11, fill=TEXT_WHITE)
    draw.text((tx, v1_y + 100), 'Touring? Clean condition in Dallas Texas..."', font=FONT_REG_11, fill=TEXT_WHITE)

    draw.text((tx, v1_y + 126), "Status: Rendered & Muxed • 1080x1920 MP4", font=FONT_REG_11, fill=GREEN)

    # Attach to Listing Button
    draw.rounded_rectangle([tx, v1_y + 154, tx + 200, v1_y + 188], radius=6, fill=GREEN)
    draw.text((tx + 18, v1_y + 162), "⚡ Attach to Marketplace Draft", font=FONT_BOLD_11, fill=TEXT_WHITE)

    draw.rounded_rectangle([tx, v1_y + 196, tx + 96, v1_y + 224], radius=6, fill=BG_CARD, outline=BORDER, width=1)
    draw.text((tx + 16, v1_y + 202), "Preview", font=FONT_SEMI_11, fill=TEXT_MUTED)

    draw.rounded_rectangle([tx + 104, v1_y + 196, tx + 200, v1_y + 224], radius=6, fill=BG_CARD, outline=BORDER, width=1)
    draw.text((tx + 120, v1_y + 202), "Export MP4", font=FONT_SEMI_11, fill=TEXT_MUTED)

    # Card 2 in Library
    v2_y = v1_y + v1_h + 16
    v2_h = 240
    draw.rounded_rectangle([right_x + 16, v2_y, right_x + right_w - 16, v2_y + v2_h], radius=10, fill=BG_INSET, outline=BORDER, width=1)

    draw.rounded_rectangle([right_x + 28, v2_y + 16, right_x + 180, v2_y + 224], radius=8, fill=(28, 20, 36), outline=BORDER_LIGHT, width=1)
    draw.ellipse([right_x + 88, v2_y + 104, right_x + 120, v2_y + 136], fill=BLUE)
    draw.polygon([(right_x + 101, v2_y + 114), (right_x + 101, v2_y + 126), (right_x + 113, v2_y + 120)], fill=TEXT_WHITE)
    draw.rounded_rectangle([right_x + 36, v2_y + 24, right_x + 76, v2_y + 40], radius=4, fill=(0, 0, 0, 180))
    draw.text((right_x + 42, v2_y + 26), "0:30", font=FONT_BOLD_10, fill=TEXT_WHITE)

    draw.text((tx, v2_y + 18), "Roof Repair & Storm Damage Quote", font=FONT_BOLD_14, fill=TEXT_WHITE)
    draw.rounded_rectangle([tx, v2_y + 40, tx + 72, v2_y + 56], radius=4, fill=BLUE_BG, outline=BLUE, width=1)
    draw.text((tx + 6, v2_y + 42), "16:9 VIDEO", font=FONT_BOLD_10, fill=BLUE)

    draw.rounded_rectangle([tx + 80, v2_y + 40, tx + 170, v2_y + 56], radius=4, fill=ORANGE_BG, outline=ORANGE, width=1)
    draw.text((tx + 86, v2_y + 42), "Guy Neural Voice", font=FONT_BOLD_10, fill=ORANGE)

    draw.text((tx, v2_y + 68), "Voiceover Script Preview:", font=FONT_SEMI_11, fill=TEXT_MUTED)
    draw.text((tx, v2_y + 84), '"Severe weather damaged your roof? Free drone', font=FONT_REG_11, fill=TEXT_WHITE)
    draw.text((tx, v2_y + 100), 'inspection with zero out-of-pocket obligation today."', font=FONT_REG_11, fill=TEXT_WHITE)

    draw.text((tx, v2_y + 126), "Status: Rendered & Muxed • 1920x1080 MP4", font=FONT_REG_11, fill=GREEN)

    draw.rounded_rectangle([tx, v2_y + 154, tx + 200, v2_y + 188], radius=6, fill=GREEN)
    draw.text((tx + 18, v2_y + 162), "⚡ Attach to Marketplace Draft", font=FONT_BOLD_11, fill=TEXT_WHITE)

    out_path = SCREENSHOTS_DIR / "ai_video_studio_dark.png"
    im.save(out_path, quality=95)
    shutil.copy(out_path, WEB_ASSETS_DIR / "ai_video_studio_dark.png")
    print(f"Generated: {out_path}")


# ==============================================================================
# Screen 3: Facebook Group Suite & Client Hunting Radar
# ==============================================================================
def generate_group_suite():
    im, draw, cx, cw = create_base_canvas(active_nav_index=4)

    # Top Header Strip
    draw.text((cx, 22), "Facebook Group Suite & Client Radar", font=FONT_BOLD_24, fill=TEXT_WHITE)
    draw.text((cx, 52), "Automate group joining with Gemini AI questionnaire solver, multi-group posting with 4h bump loops, and buyer hunting.", font=FONT_REG_13, fill=TEXT_MUTED)

    # Header Badges
    rx = 1376
    draw.rounded_rectangle([rx - 250, 24, rx, 52], radius=8, fill=GREEN_BG, outline=GREEN, width=1)
    draw.text((rx - 238, 30), "🤖 GEMINI ENTRY QUESTION SOLVER", font=FONT_BOLD_11, fill=GREEN)

    draw.rounded_rectangle([rx - 450, 24, rx - 260, 52], radius=8, fill=ORANGE_BG, outline=ORANGE, width=1)
    draw.text((rx - 438, 30), "🔁 4-HOUR BUMP LOOP ACTIVE", font=FONT_BOLD_11, fill=ORANGE)

    # 3 Tab Navigation Bar
    tab_y = 80
    tabs = [
        ("Auto Group Joiner & Questionnaire Solver", False),
        ("Group Multi-Poster & 4h Bump Loop", True),
        ("AI Client Hunting Radar (Active ISO Leads)", False),
    ]

    tx = cx
    for title, is_active in tabs:
        tw = len(title) * 8 + 36
        if is_active:
            draw.rounded_rectangle([tx, tab_y, tx + tw, tab_y + 36], radius=6, fill=ORANGE_BG, outline=ORANGE, width=1)
            draw.text((tx + 18, tab_y + 10), title, font=FONT_BOLD_12, fill=ORANGE)
        else:
            draw.rounded_rectangle([tx, tab_y, tx + tw, tab_y + 36], radius=6, fill=BG_CARD, outline=BORDER, width=1)
            draw.text((tx + 18, tab_y + 10), title, font=FONT_SEMI_12, fill=TEXT_MUTED)
        tx += tw + 12

    # 4 KPI Cards
    kpi_y = tab_y + 48
    kpi_h = 70
    kpi_w = (cw - 30) // 4

    kpis = [
        ("Joined Groups", "48 Active", GREEN, "👥"),
        ("Scheduled Bumps", "24 Pending", ORANGE, "🔁"),
        ("Hunted Buyer Leads", "19 Qualified", PURPLE, "🎯"),
        ("Admin Questions Solved", "142 Auto-Answered", BLUE, "🤖"),
    ]

    for idx, (label, val, col, icon) in enumerate(kpis):
        x = cx + idx * (kpi_w + 10)
        draw.rounded_rectangle([x, kpi_y, x + kpi_w, kpi_y + kpi_h], radius=10, fill=BG_CARD, outline=BORDER, width=1)
        draw.text((x + 14, kpi_y + 10), icon, font=FONT_REG_14, fill=col)
        draw.text((x + 38, kpi_y + 12), label, font=FONT_SEMI_11, fill=TEXT_MUTED)
        draw.text((x + 14, kpi_y + 34), val, font=FONT_BOLD_18, fill=TEXT_WHITE)

    # Main Split View
    col_y = kpi_y + kpi_h + 16
    left_w = int(cw * 0.48)
    right_w = cw - left_w - 16
    right_x = cx + left_w + 16
    col_h = 850 - col_y - 24

    # ---------------- Left Col: Multi-Group Post Composer ----------------
    draw.rounded_rectangle([cx, col_y, cx + left_w, col_y + col_h], radius=12, fill=BG_CARD, outline=BORDER, width=1)
    draw.text((cx + 20, col_y + 16), "MULTI-GROUP POST COMPOSER", font=FONT_BOLD_11, fill=ORANGE)
    draw.text((cx + 20, col_y + 34), "Dispatch Commercial Posts with 4h Auto-Bumps", font=FONT_BOLD_14, fill=TEXT_WHITE)

    fy = col_y + 64
    draw.text((cx + 20, fy), "Target Groups Selection", font=FONT_SEMI_12, fill=TEXT_MUTED)
    draw.rounded_rectangle([cx + 20, fy + 20, cx + left_w - 20, fy + 56], radius=6, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((cx + 32, fy + 28), "12 Selected: Dallas Buy/Sell, Texas Classifieds, DFW Deals...", font=FONT_REG_12, fill=TEXT_WHITE)

    fy += 68
    draw.text((cx + 20, fy), "Post Content / Pitch", font=FONT_SEMI_12, fill=TEXT_MUTED)
    draw.rounded_rectangle([cx + 20, fy + 20, cx + left_w - 20, fy + 120], radius=6, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((cx + 32, fy + 28), "🚨 Special Direct Liquidation Event — Commercial inventory &", font=FONT_REG_12, fill=TEXT_WHITE)
    draw.text((cx + 32, fy + 46), "high-demand home goods available with immediate pickup in Dallas/Fort Worth.", font=FONT_REG_12, fill=TEXT_WHITE)
    draw.text((cx + 32, fy + 64), "All items inspected & guaranteed. Drop a comment below or send a DM", font=FONT_REG_12, fill=TEXT_WHITE)
    draw.text((cx + 32, fy + 82), "for full catalog pricing. Serious inquiries get instant replies!", font=FONT_REG_12, fill=TEXT_WHITE)

    fy += 132
    # Bump Loop Settings Card
    draw.rounded_rectangle([cx + 20, fy, cx + left_w - 20, fy + 84], radius=8, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((cx + 32, fy + 12), "4-Hour Automated Bump Schedule", font=FONT_BOLD_12, fill=TEXT_WHITE)
    draw.text((cx + 32, fy + 32), "Automatically comments on active group posts every 4 hours to keep them", font=FONT_REG_11, fill=TEXT_MUTED)
    draw.text((cx + 32, fy + 48), "ranked at the very top of Facebook group feeds. Uses anti-ban variance.", font=FONT_REG_11, fill=TEXT_MUTED)

    # Toggle switch ON
    draw.rounded_rectangle([cx + left_w - 74, fy + 14, cx + left_w - 34, fy + 36], radius=11, fill=ORANGE)
    draw.ellipse([cx + left_w - 52, fy + 16, cx + left_w - 36, fy + 34], fill=TEXT_WHITE)

    fy += 98
    # Action Button
    draw.rounded_rectangle([cx + 20, fy, cx + left_w - 20, fy + 44], radius=8, fill=ORANGE)
    draw.text((cx + (left_w // 2) - 100, fy + 12), "📢 DISPATCH TO 12 GROUPS & ACTIVATE BUMP", font=FONT_BOLD_12, fill=TEXT_WHITE)

    # ---------------- Right Col: Active Group Posts & Bump Queue ----------------
    draw.rounded_rectangle([right_x, col_y, right_x + right_w, col_y + col_h], radius=12, fill=BG_CARD, outline=BORDER, width=1)
    draw.text((right_x + 20, col_y + 16), "ACTIVE GROUP POSTS & BUMP QUEUE", font=FONT_BOLD_11, fill=GREEN)
    draw.text((right_x + 20, col_y + 34), "Real-time Post Bumping & Feed Dominance", font=FONT_BOLD_14, fill=TEXT_WHITE)

    posts = [
        ("Dallas Buy Sell & Trade (42K Members)", "3 Bumps Completed", "Next Bump in 1h 14m", "ACTIVE", GREEN),
        ("Texas Marketplace & Classifieds (88K)", "5 Bumps Completed", "Next Bump in 2h 45m", "ACTIVE", GREEN),
        ("DFW Contractors & Homeowners (29K)", "2 Bumps Completed", "Next Bump in 3h 10m", "ACTIVE", GREEN),
        ("North Texas Garage Sales & Deals (64K)", "4 Bumps Completed", "Next Bump in 42m", "ACTIVE", GREEN),
    ]

    py = col_y + 64
    for title, bumps, next_bump, status, col in posts:
        draw.rounded_rectangle([right_x + 16, py, right_x + right_w - 16, py + 86], radius=8, fill=BG_INSET, outline=BORDER, width=1)
        draw.text((right_x + 28, py + 12), title, font=FONT_BOLD_13, fill=TEXT_WHITE)
        draw.rounded_rectangle([right_x + right_w - 100, py + 10, right_x + right_w - 28, py + 30], radius=4, fill=GREEN_BG, outline=GREEN, width=1)
        draw.text((right_x + right_w - 88, py + 13), status, font=FONT_BOLD_10, fill=GREEN)

        draw.text((right_x + 28, py + 36), f"• {bumps}", font=FONT_SEMI_11, fill=ORANGE)
        draw.text((right_x + 180, py + 36), f"• {next_bump}", font=FONT_SEMI_11, fill=BLUE)

        # Quick action bump now
        draw.rounded_rectangle([right_x + 28, py + 56, right_x + 120, py + 78], radius=4, fill=BG_CARD, outline=BORDER, width=1)
        draw.text((right_x + 40, py + 60), "⚡ Bump Now", font=FONT_BOLD_10, fill=ORANGE)

        draw.rounded_rectangle([right_x + 128, py + 56, right_x + 210, py + 78], radius=4, fill=BG_CARD, outline=BORDER, width=1)
        draw.text((right_x + 140, py + 60), "View on FB", font=FONT_SEMI_10, fill=TEXT_MUTED)

        py += 98

    # Radar Preview Strip at Bottom of Right Column
    draw.rounded_rectangle([right_x + 16, py, right_x + right_w - 16, right_x + right_w - 16 + 72], radius=8, fill=PURPLE_BG, outline=PURPLE, width=1)
    draw.text((right_x + 28, py + 12), "🎯 CLIENT HUNTING RADAR ALERT", font=FONT_BOLD_11, fill=PURPLE)
    draw.text((right_x + 28, py + 30), 'Captured high-intent inquiry: "ISO 2022 Honda Civic in Dallas area"', font=FONT_REG_11, fill=TEXT_WHITE)
    draw.text((right_x + 28, py + 48), "Admin Whitelist Defense active • 1-Click personalized pitch ready to send", font=FONT_SEMI_11, fill=TEXT_MUTED)

    out_path = SCREENSHOTS_DIR / "group_suite_dark.png"
    im.save(out_path, quality=95)
    shutil.copy(out_path, WEB_ASSETS_DIR / "group_suite_dark.png")
    print(f"Generated: {out_path}")


# ==============================================================================
# Screen 4: Realistic Voice Reply for Home Rentals (Voice-to-Voice Loop)
# ==============================================================================
def generate_rental_voice():
    im, draw, cx, cw = create_base_canvas(active_nav_index=5)

    # Top Header Strip
    draw.text((cx, 22), "Smart Auto-Reply & Rental Voice Engine", font=FONT_BOLD_24, fill=TEXT_WHITE)
    draw.text((cx, 52), "Multi-channel buyer inquiry triage, Gemini vision parsing, and neural voice audio replies for real estate and rentals.", font=FONT_REG_13, fill=TEXT_MUTED)

    # Header Badges
    rx = 1376
    draw.rounded_rectangle([rx - 250, 24, rx, 52], radius=8, fill=ORANGE_BG, outline=ORANGE, width=1)
    draw.text((rx - 238, 30), "🎙️ VOICE-TO-VOICE LOOP ACTIVE", font=FONT_BOLD_11, fill=ORANGE)

    draw.rounded_rectangle([rx - 450, 24, rx - 260, 52], radius=8, fill=GREEN_BG, outline=GREEN, width=1)
    draw.text((rx - 438, 30), "🏡 NEURAL LEASING AGENT", font=FONT_BOLD_11, fill=GREEN)

    # 4 KPI Cards
    kpi_y = 80
    kpi_h = 76
    kpi_w = (cw - 30) // 4

    kpis = [
        ("Inquiries Handled Today", "342 Messages", GREEN, "💬"),
        ("Voice Notes Sent", "78 Spoken", ORANGE, "🎙️"),
        ("Buyer Voice-to-Text STT", "46 Transcribed", PURPLE, "👂"),
        ("Tour Booking Rate", "91.4% Converted", BLUE, "📅"),
    ]

    for idx, (label, val, col, icon) in enumerate(kpis):
        x = cx + idx * (kpi_w + 10)
        draw.rounded_rectangle([x, kpi_y, x + kpi_w, kpi_y + kpi_h], radius=10, fill=BG_CARD, outline=BORDER, width=1)
        draw.text((x + 14, kpi_y + 12), icon, font=FONT_REG_14, fill=col)
        draw.text((x + 38, kpi_y + 14), label, font=FONT_SEMI_11, fill=TEXT_MUTED)
        draw.text((x + 14, kpi_y + 38), val, font=FONT_BOLD_18, fill=TEXT_WHITE)

    # Main Split View
    col_y = kpi_y + kpi_h + 16
    left_w = int(cw * 0.56)
    right_w = cw - left_w - 16
    right_x = cx + left_w + 16
    col_h = 850 - col_y - 24

    # ---------------- Left Col: Realistic Voice Reply for Home Rentals ----------------
    draw.rounded_rectangle([cx, col_y, cx + left_w, col_y + col_h], radius=12, fill=BG_CARD, outline=BORDER, width=1)

    # Card Title & Badge
    draw.text((cx + 20, col_y + 16), "HOME RENTALS & PROPERTY VOICE ENGINE", font=FONT_BOLD_11, fill=ORANGE)
    draw.text((cx + 20, col_y + 34), "Realistic Spoken Voice Replies for Property Inquiries", font=FONT_BOLD_14, fill=TEXT_WHITE)

    draw.rounded_rectangle([cx + left_w - 170, col_y + 16, cx + left_w - 20, col_y + 40], radius=6, fill=GREEN_BG, outline=GREEN, width=1)
    draw.text((cx + left_w - 156, col_y + 21), "LEASING AGENT READY", font=FONT_BOLD_10, fill=GREEN)

    fy = col_y + 64

    # Toggle 1: Enable Voice Replies
    draw.rounded_rectangle([cx + 20, fy, cx + left_w - 20, fy + 52], radius=8, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((cx + 34, fy + 12), "Enable Voice Replies for Home Rentals & Properties", font=FONT_BOLD_12, fill=TEXT_WHITE)
    draw.text((cx + 34, fy + 30), "Sends authentic voice notes answering price, tours, and availability", font=FONT_REG_11, fill=TEXT_MUTED)
    # Switch ON
    draw.rounded_rectangle([cx + left_w - 66, fy + 14, cx + left_w - 30, fy + 36], radius=11, fill=ORANGE)
    draw.ellipse([cx + left_w - 48, fy + 16, cx + left_w - 32, fy + 34], fill=TEXT_WHITE)

    fy += 64
    # Persona & Delivery Mode
    half_w = (left_w - 50) // 2
    draw.text((cx + 20, fy), "Leasing Agent Voice Persona", font=FONT_SEMI_12, fill=TEXT_MUTED)
    draw.rounded_rectangle([cx + 20, fy + 20, cx + 20 + half_w, fy + 56], radius=6, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((cx + 32, fy + 28), "Jenny (English - Warm / Professional)", font=FONT_SEMI_12, fill=TEXT_WHITE)

    draw.text((cx + 30 + half_w, fy), "Delivery Mode", font=FONT_SEMI_12, fill=TEXT_MUTED)
    draw.rounded_rectangle([cx + 30 + half_w, fy + 20, cx + left_w - 20, fy + 56], radius=6, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((cx + 42 + half_w, fy + 28), "Voice Note + Companion Text", font=FONT_SEMI_12, fill=TEXT_WHITE)

    fy += 68
    # Sample Inquiry Scenario
    draw.text((cx + 20, fy), "Sample Inquiry Scenario Selector", font=FONT_SEMI_12, fill=TEXT_MUTED)
    draw.rounded_rectangle([cx + 20, fy + 20, cx + left_w - 20, fy + 56], radius=6, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((cx + 32, fy + 28), "Availability (\"Is this home available and when can I move in?\")", font=FONT_REG_12, fill=TEXT_WHITE)

    fy += 68
    # Spoken Script Preview Container
    draw.text((cx + 20, fy), "Spoken Voice Script Preview (English & Spoken Numbers)", font=FONT_SEMI_12, fill=TEXT_MUTED)
    draw.rounded_rectangle([cx + 20, fy + 20, cx + left_w - 20, fy + 104], radius=8, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((cx + 32, fy + 28), '"Hey Sarah! Thanks so much for reaching out about the rental home. Yes,', font=FONT_REG_12, fill=ORANGE)
    draw.text((cx + 32, fy + 46), 'it is currently available and ready for move-in! The rent is fifteen hundred', font=FONT_REG_12, fill=ORANGE)
    draw.text((cx + 32, fy + 64), 'dollars per month. Would you like to come by for a private tour this Thursday?"', font=FONT_REG_12, fill=ORANGE)

    fy += 116
    # Audio Waveform Player
    draw.rounded_rectangle([cx + 20, fy, cx + left_w - 20, fy + 88], radius=10, fill=(18, 22, 32), outline=BORDER_LIGHT, width=1)

    # Play Button
    draw.rounded_rectangle([cx + 32, fy + 20, cx + 150, fy + 68], radius=8, fill=ORANGE)
    draw.text((cx + 44, fy + 34), "▶ Test Voice", font=FONT_BOLD_12, fill=TEXT_WHITE)

    # 28 Waveform Bars
    wb_x = cx + 168
    import math
    for i in range(28):
        h = int(14 + 18 * abs(math.sin(i * 0.45)))
        top = fy + 44 - (h // 2)
        bar_col = ORANGE if i < 18 else (70, 75, 90)
        draw.rounded_rectangle([wb_x, top, wb_x + 6, top + h], radius=2, fill=bar_col)
        wb_x += 10

    # Duration & Status
    draw.text((cx + left_w - 90, fy + 34), "0:06 / 0:06", font=FONT_MONO_11, fill=TEXT_MUTED)
    draw.text((cx + 32, fy + 72), "Synthesized via Microsoft Edge Neural Speech • 48kHz Crystal Clear Audio", font=FONT_REG_10, fill=GREEN)

    # ---------------- Right Col: Voice-to-Voice Loop & Multilingual Matrix ----------------
    draw.rounded_rectangle([right_x, col_y, right_x + right_w, col_y + col_h], radius=12, fill=BG_CARD, outline=BORDER, width=1)
    draw.text((right_x + 20, col_y + 16), "VOICE-TO-VOICE LOOP & STT ENGINE", font=FONT_BOLD_11, fill=PURPLE)
    draw.text((right_x + 20, col_y + 34), "Autonomous Buyer Voice Note Handling", font=FONT_BOLD_14, fill=TEXT_WHITE)

    ry = col_y + 64
    # STT Toggle
    draw.rounded_rectangle([right_x + 16, ry, right_x + right_w - 16, ry + 68], radius=8, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((right_x + 28, ry + 12), "Transcribe Incoming Buyer Voice Notes (STT)", font=FONT_BOLD_12, fill=TEXT_WHITE)
    draw.text((right_x + 28, ry + 32), "Gemini Multimodal Audio Understanding converts buyer voice messages", font=FONT_REG_11, fill=TEXT_MUTED)
    draw.text((right_x + 28, ry + 48), "to text instantly to extract rental dates, budget, and intent.", font=FONT_REG_11, fill=TEXT_MUTED)
    draw.rounded_rectangle([right_x + right_w - 62, ry + 14, right_x + right_w - 26, ry + 36], radius=11, fill=PURPLE)
    draw.ellipse([right_x + right_w - 44, ry + 16, right_x + right_w - 28, ry + 34], fill=TEXT_WHITE)

    ry += 80
    # Voice-to-Voice Loop Toggle
    draw.rounded_rectangle([right_x + 16, ry, right_x + right_w - 16, ry + 68], radius=8, fill=BG_INSET, outline=BORDER, width=1)
    draw.text((right_x + 28, ry + 12), "Voice-to-Voice Mirroring (Voice in -> Voice out)", font=FONT_BOLD_12, fill=TEXT_WHITE)
    draw.text((right_x + 28, ry + 32), "When a buyer sends an audio voice note, OmniSeller automatically", font=FONT_REG_11, fill=TEXT_MUTED)
    draw.text((right_x + 28, ry + 48), "replies in voice with a natural voice-inquiry greeting.", font=FONT_REG_11, fill=TEXT_MUTED)
    draw.rounded_rectangle([right_x + right_w - 62, ry + 14, right_x + right_w - 26, ry + 36], radius=11, fill=GREEN)
    draw.ellipse([right_x + right_w - 44, ry + 16, right_x + right_w - 28, ry + 34], fill=TEXT_WHITE)

    ry += 80
    # Urdu & English Neural Voice Matrix
    draw.text((right_x + 20, ry), "Bilingual Voice Persona Matrix", font=FONT_BOLD_12, fill=TEXT_WHITE)
    ry += 22

    personas = [
        ("Jenny (en-US-JennyNeural)", "American English • Warm Leasing Agent", GREEN),
        ("Guy (en-US-GuyNeural)", "American English • Conversational Broker", BLUE),
        ("Uzma (ur-PK-UzmaNeural)", "Pakistani Urdu • Real Estate Consultant", ORANGE),
        ("Asad (ur-PK-AsadNeural)", "Pakistani Urdu • Clear Property Specialist", PURPLE),
    ]

    for p_name, p_desc, col in personas:
        draw.rounded_rectangle([right_x + 16, ry, right_x + right_w - 16, ry + 44], radius=6, fill=BG_INSET, outline=BORDER, width=1)
        draw.text((right_x + 28, ry + 8), p_name, font=FONT_BOLD_11, fill=col)
        draw.text((right_x + 28, ry + 24), p_desc, font=FONT_REG_10, fill=TEXT_MUTED)
        draw.rounded_rectangle([right_x + right_w - 76, ry + 12, right_x + right_w - 28, ry + 32], radius=4, fill=BG_CARD, outline=BORDER, width=1)
        draw.text((right_x + right_w - 68, ry + 16), "Test", font=FONT_BOLD_10, fill=TEXT_WHITE)
        ry += 52

    out_path = SCREENSHOTS_DIR / "rental_voice_dark.png"
    im.save(out_path, quality=95)
    shutil.copy(out_path, WEB_ASSETS_DIR / "rental_voice_dark.png")
    print(f"Generated: {out_path}")


def main():
    print("Generating OmniSeller v2.0 Live UI Screenshots...")
    generate_telemetry_dashboard()
    generate_ai_video_studio()
    generate_group_suite()
    generate_rental_voice()
    print("All 4 screenshots generated and synced to web assets successfully!")


if __name__ == "__main__":
    main()
