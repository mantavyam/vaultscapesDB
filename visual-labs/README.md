# Visual Labs

Static site of interactive lab pages, deployed to GitHub Pages by `.github/workflows/pages.yml`
(only this folder is published). Separate from the GitBook content.

Live: https://mantavyam.github.io/vaultscapesDB/

## Add a subject

```bash
utility/add-visual-lab.sh path/to/CSE724_Visual_Labs.zip CSE724 "Computer Networks Labs" "Sem 7"
```

This extracts the HTML into `visual-labs/<CODE>/labs/`, creates `visual-labs/<CODE>/index.html`,
and registers the labs in `assets/subjects.json`. Optionally add `groups` for that subject
(see CSE723) to split labs under headings. Commit and push to `main` to deploy.

## Layout

- `index.html` — subject list
- `<CODE>/index.html` — lab list for a subject
- `<CODE>/labs/*.html` — the lab pages, unchanged
- `assets/` — shared CSS/JS and `subjects.json`
