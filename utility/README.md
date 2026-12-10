# utility/ — tools and agent handover index

Start here. Each pipeline has its own detailed doc.

| Task | Tool | Doc |
|---|---|---|
| Markdown notes → Swiss IKB A4 PDF, with figure-placement optimisation | `notes-pdf/` (Node, Firefox, poppler) | [`notes-pdf/HANDOVER.md`](notes-pdf/HANDOVER.md) |
| Hand-made notes HTML (e.g. Sem 6) → Swiss IKB web notes | `legacy-notes/convert.py` | the section below |
| Hand-written GitBook module-notes pages (e.g. Sem 6 `cse605/m3.md`) → notes-pdf Markdown, then web notes | `notes-pdf/from-gitbook.py`, then `notes-pdf/build.js` | the section below |
| Copy notes HTML into the website and register them (merges by module number) | `add-notes.py` | docstring |
| Render the GitHub Pages site (`visual-labs/`) | `build-visual-labs.py` | docstring and `visual-labs/README.md` |
| Add an interactive visual lab page | `add-visual-lab.sh` | script header |
| Uniform GitBook pages per semester, Drive rename CSV, Colab renamer | `content-uniformity/` | [`content-uniformity/README.md`](content-uniformity/README.md) |
| GitBook link-table formatters (older) | `gitbook_batch_formatter_v*.py`, `curl_status.py` | script headers |

## Website (`visual-labs/`, GitHub Pages)

- **Live:** https://mantavyam.github.io/vaultscapesDB/. Deploys happen through the Pages workflow on every push to `main`.
- **Inputs:**
  - `sem-N/SUMMARY.md` and the `sem-N/README.md` subject cards (subject list and names)
  - `visual-labs/assets/notes.json` (web notes per subject; written by `add-notes.py`)
  - `visual-labs/assets/subjects.json` (visual labs)
- **Output:** `index.html`, `sem-N/index.html`, `sem-N/<code>/index.html`, and nav/head/footer injected between `<!-- vs-nav -->`, `<!-- vs-head -->` and `<!-- vs-foot -->` markers in every note and lab page. The build is idempotent: re-running it on unchanged inputs changes nothing.
- **Styles:** `assets/style.css` (site pages), `chrome.css` (nav, footer, toast), `notes-web.css` (turns the A4 print notes into a web layout: zoom, mobile rules, scrollable tables with a minimum width per column count), `lab-site.css`, `site.js` (animated ASCII field on IKB covers, toast for Vault-only subjects).
- **Design rules:** guizang-ppt-skill Swiss theme (`/Users/mantavyam/Development/skills/guizang-ppt-skill/references/{themes-swiss,layouts-swiss,components,swiss-layout-lock}.md`):
  - one accent, IKB `#002FA7`; paper `#fafaf8`; ink `#0a0a0a`
  - Inter 200/300 for display text, JetBrains Mono uppercase for meta
  - 1 px hairlines; right angles; no gradients, shadows or emoji

## GitBook Notes lists

Every semester README and subject page has a `## Notes` list (no tables, so long names read on one line on a phone):

```
1. [M1 · Notes · Introduction To Data Communications](<drive view>)
   1. [Read On The Web](<site page>)
2. [Notes · All Modules](<google doc>)
```

A note with only a web version links straight to its site page. Labels come from `content-uniformity/labels.py`; see `content-uniformity/README.md`.

## Legacy notes converter (`legacy-notes/`)

Sem 6 came as 12 hand-made HTML files, each with its own CSS:

- Source: `DATASTORE/Y3S6-BTECH-CSE+IT-2023-27/NOTES-Y3S6/`
- Their Drive PDFs: `NOTES-Y3S6-original-link.md`

`convert.py` rebuilds each file in the same DOM as the Sem-7 notes:

- **CSS:** `swiss.css` is the print CSS from `notes-pdf`. `s6.css` adds component styles.
- **Per-file setup:** a `FILES` table gives the code, module number, subject, title, Drive PDF id and a heading map (which source heading becomes a section, h3, h4 or h5).
- **Component mapping, in Swiss style:**
  - definitions → an IKB-rule box
  - callouts → a grey card with a label
  - warnings → an ink-rule box
  - formulas → a math or mono block
  - algorithms and worked examples → a header box
  - layer stacks → row lines
  - card grids → two-column cells
  - summaries → an ink card
  - diagrams → ASCII figures
  - code → code figures
  - images → numbered figures
- **Cleanup:** emoji are stripped, and math is rendered with KaTeX at build time.

```
pip install beautifulsoup4 && (cd utility/legacy-notes && npm install)
python3 utility/legacy-notes/convert.py <src-dir> <out-dir>
python3 utility/add-notes.py <out-dir> <out-dir>/notes.csv sem-6
python3 utility/build-visual-labs.py
```

For another semester's hand-made HTML, add `FILES` entries. Check the heading map by printing each file's headings, and check the result in a browser at 1280 px and 390 px.

## GitBook notes pages → web notes (`notes-pdf/from-gitbook.py`)

Some semesters kept module notes as GitBook child pages (Sem 6: CSE605 M2–M5, IT601 M3–M5, BCU641 M1–M4). The user wants them on the site instead, listed in the subject page's Notes list, and gone from GitBook.

1. Copy each page to `DATASTORE/<SEMDIR>/GITBOOK-NOTES/original/<CODE>-m<n>.md` (the archive), then convert:
   `python3 utility/notes-pdf/from-gitbook.py <page.md> <CODE> "<Subject>" DATASTORE/<SEMDIR>/GITBOOK-NOTES/md/<CODE>`
   - Sections and topics are renumbered for the notes contract. The old table of contents, "Topics Covered" / "Syllabus Overview" blocks, `**Course:**` / `**Instructor:**` lines and notes about source slides are dropped (no meta lines).
   - GitBook's escaping inside LaTeX (`\[`, `\_`, `\}`, `\$$`) is undone so KaTeX parses it.
2. Build the HTML: `cd utility/notes-pdf && VS_SEM=6 VS_YEAR=3 node build.js <md> <out.html>`. It must print no KaTeX errors.
3. Write `notes.csv` (Name = HTML file stem; Original/Downloadable Link = the module's Drive PDF if one exists, else empty), then run `add-notes.py` and `build-visual-labs.py`.
4. Delete the GitBook pages and their SUMMARY.md lines.
5. The page builder (`content-uniformity/build.py`) reads `visual-labs/assets/notes.json`. It puts the 🌐 link on the module's Drive PDF row, or adds a web-only row (PDF `—`).

Before publishing a page whose module is already on the site, compare the content, not just the headings. Sem 6 CSE605 M2 differed: its extra material was merged into the legacy source HTML (`NOTES-Y3S6/CSE605-SE_Module2_Notes.html`) and re-converted with `legacy-notes/convert.py`.

## Working rules for agents in this repo

- **Commits:** never add a `Co-Authored-By` trailer. Commit only what the task changed, because the user often has their own uncommitted edits (stage selectively). Push only when asked.
- **Notes text:** no meta or AI lines ("faculty deck", "verified", flags). Sources sections are reference lists only.
- **Durable files:** keep scripts and tools in `utility/`, never only in a session scratchpad. Scratchpads get wiped; the Sem-7 PDF pipeline had to be recovered from the session transcript.
