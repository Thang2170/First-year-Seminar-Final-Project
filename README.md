# NTHU Info Hub: prototype

Prototype for the First Year Seminar project **"Breaking Information Barriers at NTHU: A Centralized, Bilingual and Personalized University Information System"**.

It demonstrates the three components of the proposal:

| Proposal component | Where to see it in the prototype |
|---|---|
| 3.1 Centralized repository | **Feed**: one list built from many channels (bulletin boards, mailing lists, department sites, screens…). Each record keeps its source, original page link and collection date. Duplicates posted on several channels are merged ("Also posted on…"). |
| 3.2 Bilingual equivalence | **Bilingual check**: compares the dates, money amounts, contact emails, links and fields of the Chinese and English versions. It flags whatever one language is missing, which is more than a translation check. Each record page shows both versions side by side. |
| 3.3 Personalized discovery | **Discover**: type `avionics` (or `航空電子`, `EECS`, `Business`, `Engineering Technology`, `Education`, `Chinese`, `IBP`). A knowledge graph expands the search to related fields and lists professors, labs, departments, programs, funding and events, with the reason each one matched. **My interests** stores a profile and recommends upcoming opportunities. |
| Stage 1 (collection) via organizers | **Submit**: an organizer form (for example linked from a QR code on a poster) → **Review** queue with the bilingual check, before anything is published. OCR is out of scope. |

The whole interface switches between English and 中文 (button at the top right).

**Real sources only** (switch at the top right) hides the 54 fictional sample records and the ICIP placeholder on every page: feed, discover, recommendations and the bilingual check. It is off by default so the bilingual-check demo records stay visible. The choice is remembered in a cookie.

### Records that exist only in Chinese

Most NTHU unit sites post only in Chinese; that gap is the information barrier the project is about. The prototype does **not** machine-translate those posts. In the English interface they show the Chinese title with a **Chinese only** badge, plus one English sentence saying what it is, who posted it and when, and the deadline or event date (for example "An event from Department of Physics, posted 2026-11-30, taking place 2026-12-08"). The Chinese text is marked as Chinese, so a browser's translate button handles it properly.

Names are handled separately:

* **Departments and units** use NTHU's official English names from its English "Departments by Colleges" page. About 30 units are missing from that page; their English names were translated for this prototype (`EN_TRANSLATED` in `scrapers/units.py`).
* **Professors** use the English name from the department's English faculty page when there is one. The collector finds those pages from the English home page and pairs each person by the card's link id, by a Chinese name printed on the English card, or by a surname whose spelling matches only one person; a pairing whose English surname cannot be a spelling of the Chinese one is rejected. Professors without an official English name get an automatic romanization, labelled **Name romanized automatically**. Full romanization (for example "Hsiao-Ming Wang") needs the optional `pypinyin` package; without it the surname alone is romanized ("Associate Professor Wu (吳貞慧)").
* **Labs** without an English name are shown as "Lab of Prof. …".

## Run it

Needs Python 3.10+.

```powershell
pip install -r requirements.txt
```
```powershell
python db.py
```
```powershell
python app.py
```

Then open <http://localhost:5000>. `python db.py` rebuilds `nthu.db` from the files in `data/` and `data/scraped/`. Run it again after editing the data. Organizer submissions and interest profiles are kept across rebuilds; delete `nthu.db` to reset the demo completely. Sample deadlines are set relative to the day you build, so the demo never looks out of date.

Tests (standard library and Flask only, no network). Note: the tests rebuild `nthu.db`; submissions and profiles are kept. Do not run them while an update is running, because both rebuild the database.

```powershell
python -m unittest discover -s tests
```

## Collecting live NTHU data (Update data button)

The **Update data** page (top menu) collects fresh data from public NTHU web pages and rebuilds the database when it finishes. It shows progress, a log, the counts per type and a per-unit table. Updates can only be started from the computer that runs the app (requests from other machines are refused).

What it collects:

