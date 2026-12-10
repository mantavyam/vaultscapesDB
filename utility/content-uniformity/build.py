"""Rebuild a semester's GitBook pages in the uniform template.

    python3 build.py sem-1            # write pages
    python3 build.py sem-1 --dry      # report only

Inputs (all in this folder unless noted):
  pages/<sem>.json        page list, per-page overrides
  syllabus/<sem>/<code>.md   module / experiment topic trees
  tags.tsv                code -> short tag, full course name
  DATASTORE/BTECH-VAULTSCAPES/<YxSy>-BTECH-CSE+IT-DATASTORE.csv  (with Proposed Name, from propose.py)

Each page is rebuilt from its committed version (git HEAD), so reruns are
idempotent. Every Drive file id and every external URL on the old page must
appear on the new one (or be listed in the page's "drop" override);
check.py verifies this.
"""
import csv
import json
import re
import subprocess
import sys
from collections import OrderedDict
from pathlib import Path

HERE = Path(__file__).parent
# CSV Actions whose files are renamed but never linked: personal files, HTML sources of linked PDFs, exact duplicates
NOT_LINKED = ('private', 'source', 'duplicate')
ROOT = HERE.parents[1]
DS = ROOT / 'DATASTORE' / 'BTECH-VAULTSCAPES'
sys.path.insert(0, str(HERE))
from links import extract, drive_id, norm, keyset  # noqa: E402
from labels import short as short_label, batch as label_batch  # noqa: E402

SEMCODE = {'sem-1': 'Y1S1', 'sem-2': 'Y1S2', 'sem-3': 'Y2S3', 'sem-4': 'Y2S4',
           'sem-5': 'Y3S5', 'sem-6': 'Y3S6', 'sem-7': 'Y4S7', 'sem-8': 'Y4S8'}

FOOTER = '''***

{% embed url="https://play.google.com/store/apps/details?id=com.mantavyam.vaultscapes&pcampaignid=web_share" %}
Daily tech news, AI breakthroughs and trending repos, with every note here available offline. Install it and carry your semester in your pocket →
{% endembed %}

{% embed url="https://discord.com/invite/AQ7PNzdCnC" %}
Stuck on a topic, hunting for a hackathon team or pitching a startup idea? Your seniors and batchmates are already talking. Jump in →
{% endembed %}

{% embed url="https://mantavyam.notion.site/18152f7cde8880d699a5f2e65f87374e" %}
Get Credited for sharing your Knowledge Source with your Peers
{% endembed %}

{% embed url="https://mantavyam.notion.site/17e52f7cde8880e0987fd06d33ef6019" %}
Submit Feedback or Report Broken Links/Incorrect Content
{% endembed %}
'''

CONTRIBUTE = '''{% hint style="info" %}
Nothing here yet. Share your notes, slides or question papers through the [Vaultscapes app](https://play.google.com/store/apps/details?id=com.mantavyam.vaultscapes) or the [contribution form](https://mantavyam.notion.site/18152f7cde8880d699a5f2e65f87374e).
{% endhint %}'''

NO_SYLLABUS = '''{% hint style="info" %}
The official syllabus for this course is not in the archive yet. Ask your faculty for the latest copy and share it through the [Vaultscapes app](https://play.google.com/store/apps/details?id=com.mantavyam.vaultscapes).
{% endhint %}'''

SPECIAL = [('tabs', r'{%\s*tabs'), ('stepper', r'{%\s*stepper'), ('columns', r'{%\s*columns'),
           ('code block', r'^```'), ('swagger/openapi', r'{%\s*(swagger|openapi)')]

QD_ORDER = [('qb', 'Question Bank'), ('assignments', 'Assignments'), ('midsem', 'Mid-Sem PYQ'),
            ('endsem', 'End-Sem PYQ'), ('back', 'Back Papers'), ('expected', 'Expected Questions')]


# ---------------------------------------------------------------- inputs

ROMAN = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6}
BASE = 'HEAD'   # set from pages/<sem>.json "base": the commit before the rebuild


def git_head(path):
    r = subprocess.run(['git', 'show', f'{BASE}:{path}'], cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'not in HEAD: {path}')
    return r.stdout


def load_tags():
    t = {}
    for l in open(HERE / 'tags.tsv', encoding='utf-8'):
        if l.strip() and not l.startswith('#'):
            code, tag, official, short = (l.rstrip('\n').split('\t') + ['', '', '', ''])[:4]
            t[code] = (tag, official, short or code)
    return t


def load_csv(sem):
    """Drive rows of this semester, plus rows other semesters' CSVs move into it (`../YxSy/...`)."""
    p = DS / f'{SEMCODE[sem]}-BTECH-CSE+IT-DATASTORE.csv'
    rows = {}
    if p.exists():
        for r in csv.DictReader(open(p, encoding='utf-8')):
            i = drive_id(r['Downloadable Link']) or drive_id(r['Original Link'])
            if i and r.get('Proposed Name'):
                rows[i] = r
    here = f'../{SEMCODE[sem]}/'
    for q in sorted(DS.glob('Y?S?-BTECH-CSE+IT-DATASTORE.csv')):
        if q == p:
            continue
        for r in csv.DictReader(open(q, encoding='utf-8')):
            i = drive_id(r['Downloadable Link']) or drive_id(r['Original Link'])
            if i and r.get('Proposed Name') and r.get('Proposed Folder Path', '').startswith(here):
                rows[i] = dict(r, **{'Proposed Folder Path': r['Proposed Folder Path'][len(here):]})
    return rows


