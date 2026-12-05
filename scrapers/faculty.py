"""Professors and labs from NTHU department websites.

For every unit: find the faculty pages from the site menu (專任師資, 師資介紹, Faculty...),
read each person card (name, title, research areas, lab, personal page), then do the
same on the English version of the page and pair the two by the card's link or order.
No e-mail addresses or phone numbers are kept.
"""
import hashlib
import re
from urllib.parse import urlsplit

from . import extract, rpage
from .htmltext import parse

FAC_GOOD = [("專任師資", 0), ("專任教師", 0), ("專任教授", 0), ("教授成員", 1), ("師資介紹", 1), ("教職人員", 2), ("教職員", 3), ("教授群", 1), ("師資陣容", 1),
            ("師資簡介", 1), ("師資團隊", 1), ("教師團隊", 1), ("教師介紹", 1), ("學程師資", 2), ("系所教師", 2),
            ("師資", 3), ("教師", 4), ("Faculty", 2), ("faculty", 2), ("系所成員", 5), ("本所成員", 5), ("所成員", 5),
            ("成員", 6), ("People", 6), ("總表", 3)]
FAC_BAD = ("兼任", "退休", "榮退", "甄聘", "誠徵", "徵", "申請", "法規", "評量", "獎", "賀", "專訪", "帳號", "心理師",
           "事務", "業界", "歷任", "行政", "職員", "學生", "系學會", "助理", "博士後", "訪問", "諮商", "委員", "研究生",
           "校友", "系友", "博士生", "碩士生", "大學部", "Staff", "Student", "Alumni", "Adjunct", "Emerit", "Retire",
           "Part-Time", "Part-time", "part-time", "Visiting")
LAB_GOOD = ("實驗室", "研究室一覽", "研究實驗室", "研究團隊", "Lab", "LAB", "Laborator")
LAB_BAD = ("使用規則", "借用", "預約", "申請", "安全", "教學實驗室", "規範", "表單", "門禁", "環安")

SURNAMES = set("陳林黃張李王吳劉蔡楊許鄭謝郭洪曾邱廖賴周徐蘇葉莊呂江何蕭羅高潘簡朱鍾彭游詹胡施沈余趙盧梁顏柯孫魏翁戴范宋方"
               "鄧杜傅侯曹薛丁卓阮馬董温溫唐藍石蔣古紀姚連馮歐程湯黃田康姜白汪鄒尤巫鐘黎涂龔嚴韓袁金童陸夏柳凃邵錢伍倪"
               "溫于譚駱熊任甘秦顧毛章史官萬俞雷粘饒張闕凌崔尹孔辛武辜陶段龍韋葛池孟褚殷麥賀賈莫文管關向包丘梅華利裴樊房"
               "全佘左花安鮑郝穆塗邢蒲成谷常閻練盛鄔耿聶符申祝繆陽解曲岳齊應單舒畢喬龐翟牛鄞桂仲易冉時郁苗車植羅容戚"
               "原卜幸蘭臧酈沙麻冷寇薄裘楚喻嵇聞芮屈項竇巴明宗游")
COMPOUND = ("歐陽", "司馬", "諸葛", "上官", "東方", "皇甫", "司徒", "張簡", "范姜", "周黃", "徐辜", "陳李")

TITLE_ZH = ["清華講座教授", "國家講座教授", "講座教授", "特聘講座教授", "特聘研究講座教授", "特聘教授", "終身特聘教授",
            "榮譽講座教授", "榮譽教授", "名譽教授", "合聘教授", "合聘副教授", "合聘助理教授", "專案教授", "專案副教授",
            "專案助理教授", "客座教授", "副教授", "助理教授", "教授", "講師", "副研究員", "助研究員", "研究員"]
