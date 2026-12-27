from pathlib import Path
from html.parser import HTMLParser

class LineTrackingParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.void_tags = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}

    def handle_starttag(self, tag, attrs):
        if tag not in self.void_tags:
            line, col = self.getpos()
            self.stack.append((tag, line))

    def handle_endtag(self, tag):
        if tag in self.void_tags:
            return
        line, col = self.getpos()
        if not self.stack:
            print(f"Line {line}: Unexpected </{tag}> with empty stack")
            return
        last_tag, last_line = self.stack.pop()
        if last_tag != tag:
            print(f"Line {line}: Mismatched tag: expected </{last_tag}> (opened at line {last_line}), found </{tag}>")

html_path = Path("G:/Saas Softwares/Lashary_FBMarketSuite/web/product_site/index.html")
content = html_path.read_text(encoding="utf-8")
parser = LineTrackingParser()
parser.feed(content)
