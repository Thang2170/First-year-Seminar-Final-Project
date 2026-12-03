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

Then open <http://localhost:5000>. `python db.py` rebuilds `nthu.db` from the files in `data/`. Run it again after editing the data, and to reset the demo; it deletes submissions and profiles. Sample deadlines are set relative to the day you build, so the demo never looks out of date.

Tests (standard library only). Note: the tests rebuild `nthu.db`, which clears demo submissions and profiles.

```powershell
python -m unittest discover -s tests
```

## Data: what is real and what is not

* **`data/items_real.json` (real, 41 records).** Collected on 2026-11-29 from public NTHU pages. Every record links to its source page.
  * **IBP:** all five tracks, as listed in the IBP site's own menu: 華語與專業學科, 電機資訊科技, 商業管理, 工程技術, 教育科學. Also the Fall 2027 application notice (deadline 2027-04-22) and an online information session.
  * **EECS:** the eight units of the College of EECS, EECS-GS, and the ISICP / INTENSE semiconductor master's program.
  * **Business:** the College of Technology Management and its units, IBBA, IMBA, and TSE (Taipei School of Economics and Political Science).
  * **Engineering:** the Institute of Space Engineering.
  * **Professors:** 8 real professors whose official pages list research areas that relate to avionics (PME and EE), plus 4 business and economics faculty. Only the research areas their pages state are included, with no contact details.
  * **Funding:** the international student scholarships (外籍生獎助學金), plus one real announcement published in both languages: the OGA international-conference subsidy.

  Names are copied from the pages. English text paraphrases them. Where a page existed in only one language, the other version was written for this prototype and is marked **Needs review**. English names marked "not confirmed" and the CTM unit names other than QF, Economics and Service Science are translations made for this prototype. Topic tags on real records were assigned by us, not by NTHU.
* **What the real bilingual pair showed.** The OGA subsidy notice says the same thing in both languages: the dates, eligibility and funding status all match, and the checker passes it. That is one data point. Finding more real two-language notices, and checking whether the English versions ever omit details, would be a useful survey task for the project. Neither page states the year; 2026 is inferred from the weekdays given.
* **`data/items_sample.json` (sample, 54 records).** Fictional professors ("Prof. Chen (sample)"), labs, announcements, funding and events across engineering, EECS, business, economics and education. They are labelled **Sample** in the UI. Department names are real; people and contents are not. Five records are deliberately broken to demonstrate the bilingual check:
  * the English version omits a deadline and a stipend
  * the eligibility section is missing in English
  * a contact email appears only in Chinese
  * the English text is far shorter
  * one event has no Chinese version at all

  One scholarship is deliberately posted twice, on two channels.
* **ICIP** could not be identified on NTHU's websites, so it stays a clearly labelled placeholder. Replace it once you know the official name.
* **`data/topics.json`.** The hand-built knowledge graph: 40 fields and 88 weighted links between them. Edit the weights to tune discovery.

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
templates/        Jinja pages; static/style.css
scrapers/         optional NTHUMods fetcher (not run)
tests/            unittest suite
```

Everything works offline. There are no CDN scripts or web fonts, and the graph is plain SVG drawn by the server.

## Limits (for the report)

* Search is topic-graph based, not semantic embeddings. It is explainable and predictable, but it only knows the links someone has entered.
* The equivalence check compares extracted facts, not meaning. A wrong translation that keeps all the dates and numbers will pass.
* Duplicate detection compares titles only (similarity of 90% or more, from different channels).
* No login: the interest profile is remembered with a browser cookie; review/approve is open to anyone.