TITLE_EN = {"清華講座教授": "Tsing Hua Chair Professor", "國家講座教授": "National Chair Professor",
            "講座教授": "Chair Professor", "特聘講座教授": "Distinguished Chair Professor",
            "特聘研究講座教授": "Distinguished Research Chair Professor", "特聘教授": "Distinguished Professor",
            "終身特聘教授": "Lifetime Distinguished Professor", "榮譽講座教授": "Honorary Chair Professor",
            "榮譽教授": "Honorary Professor", "名譽教授": "Professor Emeritus", "合聘教授": "Joint Appointment Professor",
            "合聘副教授": "Joint Appointment Associate Professor", "合聘助理教授": "Joint Appointment Assistant Professor",
            "專案教授": "Project Professor", "專案副教授": "Project Associate Professor",
            "專案助理教授": "Project Assistant Professor", "客座教授": "Visiting Professor",
            "副教授": "Associate Professor", "助理教授": "Assistant Professor", "教授": "Professor",
            "講師": "Lecturer", "副研究員": "Associate Research Fellow", "助研究員": "Assistant Research Fellow",
            "研究員": "Research Fellow"}
TITLE_RE = re.compile("(" + "|".join(sorted(TITLE_ZH, key=len, reverse=True)) + ")")
EN_TITLE_RE = re.compile(r"((?:Distinguished |Chair |Honorary |Adjunct |Joint |Visiting |Tsing Hua |Lifetime |Research )*"
                         r"(?:(?:Associate|Assistant) )?Professor(?: Emeritus)?|Lecturer|(?:Associate |Assistant )?Research Fellow)")
NOT_NAME = ("教授", "講師", "研究", "實驗", "主任", "所長", "院長", "系主", "電話", "信箱", "領域", "專長", "學歷", "博士",
            "碩士", "大學", "分機", "辦公", "師資", "成員", "介紹", "學程", "學系", "首頁", "公告", "專任", "合聘", "兼任",
            "退休", "職稱", "姓名", "網站", "個人", "最新", "消息", "活動", "課程", "招生", "聯絡", "地址", "簡介",
            "本系", "本所", "本院", "清華", "國立", "中心", "組長", "教師", "副教", "助理", "職員", "行政")
RESEARCH_RE = re.compile(r"(研究專長|研究領域|學術專長|專長領域|學術領域|研究方向|研究興趣|研究主題|教學專長|專長|"
                         r"Research Interests?|Research Areas?|Research Fields?|Research Topics?|Expertise|Specialt(?:y|ies)|Interests?)"
                         r"\s*[:：]?\s*(.*)", re.I)
