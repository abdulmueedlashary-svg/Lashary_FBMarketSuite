# -*- coding: utf-8 -*-
"""
Builder script to generate LasharyAdminPortal static web files:
- index.html
- js/app.js
- js/firebase-config.js
- js/users.js
- js/broadcasts.js
- css/styles.css
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent / "web" / "admin_portal"
BASE_DIR.mkdir(parents=True, exist_ok=True)
(BASE_DIR / "js").mkdir(parents=True, exist_ok=True)
(BASE_DIR / "css").mkdir(parents=True, exist_ok=True)
(BASE_DIR / "assets").mkdir(parents=True, exist_ok=True)

print("Target directory:", BASE_DIR)
