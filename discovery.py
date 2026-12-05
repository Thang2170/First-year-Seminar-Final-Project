"""Personalized discovery over the topic graph (proposal section 3.3 / stage 4).

search("avionics") -> matches the 'avionics' topic, spreads out through the
graph to related fields (embedded systems, control, signal processing...),
then ranks every record tagged with any of those topics. Each result carries
a human-readable reason: the path through the graph that connected it.
"""
import heapq
import json
import re
from datetime import date

MIN_TOPIC_SCORE = 0.45   # stop spreading when relatedness falls below this
MAX_DEPTH = 2
MIN_RESULT_SCORE = 0.6   # hide weak, far-away matches
# umbrella topics: searching them fans out, but other searches never spread into
# them (otherwise "avionics" -> embedded -> EECS would pull in every EECS unit)
UMBRELLA = {"eecs", "engineering", "intl"}


class Graph:
    def __init__(self, con):
        self.topics = {}
        for r in con.execute("SELECT * FROM topics"):
            self.topics[r["id"]] = {"id": r["id"], "en": r["name_en"], "zh": r["name_zh"],
                                    "aliases": json.loads(r["aliases"])}
        self.adj = {t: [] for t in self.topics}
        for r in con.execute("SELECT * FROM topic_edges"):
            self.adj[r["a"]].append((r["b"], r["weight"]))
            self.adj[r["b"]].append((r["a"], r["weight"]))

    def match(self, query):
        """Topics named by the query, in either language. Substring matching,
        because Chinese has no spaces between words."""
        q = (query or "").strip().lower()
        if not q:
            return []
        words = set(re.findall(r"[a-z0-9+#-]+", q))
        hits = []
        for t in self.topics.values():
            names = [t["en"].lower(), t["zh"], t["id"]] + [a.lower() for a in t["aliases"]]
            if any(self._contains(q, words, n) or self._contains(n, None, q) for n in names):
                hits.append(t["id"])
        return hits

    @staticmethod
    def _contains(haystack, words, needle):
        """Chinese: plain substring (no word boundaries). ASCII: whole words,
        so 'ic' does not match inside 'avionics'."""
        if not needle or len(needle) < 2:
            return False
        if not needle.isascii():
            return needle in haystack
        if words is None:  # query inside a topic name: only for longer queries
            return len(needle) >= 4 and re.search(rf"\b{re.escape(needle)}\b", haystack) is not None
        return re.search(rf"(?<![a-z0-9]){re.escape(needle)}(?![a-z0-9])", haystack) is not None

    def expand(self, seeds):
        """Best-first spread from the seed topics.
        Returns {topic: (score, path)} where path is the list of topic ids."""
        best = {}
        heap = [(-1.0, [s]) for s in seeds]
        heapq.heapify(heap)
        while heap:
            neg, path = heapq.heappop(heap)
            node, sc = path[-1], -neg
            if node in best:
                continue
            best[node] = (sc, path)
            if len(path) - 1 >= MAX_DEPTH:
                continue
            for nb, w in self.adj[node]:
                if nb in UMBRELLA:
                    continue
                if nb not in best and sc * w >= MIN_TOPIC_SCORE:
                    heapq.heappush(heap, (-(sc * w), path + [nb]))
        return best

    def name(self, tid, lang):
        return self.topics[tid][lang]


def _item_topics(con):
    m = {}
    for r in con.execute("SELECT item_id, topic_id FROM item_topics"):
        m.setdefault(r["item_id"], []).append(r["topic_id"])
    return m


def visible_items(con, include_expired=True, real_only=False):
    rows = con.execute(
        "SELECT * FROM items WHERE status='approved' AND duplicate_of IS NULL"
        + (" AND is_sample=0" if real_only else "")).fetchall()
    today = date.today().isoformat()
    return [r for r in rows if include_expired or not r["deadline"] or r["deadline"] >= today]


def search(con, query, include_expired=False, graph=None, real_only=False):
    """Returns dict with matched topics, expanded topics and ranked results."""
    graph = graph or Graph(con)
    seeds = graph.match(query)
    expanded = graph.expand(seeds) if seeds else {}
    tags = _item_topics(con)
    q = (query or "").strip().lower()

    results = []
    for it in visible_items(con, include_expired, real_only):
        best, reason = 0.0, None
        for t in tags.get(it["id"], []):
            if t in expanded and expanded[t][0] > best:
                best, reason = expanded[t]
        text = " ".join(filter(None, [it["title_en"], it["title_zh"], it["summary_en"], it["summary_zh"]])).lower()
        text_hit = bool(q) and q in text
        if text_hit:
            best += 0.5
        if best < MIN_RESULT_SCORE:
            continue
        # small bonus for records tagged with several relevant topics
        n_rel = sum(1 for t in tags.get(it["id"], []) if t in expanded)
        best += 0.05 * max(0, n_rel - 1)
        results.append({"item": it, "score": round(best, 3), "path": reason, "text_hit": text_hit})

    results.sort(key=lambda r: (-r["score"], r["item"]["deadline"] or "9999"))
    related = sorted(((t, sc, p) for t, (sc, p) in expanded.items()), key=lambda x: -x[1])
    return {"query": query, "seeds": seeds, "related": related, "results": results, "graph": graph}


def recommend(con, interests, limit=30, real_only=False):
    """Profile-based recommendations: union of searches for each interest,
    expired items removed, best score kept per record."""
    graph = Graph(con)
    merged = {}
    for interest in interests:
        for r in search(con, interest, include_expired=False, graph=graph, real_only=real_only)["results"]:
            cur = merged.get(r["item"]["id"])
            if not cur or r["score"] > cur["score"]:
                merged[r["item"]["id"]] = dict(r, interest=interest)
    out = sorted(merged.values(), key=lambda r: -r["score"])[:limit]
    act_soon = sorted((r for r in out if r["item"]["deadline"]),
                      key=lambda r: r["item"]["deadline"])[:5]
    return {"results": out, "act_soon": act_soon, "graph": graph}
