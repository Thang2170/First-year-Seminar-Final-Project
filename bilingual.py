"""Bilingual information equivalence check (proposal section 3.2).

Translation alone is not enough: the Chinese and English versions must carry
the same facts. For each record we extract facts (dates, amounts, emails,
links) from each language and report what one version has and the other lacks.
"""
import re

EN_MONTHS = {m: i + 1 for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"])}
EN_MONTHS.update({m[:3]: n for m, n in list(EN_MONTHS.items())})

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
URL_RE = re.compile(r"https?://[^\s，。、；）)」\"']+")
ISO_DATE_RE = re.compile(r"\b(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})\b")
ROC_SLASH_RE = re.compile(r"(?<!\d)(\d{2,3})/(\d{1,2})/(\d{1,2})(?!\d)")
ZH_DATE_RE = re.compile(r"(?:(\d{2,4})\s*年\s*)?(\d{1,2})\s*月\s*(\d{1,2})\s*[日號]")
EN_DATE_RE = re.compile(
    r"\b(" + "|".join(sorted(EN_MONTHS, key=len, reverse=True)) + r")\.?\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s*(\d{4}))?",
    re.IGNORECASE)
EN_DATE_DMY_RE = re.compile(
    r"\b(\d{1,2})\s+(" + "|".join(sorted(EN_MONTHS, key=len, reverse=True)) + r")\b", re.IGNORECASE)
EN_RANGE_RE = re.compile(
    r"\b(" + "|".join(sorted(EN_MONTHS, key=len, reverse=True)) + r")\.?\s+(\d{1,2})\s*[-–~]\s*(\d{1,2})\b",
    re.IGNORECASE)
AMOUNT_RE = re.compile(
    r"(?:NT\$|NTD|TWD|新[臺台]幣|台幣)\s*(\d[\d,]*(?:\.\d+)?)\s*(萬)?"
    r"|(\d[\d,]*(?:\.\d+)?)\s*(萬)?\s*元")


def _year(y):
    if not y:
        return None
    y = int(y)
    return y + 1911 if y < 1911 else y  # ROC (Minguo) year -> Gregorian


def extract_dates(text):
    """Return {'MM-DD'} for every date mentioned. Year is dropped on purpose:
    one version often writes the year and the other does not."""
    out = set()
    if not text:
        return out
    for _, m, d in ISO_DATE_RE.findall(text):
        out.add(f"{int(m):02d}-{int(d):02d}")
    for _, m, d in ROC_SLASH_RE.findall(text):
        if 1 <= int(m) <= 12:
            out.add(f"{int(m):02d}-{int(d):02d}")
    for _, m, d in ZH_DATE_RE.findall(text):
        out.add(f"{int(m):02d}-{int(d):02d}")
    for mon, d, _ in EN_DATE_RE.findall(text):
        out.add(f"{EN_MONTHS[mon.lower()]:02d}-{int(d):02d}")
    for d, mon in EN_DATE_DMY_RE.findall(text):
        out.add(f"{EN_MONTHS[mon.lower()]:02d}-{int(d):02d}")
    # ranges inside one month: "April 1-14" / "April 1–14" -> also the end day
    for mon, _, d2 in EN_RANGE_RE.findall(text):
        out.add(f"{EN_MONTHS[mon.lower()]:02d}-{int(d2):02d}")
    return out


def extract_amounts(text):
    out = set()
    if not text:
        return out
    for a1, wan1, a2, wan2 in AMOUNT_RE.findall(text):
        num, wan = (a1, wan1) if a1 else (a2, wan2)
        value = float(num.replace(",", ""))
        if wan:
            value *= 10000
        out.add(int(value))
    return out


def extract_facts(*texts):
    text = " ".join(t for t in texts if t)
    return {
        "dates": extract_dates(text),
        "amounts": extract_amounts(text),
        "emails": {e.lower() for e in EMAIL_RE.findall(text)},
        "links": {u.rstrip(".,") for u in URL_RE.findall(text)},
    }


FIELDS = [("title", "Title", "標題"), ("summary", "Description", "內容說明"),
          ("elig", "Eligibility", "申請資格")]
FACT_LABELS = {"dates": ("Date", "日期"), "amounts": ("Amount", "金額"),
               "emails": ("Contact email", "聯絡信箱"), "links": ("Link", "連結")}
MIN_EN_ZH_RATIO = 1.3  # English text is normally 2-4x longer than Chinese, in characters


def check(rec):
    """rec: dict-like with title_en/zh, summary_en/zh, elig_en/zh.
    Returns a list of issues: {severity, code, en, zh, missing_in}."""
    issues = []
    has_en = any(rec[f"{f}_en"] for f, *_ in FIELDS)
    has_zh = any(rec[f"{f}_zh"] for f, *_ in FIELDS)
    if not has_zh or not has_en:
        missing = "zh" if not has_zh else "en"
        return [{"severity": "error", "code": "no_version", "missing_in": missing,
                 "en": f"No {'Chinese' if missing == 'zh' else 'English'} version at all",
                 "zh": f"完全沒有{'中文' if missing == 'zh' else '英文'}版本"}]

    for f, en_label, zh_label in FIELDS:
        en, zh = rec[f"{f}_en"], rec[f"{f}_zh"]
        if bool(en) != bool(zh):
            missing = "en" if not en else "zh"
            issues.append({"severity": "error", "code": "missing_field", "missing_in": missing,
                           "en": f"{en_label} is missing in the {'English' if missing == 'en' else 'Chinese'} version",
                           "zh": f"{'英文' if missing == 'en' else '中文'}版本缺少「{zh_label}」"})

    f_en = extract_facts(rec["title_en"], rec["summary_en"], rec["elig_en"])
    f_zh = extract_facts(rec["title_zh"], rec["summary_zh"], rec["elig_zh"])
    for kind, (en_label, zh_label) in FACT_LABELS.items():
        for missing, have, lack in (("en", f_zh, f_en), ("zh", f_en, f_zh)):
            for v in sorted(have[kind] - lack[kind], key=str):
                shown = f"NT${v:,}" if kind == "amounts" else v
                issues.append({"severity": "error", "code": f"missing_{kind}", "missing_in": missing,
                               "en": f"{en_label} '{shown}' appears only in the {'Chinese' if missing == 'en' else 'English'} version",
                               "zh": f"{zh_label}「{shown}」只出現在{'中文' if missing == 'en' else '英文'}版本"})

    s_en, s_zh = rec["summary_en"] or "", rec["summary_zh"] or ""
    if s_en and s_zh and len(s_zh) >= 40 and len(s_en) / len(s_zh) < MIN_EN_ZH_RATIO:
        issues.append({"severity": "warning", "code": "en_too_short", "missing_in": "en",
                       "en": f"English description is much shorter than the Chinese one ({len(s_en)} vs {len(s_zh)} characters); details may be missing",
                       "zh": f"英文說明遠短於中文（{len(s_en)}字元對{len(s_zh)}字），可能缺漏內容"})
    return issues


def score(issues):
    """0-100 equivalence score for display."""
    penalty = sum(30 if i["severity"] == "error" else 15 for i in issues)
    return max(0, 100 - penalty)
