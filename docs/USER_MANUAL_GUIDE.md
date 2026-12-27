# OmniSeller by Lashary Softwares — Official User Manual & Operational Guide

Welcome to **OmniSeller** (formerly Lashary FBMarketSuite), the enterprise-grade Facebook Marketplace automation platform. Designed and engineered by Abdul Mueed Lashary & Aswad Ammar Lashary.

---

## Table of Contents
1. [Overview & Architecture](#1-overview--architecture)
2. [Step-by-Step Quick Start](#2-step-by-step-quick-start)
3. [Managing Facebook Accounts & Proxies](#3-managing-facebook-accounts--proxies)
4. [Creating Listing Groups & Product Folders](#4-creating-listing-groups--product-folders)
5. [State & Location Distributor](#5-state--location-distributor)
6. [Automation Engines Reference](#6-automation-engines-reference)
   - [FB Thunder Blast Listings (50x Ultra Speed)](#fb-thunder-blast-listings-50x-ultra-speed)
   - [FB Turbo Multi-Tab Direct Listing](#fb-turbo-multi-tab-direct-listing)
   - [FB Smart Draft & Bulk Publish](#fb-smart-draft--bulk-publish)
   - [FB AI Fast Listings](#fb-ai-fast-listings)
   - [Safe Warmup & Stealth Modes](#safe-warmup--stealth-modes)
7. [Hardware & Subsystem Telemetry](#7-hardware--subsystem-telemetry)
8. [Facebook Group Suite & Client Radar](#8-facebook-group-suite--client-radar)
   - [Auto Group Joiner & AI Questionnaire Solver](#auto-group-joiner--ai-questionnaire-solver)
   - [Group Multi-Poster & 4-Hour Auto-Bumper](#group-multi-poster--4-hour-auto-bumper)
   - [AI Client Hunting Radar (ISO Demand & Poach Defense)](#ai-client-hunting-radar-iso-demand--poach-defense)
9. [AI Video Studio & Veo 3 Engine](#9-ai-video-studio--veo-3-engine)
   - [Prompt-Based AI Video Generation](#prompt-based-ai-video-generation)
   - [Microsoft Edge Neural Voiceover (English & Urdu)](#microsoft-edge-neural-voiceover-english--urdu)
   - [1-Click Fast Facebook Video Publishing](#1-click-fast-facebook-video-publishing)
10. [Pay-Per-Call Lead Generation](#10-pay-per-call-lead-generation)
11. [0-View Shadowban Radar & Public Indexation](#11-0-view-shadowban-radar--public-indexation)
12. [3-Touch Cold Lead Recovery Pipeline](#12-3-touch-cold-lead-recovery-pipeline)
13. [48h Human Organic Warmup Simulator](#13-48h-human-organic-warmup-simulator)
14. [Anti-Ban Safety Protocols](#14-anti-ban-safety-protocols)
15. [Troubleshooting & FAQ](#15-troubleshooting--faq)

---

## 1. Overview & Architecture

OmniSeller operates on a modern dual-engine architecture:
- **Frontend**: High-performance Flutter Windows desktop application running at 60 FPS with an Apple/Linear-inspired dark interface.
- **Backend**: Local Python engine communicating via loopback IPC with DPAPI-encrypted credential storage.
- **Browser Automation**: Playwright-powered Chromium containers running in hardware-isolated browser profile sandboxes.

---

## 2. Step-by-Step Quick Start

Follow these 4 simple steps to start publishing listings:

```
[Step 1: Accounts] ---> [Step 2: Products] ---> [Step 3: Engine] ---> [Step 4: Launch]
Add Facebook ID        Create Product Folder    Select Thunder Blast   Click Start Automation
& Test Proxy           & Distribute Locations   or Turbo Multi-Tab     (1 ID in ~1 Minute)
```

1. **Add your Facebook Account** in the **Accounts** tab. Each account operates in its own isolated browser directory.
2. **Prepare your listings** in the **Item Listings** tab. Add your titles, prices, descriptions, and images.
3. **Select your Automation Engine**. For maximum speed, select **FB Thunder Blazing Fast Listings** or **FB Turbo Multi-Tab Direct Listing**.
4. **Click Start Automation**. The engine automatically launches the browser profile, creates all drafts in parallel, injects unique target locations, and dispatches publications instantaneously.

---

## 3. Managing Facebook Accounts & Proxies

### Adding an Account
1. Navigate to **Facebook Accounts** in the sidebar.
2. Click **+ Add Account**.
3. Enter your account name and login credentials (or import your saved session cookies via Cookie Grabber).
4. Configure your proxy (HTTP, HTTPS, or SOCKS5) if operating multiple profiles on a single machine.
5. Click **Save Account**.

### Proxy Health & Diagnostics
- Click **Ping All Proxies** on the Accounts toolbar to verify latency across all configured accounts in real time.
- The Trust Meter will display account health and session validity.

---

## 4. Creating Listing Groups & Product Folders

OmniSeller organizes your inventory into **Listing Groups** and individual **Product Folders**:
- **Standard Mode**: Best for single-product multi-city distribution. Set price, category, condition, tags, and multiple images.
- **Product Folders Mode**: Best for e-commerce stores with multiple unique items. Each folder holds its own dedicated title, price, description, images, and assigned city/state location.

---

## 5. State & Location Distributor

When publishing items across multiple cities or states:
1. Open the **Listing Data Dialog** (click **Edit Listing Data** in Item Listings).
2. Switch to **Product Folders Mode**.
3. Scroll to the **State Selection & Multi-Folder Locations Distributor** card.
4. Click any quick state chip (e.g. `TX`, `CA`, `FL`, `NY`, `OH`, `PA`, `GA`, `IL`, `NC`, `MI`) or click **All 50 US States...** to pick any target state.
5. Paste your list of cities/locations into the **Locations Pool** box (one per line).
6. Click **Auto-Paste 1 Location to Every Product Folder**. The bot will instantly distribute unique geographic locations across all your product folders sequentially!

---

## 6. Automation Engines Reference

OmniSeller features prioritized listing engines calibrated for different operational requirements:

### FB Thunder Blast Listings (50x Ultra Speed)
- **Speed**: Fastest engine available (~1 minute per full Facebook ID).
- **Execution**: Opens up to 20 parallel Chromium tabs simultaneously.
- **Text Entry**: Instant direct DOM injection with 0.0s typing delay (eliminates slow character-by-character typing).
- **Two-Phase Architecture**:
  - *Phase 1*: Rapidly fills all fields and clicks "Save Draft" concurrently across all tabs.
  - *Phase 2*: Immediately reopens drafts, injects unique geographic locations, and executes instantaneous 0.0s batch publishing.
- **Resource Protection**: Automatically intercepts heavy video streams, background fonts, and tracking beacons to prevent computer stuttering.

### FB Turbo Multi-Tab Direct Listing
- **Speed**: Direct concurrent tab injection.
- **Best For**: High-throughput direct publishing on aged, trusted Facebook accounts.

### FB Smart Draft & Bulk Publish
- **Speed**: Balanced speed and fail-safe verification.
- **Best For**: High-value inventory where every draft must be verified and matched against Facebook's saved draft list before publishing.

### FB AI Fast Listings
- **Speed**: Fast AI-enhanced listing.
- **Best For**: Automatically generating SEO-optimized titles, high-converting descriptions, and smart category suggestions before listing.

### Safe Warmup & Stealth Modes
- **FB New ID Slow Listings**: Moderate pacing with randomized pauses for newly prepared accounts.
- **FB Super Slow Stealth Listings**: Ultra-safe mode with humanized bezier mouse movements, realistic typing cadence, and scroll simulation for sensitive or restricted accounts.

---

## 7. Hardware & Subsystem Telemetry

![Hardware & Subsystem Telemetry](screenshots/telemetry_dashboard_dark.png)

Located on the **Dashboard** directly beneath the Automation Engine card:
- **CPU Usage**: Real-time core utilization percentage.
- **Memory (RAM)**: Monitored RAM usage with automated background garbage collection to prevent memory leaks during long multi-tab runs.
- **Local Storage**: Free disk space indicator for browser profiles and image cache.
- **GPU Engine**: DirectX/Vulkan hardware acceleration telemetry for smooth UI and browser rendering.

---

## 8. Facebook Group Suite & Client Radar

![Facebook Group Suite & Client Radar](screenshots/group_suite_dark.png)

The **Facebook Group Suite & Client Radar** expansion provides three high-velocity modules designed for automated group distribution and inbound lead acquisition:



### Auto Group Joiner & AI Questionnaire Solver

- **Targeted Discovery**: Search Facebook Groups by keyword, city, or niche category with strict member threshold filtering (e.g. groups with 2,000+ members).

- **Gemini Admin Questionnaire Auto-Solver**: When private or moderated groups prompt entry questionnaires (rules agreement, location, purpose of joining, bot verification), OmniSeller automatically generates and submits natural, human-compliant answers, ensuring high approval rates without manual typing.



### Group Multi-Poster & 4-Hour Auto-Bumper

- **Smart Composer Detection**: Automatically detects whether each target group composer is formatted for **Buy/Sell** ("What are you selling?") or **Discussion** ("Write something...").

- **Thunder Speed Publishing**: Injects text, price tags, and media attachments instantly.

- **Scheduled 4-Hour Bumper**: Automatically cycles anti-ban, randomized bump messages ("Still available! Feel free to message", "Quick update: still active") every 4 hours to keep your posts at the top of group feeds.



### AI Client Hunting Radar (ISO Demand & Poach Defense)

- **High-Intent Buyer Radar**: Scans public groups and marketplace comments for high-urgency purchase intent keywords (`ISO`, `In search of`, `Looking for`, `Anyone selling`, `Price?`, `Still available?`).

- **Strict Admin Whitelist Defense**: Guarantees zero outreach to group administrators or moderators, eliminating account reporting risks.

- **1-Click Personalized Pitch Generator**: Instantly drafts warm, non-salesy opening messages and provides 1-click clipboard copy and buyer profile navigation.



---



## 9. AI Video Studio & Veo 3 Engine

![AI Video Studio & Veo 3 Engine](screenshots/ai_video_studio_dark.png)

The **AI Video Studio** equips sellers with automated high-definition video creation and direct publishing tools:



### Prompt-Based AI Video Generation

- **Veo 3 & Omni Flash Scripting**: Automatically synthesizes promotional video scripts optimized for Facebook Marketplace and vertical Reels (9:16 format).

- **Ken Burns Motion Synthesis**: Generates smooth zoom, pan, and dynamic lower-third branding overlays highlighting product titles, discount pricing, and local city availability.



### Microsoft Edge Neural Voiceover (English & Urdu)

- **Studio Neural Voices**: High-fidelity narration with natural inflection:

  - **English**: *Jenny Neural* (Energetic Commercial) & *Guy Neural* (Conversational Deep).

  - **Urdu**: *Asad Neural* (Documentary Authority) & *Uzma Neural* (Commercial Friendly).

- **Audio & Video Muxing**: Fast local MP4 compilation using FFmpeg with the `ultrafast` preset, generating ready-to-upload 1080p clips in seconds.



### 1-Click Fast Facebook Video Publishing

- **Thunder Speed Attachment**: 1-click button to attach generated promotional video clips directly to Facebook Marketplace listing drafts and Facebook Group multi-posts.



---



## 10. Realistic Voice Replies for Home Rentals & Properties

![Realistic Rental Voice & Voice-to-Voice Loop](screenshots/rental_voice_dark.png)

OmniSeller features an intelligent neural speech auto-reply engine specifically calibrated for residential home rentals, apartments, and real estate inquiries:

### Automatic Rental Inquiry Detection
- **Multi-Signal Recognition**: The engine scans incoming Messenger inquiries and listing context for keywords including `rent`, `deposit`, `bedrooms`, `bath`, `lease terms`, `move-in date`, `tour`, `viewing`, and `pet policy`.
- **Vertical-Aware Routing**: Accounts configured with **Room Rental** or **Property** verticals automatically prioritize the realistic voice responder.

### Real Estate Leasing Agent Personas
- **Authentic Neural Voices**: Powered by Microsoft Edge Neural Speech, providing human-grade pronunciation, emotional warmth, and natural cadence without requiring third-party API keys:
  - **Jenny (English US)**: Friendly, warm property manager persona.
  - **Guy (English US)**: Professional, articulate leasing agent.
  - **Aria (English US)**: Polished, corporate real estate specialist.
  - **Christopher (English US)**: Confident broker persona.
  - **Uzma (Urdu PK)**: Native Pakistani property leasing consultant.
  - **Asad (Urdu PK)**: Professional male real estate representative.
- **Dynamic Script Generation**: Sub-intents (Availability, Rent & Security Deposit, Tour Scheduling, Rental Application, Pet Policies, Layout & Specs) generate conversational spoken responses with natural numbers (e.g. "$1,500" spoken as *"fifteen hundred dollars per month"*).
- **Dual Delivery Mode**: Dispatches both the authentic audio file and an accompanying concise companion text note directly into the Facebook Messenger conversation.

### Buyer Voice-to-Text (STT) & Voice-to-Voice Loop
- **Multimodal Audio Understanding**: When a prospective buyer or tenant sends an audio voice note in Facebook Messenger, OmniSeller's integrated Gemini multimodal audio transcriber parses the speech into structured text in real time.
- **Intent & Constraint Extraction**: Automatically extracts move-in timelines, price thresholds, family size, pet requirements, or requested tour dates from the transcribed note.
- **Autonomous Voice-to-Voice Loop**: OmniSeller mirrors the communication channel by synthesizing and replying with an authentic audio voice note (plus optional companion text). The leasing agent persona acknowledges the buyer's voice message (*"Thanks so much for sending over your voice note about the property..."*) and answers their exact questions immediately.

### Built-in Audio Waveform Tester
- In **AI Auto Reply** -> **Safety & Settings**, landlords and real estate agencies can audition sample voice notes across all 6 inquiry scenarios with the live animated waveform player before enabling live automated dispatch.

---

## 11. Pay-Per-Call Lead Generation

OmniSeller includes an integrated affiliate engine for high-ticket Pay-Per-Call lead generation ($40 to $160 per qualified call):
- **High-Demand Niches**: Water Damage Restoration ($90–$160/call), Roofing ($75–$130/call), Pest Control ($45–$85/call), Towing & Roadside ($40–$65/call).
- **AI Ad Studio**: Generates high-converting Marketplace copy with direct call-to-action scripts.
- **Real-Time Telegram Alerts**: Connect your Telegram bot to receive instant smartphone notifications when an inbound call or message is received.

---

## 11. 0-View Shadowban Radar & Public Indexation

Facebook Marketplace frequently soft-shadowbans high-volume listings—marking them as "Active" in the seller's dashboard while quietly hiding them from public buyer search results.

### How Shadowban Radar Works
1. Navigate to **Seller Tools** -> **Tab 7: Shadowban Radar**.
2. Select your Facebook account and target city.
3. Click **Audit Listings (Live Search)**.
4. OmniSeller launches an unauthenticated Playwright incognito session that searches Facebook Marketplace publicly as a real buyer.
5. If the listing is found in public search, it is marked **Indexed** (Safe). If suppressed or omitted from search results, it is flagged as **Ghosted** (0-View Shadowban).

### 1-Click Mutated Clone Recovery
- For ghosted listings, click **Mutate & Clone**.
- The engine applies subtle perceptual pixel modifications, strips EXIF camera metadata, slightly shifts crop borders, and re-publishes the listing with fresh uniqueness to bypass the shadowban algorithm.

---

## 12. 3-Touch Cold Lead Recovery Pipeline

Over 60% of interested Marketplace buyers go silent after their initial inquiry. Manually tracking and re-messaging them is tedious and inconsistent.

### Graduated 3-Touch Sequence
1. Navigate to **Seller Tools** -> **Tab 8: Lead Recovery**.
2. OmniSeller analyzes conversation history across all connected accounts and groups leads by status.
3. Click **Dispatch Due Touches Now**:
   - **Touch 1 (2 Hours After Ghosting)**: Friendly check-in (*"Hey! Still interested in this item?"*).
   - **Touch 2 (24 Hours After Ghosting)**: Priority hold reminder (*"Just had another inquiry, but wanted to check if you still wanted it first."*).
   - **Touch 3 (48 Hours After Ghosting)**: Final call with polite closing offer (*"Last call before I release this to the next buyer in line."*).
4. Each message includes human-like randomized delays to protect sender reputation.

---

## 13. 48h Human Organic Warmup Simulator

New or re-activated Facebook profiles that immediately publish dozens of marketplace listings trigger immediate automated 24-hour listing restrictions.

### Running Organic Warmup
1. Navigate to **Facebook Accounts**.
2. Click the orange **Flame Icon (Run 48h Organic Warmup)** on any account card.
3. The engine launches the profile in an isolated browser and executes:
   - **Cubic-Bezier Mouse Physics**: Natural curved mouse trajectories with human acceleration and deceleration.
   - **Feed Dwell Times**: Pauses on feed posts for 4–12 seconds, simulating genuine reading.
   - **Marketplace Browsing**: Naturally searches nearby products and clicks listing cards to build legitimate user trust scores.
   - **Automatic Session Cookie Sync**: Updates and refreshes session tokens at session close.

---

## 14. Anti-Ban Safety Protocols

To ensure maximum account longevity on Facebook Marketplace:
1. **Isolated Environments**: Never share browser cache, local storage, or cookies between different accounts. OmniSeller isolates each profile completely in `profiles/`.
2. **Proxy Discipline**: Assign 1 dedicated residential or 4G/5G mobile proxy per Facebook account.
3. **Draft-First Method**: Utilizing the Thunder Draft Publishing workflow reduces Facebook flagging because drafts can be verified before being publicly broadcast.
4. **Photo Mutation**: Use the **FB Auto-Delete & Relist (AI Mutated)** tool to apply subtle pixel variations to photos, avoiding duplicate listing flags.

---

## 15. Troubleshooting & FAQ

**Q: Can I run 10 or 20 tabs without freezing my computer?**
A: Yes. OmniSeller's asset optimization engine automatically blocks background video streaming and analytics scripts during Thunder Blast runs, reducing CPU and RAM load by ~60%.

**Q: How do I change between Light and Dark mode?**
A: Navigate to **Settings** -> **Theme & Appearance** -> Choose between Linear Obsidian, Cyber Dark, Light Pearl, or System Auto.

**Q: Where are my browser profiles stored?**
A: Profiles are stored in the local `profiles/` directory. Each profile contains its own independent cookies, session state, and history.

---

*© 2026 Lashary Softwares. All rights reserved.*  
*Official Developer Portals: [https://lasharysoftwares.online](https://lasharysoftwares.online) | [https://lasharyfbmarketsuite.pages.dev](https://lasharyfbmarketsuite.pages.dev)*