| Section | Source | What becomes a record |
|---|---|---|
| Announcements, events, funding | About 130 unit websites (offices, colleges, departments, institutes, programs) read from the official unit directory (www.nthu.edu.tw/units/education) plus the main offices and the campus bulletin board (`scrapers/units.py`) | Each post: title, date, the page text, both language versions where the site has an English page, deadline or event date found in the text, topic tags |
| Professors and labs | The faculty pages (專任師資) of each department | Name in Chinese and English, title, research areas, education, lab name and link. No emails or phone numbers are stored |
| Research papers | [OpenAlex](https://openalex.org), an open catalogue of research papers, filtered to NTHU | Recent and most-cited NTHU papers from the last 3 years, linked to the NTHU professors who wrote them |

Two depths: **Quick** (newest list pages and a few full posts per site, about 5–10 minutes) and **Full** (a year of posts, English pages and professor profile pages, about 30–60 minutes or more).

The same collector runs from the command line:

```powershell
python -m scrapers.pipeline --mode quick
```
```powershell
python -m scrapers.pipeline --mode full --only people --units phys,dcs
```

A run limited with `--units` adds to the saved data: the records of all other units are kept.

The committed snapshot comes from a Full run on 2026-12-04 (about 35 minutes, 4,200 requests; the events section was then re-read from the page cache with improved date and deadline rules, so `last_run.json` describes that shorter run): 129 unit websites, 3,130 announcements, events and funding calls from the past year, 830 professors, 150 labs, and 1,086 NTHU papers (223 linked to an NTHU professor's page). 39 requests failed: a few unit sites no longer exist (for example rnd, iacollab, icei) and a few pages refused access.

Results are written to `data/scraped/` (`events.json`, `people.json`, `papers.json`, `units.json`, `last_run.json`), so the collected data can be committed and the app works without running the scraper again.

**Being polite to NTHU servers.** The collector follows each site's `robots.txt`, waits at least one second between requests to the same site, identifies itself with a plain User-Agent, and caches pages in `data/cache/` (not committed) so a second run mostly reads from disk.

**How it reads the pages.** Most NTHU sites run on the same CMS (`*.site.nthu.edu.tw`), so one parser handles list pages, post pages, tab panels and faculty cards (`scrapers/rpage.py`, `scrapers/faculty.py`). Other sites use a generic "link with a date next to it" reader. Some lists show no dates; because post numbers grow over time, their dates are estimated from the numbers of dated bulletin posts and shown as estimated.

**OpenAlex limits.** Without a key OpenAlex shares a small daily budget per network. To use your own free key, set it before starting the app:

```powershell
$env:OPENALEX_API_KEY = "your-key"
```

**Known gaps.** Some faculty pages (for example Psychology and Electrical Engineering) load their lists with a script the collector cannot read, so they have no professors; a few departments have no recognisable faculty link. Unit sites that are offline are listed in the per-unit table with their error. Scraped records are not hand-checked: their topic tags, kinds (event, funding…) and deadlines are guesses from keywords and dates in the text.

`pypinyin` (in `requirements.txt`) is optional. It romanizes professor names that have no official English version; run `python db.py` after installing it, no new collection is needed.

`truststore` (in `requirements.txt`) is optional. It lets Python use the Windows certificate store, which some NTHU sites need for HTTPS to work.

## Data: what is real and what is not

* **`data/items_real.json` (real, 41 records).** Collected on 2026-11-29 from public NTHU pages. Every record links to its source page.
  * **IBP:** all five tracks, as listed in the IBP site's own menu: 華語與專業學科, 電機資訊科技, 商業管理, 工程技術, 教育科學. Also the Fall 2027 application notice (deadline 2027-04-22) and an online information session.
  * **EECS:** the eight units of the College of EECS, EECS-GS, and the ISICP / INTENSE semiconductor master's program.
  * **Business:** the College of Technology Management and its units, IBBA, IMBA, and TSE (Taipei School of Economics and Political Science).
  * **Engineering:** the Institute of Space Engineering.
  * **Professors:** 8 real professors whose official pages list research areas that relate to avionics (PME and EE), plus 4 business and economics faculty. Only the research areas their pages state are included, with no contact details.
  * **Funding:** the international student scholarships (外籍生獎助學金), plus one real announcement published in both languages: the OGA international-conference subsidy.

  Names are copied from the pages. English text paraphrases them. Where a page existed in only one language, the other version was written for this prototype and is marked **Needs review**. The 8 hand-picked professors have no confirmed English given names, so their English titles show the romanized surname with the Chinese name, for example "Professor Chen (陳博現)". The CTM unit names other than QF, Economics and Service Science are translations made for this prototype. Topic tags on real records were assigned by us, not by NTHU.
* **What the real bilingual pair showed.** The OGA subsidy notice says the same thing in both languages: the dates, eligibility and funding status all match, and the checker passes it. That is one data point. Finding more real two-language notices, and checking whether the English versions ever omit details, would be a useful survey task for the project. Neither page states the year; 2026 is inferred from the weekdays given.
* **`data/items_sample.json` (sample, 54 records).** Fictional professors ("Prof. Chen (sample)"), labs, announcements, funding and events across engineering, EECS, business, economics and education. They are labelled **Sample** in the UI. Department names are real; people and contents are not. Five records are deliberately broken to demonstrate the bilingual check:
  * the English version omits a deadline and a stipend
  * the eligibility section is missing in English
  * a contact email appears only in Chinese
  * the English text is far shorter
  * one event has no Chinese version at all

  One scholarship is deliberately posted twice, on two channels.
* **ICIP** could not be identified on NTHU's websites, so it stays a clearly labelled placeholder. Replace it once you know the official name.
* **`data/topics.json`.** The hand-built knowledge graph: 63 fields and 148 weighted links between them (the 23 newer fields, such as physics, chemistry, law and psychology, were added so collected records from every college can be tagged). Edit the weights to tune discovery.

### NTHUMods course data

`scrapers/nthumods_courses.py` can add real courses from the community-run NTHUMods API, but **it was not run**. NTHUMods' `robots.txt` allows general clients but blocks AI crawlers and sets `ai-train=no`, so no data was fetched while building the prototype. If you decide to use it, check their terms first (or email the NTHUMods team), then:

```powershell
python scrapers/nthumods_courses.py
```
```powershell
python db.py
```

The field names come from the NTHUMods docs and were not tested against a live response. The script prints the keys it receives, so you can adjust it if needed.

NTHU's own course system (`www.ccxp.nthu.edu.tw`) refused automated requests (HTTP 403), so no official open-data course file could be confirmed. You could also search <https://data.gov.tw/> for 清華大學 課程 yourself.

## Files

```
app.py            Flask web interface (all pages, EN/ZH text)
db.py             builds nthu.db: load → fill dates → detect duplicates → store
discovery.py      topic graph, search expansion, ranking, recommendations
bilingual.py      fact extraction (dates incl. ROC years, NT$ / 萬元 amounts, emails, links) and equivalence check
data/             sources.json, topics.json, items_real.json, items_sample.json
templates/        Jinja pages
static/           style.css ("Club Fair" look, light/dark themes), app.js (theme switch,
                  interactive topic map), fonts/ (self-hosted Grandstander, Source Sans 3, JetBrains Mono)
render.yaml       Render deployment (see "Put it online")
scrapers/         live collector: pipeline.py (runs everything), fetch.py (polite cached fetcher),
                  rpage.py / extract.py (NTHU CMS pages, dates, kinds), faculty.py (professors, labs),
                  events.py (posts), openalex.py (papers), tagging.py (topic tags), units.py (unit list);
                  nthumods_courses.py (optional, not run)
data/scraped/     output of the last collection run (committed snapshot)
data/cache/       page cache of the collector (not committed)
tests/            unittest suite
```

Everything works offline. There are no CDN scripts; the fonts are self-hosted in `static/fonts/`. The topic map is SVG drawn by the server; `static/app.js` adds hover, push-aside and drag, and the page still works without JavaScript.

## Put it online (Render)

`render.yaml` describes a free Render web service: it installs the requirements, builds `nthu.db` with `python db.py`, and starts the app with gunicorn (one worker, so the Update data lock and its background thread share one process).

1. Push the branch to GitHub.
2. On <https://render.com>, choose New > Blueprint, connect the repository, and pick the branch. Render reads `render.yaml`.
3. Open the `onrender.com` address Render gives you.

Limits of the free plan: the service sleeps after 15 minutes without visitors (the first visit after that takes about a minute), and its disk is reset on every restart or deploy. Update data runs, but its results, organizer submissions and saved interests disappear at the next restart; the site falls back to the committed snapshot in `data/scraped/`. Keeping them needs a paid instance with a persistent disk mounted where `nthu.db` lives.

## Limits (for the report)

* Search is topic-graph based, not semantic embeddings. It is explainable and predictable, but it only knows the links someone has entered.
* The equivalence check compares extracted facts, not meaning. A wrong translation that keeps all the dates and numbers will pass.
* Duplicate detection compares titles only (similarity of 90% or more, from different channels; collected posts are matched by exact title after removing prefixes such as 【轉知】).
* Collected data is only as good as the unit websites: posts without dates get estimated dates, and kinds, deadlines and topic tags of collected records are keyword guesses.
* No login: the interest profile is remembered with a browser cookie; review/approve is open to anyone.
