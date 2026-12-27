path = 'G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/ai_video_studio_page.dart'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

target = """                              DropdownButtonFormField<String>(
                                initialValue: _selectedVoiceId,"""

replacement = """                              DropdownButtonFormField<String>(
                                isExpanded: true,
                                initialValue: _selectedVoiceId,"""

text = text.replace(target.replace('\n', '\r\n'), replacement.replace('\n', '\r\n'))
text = text.replace(target, replacement)

target2 = "child: Text(v['name'] as String, style: const TextStyle(fontSize: 12)),"
replacement2 = "child: Text(v['name'] as String, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12)),"
text = text.replace(target2, replacement2)

with open(path, 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(text)
print('Updated ai_video_studio_page.dart with isExpanded: true')

# Also check group_suite_page.dart
path_g = 'G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/group_suite_page.dart'
with open(path_g, 'r', encoding='utf-8') as f:
    gtext = f.read()

gtarget = """                DropdownButtonFormField<String>(
                  initialValue: _selectedGroupUrl"""
greplacement = """                DropdownButtonFormField<String>(
                  isExpanded: true,
                  initialValue: _selectedGroupUrl"""

gtext = gtext.replace(gtarget.replace('\n', '\r\n'), greplacement.replace('\n', '\r\n'))
gtext = gtext.replace(gtarget, greplacement)

with open(path_g, 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(gtext)
print('Updated group_suite_page.dart with isExpanded: true')
