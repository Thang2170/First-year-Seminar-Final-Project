"""Shared extraction helpers: main-content cutting, person cards, dates, kinds."""
import re
from datetime import date, timedelta

from .htmltext import parse

# ---------- page regions ----------

def main_html(html):
    """The page body without the site header/menu and footer (rpage CMS layout)."""
    html = html or ""
    i = html.find('id="Dyn_2_')
    if i < 0:
        i = html.find('id="start-C"')
    j = html.find('id="Dyn_footer"', max(i, 0))
    if i < 0:
        return html
    return html[i:j if j > i else len(html)]


CARD_RE = re.compile(r'<div class="d-item[^"]*"')


def cards(html):
    """Split a rpage list/sublist module into its cards (one card = one person/post)."""
    starts = [m.start() for m in CARD_RE.finditer(html or "")]
    return [html[a:b] for a, b in zip(starts, starts[1:] + [len(html)])]


# ---------- dates ----------

ISO_RE = re.compile(r"(?<!\d)(20\d{2})\s*[-/.年]\s*(\d{1,2})\s*[-/.月]\s*(\d{1,2})(?!\d)")
ROC_RE = re.compile(r"(?<!\d)(1[01]\d)\s*[-/.年]\s*(\d{1,2})\s*[-/.月]\s*(\d{1,2})(?!\d)")
MD_RE = re.compile(r"(?<![\d/.])(\d{1,2})\s*(?:/|月)\s*(\d{1,2})(?![\d/])\s*(?:日|號)?\s*(?:[（(][一二三四五六日天MTWFSa-z.]+[)）])?")
EN_MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
EN_RE = re.compile(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s*(20\d{2})?",
                   re.I)

DEADLINE_WORDS = ("截止", "截至", "收件", "繳交", "報名期限", "申請期限", "申請期間", "報名時間", "deadline", "due", "before",
                  "no later than", "until", "期限")
EVENT_WORDS = ("時間", "日期", "活動日期", "演講時間", "Date", "Time", "When", "舉辦", "舉行")


def _mk(y, m, d):
    try:
        return date(int(y), int(m), int(d))
    except ValueError:
        return None


def dates_in(text, ref):
    """All dates in a piece of text. ref (a date) supplies the year when it is left out."""
    out = []
    taken = []

    def free(a, b):
        return all(b <= x or a >= y for x, y in taken)

    for m in ISO_RE.finditer(text):
        d = _mk(*m.groups())
        if d:
            out.append((m.start(), d))
            taken.append(m.span())
    for m in ROC_RE.finditer(text):
        if free(*m.span()):
            d = _mk(int(m.group(1)) + 1911, m.group(2), m.group(3))
            if d:
                out.append((m.start(), d))
                taken.append(m.span())
    for m in EN_RE.finditer(text):
        if free(*m.span()):
            mon = EN_MONTHS.index(m.group(1)[:3].lower()) + 1
            y = m.group(3) or ref.year
            d = _mk(y, mon, m.group(2))
            if d and not m.group(3) and d < ref - timedelta(days=60):
                d = _mk(int(y) + 1, mon, m.group(2))
            if d:
                out.append((m.start(), d))
                taken.append(m.span())
    for m in MD_RE.finditer(text):
        if free(*m.span()):
            mo, da = int(m.group(1)), int(m.group(2))
            if not (1 <= mo <= 12 and 1 <= da <= 31):
                continue
            d = _mk(ref.year, mo, da)
            if d and d < ref - timedelta(days=60):
                d = _mk(ref.year + 1, mo, da)
            if d:
                out.append((m.start(), d))
                taken.append(m.span())
    out.sort()
    return out


