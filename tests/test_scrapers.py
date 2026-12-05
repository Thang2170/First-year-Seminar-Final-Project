"""Parser tests for the scrapers, on small hand-written pages (no network).
Run: python -m unittest discover -s tests"""
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scrapers import events, extract, faculty, openalex, rpage  # noqa: E402
from scrapers.tagging import Tagger  # noqa: E402

LIST_PAGE = """
<div id="Dyn_2_1"><h2 class="mt-title">行政公告</h2>
<div class="d-item"><i class="mdate before">2026-12-02</i> <a href="/p/406-1086-319796,r5074.php?Lang=zh-tw">MATLAB Day 無人機研討會</a></div>
<div class="d-item"><i class="mdate before">2026-12-01</i> <a href="/p/406-1086-319731,r5074.php?Lang=zh-tw">【轉知】校園AI推廣研討會</a></div>
<script>var option = { urlPrefix: 'https://bulletin.site.nthu.edu.tw/p/403-1086-5074-PAGE.php?Lang=zh-tw', totalPage:75 }</script>
</div><div id="Dyn_footer"></div>"""

FACULTY_CARDS = """
<div id="Dyn_2_2">
<div class="d-item h-il-d col-sm-12"><div class="d-img"><a href="https://stat.site.nthu.edu.tw/p/450-1327-142444,c0.php">
<img alt="徐南蓉 教授圖片"></a></div><div class="d-txt"><div class="meditor"><table>
<tr><td>學歷</td><td>美國愛荷華州立大學博士</td></tr>
<tr><td>研究領域</td><td>時間序列分析</td></tr>
<tr><td>分機</td><td>42646</td></tr>
<tr><td>Email</td><td>someone@stat.nthu.edu.tw</td></tr></table></div></div></div>
<div class="d-item h-il-d col-sm-12"><div class="d-txt"><div class="meditor">
<p>◆ 周志遠</p><ul><li>特聘教授</li><li>研究領域：</li><li>分散式系統</li><li>雲端計算</li>
<li>研究室： 資電836(分機33538)</li><li>信箱：jchou@cs.example.edu</li></ul></div></div></div>
</div><div id="Dyn_footer"></div>"""


class TestRpage(unittest.TestCase):
    def test_list_rows_pages_and_prefix(self):
        rows, total, prefix = rpage.parse_list(LIST_PAGE, "https://bulletin.site.nthu.edu.tw/p/403-1086-5074.php")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["date"], "2026-12-02")
        self.assertTrue(rows[0]["url"].startswith("https://bulletin.site.nthu.edu.tw/p/406-1086-319796"))
        self.assertEqual(total, 75)
        self.assertIn("PAGE", prefix)

    def test_site_id_prefers_own_site(self):
        html = '<img src="/var/file/1/1174/a.png"><img src="/var/file/1/1174/b.png"><a href="/p/404-1177-1.php">x</a>'
        self.assertEqual(rpage.site_id(html), "1174")

    def test_lang_url(self):
        self.assertEqual(rpage.lang_url("https://x/p/1.php?Lang=zh-tw", "en"), "https://x/p/1.php?Lang=en")
        self.assertEqual(rpage.lang_url("https://x/", "en"), "https://x/?Lang=en")


