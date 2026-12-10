# content-uniformity: one template for every GitBook semester, one naming scheme for Drive

Read this before changing any `sem-N/` page in bulk or renaming Drive files.

## The rules

**Drive file names**

    {YxSy}-{CODE}-{TAG}-{Content}-BTECH-CSE+IT-{Batch}

- **TAG:** the course acronym, taken from `tags.tsv`. For example, MAT101 → AM1.
- **Content:** a few dash-separated words, starting with a type token:
  - `M1-L3-...`: a module lecture
  - `M2-Notes-...` or `Notes-...`: student notes
  - `EXPT-4-...` or `Lab-5+6-...`: lab work
  - `MidSem-PYQ-OCT23`, `EndSem-PYQ-JAN24`, `Back-PYQ-NOV24`: papers, with the date taken from the paper's header and not from the old file name
  - `Assignment-...`, `Expected-Qs-...`, `Question-Bank`, `Syllabus-...`
- **Batch:** the batch the material belongs to.
  - A regular exam belongs to the batch that sat it. Work out the academic year (Jul–Jun) from the exam date, then subtract the year of study.
  - A back paper belongs to the batch one year earlier.
  - Faculty and student material uses the batch that collected it (2023-27), unless a credit line names another batch.

**Drive folders, under each `YxSy/`**

| Folder | Holds |
|---|---|
| `CODE/` | a subject |
| `CODE/LABCODE/` | that subject's lab |
| `NOTES-YxSy/` | notes |
| `PYQ-YxSy/{MIDSEM,ENDSEM,BACK}-PYQ-YxSy/` | papers |
| `ASSIGNMENTS-YxSy/` | assignments; responses go in `ASSIGNMENTS-YxSy/RESPONSES-YxSy/` |
| `SPECIALISATION-YxSy/CODE/` | specialisation subjects |

No `X` prefixes, and the year tag matches the folder it sits in.

**GitBook subject page** (`build.py` writes it; never hand-edit the structure):

    ---
    description: <official course name, from the syllabus PDF>
    ---
    # CODE / Shorthand                 (the name students use; same text in SUMMARY.md)
    ## Syllabus                        official PDF, plus syllabus extras list
    ## Resources                       (labs: ## Experiments)
       general list, then one <details> per module:
       <summary>M1: Title</summary> → nested topic tree → *** → plain link lines
    ## Notes                           plain link lines; web page as a bullet under its PDF
    ## Question Directory              ### Question Bank, Assignments, Mid-Sem PYQ, End-Sem PYQ, Back Papers, Expected Questions
    ## External Sources                third-party links, kept as they were
    ***  then footer                   app, Discord, credit form, feedback form: each an embed with a one-line caption saying why to click

The semester README holds:
- the banner, Syllabus, Exam Schedule and Subject cards, all copied as they were;
- every subject's notes, assignments and papers, gathered into tables.

**Special content:** ask the user before changing it. Most pages have none.
- **What counts:** GitBook tabs, steppers, columns, code blocks, or deliberate hand-written content (for example, book page ranges per lab shop).
- **The guard:** `build.py` stops on tabs, steppers, columns and code blocks unless the page config has a `"special"` note recording the user's decision.
- **Known cases:**
  - `sem-2/bme223.md`: questions in a tab switcher; keep it exactly as is.
  - FLU144: the original and translated PYQ tabs are kept, with their tables inside (special content, left as written).
  - CSE104: the Important Codes were moved to the CSE124 Question Directory.
  - CSE224: each experiment's C++ solution stays inside that experiment (`module_bodies`).
  - NTP330: the step-by-step Term Paper guide (with its stepper) is kept as written (`verbatim`); only the frontmatter, H1, Resources table and footer are standard.
  - CSE202: the DSA Articles library keeps its categories, as plain link lines (`raw`, bucket `resources_end`).

**Other branches:** Mechanical and other branches' PYQs get no subject or branch page. They are listed only on the semester README, after the CSE/IT papers, under `### Other Branches`: any Drive file whose code has no page in the semester config lands there. Their names carry the branch, via the optional 9th TSV column (e.g. `BTECH-ECE`; default `BTECH-CSE+IT`). Semester-wide files use code `ALL` (`YxSy-ALL-SUBJECTS-…`) and go under the README Syllabus.

Link presentation (no tables: on a phone a table squeezes long names into a column):
- **Every file is one plain link line** (its own paragraph, no list marker), its short label linking to the Drive viewer (which has its own download button; GitBook adds its own link arrow, so no glyphs). Videos and readings use the same list. Accordion `<summary>` headers are never bold.
- **Notes:** the PDF line, with its site page as a bullet under it: `* [Read On The Web](…)`. Web-only notes link straight to the site page.
- **Short labels** (`labels.py`): the Drive name minus what the page already says (semester, course, tag, branch), in the same order, segments joined by ` · `:
  `Y3S6-CSE604-PST-M1-L6-Array-of-Pointers-vs-Pointer-to-Array-BTECH-CSE+IT-2023-27` → `M1 · L6 · Array Of Pointers Vs Pointer To Array`;
  `…-EndSem-PYQ-JUN24-Solutions-BTECH-CSE+IT-2021-25` → `End-Sem · JUN24 · Solutions · 2021-25` (batch only on exam papers).
  Inside a module dropdown the module is left out (`L6 · …`); on the semester README the course code leads (`CSE604 · M1 · …`). Every word starts with a capital; acronyms and code words keep their casing; `+` reads `&`; `L9-11` reads `L9–L11`. Labels that collide in one list get `· Doc` (the Google Doc copy) or their batch.
