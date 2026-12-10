"""Short link labels for GitBook pages, derived from Drive names.

A Drive name carries the full context:
    Y3S6-CSE604-PST-M1-L6-Array-of-Pointers-vs-Pointer-to-Array-BTECH-CSE+IT-2023-27
The page already tells the reader the semester, the course and the branch, so the
label keeps only the structure that tells files apart, in the same order:
    M1 · L6 · Array Of Pointers Vs Pointer To Array

Segments: module · part (lecture, EXPT, kind of file and its number) · title · qualifiers
(Set A, Solutions). Exam papers end with the paper month and the batch:
    End-Sem · JUN24 · Solutions · 2021-25
On the semester README (ctx='readme') the course code leads, since it lists every course.
Inside a module dropdown (ctx='module') the module itself is left out: its header names it.

Every word starts with a capital; acronyms and code-like words keep their own casing.
Anything that is not a Drive name (web links, videos) is returned unchanged.
"""
import re

NAME = re.compile(r'^Y\dS\d-(?P<code>[^-]+)-(?P<tag>[^-]+)-(?P<content>.+?)(?:-BTECH-[^-]+-(?P<batch>\d{4}-\d{2}))?$')
MONTH = re.compile(r'^(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\d\d$')
EXAM = {'EndSem': 'End-Sem', 'MidSem': 'Mid-Sem', 'Back': 'Back Paper'}
# kinds of file: each starts a segment and takes the number that follows it ("Lab Handout 1")
KINDS = sorted([
    'Notes', 'Article', 'Articles', 'Assignment', 'Assignment-Response', 'Assignment-Questions',
    'Question-Bank', 'Syllabus', 'Mock-Paper', 'Lab-Handout', 'Lab-File', 'Lab-Notes', 'Lab-Questions',
    'Lab-Manual', 'Lab', 'Practice-Questions', 'Practice-Qs', 'Expected-Qs', 'Lecture-Slides',
    'Lecture-Notes', 'Lecture-Series', 'Complete-Lectures', 'All-Lectures', 'All-Sessions', 'Lectures-Compilation',
    'Faculty-Resource', 'Session', 'Unit', 'Guide', 'Reference-Book', 'SIP-Report', 'Term-Paper', 'Handbook',
], key=lambda k: -k.count('-'))
ACRO = re.compile(r'(?!PYQ$|EXPT$|SETA$|SETB$|HTML$)[A-Z]{2,5}')
QUALIFIERS = {'Solutions', 'Answers', 'Solved'}


def word(w):
    if w in EXAM and w != 'Back':
        return EXAM[w]
    if re.search(r'[A-Z].*[A-Z]|\d|\+\+|^[A-Z]$', w) or not w.isalpha():
        return w                                   # MapReduce, HDFS, C++, JUN24, L2.1, 7Cs
    return w[:1].upper() + w[1:]


def phrase(tokens):
    """Title words: 'Sensors+Actuators' -> 'Sensors & Actuators'; 'A+B+C' -> 'A, B & C'."""
    out = []
    for t in tokens:
        parts = re.split(r'(?<=[A-Za-z0-9])\+(?=[A-Za-z0-9])', t)
        parts = [' '.join(word(w) for w in p.split()) for p in parts]
        out.append(parts[0] if len(parts) == 1 else ', '.join(parts[:-1]) + ' & ' + parts[-1])
    return ' '.join(out)


def lecture(t):
    """L2+L3 / L1+2 -> L2–L3 / L1–L2."""
    a = t.split('+')
    return '–'.join(x if x.startswith('L') else 'L' + x for x in a)


def segments(content):
    content = re.sub(r'\bSET-?([AB])\b', r'SET\1', content)
    toks = []
    for t in content.split('-'):
        if t in ('Doc', 'HTML', ''):
            continue
        if toks and re.fullmatch(r'\d+', t) and re.fullmatch(r'[\d–]+', toks[-1]):
            toks[-1] += '–' + t                                   # "Experiments-1-5" -> "1–5"
        elif toks and ACRO.fullmatch(t) and ACRO.fullmatch(toks[-1].split('+')[-1]):
            toks[-1] += '/' + t                                   # "TCP-IP" -> "TCP/IP"
        else:
            toks.append(t)
    segs, title, i = [], [], 0
    exam = False

    def flush():
        if title:
            segs.append(phrase(title))
            title.clear()
    while i < len(toks):
        t = toks[i]
        nxt = toks[i + 1] if i + 1 < len(toks) else ''
        if re.fullmatch(r'M\d+(\+M\d+)*', t):
            flush()
            if re.fullmatch(r'M\d+', nxt) and '+' not in t:          # "M1-M4" -> M1–M4
                segs.append(f'{t}–{nxt}'); i += 2; continue
            segs.append(t.replace('+', ' & ')); i += 1; continue
        if re.fullmatch(r'L[\d.]+(\+L?[\d.]+)*', t):
            flush()
            if re.fullmatch(r'L?\d+', nxt) and '+' not in t:         # "L9-11" -> L9–L11
                segs.append(lecture(t + '+' + nxt)); i += 2; continue
            segs.append(lecture(t)); i += 1; continue
        if t == 'EXPT' and re.fullmatch(r'\d+', nxt):
            flush(); segs.append(f'EXPT-{nxt}'); i += 2; continue
        if t in EXAM and nxt == 'PYQ':
            flush(); segs.append(EXAM[t]); exam = True; i += 2; continue
        if MONTH.match(t):
            flush(); segs.append(t); i += 1; continue
        if t in ('SETA', 'SETB'):
            flush(); segs.append('Set ' + t[-1]); i += 1; continue
        if t in QUALIFIERS:
            flush(); segs.append(t); i += 1; continue
        kind = None if title else next((k for k in KINDS if toks[i:i + k.count('-') + 1] == k.split('-')), None)   # mid-title it is a word
        if kind:
            flush()
            n = kind.count('-') + 1
            s = phrase(kind.split('-'))
            if i + n < len(toks) and re.fullmatch(r'[\d.–+]+', toks[i + n]):
                s += ' ' + toks[i + n].replace('+', ' & ')
                n += 1
            segs.append(s); i += n; continue
        title.append(t); i += 1
    flush()
    return segs, exam


def short(name, ctx=None):
    m = NAME.match(name or '')
    if not m:
        return old_coded(name, ctx)
    segs, exam = segments(m['content'])
    if exam and m['batch']:
        segs.append(m['batch'])
    if ctx == 'module' and len(segs) > 1 and re.fullmatch(r'M\d+|EXPT-\d+', segs[0]):
        segs = segs[1:]                       # the dropdown header already names the module
    if ctx == 'readme' and m['code'] != 'ALL':
        segs.insert(0, m['code'])
    return ' · '.join(segs) or m['content']


def old_coded(name, ctx=None):
    """Older hand-made coded labels on web/video links: 'M4-BCU141-Prose-VIDEO',
    'CHE101-ENDSEM-PYQ-JAN2023'. Same structure, without the course code."""
    if not name or ' ' in name or not re.search(r'(?:^|-)[A-Z]{2,4}\d{3}(?:-|$)', name):
        return name
    t = re.sub(r'(?:^|-)[A-Z]{2,4}\d{3}(?=-|$)', '', name).strip('-')
    t = t.replace('ENDSEM', 'EndSem').replace('MIDSEM', 'MidSem').replace('VIDEO', 'Video')
    t = re.sub(r'\b([A-Z]{3})20(\d\d)\b', r'\1\2', t)
    segs, _ = segments(t)
    return ' · '.join(segs) or name


def batch(name):
    m = NAME.match(name or '')
    return m['batch'] if m else None