class TestFaculty(unittest.TestCase):
    def test_cards_give_names_titles_research_and_no_contact_details(self):
        people = faculty.people_on(FACULTY_CARDS, "https://stat.site.nthu.edu.tw/p/403-1327-406.php")
        names = {p["name_zh"]: p for p in people}
        self.assertEqual(set(names), {"徐南蓉", "周志遠"})
        self.assertEqual(names["徐南蓉"]["title_zh"], "教授")
        self.assertEqual(names["徐南蓉"]["research"], "時間序列分析")
        self.assertEqual(names["周志遠"]["title_zh"], "特聘教授")
        self.assertIn("雲端計算", names["周志遠"]["research"])
        blob = repr(people)
        self.assertNotIn("@", blob)          # no e-mail addresses kept
        self.assertNotIn("42646", blob)      # no phone extensions kept

    def test_name_line(self):
        self.assertEqual(faculty.name_of("葉麗琴 教授"), ("葉麗琴", "教授"))
        self.assertEqual(faculty.name_of("◆ 黃能富"), ("黃能富", None))
        self.assertEqual(faculty.name_of("研究領域：動態系統")[0], None)
        self.assertEqual(faculty.name_of("專任教師")[0], None)

    def test_english_names(self):
        self.assertEqual(faculty.clean_en_name("Associate Professor Huei-Ru Chen"), "Huei-Ru Chen")
        self.assertEqual(faculty.clean_en_name("Chiu, Hung-Lin"), "Chiu, Hung-Lin")
        self.assertIsNone(faculty.clean_en_name("Applied Econometrics"))
        self.assertIsNone(faculty.clean_en_name("Professor Liu"))

    def test_lab_names(self):
        self.assertEqual(faculty.clean_lab("婉菁老師-工商心理實驗室"), "工商心理實驗室")
        self.assertIsNone(faculty.clean_lab("教師研究室"))
        self.assertIsNone(faculty.clean_lab("研究室"))

    def test_faculty_links_skip_adjunct_and_staff(self):
        html = ('<a href="https://x.site.nthu.edu.tw/p/412-1-1.php">兼任師資</a>'
                '<a href="https://x.site.nthu.edu.tw/p/412-1-2.php">行政人員</a>'
                '<a href="https://x.site.nthu.edu.tw/p/412-1-3.php">專任師資</a>')
        links = faculty.faculty_links(html, "https://x.site.nthu.edu.tw/")
        self.assertEqual([t for t, _ in links], ["專任師資"])


class TestExtract(unittest.TestCase):
    def test_dates_in_many_formats(self):
        ref = date(2026, 12, 1)
        found = {d for _, d in extract.dates_in("115年12月20日、2027/1/5、12/15(二)、January 8", ref)}
        self.assertTrue({date(2026, 12, 20), date(2027, 1, 5), date(2026, 12, 15), date(2027, 1, 8)} <= found)

    def test_deadline_needs_a_label(self):
        pub = date(2026, 12, 1)
        self.assertEqual(extract.find_deadline("報名截止：12/20(日)", pub, "announcement"), date(2026, 12, 20))
        self.assertIsNone(extract.find_deadline("活動照片 12/20", pub, "announcement"))
        # table layout: the date is on the line before its label
        self.assertEqual(extract.find_deadline("2027年1月25日\n申請截止日期", pub, "funding"), date(2027, 1, 25))

    def test_event_date_from_title_or_text(self):
        pub = date(2026, 12, 2)
        self.assertEqual(extract.find_deadline("", pub, "event", "2026/12/8 Prof. Lin seminar"), date(2026, 12, 8))
        self.assertEqual(extract.find_deadline("▍ 活動資訊\n12/15下午1:30", pub, "event"), date(2026, 12, 15))

    def test_classify(self):
        self.assertEqual(extract.classify("MATLAB Day 無人機校園研討會"), "event")
        self.assertEqual(extract.classify("115學年度獎學金申請"), "funding")
        self.assertEqual(extract.classify("賀! 同學榮獲海報競賽第二名"), "announcement")
        self.assertEqual(extract.classify("2027 global summer school"), "program")
        self.assertEqual(extract.classify("【徵兼任助理】研究計畫徵兼任助理1名"), "announcement")

    def test_deadline_in_title_only(self):
        pub = date(2026, 9, 4)
        self.assertEqual(extract.find_deadline("", pub, "funding", "「張昭鼎教授紀念獎學金」- (115.9.23截止)"),
                         date(2026, 9, 23))

    def test_main_html_drops_menu(self):
        html = '<div class="header">選單</div><div id="Dyn_2_1">內容</div><div id="Dyn_footer">頁尾</div>'
        self.assertEqual(extract.main_html(html).count("選單"), 0)
        self.assertIn("內容", extract.main_html(html))


