"""NTHU Info Hub prototype - web interface (stage 5: distribution).

Run:  python db.py    (build the database once)
      python app.py   (then open http://localhost:5000)
"""
import json
import math
import re
from datetime import date, datetime

from flask import Flask, abort, g, redirect, render_template, request, url_for

import bilingual
import db
import discovery

app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False

KINDS = ["announcement", "event", "funding", "program", "professor", "lab", "department", "course"]
FEED_KINDS = ["announcement", "event", "funding"]

UI = {
    "en": {
        "app": "NTHU Info Hub", "tagline": "Every public NTHU opportunity, one place, both languages",
        "feed": "Feed", "discover": "Discover", "profile": "My interests", "quality": "Bilingual check",
        "sources": "Sources", "submit": "Submit", "review": "Review",
        "search_ph": "Try: avionics, business, 航空電子, IBP, security", "search": "Search",
        "announcement": "Announcement", "event": "Event", "funding": "Funding", "program": "Program",
        "professor": "Professor", "lab": "Lab", "department": "Department", "course": "Course",
        "deadline": "Deadline", "date": "Date", "published": "Published", "closed": "Closed",
        "days_left": "days left", "days_to_event": "in {n} days", "today": "today", "sample": "Sample", "real": "Real source",
        "submitted": "Organizer submission",
        "source": "Source", "original": "Original page", "contact": "Contact", "apply": "Official link",
        "eligibility": "Eligibility", "department_l": "Department / unit", "topics": "Topics",
        "translation": "Translation", "official": "Official", "machine": "Machine translated",
        "needs_review": "Needs review", "missing": "Missing",
        "also_on": "Also posted on", "fallback_zh": "No English version - showing Chinese original",
        "fallback_en": "No Chinese version - showing English original",
        "show_expired": "Show closed", "all": "All", "filter": "Filter", "kind": "Type",
        "related_fields": "Related fields we searched", "results_for": "Results for",
        "why": "Why", "matched_text": "matched your words", "no_results": "Nothing found. Try a broader word, or browse the topics below.",
        "eq_score": "Equivalence", "issues": "Issues", "no_issues": "Chinese and English versions carry the same facts.",
        "zh_version": "Chinese version", "en_version": "English version",
        "fetched": "Collected", "updated": "Record added",
    },
    "zh": {
        "app": "清華資訊整合平台", "tagline": "清華所有公開機會，一站整合，中英對等",
        "feed": "最新消息", "discover": "探索", "profile": "我的興趣", "quality": "雙語檢查",
        "sources": "資訊來源", "submit": "投稿", "review": "審核",
        "search_ph": "例如：航空電子、商管、avionics、IBP、資安", "search": "搜尋",
        "announcement": "公告", "event": "活動", "funding": "獎助", "program": "學程",
        "professor": "教授", "lab": "實驗室", "department": "系所", "course": "課程",
        "deadline": "截止日", "date": "日期", "published": "發布", "closed": "已截止",
        "days_left": "天後截止", "days_to_event": "{n} 天後", "today": "今天", "sample": "範例", "real": "真實來源",
        "submitted": "主辦單位投稿",
        "source": "來源", "original": "原始頁面", "contact": "聯絡方式", "apply": "官方連結",
        "eligibility": "申請資格", "department_l": "單位", "topics": "主題",
        "translation": "翻譯", "official": "官方版本", "machine": "機器翻譯",
        "needs_review": "待審閱", "missing": "缺漏",
        "also_on": "同時公告於", "fallback_zh": "無英文版本－顯示中文原文",
        "fallback_en": "無中文版本－顯示英文原文",
        "show_expired": "顯示已截止", "all": "全部", "filter": "篩選", "kind": "類型",
        "related_fields": "一併搜尋的相關領域", "results_for": "搜尋結果：",
        "why": "原因", "matched_text": "符合關鍵字", "no_results": "查無結果，請換個較廣的詞，或瀏覽下方主題。",
        "eq_score": "對等度", "issues": "問題", "no_issues": "中英文版本內容資訊一致。",
        "zh_version": "中文版本", "en_version": "英文版本",
        "fetched": "收錄日期", "updated": "建檔",
    },
}

CHANNEL_ZH = {
    "Online bulletin board": "線上公告", "Mailing list": "郵件列表", "Department website": "系所網站",
    "Physical bulletin board": "實體公布欄", "Digital screen": "電子看板", "Institutional page": "行政單位網頁",
    "Program website": "學程網站", "Organizer submission": "主辦單位投稿", "Course catalogue": "課程資料",
}


# ---------- request helpers ----------

def get_db():
    if "con" not in g:
        if not db.DB_PATH.exists():
            db.build()
        g.con = db.connect()
    return g.con


