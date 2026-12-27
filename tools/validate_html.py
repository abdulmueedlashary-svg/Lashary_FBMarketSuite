from html.parser import HTMLParser
from pathlib import Path

class StrictHTMLParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.void_tags = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}
        self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag not in self.void_tags:
            self.tags.append(tag)

    def handle_endtag(self, tag):
        if tag in self.void_tags:
            return
        if not self.tags:
            self.errors.append(f"Unexpected closing tag </{tag}> with empty stack")
            return
        last = self.tags.pop()
        if last != tag:
            self.errors.append(f"Mismatched tag: expected </{last}>, found </{tag}>")

html_path = Path("G:/Saas Softwares/Lashary_FBMarketSuite/web/product_site/index.html")
content = html_path.read_text(encoding="utf-8")

parser = StrictHTMLParser()
parser.feed(content)

print(f"HTML Parsing complete! Remaining open tags: {parser.tags}")
print(f"Total tag mismatch errors: {len(parser.errors)}")
for err in parser.errors[:5]:
    print(" -", err)
