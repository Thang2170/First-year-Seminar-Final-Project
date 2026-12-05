"""Builds the centralized SQLite database (nthu.db) from the JSON files in data/.

Run:  python db.py
This is stages 1-3 of the proposal: collect (JSON sources), process
(standardize, fill dates, detect duplicates), store (SQLite).
"""
import json
import os
import re
import sqlite3
import time
from datetime import date, datetime, timedelta
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "data"
DB_PATH = ROOT / "nthu.db"
SCRAPED = DATA / "scraped"
SCRAPED_FILES = ("events.json", "people.json", "papers.json")

SCHEMA = """
CREATE TABLE sources (
    id TEXT PRIMARY KEY, channel TEXT, name_en TEXT, name_zh TEXT, url TEXT
);
CREATE TABLE topics (
    id TEXT PRIMARY KEY, name_en TEXT, name_zh TEXT, aliases TEXT
);
CREATE TABLE topic_edges (
    a TEXT, b TEXT, weight REAL
);
CREATE TABLE items (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,              -- announcement | event | funding | program | professor | lab | course
    title_en TEXT, title_zh TEXT,
    summary_en TEXT, summary_zh TEXT,
    elig_en TEXT, elig_zh TEXT,
    dept_en TEXT, dept_zh TEXT,
    source TEXT REFERENCES sources(id),
    source_url TEXT,                 -- page the record was taken from (traceability)
    link TEXT,                       -- official application / registration link
    contact TEXT,
    published TEXT, deadline TEXT,   -- ISO dates
    original_lang TEXT,
    translation TEXT,                -- official | machine | needs_review | missing
    is_sample INTEGER DEFAULT 1,
    status TEXT DEFAULT 'approved',  -- approved | pending | rejected
    duplicate_of TEXT,
    fetched_at TEXT,
    note TEXT
);
CREATE TABLE item_topics (item_id TEXT, topic_id TEXT);
CREATE TABLE item_related (a TEXT, b TEXT);
CREATE INDEX idx_items_kind ON items(kind, status);
CREATE INDEX idx_item_topics ON item_topics(item_id);
CREATE INDEX idx_item_topics_t ON item_topics(topic_id);
CREATE INDEX idx_related_a ON item_related(a);
CREATE INDEX idx_related_b ON item_related(b);
CREATE TABLE profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT, interests TEXT, created TEXT
);
"""

EN_MONTHS = ["January", "February", "March", "April", "May", "June", "July",
             "August", "September", "October", "November", "December"]


def fmt_en(d):
    return f"{EN_MONTHS[d.month - 1]} {d.day}, {d.year}"


def fmt_zh(d):
    # Taiwanese official notices usually use the ROC (Minguo) year: 2026 -> 115
    return f"{d.year - 1911}年{d.month}月{d.day}日"


def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _pair(obj, key):
    v = obj.get(key) or {}
    return v.get("en"), v.get("zh")


def _norm_title(s):
    return "".join(ch for ch in (s or "").lower() if ch.isalnum())


def _key_title(s):
    """Forwarded posts get prefixes like 【轉知】/【轉發】/[公告]; ignore them when comparing."""
    s = re.sub(r"^\s*(?:[【\[［(（][^】\]］)）]{1,8}[】\]］)）]\s*)+", "", s or "")
    return _norm_title(s)


class DupIndex:
    """Fast duplicate lookup for the thousands of scraped records: same kind and
    same title (ignoring forwarding prefixes) from a different source."""

    def __init__(self):
        self.by_key = {}

    def find(self, kind, title_en, title_zh, source):
        for t in (title_zh, title_en):
            k = _key_title(t)
            if len(k) >= 6:
                hit = self.by_key.get((kind, k))
                if hit and hit[1] != source:
                    return hit[0]
        return None

    def add(self, item_id, kind, title_en, title_zh, source):
        for t in (title_zh, title_en):
            k = _key_title(t)
            if len(k) >= 6:
                self.by_key.setdefault((kind, k), (item_id, source))


def find_duplicate(con, kind, title_en, title_zh, source):
    """Return the id of an existing record that looks like the same announcement."""
    rows = con.execute(
        "SELECT id, title_en, title_zh, source FROM items WHERE kind=? AND duplicate_of IS NULL AND status='approved'"
        " AND (source IS NULL OR source NOT LIKE 'web-%') AND (source IS NULL OR source != 'openalex')",
        (kind,)).fetchall()
    for r in rows:
        if r["source"] == source:
            continue
        for a, b in ((title_en, r["title_en"]), (title_zh, r["title_zh"])):
            a, b = _norm_title(a), _norm_title(b)
            if a and b and SequenceMatcher(None, a, b).ratio() >= 0.9:
                return r["id"]
    return None


