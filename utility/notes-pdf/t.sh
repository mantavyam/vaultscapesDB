#!/bin/zsh
# t.sh <sub> <module> : build with current moves+pins, print gaps and figure pages
cd "${0:A:h}"
D=${NOTES_DIR:-${0:A:h}/../../DATASTORE/Y4S7-BTECH-CSE+IT-2023-27}
pkill -f 'firefox.*headless' 2>/dev/null
mv=moves/$2.json; [ -f $mv ] || mv=out/none.json
node check.js $D/$1/$2.md $mv out/$2.pdf 2>/dev/null && node figpage.js out/$2.pdf
