"""Recent NTHU research papers from OpenAlex (https://openalex.org), an open
catalogue of scholarly works. Filtered to NTHU (institution I25846049, ROR
00zdnkx70). OpenAlex gives every network a small free daily budget; set the
OPENALEX_API_KEY environment variable to use your own free key instead.
"""
import os
import re
import urllib.parse
from datetime import date, timedelta

NTHU = "I25846049"
API = "https://api.openalex.org/works"
PER_PAGE = 50          # small pages: papers by big collaborations carry thousands of authors
MAX_AUTHORS = 100
FIELDS = ("id,doi,title,publication_date,authorships,cited_by_count,primary_topic,"
          "abstract_inverted_index,primary_location,type,language")


def abstract(inv):
    """OpenAlex stores abstracts as {word: [positions]}; rebuild the text."""
    if not inv:
        return None
    pos = {}
    for word, ps in inv.items():
        for p in ps:
            pos[p] = word
    return " ".join(pos[i] for i in sorted(pos))


def _url(params):
    key = os.environ.get("OPENALEX_API_KEY")
    if key:
        params = dict(params, api_key=key)
    return API + "?" + urllib.parse.urlencode(params, safe=":,|")


def _pages(fetcher, flt, sort, max_pages, log):
    # plain page numbers (cursor paging needs an API key)
    for page in range(1, max_pages + 1):
        d = fetcher.get_json(_url({"filter": flt, "sort": sort, "per-page": PER_PAGE, "select": FIELDS, "page": page}))
        if not d or not d.get("results"):
            if d is None:
                log("  OpenAlex did not answer (daily free budget used up?)")
            return
        yield from d["results"]
        if len(d["results"]) < PER_PAGE:
            return


def fetch(fetcher, recent_pages=4, cited_pages=2, months=12, log=print):
    """Return paper dicts (newest first), de-duplicated."""
    since = (date.today() - timedelta(days=30 * months)).isoformat()
    three_years = (date.today() - timedelta(days=3 * 365)).isoformat()
    seen, out = set(), []
    jobs = [(f"institutions.id:{NTHU},from_publication_date:{since},to_publication_date:{date.today().isoformat()}",
             "publication_date:desc", recent_pages),
            (f"institutions.id:{NTHU},from_publication_date:{three_years}", "cited_by_count:desc", cited_pages)]
    for flt, sort, n in jobs:
        for w in _pages(fetcher, flt, sort, n, log):
            if w["id"] in seen or not w.get("title") or w.get("type") in ("paratext", "erratum", "retraction"):
                continue
            if len(w.get("authorships") or []) > MAX_AUTHORS:
                continue
            seen.add(w["id"])
            out.append(simplify(w))
    return out


def simplify(w):
    authors, nthu_authors = [], []
    for a in w.get("authorships") or []:
        name = (a.get("author") or {}).get("display_name")
        if not name:
            continue
        authors.append(name)
        if any((i.get("id") or "").endswith(NTHU) for i in a.get("institutions") or []):
            nthu_authors.append({"name": name, "id": (a.get("author") or {}).get("id"),
                                 "affiliation": "; ".join(a.get("raw_affiliation_strings") or [])[:200]})
    loc = w.get("primary_location") or {}
    venue = ((loc.get("source") or {}).get("display_name")) if loc else None
    topic = w.get("primary_topic") or {}
    return {
        "id": w["id"].rsplit("/", 1)[-1], "openalex_url": w["id"], "doi": w.get("doi"),
        "title": re.sub(r"<[^>]+>", "", w["title"]).strip(), "date": w.get("publication_date"),
        "authors": authors, "nthu_authors": nthu_authors, "venue": venue,
        "cited_by": w.get("cited_by_count", 0), "abstract": abstract(w.get("abstract_inverted_index")),
        "topic": topic.get("display_name"), "subfield": (topic.get("subfield") or {}).get("display_name"),
        "field": (topic.get("field") or {}).get("display_name"), "language": w.get("language"),
        "landing": loc.get("landing_page_url") if loc else None,
    }


def name_key(name):
    """'Chiu, Hung-Lin' and 'Hung-Lin Chiu' -> the same key."""
    toks = re.split(r"[\s,\-‐.]+", (name or "").lower())
    return " ".join(sorted(t for t in toks if t))
