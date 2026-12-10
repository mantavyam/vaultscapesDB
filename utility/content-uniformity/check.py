"""Verify a rebuilt semester against its committed version and its Drive CSV.

    python3 check.py sem-1

1. Link preservation: every Drive id / YouTube / web / asset link on a page at
   git HEAD must be on the working-tree page, or on another page of the same
   semester (reported as moved), or listed in that page's "drop" override.
2. Drive coverage: every CSV row (not marked private, source or duplicate) is linked somewhere.
3. GitBook syntax: balanced <details>/<summary>, {% embed/file/hint %} blocks,
   and table rows with a consistent column count.
Exit code 1 on any failure.
"""
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from links import extract, keyset, drive_id  # noqa: E402
from build import SEMCODE, DS  # noqa: E402


BASE = 'HEAD'


def head(path):
    r = subprocess.run(['git', 'show', f'{BASE}:{path}'], cwd=ROOT, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ''


def syntax(text):
    errs = []
    for a, b in (('<details>', '</details>'), ('<summary>', '</summary>')):
        if text.count(a) != text.count(b):
            errs.append(f'{a} {text.count(a)} vs {b} {text.count(b)}')
    for tag in ('hint', 'tabs', 'tab', 'code'):
        o = len(re.findall(r'{%\s*' + tag + r'\b', text))
        c = len(re.findall(r'{%\s*end' + tag + r'\s*%}', text))
        if o != c:
            errs.append(f'{tag}: {o} open vs {c} end')
    rows = None
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith('|'):
            cols = len(re.split(r'(?<!\\)\|', line)) - 2
            if rows is None:
                rows = cols
            elif cols != rows:
                errs.append(f'line {n}: {cols} columns, table has {rows}')
        else:
            rows = None
    return errs


def main(sem):
    cfg = json.load(open(HERE / 'pages' / f'{sem}.json', encoding='utf-8'))
    global BASE
    BASE = cfg.get('base', 'HEAD')
    drops = {f'{sem}/{c["path"]}': set(c.get('drop', [])) for c in cfg['pages'] + ([cfg['readme']] if cfg.get('readme') else [])}
    pages = sorted(str(p.relative_to(ROOT)) for p in (ROOT / sem).rglob('*.md') if p.name != 'SUMMARY.md')
    new = {p: keyset(extract((ROOT / p).read_text(encoding='utf-8'))) for p in pages}
    union = set().union(*new.values())
    bad = 0
    csvp = DS / f'{SEMCODE[sem]}-BTECH-CSE+IT-DATASTORE.csv'
    rows = list(csv.DictReader(open(csvp, encoding='utf-8'))) if csvp.exists() else []
    # rows the CSV marks private / HTML source / duplicate, or moves to another semester, leave pages on purpose
    unlinked = {'drive:' + (drive_id(r['Downloadable Link']) or drive_id(r['Original Link']))
                for r in rows if r.get('Action') in ('private', 'source', 'duplicate')
                or r.get('Proposed Folder Path', '').startswith('../')}
    for p in pages:
        old = keyset(extract(head(p)))
        lost = old - new[p] - drops.get(p, set()) - unlinked
        moved = {k for k in lost if k in union}
        gone = lost - moved
        err = syntax((ROOT / p).read_text(encoding='utf-8'))
        flag = 'FAIL' if gone or err else 'ok'
        print(f'{flag:4} {p:36} old={len(old):3} new={len(new[p]):3} moved={len(moved):2} added={len(new[p] - old):3}')
        for k in sorted(gone):
            print('       LOST', k)
        for e in err:
            print('       SYNTAX', e)
        bad += bool(gone or err)
    if csvp.exists():
        miss = []
        for r in rows:
            if r.get('Action') in ('private', 'source', 'duplicate') or r.get('Proposed Folder Path', '').startswith('../'):
                continue
            i = drive_id(r['Downloadable Link']) or drive_id(r['Original Link'])
            if 'drive:' + i not in union:
                miss.append(f"{r['Folder Path']}/{r['Name']}")
        print(f'CSV coverage: {"all linked" if not miss else str(len(miss)) + " not linked"}')
        for x in miss:
            print('       UNLINKED', x)
        bad += bool(miss)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main(sys.argv[1])
