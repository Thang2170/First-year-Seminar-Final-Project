"""Tag scraped records with topics from the hand-built topic graph (data/topics.json).

The same alias lists that power search are matched against a record's title,
description and research areas. A few aliases are fine as search words but far
too common inside running text (e.g. 智慧 also appears in 智慧財產), so they are
not used for tagging.
"""
import json
import re
from pathlib import Path

TOPICS = Path(__file__).resolve().parent.parent / "data" / "topics.json"

TOO_COMMON = {"智慧", "space", "cloud", "strategy", "translation", "international", "exchange", "overseas",
              "management", "chip", "innovation", "視覺", "security", "國際", "交換", "工程", "engineering",
              "health", "運動", "機械", "電力", "材料", "教育", "education", "programming", "software", "teaching",
              "design", "data analysis", "law", "legal", "arts", "sensor", "control systems", "法律", "認知",
              "環境", "career", "實習", "novel"}
UMBRELLA = {"eecs", "engineering", "intl"}


class Tagger:
    def __init__(self, path=TOPICS):
        g = json.loads(Path(path).read_text(encoding="utf-8"))
        self.topics = g["topics"]
        self.rules = []
        for t in self.topics:
            words = {t["en"].lower(), t["zh"]} | {a.lower() for a in t["aliases"]}
            for w in words:
                if w in TOO_COMMON or len(w) < 2:
                    continue
                if w.isascii():
                    pat = re.compile(rf"(?<![a-z0-9]){re.escape(w)}(?![a-z0-9])")
                else:
                    pat = re.compile(re.escape(w))
                self.rules.append((t["id"], pat))

    def tag(self, *texts, limit=6, allow_umbrella=False):
        text = " ".join(t for t in texts if t).lower()
        hits = {}
        for tid, pat in self.rules:
            if tid in UMBRELLA and not allow_umbrella:
                continue
            n = len(pat.findall(text))
            if n:
                hits[tid] = hits.get(tid, 0) + n
        return [t for t, _ in sorted(hits.items(), key=lambda x: -x[1])][:limit]

    def unit_topics(self, unit_name):
        """Topics a department stands for, from its own name (物理學系 -> physics)."""
        return self.tag(unit_name, limit=3, allow_umbrella=True)
