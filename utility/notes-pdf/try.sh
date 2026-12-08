#!/bin/zsh
# try.sh <sub> <mod> <fid> <h...> : test pin heights for one figure
cd "${0:A:h}"
s=$1 m=$2 f=$3; shift 3
for h in "$@"; do
python3 - pins/$m.json $f $h <<'P'
import json,sys,os
p,f,h=sys.argv[1:]; d=json.load(open(p)) if os.path.exists(p) else {}
d.setdefault(f,{})['h']=float(h); json.dump(d,open(p,'w'))
P
echo "$f h=$h: $(./t.sh $s $m | head -1)"
done
