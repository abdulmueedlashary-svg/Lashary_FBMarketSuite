path = 'G:/Saas Softwares/Lashary_FBMarketSuite/src/fbmarketsuite/services/ai_reply_service.py'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

method = '''
    @classmethod
    def transcribe_audio(
        cls,
        audio_bytes: bytes,
        mime_type: str = "audio/mp3",
        api_key: str = "",
        model: str = "gemini-flash-latest",
    ) -> str | None:
        """Transcribe an incoming buyer voice note into plain text using Gemini multimodal audio."""
        if not audio_bytes:
            return None
        key = str(api_key or "").strip()
        if not key:
            return None
        endpoint = cls.GEMINI_API_URL.format(model=model or cls.DEFAULT_TEXT_MODEL)
        url = f"{endpoint}?key={key}"
        b64_data = base64.b64encode(audio_bytes).decode("utf-8")
        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": (
                                "Transcribe this incoming audio voice note from a Facebook Marketplace buyer verbatim into plain text. "
                                "Only return the exact spoken words transcribed. Do not add commentary or punctuation notes."
                            )
                        },
                        {
                            "inlineData": {
                                "mimeType": mime_type,
                                "data": b64_data,
                            }
                        },
                    ]
                }
            ],
            "generationConfig": {"temperature": 0.1, "maxOutputTokens": 200},
        }
        try:
            resp = requests.post(url, json=payload, timeout=14.0)
            if resp.status_code == 200:
                candidate = cls._extract_candidate_text(resp.json())
                if candidate:
                    _log.info("Buyer voice note transcribed (%d bytes): '%s'", len(audio_bytes), candidate[:80])
                    return candidate.strip()
            _log.warning("Audio transcription HTTP %d: %s", resp.status_code, resp.text[:120])
        except Exception as exc:
            _log.warning("Audio transcription request failed: %s", exc)
        return None
'''

if 'def transcribe_audio' not in content:
    content = content.rstrip() + '\n' + method

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Added transcribe_audio to ai_reply_service.py!')