- **Hand-written tables in `raw` blocks** (the DSA Articles library) are turned into the same list; tables inside `{% tabs %}` stay as written.
- **External Sources section:** every link is a GitBook embed, captioned with its label (`{% embed url="…" %}` label `{% endembed %}`).

**Credits:** a `> *Credit: …` line on the old page belongs to the one link right above it, not the whole section. That file gets `\*` after its label (`\*\*` for a second contributor in the same list) and the credit is shown under that list. Credits the old page gave in other forms (e.g. a table header "Contributed by …") go in the page config `credits` ({link key: credit text}), and the semester README picks them up.

GitBook may rewrite markdown tables as HTML when someone edits a page in its editor. `links.py` reads both forms.

## The files

| File | Role |
|---|---|
| `DEBT.md` | Forward debt: known problems kept on the pages until the user supplies a fix (e.g. expired Notion file links). Add to it, never hide a problem |
| `tree_audit.py sem-N` | Compares each module's old hand-written topic tree with `syllabus/sem-N/<code>.md`; flags modules where detail would be lost (`--dump` prints the old trees) |
| `links.py` | Extracts every link on a page (markdown, HTML `<a>`, `{% embed %}`, `{% file %}`, `<img>`), with its heading or module context |
| `propose.py YxSy` | Merges `DATASTORE/BTECH-VAULTSCAPES/names/YxSy.tsv` (folder, name → proposed folder, code, content, batch, action, reason, [programme]) into the semester's Drive CSV as new columns. Keeps `*.orig.csv` |
| `tags.tsv` | Course code → file-name tag → official name (page `description`) → shorthand (H1 and SUMMARY) |
| `syllabus/sem-N/<code>.md` | Topic trees: `## M1: Title` or `## EXPT-1: Title`, then a nested list. Written from the official syllabus PDF. A lab in parts (CSE624) starts each part with `# Part title`; experiments restart at EXPT-1 per part and render under `### Part title` |
| `pages/sem-N.json` | Page list and per-page overrides. See the table below |
| `build.py sem-N [--dry]` | Rebuilds the semester's pages from git HEAD, so it is idempotent, then rewrites SUMMARY.md titles |
| `check.py sem-N` | Proof of no loss: every Drive id, video, web link and asset on the HEAD page is on the new page, on another page of the semester, or in `drop`. It also confirms every CSV row is linked, and checks tag balance and table columns |
| `colab_rename.py` | Paste into Colab. Renames and moves Drive files by ID from the CSV. Dry run by default; writes a log and an undo CSV |
| `local_rename.py YxSy …` | Applies the same plan to the local Drive mirror (`DATASTORE/BTECH-VAULTSCAPES/drive/BTECH-IT-2023-27`). Dry run by default, `--apply` moves, `--undo <log>` reverts. The log pairs each Drive link with the renamed local file, for re-uploading instead of renaming on Drive. Drive shortcuts are not in the mirror and are listed as `not local` |
| `profile.py`, `fmt.py` | Survey scripts: CSV coverage per page, and format variants per page |

Per-page overrides in `pages/sem-N.json`:

| Key | Effect |
|---|---|
| `base` (top level) | The commit before the rebuild. Pages are rebuilt from it and checked against it |
| `kind: lab` | Renders the lab layout |
| `special` | Records the user's decision on special content; without it the build stops |
| `module_text` | Free text under a module's tree, e.g. book page ranges |
| `module_bodies` | Keeps each old module's non-link content, such as code solutions, inside the matching new module |
| `also_codes` | Other course codes listed on this page, e.g. ECE201 (the 2024-28 code) on ECE101 |
| `verbatim` | Keep a guide-style page as written; needs `resources_heading` (the heading its Drive files table goes under) |
| `raw` | A verbatim block, optionally under a `### heading`. Buckets: syllabus, resources, resources_end (after the modules), notes, qd, or one Question Directory part (endsem, …). `from_page` + `start` / `end` copies it from another page at `base`. Links inside a raw block are not listed again |
| `module_map` | Maps old summary text to a module key |
| `labels` | Sets the link text for a given id or URL |
| `drop` | Link keys to remove on purpose, such as dead links to the private GitBook editor (`app.gitbook.com/...`) |
| `credits` | {link key: credit text}: credits a specific file |
| `new` | The page did not exist before (e.g. sem-5 FLU544): build it from the CSV and the tree alone. Add its line to SUMMARY.md and a card via `readme.replace` |
| `readme.drop` / `readme.replace` | Remove a link from the semester README, or fix a broken link in its subject cards |
| `readme.older` | Course codes of this branch's old curriculum that have no page (e.g. Sem 7 CSE701, CSE707): their papers go under `### Older Syllabus Papers` on the semester README instead of `### Other Branches` |
| `add` | Adds items. With `drop` on the same key it moves an item, e.g. into a module (`"bucket": "module", "module": "EXPT-12"`) |