class TestEvents(unittest.TestCase):
    def test_generic_rows_from_date_and_link(self):
        html = ("<li><span>2026-12-02</span><a href='/news?id=1'>「期末考請假規範」相關資訊公告</a></li>"
                "<li><span>2099-01-04</span><a href='/talk?id=2'>Conference on Geometric Analysis</a></li>")
        rows = events.generic_rows(html, "https://www.math.nthu.edu.tw/")
        self.assertEqual(rows[0]["date"], "2026-12-02")
        self.assertEqual(rows[1].get("event_date"), "2099-01-04")   # future date = event date

    def test_generic_rows_english_month_dates(self):
        # IBP-style card: the date sits in its own <p> just above the title link
        html = ('<li><p class="time"><i></i>Sep,11 2026</p><div class="h3">'
                '<a href="/news-132.html">[Fall 2027] Application Guidelines</a></div></li>'
                '<li><p class="time">Jul,13 2026</p><a href="/news-131.html">Summer Is More Than a Break</a></li>')
        rows = events.generic_rows(html, "https://ibp.nthu.edu.tw/news.html")
        self.assertEqual([r["date"] for r in rows], ["2026-09-11", "2026-07-13"])

    def test_date_estimate_ignores_pinned_posts(self):
        c = events.DateFromId()
        for i in range(20):   # one post number per ~60 a day
            c.add(f"https://x/p/406-1-{300000 + 60 * i},r1.php", date.fromordinal(date(2026, 11, 1).toordinal() + i).isoformat())
        c.add("https://x/p/406-1-100000,r1.php", "2026-11-30")     # old post pinned to the top
        est = c.estimate("https://x/p/406-1-300600,r1.php")
        self.assertLessEqual(abs((est - date(2026, 11, 11)).days), 1)


class TestTaggingAndPapers(unittest.TestCase):
    def test_tagging(self):
        t = Tagger()
        self.assertIn("quantum", t.tag("量子多體態冬季學校"))
        self.assertIn("physics", t.unit_topics("物理學系"))
        self.assertNotIn("ai", t.tag("智慧財產權講座"))   # 智慧 alone is too common to tag

    def test_openalex_abstract_and_names(self):
        self.assertEqual(openalex.abstract({"Hello": [0], "world": [1], "again": [2]}), "Hello world again")
        self.assertEqual(openalex.name_key("Chiu, Hung-Lin"), openalex.name_key("Hung-Lin Chiu"))