def find_deadline(text, published, kind, title=""):
    """Best guess of the deadline (or the event date for events) from a post's text.
    Deadlines: only dates on (or right next to) lines that say it is a deadline.
    Events: a date in the title, a labelled date line, or else the first upcoming date."""
    ref = published or date.today()
    lo, hi = ref - timedelta(days=14), ref + timedelta(days=400)
    lines = (text or "").split("\n")[:120]
    if kind != "event" and title:
        lines = [title] + lines          # "（115.9.23截止）" is often only in the title

    def ds_of(line):
        return [d for _, d in dates_in(line, ref) if lo <= d <= hi]

    best_deadline, best_event, first_future = None, None, None
    for i, line in enumerate(lines):
        low = line.lower()
        ds = ds_of(line)
        if any(w in low for w in DEADLINE_WORDS) and not best_deadline:
            # table layouts put the date on the line before/after its label
            near = ds or (ds_of(lines[i - 1]) if i else []) or (ds_of(lines[i + 1]) if i + 1 < len(lines) else [])
            if near:
                best_deadline = max(near)
        if not ds:
            continue
        if kind == "event" and any(w.lower() in low for w in EVENT_WORDS + ("活動資訊", "地點", "Venue")):
            best_event = best_event or min(ds)
        if first_future is None:
            fut = [d for d in ds if d > ref]
            if fut and fut[0] - ref <= timedelta(days=150):
                first_future = fut[0]
    if kind == "event":
        in_title = [d for _, d in dates_in(title or "", ref) if lo <= d <= hi]
        return (in_title[0] if in_title else None) or best_event or first_future or best_deadline
    return best_deadline


# ---------- kinds ----------

EVENT_KEYS = ("演講", "講座", "主講", "研討會", "工作坊", "論壇", "活動", "說明會", "座談", "競賽", "比賽", "營", "展覽", "音樂會",
              "seminar", "workshop", "talk", "lecture", "colloquium", "forum", "event", "conference", "symposium",
              "competition", "info session", "webinar", "fair", "camp")
FUNDING_KEYS = ("獎學金", "助學金", "獎助", "補助", "研究計畫", "計畫徵求", "徵件", "fellowship", "scholarship", "grant",
                "funding", "stipend", "subsid")
PROGRAM_KEYS = ("交換", "雙聯", "學程", "exchange", "dual degree", "summer school", "暑期", "遊學", "實習", "intern")
NOT_EVENT = ("花絮", "照片", "photo", "剪影", "回顧", "獲獎名單", "得獎名單", "錄取", "成績", "賀", "榮獲", "恭喜", "獲獎",
             "得獎", "名單", "誠徵", "徵才", "招聘", "hiring", "congratulat",
             "兼任助理", "專任助理", "研究助理", "徵助理", "徵人", "工讀生", "博士後", "postdoc", "research assistant")


def classify(title, list_name=""):
    t = (title or "").lower()
    ln = (list_name or "").lower()
    if any(k in t for k in NOT_EVENT):   # results, congratulations, job posts
        return "announcement"
    if any(k in t for k in FUNDING_KEYS) or any(k in ln for k in ("獎學金", "scholarship", "獎助")):
        return "funding"
    if any(k in t for k in EVENT_KEYS) or any(k in ln for k in ("演講", "活動", "研討會", "seminar", "event", "講座")):
        return "event"
    if any(k in t for k in PROGRAM_KEYS):
        return "program"
    return "announcement"


# ---------- text ----------

def summary(text, limit=700):
    """First paragraphs of a post, without boilerplate lines."""
    lines = []
    for l in (text or "").split("\n"):
        l = l.strip(" |")
        if not l or l in ("分享", "Share", "回列表", "Back", "列印", "Print"):
            continue
        lines.append(l)
        if sum(len(x) for x in lines) > limit:
            break
    s = "\n".join(lines)
    return s[:limit].rstrip() + ("…" if len(s) > limit else "")


CJK_RE = re.compile(r"[一-鿿]")


def lang_of(text):
    t = text or ""
    cjk = len(CJK_RE.findall(t))
    latin = len(re.findall(r"[A-Za-z]", t))
    return "zh" if cjk * 3 >= latin else "en"


def text_of(html, base=""):
    return parse(html or "", base)
