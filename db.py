"""Builds the centralized SQLite database (nthu.db) from the JSON files in data/.

Run:  python db.py
This is stages 1-3 of the proposal: collect (JSON sources), process
(standardize, fill dates, detect duplicates), store (SQLite).
"""
import json
import sqlite3
from datetime import date, datetime, timedelta
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "data"
DB_PATH = ROOT / "nthu.db"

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


def find_duplicate(con, kind, title_en, title_zh, source):
    """Return the id of an existing record that looks like the same announcement."""
    rows = con.execute(
        "SELECT id, title_en, title_zh, source FROM items WHERE kind=? AND duplicate_of IS NULL AND status='approved'",
        (kind,)).fetchall()
    for r in rows:
        if r["source"] == source:
            continue
        for a, b in ((title_en, r["title_en"]), (title_zh, r["title_zh"])):
            a, b = _norm_title(a), _norm_title(b)
            if a and b and SequenceMatcher(None, a, b).ratio() >= 0.9:
                return r["id"]
    return None


def insert_item(con, it, today, is_sample, status="approved"):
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

    dup = find_duplicate(con, it["kind"], t_en, t_zh, it.get("source"))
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


def build(today=None):
    today = today or date.today()
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = connect()
    con.executescript(SCHEMA)

    for s in read_json(DATA / "sources.json")["sources"]:
        con.execute("INSERT INTO sources VALUES (?,?,?,?,?)",
                    (s["id"], s["channel"], s["en"], s["zh"], s["url"]))

    graph = read_json(DATA / "topics.json")
    for t in graph["topics"]:
        con.execute("INSERT INTO topics VALUES (?,?,?,?)",
                    (t["id"], t["en"], t["zh"], json.dumps(t["aliases"], ensure_ascii=False)))
    for a, b, w in graph["edges"]:
        con.execute("INSERT INTO topic_edges VALUES (?,?,?)", (a, b, w))

    counts = {}
    for fname, is_sample in (("items_real.json", False), ("items_nthumods.json", False),
                             ("items_sample.json", True)):
        path = DATA / fname
        if not path.exists():
            continue
        for it in read_json(path)["items"]:
            insert_item(con, it, today, is_sample=it.get("is_sample", is_sample))
            counts[fname] = counts.get(fname, 0) + 1
    con.commit()
    con.close()
    return counts


if __name__ == "__main__":
    counts = build()
    print(f"Built {DB_PATH.name} at {datetime.now():%Y-%m-%d %H:%M}:",
          ", ".join(f"{n} records from {f}" for f, n in counts.items()))
