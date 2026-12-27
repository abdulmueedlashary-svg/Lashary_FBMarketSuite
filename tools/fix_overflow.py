path = r'G:\Saas Softwares\Lashary_FBMarketSuite\flutter_frontend\lib\pages\item_listings_page.dart'
with open(path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

new_block = [
    '            child: Row(\n',
    '              children: [\n',
    '                const Icon(PhosphorIcons.checkCircle, size: 13, color: OmniSellerDarkTokens.success),\n',
    '                const SizedBox(width: 6),\n',
    '                Expanded(\n',
    '                  child: Text(\n',
    "                    '${selectedAccounts.length} selected for batch execution',\n",
    '                    maxLines: 1,\n',
    '                    overflow: TextOverflow.ellipsis,\n',
    '                    style: TextStyle(\n',
    '                      fontSize: 11,\n',
    '                      fontWeight: FontWeight.w600,\n',
    '                      color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,\n',
    '                    ),\n',
    '                  ),\n',
    '                ),\n',
    '              ],\n',
    '            ),\n',
]

# Find the line with child: Row( around 794
for i, l in enumerate(lines):
    if 'selected for batch execution' in l:
        # i is line 799 (0-indexed). The row starts at i - 4 and ends at i + 8
        row_start = i - 4
        row_end = i + 9
        lines[row_start:row_end] = new_block
        print(f"Replaced lines {row_start} to {row_end}")
        break

with open(path, 'w', encoding='utf-8', newline='\n') as f:
    f.writelines(lines)
