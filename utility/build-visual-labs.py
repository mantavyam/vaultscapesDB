#!/usr/bin/env python3
"""Render the Vaultscapes static site in visual-labs/ (GitHub Pages).

    /                         home: banner + semester cards
    /sem-N/                   semester: subject cards (from sem-N/README.md "Subject Wise Resources")
    /sem-N/<code>/            subject: notes (assets/notes.json) and labs (assets/subjects.json)
    /sem-N/<code>/<page>.html note or lab pages (site nav + footer injected)

Subjects without web content open their Vault page, after a short toast.
Run after editing the JSON files or the semester READMEs:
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
REPO_URL = "https://github.com/mantavyam/vaultscapesDB"
BADGE = "https://upload.wikimedia.org/wikipedia/commons/7/78/Google_Play_Store_badge_EN.svg"
SEMS = range(1, 9)
YEAR = {1: 1, 2: 1, 3: 2, 4: 2, 5: 3, 6: 3, 7: 4, 8: 4}


def pad(n): return f"{n:02d}"
def plural(n, w): return f"{n} {w}" + ("" if n == 1 else "s")


# ---------------------------------------------------------------- source data
def summary_titles(sem):
    """path (as in SUMMARY.md) -> 'CODE / Name' title, plus the group heading it sits under."""
    f = REPO / f"sem-{sem}/SUMMARY.md"
    out, group = {}, "Subjects"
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
    """Subject cards in the order of the semester README, with title, group, vault URL and icon."""
    readme = REPO / f"sem-{sem}/README.md"
    titles = summary_titles(sem)
    by_vault = {vault_path(p): t for p, t in titles.items()}
    cards = []
    if readme.exists():
        txt = readme.read_text(encoding="utf-8")
        for href, img in re.findall(r'<a href="([^"#]+)">[^<]*</a></td><td><a href="(\.gitbook/assets/[^"]+)"', txt):
            if href.startswith(("http:", "https:")):          # stale external card; SUMMARY entry covers it
                continue
            vp = vault_path(href)
            title, group = by_vault.get(vp, (vp.split("/")[-1].upper(), "Subjects"))
            cards.append({"path": vp, "title": title, "group": group, "icon": img, "vault": f"{VAULT}/sem-{sem}/{vp}"})
    seen = {c["path"] for c in cards}
    for p, (title, group) in titles.items():            # subjects in SUMMARY but not on the README cards
        if vault_path(p) not in seen:
            cards.append({"path": vault_path(p), "title": title, "group": group, "icon": None, "vault": f"{VAULT}/sem-{sem}/{vault_path(p)}"})
    for c in cards:
        c["code"] = c["title"].split(" / ")[0].strip()
        c["name"] = c["title"].split(" / ", 1)[1].strip() if " / " in c["title"] else ""
    return cards


def icon_url(sem, icon):
    """Copy a README card icon into the site once (as webp) and return its site path."""
    if not icon:
        return None
    src = REPO / f"sem-{sem}" / icon
    if not src.exists():
        return None
    name = re.sub(r"[^a-z0-9]+", "-", src.stem.lower()).strip("-") + ".webp"
    out = SITE / f"assets/img/sem-{sem}/{name}"
    if not out.exists():
        from PIL import Image
        out.parent.mkdir(parents=True, exist_ok=True)
        im = Image.open(src).convert("RGB")
        im.thumbnail((640, 640))
        im.save(out, quality=82)
    return f"assets/img/sem-{sem}/{name}"


# ---------------------------------------------------------------- page chrome
def head(root, title, desc, extra=""):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<link rel="icon" href="{root}/assets/img/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap">
<link rel="stylesheet" href="{root}/assets/style.css"><link rel="stylesheet" href="{root}/assets/chrome.css">{extra}</head>
<body>
"""


def crumbs(root, trail):
    """Top band: wordmark home link, breadcrumb trail, Vault/App/Website links."""
    parts = "".join(f'<span class="sep">/</span><a href="{e(h)}">{e(t)}</a>' if h else f'<span class="sep">/</span><span>{e(t)}</span>' for t, h in trail)
    return (f'<div class="band"><div class="wrap"><nav class="crumbs" aria-label="Breadcrumb"><a class="home" href="{root}/">'
            f'<img src="{root}/assets/img/wordmark-white.svg" alt="Vaultscapes"></a>{parts}</nav>'
            f'<nav class="links"><a href="{VAULT}">Vault</a><a href="{PLAY}">App</a><a href="{WEB}">Website</a></nav></div></div>\n')


