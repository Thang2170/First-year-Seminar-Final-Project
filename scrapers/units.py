"""The list of NTHU academic units (colleges, departments, institutes, programs),
read from the official unit directory on www.nthu.edu.tw."""
import re
from urllib.parse import urlsplit

from .htmltext import parse

DIRECTORY = "https://www.nthu.edu.tw/units/education"
# the official English list of colleges, departments and programs
EN_DIRECTORY = "https://nthu-en.site.nthu.edu.tw/p/404-1003-77287.php"

# links on the directory page that are portals, not academic units
NOT_UNITS = ("通訊錄", "捐款", "English", "International Students", "僑", "陸", "校友", "學生家長",
             "未來學生", "NTHU Today", "高雄校區", "圖書館", "計通中心", "招生專區", "校務資訊系統",
             "清華發展策略", "清華科技園", "3D校園導覽", "獎學金", "社團資訊", "清華影音網", "合校停招",
             "網站導覽", "行事曆", "在校生", "教職員", "訪 客", "訪客", "校友")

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


# units missing from the official English list: our own translations (not official names)
EN_TRANSLATED = {
    "ieem": "Department of Industrial Engineering and Engineering Management",
    "iem": "In-service Master Program in Industrial Engineering and Engineering Management",
    "bme": "Institute of Biomedical Engineering",
    "space": "Institute of Space Engineering",
    "fl": "Department of Foreign Languages and Literature",
    "his": "Institute of History",
    "iosoc": "Institute of Sociology",
    "iicsust": "International Master's Program in Inter-Asia Cultural Studies",
    "sinophone": "Institute of Sinophone Literatures",
    "med": "Post-Baccalaureate Program in Medicine",
    "mpmi": "Master's Program in Medical Informatics",
    "bioindustry-life": "Ph.D. Program in Biotech Industry",
    "dee": "Department of Electrical Engineering",
    "iis": "Institute of Information Security",
    "dualemba": "Dual EMBA Program",
    "hba": "In-service Master Program in Health Policy and Management (HBA)",
    "doei": "Department of English Instruction",
    "ecse": "In-service Master Program in Early Childhood Special Education",
    "cwemaster": "In-service Master Program in Waldorf Education",
    "steam": "In-service Master Program in Interdisciplinary STEAM Education",
    "spcm": "In-service Master Program in Psychology and Counseling (Singapore)",
    "es": "Ph.D. Program in Education Sciences",
    "technoart": "Institute of Technology and Art",
    "cos": "College of Sustainability",
    "stmp": "Master's Program in Sustainability Technology",
    "poaacl": "Office of Academic Affairs (college-level programs)",
    "aimsfellows": "Executive Master Program in AI and Intelligent Manufacturing (AIMS Fellows)",
    "bai": "Ph.D. Program in Biomedical Artificial Intelligence",
    "radmd": "In-service Master Program in Regulatory Science of Drugs and Medical Devices",
    "qtam": "Ph.D. Program in Quantum Technology and Advanced Materials",
    "pfmi": "Ph.D. Program in Advanced Functional Materials Industry",
    "tssls": "Degree Program in Advanced Light Source Technology",
}


def _key(url):
    """Unit key of a link on the English list: chem-en.site.nthu.edu.tw -> chem."""
    k = slug(f"{urlsplit(url).scheme}://{urlsplit(url).netloc}/")
    return re.sub(r"-en$", "", k)


def english_names(fetcher, log=print):
    """{unit id: official English name} from NTHU's English 'Departments by Colleges' page."""
    html = fetcher.get(EN_DIRECTORY)
    if not html:
        log("  could not read the English unit list")
        return {}
    _, links = parse(html, EN_DIRECTORY)
    names = {}
    for url, text in links:
        text = re.sub(r"\s+", " ", (text or "")).strip().replace("Internaional", "International")
        host = urlsplit(url).netloc.lower()
        if not text or "nthu" not in host or host.startswith(("nthu-en.", "my.", "www.nthu.")):
            continue
        if text in ("Campus Life", "Academic Info System", "Information for parents", "University Science Park"):
            continue
        names.setdefault(_key(url), text[0].upper() + text[1:])
    return names


def load_units(fetcher, log=print):
    html = fetcher.get(DIRECTORY)
    units, seen = [], set()
    college = None
    if html:
        _, links = parse(html, DIRECTORY)
        for url, text in links:
            if "nthu.edu.tw" not in url or not text or any(w in text for w in NOT_UNITS):
                continue
            if "/units/" in url or urlsplit(url).netloc.lower() == "www.nthu.edu.tw":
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
    official = english_names(fetcher, log)
    for u in units:
        if official.get(u["id"]):
            u["name_en"] = official[u["id"]]
            u["name_en_official"] = True
        elif u["id"] in EN_TRANSLATED and not u.get("name_en"):
            u["name_en"] = EN_TRANSLATED[u["id"]]
    return units
