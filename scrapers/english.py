"""English text for records that NTHU published only in Chinese, without translating.

* Professors without an official English name get a romanized name (Wade-Giles, the
  system most NTHU faculty use), marked as automatic. Full romanization needs the
  optional `pypinyin` package; without it only the surname is romanized, for example
  "Associate Professor Wu (吳貞慧)".
* Labs get "Lab of Prof. <name>".
* Departments get the unit's English name.
Announcements are not translated: the app labels them "Chinese only" instead.
"""
import re
import unicodedata

from .faculty import COMPOUND, SURNAME_MAIN, TITLE_EN

try:
    from pypinyin import Style, lazy_pinyin
except ImportError:          # optional
    lazy_pinyin = None

CJK = re.compile(r"[一-鿿]")


def full_romanization():
    return lazy_pinyin is not None


def _plain(syllable):
    """Wade-Giles as written in Taiwanese names: no apostrophes, accents or tone marks."""
    s = unicodedata.normalize("NFKD", syllable)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z]", "", s.lower().replace("ü", "u"))


def split_name(name_zh):
    n = 2 if name_zh[:2] in COMPOUND else 1
    return name_zh[:n], name_zh[n:]


def romanize(name_zh):
    """'王小明' -> 'Hsiao-Ming Wang' (needs pypinyin), else None."""
    if not lazy_pinyin or not name_zh or not CJK.search(name_zh):
        return None
    sur, given = split_name(name_zh)
    sur_en = SURNAME_MAIN.get(sur) or "".join(_plain(x) for x in lazy_pinyin(sur, style=Style.WADEGILES)).capitalize()
    parts = [_plain(x) for x in lazy_pinyin(given, style=Style.WADEGILES)]
    given_en = "-".join(p.capitalize() for p in parts if p)
    return f"{given_en} {sur_en}".strip() if given_en else sur_en


def professor_title(name_zh, title_zh):
    """English heading for a professor with no official English name, or None."""
    title_en = TITLE_EN.get(title_zh or "")
    full = romanize(name_zh)
    if full:
        return f"{full}, {title_en}" if title_en else full
    sur, _ = split_name(name_zh)
    if sur in SURNAME_MAIN:
        return f"{title_en or 'Prof.'} {SURNAME_MAIN[sur]} ({name_zh})"
    return None


def name_and_title(title_zh_full):
    """'吳貞慧 副教授' -> ('吳貞慧', '副教授')."""
    parts = (title_zh_full or "").split(" ", 1)
    return parts[0], (parts[1] if len(parts) > 1 else None)


def fill(items, unit_names):
    """Add English titles/departments in place. unit_names: {source id: English unit name}.
    Returns how many records got an automatic English name."""
    prof_en = {}
    n = 0
    for it in items:
        if it["kind"] != "professor":
            continue
        name_zh, title_zh = name_and_title(it["title"].get("zh"))
        if it["title"].get("en"):
            prof_en[(it["source"], name_zh)] = it.get("name_en") or it["title"]["en"].split(",")[0]
            continue
        t = professor_title(name_zh, title_zh)
        if t:
            it["title"]["en"] = t
            it["translation"] = "auto_name"
            prof_en[(it["source"], name_zh)] = t.split(",")[0]
            n += 1
    for it in items:
        dept = it.get("department")
        if isinstance(dept, dict) and not dept.get("en") and unit_names.get(it.get("source")):
            dept["en"] = unit_names[it["source"]]
        if it["kind"] == "lab" and not it["title"].get("en"):
            m = re.search(r"主持人：([一-鿿]{2,4})", (it.get("summary") or {}).get("zh") or "")
            pi = m and (prof_en.get((it["source"], m.group(1))) or professor_title(m.group(1), None))
            if pi:
                pi = re.sub(r"^(?:Prof\.|(?:\w+ )*Professor|Lecturer)\s+", "", pi)
                it["title"]["en"] = f"Lab of Prof. {pi}"
                it["translation"] = "auto_name"
                n += 1
    return n