@app.teardown_appcontext
def close_db(_exc):
    con = g.pop("con", None)
    if con is not None:
        con.close()


def lang():
    l = request.args.get("lang") or request.cookies.get("lang") or "en"
    return l if l in UI else "en"


@app.after_request
def remember_lang(resp):
    if request.args.get("lang") in UI:
        resp.set_cookie("lang", request.args["lang"], max_age=60 * 60 * 24 * 365)
    return resp


@app.context_processor
def inject():
    L = lang()
    args = {k: v for k, v in request.args.items() if k != "lang"}
    args["lang"] = "zh" if L == "en" else "en"
    try:
        lang_url = url_for(request.endpoint or "feed", **(request.view_args or {}), **args)
    except Exception:
        lang_url = url_for("feed", lang=args["lang"])
    return {"L": L, "T": UI[L], "pick": pick, "kind_label": lambda k: UI[L].get(k, k), "lang_url": lang_url,
            "channel_label": lambda ch: CHANNEL_ZH.get(ch, ch) if L == "zh" else ch,
            "deadline_info": deadline_info, "topic_name": topic_name,
            "other_lang": "zh" if L == "en" else "en", "today": date.today()}


def pick(item, field):
    """Text in the viewer's language; fall back to the other language with a flag."""
    L = lang()
    other = "zh" if L == "en" else "en"
    v = item[f"{field}_{L}"]
    if v:
        return {"text": v, "fallback": False}
    v = item[f"{field}_{other}"]
    if v:
        return {"text": v, "fallback": True, "note": UI[L]["fallback_" + other]}
    return None


def deadline_info(item):
    if not item["deadline"]:
        return None
    d = date.fromisoformat(item["deadline"])
    days = (d - date.today()).days
    T = UI[lang()]
    if days < 0:
        return {"state": "closed", "label": T["closed"], "date": d}
    if days == 0:
        return {"state": "urgent", "label": T["today"], "date": d}
    label = T["days_to_event"].format(n=days) if item["kind"] == "event" else f"{days} {T['days_left']}"
    return {"state": "urgent" if days <= 7 else "open", "label": label, "date": d}


_topic_cache = {}


def topic_name(tid):
    if not _topic_cache:
        for r in get_db().execute("SELECT id, name_en, name_zh FROM topics"):
            _topic_cache[r["id"]] = {"en": r["name_en"], "zh": r["name_zh"]}
    return _topic_cache.get(tid, {}).get(lang(), tid)


def topics_of(item_id):
    return [r[0] for r in get_db().execute("SELECT topic_id FROM item_topics WHERE item_id=?", (item_id,))]


def sources_map():
    return {r["id"]: r for r in get_db().execute("SELECT * FROM sources")}


def duplicates_map():
    m = {}
    for r in get_db().execute("SELECT id, source, duplicate_of FROM items WHERE duplicate_of IS NOT NULL"):
        m.setdefault(r["duplicate_of"], []).append(r["source"])
    return m


def card_ctx(items):
    return {"sources": sources_map(), "dups": duplicates_map(),
            "eq": {i["id"]: bilingual.score(bilingual.check(i)) for i in items},
            "tags": {i["id"]: topics_of(i["id"]) for i in items}}


# ---------- pages ----------

@app.route("/")
def feed():
    con = get_db()
    kind = request.args.get("kind", "")
    topic = request.args.get("topic", "")
    show_expired = request.args.get("expired") == "1"
    kinds = [kind] if kind in KINDS else FEED_KINDS
    rows = con.execute(
        f"SELECT * FROM items WHERE status='approved' AND duplicate_of IS NULL AND kind IN ({','.join('?' * len(kinds))})",
        kinds).fetchall()
    today = date.today().isoformat()
    if not show_expired:
        rows = [r for r in rows if not r["deadline"] or r["deadline"] >= today]
    if topic:
        rows = [r for r in rows if topic in topics_of(r["id"])]
    # open deadlines first (soonest first), then everything else by publish date
    rows.sort(key=lambda r: r["published"] or "", reverse=True)
    rows.sort(key=lambda r: (0, r["deadline"]) if r["deadline"] and r["deadline"] >= today else (1, ""))
    all_topics = con.execute("SELECT id FROM topics ORDER BY name_en").fetchall()
    stats = {
        "records": con.execute("SELECT COUNT(*) FROM items WHERE duplicate_of IS NULL AND status='approved'").fetchone()[0],
        "sources": con.execute("SELECT COUNT(DISTINCT source) FROM items WHERE status='approved'").fetchone()[0],
        "real": con.execute("SELECT COUNT(*) FROM items WHERE is_sample=0 AND status='approved' AND source_url IS NOT NULL").fetchone()[0],
    }
    return render_template("feed.html", items=rows, kind=kind, topic=topic, show_expired=show_expired,
                           all_topics=[t[0] for t in all_topics], kinds=KINDS, stats=stats, **card_ctx(rows))


