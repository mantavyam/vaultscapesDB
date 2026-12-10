#!/usr/bin/env python3
"""Rewrite the Sem-6 notes HTML into the Swiss IKB notes template (same DOM as the Sem-7 web notes).

usage: python3 utility/legacy-notes/convert.py <src-dir> <out-dir>
  needs: pip install beautifulsoup4; (cd utility/legacy-notes && npm install) for KaTeX.
  Edit FILES below: one entry per source file (code, module no, subject, title, Drive PDF id, heading map).
then: python3 utility/add-notes.py <out-dir> <out-dir>/notes.csv sem-6 && python3 utility/build-visual-labs.py
"""
import html as H
import json
import re
import subprocess
import sys
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Comment, Tag

HERE = Path(__file__).resolve().parent
BASE_CSS = (HERE / "swiss.css").read_text(encoding="utf-8")
S6_CSS = (HERE / "s6.css").read_text(encoding="utf-8")
WM = (HERE / "wm.b64").read_text().strip() if (HERE / "wm.b64").exists() else ""

VAULT = "https://mantavyam.gitbook.io/vaultscapes/sem-6"
APP = "https://play.google.com/store/apps/details?id=com.mantavyam.vaultscapes"
SITE = "https://vaultscapes.in/"
DEMO = "https://youtu.be/OgTFFl5Nnuo?si=uig056UwmFmHs_0p"

def drive(i):
    return (f"https://drive.google.com/file/d/{i}/view?usp=drivesdk", f"https://drive.google.com/uc?export=download&id={i}")

# file stem -> metadata. lv maps source heading tag(.class) to S (section) / 3 / 4 / 5
FILES = {
    "CSE602-QA-M1_Quantitative_Aptitude_Notes": dict(code="CSE602", no=1, subj="Quantitative Aptitude", title="Arithmetic Fundamentals",
        pdf="1JWPrmqFT5eGM6RHlyswr4GIxWy0Gnh9G", lv={"h2.module-title": "S", "h3": 3, "part-header": 4, "h4": 5}),
    "CSE603-M1-IOT-NOTES-vaultscapes": dict(code="CSE603", no=1, subj="Internet of Things", title="Introduction to the Internet of Things",
        pdf="1ok7u-9RqbreGHykn6tGuENwwxjibMFPZ", lv={"h2": "S", "h3": 3, "h4": 4, "h5": 5}),
    "CSE603-M2-IOT-NOTES-vaultscapes": dict(code="CSE603", no=2, subj="Internet of Things", title="Architectural Overview and Technology Fundamentals",
        pdf="1xYBsB_ObWCuJYL0Y8Kd1J-LdF2ZA20CA", lv={"part-header": "S", "h2": 3, "h3": 4, "h4": 5, "h5": 5}),
    "CSE603-M3-IOT-NOTES-vaultscapes": dict(code="CSE603", no=3, subj="Internet of Things", title="The Arduino Platform",
        pdf="13JzXbpl67W-TE8K08K44sUEOIqJwFUv0", lv={"part-header": "S", "h2": 3, "h3": 4, "h4": 5, "h5": 5}),
    "CSE603-M4-IOT-NOTES-vaultscapes": dict(code="CSE603", no=4, subj="Internet of Things", title="Arduino Programming and Sensor Interfacing",
        pdf="1osAfxez-YVCkwZlDtW6OYgCAXcHOxaTU", lv={"part-header": "S", "h2": 3, "h3": 4, "h4": 5, "h5": 5}),
    "CSE604-PST_Module1_Notes": dict(code="CSE604", no=1, subj="Problem Solving Techniques", title="Programming in C, Part 1",
        pdf="14ixF3JmS2WwTlQw-DP-NjZmM3Q5nEmyT", lang="C", lv={"h1": "S", "h2": 3, "h3": 4, "h4": 5}),
    "CSE604-PST_Module2_Notes": dict(code="CSE604", no=2, subj="Problem Solving Techniques", title="Programming in C, Part 2",
        pdf="1jrDMBVk2Z3klqQCjjig_92QYxXo5l62d", lang="C", lv={"h1": "S", "h2": 3, "h3": 4, "h4": 5}),
    "CSE604-PST_Module3_Notes": dict(code="CSE604", no=3, subj="Problem Solving Techniques", title="Object-Oriented Programming in C++",
        pdf="1bN2JVWt1vBR-4UDGbnGaukuEFLXvg5a_", lang="C++", lv={"h1": "S", "h2": 3, "h3": 4, "h4": 5}),
    "CSE605-SE_Module1_Notes": dict(code="CSE605", no=1, subj="Software Engineering", title="Introduction to Software Engineering",
        pdf="1UO2wpGe7CLkSmcVndcvauNhKKbqBNSjI", lv={"h2.section-title": "S", "h3": 3, "h4": 4, "h5": 5}),
    "CSE605-SE_Module2_Notes": dict(code="CSE605", no=2, subj="Software Engineering", title="Software Metrics and Project Planning",
        pdf="1S_Emn1_l4hCjwLGAQs1smS1Zr_z2AYHT", lv={"h1.sec-title": "S", "h2": 3, "h3": 4, "h4": 5}),
    "IT601-CN_Module1_Notes": dict(code="IT601", no=1, subj="Computer Networks", title="Introduction to Data Communications",
        pdf="1FWkfThKm9VE4HjknYpx7MtiYBBjCLOer", lv={"h2.section-title": "S", "h3": 3, "h4": 4, "h5": 5}),
    "IT601-CN_Module2_Notes": dict(code="IT601", no=2, subj="Computer Networks", title="Data Link Layer",
        pdf="1h0uZaiXdBxuObbD71lZbSEUZw2dGikFJ", lv={"h2.section-title": "S", "h3": 3, "h4": 4, "h5": 5}),
}