def load_tree(sem, code):
    """-> OrderedDict key -> {'title', 'tree'}; key is 'M1' or 'EXPT-1'."""
    p = HERE / 'syllabus' / sem / f'{code.lower()}.md'
    mods = OrderedDict()
    if not p.exists():
        return mods
    cur, part = None, None
    for line in p.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^## (M\d+|EXPT-\d+): (.+)$', line)
        if line.startswith('# '):                 # lab in parts, each numbered from EXPT-1
            part, cur = line[2:].strip(), None
        elif m:
            cur = f'{part}/{m.group(1)}' if part else m.group(1)
            mods[cur] = {'title': m.group(2), 'tree': [], 'label': m.group(1), 'part': part}
        elif cur and line.strip():
            mods[cur]['tree'].append(line)
    for v in mods.values():                       # bilingual tree: "Français :: English"
        if ' :: ' in v['title']:
            fr, en = v['title'].split(' :: ', 1)
            v['title'] = f'{fr} ({en})'
        if any(' :: ' in l for l in v['tree']):
            v['tree'] = bilingual(v['tree'])
    return mods


def bilingual(lines):
    """French topic tree with English translations -> two-column table, nesting shown as • / ◦ / ▪ with indents."""
    out = ['| Français | English |', '| --- | --- |']
    for l in lines:
        depth = (len(l) - len(l.lstrip())) // 2
        fr, _, en = re.sub(r'^\s*[*-]\s+', '', l).partition(' :: ')
        fr, en = (x.strip().replace('|', '\\|') for x in (fr, en or fr))
        pad = '&nbsp;' * 4 * depth + '•◦▪'[min(depth, 2)] + ' '
        out.append(f'| {pad}{fr} | {pad}{en} |')
    return out


# ---------------------------------------------------------------- classify

def csv_bucket(content):
    """Bucket for a Drive file from its proposed content part."""
    c = content
    m = re.match(r'^(M\d+)(?:\+M\d+)?-Notes', c)
    if m or 'Notes' in c.split('-')[:2] or c.startswith('Notes'):
        return ('notes', None)
    if c.startswith('MidSem-PYQ'):
        return ('midsem', None)
    if c.startswith('EndSem-PYQ'):
        return ('endsem', None)
    if c.startswith('Back-PYQ'):
        return ('back', None)
    if c.startswith('Assignment'):
        return ('assignments', None)
    if c.startswith('Expected'):
        return ('expected', None)
    if c.startswith(('Question-Bank', 'C-Programs', 'Practice-Questions')):
        return ('qb', None)
    if c.startswith('Syllabus'):
        return ('syllabus', None)
    m = re.match(r'^(M\d+)-', c)
    if m:
        return ('module', m.group(1))
    m = re.match(r'^(?:EXPT|Lab)-(\d+)', c)
    if m:
        return ('module', f'EXPT-{m.group(1)}')
    return ('general', None)


def page_bucket(it, cfg):
    h2 = it['h2'].lower().rstrip(':*\\ ')
    h3 = it['h3'].lower()
    lab = it['label'].lower()
    if it['kind'] == 'footer':
        return ('drop', None)
    if h2 == 'tools at a glance':
        return ('general', None)
    if h2 in ('external sources',) or h3.startswith('reference') or it['h2'] == '' and it['h3'].lower().startswith('reference'):
        return ('external', None)
    if h2 == 'syllabus':
        if it['kind'] == 'asset':
            return ('syllabus_asset', None)
        return ('syllabus', None) if it['kind'] == 'drive' else ('external', None)
    if it['module']:
        mm = cfg.get('module_map', {}).get(it['module'])
        if mm:
            return ('module', mm)
        m = re.match(r'^(?:M|Module\s*)(\d+)\b', it['module'])
        if m:
            return ('module', f'M{m.group(1)}')
        m = re.match(r'^(?:M|Module\s*)(I{1,3}|IV|V|VI)\b', it['module'])   # Roman: "MIII: Pushdown Automata"
        if m:
            return ('module', f'M{ROMAN[m.group(1)]}')
        m = re.match(r'^(?:EXPT|LAB)\s*-?\s*(\d+)\b', it['module'], re.I)   # "EXPT1", "LAB 12: ..."
        if m:
            return ('module', f'EXPT-{m.group(1)}')
        return ('general', None)
    if h2.startswith('resources') or h2.startswith('experiments'):
        return ('general', None)
    if h2 == 'notes':
        return ('notes', None)
    if h2.startswith('assignment') or h2 == 'back assignment':
        return ('assignments', None)
    if h2 == 'back question papers':
        return ('back', None)
    if h2.startswith('question') or h2.startswith('previous year'):
        if it['kind'] == 'asset':
            return ('qb', None)
        if 'assignment' in h3 or 'assignment' in lab:
            return ('assignments', None)
        if 'expected' in h3:
            return ('expected', None)
        if 'back' in h3 or 'back' in lab:
            return ('back', None)
        if 'previous' in h3 or 'pyq' in h3 or 'pyq' in lab or 'sem' in h3:
            return ('midsem', None) if 'mid' in lab or 'mid' in h3 else ('endsem', None)
        return ('qb', None)
    return ('general', None)


# ---------------------------------------------------------------- items

