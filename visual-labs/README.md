# Vaultscapes site (Visual Labs + web notes)

Static site deployed to GitHub Pages by `.github/workflows/pages.yml` (only this folder is published).
Separate from the GitBook content, which links to it.

Live: https://mantavyam.github.io/vaultscapesDB/

## Layout

- `index.html`: home, banner and semester cards
- `sem-N/index.html`: subject cards for a semester, taken from `sem-N/README.md` ("Subject Wise Resources") and `sem-N/SUMMARY.md`.
  Subjects with web content open their page here; the rest open their Vault page after a short notice.
- `sem-N/<code>/index.html`: a subject's notes and labs
- `sem-N/<code>/mN-title.html`: module notes (web reading layout; prints as the A4 PDF layout)
- `sem-N/<code>/pNN-lab-name.html`: lab pages
- `cse723/`: redirects from the old lab URLs
- `assets/`: `style.css` (index pages), `chrome.css` (nav bar, footer, toast on every page), `notes-web.css`,
  `site.js` (toast), `subjects.json` (labs), `notes.json` (notes), `img/`

Every page is generated or patched by `utility/build-visual-labs.py`. Re-run it after any change, then commit and push to `main`.

## Add a subject's labs

```bash
utility/add-visual-lab.sh path/to/CSE724_Visual_Labs.zip CSE724 "Data Analytics Lab" sem-7
```

Extracts the HTML into `sem-7/cse724/`, renames files to kebab-case (`P01_Binary_Search.html` → `p01-binary-search.html`),
registers the labs in `assets/subjects.json` and rebuilds. Optionally add `groups` for that subject (see CSE723).

## Add module notes

```bash
python3 utility/add-notes.py <folder of CODE-Mn-Title.html> <notes.csv> sem-7
python3 utility/build-visual-labs.py
```

The CSV gives each module's Google Drive view link and direct download link (columns `Name`, `Original Link`, `Downloadable Link`).
