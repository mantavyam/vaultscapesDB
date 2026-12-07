#!/usr/bin/env python3
"""Render the Vaultscapes static site in visual-labs/ (GitHub Pages).

    /                         home: IKB cover, semester index, about
    /sem-N/                   semester: subject index (from sem-N/README.md cards and sem-N/SUMMARY.md)
    /sem-N/<code>/            subject: notes (assets/notes.json) and labs (assets/subjects.json)
    /sem-N/<code>/<page>.html note or lab pages (site nav bar + footer injected)

Design: Swiss Internationalism, Klein Blue, the same tokens as the notes (Inter 200/300 display,
JetBrains Mono meta, hairlines, one accent). Subjects without web content open their Vault page
after a short notice. Run after editing the JSON files or the semester READMEs:
    python3 utility/build-visual-labs.py
"""
import json
import re
from html import escape as e
from pathlib import Path
from urllib.parse import quote

REPO = Path(__file__).resolve().parent.parent
SITE = REPO / "visual-labs"
VAULT = "https://mantavyam.gitbook.io/vaultscapes"
PLAY = "https://play.google.com/store/apps/details?id=com.mantavyam.vaultscapes"
WEB = "https://vaultscapes.in/"
DEMO = "https://youtu.be/OgTFFl5Nnuo?si=uig056UwmFmHs_0p"
REPO_URL = "https://github.com/mantavyam/vaultscapesDB"
BADGE = "https://upload.wikimedia.org/wikipedia/commons/7/78/Google_Play_Store_badge_EN.svg"
SEMS = range(1, 9)
YEAR = {1: 1, 2: 1, 3: 2, 4: 2, 5: 3, 6: 3, 7: 4, 8: 4}
PITCH = ("From scattered chaos to structured clarity. Vaultscapes is built for how students learn and designed for how "
         "institutions scale—curated semester resources, PYQs, and an AI knowledge base, all in one place.")


def pad(n): return f"{n:02d}"
def plural(n, w): return f"{n} {w}" + ("" if n == 1 else "s")


# ---------------------------------------------------------------- source data
def summary_titles(sem):
    """path (as in SUMMARY.md) -> ('CODE / Name', group heading)."""
    f = REPO / f"sem-{sem}/SUMMARY.md"
    out, group = {}, "Core subjects"
    if not f.exists():
        return out
    for line in f.read_text(encoding="utf-8").splitlines():
        h = re.match(r"^##\s+(.+)", line)
        if h:
            group = h.group(1).strip().title()
            continue
        m = re.match(r"^\s*\*\s+\[([^\]]+)\]\(([^)]+)\)", line)
        if m and " / " in m.group(1):
            out[m.group(2)] = (m.group(1).strip(), group)
    return out


def vault_path(p):
    return re.sub(r"(/README)?\.md$|/$", "", p)


def semester_subjects(sem):
    """Subjects in the order of the semester README cards, then any others from SUMMARY.md."""
    readme = REPO / f"sem-{sem}/README.md"
    titles = summary_titles(sem)
    by_vault = {vault_path(p): t for p, t in titles.items()}
    subs = []
    if readme.exists():
        txt = readme.read_text(encoding="utf-8")
        for href, _img in re.findall(r'<a href="([^"#]+)">[^<]*</a></td><td><a href="(\.gitbook/assets/[^"]+)"', txt):
            if href.startswith(("http:", "https:")):          # stale external card; SUMMARY entry covers it
                continue
            vp = vault_path(href)
            title, group = by_vault.get(vp, (vp.split("/")[-1].upper(), "Core subjects"))
            subs.append({"path": vp, "title": title, "group": group})
    seen = {s["path"] for s in subs}
    for p, (title, group) in titles.items():
        if vault_path(p) not in seen:
            subs.append({"path": vault_path(p), "title": title, "group": group})
    for s in subs:
        s["code"] = s["title"].split(" / ")[0].strip()
        s["name"] = s["title"].split(" / ", 1)[1].strip() if " / " in s["title"] else ""
        s["vault"] = f"{VAULT}/sem-{sem}/{s['path']}"
    return subs