def make_item(it, csvrow):
    url = it['url']
    if it['kind'] == 'drive':
        i = it['id']
        native = 'docs.google.com' in url
        view = url if native else f'https://drive.google.com/file/d/{i}/view?usp=drivesdk'
        dl = None if native else f'https://drive.google.com/uc?export=download&id={i}'
        label = csvrow['Proposed Name'] if csvrow else it['label']
        return {'key': 'drive:' + i, 'type': 'file', 'label': label, 'view': view, 'dl': dl}
    if it['kind'] == 'youtube':
        return {'key': 'youtube:' + url.split('?si=')[0].rstrip('/'), 'type': 'video', 'label': it['label'], 'url': url}
    if it['kind'] == 'asset':
        return {'key': 'asset:' + url, 'type': 'asset', 'label': it['label'], 'url': url}
    return {'key': 'web:' + url.split('?si=')[0].rstrip('/'), 'type': 'web', 'label': it['label'], 'url': url}


def looks_like_url(s):
    return not s or s.startswith('http') or s.startswith('www.') or re.fullmatch(r'[\W_]*', s) is not None


def guess_label(text, line_no, url):
    """For a bare URL, use the nearest plain-text line above it as the label."""
    lines = text.splitlines()
    own = lines[line_no - 1].strip() if 0 < line_no <= len(lines) else ''
    if own.startswith('|'):
        # markdown table row: the first cell names the link (e.g. | Water Chemistry | [url](url) |)
        first = next((c.strip() for c in own.strip('|').split('|') if c.strip()), '')
        if first and 'http' not in first and not set(first) <= set('-: '):
            return re.sub(r'[*_]', '', first)
    for j in range(line_no - 2, max(line_no - 6, -1), -1):
        s = lines[j].strip()
        if not s or s.startswith('{%') or s.startswith('<') or s == '***':
            continue
        if s.startswith('#'):
            break
        s = re.sub(r'^URL:\s*', '', s)
        if 'http' in s:
            continue
        s = re.sub(r'[*_#>]', '', s).replace('\\', '').strip()
        s = re.sub(r'^Ref:\s*', '', s)
        if s:
            return s
        break
    host = re.sub(r'^https?://(www\.)?', '', url).split('/')[0]
    tail = url.rstrip('/').split('/')[-1]
    tail = re.sub(r'\.(pdf|htm|html|php)$', '', tail.split('?')[0])
    return f'{host}: {tail}'[:80]


# ---------------------------------------------------------------- render

def cell(s):
    s = re.sub(r'\s+', ' ', s or '').strip()
    return s.replace('|', '\\|').replace('[', '\\[').replace(']', '\\]')


def link_list(title, rows):
    out = [f'**{title}**', ''] if title else []
    return out + [f'* {r}' for r in rows] + ['']


def display(items, ctx=None):
    """key -> short label (labels.py). Labels that collide in one list get told apart:
    Google Doc copy first, then batch."""
    lab = {x['key']: short_label(x['label'], ctx) for x in items}
    doc = lambda x: 'docs.google' in (x.get('view') or '') or '-Doc-' in x['label'] or x['label'].endswith('-Doc')
    for extra in (lambda x: 'Doc' if doc(x) else None, lambda x: label_batch(x['label'])):
        groups = {}
        for x in items:
            groups.setdefault(lab[x['key']], []).append(x)
        for group in groups.values():
            tags = [extra(x) for x in group]
            if len(group) > 1 and len(set(tags)) > 1:          # only a difference tells them apart
                for x, e in zip(group, tags):
                    if e and e not in lab[x['key']]:
                        lab[x['key']] += f' · {e}'
    return lab


def raw_tables(md):
    """Hand-written View/Download tables in config blocks -> the same numbered link list.
    Tables inside {% tabs %} are GitBook special content and stay as written."""
    out, rows, in_tabs = [], [], False

    def label(t):
        t = re.sub(r'\\([\[\]_|])', r'\1', t).strip()
        t = re.sub(r'^C\d+-', '', t)
        t = re.sub(r'\s*(?:-\s*www\.vaultscapes\.in|[-_]\s*Scaler Topics)$', '', t)
        t = re.sub(r'\s*_\s+', ': ', t).replace('_', '').strip(' -')
        return ' '.join(w[:1].upper() + w[1:] if w.islower() else w for w in t.split(' '))

    def flush():
        links = []
        for r in rows[2:]:
            cells = [c.strip() for c in r.strip().strip('|').split('|')]
            url = next((m.group(1) for c in cells[1:] for m in [re.search(r'\]\((https?://[^)]+)\)', c)] if m), None)
            if url:
                links.append(f'[{esc(label(cells[0]))}]({url})')
        out.extend(numbered(links)[:-1] if links and len(links) == len(rows) - 2 else rows)
        rows.clear()
    for line in md.split('\n'):
        if '{% tabs %}' in line:
            in_tabs = True
        if '{% endtabs %}' in line:
            in_tabs = False
        if line.startswith('|') and not in_tabs:
            rows.append(line)
            continue
        if rows:
            flush()
        out.append(line)
    if rows:
        flush()
    return '\n'.join(out)


def marks(items, ctx=None):
    """Credited items get \\*, \\*\\*, … after their label; returns (label_fn, footnote lines).
    label_fn gives the escaped short label, ready for link text."""
    order = []
    for x in items:
        if x.get('credit') and x['credit'] not in order:
            order.append(x['credit'])
    star = {c: '\\*' * (i + 1) for i, c in enumerate(order)}
    disp = display(items, ctx)

    def lab(x):
        return esc(disp.get(x['key']) or short_label(x['label'], ctx)) + (f' {star[x["credit"]]}' if x.get('credit') else '')
    # each credit names exactly the files that person shared, so it never reads as covering the whole list
    notes = [f'> {star[c]}{re.sub(r"^(?:\\\\?\\*)+\\s*", "", c).rstrip(". ")}, shared: '
             + ', '.join(esc(disp[x['key']]) for x in items if x.get('credit') == c) for c in order]
    return lab, [y for n in notes for y in (n, '')]   # one blockquote per credit


