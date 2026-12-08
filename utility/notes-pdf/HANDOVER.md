# Agent handover: Swiss IKB notes PDF pipeline

This folder turns a module's Markdown notes into a branded A4 PDF in the Swiss Internationalism / International Klein Blue (IKB) style, and places every figure so that pages carry as little empty space as possible. It is built for any semester's notes.

Read this file in full before changing anything. Section 9 is the step-by-step recipe for a new semester.

---

## 1. Where things live

| What | Path | In git? |
|---|---|---|
| Pipeline (this folder) | `utility/notes-pdf/` | yes |
| Markdown sources | `DATASTORE/<SEMDIR>/<SUBJ>/<CODE>-M<n>-<Title-Words>.md`, e.g. `DATASTORE/Y4S7-BTECH-CSE+IT-2023-27/CSE704-DA/CSE704-M1-Introduction-to-Big-Data.md` | **no** (`DATASTORE/*` is gitignored; back it up yourself) |
| Writing prompts per subject (module outlines + image URLs) | `DATASTORE/temp/<CODE>-PROMPT.md` | no |
| Print HTML (what the PDF is printed from) | `DATASTORE/<SEMDIR>/PRINT/<SUBJ>/<module>.html` | no |
| Final PDFs | `DATASTORE/<SEMDIR>/PDF/OPTIMISED/<module>.pdf` | no |
| Older plain GFM PDFs (pre-Swiss) | `DATASTORE/<SEMDIR>/PDF/GFM/` | no |
| Drive links of uploaded PDFs | `DATASTORE/<SEMDIR>/<SEMCODE>-NOTES.csv` (columns `Folder Path,Name,Original Link,Downloadable Link`) | no |
| Web versions of the same notes | `visual-labs/sem-N/<code>/mN-<slug>.html` (see `utility/README.md`) | yes |

Branding assets come from `/Users/mantavyam/Development/branding/vaultscapes/assets/`. The three SVGs the cover and header use are copied into `assets/`, so the pipeline is self-contained.

## 2. Setup

Requirements, on macOS:

- **Node ≥ 20.** Then `cd utility/notes-pdf && npm install`. This installs `markdown-it`, `katex`, `cheerio`, `puppeteer`, `@mermaid-js/mermaid-cli`, `image-size`.
- **Firefox** at `/Applications/Firefox.app`. All printing is Firefox; see section 4.
- **Poppler**: `brew install poppler`, for `pdftotext -bbox`, `pdftoppm` and `pdfinfo`.
- **A Chrome for mermaid-cli.** If `~/.cache/puppeteer` has no `chrome-headless-shell`, run `npx puppeteer browsers install chrome-headless-shell`.
- **Python 3** with Pillow, only for review contact sheets.

Environment variables:

| Var | Default | Meaning |
|---|---|---|
| `VS_SEM` | `7` | semester number on the cover and in the Vault link (`…/vaultscapes/sem-N`) |
| `VS_YEAR` | `4` | year on the cover (`B.Tech Y4 · Semester 7`) |
| `VS_ASSETS` | `./assets` | branding SVG folder |
| `NOTES_DIR` | `../../DATASTORE/Y4S7-BTECH-CSE+IT-2023-27` | semester DATASTORE folder used by the `*.sh` helpers |
| `SUBJECTS` | `IT702-CC CSE704-DA CSE702-AI` | subject subfolders `runall.sh` iterates |

## 3. Markdown contract (what `build.js` expects)

```markdown
# CSE704 — Data Analytics                    ← line 1: "# CODE — Subject name" (em dash or hyphen)

## Module 1: Introduction to Big Data         ← within the first 4 lines

## Outline                                    ← becomes the Contents page (nested bullets only, no numbers)

- Big Data Foundations
  - Evolution of Big Data
- Quick Revision                              ← items named Quick Revision / Sources / References are dropped

---

## 1. Big Data Foundations                    ← "## N. Title" = numbered section (gets its own opener)

### 1.1 Evolution of Big Data                 ← "### N.M Title" = numbered topic (listed in the section opener)

![Evolution of Big Data](https://…png)        ← image alone on its line, ideally right under its topic heading
*Figure: optional caption overriding the alt text*

#### What Is Big Data                         ← h4 / h5 for lower levels

> **PYQ:** Endsem DEC 2023, A-Q1              ← blockquote starting "**PYQ:**" becomes a PYQ block
> - Define big data analytics. …

> Plain blockquote                            ← any other blockquote becomes a grey note box

**Diagram: MapReduce flow**                   ← optional caption line right before a mermaid fence
```mermaid
flowchart LR …
```

```                                           ← fence without a language = ASCII figure (font auto-fits the widest line)
Client → NameNode → DataNodes
```

```bash                                       ← fence with a language = code figure with a language label
hdfs dfs -ls /data
```

Inline $x^2$ and display $$\sum x$$ math     ← KaTeX, rendered at build time

## Sources                                    ← dropped from the PDF (as are "Quick Revision" and "References" sections)
```

