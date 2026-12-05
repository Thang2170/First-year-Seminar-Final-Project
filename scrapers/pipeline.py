"""Collect public NTHU data into data/scraped/ (stage 1 of the proposal, automated).

    python -m scrapers.pipeline                    # quick update of everything
    python -m scrapers.pipeline --mode full        # deeper: more pages, English pages, profiles
    python -m scrapers.pipeline --only events      # events, people, papers (comma separated)
    python -m scrapers.pipeline --max-units 10     # try it on a few units first

Each section is written to its own file, so updating one section keeps the others:
    data/scraped/units.json    the academic units and offices that were read
    data/scraped/events.json   announcements, events, funding calls, programs
    data/scraped/people.json   professors and labs
    data/scraped/papers.json   recent NTHU research papers (OpenAlex)
    data/scraped/last_run.json what happened in the last run
Then `python db.py` (or the Update page, which does it for you) rebuilds the database.
"""
import argparse
import hashlib
import json
import re
import threading
import time
import traceback
from collections import deque
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime
from pathlib import Path

from . import events, extract, faculty, openalex, rpage, units
from .fetch import Fetcher
from .tagging import Tagger

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "scraped"
SECTIONS = ("events", "people", "papers")

MODES = {
    # list pages are re-read after list_hours; posts, profiles and papers are kept longer
    "quick": dict(list_hours=2, cache_hours=72, days=150, detail_days=60, detail_limit=6, pages=1, bulletin_pages=2,
                  english="offices", prof_details=0, en_faculty=True, paper_recent=4, paper_cited=2, workers=4),
    "full": dict(list_hours=6, cache_hours=24 * 7, days=365, detail_days=120, detail_limit=25, pages=2, bulletin_pages=5,
                 english="all", prof_details=40, en_faculty=True, paper_recent=16, paper_cited=6, workers=4),
}
ACADEMIC = ("college", "department", "program")


class Status:
    """Progress shared with the web page (thread-safe)."""

    def __init__(self):
        self.lock = threading.Lock()
        self.log = deque(maxlen=400)
        self.phase = "idle"
        self.done = 0
        self.total = 0
        self.counts = {}
        self.running = False
        self.started = None
        self.finished = None
        self.error = None

    def say(self, msg):
        line = f"{datetime.now():%H:%M:%S} {msg}"
        with self.lock:
            self.log.append(line)
        print(line, flush=True)

    def set(self, **kw):
        with self.lock:
            for k, v in kw.items():
                setattr(self, k, v)

    def step(self, n=1):
        with self.lock:
            self.done += n

    def snapshot(self):
        with self.lock:
            return {"phase": self.phase, "done": self.done, "total": self.total, "counts": dict(self.counts),
                    "running": self.running, "started": self.started, "finished": self.finished,
                    "error": self.error, "log": list(self.log)[-80:]}


def _id(*parts):
    raw = "-".join(str(p) for p in parts)
    return re.sub(r"[^A-Za-z0-9_-]+", "-", raw)[:80]


def _h(s):
    return hashlib.sha1(s.encode("utf-8")).hexdigest()[:10]