def numbered(rows):
    return [f'{i}. {r}' for i, r in enumerate(rows, 1)] + ['']


def table(items, lab=None, ctx=None):
    """One numbered line per file: the short label links to the file (Drive viewer, which has
    its own download button), so each line reads on one line on a phone.
    With `lab` (from a marks() over a wider list) items get its stars and no footnote here."""
    lab, foot = (lab, []) if lab else marks(items, ctx)
    out = [assets([x for x in items if x['type'] == 'asset'])] if any(x['type'] == 'asset' for x in items) else []
    rows = [f'[{lab(x)}]({x["view"]})' for x in items if x['type'] == 'file']
    rows += [f'[{lab(x)}]({x["url"]})' for x in items if x['type'] in ('video', 'web')]
    if rows:
        out += numbered(rows)
    return '\n'.join(out + foot)


def notes_table(items, ctx=None):
    """Notes list: the PDF on Drive, with its web page (if any) as a nested line."""
    lab, foot = marks(items, ctx)
    files = [x for x in items if x['type'] == 'file']
    rest = [x for x in items if x['type'] != 'file']
    out = []
    for n, x in enumerate(files, 1):
        out.append(f'{n}. [{lab(x)}]({x["view"] or x.get("web")})')
        if x.get('web') and x['view']:
            out.append(f'   1. [Read On The Web]({x["web"]})')
    if files:
        out.append('')
    if rest:
        out.append(table(rest, lab))
    return '\n'.join(out + foot)


def embeds(items):
    """External Sources: every link as a GitBook embed, captioned with its label."""
    out = [assets([x for x in items if x['type'] == 'asset'])] if any(x['type'] == 'asset' for x in items) else []
    for x in items:
        if x['type'] == 'asset':
            continue
        url = x.get('view') or x.get('url')
        out += [f'{{% embed url="{url}" %}}', re.sub(r'\s+', ' ', x['label']).strip(), '{% endembed %}', '']
    return '\n'.join(out)


def esc(s):
    return re.sub(r'\s+', ' ', s or '').strip().replace('[', '\\[').replace(']', '\\]')


def assets(items):
    out = []
    for x in items:
        if x['type'] == 'asset' and re.search(r'\.(png|jpe?g|gif|webp)$', x['url'], re.I):
            out.append(f'<figure><img src="{x["url"]}" alt="{x["label"]}"><figcaption>{x["label"]}</figcaption></figure>')
            out.append('')
        elif x['type'] == 'asset':
            cap = x['label']
            out.append(f'{{% file src="{x["url"]}" %}}' + (f'\n{cap}\n{{% endfile %}}' if cap else ''))
            out.append('')
    return '\n'.join(out) + ('\n' if out else '')


def credits_md(lines):
    return '\n'.join(f'> {l}\n' for l in lines)


def raw_md(m, bucket):
    out = []
    for r in m['raw']:
        if r['bucket'] == bucket:
            if r['heading']:
                out += [f'### {r["heading"]}', '']
            out += [raw_tables(r['text']), '']
    return out


def render_subject(m):
    o = []
    if m['official']:
        d = m['official']
        o += ['---', f'description: "{d}"' if ':' in d else f'description: {d}', '---', '']
    o += [f'# {m["code"]} / {m["title"]}', '']
    if m.get('hint'):
        o += [m['hint'], '']
    o += ['## Syllabus', '']
    if m['syllabus_asset']:
        o += [assets(m['syllabus_asset'])]
    elif not any(x['label'].split('-')[3:4] == ['Syllabus'] for x in m['b']['syllabus']):
        o += [NO_SYLLABUS, '']     # only when no official syllabus file is linked either
    if m['b']['syllabus']:
        o += [table(m['b']['syllabus'])]
    o += raw_md(m, 'syllabus')

    o += ['## Experiments' if m['kind'] == 'lab' else '## Resources', '']
    any_res = bool(m['b']['general']) or any(v['items'] or v['tree'] for v in m['modules'].values())
    if not any_res:
        o += [CONTRIBUTE, '']
    if m['b']['general']:
        o += [table(m['b']['general'])]
    o += raw_md(m, 'resources')
    # module files: one credit footnote after all modules, not one per dropdown
    mod_lab, mod_foot = marks([x for v in m['modules'].values() for x in v['items']], 'module')
    part = None
    for k, v in m['modules'].items():
        if v.get('part') and v['part'] != part:
            part = v['part']
            o += [f'### {part}', '']
        o += ['<details>', '', f'<summary>{v.get("label", k)}: {v["title"]}</summary>', '']
        if v['tree']:
            o += v['tree'] + ['']
        if m['module_text'].get(k):
            o += [m['module_text'][k], '']
        if v['items']:
            if v['tree']:
                o += ['***', '']
            o += [table(v['items'], mod_lab)]
        o += ['</details>', '']
    o += mod_foot
    o += raw_md(m, 'resources_end')
    if m['credits'].get('resources'):
        o += [credits_md(m['credits']['resources'])]

    if m['kind'] != 'lab' or m['b']['notes']:
        o += ['## Notes', '']
        o += [notes_table(m['b']['notes'])] if m['b']['notes'] else ([] if raw_md(m, 'notes') else [CONTRIBUTE, ''])
        if m['credits'].get('notes'):
            o += [credits_md(m['credits']['notes'])]
        o += raw_md(m, 'notes')

    qd = [(k, t) for k, t in QD_ORDER if m['b'][k]]
    qd_raw = raw_md(m, 'qd')
    if m['kind'] != 'lab' or qd or qd_raw:
        o += ['## Question Directory', '']
        if not qd and not qd_raw:
            o += [CONTRIBUTE, '']
        for k, t in qd:
            o += [f'### {t}', '']
            o += [table(m['b'][k])]
            if m['credits'].get(k):
                o += [credits_md(m['credits'][k])]
            o += raw_md(m, k)
        o += qd_raw

    ext_raw = raw_md(m, 'external')
    if m['b']['external'] or ext_raw:
        o += ['## External Sources', '']
        o += [embeds(m['b']['external'])] if m['b']['external'] else []
        o += ext_raw
    o += [FOOTER]
    return re.sub(r'\n{3,}', '\n\n', '\n'.join(o)).rstrip() + '\n'


