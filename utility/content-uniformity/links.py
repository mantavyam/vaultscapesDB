"""Extract every link from a GitBook markdown page, with its place on the page.

Handles the forms GitBook writes: markdown links, HTML <a> (GitBook turns
markdown tables into HTML tables when edited in its editor), {% embed %},
{% file %}, and <img>/<figure> assets.

    python3 links.py sem-1/mat101.md          # inventory of one page
"""
import html
import re
import sys
from pathlib import Path

DRIVE_ID = [
    re.compile(r'drive\.google\.com/file/d/([\w-]{20,})'),
    re.compile(r'drive\.google\.com/(?:uc|open)\?(?:[^"\s)]*?&)?id=([\w-]{20,})'),
    re.compile(r'docs\.google\.com/(?:document|presentation|spreadsheets|forms)/d/([\w-]{20,})'),
    re.compile(r'drive\.google\.com/drive/(?:u/\d+/)?folders/([\w-]{20,})'),
]
FOOTER_HOSTS = ('mantavyam.notion.site', 'play.google.com/store/apps/details?id=com.mantavyam',
                'discord.gg', 'discord.com/invite')


def norm(url):
    u = html.unescape(url)
    for a in ('&', '_', '(', ')'):
        u = u.replace('\\' + a, a)
    return u.strip()


def drive_id(url):
    u = norm(url)
    for p in DRIVE_ID:
        m = p.search(u)
        if m:
            return m.group(1)
    return None


def kind(url):
    u = norm(url)
    if drive_id(u):
        return 'drive'
    if 'youtu' in u:
        return 'youtube'
    if u.startswith('.gitbook/') or u.startswith('../.gitbook/') or '/.gitbook/assets/' in u:
        return 'asset'
    if any(h in u for h in FOOTER_HOSTS):
        return 'footer'
    if u.startswith('http'):
        return 'web'
    return 'internal'


def clean_label(s):
    s = html.unescape(s or '')
    s = re.sub(r'<[^>]+>', '', s)
    s = s.replace('\\', '').strip().strip('*').strip()
    return re.sub(r'\s+', ' ', s)


LINK_PATTERNS = [
    ('md', re.compile(r'\[((?:\\\[|\\\]|[^\[\]\n]|\[[^\]\n]*\])*)\]\(((?:\\\(|\\\)|[^()\s]|\([^()\s]*\))+)\)')),
    ('a', re.compile(r'<a\s[^>]*?href="([^"]+)"[^>]*>(.*?)</a>', re.S)),
    ('embed', re.compile(r'{%\s*embed\s+url="([^"]+)"\s*%}(?:\n((?:(?!{%).)*?)\n{%\s*endembed\s*%})?', re.S)),
    ('file', re.compile(r'{%\s*file\s+src="([^"]+)"\s*%}(?:\n((?:(?!{%).)*?)\n{%\s*endfile\s*%})?', re.S)),
    ('img', re.compile(r'<img\s[^>]*?src="([^"]+)"')),
]


def extract(text):
    """Return list of dicts: url, kind, id, label, form, h2, h3, h4, module, line."""
    # positions of structure markers
    marks = []
    for m in re.finditer(r'^(#{1,4}) (.+)$', text, re.M):
        marks.append((m.start(), 'h%d' % len(m.group(1)), clean_label(m.group(2))))
    for m in re.finditer(r'<summary>(.*?)</summary>', text, re.S):
        marks.append((m.start(), 'summary', clean_label(m.group(1))))
    for m in re.finditer(r'</details>', text):
        marks.append((m.start(), 'enddetails', ''))
    marks.sort()

    hits = []
    taken = []
    for form, pat in LINK_PATTERNS:
        for m in pat.finditer(text):
            if any(a <= m.start() < b for a, b in taken):
                continue
            if form == 'md':
                label, url = m.group(1), m.group(2)
            elif form == 'a':
                url, label = m.group(1), m.group(2)
            else:
                url, label = m.group(1), (m.group(2) if m.lastindex and m.lastindex >= 2 else '') or ''
            if form in ('embed', 'file', 'a'):
                taken.append((m.start(), m.end()))
            hits.append((m.start(), form, norm(url), clean_label(label)))
    hits.sort()

    out = []
    for pos, form, url, label in hits:
        ctx = {'h1': '', 'h2': '', 'h3': '', 'h4': '', 'module': ''}
        for mpos, mk, mv in marks:
            if mpos > pos:
                break
            if mk in ('h1', 'h2'):
                ctx.update({mk: mv, 'h3': '', 'h4': '', 'module': ''})
                if mk == 'h1':
                    ctx['h2'] = ''
            elif mk == 'h3':
                ctx.update({'h3': mv, 'h4': ''})
            elif mk == 'h4':
                ctx['h4'] = mv
            elif mk == 'summary':
                ctx['module'] = mv
            elif mk == 'enddetails':
                ctx['module'] = ''
        k = kind(url)
        out.append(dict(url=url, kind=k, id=drive_id(url), label=label, form=form,
                        line=text.count('\n', 0, pos) + 1, **ctx))
    return out


def keyset(items):
    """What must survive a rewrite: drive ids, plus every non-drive URL except footer ones."""
    keys = set()
    for it in items:
        if it['kind'] == 'drive':
            keys.add('drive:' + it['id'])
        elif it['kind'] in ('youtube', 'web', 'asset'):
            keys.add(it['kind'] + ':' + it['url'].split('?si=')[0].rstrip('/'))
    return keys


if __name__ == '__main__':
    for p in sys.argv[1:]:
        print('#', p)
        for it in extract(Path(p).read_text()):
            where = ' > '.join(x for x in (it['h2'], it['h3'], it['h4'], it['module']) if x)
            print(f"{it['line']:4} {it['kind']:7} {it['form']:5} [{where[:50]}] {it['label'][:60]} :: {it['id'] or it['url'][:90]}")
