"""Parsers for NTHU's department/office websites (the *.site.nthu.edu.tw CMS).

Page types on these sites:
  /p/403-{site}-{category}-{page}.php   list of posts in a category (paginated)
  /p/406-{site}-{post},r{category}.php  one post
  /p/412-{site}-{page}.php              a static page that may embed list modules
  /p/404-{site}-{post}.php              a single article page
"""
import html as htmllib
import re
from urllib.parse import urljoin, urlsplit

from .htmltext import parse, strip_tags

ROW_RE = re.compile(
    r'<i class="mdate[^"]*">\s*([0-9]{4}[-/.][0-9]{1,2}[-/.][0-9]{1,2})\s*</i>\s*'
    r'<a href="([^"]+)"[^>]*>(.*?)</a>', re.S)
ROW_NODATE_RE = re.compile(r'<div class="mtitle">\s*<a href="([^"]+)"[^>]*>(.*?)</a>', re.S)
TOTAL_RE = re.compile(r"totalPage:\s*(\d+)")
PREFIX_RE = re.compile(r"urlPrefix:\s*'([^']+)'")
SITE_RE = re.compile(r"/p/4\d\d-(\d{3,5})-")


def site_id(html):
    """The site's own CMS number: the one used most on the page (pages also link to other sites)."""
    ids = re.findall(r"/var/file/\d+/(\d{3,5})/", html or "") + SITE_RE.findall(html or "")
    if not ids:
        return None
    return max(set(ids), key=ids.count)


def base_of(url):
    p = urlsplit(url)
    return f"{p.scheme}://{p.netloc}"


def parse_list(html, page_url):
    """Rows of a list page: [{'date','title','url'}], plus total pages and the url prefix."""
    rows, seen = [], set()
    for date, href, title in ROW_RE.findall(html or ""):
        url = urljoin(page_url, htmllib.unescape(href))
        title = strip_tags(title)
        if url in seen or not title:
            continue
        seen.add(url)
        rows.append({"date": date.replace("/", "-").replace(".", "-"), "title": title, "url": url})
    if not rows:
        for href, title in ROW_NODATE_RE.findall(html or ""):
            url = urljoin(page_url, htmllib.unescape(href))
            title = strip_tags(title)
            if url not in seen and title:
                seen.add(url)
                rows.append({"date": None, "title": title, "url": url})
    total = TOTAL_RE.search(html or "")
    prefix = PREFIX_RE.search(html or "")
    return rows, (int(total.group(1)) if total else 1), (prefix.group(1) if prefix else None)


def parse_detail(html, url):
    """One post: title, plain-text body, attributes (publisher...), links inside the body."""
    title = ""
    m = re.search(r'<h2 class="hdline">(.*?)</h2>', html or "", re.S)
    if m:
        title = strip_tags(m.group(1))
    # the post body is the editor block inside the detail module, not the site
    # header (which is also an editor block on many sites)
    full = html or ""
    i = full.find('class="mpgdetail"')
    if i < 0:
        i = full.find('id="Dyn_2_')
    region = full[max(i, 0):]
    j = region.find('id="Dyn_footer"')
    if j > 0:
        region = region[:j]
    body_html = ""
    m = re.search(r'<div class="meditor">(.*?)</div>\s*(?:<div class="mattr"|</div class="mpgdetail"|</div>\s*</section>)',
                  region, re.S)
    if m:
        body_html = m.group(1)
    else:
        k = region.find('class="meditor"')
        body_html = region[k:k + 60000] if k >= 0 else region[:60000]
    text, links = parse(body_html, url)
    attrs = {}
    for name, val in re.findall(r'<span class="mattr-name">(.*?)</span>\s*<span class="mattr-val">(.*?)</span>',
                                html or "", re.S):
        attrs[strip_tags(name).rstrip(":： ")] = strip_tags(val)
    return {"title": title, "text": text, "links": links, "attrs": attrs}


def page_title(html):
    m = re.search(r"<title>(.*?)</title>", html or "", re.S)
    return strip_tags(m.group(1)) if m else ""


def site_links(html, url):
    """All links on a page with their text, de-duplicated, same-site first."""
    _, links = parse(html or "", url)
    host = urlsplit(url).netloc
    seen, out = set(), []
    for u, t in links:
        u = u.split("#")[0]
        if not t or u in seen:
            continue
        seen.add(u)
        out.append((u, t))
    out.sort(key=lambda x: urlsplit(x[0]).netloc != host)
    return out


def lang_url(url, lang):
    """Same page in another language (the CMS uses ?Lang=zh-tw / ?Lang=en)."""
    if "Lang=" in url:
        return re.sub(r"Lang=[A-Za-z-]+", f"Lang={lang}", url)
    return url + ("&" if "?" in url else "?") + f"Lang={lang}"


def list_page_url(prefix, page):
    return prefix.replace("PAGE", str(page))