BANNER = '''{% hint style="info" icon="arrow-up-from-bracket" %}
### "Become the Senior you needed, when you were a Junior"

#### _"This archive survives on student collaboration, not algorithms. Don't let it freeze in time — contribute your Endsem Exam Papers."_

* "You found what you needed here because someone took the time to share. Pass the help forward."
* "The best way to thank the seniors who helped you is to **be that senior for someone else**."

<p align="center"><a href="https://play.google.com/store/apps/details?id=com.mantavyam.vaultscapes" class="button primary">Share via App</a><a href="https://mantavyam.notion.site/18152f7cde8880d699a5f2e65f87374e?pvs=105" class="button secondary">Share via Form</a></p>
{% endhint %}'''


def section(text, name):
    """Raw body of the first heading (any level) called `name`, up to the next heading of same or higher level."""
    m = re.search(r'^(#{1,4}) ' + re.escape(name) + r'(?:\s*<a [^>]*></a>)?\s*$', text, re.M)
    if not m:
        return ''
    rest = text[m.end():]
    e = re.search(r'^#{1,6} ', rest, re.M)
    return rest[:e.start() if e else len(rest)].strip()


def build_readme(sem, cfg, models, csvrows, owner=None):
    path = f'{sem}/{cfg["path"]}'
    text = git_head(path)
    fm = re.match(r'^---\n.*?\n---\n', text, re.S)
    agg = {k: [] for k in ('notes', 'assignments', 'midsem', 'endsem', 'back')}
    seen = set()
    for m in models:
        for k in agg:
            for x in m['b'][k]:
                if x['type'] == 'file' and x['key'] not in seen:
                    seen.add(x['key'])
                    agg[k].append(x)
    leftovers, other, semwide = [], [], []
    owner = owner or {}

    def unowned(i):
        row = csvrows.get(i)
        return (row and row.get('Action') not in NOT_LINKED and not row['Proposed Folder Path'].startswith('../')
                and row['Proposed Name'].split('-')[1] not in owner)

    def side(i, it=None):
        row = csvrows[i]
        item = make_item(it or {'kind': 'drive', 'id': i, 'url': row['Original Link'], 'label': ''}, row)
        seen.add(item['key'])
        (semwide if row['Proposed Name'].split('-')[1] == 'ALL' else other).append(item)
    drop = set(cfg.get('drop', []))
    for it in extract(text):
        if it['kind'] != 'drive' or ('drive:' + it['id']) in seen or ('drive:' + it['id']) in drop:
            continue
        row = csvrows.get(it['id']) or {}
        if row.get('Action') in NOT_LINKED or row.get('Proposed Folder Path', '').startswith('../'):
            continue                                   # never linked, or belongs to another semester
        if unowned(it['id']):
            side(it['id'], it)
            continue
        b, _ = page_bucket(it, {})
        item = make_item(it, csvrows.get(it['id']))
        if b in agg:
            seen.add(item['key'])
            agg[b].append(item)
        else:
            leftovers.append((b, it['label']))
    for i in csvrows:
        if ('drive:' + i) not in seen and unowned(i):
            side(i)
    for k in agg:
        agg[k].sort(key=lambda x: natkey(x['label']))
    other.sort(key=lambda x: natkey(x['label']))
    syl = section(text, 'Syllabus')
    sched = section(text, 'Exam Schedule')
    cards = section(text, 'Subject Wise Resources')
    for a, b in cfg.get('replace', []):          # fix known-broken links in the cards table
        cards = cards.replace(a, b)
    o = [fm.group(0) if fm else '', '# Overview', '', BANNER, '',
         '## Syllabus', '', syl or NO_SYLLABUS.replace('this course', 'this semester'), '']
    if semwide:
        o += [table(semwide, ctx='readme'), '']
    if sched:
        o += ['## Exam Schedule', '', sched, '']
    o += ['## Subject Wise Resources', '', cards, '']
    o += ['## Notes', '', notes_table(agg['notes'], 'readme') if agg['notes'] else CONTRIBUTE, '']
    o += ['## Assignments', '', table(agg['assignments'], ctx='readme') if agg['assignments'] else CONTRIBUTE, '']
    o += ['## Previous Year Questions', '']
    for k, t in (('midsem', 'Mid-Sem PYQ'), ('endsem', 'End-Sem PYQ'), ('back', 'Back Papers')):
        if agg[k]:
            o += [f'### {t}', '', table(agg[k], ctx='readme')]
    older_codes = set(cfg.get('older', []))     # this branch's old-curriculum courses with no page
    older = [x for x in other if x['label'].split('-')[1] in older_codes]
    other = [x for x in other if x not in older]
    if older:
        o += ['### Older Syllabus Papers', '', table(older, ctx='readme')]
    if other:
        # papers of other branches: no subject page, listed here only
        o += ['### Other Branches', '', table(other, ctx='readme')]
    o += [FOOTER]
    md = re.sub(r'\n{3,}', '\n\n', '\n'.join(o)).strip() + '\n'
    return path, md, leftovers