EDU_RE = re.compile(r"(最高學歷|學歷|Education|Ph\.?\s?D\.?)\s*[:：]?\s*(.*)", re.I)
LAB_RE = re.compile(r"([一-鿿A-Za-z0-9&\-·．]{2,40}?(?:實驗室|研究室|研究群|Laboratory|Lab|LAB))(?![：:]\s*\S*\d)")
LABEL_RE = re.compile(r"^[一-鿿A-Za-z ]{1,12}\s*[:：]")
EN_NAME_RE = re.compile(r"^(?:Prof\.?\s+|Dr\.?\s+)?([A-Z][a-zA-Z]*(?:[-‐'][A-Za-z]+)?(?:,?\s+[A-Z][a-zA-Z]+(?:[-‐'][A-Za-z]+)?){1,3})$")
STRIP = "◆●■•★☆▶►※○◎◇□▪▲△♦◉-–— \t|:："
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+\s*(?:@|\(at\)|\[at\])\s*[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
PHONE_RE = re.compile(r"(?:\(?0\d{1,2}\)?[-\s]?\d{3,4}[-\s]?\d{3,4}|分機\s*\d+|#\s*\d{4,6}|ext\.?\s*\d+)", re.I)


LAB_NOT = ("教師研究室", "個人網頁", "網頁", "教學實驗室", "本系", "研究室電話", "實驗室電話", "辦公室", "研究室位置",
           "研究實驗室", "研究室一覽", "實驗室介紹", "實驗室網站", "實驗室網頁", "Lab網站")


def clean_lab(cand):
    cand = re.sub(r"^(?:實驗室|研究室|Lab|LAB)\s*(?:名稱)?\s*[:：]?\s*", "", cand.strip())
    cand = re.sub(r"^[一-鿿]{1,3}老師\s*[-－–:：]\s*", "", cand)   # 婉菁老師-工商心理實驗室
    cand = cand.strip(STRIP + "（()")
    if len(cand) < 4 or re.search(r"\d{3}", cand) or any(cand.startswith(b) or cand == b for b in LAB_NOT):
        return None
    if cand in ("實驗室", "研究室", "Lab", "Laboratory"):
        return None
    return cand


KNOWN_LABELS = {"研究室", "實驗室", "分機", "電話", "Email", "E-mail", "email", "學歷", "最高學歷", "辦公室", "個人網頁",
                "研究領域", "研究專長", "專長", "職稱", "Office", "Tel", "Phone", "Website", "Homepage", "傳真", "Fax",
                "Research", "Education", "Research Interests"}


def _valid_name(tok):
    if not (2 <= len(tok) <= 4) or not all("一" <= c <= "鿿" for c in tok):
        return False
    if any(w in tok for w in NOT_NAME):
        return False
    return tok[0] in SURNAMES or tok[:2] in COMPOUND


def name_of(line):
    """(chinese_name, title) if the line starts with a person's name, else (None, None)."""
    s = line.strip(STRIP)
    s = re.sub(r"^(?:姓名|Name)\s*[:：]\s*", "", s)
    m = re.match(r"^([一-鿿]{2,4}?)\s*(?:" + TITLE_RE.pattern + r")", s)
    if m and _valid_name(m.group(1)):
        return m.group(1), m.group(2)
    m = re.match(r"^([一-鿿]{2,4})(?=$|[\s|（(：:,，/、]|[A-Za-z])", s)
    if m and _valid_name(m.group(1)):
        t = TITLE_RE.search(s[m.end():m.end() + 20])
        return m.group(1), (t.group(1) if t else None)
    return None, None


EN_NOT_NAME = ("University", "Institute", "Department", "College", "Center", "Centre", "Lab", "School", "National",
               "Taiwan", "Tsing", "Hua", "Research", "Science", "Engineering", "Office", "Phone", "Email", "Ext",
               "Room", "Faculty", "Member", "Staff", "Home", "Contact")


def clean_en_name(s):
    """'Associate Professor Huei-Ru Chen' -> 'Huei-Ru Chen'; reject things that are not names."""
    s = re.sub(r"^(?:(?:Distinguished|Chair|Honorary|Adjunct|Joint|Visiting|Associate|Assistant|Tsing Hua|Lifetime|Research)\s+)*"
               r"(?:Professor|Prof\.?|Dr\.?|Lecturer)\s+", "", (s or "").strip())
    words = [w for w in re.split(r"[\s,]+", s) if w]
    if len(words) < 2 or any(w.strip(",.") in EN_NOT_NAME for w in words) or "Professor" in s:
        return None
    # romanized Taiwanese names: hyphenated given name, "Surname, Given", or a known surname
    if "-" in s or "," in s or any(w.strip(".").lower() in ROMAN_SURNAMES for w in (words[0], words[-1])):
        return s
    return None


ROMAN_SURNAMES = set("""chen lin huang chang lee li wang wu liu tsai yang hsu cheng hsieh kuo hung tseng chiu liao lai chou
su yeh chuang lu chiang ho hsiao lo kao pan chien chu chung peng yu hu shih shen chao liang yen ko sun wei tai fan fang sung
teng tu fu hou tsao hsueh ting juan ma tung wen tang lan ku kang chi yao lien feng ou tsou jou shieh perng wong kuan tsai
chan cheung leung lam ng tan lim goh ong teo koh tay wee jiang zhang zhao zhou xu sun zhu gao guo he luo xie han tian tsui
yin kung kuang lung mao shao tsang wan weng yuan chin chuang hsiung hsiang huo jen lou mei mu nieh pai pei pi shu sze tao
tien tsay tsui tzeng wey yi yin yung""".split())


EN_TITLE_TAIL = re.compile(r"\s*(?:[,，(（/|]\s*|\s+)(?:Distinguished|Chair|Associate|Assistant|Adjunct|Joint|Visiting|"
                           r"Honorary|Lifetime|Research|Professor|Prof\.|Lecturer|Dean|Director|Chairman)\b.*$")


def en_name_in(line):
    """The English name in a line such as 'I-Chun Tsai, Professor & Chairman' or '蔡怡純 I-Chun Tsai'."""
    ls = re.sub(r"[（(][^)）]*[一-鿿][^)）]*[)）]", " ", line)          # "Ng, Chon-Ip (吳俊業)"
    ls = re.sub(r"^[一-鿿]{2,4}\s*", "", ls.strip(STRIP)).strip(STRIP)
    for cand in (ls, EN_TITLE_TAIL.sub("", ls).strip(STRIP)):
        m = EN_NAME_RE.match(cand)
        if m and clean_en_name(m.group(1)):
            return clean_en_name(m.group(1))
    return None


def _clean(text):
    text = EMAIL_RE.sub("", text)
    return PHONE_RE.sub("", text)


def parse_person(lines, links, page_url):
    """One person from the lines of a card / block. Returns a dict or None."""
    name, title = None, None
    for l in lines[:4]:
        name, title = name_of(l)
        if name:
            break
    if not name:
        return None
    joined = "\n".join(lines)
    if not title:
        t = TITLE_RE.search(joined)
        title = t.group(1) if t else None
    en_name, en_title, research, edu, lab = None, None, [], None, None
    for i, l in enumerate(lines):
        ls = l.strip(STRIP)
        if not en_name and i < 5:
            en_name = en_name_in(ls)
        if not en_title:
            m = EN_TITLE_RE.search(ls)
            if m:
                en_title = m.group(1)
        m = RESEARCH_RE.match(ls)
        if m and not research:
            rest = m.group(2).strip(STRIP)
            if rest in KNOWN_LABELS:
                rest = ""
            if rest:
                research.append(rest)
            else:
                for nxt in lines[i + 1:i + 8]:
                    n = nxt.strip(STRIP)
                    if not n or n in KNOWN_LABELS or LABEL_RE.match(n) or RESEARCH_RE.match(n) or EDU_RE.match(n):
                        break
                    research.append(n)
        m = EDU_RE.match(ls)
        if m and not edu:
            edu = (m.group(2) or "").strip(STRIP)[:80] or None
            if not edu and i + 1 < len(lines) and lines[i + 1].strip(STRIP) not in KNOWN_LABELS:
                edu = lines[i + 1].strip(STRIP)[:80] or None
        if not edu and re.search(r"(博士|Ph\.?\s?D)", ls) and len(ls) < 60:
            edu = ls
        if not lab:
            for m in LAB_RE.finditer(ls):
                cand = clean_lab(m.group(1))
                if cand:
                    lab = cand
                    break
    research_s = _clean("、".join(dict.fromkeys(r for r in research if r)))[:300] or None
    home, detail = None, None
    host = urlsplit(page_url).netloc
    for u, t in links:
        if u.startswith("mailto:") or re.search(r"\.(jpg|jpeg|png|gif|pdf|docx?)$", u, re.I):
            continue
        p = urlsplit(u)
        if p.netloc == host and re.search(r"/p/(4\d\d|450)-", p.path) and not detail:
            detail = u
        elif p.netloc and p.netloc != host and "facebook" not in p.netloc and not home:
            if any(k in (t or "") for k in ("個人", "網站", "網頁", "Homepage", "Website", "Lab", "實驗室", "Personal", "more", "More")) \
                    or not t or t == name or len(t) > 6:
                home = u
    return {"name_zh": name, "title_zh": title, "name_en": en_name, "title_en": en_title,
            "research": research_s, "education": _clean(edu or "")[:100] or None, "lab": lab,
            "homepage": home, "detail_url": detail}


def people_on(html, url):
    """All people on a faculty page: card layout first, then a line-by-line fallback."""
    main = extract.main_html(html)
    out, seen = [], set()
    cs = extract.cards(main)
    if len(cs) >= 2:
        for c in cs:
            text, links = parse(c, url)
            alts = [re.sub(r"(圖片|照片|相片)$", "", a).strip() for a in re.findall(r'alt="([^"]+)"', c)]
            lines = [a for a in alts if re.search(r"[一-鿿]", a)][:1] + [l for l in text.split("\n") if l.strip()]
            p = parse_person(lines, links, url)
            if p and p["name_zh"] not in seen:
                seen.add(p["name_zh"])
                out.append(p)
    if len(out) < 2:
        text, links = parse(main, url)
        lines = [l for l in text.split("\n") if l.strip()]
        starts = [i for i, l in enumerate(lines) if len(l) <= 40 and name_of(l)[0]]
        for a, b in zip(starts, starts[1:] + [len(lines)]):
            block = lines[a:min(b, a + 25)]
            p = parse_person(block, [], url)
            if p and p["name_zh"] not in seen and (p["title_zh"] or p["research"]):
                # links: the ones whose text is the person's name
                for u, t in links:
                    if t and p["name_zh"] in t:
                        p["detail_url"] = p["detail_url"] or u
                seen.add(p["name_zh"])
                out.append(p)
    return out


def _score(text, table):
    for word, s in table:
        if word in text:
            return s
    return None


def faculty_links(html, url):
    """Faculty pages linked from a page, best first."""
    out = []
    for u, t in rpage.site_links(html, url):
        if len(t) > 30 or any(b in t for b in FAC_BAD) or "nthu.edu.tw" not in u:
            continue
        if re.search(r"\.(pdf|jpg|png|docx?)$", u, re.I) or "mobileads" in u:
            continue
        s = _score(t, FAC_GOOD)
        if s is not None:
            out.append((s, t, u))
    out.sort(key=lambda x: x[0])
    seen, res = set(), []
    for s, t, u in out:
        k = u.replace("http://", "https://").split("?")[0]
        if k not in seen:
            seen.add(k)
            res.append((t, u))
    return res


def lab_links(html, url):
    out, seen = [], set()
    for u, t in rpage.site_links(html, url):
        if len(t) > 16 or not any(g in t for g in LAB_GOOD) or any(b in t for b in LAB_BAD):
            continue
        if "mobileads" in u or re.search(r"\.(pdf|jpg|png)$", u, re.I):
            continue
        k = u.replace("http://", "https://").split("?")[0]
        if k not in seen:
            seen.add(k)
            out.append((t, u))
    return out


def ajax_lists(html, url, bad=FAC_BAD):
    """List modules that the page loads with JavaScript (often one per tab) -> their
    plain list-page URLs. Tabs whose label is in `bad` (e.g. adjunct, retired) are skipped."""
    m = rpage.SITE_RE.search(url)
    sid = m.group(1) if m else rpage.site_id(html)
    if not sid:
        return []
    base = rpage.base_of(url)
    labels = {pane: re.sub(r"<[^>]+>", "", t).strip()
              for pane, t in re.findall(r'href="#(cmb_[0-9_]+)"[^>]*>(.*?)</a>', html or "", re.S)}
    out = []
    for m in re.finditer(r'<div class="tab-pane[^"]*" id="(cmb_[0-9_]+)">(.*?)</div>\s*(?:<script>(.*?)</script>)?', html or "", re.S):
        pane, body = m.group(1), m.group(0)
        nb = re.search(r"mobile_rcg_mstr&Nbr=(\d+)", body)
        label = labels.get(pane, "")
        if nb and not any(b in label for b in bad):
            out.append(f"{base}/p/403-{sid}-{nb.group(1)}.php?Lang=zh-tw")
    if not out and not labels:
        for nbr in re.findall(r"mobile_rcg_mstr&Nbr=(\d+)", html or ""):
            out.append(f"{base}/p/403-{sid}-{nbr}.php?Lang=zh-tw")
    return out


def _key(p):
    """Pairing key between the Chinese and English page: the card's own link id."""
    u = p.get("detail_url") or ""
    m = re.search(r"/p/\d+-\d+-(\d+)", u)
    return m.group(1) if m else None


def _pid(unit_id, name):
    return "prof-" + unit_id + "-" + hashlib.sha1(name.encode()).hexdigest()[:8]


def scrape_unit(fetcher, unit, home_html, log=print, en_pages=True, detail_limit=0):
    """Return (professors, labs) for one unit."""
    url = unit["url"]
    profs, by_name = [], {}
    pages = faculty_links(home_html, url)[:3]
    visited = set()

    def visit(page_url, depth):
        k = page_url.replace("http://", "https://").split("?")[0]
        if k in visited or len(visited) > 10:
            return
        visited.add(k)
        h = fetcher.get(page_url)
        if not h:
            return
        found = people_on(h, page_url)
        if en_pages and found and rpage.site_id(h):
            eh = fetcher.get(rpage.lang_url(page_url, "en"))
            en = people_on_en(eh, page_url) if eh else []
            pair(found, en)
        for p in found:
            if p["name_zh"] not in by_name:
                p["source_url"] = page_url
                by_name[p["name_zh"]] = p
                profs.append(p)
        if len(found) < 2 and depth < 2:
            subs = [u for _, u in faculty_links(h, page_url)] + ajax_lists(h, page_url)
            # cards on hub pages link straight to group pages (e.g. 總表, 奈米材料組)
            rows, _, _ = rpage.parse_list(extract.main_html(h), page_url)
            subs += [r["url"] for r in rows if "nthu.edu.tw" in r["url"]][:8]
            for su in subs[:8]:
                visit(su, depth + 1)

    for _, pu in pages:
        visit(pu, 0)
        if len(profs) >= 4:
            break

    if en_pages and profs and any(not p.get("name_en") for p in profs) and "mobileloadmod" in (home_html or ""):
        english_faculty(fetcher, url, profs)

    # personal detail pages fill in missing research areas (full mode only)
    n = 0
    for p in profs:
        if n >= detail_limit:
            break
        if p.get("research") or not p.get("detail_url") or "nthu.edu.tw" not in p["detail_url"]:
            continue
        h = fetcher.get(p["detail_url"])
        n += 1
        if not h:
            continue
        d = rpage.parse_detail(h, p["detail_url"])
        q = parse_person([l for l in (p["name_zh"] + "\n" + d["text"]).split("\n") if l.strip()], d["links"], p["detail_url"])
        if q:
            for f in ("research", "lab", "education", "homepage", "name_en", "title_en"):
                p[f] = p.get(f) or q.get(f)

    labs = scrape_labs(fetcher, unit, home_html, profs, log)
    return profs, labs


def english_faculty(fetcher, url, profs):
    """Most sites keep their English faculty list on its own page (not the Chinese page with
    ?Lang=en). Find it from the English home page and pair people by their card's link id."""
    eu = rpage.lang_url(url, "en")
    eh = fetcher.get(eu)
    if not eh:
        return
    en, seen = [], set()
    todo = [u for _, u in faculty_links(eh, eu)[:3]]
    while todo and len(seen) < 8:
        pu = todo.pop(0)
        k = pu.split("?")[0]
        if k in seen:
            continue
        seen.add(k)
        h = fetcher.get(rpage.lang_url(pu, "en"))
        if not h:
            continue
        found = people_on_en(h, pu)
        en += found
        if len(found) < 2:      # a hub page: follow its tabs / sub-lists
            todo += [rpage.lang_url(u, "en") for u in ajax_lists(h, pu)][:6]
    pair([p for p in profs if not p.get("name_en")], en)


def people_on_en(html, url):
    """People on the English page: names are Latin, so match the card's first line."""
    main = extract.main_html(html)
    out = []
    for c in extract.cards(main):
        text, links = parse(c, url)
        lines = [l.strip(STRIP) for l in text.split("\n") if l.strip(STRIP)]
        if not lines:
            continue
        name = next((n for n in map(en_name_in, lines[:2]) if n), None)
        if not name:
            continue
        zh = next((t for l in lines[:3] for t in re.findall(r"[一-鿿]{2,4}", l) if _valid_name(t)), None)
        p = {"name_en": name, "name_zh": zh, "title_en": None, "research_en": None, "detail_url": None}
        for l in lines[:6]:
            t = EN_TITLE_RE.search(l)
            if t:
                p["title_en"] = t.group(1)
                break
        for i, l in enumerate(lines):
            r = re.match(r"(Research Interests?|Research Areas?|Research Fields?|Expertise|Specialt(?:y|ies)|Interests?)\s*[:：]?\s*(.*)", l, re.I)
            if r:
                rest = r.group(2).strip()
                if not rest:
                    rest = ", ".join(x for x in lines[i + 1:i + 6] if not LABEL_RE.match(x))
                p["research_en"] = _clean(rest)[:300] or None
                break
        host = urlsplit(url).netloc
        for u, _ in links:
            if urlsplit(u).netloc == host and re.search(r"/p/(4\d\d|450)-", u):
                p["detail_url"] = u
                break
        out.append(p)
    return out


# how common surnames are written in English (Wade-Giles as used in Taiwan, pinyin, Hong Kong
# and Southeast Asian spellings); used to reject a wrong Chinese-English pairing
_SURNAME_SPELLINGS = {
    "陳": "chen tan chan chin", "林": "lin lim lam ling", "黃": "huang hwang wong ng hwong", "黄": "huang hwang wong ng",
    "張": "chang zhang cheung chong", "李": "lee li lie lei", "王": "wang wong ong", "吳": "wu woo ng goh wuu",
    "劉": "liu lau lew lieu", "蔡": "tsai tsay cai choi chua", "楊": "yang yeung young", "許": "hsu xu hui shu hsiu",
    "鄭": "cheng zheng jeng tay", "謝": "hsieh shieh xie tse sie", "郭": "kuo guo kwok", "洪": "hung hong",
    "曾": "tseng tzeng zeng tsang tsen", "邱": "chiu qiu chio khoo", "廖": "liao liu", "賴": "lai", "周": "chou zhou chow jou",
    "徐": "hsu xu shu hsui", "蘇": "su soo sou", "葉": "yeh ye yip yap", "莊": "chuang zhuang chong", "呂": "lu lyu lue leu lui lu",
    "江": "chiang jiang kong", "何": "ho he", "蕭": "hsiao xiao siu shiao", "羅": "lo luo law loh", "高": "kao gao ko",
    "潘": "pan poon", "簡": "chien jian", "朱": "chu zhu choo", "鍾": "chung zhong", "鐘": "chung zhong", "彭": "peng perng pang",
    "游": "yu you yo", "詹": "chan zhan jan", "胡": "hu wu hoo", "施": "shih shi sze", "沈": "shen sim", "余": "yu yue",
    "趙": "chao zhao chiu", "盧": "lu lo lou loo", "梁": "liang leung", "顏": "yen yan", "柯": "ko ke kuo", "孫": "sun suen",
    "魏": "wei", "翁": "weng ong", "戴": "tai dai", "范": "fan", "方": "fang fong", "宋": "sung song", "鄧": "teng deng tang",
    "杜": "tu du to", "傅": "fu foo", "侯": "hou hau", "曹": "tsao cao tso", "薛": "hsueh xue sueh shueh", "丁": "ting ding",
    "卓": "cho chuo zhuo", "阮": "juan ruan yuen nguyen", "馬": "ma", "董": "tung dong", "溫": "wen wan", "温": "wen wan",
    "唐": "tang tong", "藍": "lan", "石": "shih shi", "蔣": "chiang jiang", "古": "ku gu koo", "紀": "chi ji kee",
    "姚": "yao yiu", "連": "lien lian", "馮": "feng fung fong", "歐": "ou au", "程": "cheng chen", "湯": "tang tong",
    "田": "tien tian", "康": "kang kong", "姜": "chiang jiang keung", "白": "pai bai pak", "汪": "wang wong",
    "鄒": "tsou zou chou chow", "尤": "yu you", "巫": "wu", "黎": "li lai", "涂": "tu", "龔": "kung gong", "嚴": "yen yan",
    "韓": "han hon", "袁": "yuan yuen", "金": "chin jin kim", "童": "tung tong", "陸": "lu luk", "夏": "hsia xia ha",
    "邵": "shao", "錢": "chien qian", "伍": "wu ng", "倪": "ni ngai", "譚": "tan tam", "駱": "lo luo lok",
    "熊": "hsiung xiong hung", "任": "jen ren yam", "秦": "chin qin", "顧": "ku gu koo", "毛": "mao", "章": "chang zhang",
    "史": "shih shi", "孔": "kung kong", "陶": "tao", "崔": "tsui cui choi", "聶": "nieh nie", "葛": "ko ge kot",
    "齊": "chi qi", "賀": "ho he", "麥": "mai mak", "龍": "lung long", "關": "kuan guan kwan", "歐陽": "ouyang ou-yang",
}
SURNAME_EN = {k: set(v.split()) for k, v in _SURNAME_SPELLINGS.items()}
SURNAME_MAIN = {k: v.split()[0].capitalize() for k, v in _SURNAME_SPELLINGS.items()}   # usual Taiwan spelling


def surname_fits(name_zh, name_en):
    """False only when we know how the surname is written and the English name has none of those spellings."""
    if not name_zh or not name_en:
        return True
    sur = SURNAME_EN.get(name_zh[:2]) or SURNAME_EN.get(name_zh[0])
    if not sur:
        return True
    words = {w.lower() for w in re.split(r"[\s,]+", name_en) if w}
    words |= {w.replace("-", "") for w in words}
    return bool(words & sur)


def pair(zh, en):
    if not en:
        return
    en_by_key = {_key(p): p for p in en if _key(p)}
    used = set()
    for p in zh:
        q = en_by_key.get(_key(p)) if _key(p) else None
        if q and id(q) not in used and surname_fits(p["name_zh"], q.get("name_en")):
            used.add(id(q))
            _merge_en(p, q)
    en_by_zh = {q["name_zh"]: q for q in en if q.get("name_zh")}
    for p in zh:                          # English cards that also print the Chinese name
        q = en_by_zh.get(p["name_zh"])
        if q and id(q) not in used and not p.get("en_official"):
            used.add(id(q))
            _merge_en(p, q)
    # different card ids: pair when the surname spelling fits exactly one person on each side
    left = [p for p in zh if not p.get("en_official")]
    free = [q for q in en if id(q) not in used]
    for p in left:
        if not (SURNAME_EN.get(p["name_zh"][:2]) or SURNAME_EN.get(p["name_zh"][0])):
            continue
        qs = [q for q in free if surname_fits(p["name_zh"], q["name_en"])]
        if len(qs) == 1 and [x for x in left if surname_fits(x["name_zh"], qs[0]["name_en"])] == [p]:
            used.add(id(qs[0]))
            _merge_en(p, qs[0])
    if not used and len(zh) == len(en):  # same layout, same order: only if every surname agrees
        if all(surname_fits(p["name_zh"], q.get("name_en")) for p, q in zip(zh, en)):
            for p, q in zip(zh, en):
                _merge_en(p, q)


def _merge_en(p, q):
    p["name_en"] = q.get("name_en") or p.get("name_en")
    p["title_en"] = q.get("title_en") or p.get("title_en")
    p["research_en"] = q.get("research_en")
    p["en_official"] = True


def scrape_labs(fetcher, unit, home_html, profs, log=print):
    url = unit["url"]
    labs, seen = [], set()
    names = {p["name_zh"]: p for p in profs}
    # labs named on professor cards
    for p in profs:
        if p.get("lab") and p["lab"] not in seen:
            seen.add(p["lab"])
            labs.append({"name": p["lab"], "pi_zh": p["name_zh"], "pi_en": p.get("name_en"),
                         "research": p.get("research"), "link": p.get("homepage"),
                         "source_url": p.get("source_url")})
    # lab directory pages
    for _, lu in lab_links(home_html, url)[:2]:
        if "nthu.edu.tw" not in lu:
            continue
        h = fetcher.get(lu)
        if not h:
            continue
        main = extract.main_html(h)
        blocks = extract.cards(main) or [main]
        for b in blocks:
            text, links = parse(b, lu)
            lines = [l.strip(STRIP) for l in text.split("\n") if l.strip(STRIP)]
            for i, l in enumerate(lines):
                m = LAB_RE.search(l)
                if not m or len(l) > 80:
                    continue
                lab = clean_lab(m.group(1))
                if not lab or lab in seen:
                    continue
                window = " ".join(lines[max(0, i - 2):i + 4])
                pi = next((n for n in names if n in window), None)
                if not pi:
                    m2 = re.search(r"([一-鿿]{2,4})\s*(?:教授|老師|副教授|助理教授)", window)
                    pi = m2.group(1) if m2 and _valid_name(m2.group(1)) else None
                link = next((u for u, t in links if t and (lab in t or t in lab) and "nthu" in u or (t and lab[:4] in t)), None)
                seen.add(lab)
                labs.append({"name": lab, "pi_zh": pi, "pi_en": names.get(pi, {}).get("name_en") if pi else None,
                             "research": names.get(pi, {}).get("research") if pi else None,
                             "link": link, "source_url": lu})
                if len(labs) > 80:
                    return labs
    return labs