def _write(name, obj):
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = OUT / (name + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(OUT / name)


def _read(name):
    p = OUT / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _others(name, key, unit_filter, field="items"):
    """On a run limited to some units, the records of all other units from the last run,
    so a partial run adds to the saved data instead of replacing it."""
    if not unit_filter:
        return []
    return [r for r in (_read(name) or {}).get(field, []) if key(r) not in unit_filter]


# ---------- units ----------

def unit_english_name(fetcher, unit, home):
    if not home or "mobileloadmod" not in home:
        return None
    eh = fetcher.get_list(rpage.lang_url(unit["url"], "en"))
    if not eh:
        return None
    t = rpage.page_title(eh)
    t = re.split(r"\s*[|｜–—-]\s*(?:National Tsing Hua|NTHU|國立清華)", t)[0].strip()
    if t and not extract.CJK_RE.search(t) and 3 < len(t) < 120:
        return t
    return None


def source_of(unit):
    channel = {"office": "Institutional page", "program": "Program website"}.get(unit["type"], "Department website")
    if unit["id"] == "bulletin":
        channel = "Online bulletin board"
    return {"id": "web-" + unit["id"], "channel": channel, "en": unit.get("name_en") or unit["name_zh"],
            "zh": unit["name_zh"], "url": unit["url"]}


# ---------- records ----------

APPLY_WORDS = ("報名", "申請", "register", "registration", "apply", "sign up", "表單", "form", "forms.gle", "hsforms",
               "surveycake", "google.com/forms", "accupass", "kktix", "beclass")


def official_link(post):
    for u, t in post.get("links") or []:
        low = (u + " " + (t or "")).lower()
        if any(w in low for w in APPLY_WORDS) and not re.search(r"\.(jpg|png|gif)$", u, re.I):
            return u
    return None


def post_record(post, unit, tagger, now):
    kind = extract.classify(post["title"], post.get("list_name"))
    pub = date.fromisoformat(post["date"])
    text = post.get("text") or ""
    dl = extract.find_deadline(text, pub, kind, post["title"])   # the title alone is enough for some posts
    if not dl and kind == "event" and post.get("event_date"):
        dl = date.fromisoformat(post["event_date"])
    t_zh, t_en = post.get("title_zh"), post.get("title_en")
    s_zh = extract.summary(text) if text and post["lang"] == "zh" else None
    s_en = extract.summary(post.get("text_en") or (text if post["lang"] == "en" else "")) or None
    notes = []
    if post.get("date_estimated"):
        notes.append("Publish date estimated: this list does not show dates.")
    if not text:
        notes.append("Only the title was collected; open the original page for details.")
    return {
        "id": _id("web", unit["id"], post["key"]), "kind": kind,
        "title": {"zh": t_zh, "en": t_en}, "summary": {"zh": s_zh, "en": s_en},
        "department": {"zh": unit["name_zh"], "en": unit.get("name_en")},
        "source": "web-" + unit["id"], "source_url": post["url"], "link": official_link(post),
        "published": post["date"], "deadline": dl.isoformat() if dl else None,
        "original_lang": post["lang"], "translation": "official" if (t_zh and t_en) else "missing",
        "topics": tagger.tag(t_zh, t_en, s_zh, s_en), "related": [], "fetched_at": now,
        "is_sample": False, "_demo": " ".join(notes) or None,
    }


def person_records(profs, labs, unit, tagger, now):
    out = []
    unit_topics = tagger.unit_topics(unit["name_zh"] + " " + (unit.get("name_en") or ""))
    lab_ids = {}
    for lab in labs:
        lab_ids[lab["name"]] = "lab-" + unit["id"] + "-" + _h(lab["name"])
    for p in profs:
        title_zh = p.get("title_zh")
        title_en = p.get("title_en") or faculty.TITLE_EN.get(title_zh or "")
        pid = "prof-" + unit["id"] + "-" + _h(p["name_zh"])
        p["_id"] = pid
        zh_parts = [f"研究專長：{p['research']}" if p.get("research") else None,
                    f"學歷：{p['education']}" if p.get("education") else None,
                    f"實驗室：{p['lab']}" if p.get("lab") else None]
        en_parts = [f"Research: {p['research_en']}" if p.get("research_en") else None]
        if p.get("en_official"):
            tr = "official"
        elif p.get("name_en"):
            tr = "needs_review"      # English name is from the page, the title is a dictionary translation
        else:
            tr = "missing"
        related = [lab_ids[p["lab"]]] if p.get("lab") in lab_ids else []
        out.append({
            "id": pid, "kind": "professor",
            "title": {"zh": f"{p['name_zh']} {title_zh or ''}".strip(),
                      "en": f"{p['name_en']}, {title_en}" if p.get("name_en") and title_en else p.get("name_en")},
            "summary": {"zh": "。".join(x for x in zh_parts if x) or None, "en": " ".join(x for x in en_parts if x) or None},
            "department": {"zh": unit["name_zh"], "en": unit.get("name_en")},
            "source": "web-" + unit["id"], "source_url": p.get("source_url") or unit["url"],
            "link": p.get("homepage") or p.get("detail_url"), "published": None, "deadline": None,
            "original_lang": "zh", "translation": tr,
            "topics": list(dict.fromkeys(tagger.tag(p.get("research"), p.get("research_en"), p.get("lab")) + unit_topics))[:6],
            "related": related, "fetched_at": now, "is_sample": False,
            "name_en": p.get("name_en"), "_demo": None,
        })
    by_name = {p["name_zh"]: p for p in profs}
    for lab in labs:
        pi = by_name.get(lab.get("pi_zh") or "")
        is_zh = bool(extract.CJK_RE.search(lab["name"]))
        zh = [f"主持人：{lab['pi_zh']}" if lab.get("pi_zh") else None,
              f"研究方向：{lab['research']}" if lab.get("research") else None]
        en = [f"Principal investigator: {lab['pi_en']}" if lab.get("pi_en") else None]
        out.append({
            "id": lab_ids[lab["name"]], "kind": "lab",
            "title": {"zh": lab["name"] if is_zh else None, "en": None if is_zh else lab["name"]},
            "summary": {"zh": "。".join(x for x in zh if x) or None, "en": " ".join(x for x in en if x) or None},
            "department": {"zh": unit["name_zh"], "en": unit.get("name_en")},
            "source": "web-" + unit["id"], "source_url": lab.get("source_url") or unit["url"],
            "link": lab.get("link"), "published": None, "deadline": None,
            "original_lang": "zh" if is_zh else "en", "translation": "missing",
            "topics": list(dict.fromkeys(tagger.tag(lab["name"], lab.get("research")) + unit_topics))[:6],
            "related": [pi["_id"]] if pi and pi.get("_id") else [], "fetched_at": now, "is_sample": False, "_demo": None,
        })
    return out


def paper_records(papers, tagger, now, prof_index):
    out = []
    for w in papers:
        nthu = [a["name"] for a in w["nthu_authors"]]
        abstract = (w.get("abstract") or "")
        if len(abstract) > 700:
            abstract = abstract[:700].rsplit(" ", 1)[0] + "…"
        meta = [f"Published in {w['venue']}" if w.get("venue") else None,
                f"cited {w['cited_by']} times" if w.get("cited_by") else None,
                f"NTHU authors: {', '.join(nthu[:8])}" if nthu else None]
        summary = (abstract + "\n" if abstract else "") + " · ".join(x for x in meta if x)
        related = []
        for n in nthu:
            pid = prof_index.get(openalex.name_key(n))
            if pid and pid not in related:
                related.append(pid)
        out.append({
            "id": "paper-" + w["id"], "kind": "paper",
            "title": {"en": w["title"], "zh": None},
            "summary": {"en": summary.strip() or None, "zh": None},
            "department": {"en": w.get("subfield") or w.get("field"), "zh": None},
            "source": "openalex", "source_url": w["openalex_url"], "link": w.get("doi") or w.get("landing"),
            "published": w.get("date"), "deadline": None, "original_lang": w.get("language") or "en",
            "translation": "original_only",
            "topics": tagger.tag(w["title"], w.get("abstract"), w.get("topic"), w.get("subfield")),
            "related": related, "fetched_at": now, "is_sample": False, "_demo": None,
        })
    return out


# ---------- the run ----------

def run(mode="quick", only=SECTIONS, max_units=None, status=None, unit_filter=None):
    status = status or Status()
    cfg = MODES[mode]
    only = [s for s in only if s in SECTIONS]
    status.set(running=True, started=datetime.now().isoformat(timespec="seconds"), finished=None, error=None,
               done=0, total=0, counts={}, phase="starting")
    t0 = time.time()
    fetcher = Fetcher(cache_hours=cfg["cache_hours"], list_hours=cfg["list_hours"], log=status.say, max_requests=20000)
    tagger = Tagger()
    now = datetime.now().isoformat(timespec="seconds")
    report = {"mode": mode, "sections": only, "started": status.started, "units": {}}
    try:
        need_units = any(s in only for s in ("events", "people"))
        unit_list = []
        if need_units:
            status.set(phase="reading the NTHU unit directory")
            unit_list = units.load_units(fetcher, log=status.say)
            if unit_filter:
                if "events" in only:
                    # the bulletin's dated lists calibrate dates for sites that hide them
                    unit_filter = set(unit_filter) | {"bulletin"}
                unit_list = [u for u in unit_list if u["id"] in unit_filter]
            if max_units:
                offices = [u for u in unit_list if u["type"] == "office"]
                rest = [u for u in unit_list if u["type"] != "office"]
                unit_list = offices[:3] + rest[:max_units]
            status.say(f"{len(unit_list)} units to read")
            status.set(phase="reading home pages", total=len(unit_list), done=0)
            homes = {}

            def load_home(u):
                h = fetcher.get_list(u["url"])
                if not u.get("name_en"):      # official English list first, then the site's own title
                    u["name_en"] = unit_english_name(fetcher, u, h) if h else None
                return u, h

            with ThreadPoolExecutor(cfg["workers"]) as ex:
                for fut in as_completed([ex.submit(load_home, u) for u in unit_list]):
                    u, h = fut.result()
                    homes[u["id"]] = h
                    status.step()
            unit_list = [u for u in unit_list if homes.get(u["id"])]
            saved = unit_list + _others("units.json", lambda u: u["id"], unit_filter, "units")
            _write("units.json", {"generated": now, "units": saved,
                                  "sources": [source_of(u) for u in saved]})

        if "events" in only:
            status.set(phase="announcements and events", total=len(unit_list), done=0)
            english_for = (lambda u: True) if cfg["english"] == "all" else (lambda u: u["type"] == "office")
            items, per_unit = [], {}

            def do_events(u):
                try:
                    posts = events.scrape_unit(
                        fetcher, u, homes[u["id"]], days=cfg["days"], detail_days=cfg["detail_days"],
                        detail_limit=cfg["detail_limit"] * (3 if u["type"] == "office" else 1),
                        pages=cfg["bulletin_pages"] if u["id"] == "bulletin" else cfg["pages"],
                        english=english_for(u), calibrate=(u["id"] == "bulletin"), log=status.say)
                    return u, [post_record(p, u, tagger, now) for p in posts], None
                except Exception as e:
                    return u, [], f"{type(e).__name__}: {e}"

            # the campus bulletin first: its dated lists calibrate dates for sites that hide them
            first = [u for u in unit_list if u["id"] == "bulletin"]
            rest = [u for u in unit_list if u["id"] != "bulletin"]
            results = [do_events(u) for u in first]
            status.step(len(first))
            with ThreadPoolExecutor(cfg["workers"]) as ex:
                for fut in as_completed([ex.submit(do_events, u) for u in rest]):
                    results.append(fut.result())
                    u, recs, err = results[-1]
                    status.step()
                    if recs or err:
                        status.say(f"  {u['name_zh']}: {len(recs)} posts" + (f" (error: {err})" if err else ""))
            for u, recs, err in results:
                items += recs
                per_unit[u["id"]] = {"posts": len(recs), "error": err}
                report["units"].setdefault(u["id"], {}).update(per_unit[u["id"]])
            items += _others("events.json", lambda r: r["source"][len("web-"):], unit_filter)
            _write("events.json", {"generated": now, "items": items})
            status.counts["events"] = len(items)
            status.say(f"events and announcements: {len(items)}")

        if "people" in only:
            acad = [u for u in unit_list if u["type"] in ACADEMIC]
            status.set(phase="professors and labs", total=len(acad), done=0)
            items, seen_prof = [], {}

            def do_people(u):
                try:
                    profs, labs = faculty.scrape_unit(fetcher, u, homes[u["id"]], log=status.say,
                                                      en_pages=cfg["en_faculty"], detail_limit=cfg["prof_details"])
                    return u, profs, labs, None
                except Exception as e:
                    return u, [], [], f"{type(e).__name__}: {e}"

            with ThreadPoolExecutor(cfg["workers"]) as ex:
                results = []
                for fut in as_completed([ex.submit(do_people, u) for u in acad]):
                    u, profs, labs, err = fut.result()
                    results.append((u, profs, labs, err))
                    status.step()
                    if profs or labs or err:
                        status.say(f"  {u['name_zh']}: {len(profs)} professors, {len(labs)} labs"
                                   + (f" (error: {err})" if err else ""))
            # departments first, so a professor listed by both a college and a department
            # is kept under the department
            results.sort(key=lambda r: {"department": 0, "program": 1, "college": 2}.get(r[0]["type"], 3))
            n_prof = n_lab = 0
            for u, profs, labs, err in results:
                recs = person_records(profs, labs, u, tagger, now)
                for r in recs:
                    key = (r["kind"], (r["title"]["zh"] or r["title"]["en"] or "").split(" ")[0])
                    if key in seen_prof:
                        continue   # same person on several unit sites
                    seen_prof[key] = r["id"]
                    items.append(r)
                    n_prof += r["kind"] == "professor"
                    n_lab += r["kind"] == "lab"
                report["units"].setdefault(u["id"], {}).update({"professors": len(profs), "labs": len(labs), "people_error": err})
            items += _others("people.json", lambda r: r["source"][len("web-"):], unit_filter)
            _write("people.json", {"generated": now, "items": items})
            status.counts.update(professors=n_prof, labs=n_lab)
            status.say(f"professors: {n_prof}, labs: {n_lab}")

        if "papers" in only:
            status.set(phase="research papers (OpenAlex)", total=1, done=0)
            people = _read("people.json") or {"items": []}
            prof_index = {}
            for r in people["items"]:
                if r["kind"] == "professor" and r.get("name_en"):
                    prof_index.setdefault(openalex.name_key(r["name_en"]), r["id"])
            papers = openalex.fetch(fetcher, recent_pages=cfg["paper_recent"], cited_pages=cfg["paper_cited"],
                                    log=status.say)
            items = paper_records(papers, tagger, now, prof_index)
            # keep papers from earlier runs (OpenAlex may stop answering part-way through
            # its free daily budget); re-link them in case new professor names were found
            old = (_read("papers.json") or {}).get("items", [])
            have = {i["id"] for i in items}
            keep_after = (date.today().replace(year=date.today().year - 3)).isoformat()
            for o in old:
                if o["id"] not in have and (o.get("published") or "") >= keep_after:
                    items.append(o)
            for i in items:
                for n in re.findall(r"NTHU authors: (.*)$", i["summary"]["en"] or "", re.M)[:1]:
                    for name in n.split(", "):
                        pid = prof_index.get(openalex.name_key(name))
                        if pid and pid not in i["related"]:
                            i["related"].append(pid)
            items = items[:3000]
            if items:
                _write("papers.json", {"generated": now, "items": items,
                                       "sources": [{"id": "openalex", "channel": "Research database",
                                                    "en": "OpenAlex open research catalogue",
                                                    "zh": "OpenAlex 開放學術資料庫", "url": "https://openalex.org/"}]})
            linked = sum(1 for i in items if i["related"])
            status.counts["papers"] = len(items)
            status.say(f"papers: {len(items)} ({linked} linked to a professor)")
            status.step()

        report.update(finished=datetime.now().isoformat(timespec="seconds"), seconds=round(time.time() - t0),
                      counts=dict(status.counts), fetch=fetcher.stats())
        _write("last_run.json", report)
        status.say(f"done in {round(time.time() - t0)} s; {fetcher.stats()}")
    except Exception as e:
        status.set(error=f"{type(e).__name__}: {e}")
        status.say(traceback.format_exc())
        raise
    finally:
        status.set(running=False, finished=datetime.now().isoformat(timespec="seconds"), phase="finished")
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=MODES, default="quick")
    ap.add_argument("--only", default=",".join(SECTIONS), help="events,people,papers")
    ap.add_argument("--max-units", type=int, default=None)
    ap.add_argument("--units", default=None, help="comma separated unit ids, e.g. phys,dcs,bulletin")
    ap.add_argument("--no-db", action="store_true", help="do not rebuild nthu.db afterwards")
    a = ap.parse_args()
    run(a.mode, [s.strip() for s in a.only.split(",")], a.max_units,
        unit_filter=set(a.units.split(",")) if a.units else None)
    if not a.no_db:
        import db
        counts = db.build()
        print("database rebuilt:", counts)


if __name__ == "__main__":
    main()
