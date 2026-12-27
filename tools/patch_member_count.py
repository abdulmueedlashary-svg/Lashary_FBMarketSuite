path = 'G:/Saas Softwares/Lashary_FBMarketSuite/src/fbmarketsuite/automation/group_poster.py'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

replacement = '''    @staticmethod
    def parse_member_count(text: str) -> int:
        """Parses strings like '15.4K members', '1.2M members', '850 members' into integers."""
        clean = text.lower().replace(",", "").strip()
        m = re.search(r"([\\d\\.]+)\\s*([km])(?:\\b|\\s|members)", clean)
        if m:
            num = float(m.group(1))
            unit = m.group(2)
            if unit == "k":
                return int(num * 1000)
            elif unit == "m":
                return int(num * 1000000)
        m2 = re.search(r"\\b(\\d+)\\b", clean)
        if m2:
            return int(m2.group(1))
        return 0'''

import re
text = re.sub(
    r'    @staticmethod\s+def parse_member_count\(text: str\) -> int:[\s\S]+?return int\(num\)',
    lambda m: replacement,
    text
)

with open(path, 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(text)
print('Updated parse_member_count via lambda')
