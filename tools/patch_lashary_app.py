path = 'G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/app/lashary_app.dart'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Imports
import_target = "import '../pages/pay_per_call_page.dart';"
import_replacement = """import '../pages/pay_per_call_page.dart';
import '../pages/group_suite_page.dart';
import '../pages/ai_video_studio_page.dart';"""

# 2. _NavItem list
nav_target = """  _NavItem(
    'Pay-Per-Call OS',
    OmniIconRegistry.payPerCall,
    OmniIconRegistry.payPerCallColor,
    'High Payout Calls & Radar',
    section: 'COMMERCIAL',
    animationType: OmniIconAnimationType.scale,
  ),"""

nav_replacement = """  _NavItem(
    'Pay-Per-Call OS',
    OmniIconRegistry.payPerCall,
    OmniIconRegistry.payPerCallColor,
    'High Payout Calls & Radar',
    section: 'COMMERCIAL',
    animationType: OmniIconAnimationType.scale,
  ),
  _NavItem(
    'Facebook Group Suite',
    OmniIconRegistry.groupSuite,
    OmniIconRegistry.groupSuiteColor,
    'Auto Join, Post & Bump',
    section: 'COMMERCIAL',
    animationType: OmniIconAnimationType.scale,
  ),
  _NavItem(
    'AI Video Studio',
    OmniIconRegistry.aiVideoStudio,
    OmniIconRegistry.aiVideoStudioColor,
    'Veo 3 & Neural TTS Poster',
    section: 'COMMERCIAL',
    animationType: OmniIconAnimationType.scale,
  ),"""

# 3. Route switch
switch_target = "AppNavRoutes.payPerCall => PayPerCallPage(backend: controller.backend),"
switch_replacement = """AppNavRoutes.payPerCall => PayPerCallPage(backend: controller.backend),

      AppNavRoutes.groupSuite => GroupSuitePage(backend: controller.backend),

      AppNavRoutes.aiVideoStudio => AiVideoStudioPage(backend: controller.backend),"""

for t, r in [(import_target, import_replacement), (nav_target, nav_replacement), (switch_target, switch_replacement)]:
    t_crlf = t.replace('\n', '\r\n')
    r_crlf = r.replace('\n', '\r\n')
    if t_crlf in text:
        text = text.replace(t_crlf, r_crlf)
        print('Replaced CRLF block successfully')
    elif t in text:
        text = text.replace(t, r)
        print('Replaced LF block successfully')
    else:
        print('Failed to find block:', repr(t[:40]))

with open(path, 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(text)
print('Finished updating lashary_app.dart')