# wrappers whose content is skipped entirely
DROP = {"cover", "toc", "toc-page", "page-header", "outline-page", "outline-box", "section-divider", "section-label",
        "section-num", "module-tag", "concept-num", "section-rule", "print-break-marker"}
INLINE = {"a", "strong", "b", "em", "i", "code", "span", "sup", "sub", "br", "u", "small", "mark", "kbd", "abbr", "s", "del", "ins", "q", "cite", "var", "samp"}
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-⛿⭐⭕️‍✅❌❗❓]")

def esc(s):
    return H.escape(s, quote=False)

def cls(t):
    return set(t.get("class") or []) if isinstance(t, Tag) else set()

def ctext(t):
    return re.sub(r"\s+", " ", EMOJI.sub("", t.get_text(" "))).strip()


class Conv:
    def __init__(self, meta, soup):
        self.m = meta
        self.soup = soup
        self.lv = meta["lv"]
        self.fig = 0
        self.lang = meta.get("lang")

    # ---------- inline ----------
    def inline(self, node):
        out = []
        for c in node.children:
            if isinstance(c, Comment):
                continue
            if isinstance(c, NavigableString):
                out.append(esc(EMOJI.sub("", str(c))))
                continue
            if not isinstance(c, Tag):
                continue
            n = c.name
            if n in ("script", "style"):
                continue
            if n == "br":
                out.append("<br>")
            elif n in ("strong", "b"):
                inner = self.inline(c)
                out.append(f"<strong>{inner}</strong>" if inner.strip() else inner)
            elif n in ("em", "i"):
                inner = self.inline(c)
                out.append(f"<em>{inner}</em>" if inner.strip() else inner)
            elif n in ("code", "kbd", "samp", "var"):
                out.append(f"<code>{esc(c.get_text())}</code>")
            elif n in ("sup", "sub"):
                out.append(f"<{n}>{self.inline(c)}</{n}>")
            elif n == "a":
                href = c.get("href", "")
                inner = self.inline(c)
                out.append(f'<a href="{H.escape(href)}">{inner}</a>' if href and not href.startswith("#") else inner)
            elif n == "span" and "formula" in cls(c):
                out.append(f'<span class="fx-i">{self.inline(c)}</span>')
            elif n == "img":
                continue
            else:
                out.append(self.inline(c))
        return "".join(out)

    def para(self, html_, klass=None):
        s = re.sub(r"^(\s|<br>)+|(\s|<br>)+$", "", html_)
        s = re.sub(r"\s+", " ", s)
        if not s:
            return ""
        k = f' class="{klass}"' if klass else ""
        return f"<p{k}>{s}</p>"

    # ---------- heading role ----------
    def role(self, t):
        if not isinstance(t, Tag):
            return None
        c = cls(t)
        if "part-header" in c and "part-header" in self.lv:
            return self.lv["part-header"]
        if t.name in ("h1", "h2", "h3", "h4", "h5", "h6"):
            for k in [f"{t.name}.{x}" for x in c] + [t.name]:
                if k in self.lv:
                    return self.lv[k]
        return None

    def head_parts(self, t):
        """(number, title) for a heading element or part-header."""
        c = cls(t)
        if "part-header" in c:
            num = t.find(class_=re.compile("part-letter|part-num"))
            h = t.find(["h2", "h3"]) or t.find(class_="part-label")
            return (ctext(num).replace("Part", "").strip() if num else ""), ctext(h) if h else ctext(t)
        txt = ctext(t)
        if t.parent is not None and "concept-title-bar" in cls(t.parent):
            n = t.parent.find(class_="concept-num")
            return (ctext(n) if n else ""), txt
        txt = re.sub(r"^(Module|Part|Section|Unit)\s+[\dIVX]+\s*[—:–-]\s*", "", txt)
        m = re.match(r"^((?:\d+\.)*\d+|[a-z]\)|[A-Z]\.)\s*[.:)]?\s*(?:[—–-]\s+)?(.+)$", txt)
        if m and not re.match(r"^\d+\s*(bit|byte|kb|mb|v|ms|hz)", txt, re.I):
            return m.group(1).rstrip(".)"), m.group(2)
        return "", txt

    # ---------- blocks ----------
    def walk(self, node, inner=False):
        """Return list of events: ('h', level, num, title) or ('b', html)."""
        ev, run = [], []

        def flush():
            if run:
                frag = BeautifulSoup("", "html.parser").new_tag("div")
                for r in run:
                    frag.append(r.__copy__() if isinstance(r, Tag) else NavigableString(str(r)))
                p = self.para(self.inline(frag))
                if p:
                    ev.append(("b", p))
                run.clear()

        for c in list(node.children):
            if isinstance(c, Comment):
                continue
            if isinstance(c, NavigableString):
                if str(c).strip():
                    run.append(c)
                continue
            if not isinstance(c, Tag):
                continue
            if c.name in INLINE and not (cls(c) & {"section-label"}) and not c.find(["div", "p", "ul", "ol", "table", "pre", "h1", "h2", "h3", "h4", "h5", "img"]):
                run.append(c)
                continue
            flush()
            ev += self.block(c, inner)
        flush()
        return ev

    def block(self, t, inner):
        n, c = t.name, cls(t)
        if n in ("script", "style", "nav", "header") and not c & {"module-header"}:
            if n == "header" and t.find(["h1", "h2"]):
                pass
            else:
                return []
        if c & DROP or t.get("id") in ("toc",):
            return []
        r = self.role(t)
        if r is not None and not inner:
            num, title = self.head_parts(t)
            return [("h", r, num, title)]
        if n in ("h1", "h2", "h3", "h4", "h5", "h6"):
            if not inner and n == "h1":
                return []  # stray document titles
            return [("b", self.para(self.inline(t), "ct"))]
        if "concept-title-bar" in c:
            return self.walk(t, inner)
        # ----- components -----
        if c & {"def", "def-box"}:
            return [("b", self.box(t, "def", "Definition", ["def-term", "def-label"]))]
        if c & {"callout", "insight", "warn", "kp-box", "warn-box", "infobox", "note-box", "note"} and n == "div":
            warn = bool(c & {"warn", "warn-box", "red", "callout-warn"})
            deflt = "Warning" if warn else ("Key point" if "kp-box" in c else "Note")
            return [("b", self.box(t, "warn" if warn else "note", deflt,
                                   ["callout-label", "callout-title", "insight-title", "warn-title", "infobox-label", "note-label"]))]
        if c & {"formula", "formula-box", "formula-box-wide"} and n == "div":
            return [("b", self.box(t, "fx", "Formula", ["formula-title", "f-label"]))]
        if c & {"formula-grid", "pattern-grid", "compare-grid", "card-grid", "two-col"}:
            cells = []
            for k in t.find_all(recursive=False):
                cells.append(self.cell(k))
            return [("b", f'<div class="cells">{"".join(cells)}</div>')]
        if c & {"pattern-chip", "compare-card"}:
            return [("b", f'<div class="cells one">{self.cell(t)}</div>')]
        if c & {"algo-box"}:
            return [("b", self.algo(t))]
        if c & {"algo-example", "example-block"}:
            return [("b", self.box(t, "ex", "Worked example", ["ex-label", "ex-header"]))]
        if "ans-box" in c:
            return [("b", self.para(self.inline(t), "ans"))]
        if "layer-stack" in c:
            return [("b", self.rows(t))]
        if c & {"summary", "summary-box", "summary-card"}:
            return [("b", self.box(t, "sum", "Summary", ["summary-title"], heads=True))]
        if c & {"arch-diagram"}:
            pre = t.find("pre")
            cap = t.find(class_="arch-caption")
            return [("b", self.ascii(pre.get_text() if pre else t.get_text(), ctext(cap) if cap else ""))]
        if "diagram" in c and n == "div":
            return [("b", self.ascii(self.pre_text(t), ""))]
        if "code-block" in c:
            return [("b", self.code(self.div_code(t)))]
        if c & {"fig", "img-block"} or n == "figure":
            img = t.find("img")
            cap = t.find(class_=re.compile("caption")) or t.find("figcaption")
            return [("b", self.figure(img, ctext(cap) if cap else ""))] if img else []
        if n == "img":
            return [("b", self.figure(t, t.get("alt", "")))]
        if c & {"module-desc", "sec-desc"}:
            return [("b", self.para(self.inline(t), "lede"))]
        # ----- plain html -----
        if n == "p":
            if t.find(["img"]):
                ev = [("b", self.figure(i, i.get("alt", ""))) for i in t.find_all("img")]
                return ev
            return [("b", self.para(self.inline(t)))]
        if n in ("ul", "ol"):
            return [("b", self.lst(t))]
        if n == "table":
            return [("b", self.table(t))]
        if c & {"table-wrap", "tbl-wrap"}:
            tb = t.find("table")
            return [("b", self.table(tb))] if tb else []
        if n == "pre":
            txt = t.get_text()
            if re.search(r"[┌│─└▶]|\+-{3,}|\n\s*\|\s*\n|^\s*v\s*$", txt, re.M) and not re.search(r";\s*$|#include|\{\s*$", txt, re.M):
                return [("b", self.ascii(txt, ""))]
            return [("b", self.code(txt))]
        if n == "blockquote":
            return [("b", self.box(t, "note", "Note", []))]
        if n == "hr":
            return []
        if n in ("dl",):
            items = "".join(f"<li><strong>{self.inline(d)}</strong> {self.inline(d.find_next_sibling('dd')) if d.find_next_sibling('dd') else ''}</li>" for d in t.find_all("dt"))
            return [("b", f"<ul>{items}</ul>")]
        # transparent wrapper
        return self.walk(t, inner)

    def body_of(self, t, skip_classes, heads=False):
        """Render a component's inner blocks, removing its label element. Returns (label, html)."""
        t = t.__copy__()
        label = ""
        for k in skip_classes:
            el = t.find(class_=k)
            if el:
                label = ctext(el)
                el.decompose()
                break
        if heads and not label:
            h = t.find(["h4", "h5", "h6"])
            if h:
                label = ctext(h)
                h.decompose()
        if not label:
            first = next((x for x in t.children if isinstance(x, Tag) or (isinstance(x, NavigableString) and x.strip())), None)
            if isinstance(first, Tag) and first.name == "p":
                first = next((x for x in first.children if isinstance(x, Tag) or (isinstance(x, NavigableString) and x.strip())), None)
            if isinstance(first, Tag) and first.name in ("strong", "b"):
                tx = ctext(first)
                if tx.endswith(":") and len(tx) < 60:
                    label = tx.rstrip(":").strip()
                    first.decompose()
        ev = self.walk(t, inner=True)
        return label, "".join(h for k, h in ev if k == "b")

    def box(self, t, kind, deflt, skip, heads=False):
        label, body = self.body_of(t, skip, heads)
        label = label or deflt
        if kind == "fx" and "katex" not in body and "\\(" not in body and "\\[" not in body:
            kind = "fx mono"
        return f'<div class="box {kind}"><div class="box-l">{esc(label)}</div><div class="box-b">{body}</div></div>'

    def cell(self, k):
        c = cls(k)
        if c & {"formula-box", "formula"}:
            label, body = self.body_of(k, ["f-label", "formula-title"])
            kind = "" if ("\\(" in body or "\\[" in body) else " mono"
            return f'<div class="cell fx{kind}"><div class="box-l">{esc(label or "Formula")}</div><div class="box-b">{body}</div></div>'
        if c & {"infobox"}:
            label, body = self.body_of(k, ["infobox-label"])
            kind = " warn" if "red" in c else ""
            return f'<div class="cell{kind}"><div class="box-l">{esc(label)}</div><div class="box-b">{body}</div></div>'
        label, body = self.body_of(k, ["chip-tag", "infobox-label"], heads=True)
        return f'<div class="cell"><div class="box-l">{esc(label)}</div><div class="box-b">{body}</div></div>' if label else f'<div class="cell"><div class="box-b">{body}</div></div>'

    def algo(self, t):
        hd = t.find(class_="algo-header")
        num = ctext(hd.find(class_="algo-num")) if hd and hd.find(class_="algo-num") else ""
        title = ctext(hd.find(class_="algo-title")) if hd and hd.find(class_="algo-title") else ""
        tag = ctext(hd.find(class_="algo-tag")) if hd and hd.find(class_="algo-tag") else ""
        body = t.find(class_="algo-body") or t
        ev = self.walk(body, inner=True)
        inner = "".join(h for k, h in ev if k == "b")
        n = f"Approach {int(num):02d}" if num.isdigit() else "Approach"
        tg = f'<span class="algo-tag">{esc(tag)}</span>' if tag else ""
        return (f'<div class="box algo"><div class="algo-h"><div class="box-l">{n}{tg}</div>'
                f'<div class="algo-t">{esc(title)}</div></div><div class="box-b">{inner}</div></div>')

    def rows(self, t):
        out = []
        for L in t.find_all(class_="layer", recursive=False):
            k = L.find(class_="layer-num")
            b = L.find(class_="layer-body")
            v = self.inline(b) if b else ""
            v = re.sub(r"</strong>\s*(?:<[^>]+>\s*)*—\s*", "</strong> ", v, count=1)
            v = re.sub(r"\s+", " ", v).strip()
            v = re.sub(r"^<strong>(.*?)</strong>\s*", r'<span class="rk">\1</span>', v, count=1)
            out.append(f'<div class="row"><div class="rn">{esc(ctext(k)) if k else ""}</div><div class="rv">{v}</div></div>')
        return f'<div class="rows">{"".join(out)}</div>'

    def lst(self, t):
        tagn = "ol" if t.name == "ol" or cls(t) & {"steps", "step-list", "algo-steps"} else "ul"
        items = []
        for li in t.find_all("li", recursive=False):
            li = li.__copy__()
            for s in li.find_all(class_="step-num"):
                s.decompose()
            sub = [x.extract() for x in li.find_all(["ul", "ol"], recursive=False)]
            sc = li.find(class_="step-content")
            if sc:
                inner = self.inline(sc)
                inner = re.sub(r"^\s*<strong>(.*?)</strong>\s*", r"<strong>\1</strong> — ", inner, count=1)
            else:
                # list items with block children (pre, tables)
                if li.find(["pre", "table", "div", "p"]):
                    ev = self.walk(li, inner=True)
                    inner = "".join(h for k, h in ev if k == "b")
                    inner = re.sub(r"^<p>(.*?)</p>", r"\1", inner, count=1, flags=re.S)
                else:
                    inner = self.inline(li)
            inner = re.sub(r"\s+", " ", inner).strip()
            items.append(f"<li>{inner}{''.join(self.lst(s) for s in sub)}</li>")
        return f"<{tagn}>{''.join(items)}</{tagn}>"

    def table(self, t):
        rows = []
        for tr in t.find_all("tr"):
            cells = []
            for cell in tr.find_all(["th", "td"], recursive=False):
                span = "".join(f' {a}="{cell[a]}"' for a in ("colspan", "rowspan") if cell.get(a))
                inner = self.inline(cell) if not cell.find(["ul", "ol", "pre", "p"]) else "".join(h for k, h in self.walk(cell, inner=True) if k == "b")
                cells.append(f"<{cell.name}{span}>{re.sub(r'\s+', ' ', inner).strip()}</{cell.name}>")
            head = tr.parent.name == "thead" or all(x.name == "th" for x in tr.find_all(["th", "td"], recursive=False))
            rows.append((head, f"<tr>{''.join(cells)}</tr>"))
        th = "".join(r for h, r in rows if h)
        tb = "".join(r for h, r in rows if not h)
        return f'<div class="tbl"><table>{f"<thead>{th}</thead>" if th else ""}<tbody>{tb}</tbody></table></div>'

    def div_code(self, t):
        t = t.__copy__()
        for s_ in t.find_all(string=True):
            s_.replace_with(re.sub(r"\s*\n\s*", " ", str(s_)))
        for br in t.find_all("br"):
            br.replace_with("\n")
        out, d = [], 0
        for ln in t.get_text().split("\n"):
            ln = ln.strip()
            if ln.startswith("}"):
                d = max(0, d - 1)
            out.append("    " * d + ln)
            d += ln.count("{") - ln.count("}") + (1 if ln.startswith("}") else 0)
            d = max(0, d)
        return "\n".join(out)

    def pre_text(self, t):
        t = t.__copy__()
        for br in t.find_all("br"):
            br.replace_with("\n")
        txt = t.get_text()
        return txt

    def ascii(self, txt, cap):
        txt = txt.strip("\n").rstrip()
        lines = txt.split("\n")
        ind = min((len(l) - len(l.lstrip()) for l in lines if l.strip()), default=0)
        txt = "\n".join(l[ind:].rstrip() for l in lines)
        w = max((len(l) for l in txt.split("\n")), default=1)
        fs = max(6.2, min(8.4, 190 * 2.835 / (w * 0.62 + 2) / 1.0 * 0.95)) if w > 60 else 8.4
        capt = f'<figcaption><span class="fig-idx">DIAGRAM</span><span class="fig-cap">{esc(cap)}</span></figcaption>' if cap else ""
        return f'<figure class="ascii"><pre style="font-size:{fs:.2f}pt">{esc(txt)}</pre>{capt}</figure>'

    def code(self, txt):
        txt = txt.strip("\n").rstrip()
        lines = txt.split("\n")
        ind = min((len(l) - len(l.lstrip()) for l in lines if l.strip()), default=0)
        txt = "\n".join(l[ind:].rstrip() for l in lines)
        lang = self.lang or ("Arduino" if self.m["code"] == "CSE603" else "C" if re.search(r"#include|int\s+\w+\s*\(", txt) else "")
        if not re.search(r"[;{}]|#include|\w+\(.*\)", txt):
            lang = "Text"
        if lang == "Arduino" and re.search(r"^AT\+|^AT\b", txt, re.M) and not re.search(r";", txt):
            lang = "AT commands"
        if lang == "Arduino" and re.search(r"^\s*(import|def|print\()", txt, re.M):
            lang = "Python"
        lab = f'<figcaption class="code-lang">{esc(lang)}</figcaption>' if lang else ""
        return f'<figure class="code">{lab}<pre><code>{esc(txt)}</code></pre></figure>'

    def figure(self, img, cap):
        if any(b in img.get("src", "") for b in ("researchgate.net",)):
            return ""  # not displayable in browsers (403 / .tif)
        self.fig += 1
        src = img.get("src", "")
        alt = img.get("alt", "") or cap
        cap = re.sub(r"^(Figure|Fig\.?)\s*[\d.]*\s*[:—–-]?\s*", "", cap).strip() or alt
        return (f'<div class="fig-unit"><figure class="img"><div class="frame"><img src="{H.escape(src)}" alt="{H.escape(alt)}" loading="lazy"></div>'
                f'<figcaption><span class="fig-idx">FIG {self.fig:02d}</span><span class="fig-cap">{esc(cap)}</span></figcaption></figure></div>')


