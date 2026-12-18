---
name: NTHU Info Hub
description: Every NTHU opportunity is a booth at the club fair, outlined like a hand-painted sign and laid out as a clean working tool.
colors:
  tsinghua-purple: "#6b2c7a"
  on-purple: "#ffffff"
  marigold: "#ffcf3f"
  marigold-hover: "#ffd95e"
  coral: "#ff8a66"
  teal: "#3cbfae"
  periwinkle: "#c9b6ff"
  lilac: "#dcc6ef"
  stone: "#e9e3ee"
  balloon-sky: "#aad8ff"
  balloon-mint: "#bdedcc"
  balloon-pink: "#ffc6dd"
  balloon-iris: "#cdd0ff"
  ground: "#fbf8fe"
  surface: "#ffffff"
  sunken: "#f4eff8"
  ink: "#241a2c"
  muted: "#5d5266"
  line: "#e4dbeb"
  tint: "#f1e6f6"
  ok: "#1d6b52"
  ok-soft: "#dff4ea"
  warn: "#7a4b00"
  warn-soft: "#fff1c9"
  bad: "#b3261e"
  bad-soft: "#fde4e0"
  dark-ground: "#17121c"
  dark-surface: "#221a29"
  dark-sunken: "#1c1622"
  dark-ink: "#f2ebf7"
  dark-muted: "#b9adc4"
  dark-outline: "#5f4c6e"
  dark-line: "#382c42"
  dark-link: "#dcbdf0"
  dark-tint: "#3a2945"
  dark-bar: "#3d2148"
typography:
  display:
    fontFamily: "Grandstander, Source Sans 3, Noto Sans TC, Microsoft JhengHei, sans-serif"
    fontSize: "3.1rem"
    fontWeight: 800
    lineHeight: 1.05
    letterSpacing: "-0.01em"
  headline:
    fontFamily: "Grandstander, Source Sans 3, Noto Sans TC, Microsoft JhengHei, sans-serif"
    fontSize: "1.3rem"
    fontWeight: 700
    lineHeight: 1.25
  banner:
    fontFamily: "Grandstander, Source Sans 3, Noto Sans TC, Microsoft JhengHei, sans-serif"
    fontSize: "1.02rem"
    fontWeight: 800
    lineHeight: 1.2
  record-title:
    fontFamily: "Source Sans 3, Noto Sans TC, Microsoft JhengHei, PingFang TC, sans-serif"
    fontSize: "2rem"
    fontWeight: 800
    lineHeight: 1.25
    letterSpacing: "-0.01em"
  title:
    fontFamily: "Source Sans 3, Noto Sans TC, Microsoft JhengHei, PingFang TC, sans-serif"
    fontSize: "1.08rem"
    fontWeight: 700
    lineHeight: 1.35
  body:
    fontFamily: "Source Sans 3, Noto Sans TC, Microsoft JhengHei, PingFang TC, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.55
  label:
    fontFamily: "Source Sans 3, Noto Sans TC, Microsoft JhengHei, PingFang TC, sans-serif"
    fontSize: "0.78rem"
    fontWeight: 700
    lineHeight: 1.5
  mono:
    fontFamily: "JetBrains Mono, ui-monospace, Consolas, monospace"
    fontSize: "0.8rem"
    fontWeight: 400
    lineHeight: 1.6
rounded:
  sm: "12px"
  tab: "14px"
  box: "20px"
  pill: "999px"
spacing:
  xs: "6px"
  sm: "10px"
  md: "16px"
  box: "20px"
  gutter: "22px"
  page: "28px"
components:
  button:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.pill}"
    padding: "9px 22px"
  button-primary:
    backgroundColor: "{colors.tsinghua-purple}"
    textColor: "{colors.on-purple}"
    rounded: "{rounded.pill}"
    padding: "9px 22px"
  search-button:
    backgroundColor: "{colors.marigold}"
    textColor: "{colors.ink}"
    rounded: "{rounded.pill}"
    height: "44px"
    padding: "0 22px"
  search-button-hover:
    backgroundColor: "{colors.marigold-hover}"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    height: "46px"
    padding: "0 14px"
  card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.box}"
  booth-banner:
    textColor: "{colors.ink}"
    typography: "{typography.banner}"
    padding: "8px 14px 8px 16px"
  chip:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.pill}"
    padding: "2px 12px"
  chip-hover:
    backgroundColor: "{colors.tint}"
  pick-selected:
    backgroundColor: "{colors.marigold}"
    textColor: "{colors.ink}"
    rounded: "{rounded.pill}"
    padding: "5px 14px"
  badge:
    backgroundColor: "{colors.sunken}"
    textColor: "{colors.muted}"
    typography: "{typography.label}"
    rounded: "{rounded.pill}"
    padding: "1px 10px"
  app-bar:
    backgroundColor: "{colors.tsinghua-purple}"
    textColor: "{colors.on-purple}"
  tab-active:
    backgroundColor: "{colors.ground}"
    textColor: "{colors.tsinghua-purple}"
    rounded: "{rounded.tab}"
    padding: "9px 16px 11px"
