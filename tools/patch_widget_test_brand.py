from pathlib import Path

p = Path(r"G:\Saas Softwares\Lashary_FBMarketSuite\flutter_frontend\test\widget_test.dart")
c = p.read_text(encoding="utf-8")
c = c.replace("'appName': 'Lashary FBMarketSuite'", "'appName': 'OmniSeller'")
p.write_text(c, encoding="utf-8")
print("Updated widget_test.dart")
