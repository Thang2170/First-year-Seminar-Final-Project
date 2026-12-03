"""Announcements, events and funding calls from NTHU unit websites.

Each rpage site embeds its news categories on the home page as list modules. We
read those category list pages (newest first), keep recent posts, and open the
newest ones to read the text, the deadline / event date and the official links.
The same is done for the English home page, so posts published in English are
collected too. Sites on other systems get a simple date + link fallback.
"""
import html as htmllib
import re
from datetime import date, timedelta
from urllib.parse import urljoin, urlsplit

from . import extract, faculty, rpage
from .htmltext import parse, strip_tags

NEWS_WORDS = ("最新消息", "公告", "消息", "演講", "活動", "研討會", "講座", "獎學金", "招生", "徵才", "說明會",
              "News", "news", "Event", "event", "Seminar", "seminar", "Announcement", "Scholarship", "Talk",
              "Colloquium", "Workshop", "Lecture")
NEWS_BAD = ("花絮", "照片", "剪影", "影音", "榮譽", "賀", "歷年", "表單", "法規", "辦法", "下載", "Photo", "photo",
            "Gallery", "Download", "Form", "會議紀錄", "Award", "榮譽榜", "得獎")
POST_RE = re.compile(r"/p/(?:406|450|405|404)-(\d+)-(\d+)")
A_RE = re.compile(r"""<a\s[^>]*href=["']([^"'#][^"']*)["'][^>]*>(.*?)</a>""", re.S | re.I)
ROW_END_RE = re.compile(r"</(?:li|tr)>", re.I)
ROW_START_RE = re.compile(r"<(?:li|tr)[\s>]", re.I)
DATE_NEAR_RE = re.compile(r"(20\d{2})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(\d{1,2})"
                          r"|\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?[\s,]+(\d{1,2})(?:st|nd|rd|th)?[\s,]+(20\d{2})\b")
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def _near_date(m):
    if m.group(1):
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return date(int(m.group(6)), MONTHS.index(m.group(4)[:3].lower()) + 1, int(m.group(5)))


