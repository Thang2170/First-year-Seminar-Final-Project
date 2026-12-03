"""Small, dependency-free HTML helpers: readable text with line breaks, and links."""
import html as htmllib
import re
from html.parser import HTMLParser
from urllib.parse import urljoin

BLOCK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "section",
         "article", "header", "footer", "table", "ul", "ol", "dd", "dt", "td", "th", "hr"}
SKIP = {"script", "style", "noscript", "template", "svg", "head"}


class _Parser(HTMLParser):
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base = base
        self.parts = []
        self.links = []          # (url, text)
        self._skip = 0
        self._a = None           # [href, [text]]

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self._skip += 1
            return
        if tag in BLOCK:
            self.parts.append("\n")
        if tag in ("td", "th"):
            self.parts.append(" | ")
        if tag == "a":
            href = dict(attrs).get("href")
            if href and not href.startswith(("javascript:", "#", "mailto:")):
                self._a = [urljoin(self.base, href.strip()), []]
            elif href and href.startswith("mailto:"):
                self.parts.append(" ")
        if tag == "img":
            alt = dict(attrs).get("alt")
            if alt and self._a is not None:
                self._a[1].append(alt)

    def handle_endtag(self, tag):
        if tag in SKIP:
            self._skip = max(0, self._skip - 1)
            return
        if tag == "a" and self._a is not None:
            text = " ".join("".join(self._a[1]).split())
            self.links.append((self._a[0], text))
            self._a = None
        if tag in BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if self._skip:
            return
        self.parts.append(data)
        if self._a is not None:
            self._a[1].append(data)


def parse(html, base=""):
    """Return (text, links). Text keeps one line per block element."""
    p = _Parser(base)
    try:
        p.feed(html)
        p.close()
    except Exception:
        pass
    text = "".join(p.parts)
    lines = [" ".join(l.split()) for l in text.split("\n")]
    out, blank = [], False
    for l in lines:
        if l.strip(" |"):
            out.append(l.strip())
            blank = False
        elif not blank:
            blank = True
    return "\n".join(out), p.links


def section(html, start_marker, end_markers=()):
    """Cut html from the first start_marker to the earliest end marker after it."""
    i = html.find(start_marker)
    if i < 0:
        return ""
    j = len(html)
    for m in end_markers:
        k = html.find(m, i + len(start_marker))
        if 0 <= k < j:
            j = k
    return html[i:j]


def strip_tags(s):
    return " ".join(htmllib.unescape(re.sub(r"<[^>]+>", " ", s or "")).split())