# ---------------------------------------------------------------- chrome shared by every page
def head(root, title, desc):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><meta name="theme-color" content="#002FA7">
<link rel="icon" href="{root}/assets/img/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:ital,wght@0,200;0,300;0,400;0,500;0,600;1,300&family=JetBrains+Mono:wght@400;500;600&display=swap">
<link rel="stylesheet" href="{root}/assets/chrome.css"><link rel="stylesheet" href="{root}/assets/style.css"></head>
<body>
"""


def top_nav(root, left, right):
    """The IKB bar used on every page. left/right are lists of (text, href|None, extra-class)."""
    def links(items):
        return "".join(f'<a class="{c}" href="{e(h)}">{t}</a>' if h else f'<span class="{c}">{t}</span>' for t, h, c in items)
    return ('<!-- vs-nav -->\n<nav class="vs-nav" aria-label="Vaultscapes"><div class="in">'
            f'<div class="g"><a class="brand" href="{root}/" aria-label="Vaultscapes home"><img src="{root}/assets/img/wordmark-white.svg" alt="Vaultscapes" width="98" height="17"></a>'
            f'{links(left)}</div><div class="g r">{links(right)}</div></div></nav>\n<!-- /vs-nav -->\n')


def ext_links():
    return [("Vault", VAULT, "h"), ("App", PLAY, "h"), ("Website", WEB, "h")]


def crumb_items(trail):
    out = []
    for t, h in trail:
        out.append(("/", None, "sep"))
        out.append((e(t), h, "crumb"))
    return out


def site_footer(root):
    return (f'<footer class="vs-foot"><div class="in">'
            f'<div class="c1"><a class="wm" href="{root}/"><img src="{root}/assets/img/wordmark-ikb.svg" alt="Vaultscapes"></a>'
            f'<p>An organised collection of academic resources: semester notes, PYQs and interactive labs, built by students for students.</p></div>'
            f'<div class="c2"><span class="lbl">Explore</span><a href="{VAULT}">Vault ↗</a><a href="{WEB}">Website ↗</a><a href="{REPO_URL}">GitHub ↗</a></div>'
            f'<div class="c3"><span class="lbl">Get the app</span><a class="gp" href="{PLAY}"><img src="{BADGE}" alt="Get it on Google Play" width="162" height="48"></a>'
            f'<a class="vs-btn" href="{VAULT}">Open the Vault</a></div>'
            f'</div><div class="base"><span>Vaultscapes</span><span>B.Tech CSE + IT</span></div></footer>\n')


def page(root, title, desc, nav, body):
    return (head(root, title, desc) + nav + f'<main>\n{body}\n</main>\n' + site_footer(root)
            + f'<script src="{root}/assets/site.js" defer></script>\n</body></html>\n')


def kpis(items):
    return '<dl class="kpis">' + "".join(f'<div><dt>{e(l)}</dt><dd>{e(v)}</dd></div>' for v, l in items) + '</dl>'


def page_head(kicker, title, lede, kpi=None, sub=None):
    """Paper header used on semester and subject pages: mono kicker, Inter 200 display, lede, KPI row."""
    s = f'<p class="sub">{e(sub)}</p>' if sub else ""
    return (f'<header class="cover sub"><canvas class="field" aria-hidden="true"></canvas><div class="wrap in">'
            f'<p class="kicker">{e(kicker)}</p><h1>{title}</h1>{s}'
            f'<p class="lede">{e(lede)}</p>{kpis(kpi) if kpi else ""}</div></header>')


def block(n, title, meta, inner, cls=""):
    """12-column section: label column (number, title, meta) and content column."""
    return (f'<section class="blk wrap {cls}"><header><span class="n">{pad(n)}</span><h2>{e(title)}</h2>'
            f'<span class="m">{e(meta)}</span></header><div class="bd">{inner}</div></section>')


# ---------------------------------------------------------------- injected chrome for note/lab pages
CHROME_RE = re.compile(r"\n?<!-- vs-(nav|foot|head) -->.*?<!-- /vs-\1 -->\n?", re.S)
OLD_NAV_RE = re.compile(r"<!-- vl-nav -->.*?<!-- /vl-nav -->\n?", re.S)


def inject(path, head_html, nav, foot):
    html = OLD_NAV_RE.sub("", CHROME_RE.sub("", path.read_text(encoding="utf-8")))
    html = html.replace("</head>", f"\n<!-- vs-head -->\n{head_html}\n<!-- /vs-head -->\n</head>", 1)
    html = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + "\n" + nav, html, count=1)
    html = html.replace("</body>", f"\n<!-- vs-foot -->\n{foot}<!-- /vs-foot -->\n</body>", 1)
    path.write_text(html, encoding="utf-8")


def pager(prev, nxt):
    p = (f'<a class="pg" href="{e(prev[0])}" title="{e(prev[1])}">← {e(prev[2])}</a>' if prev else '<span class="pg x">← Prev</span>')
    n = (f'<a class="pg" href="{e(nxt[0])}" title="{e(nxt[1])}">{e(nxt[2])} →</a>' if nxt else '<span class="pg x">Next →</span>')
    return [(p, None, "raw"), (n, None, "raw")]


def raw_nav(root, left, right_html):
    nav = top_nav(root, left, [])
    return nav.replace('<div class="g r"></div>', f'<div class="g r">{right_html}</div>')


# ---------------------------------------------------------------- build
def main():
    labs = json.loads((SITE / "assets/subjects.json").read_text(encoding="utf-8"))["subjects"]
    notes = json.loads((SITE / "assets/notes.json").read_text(encoding="utf-8"))["subjects"]
    content = {}                                          # (sem, code) -> {"labs": s, "notes": s}
    for s in labs:
        content.setdefault((s["semester"], s["code"]), {})["labs"] = s
    for s in notes:
        content.setdefault((s["semester"], s["code"]), {})["notes"] = s
    sems = {n: semester_subjects(n) for n in SEMS}
    n_notes = sum(len(v.get("notes", {}).get("modules", [])) for v in content.values())
    n_labs = sum(len(v.get("labs", {}).get("labs", [])) for v in content.values())
    n_subj = sum(len(v) for v in sems.values())

    # ---------- home
    tiles = []
    for n in SEMS:
        here = [k for k in content if k[0] == f"sem-{n}"]
        status = (f'<span class="st on">{plural(len(here), "subject")} on the web</span>' if here else
                  f'<span class="st">{plural(len(sems[n]), "subject")} on the Vault</span>' if sems[n] else '<span class="st">Coming soon</span>')
        tiles.append(f'<li><a class="tile{" live" if here else ""}" href="./sem-{n}/"><span class="tm">Year {YEAR[n]} · Semester</span>'
                     f'<span class="tn">{pad(n)}</span>{status}<span class="go" aria-hidden="true">→</span></a></li>')
    cover = (f'<section class="cover"><canvas class="field" aria-hidden="true"></canvas><div class="wrap in">'
             f'<p class="kicker">B.Tech CSE + IT · Academic resources</p>'
             f'<h1>Notes and<br><span class="it">visual labs</span></h1>'
             f'<p class="lede">Every semester in one place. Read module notes on the web, download them as PDF, '
             f'or run a lab step by step in your browser.</p>'
             f'<div class="cta"><a class="btn" href="#semesters">Browse semesters</a><a class="lnk" href="{PLAY}">Get it on Android ↗</a></div>'
             + kpis([(pad(8), "Semesters"), (pad(n_subj), "Subjects"), (pad(n_notes), "Web notes"), (pad(n_labs), "Visual labs")])
             + '</div></section>')
    sem_block = block(1, "Course structure", "8 semesters", f'<ol class="tiles">{"".join(tiles)}</ol>', "semesters")
    about = block(2, "About Vaultscapes", "App · Vault · Website",
                  f'<div class="about"><figure><img src="./assets/img/banner.webp" alt="Vaultscapes: students on campus with their phones" loading="lazy"></figure>'
                  f'<div><p class="pitch">{e(PITCH)}</p><div class="cta dark"><a class="btn" href="{PLAY}">Get it on Android</a>'
                  f'<a class="lnk" href="{DEMO}">Watch demo ↗</a></div></div></div>')
    (SITE / "index.html").write_text(page(
        ".", "Vaultscapes · Notes and Visual Labs", "Semester-wise web notes and interactive visual labs from Vaultscapes.",
        top_nav(".", [], ext_links()), cover + sem_block.replace('class="blk', 'id="semesters" class="blk', 1) + about), encoding="utf-8")

    # ---------- semesters
    for n in SEMS:
        subs, d = sems[n], SITE / f"sem-{n}"
        d.mkdir(parents=True, exist_ok=True)
        groups = {}
        for s in subs:
            groups.setdefault(s["group"], []).append(s)
        body, i, online = "", 0, 0
        for g, lst in groups.items():
            i += 1
            rows = []
            for s in lst:
                has = content.get((f"sem-{n}", s["code"]))
                if has:
                    online += 1
                    chips = ""
                    if has.get("notes"): chips += f'<span class="chip on">{pad(len(has["notes"]["modules"]))} Notes</span>'
                    if has.get("labs"): chips += f'<span class="chip on">{pad(len(has["labs"]["labs"]))} Labs</span>'
                    rows.append(f'<li><a class="ix" href="./{s["code"].lower()}/"><span class="code">{e(s["code"])}</span>'
                                f'<span class="nm">{e(s["name"])}</span><span class="chips">{chips}</span><span class="go" aria-hidden="true">→</span></a></li>')
                else:
                    rows.append(f'<li><a class="ix off" href="{e(s["vault"])}" data-vault="{e(s["vault"])}"><span class="code">{e(s["code"])}</span>'
                                f'<span class="nm">{e(s["name"])}</span><span class="chips"><span class="chip">Vault</span></span><span class="go" aria-hidden="true">↗</span></a></li>')
            body += block(i, g, plural(len(lst), "subject"), f'<ol class="index">{"".join(rows)}</ol>')
        if not subs:
            body = block(1, "Subjects", "Not yet published",
                         f'<p class="empty">Semester {n} resources are not on the Vault yet. <a href="{VAULT}">Open the Vault ↗</a></p>')
        kpi = [(pad(len(subs)), "Subjects"), (pad(online), "On the web")] if subs else None
        (d / "index.html").write_text(page(
            "..", f"Semester {n} · Vaultscapes", f"Semester {n} subjects: web notes, visual labs and Vault resources.",
            top_nav("..", crumb_items([(f"Sem {n}", None)]), ext_links()),
            page_head(f"Year {YEAR[n]} · B.Tech CSE + IT", f'<span class="num">{pad(n)}</span>Semester',
                      "Subjects marked Notes or Labs open here. Every other subject opens its resource page on the Vault.", kpi) + body),
            encoding="utf-8")

    # ---------- subjects
    for (sem, code), has in content.items():
        n = int(sem.split("-")[1])
        meta = next((s for s in sems.get(n, []) if s["code"] == code), {"name": "", "vault": f"{VAULT}/{sem}"})
        name = meta["name"] or (has.get("labs") or {}).get("name", code)
        folder = SITE / sem / code.lower()
        folder.mkdir(parents=True, exist_ok=True)
        body, i, kpi = "", 0, []
        foot = site_footer("../..")

        if has.get("notes"):
            mods = has["notes"]["modules"]
            kpi.append((pad(len(mods)), "Module notes"))
            rows = []
            for k, m in enumerate(mods):
                rows.append(f'<li class="nr"><a class="ix" href="{quote(m["file"])}"><span class="code">M{pad(m["no"])}</span>'
                            f'<span class="nm">{e(m["title"])}</span><span class="go" aria-hidden="true">→</span></a>'
                            f'<span class="acts"><a href="{quote(m["file"])}">Read</a><a href="{e(m["pdf"])}">PDF ↗</a>'
                            f'<a href="{e(m["download"])}">Download ⤓</a></span></li>')
                prev = (quote(mods[k - 1]["file"]), mods[k - 1]["title"], f'M{pad(mods[k - 1]["no"])}') if k else None
                nxt = (quote(mods[k + 1]["file"]), mods[k + 1]["title"], f'M{pad(mods[k + 1]["no"])}') if k + 1 < len(mods) else None
                p = pager(prev, nxt)
                right = (f'<a class="h" href="{e(m["pdf"])}">PDF ↗</a><a class="h" href="{e(m["download"])}">⤓</a>' + p[0][0] + p[1][0])
                nav = raw_nav("../..", crumb_items([(f"Sem {n}", "../"), (code, "./"), (f'M{pad(m["no"])}', None)]), right)
                inject(folder / m["file"], '<link rel="stylesheet" href="../../assets/chrome.css">\n<link rel="stylesheet" href="../../assets/notes-web.css">\n'
                       '<script src="../../assets/site.js" defer></script>', nav, foot)
            i += 1
            body += block(i, "Module notes", "Read · PDF · Download", f'<ol class="index notes">{"".join(rows)}</ol>')

        if has.get("labs"):
            s = has["labs"]
            by_id = {l["id"]: l for l in s["labs"]}
            groups = s.get("groups") or [{"title": "Labs", "labs": [l["id"] for l in s["labs"]]}]
            order = [by_id[x] for g in groups for x in g["labs"] if x in by_id]
            order += [l for l in s["labs"] if l not in order]
            kpi.append((pad(len(order)), "Visual labs"))
            for k, l in enumerate(order):
                prev = (quote(order[k - 1]["file"]), order[k - 1]["title"], order[k - 1]["id"]) if k else None
                nxt = (quote(order[k + 1]["file"]), order[k + 1]["title"], order[k + 1]["id"]) if k + 1 < len(order) else None
                p = pager(prev, nxt)
                nav = raw_nav("../..", crumb_items([(f"Sem {n}", "../"), (code, "./"), (l["id"], None)]), p[0][0] + p[1][0])
                inject(folder / l["file"], '<link rel="stylesheet" href="../../assets/chrome.css">\n<link rel="stylesheet" href="../../assets/lab-site.css">\n<style>:root{color-scheme:light}</style>', nav, foot)
            for g in groups:
                i += 1
                ls = [by_id[x] for x in g["labs"] if x in by_id]
                rows = "".join(f'<li><a class="ix" href="{quote(l["file"])}"><span class="code">{e(l["id"])}</span>'
                               f'<span class="nm">{e(l["title"])}</span><span class="go" aria-hidden="true">→</span></a></li>' for l in ls)
                body += block(i, g["title"], plural(len(ls), "lab"), f'<ol class="index">{rows}</ol>')

        i += 1
        body += block(i, "On the Vault", "Syllabus · PYQs · Shared notes",
                      f'<p class="empty">Syllabus, previous year questions and notes shared by classmates for {e(code)}. '
                      f'<a href="{e(meta["vault"])}">Open {e(code)} on the Vault ↗</a></p>')
        lede = " ".join(x for x in ["Read each module on the web, open it as a PDF or download it." if has.get("notes") else "",
                                    "Open any lab to step through it in your browser." if has.get("labs") else ""] if x)
        (folder / "index.html").write_text(page(
            "../..", f"{code} · {name} · Vaultscapes", f"{code} {name}: web notes and labs.",
            top_nav("../..", crumb_items([(f"Sem {n}", "../"), (code, None)]), ext_links()),
            page_head(f"Semester {n} · {code}", e(name), lede, kpi, sub=None) + body), encoding="utf-8")
        print(f"{sem}/{code.lower()}: " + ", ".join(f"{v} {l.lower()}" for v, l in kpi))

    # ---------- old lab URLs (/<code>/...) redirect to /sem-N/<code>/...
    for s in labs:
        old = SITE / s["code"].lower()
        old.mkdir(exist_ok=True)
        for f in ["index.html"] + [l["file"] for l in s["labs"]]:
            tgt = f'../{s["semester"]}/{s["code"].lower()}/{"" if f == "index.html" else f}'
            moved = (f'<link rel="canonical" href="{tgt}"><meta http-equiv="refresh" content="0;url={tgt}">'
                     f'<script>location.replace("{tgt}"+location.hash)</script>')
            html = page("..", "Moved · Vaultscapes", "This lab moved to its semester folder.", top_nav("..", crumb_items([("Moved", None)]), ext_links()),
                        page_head("Visual labs", "This page moved", "The labs now live under their semester. You are being taken there.")
                        + block(1, "New address", f'{s["semester"]} / {s["code"].lower()}', f'<p class="empty"><a href="{tgt}">Open the new page →</a></p>'))
            (old / f).write_text(html.replace("</head>", moved + "</head>", 1), encoding="utf-8")
    print("site built:", SITE.relative_to(REPO))


if __name__ == "__main__":
    main()
