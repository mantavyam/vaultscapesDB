#!/usr/bin/env python3
"""Profile every GitBook page vs the Drive CSVs. Writes profile.json and prints a per-page summary."""
import csv, json, re, sys, collections
from pathlib import Path

REPO = Path('/Users/mantavyam/Projects/vaultscapesDB')
DS = REPO / 'DATASTORE/BTECH-VAULTSCAPES'
SEMS = {1: 'Y1S1', 2: 'Y1S2', 3: 'Y2S3', 4: 'Y2S4', 5: 'Y3S5', 6: 'Y3S6', 7: 'Y4S7'}
ID = re.compile(r'(?:/d/|[?&]id=)([\w-]{20,})')

out = {}
for n, tag in SEMS.items():
    rows = list(csv.DictReader(open(DS / f'{tag}-BTECH-CSE+IT-DATASTORE.csv', encoding='utf-8-sig')))
    pages = sorted((REPO / f'sem-{n}').rglob('*.md'))
    pageids = {}
    for p in pages:
        if 'SUMMARY' in p.name: continue
        t = p.read_text(encoding='utf-8')
        ids = set(ID.findall(t))
        h2 = re.findall(r'^## (.+)$', t, re.M)
        h3 = re.findall(r'^### (.+)$', t, re.M)
        syl = ''
        m = re.search(r'^## Syllabus\s*\n(.*?)(?=^## )', t, re.M | re.S)
        if m:
            s = m.group(1)
            kinds = []
            if '{% file' in s: kinds.append('file-embed')
            if re.search(r'^\s*[*-] ', s, re.M): kinds.append('list')
            if '<details>' in s: kinds.append('details')
            if '<figure' in s or '![' in s: kinds.append('image')
            if 'drive.google' in s: kinds.append('drive-link')
            if 'docs.google' in s or '{% embed' in s: kinds.append('embed')
            syl = '+'.join(kinds) or 'empty'
        else:
            syl = 'MISSING'
        # module trees under Resources
        res = len(re.findall(r'<summary>', t))
        ext = len([u for u in re.findall(r'https?://[^\s)"\]]+', t) if not re.search(r'drive\.google|docs\.google|gitbook|vaultscapes|github\.io', u)])
        pageids[str(p.relative_to(REPO))] = dict(ids=ids, h2=h2, h3=h3[:30], syl=syl, details=res, ext=ext, lines=t.count('\n'), size=len(t))
    allpage = set().union(*[v['ids'] for v in pageids.values()]) if pageids else set()
    csvids = {}
    for r in rows:
        i = ID.findall(r['Original Link'] or '') or ID.findall(r['Downloadable Link'] or '')
        if i: csvids[i[0]] = r
    missing = [r for i, r in csvids.items() if i not in allpage]
    orphan_page_ids = allpage - set(csvids)
    out[n] = dict(tag=tag, rows=len(rows), csv_ids=len(csvids), on_pages=len(set(csvids) & allpage), missing=[(r['Folder Path'], r['Name']) for r in missing],
                  orphan_ids=len(orphan_page_ids),
                  pages={k: dict(v, ids=len(v['ids']), csv_hits=len(v['ids'] & set(csvids))) for k, v in pageids.items()})

json.dump(out, open(DS / 'profile.json', 'w'), indent=1, default=list)
for n, d in out.items():
    print(f"\n=== sem-{n} {d['tag']}: csv rows {d['rows']} | on GitBook {d['on_pages']}/{d['csv_ids']} | missing {len(d['missing'])} | page drive ids not in csv {d['orphan_ids']}")
    mc = collections.Counter(f for f, _ in d['missing'])
    print('   missing by folder:', dict(mc.most_common()))
    for k, v in d['pages'].items():
        print(f"   {k:42} {v['lines']:5}L syl={v['syl']:28} det={v['details']:3} drive={v['ids']:3} ext={v['ext']:3} H2={'|'.join(v['h2'])[:150]}")
