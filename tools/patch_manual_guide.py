path = 'G:/Saas Softwares/Lashary_FBMarketSuite/docs/USER_MANUAL_GUIDE.md'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

# Update Table of Contents
old_toc = """8. [Pay-Per-Call Lead Generation](#8-pay-per-call-lead-generation)
9. [Anti-Ban Safety Protocols](#9-anti-ban-safety-protocols)
10. [Troubleshooting & FAQ](#10-troubleshooting--faq)"""

new_toc = """8. [Facebook Group Suite & Client Radar](#8-facebook-group-suite--client-radar)
   - [Auto Group Joiner & AI Questionnaire Solver](#auto-group-joiner--ai-questionnaire-solver)
   - [Group Multi-Poster & 4-Hour Auto-Bumper](#group-multi-poster--4-hour-auto-bumper)
   - [AI Client Hunting Radar (ISO Demand & Poach Defense)](#ai-client-hunting-radar-iso-demand--poach-defense)
9. [AI Video Studio & Veo 3 Engine](#9-ai-video-studio--veo-3-engine)
   - [Prompt-Based AI Video Generation](#prompt-based-ai-video-generation)
   - [Microsoft Edge Neural Voiceover (English & Urdu)](#microsoft-edge-neural-voiceover-english--urdu)
   - [1-Click Fast Facebook Video Publishing](#1-click-fast-facebook-video-publishing)
10. [Pay-Per-Call Lead Generation](#10-pay-per-call-lead-generation)
11. [Anti-Ban Safety Protocols](#11-anti-ban-safety-protocols)
12. [Troubleshooting & FAQ](#12-troubleshooting--faq)"""

text = text.replace(old_toc.replace('\n', '\r\n'), new_toc.replace('\n', '\r\n'))
text = text.replace(old_toc, new_toc)

# Add Sections 8 and 9 before Pay-Per-Call
old_section = """## 8. Pay-Per-Call Lead Generation"""

new_sections = """## 8. Facebook Group Suite & Client Radar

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

## 10. Pay-Per-Call Lead Generation"""

text = text.replace(old_section.replace('\n', '\r\n'), new_sections.replace('\n', '\r\n'))
text = text.replace(old_section, new_sections)

# Update Section numbers 9 and 10 to 11 and 12
text = text.replace('## 9. Anti-Ban Safety Protocols', '## 11. Anti-Ban Safety Protocols')
text = text.replace('## 10. Troubleshooting & FAQ', '## 12. Troubleshooting & FAQ')

with open(path, 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(text)
print('Updated USER_MANUAL_GUIDE.md successfully!')