# ---------- document assembly ----------
def build(stem, src):
    meta = FILES[stem]
    soup = BeautifulSoup(src.read_text(encoding="utf-8"), "html.parser")
    for t in soup.find_all(["script", "style"]):
        t.decompose()
    cv = Conv(meta, soup)
    ev = cv.walk(soup.body)

    # group into sections
    secs, cur, h3 = [], None, None
    pre_blocks = []
    for e in ev:
        if e[0] == "h" and e[1] == "S":
            cur = {"title": e[3], "items": [], "h3": []}
            secs.append(cur)
            continue
        if cur is None:
            if e[0] == "b":
                pre_blocks.append(e[1])
            continue
        cur["items"].append(e)
        if e[0] == "h" and e[1] == 3:
            cur["h3"].append(e[3])
    secs = [s for s in secs if s["items"]]
    if pre_blocks:
        print(f"  note: {len(pre_blocks)} blocks before first section dropped in {stem}: {[b[:90] for b in pre_blocks]}")
    N = len(secs)
    code, no = meta["code"], meta["no"]
    title = meta["title"]
    out_secs, outline = [], []
    n_topics = 0
    for i, s in enumerate(secs, 1):
        k3 = 0
        body = []
        for e in s["items"]:
            if e[0] == "b":
                body.append(e[1])
                continue
            _, lvl, num, t = e
            if lvl == 3:
                k3 += 1
                n_topics += 1
                body.append(f'<h3 class="numbered"><span class="hn">{i}.{k3}</span><span class="ht">{esc(t)}</span></h3>')
            elif lvl == 4:
                hn = f'<span class="hn">{esc(num)}</span>' if num else ""
                body.append(f"<h4>{hn}{esc(t)}</h4>")
            else:
                hn = f'<span class="hn">{esc(num)}</span>' if num else ""
                body.append(f"<h5>{hn}{esc(t)}</h5>")
        lis = "".join(f'<li><span class="hn">{i}.{j}</span><span>{esc(t)}</span></li>' for j, t in enumerate(s["h3"], 1))
        right = f'<ol class="open-r card-fill">{lis}</ol>' if lis else ""
        out_secs.append(
            f'<section class="sec" id="s{i}"><div class="open-keep"><header class="sec-open">'
            f'<div class="chrome-min"><span>{code} · Module {no:02d} · {esc(title)}</span><span>Section {i:02d} / {N:02d}</span></div>'
            f'<div class="open-grid"><div class="open-l"><div class="sec-num">{i:02d}</div><h2 class="sec-title">{esc(s["title"])}</h2></div>{right}</div>'
            f'</header></div><div class="sec-body">{"".join(body)}</div></section>')
        sub = "".join(f"<li>{esc(t)}</li>" for t in s["h3"])
        outline.append(f'<li class="o1"><span class="on">{i:02d}</span>{esc(s["title"])}' + (f"<ul>{sub}</ul>" if sub else "") + "</li>")

    html_ = "\n".join(out_secs)
    n_fig = cv.fig + html_.count('<figure class="ascii"')
    html_ = render_math(html_)
    wm = f'<img src="{WM}" alt="Vaultscapes">' if WM else "Vaultscapes"
    doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>{code} M{no} · {esc(title)}</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{esc(meta['subj'])} ({code}) Module {no}: {esc(title)}. Semester 6 notes from Vaultscapes.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:ital,wght@0,200;0,300;0,400;0,500;0,600;1,200;1,300;1,400&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.47/dist/katex.min.css">
