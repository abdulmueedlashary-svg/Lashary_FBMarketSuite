import re

with open('G:/Saas Softwares/Lashary_FBMarketSuite/src/fbmarketsuite/ipc/flutter_host.py', encoding='utf-8') as f:
    text = f.read()

routes = set(re.findall(r'"(/v1/[^"]+)"', text))
for r in sorted(routes):
    print(r)