---

# Design System: NTHU Info Hub

## Overview

**Creative North Star: "The Club Fair"**

Every record is a booth at the NTHU club fair. Boxes are outlined in a 2px ink line like a hand-painted sign, cornered at 20px, and lifted by a soft purple-tinted drop shadow; each booth card flies a colored cloth banner naming its kind. Under the friendliness the page stays a working tool: a three-column grid at desktop, one column on phones, one box anatomy everywhere, and controls that are ordinary web controls drawn as outlined pills.

Tsing Hua purple owns the sticky app bar and primary actions. Four tablecloth colors (marigold, coral, teal, periwinkle, plus lilac for people and labs) mark record families so a student scans by color before reading. A hand-lettered display face (Grandstander) appears only on page titles, the brand, section headings and booth banners; everything read at length is Source Sans 3, with Chinese falling through to the system CJK face. Light is the default; a Light / Dark / System switch swaps the whole token set.

Motion has one voice: a small springy overshoot on presses, switches, chips and the brand mark, an exponential ease-out on everything else, one staggered "booths settle onto the table" load moment, and the Discover balloon map. All of it stops under reduced motion.

**Key Characteristics:**
- 2px ink outline, 20px radius, soft drop shadow on every box (panel, card, stat, filter strip, jump bar, language column).
- Cloth banner across the top of each card, colored by record family, in the display face with a stroke icon.
- Outlined pill controls; marigold is the "go" color on the search pill and the selected state.
- Hand-lettered purple page titles at about 50px over a muted lede.
- Balloon topic map as the signature component on Discover.

## Colors

A violet-ink world on a faintly lilac ground, with a fairground set of tablecloth colors that each carry one meaning.

### Primary
- **Tsing Hua Purple** (`tsinghua-purple`): the app bar, primary buttons, the jump button, links and page titles in light mode, the progress bar fill, the focus ring, and the searched (seed) balloon. Dark mode moves the bar to `dark-bar` and links/focus to `dark-link`; the primary button stays purple and takes a `dark-link` outline.

### Secondary
- **Marigold** (`marigold`): the "go" and "chosen" color. Search submit button, brand mark, selected interest picks, the real-sources switch when on, text selection, link-hover underline, and the announcement banner.

### Tertiary (tablecloth colors, one per record family)
- **Marigold** (`marigold`): announcements.
- **Teal** (`teal`): events.
- **Coral** (`coral`): funding.
- **Periwinkle** (`periwinkle`): programs and courses.
- **Lilac** (`lilac`): professors and labs; also the default balloon fill.
- **Stone** (`stone`): fallback cloth for any kind without its own (departments, unknown kinds).
- **Balloon tints** (`balloon-sky`, `balloon-mint`, `balloon-pink`, `balloon-iris`): topic balloons on the Discover map, cycled in order.

### Neutral
- **Ink** (`ink`): text and the 2px outline in light mode. Text on any cloth, marigold or balloon stays this ink in both themes, since those fills do not change with the theme.
- **Ground** (`ground`) / **Surface** (`surface`) / **Sunken** (`sunken`): page, boxes, and recessed wells (badges, deadlines, log, table hover).
- **Muted** (`muted`): ledes, summaries, card feet, labels.
- **Line** (`line`): field borders, unselected chips, and every dashed divider.
- **Tint** (`tint`): purple wash for the "why" reason box, notices and chip hover.
- **Status pairs** (`ok`/`ok-soft`, `warn`/`warn-soft`, `bad`/`bad-soft`): real-source and official-translation badges, Chinese-only and machine-translation badges, missing translations, urgent deadlines and errors. Always a colored text on its soft fill, never a saturated block.
- **Dark set** (`dark-*`): the full replacement under `[data-theme="dark"]`; the outline softens to `dark-outline` so ink lines do not glare.