def insert_item(con, it, today, is_sample, status="approved", index=None):
    pub = it.get("published")
    if pub is None and it.get("published_days") is not None:
        pub = (today + timedelta(days=it["published_days"])).isoformat()
    dl = it.get("deadline")
    if dl is None and it.get("deadline_days") is not None:
        dl = (today + timedelta(days=it["deadline_days"])).isoformat()

    def fill(text, lang):
        if not text or not dl:
            return text
        d = date.fromisoformat(dl)
        return text.replace("{deadline_en}", fmt_en(d)).replace("{deadline_zh}", fmt_zh(d))

    t_en, t_zh = _pair(it, "title")
    s_en, s_zh = _pair(it, "summary")
    e_en, e_zh = _pair(it, "eligibility")
    d_en, d_zh = _pair(it, "department")
    t_en, t_zh = (t_en or "").strip() or None, (t_zh or "").strip() or None

    dup = None
    if index is not None:
        dup = index.find(it["kind"], t_en, t_zh, it.get("source"))
    if dup is None and it["kind"] not in ("professor", "lab", "paper"):
        dup = find_duplicate(con, it["kind"], t_en, t_zh, it.get("source"))
    if index is not None and dup is None:
        index.add(it["id"], it["kind"], t_en, t_zh, it.get("source"))
    con.execute(
        """INSERT INTO items (id, kind, title_en, title_zh, summary_en, summary_zh,
           elig_en, elig_zh, dept_en, dept_zh, source, source_url, link, contact,
           published, deadline, original_lang, translation, is_sample, status,
           duplicate_of, fetched_at, note)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (it["id"], it["kind"], t_en, t_zh, fill(s_en, "en"), fill(s_zh, "zh"),
         e_en, e_zh, d_en, d_zh, it.get("source"), it.get("source_url"), it.get("link"),
         it.get("contact"), pub, dl, it.get("original_lang"), it.get("translation", "official"),
         1 if is_sample else 0, status, dup, it.get("fetched_at"), it.get("_demo")))
    for t in it.get("topics", []):
        con.execute("INSERT INTO item_topics VALUES (?,?)", (it["id"], t))
    for r in it.get("related", []):
        con.execute("INSERT INTO item_related VALUES (?,?)", (it["id"], r))


def _keep_user_data():
    """Profiles and organizer submissions live only in the database; carry them over."""
    if not DB_PATH.exists():
        return [], []
    try:
        old = sqlite3.connect(DB_PATH)
        old.row_factory = sqlite3.Row
        profiles = [dict(r) for r in old.execute("SELECT * FROM profiles")]
        subs = [dict(r) for r in old.execute("SELECT * FROM items WHERE source='organizer-submit'")]
        sub_topics = {}
        for r in old.execute("SELECT item_id, topic_id FROM item_topics WHERE item_id IN "
                             "(SELECT id FROM items WHERE source='organizer-submit')"):
            sub_topics.setdefault(r[0], []).append(r[1])
        old.close()
        for sbm in subs:
            sbm["_topics"] = sub_topics.get(sbm["id"], [])
        return profiles, subs
    except sqlite3.Error:
        return [], []


def _replace_db(tmp):
    """Swap the new database in. On Windows a file that is open elsewhere cannot be
    replaced, so retry for a few seconds (the web app closes its connection after
    every request)."""
    for _ in range(50):
        try:
            os.replace(tmp, DB_PATH)
            return
        except PermissionError:
            time.sleep(0.2)
    os.replace(tmp, DB_PATH)


def build(today=None, include_scraped=True):
    today = today or date.today()
    profiles, subs = _keep_user_data()
    tmp = DB_PATH.with_suffix(".db.tmp")
    if tmp.exists():
        tmp.unlink()
    con = sqlite3.connect(tmp)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)

    sources = list(read_json(DATA / "sources.json")["sources"])
    if include_scraped:
        for f in ("units.json", "papers.json"):
            if (SCRAPED / f).exists():
                sources += read_json(SCRAPED / f).get("sources", [])
    seen_src = set()
    for s in sources:
        if s["id"] in seen_src:
            continue
        seen_src.add(s["id"])
        con.execute("INSERT INTO sources VALUES (?,?,?,?,?)",
                    (s["id"], s["channel"], s["en"], s["zh"], s["url"]))

    graph = read_json(DATA / "topics.json")
    for t in graph["topics"]:
        con.execute("INSERT INTO topics VALUES (?,?,?,?)",
                    (t["id"], t["en"], t["zh"], json.dumps(t["aliases"], ensure_ascii=False)))
    for a, b, w in graph["edges"]:
        con.execute("INSERT INTO topic_edges VALUES (?,?,?)", (a, b, w))

    counts = {}
    files = [(DATA / "items_real.json", False), (DATA / "items_nthumods.json", False),
             (DATA / "items_sample.json", True)]
    if include_scraped:
        files += [(SCRAPED / f, False) for f in SCRAPED_FILES]
    index = DupIndex()
    seen_ids = set()
    # English names for units and for records NTHU published only in Chinese
    from scrapers import english
    unit_en = {"web-" + u["id"]: u.get("name_en") for u in
               (read_json(SCRAPED / "units.json")["units"] if (SCRAPED / "units.json").exists() else [])}
    for path, is_sample in files:
        if not path.exists():
            continue
        items = read_json(path)["items"]
        if path.parent == SCRAPED:
            english.fill(items, unit_en)
        for it in items:
            if it["id"] in seen_ids:
                continue
            if it.get("source") and it["source"] not in seen_src:
                continue
            seen_ids.add(it["id"])
            insert_item(con, it, today, is_sample=it.get("is_sample", is_sample), index=index)
            counts[path.name] = counts.get(path.name, 0) + 1

    # bring back what users created in the app
    for p in profiles:
        con.execute("INSERT INTO profiles (id, name, interests, created) VALUES (?,?,?,?)",
                    (p["id"], p["name"], p["interests"], p["created"]))
    for sbm in subs:
        if sbm["id"] in seen_ids:
            continue
        topics = sbm.pop("_topics", [])
        cols = ",".join(sbm.keys())
        con.execute(f"INSERT INTO items ({cols}) VALUES ({','.join('?' * len(sbm))})", list(sbm.values()))
        for t in topics:
            con.execute("INSERT INTO item_topics VALUES (?,?)", (sbm["id"], t))
    con.commit()
    con.close()
    _replace_db(tmp)
    return counts


if __name__ == "__main__":
    counts = build()
    print(f"Built {DB_PATH.name} at {datetime.now():%Y-%m-%d %H:%M}:",
          ", ".join(f"{n} records from {f}" for f, n in counts.items()))
