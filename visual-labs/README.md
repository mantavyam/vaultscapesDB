# Visual Labs

Static site of interactive lab pages, deployed to GitHub Pages by `.github/workflows/pages.yml`
(only this folder is published). Separate from the GitBook content.

Live: https://mantavyam.github.io/vaultscapesDB/

## Add a subject

```bash
utility/add-visual-lab.sh path/to/CSE724_Visual_Labs.zip CSE724 "Computer Networks Labs" "Sem 7"
```

This extracts the HTML into `visual-labs/<code>/` (lowercase), renames files to kebab-case (`P01_Binary_Search.html` → `p01-binary-search.html`), creates `index.html`,
and registers the labs in `assets/subjects.json`. Optionally add `groups` for that subject
(see CSE723) to split labs under headings. Commit and push to `main` to deploy.

## Layout

- `index.html` — subject list
- `<code>/index.html` — lab list for a subject
- `<code>/pNN-lab-name.html` — the lab pages (lowercase kebab-case)
- `assets/` — shared CSS and `subjects.json`

Index pages are static HTML generated from `subjects.json` by `utility/build-visual-labs.py`. Re-run it after editing the JSON.
