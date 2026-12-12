# Product

<!-- impeccable:product-schema 1 -->

Facts marked *(inferred)* were taken from the README and the project proposal while the owner was away; the owner has not confirmed them yet.

## Platform

web

## Users

- **NTHU students** (primary), including international students who read English better than Chinese. They check what is happening at the university: announcements, events, scholarships and funding, programs, and which professors and labs work on a topic they care about. They often arrive with a deadline or a subject in mind and want to know what applies to them. *(inferred)*
- **Event and announcement organizers** (staff, departments, student groups) who submit a notice once, for example from a QR code on a poster, and want it to reach every student in both languages. *(inferred)*
- **Reviewers** of submissions, and the **seminar instructor and classmates** who evaluate the prototype as a final project. *(inferred)*

## Product Purpose

NTHU publishes information across many separate channels (unit websites, the campus bulletin board, mailing lists, screens), often only in Chinese, and the English versions sometimes leave out facts. The NTHU Info Hub brings it into one place, shows each record in both languages side by side, flags what one language version is missing, and recommends opportunities that fit a student's interests. Success: a student finds a relevant opportunity before its deadline and trusts that what they read is complete and links back to the official source.

## Positioning

- A **bilingual equivalence check** that compares the facts (dates, amounts, emails, links, eligibility) of the Chinese and English versions instead of only translating them.
- **Topic-graph discovery**: one search expands to related fields and returns professors, labs, departments, programs, funding and events, each with the reason it matched.
- Every record keeps its **original source, link and collection date**; duplicates across channels are merged.

## Operating Context

- Students use it on laptops and phones, in English or Chinese (interface switch, remembered).
- Data is collected automatically from public NTHU pages (about 130 unit websites, faculty pages) and OpenAlex papers by a polite scraper, started from the Update data page; curated records and fictional sample records sit alongside.
- It is a First Year Seminar final-project prototype: shown in class and in the written report.

## Capabilities and Constraints

- Flask + SQLite + Jinja templates, one hand-written stylesheet (`static/style.css`). No build step, no CDN scripts or web fonts: everything works offline.
- Pages: Feed, Discover, My interests, Bilingual check, Sources, Update data, Submit, Review, and a record page.
- Records that NTHU published only in Chinese are **not machine-translated**: they are labelled "Chinese only" with an English context line. Romanized professor names are labelled as automatic.
- "Real sources only" switch hides the fictional sample records.
- No login; review is open to anyone in the prototype.

## Brand Commitments

- Name: **NTHU Info Hub**. Tagline: "Every public NTHU opportunity, one place, both languages."
- Tsing Hua purple is the existing accent color.
- It is a student project, not an official NTHU service: it must not imitate NTHU's official branding or claim to be official. *(inferred)*

## Evidence on Hand

- Real data: about 3,000 posts, 830 professors, 150 labs and 1,086 papers collected from public NTHU pages (`data/scraped/`), plus 41 hand-checked records (`data/items_real.json`).
- Fictional sample records (`data/items_sample.json`) are labelled "Sample" everywhere.
- No user testimonials, usage numbers or endorsements exist; do not invent any.

## Product Principles

1. Trust comes from provenance: always show where a record came from and link to the original.
2. Both languages are first-class; gaps between them are shown, never hidden.
3. Deadlines and "does this apply to me" come first.
4. Be honest about what is automatic, estimated or sample data.
5. A student should never need to know which office posted something to find it.

## Accessibility & Inclusion

- Bilingual (English and Traditional Chinese) interface; CJK text must render well in both modes.
- Must work on phones and in light and dark system themes. *(inferred)*