Rules that bite:

- **Close every code fence.** An unclosed fence prints the rest of the section as raw code.
- **Keep display math on its own paragraph.** `<p>$$…$$</p>` becomes a `.math-block`.
- **Keep the Outline short.** Use the numbered headings only, numbers stripped, nested.
- **Watch for numbered `###` headings inside a section** (e.g. `### 1. Keyword`). They are treated as topics. Avoid them, or rename them to `####`.

### Content rules (from the user, apply when writing notes)

- **Depth: "Balanced".** One sub-concept ≈ the length of https://www.miquido.com/ai-glossary/ai-abstraction/. https://www.upgrad.com/blog/production-system-in-artificial-intelligence/ is too deep.
- **Research first.** Study renowned sites (upGrad, Scaler, GeeksforGeeks …), then write. Copying core sections is allowed for exam prep.
- **Three-phase writing:**
  1. Skeleton with `<!-- PLACEHOLDER_X_Y -->` per leaf section.
  2. Fill one section per edit.
  3. Validate that `grep -c PLACEHOLDER` = 0, then report the line count and file size.
- **Images:** keep the user-supplied images at their topics, with URLs unchanged. Use LaTeX for math.
- **No meta lines anywhere.** No "faculty deck", "(verified)", flags, or assumption notes. The notes are shared with classmates, so put doubts in the chat reply instead. The Sources section is a plain reference list.

## 4. How the PDF is made (architecture)

```
module.md ──build.js──▶ print HTML (inline swiss-print.css, KaTeX, mermaid SVG, markers)
              ▲                │
              │ moves.json     ▼ Firefox print (puppeteer, browser:'firefox')
              │            module.pdf ──pdftotext -bbox──▶ marker positions per page
              └──────── optimize.js (search loop) ◀───────────┘
```

### Why Firefox

Firefox repeats `position:fixed` elements on every printed page. That is how the brand header (logo plus Vault / App / Website links, top right) and the watermark (the wordmark at 4.5 % opacity, centred) appear on every page with no JavaScript pagination. The page content is offset by `.flow{padding-top:10mm; box-decoration-break:clone}`, so the header never overlaps text.

Firefox ignores `break-after:avoid`. The workaround is in `swiss-print.css`: headings reserve room with `padding-bottom` plus a negative `margin-bottom` (h3 12/−9 mm, h4 10/−8 mm, h5 9/−7.4 mm). A heading therefore cannot sit alone at the foot of a page.

### Page geometry

The page is A4 with `@page{margin:4mm 9mm 9mm 9mm}`, and the cover page has margin 0. In the optimizer the usable box is `TOP = 14mm` and `BOTTOM = 297 − 9 mm`, both in pt.

### Document structure `build.js` emits

1. **IKB cover.**
   - Full bleed, with a static ASCII "breathing field" from `ascii.js` (density palette `' .·:-=+*#%@'`, drawn on canvas).
   - Wordmark, code, subject, module number and title.
   - KPIs: Sections / PYQ links / Figures.
   - The Vaultscapes pitch, the "Get it on Android" / "Watch Demo" CTAs, and Vault / App / Website links.
2. **Contents.** Built from `## Outline`.
3. **One `<section class="sec">` per numbered `##`.**
   - The opener (`.open-keep`) holds the big section number, the title, and the list of `N.M` topics in a grey card.
   - The first short paragraph after the heading is kept with the opener.
4. **Inside each section:**
   - `figure.img` for images, `figure.mermaid` for diagrams, `figure.ascii`, `figure.code`, `.tbl` for tables, and `blockquote.pyq` / `blockquote.note`.

Links used everywhere:

- Vault `https://mantavyam.gitbook.io/vaultscapes/sem-N`
- App `https://play.google.com/store/apps/details?id=com.mantavyam.vaultscapes`
- Website `https://vaultscapes.in/`
- Demo `https://youtu.be/OgTFFl5Nnuo?si=uig056UwmFmHs_0p`

### Figure units (images stay with their explanation)

