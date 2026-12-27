
import os
import base64
from pathlib import Path

def write_file(rel_path, content):
    p = Path('flutter_frontend') / rel_path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding='utf-8')
    print(f'Wrote {p} ({p.stat().st_size} bytes)')

# Let us define the pages
