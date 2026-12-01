#!/usr/bin/env bash
# Add a subject's visual-lab HTML pages to the Visual Labs site.
# Usage: utility/add-visual-lab.sh <zip> <CODE> "<Subject name>" ["Sem N"]
# Example: utility/add-visual-lab.sh CSE724_Visual_Labs.zip CSE724 "Computer Networks Labs" "Sem 7"
set -euo pipefail

ZIP=${1:?zip path required}; CODE=${2:?subject code required}
NAME=${3:?subject name required}; SEM=${4:-}
REPO=$(cd "$(dirname "$0")/.." && pwd)
SITE="$REPO/visual-labs"; DEST="$SITE/$CODE"

[[ -f "$ZIP" ]] || { echo "Zip not found: $ZIP" >&2; exit 1; }
mkdir -p "$DEST/labs"

# Flatten every .html in the zip into labs/.
unzip -Z1 "$ZIP" | grep -q "__MACOSX" && echo "Note: zip has __MACOSX entries; remove stray ._*.html from $DEST/labs if any."
unzip -o -q -j "$ZIP" '*.html' -d "$DEST/labs"
COUNT=$(find "$DEST/labs" -name '*.html' | wc -l | tr -d ' ')
[[ "$COUNT" -gt 0 ]] || { echo "No .html files found in $ZIP" >&2; exit 1; }

# Subject page shell (rendered from subjects.json).
sed "s/data-subject=\"[^\"]*\"/data-subject=\"$CODE\"/" "$SITE/CSE723/index.html" > "$DEST/index.html"

# Upsert the subject in subjects.json. Lab id = filename prefix before "_", title = <title> minus id/"Lab".
python3 -I - "$SITE/assets/subjects.json" "$DEST/labs" "$CODE" "$NAME" "$SEM" <<'PY'
import json, os, re, sys
manifest, folder, code, name, sem = sys.argv[1:]
data = json.load(open(manifest, encoding="utf-8"))
labs = []
for f in sorted(os.listdir(folder)):
    if not f.endswith(".html"): continue
    html = open(os.path.join(folder, f), encoding="utf-8", errors="ignore").read()
    m = re.search(r"<title>([^<]*)", html)
    lab_id = f.split("_")[0]
    title = re.sub(r"^\s*" + re.escape(lab_id) + r"\s*|\s*Lab\s*$", "", m.group(1)).strip() if m else ""
    labs.append({"id": lab_id, "title": title or f[:-5].replace("_", " "), "file": f})
old = next((s for s in data["subjects"] if s["code"] == code), None)
entry = {"code": code, "name": name, "semester": sem, "groups": old.get("groups", []) if old else [], "labs": labs}
data["subjects"] = [entry if s["code"] == code else s for s in data["subjects"]] if old else data["subjects"] + [entry]
json.dump(data, open(manifest, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print(f"{code}: {len(labs)} labs registered")
PY

echo "Done. Optional: add \"groups\" for $CODE in visual-labs/assets/subjects.json, then commit and push to main."
