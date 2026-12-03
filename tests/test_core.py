"""Run: python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import bilingual  # noqa: E402
import db  # noqa: E402
import discovery  # noqa: E402

EXPECTED_FLAGS = {"fund-intl-scholar", "ann-ura-call", "ann-workshop-fpga",
                  "ann-exchange", "evt-satellite-talk"}


def rec(**kw):
    base = {f"{f}_{l}": None for f in ("title", "summary", "elig") for l in ("en", "zh")}
    base.update(kw)
    return base


class TestFactExtraction(unittest.TestCase):
    def test_dates_across_formats(self):
        self.assertEqual(bilingual.extract_dates("by December 20, 2026"), {"12-20"})
        self.assertEqual(bilingual.extract_dates("請於115年12月20日前"), {"12-20"})
        self.assertEqual(bilingual.extract_dates("截止 115/12/20"), {"12-20"})
        self.assertEqual(bilingual.extract_dates("2025年10月1日"), {"10-01"})
        self.assertEqual(bilingual.extract_dates("on 2026-03-05"), {"03-05"})

    def test_amounts(self):
        self.assertEqual(bilingual.extract_amounts("NT$30,000"), {30000})
        self.assertEqual(bilingual.extract_amounts("新臺幣3萬元"), {30000})
        self.assertEqual(bilingual.extract_amounts("每月研究津貼新臺幣6,000元"), {6000})

    def test_email_next_to_chinese(self):
        self.assertEqual(bilingual.extract_facts("寄至a.b@example.edu。")["emails"], {"a.b@example.edu"})


class TestEquivalence(unittest.TestCase):
    def test_equivalent_record_passes(self):
        r = rec(title_en="Grant", title_zh="補助", summary_en="NT$5,000 by December 1, 2026.",
                summary_zh="新臺幣5,000元，115年12月1日截止。")
        self.assertEqual(bilingual.check(r), [])

    def test_missing_deadline_in_english(self):
        r = rec(title_en="Grant", title_zh="補助", summary_en="Apply online now please.",
                summary_zh="請於115年12月1日前申請。")
        codes = [i["code"] for i in bilingual.check(r)]
        self.assertIn("missing_dates", codes)

    def test_no_chinese_version(self):
        r = rec(title_en="Talk", summary_en="A talk.")
        self.assertEqual(bilingual.check(r)[0]["code"], "no_version")


class TestWithDatabase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.build()
        cls.con = db.connect()

    @classmethod
    def tearDownClass(cls):
        cls.con.close()

    def test_flags_exactly_the_demo_records(self):
        flagged = {r["id"] for r in self.con.execute("SELECT * FROM items WHERE is_sample=1")
                   if bilingual.check(r)}
        self.assertEqual(flagged, EXPECTED_FLAGS)

    def test_duplicate_detected(self):
        dup = self.con.execute(
            "SELECT duplicate_of FROM items WHERE id='fund-tsinghua-excellence-mail'").fetchone()[0]
        self.assertEqual(dup, "fund-tsinghua-excellence")

    def test_avionics_spans_kinds(self):
        res = discovery.search(self.con, "avionics")
        kinds = {r["item"]["kind"] for r in res["results"]}
        for k in ("professor", "lab", "program", "funding", "event", "announcement"):
            self.assertIn(k, kinds)
        related = {t for t, _, _ in res["related"]}
        self.assertTrue({"embedded", "control", "signal"} <= related)

    def test_short_alias_does_not_match_inside_word(self):
        g = discovery.Graph(self.con)
        self.assertEqual(g.match("avionics"), ["avionics"])

    def test_chinese_query(self):
        g = discovery.Graph(self.con)
        self.assertIn("avionics", g.match("航空電子"))

    def test_real_records_have_sources(self):
        rows = self.con.execute("SELECT id, source_url FROM items WHERE is_sample=0").fetchall()
        self.assertTrue(rows)
        self.assertEqual([r["id"] for r in rows if not r["source_url"]], [])

    def test_named_subjects_find_real_records(self):
        for q in ("EECS", "Business", "Engineering Technology", "Education Sciences", "Chinese", "IBP", "電機資訊", "商管"):
            res = discovery.search(self.con, q)
            self.assertTrue(res["seeds"], q)
            self.assertGreaterEqual(sum(1 for r in res["results"] if not r["item"]["is_sample"]), 3, q)

    def test_month_range(self):
        self.assertEqual(bilingual.extract_dates("April 1–14"), {"04-01", "04-14"})

    def test_expired_hidden_from_search(self):
        ids = {r["item"]["id"] for r in discovery.search(self.con, "sustainability")["results"]}
        self.assertNotIn("fund-green-startup", ids)


if __name__ == "__main__":
    unittest.main()
