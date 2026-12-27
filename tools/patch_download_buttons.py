from pathlib import Path

html_path = Path("G:/Saas Softwares/Lashary_FBMarketSuite/web/product_site/index.html")
text = html_path.read_text(encoding="utf-8")

old_snippet = """        <div style="display: flex; align-items: center; justify-content: center; gap: 16px; flex-wrap: wrap;">
          <a href="https://lasharysoftwares.online/downloads/OmniSeller_v2.0_x64_Setup.exe" class="btn-primary" style="font-size: 16px; padding: 16px 36px; background: #F06A38; color: #FFFFFF;" download>
            <span>⚡ Download Setup (OmniSeller_v2.0_x64_Setup.exe)</span>
          </a>
          <a href="https://wa.me/923347881924?text=Hello%20Lashary%20Softwares,%20I%20downloaded%20OmniSeller%20v2.0%20and%20need%20license%20activation" class="btn-secondary" style="font-size: 15px; padding: 16px 28px;" target="_blank" rel="noopener">
            <span>Get Instant Activation Key</span>
          </a>
        </div>"""

new_snippet = """        <div style="display: flex; align-items: center; justify-content: center; gap: 16px; flex-wrap: wrap;">
          <a href="downloads/OmniSeller_v2.0_x64_Setup.exe" class="btn-primary" style="font-size: 16px; padding: 16px 36px; background: #F06A38; color: #FFFFFF;" download="OmniSeller_v2.0_x64_Setup.exe">
            <span>⚡ Direct Download (OmniSeller_v2.0_x64_Setup.exe)</span>
          </a>
          <a href="https://lasharysoftwares.online/downloads/OmniSeller_v2.0_x64_Setup.exe" class="btn-secondary" style="font-size: 15px; padding: 16px 28px;" target="_blank" rel="noopener">
            <span>Mirror Link (Global CDN)</span>
          </a>
          <a href="https://wa.me/923347881924?text=Hello%20Lashary%20Softwares,%20I%20downloaded%20OmniSeller%20v2.0%20and%20need%20license%20activation" class="btn-secondary" style="font-size: 15px; padding: 16px 28px;" target="_blank" rel="noopener">
            <span>Get Activation Key</span>
          </a>
        </div>"""

if old_snippet in text:
    text = text.replace(old_snippet, new_snippet)
    html_path.write_text(text, encoding="utf-8")
    print("Download buttons updated successfully!")
else:
    print("Could not find old_snippet, checking with normalized line endings...")
    text = text.replace("\r\n", "\n")
    old_snippet = old_snippet.replace("\r\n", "\n")
    new_snippet = new_snippet.replace("\r\n", "\n")
    if old_snippet in text:
        text = text.replace(old_snippet, new_snippet)
        html_path.write_text(text, encoding="utf-8")
        print("Download buttons updated successfully after normalizing line endings!")
    else:
        print("Error: snippet still not found!")
