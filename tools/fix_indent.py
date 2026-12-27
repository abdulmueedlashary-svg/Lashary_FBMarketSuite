from pathlib import Path

p = Path("G:/Saas Softwares/Lashary_FBMarketSuite/src/fbmarketsuite/ipc/flutter_host.py")
text = p.read_text(encoding="utf-8")

bad = """                        elif route == "/v1/listing-workspace/load-demo-pack":
                payload = FlutterApiService.load_demo_pack()"""

good = """            elif route == "/v1/listing-workspace/load-demo-pack":
                payload = FlutterApiService.load_demo_pack()"""

if bad in text:
    text = text.replace(bad, good)
    p.write_text(text, encoding="utf-8")
    print("Fixed indentation!")
else:
    print("Could not find exact bad string, trying line replace...")
    lines = text.splitlines(keepends=True)
    new_lines = []
    for line in lines:
        if 'elif route == "/v1/listing-workspace/load-demo-pack":' in line:
            new_lines.append('            elif route == "/v1/listing-workspace/load-demo-pack":\n')
        elif 'payload = FlutterApiService.load_demo_pack()' in line:
            new_lines.append('                payload = FlutterApiService.load_demo_pack()\n')
        else:
            new_lines.append(line)
    p.write_text("".join(new_lines), encoding="utf-8")
    print("Fixed indentation via line replace!")