- **`.fig-unit`.** Each image is wrapped in one. If the paragraph right before or after refers to it, that paragraph joins the unit so the two move together. "Refers to" means it matches `image|figure|diagram|shown|illustrat…|above|below…` and is under 900 characters.
- **`.keep`.** A heading immediately followed by a figure is wrapped in one, so they can't be split.
- **`.fig-row`.** Adjacent narrow images in the same topic share one centred row, side by side. "Narrow" means the natural width at 92 mm height is ≤ 55 % of the 192 mm column. This needs natural pixel sizes from `dims.json`; run `node dims.js <all .md files>` after adding images (it fetches and caches them).
- **Renumbering.** Figures are numbered `FIG 01…` and `DIAGRAM 01…` in final reading order after all moves.

### Invisible markers

Every figure, diagram, section and heading gets an invisible marker span: `QQF03QQ`, `QQD01QQ`, `QQS02QQ`, `QQH017QQ`. Each is 1 pt, white, opacity .01. `pdftotext -bbox` reports each marker's page and y position, so the optimizer knows exactly where everything landed. On the web the markers are hidden (`.mk{display:none}`).

## 5. The optimizer (`optimize.js`)

`node optimize.js <in.md> <out.html> <out.pdf> [seed-moves.json] [min-gap-pt]`

| Term | Meaning |
|---|---|
| **Score** | `pages × 100000 + waste` (lower is better; fewer pages always wins) |
| **Waste** | sum of empty space at the bottom of pages 3 … n−1. The cover, the contents page and the last page are free; the last page is not counted. |
| **Problem** | a page whose bottom gap is larger than `MINGAP` (default 34 pt) **and** whose next page starts with a figure marker. That figure didn't fit, so it was pushed over and left the hole. |

Each round (up to 10) takes the next unpinned problem figure and tries these candidates:

- **move +k** (k = 1…3, or 1…5 with a seed): place the figure after the next k blocks, never past the end of its topic.
- **move −k**: place it before the k previous blocks, never above the topic's heading.
- **shrink**: reduce `max-height` just enough to fit the gap, but only if the result keeps ≥ 50 % of its height.
- **seeded runs only**: also shrink to 85 % / 70 % / 55 %.

It keeps the best-scoring candidate, preferring smaller moves on ties. After the rounds it handles orphan headings: a heading that is the last thing on a page gets `brk` (start on the next page), accepted only if it costs at most one extra page.

It writes `moves/<module>.json` (the best moves) and prints JSON: pages, waste, moved figures with their topics, and remaining gaps.

**Deep pass, for final PDFs.** Re-run `one.sh <SUBJ> <module> moves/<module>.json 60`: seed with the previous result and accept gaps ≤ 60 pt. `deep.sh` and `fin.sh` show how to run several modules as parallel Firefox lanes.

### Moves / pins schema

`moves/<module>.json` is written by the optimizer. `pins/<module>.json` is written by hand and **always wins**; the optimizer never touches a pinned figure. Keys are figure ids (`F03`, `D02`) or heading ids (`H017`).

| Key | Value | Effect |
|---|---|---|
| number, or `m` | ±k | move after k next blocks (+) / before k previous blocks (−), clamped to the topic |
| `h` | pt | cap image (or diagram SVG) height: `max-height:h pt` |
| `big` | mm | make the image larger: `max-height:big mm`, unit `min-width:100%` |
| `full` | 1 | full column width (`width:100%`, no height cap) |
| `afterTable` | n | move the figure to just after the n-th following table |
| `beforeTitle` | "text" | move the figure before the h3/h4/h5 (in its section) whose title starts with text |
| `before` | "2.2" | move the figure before the heading numbered 2.2 (anywhere) |
| `endOf` | section no | move the figure to the end of section N |
| `norow` | 1 | never put this image in a side-by-side `.fig-row` |
| `brk` | 1 | page break before this figure / heading |

### Placement principles (apply to every module)

1. **Images stay with their explanation text.** Never separate a figure from its topic. `placecheck.js` must report `in-topic` or `just-before-heading` for every figure, never `MISPLACED`.
2. **A little wasted space is fine.** Don't chase perfection: "acknowledge we cannot truly reach ideal". The last page's emptiness doesn't count.
3. **Prefer moving a figure (e.g. before its topic, or after a table) so it can stay big over shrinking it.** Shrink only when the user asks, or when the image is still clearly readable.
4. **When two side-by-side images get too small, stack them vertically** (`norow`) and make them `big`.
5. **Diagrams and figures must be readable at print size.** Check them visually (section 7).

## 6. Helper scripts

