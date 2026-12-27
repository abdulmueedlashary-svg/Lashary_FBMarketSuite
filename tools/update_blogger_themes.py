from pathlib import Path

files = [
    Path("G:/Saas Softwares/Lashary_FBMarketSuite/theme-7520061864736914898.xml"),
    Path("G:/Saas Softwares/Lashary_FBMarketSuite/blogger_admin_theme.xml"),
    Path("G:/Saas Softwares/Lashary_FBMarketSuite/web/blogger_dashboard_theme.xml"),
]

for p in files:
    if not p.exists():
        continue
    content = p.read_text(encoding="utf-8")
    content = content.replace("Lashary FBMarketSuite &#8212; Central Management", "OmniSeller &#8212; Central Admin Management (Lashary Softwares)")
    content = content.replace("Lashary FBMarketSuite &#8212; Central Admin Control Panel", "OmniSeller &#8212; Central Admin Control Panel")
    content = content.replace("Lashary FBMarketSuite — Central Management", "OmniSeller — Central Admin Management (Lashary Softwares)")
    content = content.replace("Lashary FBMarketSuite — Central Admin Control Panel", "OmniSeller — Central Admin Control Panel")
    content = content.replace("Lashary FBMarketSuite - Real-time Blogspot Admin Dashboard", "OmniSeller - Real-time Blogspot Admin Dashboard (Lashary Softwares)")
    p.write_text(content, encoding="utf-8")
    print(f"Updated branding in: {p.name}")
