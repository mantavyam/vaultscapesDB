#!/bin/zsh
# usage: one.sh <subdir> <module> [seed-moves.json] [min-gap]  -> optimise one module, write logs/<module>.json
D=${NOTES_DIR:-${0:A:h}/../../DATASTORE/Y4S7-BTECH-CSE+IT-2023-27}
cd "${0:A:h}"
for try in 1 2; do
  out=$(node optimize.js $D/$1/$2.md $D/PRINT/$1/$2.html $D/PDF/OPTIMISED/$2.pdf $3 $4 2>>logs/$2.err) && break
  echo "retry $2 ($try)"; sleep 5
done
rm -f opt-tmp/$2.r*(N)
echo "$out" > logs/$2.json
echo "$out" | python3 -c "import json,sys;d=json.load(sys.stdin);print('built',d['doc']+'.pdf,',d['pages'],'pages, waste',d['waste'],'pt')" 2>/dev/null || echo "FAIL $2"