class TestEnglishNames(unittest.TestCase):
    def test_english_name_in_card_lines(self):
        self.assertEqual(faculty.en_name_in("I-Chun Tsai, Professor & Chairman"), "I-Chun Tsai")
        self.assertEqual(faculty.en_name_in("Ng, Chon-Ip (吳俊業)"), "Ng, Chon-Ip")
        self.assertEqual(faculty.en_name_in("蔡怡純 I-Chun Tsai"), "I-Chun Tsai")
        self.assertIsNone(faculty.en_name_in("Applied Econometrics"))

    def test_surname_check(self):
        self.assertTrue(faculty.surname_fits("張建文", "Chien-Wen Chang"))
        self.assertFalse(faculty.surname_fits("張建文", "Hsin-Cheng Chiu"))
        self.assertTrue(faculty.surname_fits("賈某某", "Anyone Here"))      # unknown surname: no opinion

    def test_pairing_rejects_wrong_surname_and_uses_printed_chinese_name(self):
        zh = [{"name_zh": "張建文", "detail_url": "https://x/p/450-1-10,c0.php"},
              {"name_zh": "吳俊業", "detail_url": "https://x/p/450-1-11,c0.php"}]
        en = [{"name_en": "Hsin-Cheng Chiu", "name_zh": None, "detail_url": "https://x/p/450-1-10,c0.php"},
              {"name_en": "Ng, Chon-Ip", "name_zh": "吳俊業", "detail_url": "https://x/p/450-1-99,c0.php"}]
        faculty.pair(zh, en)
        self.assertIsNone(zh[0].get("name_en"))
        self.assertEqual(zh[1]["name_en"], "Ng, Chon-Ip")

    def test_fallback_names_without_pypinyin(self):
        from scrapers import english
        saved, english.lazy_pinyin = english.lazy_pinyin, None
        try:
            items = [{"kind": "professor", "title": {"zh": "吳貞慧 副教授", "en": None}, "source": "web-x",
                      "translation": "missing", "department": {"zh": "某系", "en": None}},
                     {"kind": "lab", "title": {"zh": "介面實驗室", "en": None}, "source": "web-x",
                      "summary": {"zh": "主持人：吳貞慧", "en": None}, "translation": "missing",
                      "department": {"zh": "某系", "en": None}}]
            english.fill(items, {"web-x": "Department of X"})
        finally:
            english.lazy_pinyin = saved
        self.assertEqual(items[0]["title"]["en"], "Associate Professor Wu (吳貞慧)")
        self.assertEqual(items[0]["translation"], "auto_name")
        self.assertEqual(items[1]["title"]["en"], "Lab of Prof. Wu (吳貞慧)")
        self.assertEqual(items[0]["department"]["en"], "Department of X")

    def test_full_romanization_format(self):
        from scrapers import english
        fake = {"小明": ["hsiao3", "ming2"], "王": ["wang2"]}
        saved, saved_style = english.lazy_pinyin, getattr(english, "Style", None)
        english.lazy_pinyin = lambda text, style=None: fake.get(text, ["x"])
        english.Style = type("S", (), {"WADEGILES": None})
        try:
            self.assertEqual(english.romanize("王小明"), "Hsiao-Ming Wang")
        finally:
            english.lazy_pinyin, english.Style = saved, saved_style

    def test_official_unit_names(self):
        from scrapers import units

        class F:
            def get(self, url):
                return ('<a href="http://chem-en.site.nthu.edu.tw/">Department of Chemistry</a>'
                        '<a href="https://student.site.nthu.edu.tw/index.php?Lang=en">Campus Life</a>'
                        '<a href="http://phys.site.nthu.edu.tw/index.php?Lang=en">Department of Physics</a>')
        names = units.english_names(F())
        self.assertEqual(names, {"chem": "Department of Chemistry", "phys": "Department of Physics"})


class TestUpdatePage(unittest.TestCase):
    """The Update data page renders, reports status, and refuses remote starts."""

    @classmethod
    def setUpClass(cls):
        import app as webapp
        cls.client = webapp.app.test_client()

    def test_page_and_status(self):
        self.assertEqual(self.client.get("/update").status_code, 200)
        st = self.client.get("/update/status").get_json()
        self.assertIn("running", st)
        self.assertIn("log", st)

    def test_remote_post_refused(self):
        r = self.client.post("/update", data={"mode": "quick"}, environ_base={"REMOTE_ADDR": "10.1.2.3"})
        self.assertEqual(r.status_code, 403)

    def test_pages_with_scraped_kinds(self):
        for url in ("/?kind=paper", "/?kind=professor", "/?page=2", "/discover?q=quantum", "/discover?q=quantum&all=paper", "/quality?kind=event", "/sources"):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_real_sources_switch(self):
        all_html = self.client.get("/discover?q=avionics&real=0").get_data(as_text=True)
        real_html = self.client.get("/discover?q=avionics&real=1").get_data(as_text=True)
        self.assertIn("(sample)", all_html)
        self.assertNotIn("(sample)", real_html)
        self.assertIn('aria-checked="true"', real_html)

    def test_chinese_only_badge_in_english(self):
        html = self.client.get("/?kind=announcement&lang=en&real=1").get_data(as_text=True)
        self.assertIn("Chinese only", html)
        self.assertIn("NTHU published it only in Chinese", html)



if __name__ == "__main__":
    unittest.main()