### Named Rules
**The One Cloth Per Family Rule.** A tablecloth color means a record family and nothing else. The card banner and the record page's booth pill share it; nothing else may borrow it.

**The Balloons Are Not Booths Rule.** Topic balloons use their own four tints, never the record-family cloth colors, so a balloon is never misread as a kind.

**The Constant Ink Rule.** Text on cloth, marigold and balloon fills is fixed `ink` (#241a2c), whatever the theme.

## Typography

**Display Font:** Grandstander (falls back to Source Sans 3, then the system CJK face)
**Body Font:** Source Sans 3 (with Noto Sans TC, Microsoft JhengHei, PingFang TC)
**Mono Font:** JetBrains Mono, for the update log only

**Character:** A bouncy, hand-lettered sign face for naming things, over a calm humanist sans for reading. The display face never sets body text, controls or record titles.

### Hierarchy
- **Display** (800, 3.1rem, 1.05, purple): page titles. 2.3rem under 860px.
- **Headline** (700, 1.3rem, 1.25, display face): panel and section headings, group headings at 800, legends at 1.05rem, the jump bar's "Show" label.
- **Banner** (800, 1.02rem, 1.2, display face): booth banners and booth pills.
- **Record title** (800, 2rem, 1.25, body face, max 60ch): the record page heading, so long bilingual titles stay readable. 1.5rem under 860px.
- **Title** (700, 1.08rem, 1.35, `text-wrap: pretty`): card titles.
- **Body** (400, 16px, 1.55): reading text; ledes at 1.1rem in muted, capped at 68ch; language columns at 70ch.
- **Label** (700, 0.78-0.92rem): badges, chips, deadlines, field labels. Sentence case, no tracking.
- **Numbers**: tabular figures on counts, deadlines, stats, tables and the pager.

### Named Rules
**The Signs Only Rule.** Grandstander is for names on signs: page titles, brand, headings, banners, the jump label and big stat numbers. Anything a student reads in a sentence is Source Sans 3.

## Layout

A centered column (`max-width: 1240px`, 28px side padding, 16px under 860px) under a sticky purple app bar. Booth cards sit in an auto-fill grid with a 330px minimum and a 22px gutter, giving three columns at desktop and one under 860px. Cards in a row stretch to equal height and their feet align at the bottom. Detail pages use a main column plus a 330px facts rail; the record page shows English and Chinese side by side in two equal language columns. All two-column layouts collapse to one under 860px, where the app bar also stops being sticky and the search pill wraps to its own full-width row.

Spacing runs on a small set: 6px inside chip and badge clusters, 10-16px between controls, 20px box padding, 22px between boxes, 26-36px between page sections, 40px above main content. Discover pins a "Show" jump bar under the app bar (top 118px desktop, 8px mobile) and offsets anchor targets so they clear both.

## Elevation & Depth

Depth is a soft, purple-tinted drop shadow under an ink outline. The outline does the structural work; the shadow only lifts boxes off the ground. Hover raises a box 2-3px and deepens the shadow; press pushes it 1px down and drops the shadow. Dark mode keeps the same geometry with black shadows.

### Shadow Vocabulary
- **Resting** (`box-shadow: 0 6px 16px -8px rgb(60 20 80 / .32)`): every box, buttons, the pager, the big search pill.
- **Raised** (`box-shadow: 0 12px 24px -10px rgb(60 20 80 / .38)`): hovered cards and buttons, highlighted panels.

### Named Rules
**The Soft Lift Rule.** Shadows are soft and offset only downward with negative spread. The world uses no hard offset shadows.

## Shapes

Generous rounding and visible outlines. Boxes are 20px; fields, notices, the reason box and the log are 12px; app-bar tabs are folder tabs (14px top corners only, square bottom, the active tab filled with the ground color so it joins the page). Every control is a full pill: buttons, search, chips, picks, badges, deadlines, switches, the jump bar and the pager. Outlines are 2px everywhere; dividers inside a box or between sections are 2px dashed `line`. Small deliberate tilts give the hand-made feel: the brand mark sits at -6deg, a selected pick at -2deg, a hovered chip at -1.5deg.

## Components

### Buttons
- **Shape:** pill (999px), 2px outline, 9px 22px padding, weight 700.
- **Default:** surface fill, ink text, resting shadow.
- **Primary:** Tsing Hua purple fill, white text, ink outline.
- **Hover / Active:** lift 2px with the raised shadow on a spring; press scales to 0.97 and drops the shadow in 80ms. Disabled is 50% opacity, flat.
- **On the app bar:** the language and theme buttons are transparent pills with a 70% white outline and a faint white wash on hover.

### Search pill
- Two-part pill: white input with an ink outline and a marigold submit button. The bar version is 44px tall; the big Discover version is 56px with the resting shadow. Focus draws an inset ring (marigold on the bar, purple on the big one).

### Chips and picks
- **Chip:** topic links in a 2px `line` outline on surface; hover outlines in ink, washes with tint, and hops up with a slight tilt.
- **Pick:** interest checkboxes drawn as pills; checked turns marigold with an ink outline and tilts -2deg. Focus shows on the pill.

### Cards (booths)
- **Corner Style:** 20px, overflow clipped so the banner follows the corner.
- **Banner:** cloth-colored strip with a 2px bottom outline, display-face kind name with its stroke icon at left, white outlined source badges at right.
- **Body:** 14px 18px 18px padding, 9px gaps: deadline and equivalence badges, title, optional Chinese-context or fallback note, 3-line clamped summary, optional "why" reason box, foot (department, source, duplicates) pushed to the bottom, then up to five topic chips.
- **States:** hover lifts 3px with the raised shadow; closed records fade to 62%. Cards settle in on load with a 50ms stagger.

### Badges and deadlines
- Small pills, weight 700. Real sources and official translations in ok colors; Chinese-only and machine translations in warn colors; missing translations in bad colors; sample data dashed. Deadlines are sunken pills with tabular figures, turning bad-soft when urgent and struck through when closed.

### Inputs / Fields
- **Style:** 46px tall, 2px `line` outline, 12px radius, surface fill; hover outlines in ink.
- **Focus:** purple border plus a 4px purple halo at 22% (dark mode uses the lighter focus color).
- Labels are bold 0.9rem above the field; fieldsets have a dashed top rule and a display-face legend.

### Navigation
- Sticky purple app bar: tilted marigold brand mark plus display-face name, search pill, real-sources switch (marigold knob track when on), theme switch cycling Light / Dark / System with a popping icon, and the language pill. Below, folder tabs in white at 86%; the active tab is filled with the ground color and purple text. Tabs scroll horizontally without a scrollbar.

### Booth pill
- The record page's kind marker: the card banner condensed into an outlined pill in the same cloth color and display face.

### Balloon topic map (signature)
- An SVG of related fields as balloons on strings. One value, the result count, sets balloon radius on a fixed four-step ramp (14 / 17 / 21 / 25, with the searched field always 32 and purple) and string weight (1.2 / 1.8 / 2.4 / 3). Balloons carry a knot, a white shine and the count; labels sit below, wrapped at 16 characters, haloed in the surface color.
- Balloons bob gently. Hover or focus inflates a balloon, dims unrelated balloons to 45% and strings to 12%, lights its own strings in the link color, and pushes neighbours aside on underdamped springs; they slide, never vanish. Mouse and pen can drag and release a balloon. On coarse pointers a swipe scrolls the map and a tap opens the field. The map is a `role="group"` with a label; under reduced motion balloons jump straight to their targets.
- Above it, the pinned "Show" jump bar: a pill box with a display-face label, a pill select for the record type, and a purple "Jump to results" pill.

## Do's and Don'ts

### Do:
- **Do** give every new box the full anatomy: 2px outline, 20px radius, resting shadow, 20px padding.
- **Do** mark a record's kind with its cloth color in a banner or booth pill, with its stroke icon and the display face.
- **Do** keep text on cloth, marigold and balloon fills in constant ink (#241a2c) in both themes.
- **Do** draw controls as outlined pills and use marigold for "go" and "chosen".
- **Do** use the spring curve (`cubic-bezier(.3, 1.3, .6, 1)`) only for presses, switches, chips, picks and the brand mark; everything else eases out.
- **Do** honor reduced motion everywhere, including the balloon physics.
- **Do** use tabular figures for counts, dates and stats.

### Don't:
- **Don't** set body text, controls or record titles in Grandstander.
- **Don't** reuse a cloth color for anything other than its record family, and don't tint balloons with cloth colors.
- **Don't** use hard offset shadows; the lift is soft.
- **Don't** let a balloon's size and its string weight disagree; both come from the result count.
- **Don't** hide neighbouring balloons on focus; dim and slide them.
- **Don't** return to the grey SaaS card grid or elevated, borderless Material cards this world replaced.
