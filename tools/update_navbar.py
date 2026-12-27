from pathlib import Path

html_path = Path("G:/Saas Softwares/Lashary_FBMarketSuite/web/product_site/index.html")
content = html_path.read_text(encoding="utf-8")

old_nav = """      <ul class="nav-links">
        <li><a href="#features">Features</a></li>
        <li><a href="#pay-per-call">Pay-Per-Call</a></li>
        <li><a href="#pricing">Pricing</a></li>
        <li><a href="#faq">FAQ</a></li>
        <li><a href="https://lasharyadminportal.pages.dev" target="_blank" rel="noopener">Admin Console</a></li>
      </ul>

      <div class="nav-actions">
        <a href="#pricing" class="btn-secondary">View Plans</a>
        <a href="https://wa.me/923347881924?text=Hello%20Lashary%20Softwares,%20I%20want%20to%20activate%20OmniSeller" class="btn-primary" target="_blank" rel="noopener">
          <span>Get OmniSeller</span>
        </a>
      </div>"""

new_nav = """      <ul class="nav-links">
        <li><a href="#features">Features</a></li>
        <li><a href="#showcase">Interface</a></li>
        <li><a href="#download">Download</a></li>
        <li><a href="#pay-per-call">Pay-Per-Call</a></li>
        <li><a href="#pricing">Pricing</a></li>
        <li><a href="#faq">FAQ</a></li>
        <li><a href="https://lasharyadminportal.pages.dev" target="_blank" rel="noopener">Admin Console</a></li>
      </ul>

      <div class="nav-actions">
        <a href="#download" class="btn-primary" style="background: #F06A38; color: #FFFFFF; font-size: 13px; padding: 8px 18px;">
          <span>⚡ Download v2.0</span>
        </a>
        <a href="#pricing" class="btn-secondary" style="font-size: 13px; padding: 8px 16px;">View Plans</a>
      </div>"""

if old_nav in content:
    content = content.replace(old_nav, new_nav)
    html_path.write_text(content, encoding="utf-8")
    print("Navbar successfully updated!")
else:
    print("Could not find old_nav, checking normalized line endings...")
    content = content.replace("\r\n", "\n")
    old_nav = old_nav.replace("\r\n", "\n")
    new_nav = new_nav.replace("\r\n", "\n")
    if old_nav in content:
        content = content.replace(old_nav, new_nav)
        html_path.write_text(content, encoding="utf-8")
        print("Navbar updated successfully after normalizing line endings!")
    else:
        print("Error: old_nav not found!")