# ---------------------------------------------------------------- build

BUCKETS = ['syllabus', 'general', 'notes', 'qb', 'assignments', 'midsem', 'endsem', 'back',
           'expected', 'external']


def credit_lines(text):
    """Blockquote credit lines, with the bucket of the section they sit in."""
    out = []
    for m in re.finditer(r'^>\s*(.*[Cc]redit.*)$', text, re.M):
        out.append((m.start(), re.sub(r'^\\?\*\s*', '', m.group(1).strip())))
    return out


def build_model(sem, cfg, csvrows, tags, owner):
    path = f'{sem}/{cfg["path"]}'
    # "new": a page that did not exist before this rebuild (e.g. FLU544 in sem 5)
    text = f'# {cfg["code"]}\n' if cfg.get('new') else git_head(path)
    special = [n for n, pat in SPECIAL if re.search(pat, text)]
    if special and not cfg.get('special'):
        raise SystemExit(f'{path}: special content ({", ".join(special)}). Ask the user how to keep it, '
                         'then record the decision as "special" in the page config.')
    code = cfg['code']
    tag, official, short = tags.get(code, ('', '', code))
    m = {'path': path, 'code': code, 'title': cfg.get('title', short), 'official': official, 'kind': cfg.get('kind', 'subject'),
         'hint': cfg.get('hint'), 'syllabus_asset': [], 'b': {k: [] for k in BUCKETS},
         'credits': {}, 'old_keys': set(), 'drop': set(cfg.get('drop', []))}
    m['module_text'] = cfg.get('module_text', {})
    m['raw'] = []
    for r in cfg.get('raw', []):
        body = r.get('text', '')
        if r.get('from_page'):
            src = git_head(f'{sem}/{r["from_page"]}')
            a = src.index(r['start']) + len(r['start'])
            b = src.index(r['end'], a) if r.get('end') else len(src)
            body = src[a:b].strip()
        m['raw'].append({'bucket': r['bucket'], 'heading': r.get('heading', ''), 'text': body})
    rawtext = '\n'.join(x['text'] for x in m['raw'])
    rawkeys = keyset(extract(rawtext))
    if cfg.get('module_bodies'):
        # keep each old module's non-link content (e.g. code solutions) under its new module
        for mm in re.finditer(r'<details>\s*<summary>(.*?)</summary>(.*?)</details>', text, re.S):
            key = page_bucket({'h2': 'resources', 'h3': '', 'label': '', 'kind': 'web',
                               'module': clean(mm.group(1))}, cfg)[1]
            body = '\n'.join(l for l in mm.group(2).strip().splitlines()
                             if not re.match(r'^\s*(\\\[[^\]]*\]\s*)?\[[^\]]*\]\([^)]*\)\s*$', l))
            body = re.sub(r'\n{3,}', '\n\n', body).strip()
            if key and body:
                m['module_text'][key] = (m['module_text'].get(key, '') + '\n\n' + body).strip()
    tree = load_tree(sem, code)
    m['modules'] = OrderedDict((k, {'title': v['title'], 'tree': v['tree'], 'items': [],
                                    'label': v['label'], 'part': v['part']}) for k, v in tree.items())
    seen = set()

    def place(item, bucket, mod):
        if item['key'] in seen or item['key'] in m['drop']:
            return
        if item['key'] in rawkeys or (item.get('url') and item['url'] in rawtext):
            seen.add(item['key'])
            return
        seen.add(item['key'])
        m.setdefault('byk', {})[item['key']] = item
        if bucket == 'syllabus_asset':
            m['syllabus_asset'].append(item)
        elif bucket == 'module':
            if mod not in m['modules']:
                m['modules'][mod] = {'title': cfg.get('module_titles', {}).get(mod, ''), 'tree': [], 'items': []}
            m['modules'][mod]['items'].append(item)
        else:
            m['b'][bucket].append(item)

    items = extract(text)
    # labels for bare URLs
    for it in items:
        if it['kind'] in ('web', 'youtube') and looks_like_url(it['label']):
            it['label'] = guess_label(text, it['line'], it['url'])
    for it in items:
        if it['kind'] == 'footer':
            continue
        item = make_item(it, csvrows.get(it['id']) if it['id'] else None)
        lab = cfg.get('labels', {}).get(it['id'] or it['url'])
        if lab:
            item['label'] = lab
        elif item['type'] == 'file' and looks_like_url(item['label']):
            item['label'] = guess_label(text, it['line'], it['url'])
        if item['label'].count('(') > item['label'].count(')'):
            item['label'] += ')'
        if item['type'] != 'file':
            # tidy hand-typed labels: stray bold markers, trailing colons
            item['label'] = re.sub(r'\s*:\s*$', '', item['label'].replace('**', '')).strip()
        if item['type'] in ('web', 'video') and not item['label']:
            item['label'] = guess_label(text, it['line'], it['url'])
        m['old_keys'].add(item['key'])
        row = csvrows.get(it['id']) if it['id'] else None
        if row:
            if row.get('Action') in NOT_LINKED:
                continue  # personal file, HTML source or duplicate: never linked
            rc = row['Proposed Name'].split('-')[1]
            if owner.get(rc, path) != path:
                continue  # belongs on another page; that page lists it
            content = row['Proposed Name'].split('-', 3)[3].rsplit('-BTECH-', 1)[0]
            b, mod = csv_bucket(content)
            if b == 'syllabus' and 'Syllabus' in content and 'Topics' not in content and 'Distribution' not in content:
                b = 'syllabus'
            if b == 'general':
                b, mod = page_bucket(it, cfg)
                if b == 'syllabus_asset':
                    b = 'syllabus'
            place(item, b, mod)
        else:
            b, mod = page_bucket(it, cfg)
            if b == 'drop':
                continue
            place(item, b, mod)
    # Drive files of this page's code that the old page did not list
    for i, row in csvrows.items():
        rc = row['Proposed Name'].split('-')[1]
        if owner.get(rc) != path or ('drive:' + i) in seen:
            continue
        if row.get('Action') in NOT_LINKED:
            continue
        content = row['Proposed Name'].split('-', 3)[3].rsplit('-BTECH-', 1)[0]
        b, mod = csv_bucket(content)
        if b == 'general' and cfg.get('general_to'):
            b = cfg['general_to']
        it = {'kind': 'drive', 'id': i, 'url': row['Original Link'], 'label': ''}
        place(make_item(it, row), b, mod)
    # extras from overrides
    for x in cfg.get('add', []):
        m['drop'].discard(x['item']['key'])   # drop + add = move an item to another bucket/module
        place(x['item'], x['bucket'], x.get('module'))
    # credits
    for pos, line in credit_lines(text):
        ctx = [c for c in items if c['line'] <= text.count('\n', 0, pos) + 1]
        prev = make_item(ctx[-1], None)['key'] if ctx else None
        if prev in m.get('byk', {}):
            m['byk'][prev]['credit'] = line     # the credit belongs to the link right above it
            continue
        h2 = (ctx[-1]['h2'] if ctx else '').lower()
        h3 = (ctx[-1]['h3'] if ctx else '').lower()
        k = 'resources' if h2.startswith('resources') else 'notes' if h2 == 'notes' else \
            'back' if 'back' in h3 else 'endsem' if h2.startswith('question') else 'resources'
        m['credits'].setdefault(k, []).append(line)
    for k, line in cfg.get('credits', {}).items():
        if k in m.get('byk', {}):
            m['byk'][k]['credit'] = line
    # order module items: files sorted by proposed name, others keep page order
    for v in m['modules'].values():
        f = sorted([x for x in v['items'] if x['type'] == 'file'], key=lambda x: natkey(x['label']))
        v['items'] = f + [x for x in v['items'] if x['type'] != 'file']
    for k in ('general', 'notes', 'assignments', 'midsem', 'endsem', 'back', 'expected'):
        f = sorted([x for x in m['b'][k] if x['type'] == 'file'], key=lambda x: natkey(x['label']))
        m['b'][k] = f + [x for x in m['b'][k] if x['type'] != 'file']
    parts = list(dict.fromkeys(v.get('part') for v in m['modules'].values()))   # lab parts keep file order
    m['modules'] = OrderedDict(sorted(m['modules'].items(),
                                      key=lambda kv: (parts.index(kv[1].get('part')), natkey(kv[1].get('label') or kv[0]))))
    attach_web(m, sem, cfg['code'])
    return m


