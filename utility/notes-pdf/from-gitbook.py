#!/usr/bin/env python3
"""Turn a hand-written GitBook module-notes page into the notes-pdf Markdown contract.

usage: python3 utility/notes-pdf/from-gitbook.py <page.md> <CODE> "<Subject name>" <out-dir>

The GitBook page looks like
    # M3
    ## Module 3: Network & Transport Layer
    #### B.Tech UG | Computer Networks          (dropped)
    ### Table of Contents ...                    (dropped; the Outline is rebuilt)
    ### 1. Network Layer (Internet)              (a section)
    #### 1.1 IP Protocol                         (a topic)
Sections are the level right under the module heading: '##' when the page has several '##'
headings, otherwise '###'. Bold/italic marks and old numbers are stripped from headings, and
sections/topics are renumbered "## N. Title" / "### N.M Title"; deeper levels become #### / #####.
Writes <out-dir>/<CODE>-M<n>-<Title-Words>.md and prints its path.
"""
import re
import sys
from pathlib import Path


def clean(h):
    h = re.sub(r'[*_]{1,3}', '', h).strip()
    h = re.sub(r'^(?:\d+(?:\.\d+)*\.?|[IVX]+\.)\s+', '', h)     # old numbering
    return h.rstrip(':').strip()



def gitbook_entities(text):
    """GitBook's export guards the line after a hard break (`\\`) with a broken `&#xNAN;` and writes
    the next letter as a hex entity (`_&#x45;xample_`). Drop the first, decode the rest."""
    text = text.replace('&#xNAN;', '')
    return re.sub(r'&#x([0-9A-Fa-f]{2,4});', lambda m: chr(int(m.group(1), 16)), text)

def unescape_math(text):
    """GitBook escapes markdown characters even inside LaTeX: \\[ \\] \\_ \\} and a leading \\$$.
    Undo that inside $…$ and $$…$$ (outside code fences) so KaTeX can parse it."""
    def fix(m):
        body = m.group(2)
        body = re.sub(r'\\([\[\]_*])', r'\1', body)
        body = re.sub(r'\\text\{([^}]*)\}', lambda t: '\\text{' + t.group(1).replace('_', '\\_') + '}', body)  # _ inside \text stays escaped
        if '\\{' not in body:
            body = body.replace('\\}', '}')
        return m.group(1) + body + m.group(1)
    out, fence = [], False
    for l in text.split('\n'):
        if l.startswith('```'):
            fence = not fence
        elif not fence:
            l = re.sub(r'\\(\$\$)', r'\1', l)
            l = re.sub(r'(\$\$)(.+?)\$\$', fix, l)
            l = re.sub(r'(?<![$\\])(\$)(?!\$)(.+?)(?<!\\)\$(?!\$)', fix, l)
        out.append(l)
    return '\n'.join(out)


def main(src, code, subject, out_dir):
    lines = Path(src).read_text(encoding='utf-8').splitlines()
    lines = [l for l in lines if not re.match(r'^# M\d+\s*$', l)]
    # module heading
    mi = next(i for i, l in enumerate(lines) if re.match(r'^## .*Module\s+([IVX]+|\d+)', re.sub(r'[*_]', '', l)))
    mh = clean(lines[mi][3:])
    m = re.match(r'Module\s+([IVX]+|\d+)\s*:?\s*(.+)', mh)
    roman = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6}
    no = int(m.group(1)) if m.group(1).isdigit() else roman[m.group(1)]
    title = m.group(2).strip()
    body = lines[mi + 1:]

    # drop the subtitle line and the old table of contents
    out, skip, fence = [], False, False
    for l in body:
        if l.startswith('```'):
            fence = not fence
        if not fence and re.match(r'^#{2,6} ', l):
            t = clean(re.sub(r'^#+ ', '', l))
            if re.match(r'(?i)^(table of )?contents$|^topics covered$|^syllabus\b.*(overview|contents)', t):
                skip = True
                continue
            if re.match(r'(?i)^b\.?tech\b.*\|', t):
                continue
            skip = False
        if not fence and re.match(r'^\*\*(Instructor|Course|Faculty|Prepared by)\s*:?\*\*', l):
            continue          # who taught it is not study material
        if not skip:
            out.append(l)
    body = out

    def level(l):
        return len(l) - len(l.lstrip('#')) if re.match(r'^#{2,6} ', l) else 0

    fence = False
    heads = []
    for l in body:
        if l.startswith('```'):
            fence = not fence
        elif not fence and level(l):
            heads.append(level(l))
    sec = 2 if heads.count(2) else 3

    res, outline, s, t, fence = [], [], 0, 0, False
    for l in body:
        if l.startswith('```'):
            fence = not fence
        lv = 0 if fence else level(l)
        if not lv:
            res.append(l)
            continue
        h = re.sub(r'\s*\((?:from )?(?:page|slide)s?\s*[\d, -]+\)', '', clean(l[lv:].strip()), flags=re.I)
        if s == 0 and lv > sec:      # headings before the first section: lift them one level
            lv -= 1
        if lv <= sec:
            s += 1; t = 0
            res.append(f'## {s}. {h}'); outline.append(f'- {h}')
        elif lv == sec + 1:
            t += 1
            res.append(f'### {s}.{t} {h}'); outline.append(f'  - {h}')
        else:
            res.append('#' * min(lv - sec + 2, 5) + ' ' + h)
    # drop stray horizontal rules right before section headings (the build adds its own openers)
    text = gitbook_entities(unescape_math('\n'.join(res)))
    text = re.sub(r'\n(?:\*\*\*|---)\s*\n(\s*\n)*(?=## \d)', '\n\n', text)
    # no meta lines in notes: notes about the source slides go, and so does a heading they leave empty
    text = re.sub(r'(?im)^_?\(Note:[^\n]*\b(?:slide|source)[^\n]*\)\.?_?\s*$\n?', '', text)
    text = re.sub(r'(?m)^#{4,5} [^\n]+\n(?:\s*\n)*(?=(?:\*\*\*|---|#{1,5} )\s*)', '', text)
    doc = [f'# {code} — {subject}', '', f'## Module {no}: {title}', '', '## Outline', '', *outline, '', '---', '', text.strip(), '']
    words = re.sub(r'[^A-Za-z0-9]+', '-', title.replace('&', 'and')).strip('-')
    dst = Path(out_dir) / f'{code}-M{no}-{words}.md'
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text('\n'.join(doc), encoding='utf-8')
    print(dst)


if __name__ == '__main__':
    main(*sys.argv[1:5])