<style>{BASE_CSS}
{S6_CSS}</style>
</head>
<body>
<section class="cover">
  <canvas class="ascii-bg" aria-hidden="true"></canvas>
  <div class="cover-in">
    <div class="cover-top">
      <a class="cover-wm" href="{SITE}">{wm}</a>
      <span class="t-meta on-accent">B.Tech Y3 · Semester 6</span>
    </div>
    <div class="cover-mid">
      <div class="cover-code">{code}</div>
      <div class="cover-subject">{esc(meta['subj'])}</div>
      <div class="cover-module"><span class="cm-no">Module {no:02d}</span>{esc(title)}</div>
    </div>
    <div class="cover-foot">
      <div class="cover-kpis">
        <div><div class="k">{N:02d}</div><div class="l">Sections</div></div>
        <div><div class="k">{n_topics:02d}</div><div class="l">Topics</div></div>
        <div><div class="k">{n_fig:02d}</div><div class="l">Figures</div></div>
      </div>
      <div class="cover-pitch">
        <p>From scattered chaos to structured clarity. Vaultscapes is built for how students learn and designed for how institutions scale—curated semester resources, PYQs, and an AI knowledge base, all in one place.</p>
        <div class="cover-cta"><a class="btn" href="{APP}">Get it on Android</a><a class="demo" href="{DEMO}">Watch Demo</a></div>
      </div>
      <div class="cover-links t-meta on-accent"><a href="{VAULT}">Vault</a><a href="{APP}">App</a><a href="{SITE}">Website</a></div>
    </div>
  </div>
