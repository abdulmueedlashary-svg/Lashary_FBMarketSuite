spec_path = 'G:/Saas Softwares/Lashary_FBMarketSuite/Lashary_FlutterBackend.spec'
with open(spec_path, 'r', encoding='utf-8') as f:
    content = f.read()

target = '"fbmarketsuite.services.ai_video_studio",'
replacement = '''"fbmarketsuite.services.ai_video_studio",
        "fbmarketsuite.services.rental_voice_service",'''

assert target in content, 'target not found in spec'
content = content.replace(target, replacement, 1)

with open(spec_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Updated Lashary_FlutterBackend.spec successfully!')
