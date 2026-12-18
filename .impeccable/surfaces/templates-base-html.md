---
version: 1
slug: "templates-base-html"
primary_target: "templates/base.html"
related_targets: ["templates/discover.html","templates/feed.html","static/style.css","static/app.js"]
---

Scope: whole NTHU Info Hub web app (Feed, Discover, record page, My interests, Bilingual check, Sources, Update data, Submit, Review). Visitor mode: Operate.

Audience and job: NTHU students (many international) find announcements, events, funding, programs, professors and labs before deadlines, in both languages; organizers submit; reviewers approve. Proof: records link to official NTHU pages; Chinese-only and translation gaps are labeled honestly.

Constraints: keep Tsing Hua purple as the main color; light theme is the default, with a Light / Dark / System switch; motion must respect reduced motion; standard web controls; Chinese text falls back to the system CJK face. Hosting target: Render.

## Direction contract

THESIS: Every opportunity is a booth at the NTHU club fair: friendly, colorful, outlined like a hand-painted sign, yet laid out as a clean working tool. It refuses the grey SaaS card grid and the elevated-Material portal the site had before.

OWN-WORLD: Ground #fbf8fe (light) / #17121c (dark); ink #241a2c; Tsing Hua purple #6b2c7a app bar and primary; tablecloth colors marigold #ffcf3f, coral #ff7a59, teal #22a699 assigned to record kinds. 2px ink outlines on every box, 20px radius, soft drop shadow; cloth banner strip across the top of each card naming its kind; pill controls with ink outline; hand-lettered display (Grandstander) for page titles, brand and banners only; Source Sans 3 for reading.

STORY: A student scans booths by color and banner, sees deadlines and "real source" at a glance, opens one, and trusts it because it links back to NTHU. On Discover they follow balloons to related fields and jump straight to the type they want.

FIRST VIEWPORT: Purple app bar (brand mark tilted like a sign, search pill with marigold button, real-sources switch, theme switch, language) with folder-style tabs; page title in hand-lettered purple at ~52px; lede; outlined filter strip; a three-column grid of booth cards. On Discover: a pinned "Show" type drop-down under the search, then the balloon topic map, then booth groups.

FORM: Club Fair, position 7 of 7 on the grounded list. seed:ec22515a9bccd18b. Signature moves: the balloon topic map (hover inflates a balloon and bumps neighbours aside on springs; drag and release) and booth banners per kind. Raises: fixed four-step balloon size ramp; one box anatomy and spacing scale; pinned jump control lights the chosen type; neighbours slide, never vanish; nothing labeled twice; one relevance value drives balloon size and string weight.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