class DateFromId:
    """All *.site.nthu.edu.tw sites share one CMS, so post numbers grow with time
    across every site. Lists that hide their dates get an estimated date from
    nearby dated posts (bulletin lists are dated and are read first)."""

    def __init__(self):
        self.points = {}

    def add(self, url, iso):
        m = POST_RE.search(url or "")
        if m and iso:
            self.points[int(m.group(2))] = date.fromisoformat(iso)

    def _fit(self):
        """Straight line date = a + b * post_number, refitted without outliers
        (pinned old posts show a recent date in lists)."""
        pts = sorted((n, d.toordinal()) for n, d in self.points.items())
        if len(pts) < 5:
            return None
        # Theil-Sen: median of pairwise slopes, robust to the pinned outliers
        slopes = sorted((y2 - y1) / (x2 - x1) for i, (x1, y1) in enumerate(pts)
                        for x2, y2 in pts[i + 1:] if x2 != x1)
        if not slopes:
            return None
        b = slopes[len(slopes) // 2]
        a = sorted(y - b * x for x, y in pts)[len(pts) // 2]
        inl = [p for p in pts if abs(a + b * p[0] - p[1]) <= 10]
        if len(inl) >= 5:   # refine on the inliers with least squares
            mx = sum(p[0] for p in inl) / len(inl)
            my = sum(p[1] for p in inl) / len(inl)
            sxx = sum((p[0] - mx) ** 2 for p in inl)
            if sxx:
                b = sum((p[0] - mx) * (p[1] - my) for p in inl) / sxx
                a = my - b * mx
        return (a, b) if b > 0 else None

    def estimate(self, url):
        m = POST_RE.search(url or "")
        if not m:
            return None
        if getattr(self, "_n_fit", -1) != len(self.points):
            self._line, self._n_fit = self._fit(), len(self.points)
        if not self._line:
            return None
        a, b = self._line
        try:
            return date.fromordinal(int(round(a + b * int(m.group(2)))))
        except (ValueError, OverflowError):
            return None


CALIB = DateFromId()


def post_key(url):
    m = POST_RE.search(url or "")
    return f"{m.group(1)}-{m.group(2)}" if m else (url or "").split("?")[0]


def list_title(html):
    m = re.search(r'<h2 class="mt-title">(.*?)</h2>', html or "", re.S)
    return strip_tags(m.group(1)) if m else rpage.page_title(html).split("-")[0].strip()


def news_links(html, url):
    """Category/list pages linked from the home page menu."""
    out, seen = [], set()
    for u, t in rpage.site_links(html, url):
        if len(t) > 24 or not any(w in t for w in NEWS_WORDS) or any(b in t for b in NEWS_BAD):
            continue
        if "mobileads" in u or "/platform" in u or POST_RE.search(u) or not urlsplit(u).netloc.endswith("nthu.edu.tw"):
            continue
        if re.search(r"\.(pdf|jpg|png|docx?)$", u, re.I):
            continue
        k = u.replace("http://", "https://").split("?")[0]
        if k not in seen:
            seen.add(k)
            out.append((t, u))
    return out


def generic_rows(html, url, limit=40):
    """Fallback for sites not on the rpage CMS: links with a date right next to them."""
    rows, seen = [], set()
    for m in A_RE.finditer(html or ""):
        href, inner = m.group(1), m.group(2)
        title = strip_tags(inner)
        if len(title) < 6 or len(title) > 160:
            continue
        u = urljoin(url, htmllib.unescape(href))
        if not u.startswith("http") or "nthu.edu.tw" not in u or u in seen:
            continue
        # the date closest to the link (not the previous row's date)
        a, b = max(0, m.start() - 300), m.end() + 300
        ends = [x.end() for x in ROW_END_RE.finditer(html, a, m.start())]
        a = ends[-1] if ends else a                     # stay inside this row
        nxt = ROW_START_RE.search(html, m.end(), b)
        b = nxt.start() if nxt else b
        near = [(min(abs(x.start() + a - m.start()), abs(x.start() + a - m.end())), x)
                for x in DATE_NEAR_RE.finditer(html[a:b])]
        if not near:
            continue
        dm = min(near, key=lambda p: p[0])[1]
        try:
            d = _near_date(dm)
        except ValueError:
            continue
        seen.add(u)
        row = {"date": d.isoformat(), "title": title, "url": u}
        if d > date.today():          # "upcoming events" boxes list the event date
            row["date"], row["event_date"] = date.today().isoformat(), d.isoformat()
        rows.append(row)
        if len(rows) >= limit:
            break
    return rows


def _list_sources(fetcher, unit, home, lang):
    """(list_name, list_url) pairs for one language version of a unit site."""
    url = unit["url"] if lang == "zh" else rpage.lang_url(unit["url"], "en")
    srcs = [(None, u if lang == "zh" else rpage.lang_url(u, "en"))
            for u in faculty.ajax_lists(home, url, bad=())]
    srcs += news_links(home, url)
    return srcs


STATIC_LISTS = ("規章", "表格", "法規", "辦法", "下載", "Form", "Regulation", "FAQ", "常見問題", "簡介")


def scrape_unit(fetcher, unit, home_html, days=180, detail_days=75, detail_limit=10, pages=1,
                english=True, calibrate=False, log=print):
    """Return a list of post dicts for one unit:
    {key, lang, title, url, date, list_name, text, links, attrs}"""
    today = date.today()
    cutoff = (today - timedelta(days=days)).isoformat()
    posts = {}
    homes = [("zh", home_html)]
    if english and rpage.site_id(home_html):
        eh = fetcher.get_list(rpage.lang_url(unit["url"], "en"))
        if eh and eh != home_html:
            homes.append(("en", eh))
    is_rpage = "mobileloadmod" in (home_html or "")   # every rpage CMS page loads modules this way

    for lang, home in homes:
        srcs = _list_sources(fetcher, unit, home, lang)[:12]
        if not is_rpage:
            rows = generic_rows(home, unit["url"])
            for _, lu in srcs[:4]:
                h = fetcher.get_list(lu)
                rows += generic_rows(h, lu) if h else []
            for r in rows:
                if r["date"] >= cutoff:
                    rl = extract.lang_of(r["title"])
                    posts.setdefault(post_key(r["url"]), dict(r, key=post_key(r["url"]), lang=rl, list_name="",
                                                              **{"title_" + rl: r["title"]}))
            continue
        seen_lists = set()
        for name, lu in srcs:
            k = lu.split("?")[0]
            if k in seen_lists:
                continue
            seen_lists.add(k)
            h = fetcher.get_list(lu)
            if not h:
                continue
            rows, total, prefix = rpage.parse_list(extract.main_html(h), lu)
            lname = name or list_title(h)
            if not rows:
                # a menu page that embeds list modules
                for sub in faculty.ajax_lists(h, lu, bad=())[:4]:
                    if sub.split("?")[0] in seen_lists:
                        continue
                    seen_lists.add(sub.split("?")[0])
                    sh = fetcher.get_list(sub if lang == "zh" else rpage.lang_url(sub, "en"))
                    if sh:
                        r2, _, _ = rpage.parse_list(extract.main_html(sh), sub)
                        rows += [dict(r, _list=list_title(sh)) for r in r2]
            for p in range(2, min(total, pages) + 1):
                if prefix:
                    ph = fetcher.get_list(urljoin(lu, rpage.list_page_url(prefix, p)))
                    if ph:
                        rows += rpage.parse_list(extract.main_html(ph), lu)[0]
            if calibrate:
                for r in rows:
                    if r.get("date"):
                        CALIB.add(r["url"], r["date"])
            for i, r in enumerate(rows):
                if not r.get("date"):
                    # undated lists: only the newest rows, and not document/regulation lists
                    if i >= 15 or any(w in (r.get("_list") or lname or "") for w in STATIC_LISTS):
                        continue
                    est = CALIB.estimate(r["url"])
                    if est and est <= today:
                        r["date"], r["date_estimated"] = est.isoformat(), True
                if not r.get("date") or r["date"] < cutoff or r["date"] > (today + timedelta(days=400)).isoformat():
                    continue
                key = post_key(r["url"])
                rlang = extract.lang_of(r["title"])   # an "English" list can still carry Chinese posts
                if key in posts:
                    # same post id in the other language list = an official bilingual post
                    if posts[key]["lang"] != rlang:
                        posts[key]["title_" + rlang] = r["title"]
                    continue
                posts[key] = {"key": key, "lang": rlang, "title": r["title"], "url": r["url"], "date": r["date"],
                              "date_estimated": r.get("date_estimated", False),
                              "list_name": r.get("_list") or lname, "title_" + rlang: r["title"]}

    if is_rpage and not posts:   # rpage site whose lists we could not read: use the fallback
        rows = generic_rows(home_html, unit["url"])
        for _, lu in news_links(home_html, unit["url"])[:4]:
            h = fetcher.get_list(lu)
            rows += generic_rows(h, lu) if h else []
        for r in rows:
            if r["date"] >= cutoff:
                rl = extract.lang_of(r["title"])
                posts.setdefault(post_key(r["url"]), dict(r, key=post_key(r["url"]), lang=rl, list_name="",
                                                          **{"title_" + rl: r["title"]}))

    # open the newest posts to read their text and deadline
    recent = sorted(posts.values(), key=lambda p: p["date"], reverse=True)
    dcut = (today - timedelta(days=detail_days)).isoformat()
    n = 0
    for p in recent:
        if n >= detail_limit or p["date"] < dcut:
            break
        if "nthu.edu.tw" not in p["url"]:
            continue
        h = fetcher.get(p["url"])
        n += 1
        if not h:
            continue
        d = rpage.parse_detail(h, p["url"]) if is_rpage else _generic_detail(h, p["url"])
        p["text"] = d["text"]
        p["links"] = [(u, t) for u, t in d["links"] if u.startswith("http")][:15]
        p["attrs"] = d.get("attrs", {})
        if is_rpage and p["lang"] == "zh" and english:
            # does the post have its own English version?
            eh = fetcher.get(rpage.lang_url(p["url"], "en"))
            if eh:
                ed = rpage.parse_detail(eh, p["url"])
                if ed["title"] and ed["title"] != d["title"] and not extract.CJK_RE.search(ed["title"]):
                    p["title_en"] = ed["title"]
                    p["text_en"] = ed["text"]
    return list(posts.values())


def _generic_detail(html, url):
    text, links = parse(extract.main_html(html), url)
    return {"title": rpage.page_title(html), "text": text, "links": links, "attrs": {}}
