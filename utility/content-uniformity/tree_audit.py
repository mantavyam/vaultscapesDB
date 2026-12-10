"""Compare the topic trees a page had at its base commit with syllabus/sem-N/<code>.md.

    python3 tree_audit.py sem-3

Per module: bullet count and depth, old vs new. Flags modules where the old page had
more topics or deeper nesting, so the hand-written detail can be merged, not lost.
"""
import json, re, subprocess, sys, html
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
LINK = re.compile(r'\]\(|https?://|{%|<a |<img|<figure')


def bullets(body):
    """(depth, text) per topic line. Handles nested lists, plain-text parent lines with
    bullets under them, and '\\-- child' / '\\---- grandchild' continuation lines."""
    out, plain, last = [], False, 0
    body = re.sub(r'```.*?```', '', body, flags=re.S)          # code is not a topic
    body = re.sub(r'\{% (tabs|tab |endtab|endtabs|code|endcode)[^%]*%\}', '', body)
    for l in body.replace('\\\n', '\n').splitlines():
        if not l.strip() or LINK.search(l) or l.strip() in ('***', '---'):
            continue
        d = re.match(r'^\s*\\?(-{2,})\s*(.*)', l)
        m = re.match(r'^(\s*)([*\-+]|\d+\.)\s+(.*)', l)
        if d:
            out.append((last + len(d.group(1)) // 2, d.group(2)))
        elif m:
            last = len(m.group(1).expandtabs(4)) // 2 + (1 if plain else 0)
            out.append((last, m.group(3)))
        elif not l.lstrip().startswith(('<', '#', '|', '>')):
            plain, last = True, 0
            out.append((0, l.strip()))
    out = [(dp, html.unescape(re.sub(r'\\$', '', t)).strip()) for dp, t in out]
    # a single wrapper bullet such as "**MODULE 1 - STRUCTURED SYLLABUS**" is a heading, not a topic
    if len(out) > 1 and re.search(r'structured[ -]syllabus', out[0][1], re.I) and all(dp > out[0][0] for dp, _ in out[1:]):
        out = [(dp - 1, t) for dp, t in out[1:]]
    return out


def old_trees(text):
    t = {}
    for m in re.finditer(r'<summary>(.*?)</summary>(.*?)</details>', text, re.S):
        r = re.match(r'\s*(?:<[^>]+>)*\s*M(I{1,3}|IV|V|VI):', m.group(1))
        if r:   # Roman module labels ("MIII: ...")
            t['M' + str({'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6}[r.group(1)])] = bullets(m.group(2))
            continue
        k = re.match(r'\s*(?:<[^>]+>)*\s*((?:M|EXPT)[\s-]*\d+)', m.group(1))
        if k:
            t[re.sub(r'(EXPT)(\d)', r'\1-\2', re.sub(r'[\s-]+', '-', k.group(1)).replace('M-', 'M'))] = bullets(m.group(2))
    return t


def new_trees(path):
    t, cur = {}, None
    if not path.exists():
        return t
    for l in path.read_text().splitlines():
        h = re.match(r'^## ((?:M|EXPT-)\d+):', l)
        if h:
            cur = h.group(1); t[cur] = []
        elif cur:
            t[cur] += bullets(re.sub(r' :: .*$', '', l))   # bilingual trees: audit the French side
    return t


def main(sem):
    cfg = json.load(open(HERE / 'pages' / f'{sem}.json'))
    base = cfg.get('base', 'HEAD')
    for p in cfg['pages']:
        if p.get('verbatim'):
            continue
        old = subprocess.run(['git', 'show', f'{base}:{sem}/{p["path"]}'], cwd=ROOT,
                             capture_output=True, text=True).stdout
        o = old_trees(old)
        n = new_trees(HERE / 'syllabus' / sem / f'{p["code"].lower()}.md')
        rich = []
        for k, ob in o.items():
            nb = n.get(k, [])
            od = max([d for d, _ in ob], default=-1); nd = max([d for d, _ in nb], default=-1)
            if len(ob) > len(nb) or od > nd:
                rich.append(f'{k}: old {len(ob)} topics/depth {od + 1} vs new {len(nb)}/{nd + 1}')
        if '--dump' in sys.argv and rich:
            for k, ob in o.items():
                print(f'  [{k}]'); print('\n'.join('    ' + '  ' * dp + '- ' + t for dp, t in ob))
        tag = 'MERGE' if rich else 'ok'
        print(f'{tag:5} {p["code"]:7} ' + ('; '.join(rich) if rich else f'old modules {len(o)}'))


if __name__ == '__main__':
    main(sys.argv[1])