@app.route("/discover")
def discover():
    q = request.args.get("q", "").strip()
    con = get_db()
    res = discovery.search(con, q) if q else None
    groups = {}
    if res:
        for r in res["results"]:
            groups.setdefault(r["item"]["kind"], []).append(r)
    order = ["professor", "lab", "department", "program", "course", "funding", "announcement", "event"]
    items = [r["item"] for r in res["results"]] if res else []
    graph = topic_graph_svg(res) if res and res["seeds"] else None
    all_topics = discovery.Graph(con).topics
    return render_template("discover.html", q=q, res=res, groups=[(k, groups[k]) for k in order if k in groups],
                           graph=graph, all_topics=all_topics, **card_ctx(items))


def topic_graph_svg(res):
    """Radial layout: searched topic(s) in the middle, related fields around it.
    Ring distance shows how closely related a field is."""
    others = [(t, sc, p) for t, sc, p in res["related"] if t not in res["seeds"]]
    ring1 = [x for x in others if len(x[2]) == 2][:8]
    ring2 = [x for x in others if len(x[2]) > 2 and x[2][-2] in {r[0] for r in ring1}][:8]
    counts = {}
    for r in res["results"]:
        for t in topics_of(r["item"]["id"]):
            counts[t] = counts.get(t, 0) + 1
    W, H, cx, cy = 800, 500, 400, 240
    nodes, edges = {}, []
    for i, s in enumerate(res["seeds"]):
        nodes[s] = {"x": cx + (i - (len(res["seeds"]) - 1) / 2) * 110, "y": cy, "score": 1.0, "seed": True, "ang": 0}
    for i, (t, sc, _) in enumerate(ring1):
        ang = -math.pi / 2 + 2 * math.pi * i / max(1, len(ring1))
        nodes[t] = {"x": cx + 200 * math.cos(ang), "y": cy + 125 * math.sin(ang), "score": sc, "seed": False, "ang": ang}
    # outer ring: keep each field close to the inner field it came from
    ring2.sort(key=lambda x: nodes[x[2][-2]]["ang"])
    for i, (t, sc, _) in enumerate(ring2):
        ang = -math.pi / 2 + math.pi / max(1, len(ring2)) + 2 * math.pi * i / max(1, len(ring2))
        nodes[t] = {"x": cx + 345 * math.cos(ang), "y": cy + 205 * math.sin(ang), "score": sc, "seed": False, "ang": ang}
    for t, sc, path in ring1 + ring2:
        for a, b in zip(path, path[1:]):
            if a in nodes and b in nodes and (a, b) not in edges:
                edges.append((a, b))
    return {"w": W, "h": H, "nodes": nodes, "edges": edges, "counts": counts}


@app.route("/item/<item_id>")
def item(item_id):
    con = get_db()
    it = con.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()
    if not it:
        abort(404)
    issues = bilingual.check(it)
    dup_of = con.execute("SELECT * FROM items WHERE id=?", (it["duplicate_of"],)).fetchone() if it["duplicate_of"] else None
    copies = con.execute("SELECT * FROM items WHERE duplicate_of=?", (it["id"],)).fetchall()
    related = con.execute(
        """SELECT i.* FROM items i JOIN item_related r ON (r.b = i.id AND r.a = ?) OR (r.a = i.id AND r.b = ?)
           WHERE i.duplicate_of IS NULL GROUP BY i.id""", (item_id, item_id)).fetchall()
    return render_template("item.html", it=it, issues=issues, eq=bilingual.score(issues),
                           tags=topics_of(item_id), src=sources_map().get(it["source"]),
                           sources=sources_map(), dup_of=dup_of, copies=copies, related=related)


@app.route("/profile", methods=["GET", "POST"])
def profile():
    con = get_db()
    graph = discovery.Graph(con)
    pid = request.cookies.get("profile_id")
    prof = con.execute("SELECT * FROM profiles WHERE id=?", (pid,)).fetchone() if pid else None
    if request.method == "POST":
        interests = request.form.getlist("topic")
        extra = [w.strip() for w in re.split(r"[,，、;\n]", request.form.get("free", "")) if w.strip()]
        name = request.form.get("name", "").strip()[:60]
        data = json.dumps({"topics": interests, "free": extra}, ensure_ascii=False)
        if prof:
            con.execute("UPDATE profiles SET name=?, interests=? WHERE id=?", (name, data, prof["id"]))
            new_id = prof["id"]
        else:
            new_id = con.execute("INSERT INTO profiles (name, interests, created) VALUES (?,?,?)",
                                 (name, data, datetime.now().isoformat(timespec="seconds"))).lastrowid
        con.commit()
        resp = redirect(url_for("profile"))
        resp.set_cookie("profile_id", str(new_id), max_age=60 * 60 * 24 * 365)
        return resp
    interests = json.loads(prof["interests"]) if prof else {"topics": [], "free": []}
    queries = [graph.topics[t]["en"] for t in interests["topics"] if t in graph.topics] + interests["free"]
    rec = discovery.recommend(con, queries) if queries else None
    items = [r["item"] for r in rec["results"]] if rec else []
    return render_template("profile.html", prof=prof, interests=interests, rec=rec,
                           all_topics=graph.topics, **card_ctx(items))


