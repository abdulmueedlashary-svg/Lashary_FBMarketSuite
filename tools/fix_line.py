path = r'G:\Saas Softwares\Lashary_FBMarketSuite\flutter_frontend\lib\widgets\item_data_dialog.dart'
with open(path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if "photos" in l and "price" in l and i > 3000 and i < 3030:
        lines[i] = "                                    '$imgCount photos • \\$${p['price'] ?? '0'}',\n"
        print(f"Replaced line {i+1}: {repr(lines[i])}")
        break

with open(path, 'w', encoding='utf-8', newline='') as f:
    f.writelines(lines)
print("File updated successfully")
