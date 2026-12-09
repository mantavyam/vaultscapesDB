"""Merge a semester's rename mapping (DATASTORE/BTECH-VAULTSCAPES/names/YxSy.tsv, private) into its Drive CSV.

Adds columns: Proposed Folder Path, Proposed Name, Action, Reason.
Proposed Name = {YxSy}-{CODE}-{TAG}-{Content}-BTECH-CSE+IT-{Batch} (no extension;
the Colab script keeps each file's own extension).

    python3 propose.py Y1S1
The original CSV is kept once as *.orig.csv.
"""
import csv, shutil, sys
from pathlib import Path

HERE = Path(__file__).parent
DS = HERE.parents[1] / 'DATASTORE' / 'BTECH-VAULTSCAPES'


def tsv(p):
    return [l.rstrip('\n').split('\t') for l in open(p, encoding='utf-8') if l.strip() and not l.startswith('#')]


def tags():
    return {r[0]: r[1] for r in tsv(HERE / 'tags.tsv')}


def mapping(sem):
    m = {}
    for r in tsv(DS / 'names' / f'{sem}.tsv'):
        r += [''] * (9 - len(r))
        folder, name, nfolder, code, content, batch, action, reason, prog = r[:9]
        m.setdefault((folder, name), []).append(dict(nfolder=nfolder, code=code, content=content, batch=batch,
                                 action=action, reason=reason, prog=prog or 'BTECH-CSE+IT'))
    # same-named files in one folder: TSV rows are matched to CSV rows in order
    return m


def proposed_name(sem, row, tg):
    if row['nfolder'].startswith('../'):          # file belongs to another semester's folder
        sem = row['nfolder'].split('/')[1]
    if row['code'] == 'ALL':                      # semester-wide file (all subjects)
        return f"{sem}-ALL-SUBJECTS-{row['content']}-{row['prog']}-{row['batch']}"
    # prog: optional 9th TSV column, e.g. BTECH-ECE for another branch's paper
    return f"{sem}-{row['code']}-{tg[row['code']]}-{row['content']}-{row['prog']}-{row['batch']}"


def main(sem):
    src = DS / f'{sem}-BTECH-CSE+IT-DATASTORE.csv'
    orig = src.with_suffix('.orig.csv')
    if not orig.exists():
        shutil.copy(src, orig)
    rows = list(csv.DictReader(open(orig, encoding='utf-8')))
    m, tg = mapping(sem), tags()
    miss, out, seen = [], [], set()
    for r in rows:
        k = (r['Folder Path'], r['Name'])
        p = m[k].pop(0) if m.get(k) else None
        if not p:
            miss.append(k)
            continue
        name = proposed_name(sem, p, tg)
        key = (p['nfolder'], name)
        if key in seen:
            sys.exit(f'duplicate proposed name: {key}')
        seen.add(key)
        out.append({**r, 'Proposed Folder Path': p['nfolder'], 'Proposed Name': name,
                    'Action': p['action'], 'Reason': p['reason']})
    if miss:
        sys.exit('rows with no mapping:\n' + '\n'.join(map(str, miss)))
    left = [k for k, v in m.items() if v]
    if left:
        sys.exit('mapping rows with no CSV row:\n' + '\n'.join(map(str, left)))
    with open(src, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f'{src.name}: {len(out)} rows proposed')


if __name__ == '__main__':
    main(sys.argv[1])
