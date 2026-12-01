#!/usr/bin/env python3
"""Render visual-labs/index.html and visual-labs/<code>/index.html from assets/subjects.json.

Pages are static HTML (no JavaScript needed). Run after editing subjects.json:
    python3 utility/build-visual-labs.py
"""
import json
import re
from html import escape as e
from pathlib import Path
from urllib.parse import quote

SITE = Path(__file__).resolve().parent.parent / "visual-labs"
REPO_URL = "https://github.com/mantavyam/vaultscapesDB"

HEAD = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="description" content="{desc}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap">
<link rel="stylesheet" href="{root}/assets/style.css"></head>
<body>
"""


def pad(n): return f"{n:02d}"
def labs_word(n): return "lab" if n == 1 else "labs"


def row(href, lab_id, title, meta=""):
    small = f"<small>{e(meta)}</small>" if meta else ""
    return (f'<li><a class="row" href="{e(href)}"><span class="id">{e(lab_id)}</span>'
            f'<span class="t">{e(title)}{small}</span><span class="go" aria-hidden="true">→</span></a></li>')


def section(i, title, count, rows):
    return (f'<section><h2><span class="n">{pad(i)}</span>{e(title)}<span class="c">{count} {labs_word(count)}</span></h2>'
            f'<ol class="rows">{"".join(rows)}</ol></section>')


def page(root, title, desc, band, kicker, h1, lede, count_html, body, footer_link):
    return (HEAD.format(title=e(title), desc=e(desc), root=root)
            + f'<div class="band"><div class="wrap">{band}</div></div>\n<main class="wrap">\n'
            + f'<header class="hero"><p class="kicker">{e(kicker)}</p><h1>{e(h1)}</h1>\n<p>{e(lede)}</p>\n'
            + f'<div class="count">{count_html}</div></header>\n{body}\n'
            + f'<footer><span>Vaultscapes Visual Labs</span>{footer_link}</footer>\n</main></body></html>\n')


NAV_RE = re.compile(r"<!-- vl-nav -->.*?<!-- /vl-nav -->\n?", re.S)
NAV_CSS = (".vl-nav{background:#002FA7;color:#fff;font:500 12px/1 'JetBrains Mono',ui-monospace,Menlo,monospace;"
           "letter-spacing:.04em;text-transform:uppercase;position:relative;z-index:60}"
           ".vl-nav .in{max-width:1120px;margin:0 auto;padding:0 32px;height:44px;display:flex;align-items:center;justify-content:space-between;gap:16px}"
           ".vl-nav a{color:#fff;text-decoration:none}.vl-nav a:hover{text-decoration:underline;text-underline-offset:3px}"
           ".vl-nav a:focus-visible{outline:2px solid #fff;outline-offset:2px}"
           ".vl-nav .g{display:flex;gap:24px;align-items:center}.vl-nav .x{opacity:.45}"
           "@media(max-width:600px){.vl-nav .in{padding:0 16px}.vl-nav .g{gap:14px}.vl-nav .h{display:none}}")


def lab_nav(code, prev, nxt):
    p = f'<a href="{quote(prev["file"])}" title="{e(prev["title"])}">← {e(prev["id"])}</a>' if prev else '<span class="x">← Prev</span>'
    n = f'<a href="{quote(nxt["file"])}" title="{e(nxt["title"])}">{e(nxt["id"])} →</a>' if nxt else '<span class="x">Next →</span>'
    return ('<!-- vl-nav -->\n'
            f'<style>:root{{color-scheme:light}}{NAV_CSS}</style>'
            f'<nav class="vl-nav" aria-label="Visual Labs"><div class="in">'
            f'<div class="g"><a href="./">← {e(code)} labs</a><a class="h" href="../">Home</a></div>'
            f'<div class="g">{p}{n}</div></div></nav>\n<!-- /vl-nav -->\n')


def inject_nav(path, nav):
    html = NAV_RE.sub("", path.read_text(encoding="utf-8"))
    html, n = re.subn(r"(<body[^>]*>)", lambda m: m.group(1) + "\n" + nav, html, count=1)
    if n:
        path.write_text(html, encoding="utf-8")


def main():
    data = json.loads((SITE / "assets/subjects.json").read_text(encoding="utf-8"))
    subjects = data["subjects"]

    # Home page, subjects grouped by semester.
    by_sem = {}
    for s in subjects:
        by_sem.setdefault(s.get("semester") or "Subjects", []).append(s)
    total = sum(len(s["labs"]) for s in subjects)
    body = "".join(
        section(i, sem, sum(len(s["labs"]) for s in lst),
                [row(f'./{quote(s["code"].lower())}/', s["code"], s["name"], f'{len(s["labs"])} interactive labs') for s in lst])
        for i, (sem, lst) in enumerate(by_sem.items(), 1))
    (SITE / "index.html").write_text(page(
        ".", "Visual Labs · Vaultscapes", "Interactive, step-by-step lab simulations from Vaultscapes.",
        f'<span>Vaultscapes / Visual Labs</span><a href="{REPO_URL}">GitHub ↗</a>',
        "Interactive lab index", "Visual Labs",
        "Step-by-step simulations of algorithms, systems and databases. Pick a subject, then open any lab to run it in your browser.",
        f'<b>{pad(total)}</b>Labs across {len(subjects)} {"subject" if len(subjects) == 1 else "subjects"}',
        body, f'<a href="{REPO_URL}">github.com/mantavyam/vaultscapesDB</a>'), encoding="utf-8")

    # One page per subject.
    for s in subjects:
        by_id = {l["id"]: l for l in s["labs"]}
        groups = s.get("groups") or [{"title": "Labs", "labs": [l["id"] for l in s["labs"]]}]
        # Lab order follows the groups, so prev/next walks the subject page top to bottom.
        order = [by_id[x] for g in groups for x in g["labs"] if x in by_id]
        order += [l for l in s["labs"] if l not in order]
        folder = SITE / s["code"].lower()
        for k, l in enumerate(order):
            inject_nav(folder / l["file"], lab_nav(s["code"], order[k - 1] if k else None, order[k + 1] if k + 1 < len(order) else None))
        body = ""
        for i, g in enumerate(groups, 1):
            labs = [by_id[x] for x in g["labs"] if x in by_id]
            body += section(i, g["title"], len(labs), [row(quote(l["file"]), l["id"], l["title"]) for l in labs])
        kicker = s["code"] + (f' · {s["semester"]}' if s.get("semester") else "")
        out = SITE / s["code"].lower() / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(
            "..", f'{s["code"]} · Visual Labs', f'{s["code"]} {s["name"]}: interactive lab simulations.',
            '<a href="../">← All subjects</a><span>Visual Labs</span>',
            kicker, s["name"], "Open a lab to step through it interactively. Labs are grouped by course area.",
            f'<b>{pad(len(s["labs"]))}</b>Labs', body, '<a href="../">All subjects</a>'), encoding="utf-8")
        print(f'{s["code"]}: {len(s["labs"])} labs → {out.relative_to(SITE.parent)}')


if __name__ == "__main__":
    main()
