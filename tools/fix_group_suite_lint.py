path = 'G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/group_suite_page.dart'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

# restore import
if "import '../services/url_launcher_service.dart';" not in text:
    text = "import '../services/url_launcher_service.dart';\n" + text

text = text.replace("activeThumbColor: OmniSellerBrand.orange,", "activeColor: OmniSellerBrand.orange,")

with open(path, 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(text)
print('Fixed group_suite_page.dart')
