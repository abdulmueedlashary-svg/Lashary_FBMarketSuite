p = r'G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/settings_page.dart'
with open(p, 'r', encoding='utf-8') as f:
    text = f.read()

text = text.replace("import '../theme/omni_icons.dart';\n", "")
text = text.replace("import '../theme/omni_icons.dart';\r\n", "")

with open(p, 'w', encoding='utf-8') as f:
    f.write(text)

print("Removed import cleanly")
