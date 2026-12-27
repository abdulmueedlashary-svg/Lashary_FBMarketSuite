with open('G:/Saas Softwares/Lashary_FBMarketSuite/src/fbmarketsuite/ipc/flutter_host.py', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if '/v1/groups' in line or '/v1/hunting' in line:
        start = max(0, i - 5)
        end = min(len(lines), i + 35)
        print(f"--- MATCH AT LINE {i+1} ---")
        for j in range(start, end):
            print(f"{j+1}: {lines[j]}", end='')
        print("\n=====================\n")