The private mapping data, `DATASTORE/BTECH-VAULTSCAPES/names/*.tsv` and the CSVs, stays out of git. From Sem 5 on it holds student names and enrollment numbers.

## Doing a semester

1. **Survey.** Run `python3 profile.py` and read the semester's pages and Drive folder.
2. **Map every CSV row.** Write `DATASTORE/BTECH-VAULTSCAPES/names/YxSy.tsv` with one row per CSV row.
   - Open scans whose names are unclear or dated, and use the date in the paper's header.
   - Mark personal files (SIP/IPT and project reports, certificates, plagiarism checks) with Action `private`. They are still renamed, but never linked. A question paper that shows an enrollment number is not a personal file: link it.
   - Action `source` marks the HTML source of a PDF or web notes page that is already linked; Action `duplicate` marks a byte-identical copy or a Drive shortcut to a file in another folder. Both are renamed but never linked, and check.py does not count them as lost.
   - Two files with the same name in one folder: give each its own TSV row, in CSV order; `propose.py` matches them in that order.
   - Content prefixes decide placement (`M2-…` → module 2, `EXPT-3-…`/`Lab-3-…` → experiment 3, `Assignment-…`, `Question-Bank…`, `Syllabus-…`). A lab handout numbered by lab session, not by experiment, must not start with `Lab-N-` (use `Lab-Notes-N-…` or `Lab-Handout-N-…`). An assignment for one module is `Assignment-M2`, not `M2-Assignment`.
   - French (FLU) trees are bilingual: write each line as `Français :: English` (module titles too). The builder renders a Français | English table inside each module dropdown, nesting as • / ◦ / ▪ with indents (no separate full-syllabus table); tree_audit checks the French side. Sem 8 FLU644 still needs this.
   - Roman module labels on old pages (`MIII: …`) are read as M3.
   - `COLLAB` folders hold contributor files: ask the user who to credit, then set page `credits`.
   - Paper dates sort by time (`APR17` < `MAY21` < `JUN25`), not alphabetically.
   - A file that belongs to another semester gets Proposed Folder `../YxSy/<folder>`: it is renamed with that semester's prefix, left off this semester's pages, and the other semester's build picks it up from this CSV.
   - Old lab pages labelled `LAB 12: …` or `EXPT12: …` map to `EXPT-12`, so links inside each lab (e.g. CSE723's web programs) stay with their experiment.
3. **Run** `python3 propose.py YxSy`. Every row needs a Proposed Folder: an empty one means the semester root, so a mapping script must write the current folder for files that stay put. `local_rename.py YxSy` (dry run) shows every move at a glance.
4. **Add codes and trees.** Put any new course codes in `tags.tsv`, and write `syllabus/sem-N/*.md` from the syllabus PDFs (`pdftotext -layout`; scanned PDFs: `pdftoppm -r 200 -gray -png` then `tesseract`). Start from the old page's hand-written trees (`tree_audit.py --dump`), then add what the official syllabus has and they lack.
   - The official PDF often names only parent topics. Where the old page has a hand-written, more detailed tree, that tree is the base: keep every subtopic, fix formatting and clear errors, and add official topics it misses. Ask when unsure.
   - Goal: a junior reads a module's accordion and knows exactly what to study and how the concepts nest.
   - Run `python3 tree_audit.py sem-N` (after step 5): it flags every module whose old tree had more topics or deeper nesting. Resolve each flag.
5. **Configure** the semester in `pages/sem-N.json`.
6. **Build, check and fix** until clean: `python3 build.py sem-N`, then `python3 check.py sem-N`.
   - Then read every built page in full, before reporting the semester done. Look for: link labels that are bare `host: path` or generic ("RECOMMENDED", "Lab-1"), items in the wrong section or module, text from the old page that was lost, dead private links (`app.gitbook.com`, expired `file.notion.so`), files that belong to another semester.
   - Fix with `labels`, `drop` + `add`, `raw`; ask about anything special.
   - A YouTube link with no title on the page: get its title from `https://www.youtube.com/oembed?url=…&format=json`.
   - Courses with no official syllabus PDF (e.g. CSE405): build the tree from the faculty module slides' headings.
7. **Rebuild the site** with `python3 utility/build-visual-labs.py`, since subject titles feed it.
8. **Commit** that semester alone: no co-author line, and do not push until asked.