def site_footer(root=None):
    return (f'<footer class="vs-foot"><div class="in">'
            f'<a class="gp" href="{PLAY}" aria-label="Get it on Google Play"><img src="{BADGE}" alt="Get it on Google Play" width="180" height="53"></a>'
            f'<div class="btns"><a class="vs-btn" href="{VAULT}">Vault ↗</a><a class="vs-btn" href="{WEB}">Website ↗</a>'
            f'<a class="vs-btn vs-ghost" href="{REPO_URL}">GitHub ↗</a></div>'
            f'<p>Vaultscapes · an organised collection of academic resources for students.</p></div></footer>\n')


def toast_script(root):
    return f'<script src="{root}/assets/site.js" defer></script>\n'


def page(root, title, desc, trail, hero, body):
    return (head(root, title, desc) + crumbs(root, trail) + f'<main class="wrap">\n{hero}\n{body}\n</main>\n'
            + site_footer() + toast_script(root) + "</body></html>\n")


def hero(kicker, h1, lede, count_html="", img=None):
    pic = f'<figure class="hero-img"><img src="{e(img)}" alt="" loading="eager"></figure>' if img else ""
    cnt = f'<div class="count">{count_html}</div>' if count_html else ""
    return (f'<header class="hero"><p class="kicker">{e(kicker)}</p><h1>{e(h1)}</h1>\n'
            f'<p>{e(lede)}</p>\n{cnt}</header>{pic}')


# ---------------------------------------------------------------- rows and cards
def row(href, rid, title, meta="", vault=None, ext=""):
    small = f"<small>{e(meta)}</small>" if meta else ""
    attr = f' data-vault="{e(vault)}"' if vault else ""
    return (f'<li><a class="row" href="{e(href)}"{attr}><span class="id">{e(rid)}</span>'
            f'<span class="t">{e(title)}{small}</span><span class="go" aria-hidden="true">{"↗" if vault else "→"}</span></a>{ext}</li>')


def section(i, title, count_txt, rows, cls=""):
    return (f'<section class="{cls}"><h2><span class="n">{pad(i)}</span>{e(title)}<span class="c">{e(count_txt)}</span></h2>'
            f'<ol class="rows">{"".join(rows)}</ol></section>')


def card(href, img, label, sub, vault=None, msg=None):
    attr = (f' data-vault="{e(vault)}"' if vault else "") + (f' data-msg="{e(msg)}"' if msg else "")
    pic = f'<img src="{e(img)}" alt="" loading="lazy">' if img else f'<span class="ph">{e(label.split(" ")[0])}</span>'
    return (f'<li><a class="card" href="{e(href)}"{attr}><span class="pic">{pic}</span>'
            f'<span class="lab"><b>{e(label)}</b><small>{e(sub)}</small></span></a></li>')


# ---------------------------------------------------------------- injected chrome for note/lab pages
CHROME_RE = re.compile(r"\n?<!-- vs-(nav|foot|head) -->.*?<!-- /vs-\1 -->\n?", re.S)
OLD_NAV_RE = re.compile(r"<!-- vl-nav -->.*?<!-- /vl-nav -->\n?", re.S)


def nav_bar(back_href, back_txt, sem_href, sem_txt, prev, nxt, extra=""):
    p = f'<a href="{e(prev[0])}" title="{e(prev[1])}">← {e(prev[2])}</a>' if prev else '<span class="x">← Prev</span>'
    n = f'<a href="{e(nxt[0])}" title="{e(nxt[1])}">{e(nxt[2])} →</a>' if nxt else '<span class="x">Next →</span>'
    return ('<!-- vs-nav -->\n<nav class="vl-nav" aria-label="Vaultscapes"><div class="in">'
            f'<div class="g"><a href="{e(back_href)}">← {e(back_txt)}</a><a class="h" href="{e(sem_href)}">{e(sem_txt)}</a><a class="h" href="../../">Home</a></div>'
            f'<div class="g">{extra}{p}{n}</div></div></nav>\n<!-- /vs-nav -->\n')


def inject(path, head_html, nav, foot):
    html = OLD_NAV_RE.sub("", CHROME_RE.sub("", path.read_text(encoding="utf-8")))
    html = html.replace("</head>", f"\n<!-- vs-head -->\n{head_html}\n<!-- /vs-head -->\n</head>", 1)
    html = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + "\n" + nav, html, count=1)
    html = html.replace("</body>", f"\n<!-- vs-foot -->\n{foot}<!-- /vs-foot -->\n</body>", 1)
    path.write_text(html, encoding="utf-8")


