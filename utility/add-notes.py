#!/usr/bin/env python3
"""Copy built module-notes HTML into the site and register them in visual-labs/assets/notes.json.

usage: python3 utility/add-notes.py <html-dir> <notes.csv> <sem-N>

<html-dir> holds files named CODE-M<n>-Title-Words.html (searched recursively).
<notes.csv> has columns Name, Original Link, Downloadable Link (Name = file name without .html),
giving the PDF view link and the direct download link for each module.
Modules are merged by number: a module this run brings replaces the same module number, others stay. Then run utility/build-visual-labs.py.
"""
import csv
import json
import re
import shutil
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / "visual-labs"


def main():
    src, csv_f, sem = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    links = {r["Name"].strip(): r for r in csv.DictReader(open(csv_f, encoding="utf-8-sig"))}
    manifest = SITE / "assets/notes.json"
    data = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {"subjects": []}
    found = {}
    for f in sorted(src.rglob("*.html")):
        m = re.match(r"^([A-Z]+\d+)-M(\d+)-(.+)$", f.stem)
        if not m:
            continue
        code, no, words = m.group(1), int(m.group(2)), m.group(3)
        html = f.read_text(encoding="utf-8")
        t = re.search(r"<title>[^<]*?·\s*([^<]+)</title>", html)
        title = t.group(1).strip() if t else words.replace("-", " ")
        name = f"m{no}-" + re.sub(r"[^a-z0-9]+", "-", words.lower()).strip("-") + ".html"
        out = SITE / sem / code.lower() / name
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, out)
        row = links.get(f.stem, {})
        if not row:
            print(f"warning: no PDF links in CSV for {f.stem}")
        found.setdefault(code, []).append({"no": no, "title": title, "file": name,
                                           "pdf": row.get("Original Link", ""), "download": row.get("Downloadable Link", "")})
    for code, mods in found.items():
        # merge by module number: modules already on the site that this run does not bring stay
        old = next((s for s in data["subjects"] if s["code"] == code and s["semester"] == sem), {"modules": []})
        new_nos = {m["no"] for m in mods}
        mods = [m for m in old["modules"] if m["no"] not in new_nos] + mods
        entry = {"code": code, "semester": sem, "modules": sorted(mods, key=lambda x: x["no"])}
        data["subjects"] = [s for s in data["subjects"] if not (s["code"] == code and s["semester"] == sem)] + [entry]
        print(f"{sem}/{code.lower()}: {len(mods)} modules")
    manifest.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
