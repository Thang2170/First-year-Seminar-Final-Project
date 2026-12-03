"""The list of NTHU academic units (colleges, departments, institutes, programs),
read from the official unit directory on www.nthu.edu.tw."""
import re
from urllib.parse import urlsplit

from .htmltext import parse

DIRECTORY = "https://www.nthu.edu.tw/units/education"

# links on the directory page that are portals, not academic units
NOT_UNITS = ("通訊錄", "捐款", "English", "International Students", "僑", "陸", "校友", "學生家長",
             "未來學生", "NTHU Today", "高雄校區", "圖書館", "計通中心", "招生專區", "校務資訊系統",
             "清華發展策略", "清華科技園", "3D校園導覽", "獎學金", "社團資訊", "清華影音網", "合校停招")

COLLEGE_WORDS = ("學院", "College")

# non-academic offices worth scraping for announcements and events
OFFICES = [
    {"name_zh": "校園公告", "name_en": "Campus bulletin", "url": "https://bulletin.site.nthu.edu.tw/", "type": "office"},
    {"name_zh": "全球事務處", "name_en": "Office of Global Affairs", "url": "https://oga.site.nthu.edu.tw/", "type": "office"},
    {"name_zh": "教務處", "name_en": "Office of Academic Affairs", "url": "https://academic.site.nthu.edu.tw/", "type": "office"},
    {"name_zh": "學務處", "name_en": "Office of Student Affairs", "url": "https://dsa.site.nthu.edu.tw/", "type": "office"},
    {"name_zh": "研究發展處", "name_en": "Office of Research and Development", "url": "https://rnd.site.nthu.edu.tw/", "type": "office"},
    {"name_zh": "產學合作營運總中心", "name_en": "Industry-academia collaboration", "url": "https://iacollab.site.nthu.edu.tw/", "type": "office"},
    {"name_zh": "國際學生", "name_en": "NTHU English site", "url": "https://nthu-en.site.nthu.edu.tw/", "type": "office"},
    {"name_zh": "清華學院國際學士班", "name_en": "International Bachelor Program (IBP)", "url": "https://ibp.nthu.edu.tw/", "type": "program"},
    {"name_zh": "語文中心", "name_en": "Language Center", "url": "https://language.site.nthu.edu.tw/", "type": "office"},
    {"name_zh": "職涯發展中心", "name_en": "Career Center", "url": "https://career.site.nthu.edu.tw/", "type": "office"},
]


def slug(url):
    host = urlsplit(url).netloc.lower()
    host = host.replace(".site.nthu.edu.tw", "").replace(".nthu.edu.tw", "").replace("www.", "")
    return re.sub(r"[^a-z0-9]+", "-", host).strip("-") or "nthu"


def load_units(fetcher, log=print):
    html = fetcher.get(DIRECTORY)
    units, seen = [], set()
    college = None
    if html:
        _, links = parse(html, DIRECTORY)
        for url, text in links:
            if "nthu.edu.tw" not in url or not text or any(w in text for w in NOT_UNITS):
                continue
            if "/units/" in url or url.rstrip("/") in ("https://www.nthu.edu.tw",):
                continue
            base = f"{urlsplit(url).scheme}://{urlsplit(url).netloc}/"
            if base in seen:
                continue
            seen.add(base)
            is_college = any(w in text for w in COLLEGE_WORDS) and not text.endswith(("學士班", "專班"))
            if is_college:
                college = text
            units.append({"id": slug(base), "name_zh": text, "url": base,
                          "type": "college" if is_college else "department",
                          "college_zh": text if is_college else college})
    else:
        log("  could not read the unit directory; using offices only")
    for o in OFFICES:
        base = o["url"]
        if base not in seen:
            seen.add(base)
            units.append({"id": slug(base), "college_zh": None, **o})
    return units