</section>
<div class="flow">
<section class="contents">
  <div class="chrome-min"><span>{code} · Module {no:02d}</span><span>Contents</span></div>
  <div class="t-cat accent">Index</div>
  <h2 class="contents-title">Contents</h2>
  <div class="outline"><ul>{"".join(outline)}</ul></div>
</section>
<main>{html_}</main>
</div>
</body></html>
"""
    return doc, dict(sections=N, topics=n_topics, figs=n_fig)


def render_math(s):
    pat = re.compile(r"\\\[(.+?)\\\]|\\\((.+?)\\\)", re.S)
    items = []
    for m in pat.finditer(s):
        disp = m.group(1) is not None
        tex = H.unescape(m.group(1) if disp else m.group(2))
        tex = re.sub(r"<br>", " ", tex)
        items.append({"tex": tex, "display": disp})
    if not items:
        return s
    js = r"""
const k=require('katex');let d='';process.stdin.on('data',c=>d+=c).on('end',()=>{const a=JSON.parse(d);
console.log(JSON.stringify(a.map(x=>{try{return k.renderToString(x.tex,{displayMode:x.display,throwOnError:true,output:'html'})}catch(e){process.stderr.write('KATEX '+e.message+' :: '+x.tex+'\n');return k.renderToString(x.tex,{displayMode:x.display,throwOnError:false,output:'html'})}})))})"""
    r = subprocess.run(["node", "-e", js], input=json.dumps(items), capture_output=True, text=True, cwd=HERE)
    if r.stderr:
        sys.stderr.write(r.stderr)
    out = iter(json.loads(r.stdout))
    def rep(m):
        h = next(out)
        if m.group(1) is not None:
            return f'<span class="math-block">{h}</span>'
        return h
    return pat.sub(rep, s)


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for stem, meta in FILES.items():
        f = src / f"{stem}.html"
        doc, st = build(stem, f)
        slug = re.sub(r"[^A-Za-z0-9]+", "-", meta["title"]).strip("-")
        name = f"{meta['code']}-M{meta['no']}-{slug}"
        (out / f"{name}.html").write_text(doc, encoding="utf-8")
        v, d = drive(meta["pdf"])
        rows.append((name, v, d))
        print(f"{name}: {st}")
    with open(out / "notes.csv", "w", encoding="utf-8") as fh:
        fh.write("Name,Original Link,Downloadable Link\n")
        for r in rows:
            fh.write(",".join(r) + "\n")


if __name__ == "__main__":
    main()