SITE_URL = 'https://mantavyam.github.io/vaultscapesDB'


def web_notes(sem, code):
    """Module notes published on the site (visual-labs/assets/notes.json) -> [(no, title, web url, pdf drive id)]."""
    f = HERE.parent.parent / 'visual-labs' / 'assets' / 'notes.json'
    if not f.exists():
        return []
    out = []
    for s in json.loads(f.read_text(encoding='utf-8'))['subjects']:
        if s['semester'] == sem and s['code'] == code:
            for mod in s['modules']:
                pid = re.search(r'/d/([\w-]+)|id=([\w-]+)', mod.get('pdf') or '')
                out.append((mod['no'], mod['title'], f'{SITE_URL}/{sem}/{code.lower()}/{mod["file"]}',
                            (pid.group(1) or pid.group(2)) if pid else None))
    return out


def attach_web(m, sem, code):
    """Notes rows get a Web link: on the Drive PDF of the same module, or as a web-only row (PDF '—').
    Old plain links to these site pages are dropped (the Web column replaces them)."""
    mods = web_notes(sem, code)
    if not mods:
        return
    urls = {u for _, _, u, _ in mods}
    for k in m['b']:
        m['b'][k] = [x for x in m['b'][k] if x.get('url') not in urls]
    for v in m['modules'].values():
        v['items'] = [x for x in v['items'] if x.get('url') not in urls]
    for no, title, url, pid in mods:
        item = m.get('byk', {}).get(f'drive:{pid}') if pid else None
        if item:
            item['web'] = url
        else:
            words = re.sub(r'[^A-Za-z0-9+]+', '-', re.sub(r'\s*[&+]\s*', '+', title)).strip('-')
            tag = load_tags().get(code, (code,))[0]
            label = f'{SEMCODE[sem]}-{code}-{tag}-M{no}-Notes-{words}'      # same shape as Drive names, no batch
            m['b']['notes'].append({'key': 'webnote:' + url, 'type': 'file', 'label': label,
                                    'view': None, 'dl': None, 'web': url})
    m['b']['notes'].sort(key=lambda x: natkey(x['label']))



