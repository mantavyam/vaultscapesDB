#!/usr/bin/env bash
# Add a subject's visual-lab HTML pages to the Visual Labs site.
# Usage: utility/add-visual-lab.sh <zip> <CODE> "<Subject name>" ["Sem N"]
# Example: utility/add-visual-lab.sh CSE724_Visual_Labs.zip CSE724 "Computer Networks Labs" "Sem 7"
set -euo pipefail

ZIP=${1:?zip path required}; CODE=${2:?subject code required}
NAME=${3:?subject name required}; SEM=${4:-}
REPO=$(cd "$(dirname "$0")/.." && pwd)
SLUG=$(echo "$CODE" | tr 'A-Z' 'a-z')
SITE="$REPO/visual-labs"; DEST="$SITE/$SLUG"; TMP=$(mktemp -d)

[[ -f "$ZIP" ]] || { echo "Zip not found: $ZIP" >&2; exit 1; }
mkdir -p "$DEST"

# Flatten every .html in the zip.
unzip -Z1 "$ZIP" | grep -q "__MACOSX" && echo "Note: zip has __MACOSX entries; remove stray ._*.html from $DEST if any."
unzip -o -q -j "$ZIP" '*.html' -d "$TMP"
# Rename to lowercase kebab-case: P17_Banker_s_Algorithm.html -> p17-bankers-algorithm.html
for f in "$TMP"/*.html; do
  b=$(basename "$f" .html); [[ "$b" == ._* ]] && continue
  n=$(echo "$b" | tr 'A-Z' 'a-z' | sed -E "s/_s_/s_/g; s/[^a-z0-9]+/-/g; s/^-|-$//g")
  mv "$f" "$DEST/$n.html"
done
rm -rf "$TMP"
COUNT=$(find "$DEST" -name 'p*.html' | wc -l | tr -d ' ')
[[ "$COUNT" -gt 0 ]] || { echo "No .html files found in $ZIP" >&2; exit 1; }

# Subject page shell (rendered from subjects.json).
cat > "$DEST/index.html" <<HTML
<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Visual Labs</title><link rel="stylesheet" href="../assets/style.css"></head>
<body data-root=".." data-subject="$CODE"><main>
<a class="crumb" href="../">← All subjects</a>
<h1 id="h1"></h1><p class="sub" id="sub"></p>
<div id="content"></div>
</main><script src="../assets/app.js"></script></body></html>
HTML

# Upsert the subject in subjects.json. Lab id = filename prefix before "_", title = <title> minus id/"Lab".
python3 -I - "$SITE/assets/subjects.json" "$DEST" "$CODE" "$NAME" "$SEM" <<'PY'
import json, os, re, sys
manifest, folder, code, name, sem = sys.argv[1:]
data = json.load(open(manifest, encoding="utf-8"))
labs = []
for f in sorted(os.listdir(folder)):
    if not f.endswith(".html") or f == "index.html": continue
    html = open(os.path.join(folder, f), encoding="utf-8", errors="ignore").read()
    m = re.search(r"<title>([^<]*)", html)
    lab_id = f.split("-")[0].upper()
    title = re.sub(r"^\s*" + re.escape(lab_id) + r"\s*|\s*Lab\s*$", "", m.group(1)).strip() if m else ""
    labs.append({"id": lab_id, "title": title or f[:-5].replace("_", " "), "file": f})
old = next((s for s in data["subjects"] if s["code"] == code), None)
entry = {"code": code, "name": name, "semester": sem, "groups": old.get("groups", []) if old else [], "labs": labs}
data["subjects"] = [entry if s["code"] == code else s for s in data["subjects"]] if old else data["subjects"] + [entry]
json.dump(data, open(manifest, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print(f"{code}: {len(labs)} labs registered")
PY

echo "Done. Optional: add \"groups\" for $CODE in visual-labs/assets/subjects.json, then commit and push to main."