@app.route("/quality")
def quality():
    con = get_db()
    rows = con.execute("SELECT * FROM items WHERE status='approved'").fetchall()
    checked = [(r, bilingual.check(r)) for r in rows]
    flagged = sorted([(r, i, bilingual.score(i)) for r, i in checked if i], key=lambda x: x[2])
    today = date.today().isoformat()
    expired = [r for r in rows if r["deadline"] and r["deadline"] < today]
    dups = [r for r in rows if r["duplicate_of"]]
    by_tr = {}
    for r in rows:
        by_tr[r["translation"]] = by_tr.get(r["translation"], 0) + 1
    avg = round(sum(bilingual.score(i) for _, i in checked) / max(1, len(checked)))
    return render_template("quality.html", flagged=flagged, total=len(rows), avg=avg, expired=expired,
                           dups=dups, by_tr=by_tr, sources=sources_map())


@app.route("/sources")
def sources():
    con = get_db()
    rows = con.execute(
        """SELECT s.*, COUNT(i.id) AS n, SUM(CASE WHEN i.is_sample=0 THEN 1 ELSE 0 END) AS n_real,
                  MAX(i.fetched_at) AS last_fetch
           FROM sources s LEFT JOIN items i ON i.source = s.id
           GROUP BY s.id ORDER BY s.channel, n DESC""").fetchall()
    channels = {}
    for r in rows:
        channels.setdefault(r["channel"], []).append(r)
    return render_template("sources.html", channels=channels)


@app.route("/submit", methods=["GET", "POST"])
def submit():
    con = get_db()
    graph = discovery.Graph(con)
    if request.method == "POST":
        f = request.form
        item = {
            "id": "sub-" + datetime.now().strftime("%Y%m%d%H%M%S"),
            "kind": f.get("kind") if f.get("kind") in FEED_KINDS else "announcement",
            "title": {"en": f.get("title_en", "").strip() or None, "zh": f.get("title_zh", "").strip() or None},
            "summary": {"en": f.get("summary_en", "").strip() or None, "zh": f.get("summary_zh", "").strip() or None},
            "eligibility": {"en": f.get("elig_en", "").strip() or None, "zh": f.get("elig_zh", "").strip() or None},
            "department": {"en": f.get("dept", "").strip() or None, "zh": f.get("dept", "").strip() or None},
            "source": "organizer-submit", "contact": f.get("contact", "").strip() or None,
            "link": f.get("link", "").strip() or None,
            "deadline": f.get("deadline") or None, "published": date.today().isoformat(),
            "topics": [t for t in f.getlist("topic") if t in graph.topics],
            "original_lang": "zh" if f.get("title_zh") else "en",
            "translation": "official" if f.get("title_en") and f.get("title_zh") else "missing",
            "related": [],
        }
        if not (item["title"]["en"] or item["title"]["zh"]):
            return render_template("submit.html", all_topics=graph.topics, error=True, form=f)
        db.insert_item(con, item, date.today(), is_sample=False, status="pending")
        con.commit()
        return redirect(url_for("review", new=item["id"]))
    return render_template("submit.html", all_topics=graph.topics, error=False, form={})


@app.route("/review", methods=["GET", "POST"])
def review():
    con = get_db()
    if request.method == "POST":
        action = request.form.get("action")
        if action in ("approved", "rejected"):
            con.execute("UPDATE items SET status=? WHERE id=? AND status='pending'",
                        (action, request.form.get("id")))
            con.commit()
        return redirect(url_for("review"))
    pending = con.execute("SELECT * FROM items WHERE status='pending' ORDER BY id DESC").fetchall()
    checks = {p["id"]: bilingual.check(p) for p in pending}
    return render_template("review.html", pending=pending, checks=checks, new=request.args.get("new"))


@app.errorhandler(404)
def not_found(_e):
    return render_template("base.html", not_found=True), 404


if __name__ == "__main__":
    app.run(debug=True, port=5000)