def plain_summaries(md):
    """Accordion headers are never bold; a bold ALL-CAPS header becomes Title Case."""
    def fix(m):
        bold = re.search(r'</?(?:strong|b)>|\*\*', m.group(1))
        t = re.sub(r'</?(?:strong|b)>|\*\*', '', m.group(1)).strip()
        if bold and t.isupper():                    # shouted bold header (SEC001); keeps "EXPT-2: SELECT"
            t = ' '.join(w.capitalize() for w in t.split())
        return f'<summary>{t}</summary>'
    return re.sub(r'<summary>(.*?)</summary>', fix, md)


def render_verbatim(sem, cfg, csvrows, tags):
    """Guide-style page kept as written (user's call): new frontmatter + H1, its Drive files
    as a standard table at the end of `resources_heading`, standard footer."""
    path = f'{sem}/{cfg["path"]}'
    text = git_head(path)
    code = cfg['code']
    _, official, short = tags.get(code, ('', '', code))
    body = re.sub(r'^---\n.*?\n---\n', '', text, flags=re.S)
    body = re.sub(r'^# .*$', f'# {code} / {cfg.get("title", short)}', body, count=1, flags=re.M)
    cut = body.find('\n***\n', body.find(cfg['resources_heading']))
    body = body[:cut if cut > 0 else len(body)].rstrip()
    body = body.replace(cfg['resources_heading'], '## Resources', 1)
    have = {i.get('id') for i in extract(text)}
    files = [make_item({'kind': 'drive', 'id': i, 'url': r['Original Link'], 'label': ''}, r)
             for i, r in csvrows.items() if r['Proposed Name'].split('-')[1] == code and i not in have
             and r.get('Action') not in NOT_LINKED]
    files.sort(key=lambda x: natkey(x['label']))
    o = ['---', f'description: {official}', '---', '', body, '']
    if files:
        o += [table(files)]
    o += [FOOTER]
    m = {'path': path, 'files': files}
    return m, re.sub(r'\n{3,}', '\n\n', '\n'.join(o)).rstrip() + '\n'


def clean(s):
    import html as _h
    return re.sub(r'\s+', ' ', _h.unescape(re.sub(r'<[^>]+>', '', s))).strip()


MONTHS = {m: i for i, m in enumerate('JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split(), 1)}


def natkey(s):
    # paper dates sort by time: EndSem-PYQ-APR17 < MAY21 < JUN25 (year first, then month)
    s = re.sub(r'\b(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)(\d{2})\b',
               lambda m: f'{m.group(2)}{MONTHS[m.group(1)]:02d}', s)
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)', s)]


def main(sem, dry=False):
    cfgs = json.load(open(HERE / 'pages' / f'{sem}.json', encoding='utf-8'))
    global BASE
    BASE = cfgs.get('base', 'HEAD')
    csvrows = load_csv(sem)
    tags = load_tags()
    owner = {}
    for c in cfgs['pages']:
        owner[c['code']] = f'{sem}/{c["path"]}'
        for extra in c.get('also_codes', []):
            owner[extra] = f'{sem}/{c["path"]}'
    for c in [c for c in cfgs['pages'] if c.get('verbatim')]:
        vm, md = render_verbatim(sem, c, csvrows, tags)
        if not dry:
            (ROOT / vm['path']).write_text(plain_summaries(md), encoding='utf-8')
        print(f"{vm['path']:34} verbatim  +{len(vm['files'])} Drive files")
    models = [build_model(sem, c, csvrows, tags, owner) for c in cfgs['pages'] if not c.get('verbatim')]
    for m in models:
        md = render_subject(m)
        if not dry:
            (ROOT / m['path']).write_text(plain_summaries(md), encoding='utf-8')
        n = sum(len(v['items']) for v in m['modules'].values()) + sum(len(v) for v in m['b'].values())
        print(f"{m['path']:34} {n:4} links  modules={len(m['modules'])}")
    if cfgs.get('readme'):
        path, md, left = build_readme(sem, cfgs['readme'], models, csvrows, owner)
        if not dry:
            (ROOT / path).write_text(plain_summaries(md), encoding='utf-8')
        print(f'{path:34} README', 'leftovers:', left)
    if not dry:
        write_summary(sem)
    return models


def write_summary(sem):
    """Sidebar titles = each page's H1; one spelling of the Specialisation group."""
    p = ROOT / sem / 'SUMMARY.md'
    out = []
    for line in p.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^(\s*\* )\[(.*?)\]\((.+?)\)\s*$', line)
        if m and (ROOT / sem / m.group(3)).exists():
            h1 = re.search(r'^# (.+)$', (ROOT / sem / m.group(3)).read_text(encoding='utf-8'), re.M)
            if h1:
                line = f'{m.group(1)}[{h1.group(1).strip()}]({m.group(3)})'
        if re.match(r'^## specialisation\s*$', line, re.I):
            line = '## Specialisation'
        out.append(line)
    p.write_text('\n'.join(out) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main(sys.argv[1], '--dry' in sys.argv)
