import base64
from pathlib import Path

def write_b64(path_str, b64_data):
    p = Path(path_str)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(base64.b64decode(b64_data))
    print(f'Wrote {path_str} ({p.stat().st_size} bytes)')
