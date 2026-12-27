with open('G:/Saas Softwares/Lashary_FBMarketSuite/Lashary_FlutterBackend.spec', 'r', encoding='utf-8') as f:
    text = f.read()

target = '''        "fbmarketsuite.services.voice_alerts",
        "edge_tts",'''

replacement = '''        "fbmarketsuite.services.voice_alerts",
        "fbmarketsuite.services.ai_video_studio",
        "imageio",
        "imageio_ffmpeg",
        "edge_tts",'''

for t, r in [(target.replace('\n', '\r\n'), replacement.replace('\n', '\r\n')), (target, replacement)]:
    if t in text:
        text = text.replace(t, r)
        break

with open('G:/Saas Softwares/Lashary_FBMarketSuite/Lashary_FlutterBackend.spec', 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(text)
print('Updated Lashary_FlutterBackend.spec successfully!')
