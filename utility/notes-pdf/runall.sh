#!/bin/zsh
D=${NOTES_DIR:-${0:A:h}/../../DATASTORE/Y4S7-BTECH-CSE+IT-2023-27}
cd "${0:A:h}"
mkdir -p $D/PDF/OPTIMISED
: > runall.log
for sub in ${SUBJECTS:-IT702-CC CSE704-DA CSE702-AI}; do
  mkdir -p $D/PRINT/$sub
  for f in $D/$sub/*.md; do
    n=$(basename $f .md)
    node optimize.js $f $D/PRINT/$sub/$n.html $D/PDF/OPTIMISED/$n.pdf >> runall.log 2>> runall.err; rm -f opt-tmp/$n.r*(N); tail -1 runall.log | python3 -c "import json,sys;d=json.load(sys.stdin);print('built',d['doc']+'.pdf,',d['pages'],'pages, waste',d['waste'],'pt')" 2>/dev/null || echo "FAIL $n"; pkill -f "firefox.*headless"
  done
done
echo DONE >> runall.log