| Script | Use |
|---|---|
| `build.js <md> <out.html> [moves.json]` | build print HTML only |
| `pdf.js <in.html> <out.pdf>` | print one HTML with Firefox |
| `optimize.js …` | the full search (section 5) |
| `one.sh <SUBJ> <module> [seed] [mingap]` | optimize one module into `PRINT/` and `PDF/OPTIMISED/`, log to `logs/<module>.json`, retry once |
| `runall.sh` | first pass over every module of `$SUBJECTS` |
| `deep.sh`, `fin.sh` | example parallel deep-pass lanes (edit the module lists for your semester) |
| `t.sh <SUBJ> <module>` | build with current moves and pins; print gaps and figure pages |
| `try.sh <SUBJ> <module> <FID> <h1> <h2> …` | try several pin heights for one figure (writes the pin and prints the result for each) |
| `check.js <md> <moves.json> <out.pdf>` | build + print + one-line report: `pages=… waste=… gaps>45: p7:120(F04) …  ORPHANS …` |
| `figpage.js <pdf>` | `F01@p3:412 F02@p5:96 …` (page and y of every figure) |
| `placecheck.js <md> <html>` | per figure: `in-topic` / `just-before-heading` / `MISPLACED`, plus its original and final topic |
| `dims.js <md…>` | fetch and cache natural image sizes in `dims.json` (needed for `.fig-row`) |

## 7. Visual review (always do this before handing PDFs to the user)

```bash
pdftoppm -r 50 -png -f 2 -l 40 PDF/OPTIMISED/<module>.pdf /tmp/rv/p
```

Then tile the pages into contact sheets with Pillow, and look at them. Check for:

- broken or missing images (some hosts block hotlinking; `.tif` never renders)
- figures far from their text
- tiny diagrams
- one-line last pages
- orphan headings
- the header and watermark on every page
- a clean cover

Run `placecheck.js` for every module.

## 8. Publishing after the PDFs are final

1. Upload the PDFs to Drive and fill `<SEMCODE>-NOTES.csv` (`Name` = the module file name without `.md`).
2. Web notes:
   ```
   python3 utility/add-notes.py DATASTORE/<SEMDIR>/PRINT DATASTORE/<SEMDIR>/<SEMCODE>-NOTES.csv sem-N
   python3 utility/build-visual-labs.py
   ```
   This copies the print HTML into `visual-labs/sem-N/<code>/`, and `notes-web.css` turns it into a web reading layout.
3. GitBook: add a `## Notes` table to `sem-N/README.md` and each subject page, in this exact format:
   ```
   | Notes | Web | PDF | Download |
   | --- | :---: | :---: | :---: |
   | CSE704-M1-Introduction-to-Big-Data | [🌐](https://mantavyam.github.io/vaultscapesDB/sem-7/cse704/m1-….html) | [🔗](<drive view link>) | [\[⤓\]](<drive uc download link>) |
   ```
4. Commit without any Co-Authored-By trailer. Don't commit the user's own uncommitted edits unless asked. Push only when the user says so.

## 9. Recipe: a new semester (e.g. Sem 8)

1. Write the notes in `DATASTORE/Y4S8-…/<SUBJ>/<CODE>-M<n>-<Title>.md`, following section 3.
2. `cd utility/notes-pdf && npm install` (first time only), then `node dims.js ../../DATASTORE/Y4S8-…/*/*.md`.
3. Run the first pass:
   ```
   VS_SEM=8 VS_YEAR=4 NOTES_DIR=../../DATASTORE/Y4S8-… SUBJECTS="ABC801-XY …" ./runall.sh
   ```
4. Run the deep pass for each module: `./one.sh <SUBJ> <module> moves/<module>.json 60`, with the same env.
5. Review the pages (section 7). Apply the user's requests as pins (section 5), then re-run `one.sh` for the affected modules. Use `try.sh` to find heights.
6. Publish (section 8).

## 10. Known caveats

- **Keep the seeds.** Commit `moves/` after every run, so later deep passes start from the best known layout; without seeds a fresh run can place a figure differently even when the page count is the same. Treat the PDFs in `PDF/OPTIMISED/` as the reference.
- **Images that never render.** ResearchGate images return 403, and `.tif` never renders in browsers. Replace them before building.
- **Mermaid cache.** Mermaid SVGs are cached in `mmd-cache/` keyed by code + `mermaid.json`. Delete the folder to force re-rendering.
- **Firefox processes.** Firefox can leave headless processes behind after a crash: `pkill -f 'firefox.*headless'`.
