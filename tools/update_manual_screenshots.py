"""Update docs/USER_MANUAL_GUIDE.md with links to the 4 new v2.0 screenshots and Voice-to-Voice Loop documentation."""

from pathlib import Path

guide_path = Path("G:/Saas Softwares/Lashary_FBMarketSuite/docs/USER_MANUAL_GUIDE.md")
content = guide_path.read_text(encoding="utf-8")

# 1. Hardware & Subsystem Telemetry
content = content.replace(
    "## 7. Hardware & Subsystem Telemetry\n\nLocated on the **Dashboard**",
    "## 7. Hardware & Subsystem Telemetry\n\n![Hardware & Subsystem Telemetry](screenshots/telemetry_dashboard_dark.png)\n\nLocated on the **Dashboard**",
)
content = content.replace(
    "## 7. Hardware & Subsystem Telemetry\r\n\r\nLocated on the **Dashboard**",
    "## 7. Hardware & Subsystem Telemetry\r\n\r\n![Hardware & Subsystem Telemetry](screenshots/telemetry_dashboard_dark.png)\r\n\r\nLocated on the **Dashboard**",
)

# 2. Group Suite
content = content.replace(
    "## 8. Facebook Group Suite & Client Radar\n\n\n\nThe **Facebook Group Suite",
    "## 8. Facebook Group Suite & Client Radar\n\n![Facebook Group Suite & Client Radar](screenshots/group_suite_dark.png)\n\nThe **Facebook Group Suite",
)
content = content.replace(
    "## 8. Facebook Group Suite & Client Radar\r\n\r\n\r\n\r\nThe **Facebook Group Suite",
    "## 8. Facebook Group Suite & Client Radar\r\n\r\n![Facebook Group Suite & Client Radar](screenshots/group_suite_dark.png)\r\n\r\nThe **Facebook Group Suite",
)

# 3. AI Video Studio
content = content.replace(
    "## 9. AI Video Studio & Veo 3 Engine\n\n\n\nThe **AI Video Studio**",
    "## 9. AI Video Studio & Veo 3 Engine\n\n![AI Video Studio & Veo 3 Engine](screenshots/ai_video_studio_dark.png)\n\nThe **AI Video Studio**",
)
content = content.replace(
    "## 9. AI Video Studio & Veo 3 Engine\r\n\r\n\r\n\r\nThe **AI Video Studio**",
    "## 9. AI Video Studio & Veo 3 Engine\r\n\r\n![AI Video Studio & Veo 3 Engine](screenshots/ai_video_studio_dark.png)\r\n\r\nThe **AI Video Studio**",
)

# 4. Realistic Voice Replies for Home Rentals
content = content.replace(
    "## 10. Realistic Voice Replies for Home Rentals & Properties\n\nOmniSeller features",
    "## 10. Realistic Voice Replies for Home Rentals & Properties\n\n![Realistic Rental Voice & Voice-to-Voice Loop](screenshots/rental_voice_dark.png)\n\nOmniSeller features",
)
content = content.replace(
    "## 10. Realistic Voice Replies for Home Rentals & Properties\r\n\r\nOmniSeller features",
    "## 10. Realistic Voice Replies for Home Rentals & Properties\r\n\r\n![Realistic Rental Voice & Voice-to-Voice Loop](screenshots/rental_voice_dark.png)\r\n\r\nOmniSeller features",
)

# 5. Add Voice-to-Voice Loop and STT details in Section 10
voice_loop_section = """
### Buyer Voice-to-Text (STT) & Voice-to-Voice Loop
- **Multimodal Audio Understanding**: When a prospective buyer or tenant sends an audio voice note in Facebook Messenger, OmniSeller's integrated Gemini multimodal audio transcriber parses the speech into structured text in real time.
- **Intent & Constraint Extraction**: Automatically extracts move-in timelines, price thresholds, family size, pet requirements, or requested tour dates from the transcribed note.
- **Autonomous Voice-to-Voice Loop**: OmniSeller mirrors the communication channel by synthesizing and replying with an authentic audio voice note (plus optional companion text). The leasing agent persona acknowledges the buyer's voice message (*"Thanks so much for sending over your voice note about the property..."*) and answers their exact questions immediately.
"""

if "Buyer Voice-to-Text (STT) & Voice-to-Voice Loop" not in content:
    if "### Built-in Audio Waveform Tester" in content:
        content = content.replace(
            "### Built-in Audio Waveform Tester",
            voice_loop_section.strip() + "\n\n### Built-in Audio Waveform Tester",
        )

guide_path.write_text(content, encoding="utf-8")
print("USER_MANUAL_GUIDE.md successfully updated with screenshots and Voice-to-Voice Loop docs!")
