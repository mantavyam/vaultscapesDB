#!/usr/bin/env python3
"""Apply the Drive rename plan (Proposed Folder Path + Proposed Name in the semester CSVs)
to the LOCAL mirror of the Drive, DATASTORE/BTECH-VAULTSCAPES/drive/BTECH-IT-2023-27/<YxSy>/.

    python3 utility/content-uniformity/local_rename.py Y3S6 Y4S7          # dry run: prints the plan
    python3 utility/content-uniformity/local_rename.py Y3S6 Y4S7 --apply  # moves the files
    python3 utility/content-uniformity/local_rename.py --undo <log.csv>   # puts them back

Each applied run writes DATASTORE/BTECH-VAULTSCAPES/local-rename-<stamp>.csv: semester, original
Drive link, old local path, new local path. That log is also the list to use when re-uploading
the renamed files instead of renaming on Drive (new links go back into the CSV for each Drive id).

Matching a CSV row to a local file: same folder, same name (the Drive export writes ' as _),
any extension. Only when one name has several local files: a Google Docs/Slides/Sheets row takes the
.docx/.pptx/.xlsx export, a row whose proposed name says HTML takes the .html, any other row the
remaining file. Files already renamed are recognised and skipped, so the script can be re-run.
Folders left empty by the moves are removed.
"""
import csv
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DS = ROOT / 'DATASTORE' / 'BTECH-VAULTSCAPES'
MIRROR = DS / 'drive' / 'BTECH-IT-2023-27'
EXPORTS = {'.docx', '.pptx', '.xlsx', '.doc', '.ppt', '.xls'}


def norm(name):
    return name.replace("'", '_').replace('/', '_').strip()


def plan(sem):
    rows = list(csv.DictReader(open(DS / f'{sem}-BTECH-CSE+IT-DATASTORE.csv', encoding='utf-8')))
    base = MIRROR / sem
    files = defaultdict(list)                       # (folder, stem) -> [Path]
    for dp, _, fs in os.walk(base):
        rel = os.path.relpath(dp, base)
        for f in fs:
            p = Path(dp) / f
            files[('' if rel == '.' else rel, norm(p.stem))].append(p)
    taken, moves, missing, done = set(), [], [], []
    for r in rows:
        if not r.get('Proposed Name'):
            continue
        doc = 'docs.google.com' in r['Original Link']
        html = 'HTML' in r['Proposed Name'].split('-')
        new_dir = (base / r['Proposed Folder Path']).resolve() if r['Proposed Folder Path'] else base
        cands = [p for p in files.get((r['Folder Path'], norm(r['Name'])), []) if p not in taken]
        if len(cands) == 1:
            pick = cands
        elif doc:
            pick = [p for p in cands if p.suffix.lower() in EXPORTS]
        elif html:
            pick = [p for p in cands if p.suffix.lower() == '.html']
        else:
            pick = [p for p in cands if p.suffix.lower() not in EXPORTS | {'.html'}] or \
                   [p for p in cands if p.suffix.lower() not in EXPORTS]
        if not pick:
            # already renamed by an earlier run?
            old = [p for p in new_dir.glob(f"{r['Proposed Name']}.*")] if new_dir.exists() else []
            (done if old else missing).append(r)
            continue
        src = pick[0]
        taken.add(src)
        dst = new_dir / (r['Proposed Name'] + src.suffix)
        if src.resolve() == dst.resolve():
            done.append(r)
            continue
        moves.append((r, src, dst))
    return moves, missing, done


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--undo' in sys.argv:
        log = list(csv.DictReader(open(args[0], encoding='utf-8')))
        for row in reversed(log):
            new, old = MIRROR / row['new_path'], MIRROR / row['old_path']
            if new.exists() and not old.exists():
                old.parent.mkdir(parents=True, exist_ok=True)
                new.rename(old)
        print(f'undone: {len(log)} files')
        return
    apply = '--apply' in sys.argv
    log = []
    for sem in args:
        moves, missing, done = plan(sem)
        targets = defaultdict(list)
        for _, _, dst in moves:
            targets[dst].append(dst)
        clash = [d for d, v in targets.items() if len(v) > 1] + \
                [d for _, src, d in moves if d.exists() and d.resolve() != src.resolve()]
        print(f'== {sem}: {len(moves)} to move, {len(done)} already done, {len(missing)} not in the mirror, '
              f'{len(clash)} name clashes')
        for r in missing:
            print(f"   not local: {r['Folder Path']}/{r['Name']}  ({r.get('Reason') or r['Action']})")
        for d in clash:
            print(f'   CLASH: {d.relative_to(MIRROR)}')
        if clash:
            print('   nothing moved for this semester; fix the clashes first')
            continue
        for r, src, dst in moves:
            if not apply:
                print(f'   {src.relative_to(MIRROR)}  ->  {dst.relative_to(MIRROR)}')
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            src.rename(dst)
            log.append({'semester': sem, 'original_link': r['Original Link'], 'action': r['Action'],
                        'old_path': str(src.relative_to(MIRROR)), 'new_path': str(dst.relative_to(MIRROR))})
        if apply:
            for dp, _, _ in sorted(os.walk(MIRROR / sem), key=lambda x: -len(x[0])):   # deepest first
                d = Path(dp)
                if d != MIRROR / sem and not any(x.name != '.DS_Store' for x in d.iterdir()):
                    for x in d.iterdir():
                        x.unlink()
                    d.rmdir()
    if apply and log:
        out = DS / f'local-rename-{time.strftime("%Y%m%d-%H%M%S")}.csv'
        with open(out, 'w', newline='', encoding='utf-8') as fh:
            w = csv.DictWriter(fh, fieldnames=list(log[0]))
            w.writeheader()
            w.writerows(log)
        print(f'moved {len(log)} files; log: {out.relative_to(ROOT)}')
    elif not apply:
        print('dry run: add --apply to move the files')


if __name__ == '__main__':
    main()
