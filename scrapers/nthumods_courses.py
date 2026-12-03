"""Fetch a small set of NTHU courses from the NTHUMods public API.

!! This script has NOT been run yet. !!
api.nthumods.com's robots.txt allows general clients (User-agent: *,
Content-Signal: search=yes, ai-train=no, use=reference) but blocks AI crawlers.

Before running:
  * Check https://api.nthumods.com/robots.txt and the project's licence again.
  * Consider emailing the NTHUMods team (listed on their GitHub org page).
  * Keep it small: this script makes one request per keyword, 1 second apart,
    and only keeps reference fields (code, names, teacher, credits).

Run:   python scrapers/nthumods_courses.py
Then:  python db.py      (loads data/items_nthumods.json as kind "course")

The API is documented in the NTHUMods repository (services/api/README.md):
POST https://api.nthumods.com/search  {"query": ..., "limit": ...}
Field names below come from that README and were not verified against a live
response; the script prints the keys it actually receives so you can adjust.
"""
import json
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

API = "https://api.nthumods.com/search"
OUT = Path(__file__).resolve().parent.parent / "data" / "items_nthumods.json"
HEADERS = {"User-Agent": "nthu-info-hub-student-prototype/0.1", "Content-Type": "application/json"}

# keyword -> topic ids in data/topics.json
KEYWORDS = {
    "avionics": ["avionics", "aerospace"], "aerospace": ["aerospace"], "embedded": ["embedded"],
    "control": ["control"], "signal processing": ["signal"], "robot": ["robotics"],
    "machine learning": ["ml", "ai"], "computer vision": ["vision"], "semiconductor": ["semi"],
    "circuit": ["ic"], "security": ["security"], "finance": ["finance", "business"],
    "marketing": ["marketing", "business"], "management": ["business", "techmgmt"],
    "economics": ["econ"], "education": ["education"], "Chinese": ["chinese"],
}
PER_KEYWORD = 8


def search(query):
    body = json.dumps({"query": query, "limit": PER_KEYWORD}).encode()
    req = urllib.request.Request(API, data=body, headers=HEADERS, method="POST")
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.loads(r.read().decode("utf-8"))
    # the response may be a list or {"hits": [...]} depending on the API version
    return data.get("hits", data) if isinstance(data, dict) else data


def to_item(c, topics):
    code = (c.get("raw_id") or c.get("course") or c.get("id") or "").strip()
    name_en, name_zh = c.get("name_en"), c.get("name_zh")
    teacher = c.get("teacher_en") or c.get("teacher_zh")
    teacher = ", ".join(teacher) if isinstance(teacher, list) else teacher
    credits = c.get("credits")
    en = f"Course {code}" + (f", {credits} credits" if credits else "") + (f". Teacher: {teacher}." if teacher else ".")
    zh = f"課號 {code}" + (f"，{credits} 學分" if credits else "") + (f"。授課教師：{teacher}。" if teacher else "。")
    return {
        "id": f"course-{code.replace(' ', '')}", "kind": "course",
        "title": {"en": name_en or None, "zh": name_zh or None},
        "summary": {"en": en, "zh": zh},
        "department": {"en": c.get("department"), "zh": c.get("department")},
        "source": "nthumods", "source_url": f"https://nthumods.com/en/courses/{code.replace(' ', '')}",
        "topics": topics, "original_lang": "zh", "translation": "official",
        "is_sample": False, "fetched_at": date.today().isoformat(), "related": [],
    }


def main():
    items, seen = [], set()
    for kw, topics in KEYWORDS.items():
        try:
            hits = search(kw)
        except Exception as e:  # network errors, schema changes
            print(f"[{kw}] failed: {e}", file=sys.stderr)
            continue
        if hits and not items:
            print("Keys in first result:", sorted(hits[0].keys()))
        for c in hits:
            it = to_item(c, topics)
            if it["id"] in seen or not (it["title"]["en"] or it["title"]["zh"]):
                continue
            seen.add(it["id"])
            items.append(it)
        print(f"[{kw}] {len(hits)} hits")
        time.sleep(1.0)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"_note": "Fetched from api.nthumods.com (unofficial, community-run). Verify against the official NTHU course catalogue.",
                   "items": items}, f, ensure_ascii=False, indent=2)
    print(f"Wrote {len(items)} courses to {OUT}")


if __name__ == "__main__":
    main()