# ---------------------------------------------------------------- build
def main():
    labs = json.loads((SITE / "assets/subjects.json").read_text(encoding="utf-8"))["subjects"]
    notes = json.loads((SITE / "assets/notes.json").read_text(encoding="utf-8"))["subjects"]
    content = {}                                          # (sem, code) -> {"labs": s, "notes": s}
    for s in labs:
        content.setdefault((s["semester"], s["code"]), {})["labs"] = s
    for s in notes:
        content.setdefault((s["semester"], s["code"]), {})["notes"] = s

    # ---------- home
    cards, total_pages = [], 0
    sems = {}
    for n in SEMS:
        subs = semester_subjects(n)
        sems[n] = subs
        here = [k for k in content if k[0] == f"sem-{n}"]
        sub = f"Year {YEAR[n]} · " + (f"{plural(len(subs), 'subject')}" if subs else "Coming soon")
        if here:
            sub += " · web notes and labs"
        cards.append(card(f"./sem-{n}/", f"./assets/img/sem-{n}.webp", f"Sem {n} / BTECH", sub))
    for v in content.values():
        total_pages += len(v.get("notes", {}).get("modules", [])) + len(v.get("labs", {}).get("labs", []))
    body = (f'<section class="cards-sec"><h2><span class="n">01</span>Course Structure<span class="c">8 semesters</span></h2>'
            f'<ol class="cards">{"".join(cards)}</ol></section>')
    (SITE / "index.html").write_text(page(
        ".", "Vaultscapes · Notes and Visual Labs", "Semester-wise web notes and interactive visual labs from Vaultscapes.",
        [], hero("B.Tech CSE + IT", "Vaultscapes",
                 "From scattered chaos to structured clarity. Semester-wise notes you can read on the web and interactive labs you can run in your browser.",
                 f"<b>{pad(total_pages)}</b>Web pages", "./assets/img/banner.webp"), body), encoding="utf-8")

    # ---------- semesters
    for n in SEMS:
        subs, d = sems[n], SITE / f"sem-{n}"
        d.mkdir(parents=True, exist_ok=True)
        groups = {}
        for c in subs:
            groups.setdefault(c["group"], []).append(c)
        body, i = "", 0
        for g, lst in groups.items():
            i += 1
            items = []
            for c in lst:
                has = content.get((f"sem-{n}", c["code"]))
                if has:
                    parts = []
                    if has.get("notes"): parts.append(plural(len(has["notes"]["modules"]), "module note"))
                    if has.get("labs"): parts.append(plural(len(has["labs"]["labs"]), "interactive lab"))
                    items.append(card(f'./{c["code"].lower()}/', icon_url(n, c["icon"]) and "../" + icon_url(n, c["icon"]), c["title"], " · ".join(parts)))
                else:
                    items.append(card(c["vault"], icon_url(n, c["icon"]) and "../" + icon_url(n, c["icon"]), c["title"], "Resources on the Vault ↗", vault=c["vault"]))
            body += (f'<section class="cards-sec"><h2><span class="n">{pad(i)}</span>{e(g)}<span class="c">{plural(len(lst), "subject")}</span></h2>'
                     f'<ol class="cards subj">{"".join(items)}</ol></section>')
        if not subs:
            body = (f'<section class="cards-sec"><h2><span class="n">01</span>Subjects</h2><div class="msg">Semester {n} resources are not on the Vault yet. '
                    f'<a href="{VAULT}">Open the Vault ↗</a></div></section>')
        online = sum(1 for c in subs if (f"sem-{n}", c["code"]) in content)
        (d / "index.html").write_text(page(
            "..", f"Semester {n} · Vaultscapes", f"Semester {n} subjects: web notes, visual labs and Vault resources.",
            [(f"Sem {n}", None)],
            hero(f"Year {YEAR[n]} · Semester {n}", f"Semester {n}",
                 "Subjects with web notes or labs open here. Every other subject opens its resource page on the Vault.",
                 f"<b>{pad(online)}</b>Subjects on the web" if subs else ""), body), encoding="utf-8")

    # ---------- subjects
    for (sem, code), has in content.items():
        n = int(sem.split("-")[1])
        meta = next((c for c in sems.get(n, []) if c["code"] == code), {"title": code, "name": "", "vault": f"{VAULT}/{sem}"})
        name = meta["name"] or (has.get("labs") or {}).get("name", "")
        folder = SITE / sem / code.lower()
        folder.mkdir(parents=True, exist_ok=True)
        body, i, sub_parts = "", 0, []
        head_html = '<link rel="stylesheet" href="../../assets/chrome.css">'
        foot = site_footer()

        if has.get("notes"):
            mods = has["notes"]["modules"]
            sub_parts.append(plural(len(mods), "module note"))
            rows = []
            for k, m in enumerate(mods):
                ext = (f'<span class="dl"><a href="{e(m["pdf"])}" title="Open PDF">PDF ↗</a>'
                       f'<a href="{e(m["download"])}" title="Download PDF">Download ⤓</a></span>')
                rows.append(row(quote(m["file"]), f'M{m["no"]}', m["title"], "Read on the web", ext=ext))
                prev = (quote(mods[k - 1]["file"]), mods[k - 1]["title"], f'M{mods[k - 1]["no"]}') if k else None
                nxt = (quote(mods[k + 1]["file"]), mods[k + 1]["title"], f'M{mods[k + 1]["no"]}') if k + 1 < len(mods) else None
                extra = f'<a href="{e(m["pdf"])}">PDF ↗</a><a href="{e(m["download"])}">⤓</a>'
                inject(folder / m["file"], head_html + '\n<link rel="stylesheet" href="../../assets/notes-web.css">',
                       nav_bar("./", f"{code} notes", "../", f"Sem {n}", prev, nxt, extra), foot)
            i += 1
            body += section(i, "Notes", plural(len(mods), "module"), rows, "notes")

        if has.get("labs"):
            s = has["labs"]
            by_id = {l["id"]: l for l in s["labs"]}
            groups = s.get("groups") or [{"title": "Labs", "labs": [l["id"] for l in s["labs"]]}]
            order = [by_id[x] for g in groups for x in g["labs"] if x in by_id]
            order += [l for l in s["labs"] if l not in order]
            sub_parts.append(plural(len(order), "interactive lab"))
            for k, l in enumerate(order):
                prev = (quote(order[k - 1]["file"]), order[k - 1]["title"], order[k - 1]["id"]) if k else None
                nxt = (quote(order[k + 1]["file"]), order[k + 1]["title"], order[k + 1]["id"]) if k + 1 < len(order) else None
                inject(folder / l["file"], head_html + "\n<style>:root{color-scheme:light}</style>", nav_bar("./", f"{code} labs", "../", f"Sem {n}", prev, nxt), foot)
            for g in groups:
                i += 1
                ls = [by_id[x] for x in g["labs"] if x in by_id]
                body += section(i, g["title"], plural(len(ls), "lab"), [row(quote(l["file"]), l["id"], l["title"]) for l in ls])

        body += (f'<p class="vault-link">More for {e(code)} on the Vault: syllabus, PYQs and shared notes. '
                 f'<a href="{e(meta["vault"])}">Open {e(code)} on the Vault ↗</a></p>')
        (folder / "index.html").write_text(page(
            "../..", f"{code} · {name} · Vaultscapes", f"{code} {name}: " + ", ".join(sub_parts) + ".",
            [(f"Sem {n}", "../"), (code, None)],
            hero(f"{code} · Semester {n}", name or code,
                 " ".join(x for x in ["Read each module on the web, open it as a PDF or download it." if has.get("notes") else "",
                                      "Open any lab to step through it in your browser." if has.get("labs") else ""] if x),
                 f"<b>{pad(len(has.get('notes', {}).get('modules', [])) + len(has.get('labs', {}).get('labs', [])))}</b>" + " · ".join(sub_parts)), body),
            encoding="utf-8")
        print(f"{sem}/{code.lower()}: " + ", ".join(sub_parts))

    # ---------- old lab URLs (/<code>/...) redirect to /sem-N/<code>/...
    for s in labs:
        old = SITE / s["code"].lower()
        old.mkdir(exist_ok=True)
        for f in ["index.html"] + [l["file"] for l in s["labs"]]:
            tgt = f'../{s["semester"]}/{s["code"].lower()}/{"" if f == "index.html" else f}'
            (old / f).write_text(f'<!doctype html><meta charset="utf-8"><title>Moved</title><link rel="canonical" href="{tgt}">'
                                 f'<meta http-equiv="refresh" content="0;url={tgt}"><script>location.replace("{tgt}"+location.hash)</script>'
                                 f'<a href="{tgt}">This page moved here.</a>\n', encoding="utf-8")
    print("site built:", SITE.relative_to(REPO))


if __name__ == "__main__":
    main()
