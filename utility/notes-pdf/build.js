// Markdown notes -> Swiss-style printable HTML (A4, Firefox-friendly)
// usage: node build.js <input.md> <output.html> [moves.json]   (env: VS_SEM, VS_YEAR, VS_ASSETS)
// The first line of the markdown must be "# CODE — Subject name", the next "## Module N: Title".
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const { execFileSync } = require('child_process');
const MarkdownIt = require('markdown-it');
const katex = require('katex');
const cheerio = require('cheerio');

const [src, out, movesF] = process.argv.slice(2);
const DIMS = fs.existsSync(path.join(__dirname, 'dims.json')) ? JSON.parse(fs.readFileSync(path.join(__dirname, 'dims.json'))) : {};
const MOVES0 = movesF && fs.existsSync(movesF) ? JSON.parse(fs.readFileSync(movesF, 'utf8')) : {};
const PINF = path.join(__dirname, 'pins', path.basename(src, '.md') + '.json');
const PINS = fs.existsSync(PINF) ? JSON.parse(fs.readFileSync(PINF, 'utf8')) : {};
const MOVES = { ...MOVES0, ...PINS };
const HERE = __dirname;
const CACHE = path.join(HERE, 'mmd-cache'); fs.mkdirSync(CACHE, { recursive: true });
let md = fs.readFileSync(src, 'utf8').replace(/\r\n/g, '\n');

// ---------- title lines ----------
const lines = md.split('\n');
const t1 = (lines[0] || '').match(/^#\s+(\S+)\s+[—-]\s+(.+)$/);
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
const CODE = t1 ? t1[1] : path.basename(src).split('-')[0];
const SUBJECT = t1 ? esc(t1[2].trim()) : '';
let modTitle = '', modNo = '';
for (let i = 0; i < 4; i++) {
  const m = (lines[i] || '').match(/^## Module (\d+):\s*(.+)$/);
  if (m) { modNo = m[1]; modTitle = m[2].trim(); }
}
md = md.replace(/^# .*\n/, '').replace(/^## Module \d+:.*\n/m, '');
// take the markdown Outline section for the contents page
let outlineMd = '';
md = md.replace(/^## Outline\n([\s\S]*?)(?=^## )/m, (_, o) => { outlineMd = o; return ''; });
outlineMd = outlineMd.replace(/^-{3,}\s*$/mg, '');
// drop revision / reference sections at the end of each module
md = md.split(/^(?=## )/m).filter(s => !/^## (?:\d+\.\s+)?(?:Quick Revision|Sources|References)\b/i.test(s)).join('');

// ---------- protect math (outside code) ----------
const maths = [];
function mathPh(tex, display) { maths.push({ tex, display }); return `XQM${maths.length - 1}QX`; }
function protectMath(text) {
  text = text.replace(/\\\$/g, 'XQDOLLARQX');
  text = text.replace(/\$\$([\s\S]+?)\$\$/g, (_, t) => mathPh(t.trim(), true));
  text = text.replace(/(?<![\\$\w])\$(?=\S)([^\n$]+?)(?<=\S)\$(?![\w$])/g, (_, t) => mathPh(t, false));
  return text;
}
md = md.split(/(^```[^\n]*\n[\s\S]*?^```[ \t]*$)/m).map((seg, i) => {
  if (i % 2) return seg;                                   // fenced code
  return seg.split(/(`[^`\n]+`)/).map((s, j) => j % 2 ? s : protectMath(s)).join('');
}).join('');

// ---------- markdown ----------
const mdi = new MarkdownIt({ html: true, linkify: true, typographer: false });
let mermaidN = 0;
const defFence = mdi.renderer.rules.fence;
mdi.renderer.rules.fence = (tokens, idx, opts, env, self) => {
  const t = tokens[idx], lang = t.info.trim().split(/\s+/)[0];
  const body = t.content.replace(/\n$/, '');
  if (lang === 'mermaid') return renderMermaid(body);
  const esc = mdi.utils.escapeHtml(body);
  if (!lang) {
    const cols = Math.max(...body.split('\n').map(l => [...l].length));
    // fit the widest line into the 178 mm text column (JetBrains Mono ~0.6em advance)
    const pt = Math.min(8.2, Math.max(5.2, (184 / (cols * 0.6)) * 2.835));
    return `<figure class="ascii"><pre style="font-size:${pt.toFixed(2)}pt">${esc}</pre></figure>\n`;
  }
  return `<figure class="code"><figcaption class="code-lang">${mdi.utils.escapeHtml(lang)}</figcaption><pre><code>${esc}</code></pre></figure>\n`;
};
function renderMermaid(code) {
  const h = crypto.createHash('md5').update(code + fs.readFileSync(path.join(HERE, 'mermaid.json'))).digest('hex').slice(0, 10);
  const id = `mmd-${h}`;
  const svgF = path.join(CACHE, h + '.svg');
  if (!fs.existsSync(svgF)) {
    const inF = path.join(CACHE, h + '.mmd'); fs.writeFileSync(inF, code);
    execFileSync(path.join(HERE, 'node_modules/.bin/mmdc'),
      ['-i', inF, '-o', svgF, '-c', path.join(HERE, 'mermaid.json'), '-b', 'transparent', '-I', id], { stdio: 'pipe' });
  }
  mermaidN++;
  const mid = 'D' + String(mermaidN).padStart(2, '0');
  let svg = fs.readFileSync(svgF, 'utf8').replace(/^<\?xml[^>]*>/, '');
  const vb = (svg.match(/viewBox="([\d.\-\s]+)"/) || [])[1];
  let style = '';
  if (vb) {
    const [, , W, H] = vb.trim().split(/\s+/).map(Number);
    // natural size at 0.21 mm/px (14px labels ~ 8.3pt), shrink only to fit 170 x 225 mm
    const s = Math.min(0.21, 182 / W, 240 / H);
    style = `width:${(W * s).toFixed(1)}mm;height:${(H * s).toFixed(1)}mm`;
  }
  svg = svg.replace(/<svg([^>]*?)\sstyle="[^"]*"/, '<svg$1').replace(/<svg/, `<svg style="${style}"`);
  return `<figure class="mermaid" data-fid="${mid}"><span class="mk">QQ${mid}QQ</span>${svg}</figure>\n`;
}

let html = mdi.render(md);

// ---------- restore math ----------
let mathErr = 0;
function km(m) {
  try { return katex.renderToString(m.tex, { displayMode: m.display, throwOnError: true, output: 'html' }); }
  catch (e) { mathErr++; console.error('KaTeX:', e.message.slice(0, 120)); return katex.renderToString(m.tex, { displayMode: m.display, throwOnError: false }); }
}
html = html.replace(/<p>XQM(\d+)QX<\/p>/g, (_, i) => `<div class="math-block">${km(maths[+i])}</div>`)
           .replace(/XQM(\d+)QX/g, (_, i) => km(maths[+i]))
           .replace(/XQDOLLARQX/g, '$');

// ---------- structure with cheerio ----------
const $ = cheerio.load(`<main>${html}</main>`, null, false);
const root = $('main');

// figures: image paragraph (+ optional italic "Figure:" caption paragraph)
let figN = 0;
root.find('p').each((_, p) => {
  const $p = $(p);
  const imgs = $p.children('img');
  if (!imgs.length || $p.text().trim() !== '') return;
  const nxt = $p.next('p');
  let cap = '';
  if (nxt.length && nxt.children().length === 1 && nxt.children('em').length && /^Figure/i.test(nxt.text().trim())) {
    cap = nxt.children('em').html().replace(/^Figure:\s*/i, ''); nxt.remove();
  }
  const figs = imgs.toArray().map(img => {
    figN++;
    const alt = $(img).attr('alt') || '';
    const c = cap || alt;
    return `<figure class="img" data-fid="F${String(figN).padStart(2, '0')}"><span class="mk">QQF${String(figN).padStart(2, '0')}QQ</span><div class="frame"><img src="${$(img).attr('src')}" alt="${alt.replace(/"/g, '&quot;')}"></div>` +
      `<figcaption><span class="fig-idx">FIG ${String(figN).padStart(2, '0')}</span><span class="fig-cap">${c}</span></figcaption></figure>`;
  });
  $p.replaceWith(figs.join(''));
});
// "**Diagram: X**" paragraph followed by a mermaid figure -> caption
root.find('p').each((_, p) => {
  const $p = $(p), st = $p.children('strong');
  if (st.length === 1 && /^Diagram:/.test($p.text().trim()) && $p.next('figure.mermaid').length) {
    const t = $p.text().trim().replace(/^Diagram:\s*/, '');
    $p.next().append(`<figcaption><span class="fig-idx">DIAGRAM ${$p.next().attr('data-fid').slice(1)}</span><span class="fig-cap">${t}</span></figcaption>`);
    $p.remove();
  }
});
// PYQ blockquotes
let pyqN = 0;
root.find('blockquote').each((_, b) => {
  const $b = $(b);
  if (!/^\s*PYQ:/.test($b.text())) { $b.addClass('note'); return; }
  $b.addClass('pyq');
  $b.find('p').each((_, p) => {
    const $p = $(p);
    if ($p.children('strong').first().text() === 'PYQ:') {
      pyqN++;
      $p.children('strong').first().remove();
      $p.addClass('pyq-meta').html(`<span class="pyq-tag">PYQ</span><span class="pyq-src">${$p.html().trim()}</span>`);
    }
  });
});
// one blockquote per PYQ so each can move/split independently
root.find('blockquote.pyq').each((_, bq) => {
  const $b = $(bq), metas = $b.children('p.pyq-meta');
  if (metas.length < 2) return;
  metas.each((_, m) => { const $n = $('<blockquote class="pyq"></blockquote>'); $n.append($(m).add($(m).nextUntil('p.pyq-meta'))); $b.before($n); });
  $b.remove();
});
// tables -> wrapper
root.find('table').each((_, t) => { $(t).wrap('<div class="tbl"></div>'); });

// headings
const secs = [];
root.children('h2').each((_, h) => {
  const t = $(h).text().trim();
  const m = t.match(/^(\d+)\.\s+(.*)$/);
  secs.push({ el: h, num: m ? m[1] : '', title: m ? m[2] : t, subs: [] });
});
root.find('h3,h4,h5').each((_, h) => {
  const $h = $(h), t = $h.html().trim();
  const m = $h.text().trim().match(/^(\d+(?:\.\d+)+)\.?\s+/);
  if (m) {
    const rest = t.replace(/^(\d+(?:\.\d+)+)\.?\s+/, '');
    $h.html(`<span class="hn">${m[1]}</span><span class="ht">${rest}</span>`).addClass('numbered');
  }
});


// wrap sections
const total = secs.filter(s => s.num).length;
const pad = n => String(n).padStart(2, '0');
secs.forEach((s, i) => {
  const $h = $(s.el);
  const content = $h.nextUntil('h2');
  content.find('h3').addBack('h3').add(content.filter('.keep').children('h3')).each((_, h3) => {
    const hn = $(h3).find('.hn').text(), ht = $(h3).find('.ht').text() || $(h3).text();
    if (hn) s.subs.push({ hn, ht });
  });
  const isSources = /^Sources$/i.test(s.title);
  const opener = isSources ? `<header class="src-head"><div class="t-cat">References</div><h2 class="src-title">Sources</h2></header>` :
    `<header class="sec-open">
      <div class="chrome-min"><span>${CODE} · Module ${pad(modNo)} · ${modTitle}</span><span>Section ${pad(s.num)} / ${pad(total)}</span></div>
      <div class="open-grid">
        <div class="open-l"><div class="sec-num">${pad(s.num)}</div><h2 class="sec-title">${s.title}</h2></div>
        ${s.subs.length ? `<ol class="open-r card-fill">${s.subs.map(x => `<li><span class="hn">${x.hn}</span><span>${x.ht}</span></li>`).join('')}</ol>` : ''}
      </div>
    </header>`;
  const $sec = $(`<section class="sec${isSources ? ' sources' : ''}" id="s${s.num || 'src'}"></section>`);
  $h.before($sec);
  const $body = $('<div class="sec-body"></div>').append(content);
  const $openKeep = $('<div class="open-keep"></div>').append(`<span class="mk">QQS${pad(s.num || 99)}QQ</span>`).append(opener);
  const first = $body.children().first();
  if (first.length && first.is('p,ul,ol') && first.text().length < 350) $openKeep.append(first);
  $sec.append($openKeep);
  $sec.append($body);
  $h.remove();
});

// ---------- figure units: image + its explanation paragraph move together ----------
const REF = /\b(images?|figures?|fig\.|diagrams?|pictures?|photos?|shown|shows|illustrat\w*|panels?|depict\w*|above|below)\b/i;
const isHead = el => $(el).is('h2,h3,h4,h5') || $(el).children('h3,h4,h5').length > 0 || $(el).is('.open-keep');
root.find('.sec-body > figure[data-fid]').each((_, f) => {
  const $f = $(f), fid = $f.attr('data-fid');
  const $u = $(`<div class="fig-unit" data-fid="${fid}"></div>`);
  $f.before($u); $f.removeAttr('data-fid');
  const pv = $u.prev(), nx = $f.next();
  if (pv.is('p') && !isHead(pv[0]) && REF.test(pv.text()) && pv.text().length < 900) $u.append(pv);
  $u.append($f);
  if (nx.is('p') && REF.test(nx.text()) && nx.text().length < 900) $u.append(nx);
  $u.prepend($f.children('.mk'));
});

// ---------- figure moves (optimiser) ----------
// move = +k: after k following blocks, at most to the end of the topic; -k: before k preceding blocks, at most to just before the topic heading.
Object.entries(MOVES).forEach(([fid, v]) => {
  const k = typeof v === 'number' ? v : (v.m || 0), hmax = typeof v === 'number' ? 0 : (v.h || 0);
  const $f = root.find(`.fig-unit[data-fid="${fid}"]`);
  if ($f.length && hmax) { $f.find('img').attr('style', `max-height:${hmax.toFixed(1)}pt`); const sv = $f.find('svg').first(); if (sv.length) { sv.attr('style', (sv.attr('style') || '').replace(/width:[^;]+;?/, '').replace(/height:[^;]+/, '') + `;height:${hmax.toFixed(1)}pt;width:auto`); } }
  if ($f.length && v.full) { $f.addClass('full'); $f.find('img').attr('style', 'width:100%;max-height:none'); }
  if ($f.length && v.big) { $f.addClass('big'); $f.find('img').attr('style', `max-height:${v.big}mm;max-width:100%`); }
  if ($f.length && v.afterTable) { let $t = $f, n = 0; while (($t = $t.next()).length) { if ($t.is('.tbl')) { n++; if (n === v.afterTable) { $t.after($f); return; } } } }
  if ($f.length && v.beforeTitle) { const $h = $f.parent().children('h3,h4,h5').filter((_, h) => ($(h).find('.ht').text() || $(h).text()).trim().startsWith(v.beforeTitle)).first(); if ($h.length) { $h.before($f); return; } }
  if ($f.length && v.endOf) { const $b = root.find(`#s${v.endOf} > .sec-body`); if ($b.length) { $b.append($f); return; } }
  if ($f.length && v.before) {
    const $h = root.find('h2,h3,h4,h5').filter((_, h) => $(h).find('.hn').text().trim() === String(v.before)).first();
    if ($h.length) { $h.before($f); return; }
  }
  if (!$f.length || !k || !$f.parent().is('.sec-body')) return;
  let $t = $f, n = 0;
  if (k > 0) { while (n < k) { const nx = $t.next(); if (!nx.length || isHead(nx[0])) break; $t = nx; n++; } if (n) $t.after($f); }
  else { while (n < -k) { const pv = $t.prev(); if (!pv.length || pv.is('.open-keep')) break; $t = pv; n++; if (isHead(pv[0])) break; } if (n) $t.before($f); }
});
// renumber visible figure labels in final reading order
let fi = 0, di = 0;
root.find('figure.img .fig-idx').each((_, e) => { $(e).text('FIG ' + String(++fi).padStart(2, '0')); });
root.find('figure.mermaid .fig-idx').each((_, e) => { $(e).text('DIAGRAM ' + String(++di).padStart(2, '0')); });

// adjacent narrow images in the same topic share one centred row
const COL = 192, MAXH = 92;
const rw = u => { const src = $(u).find('figure.img img').attr('src'); const d = DIMS[src]; const pv = MOVES[$(u).attr('data-fid')]; if (pv && pv.norow) return 0; if (!d || !d.w || $(u).children('p').length) return 0; return Math.min(COL, MAXH * d.w / d.h); };
root.find('.sec-body > .fig-unit').each((_, u) => {
  if (!$(u).parent().is('.sec-body') || !$(u).find('figure.img').length) return;
  const w0 = rw(u); if (!w0 || w0 > COL * 0.55) return;
  const grp = [u]; let tot = w0, n = $(u).next();
  while (n.is('.fig-unit') && n.find('figure.img').length) { const w = rw(n[0]); if (!w || w > COL * 0.55 || tot + w + 6 > COL) break; grp.push(n[0]); tot += w + 6; n = n.next(); }
  if (grp.length > 1) { $(grp[0]).before('<div class="fig-row"></div>'); const $r = $(grp[0]).prev(); grp.forEach(g => $r.append(g)); }
});

// keep headings with what follows (Firefox ignores break-after:avoid)
root.find('h3,h4,h5').each((_, h) => {
  const $h = $(h), n = $h.next();
  if (n.is('.fig-unit,.fig-row')) { const $k = $h.add(n).wrapAll('<div class="keep"></div>').parent(); $k.prepend(n.find('.mk').first()); return; }
  if (n.is('blockquote.pyq') && n.text().length < 400) $h.add(n).wrapAll('<div class="keep"></div>');

});
// a section that opens with a figure keeps that figure with its header
root.find('.open-keep').each((_, k) => { const n = $(k).next(); if (n.is('.fig-unit')) $(k).append(n); });

// ---------- heading markers (orphan detection) and forced breaks ----------
let hN = 0;
root.find('.sec-body h3, .sec-body h4, .sec-body h5').each((_, h) => {
  const id = 'H' + String(++hN).padStart(3, '0');
  $(h).attr('data-hid', id).prepend(`<span class="mk">QQ${id}QQ</span>`);
  if (MOVES[id] && MOVES[id].brk) { const $k = $(h).parent('.keep'); ($k.length ? $k : $(h)).addClass('brk'); }
});
Object.keys(MOVES).filter(k => /^F|^D/.test(k) && MOVES[k].brk).forEach(fid => root.find(`[data-fid="${fid}"]`).addClass('brk'));

// ---------- cover + contents ----------
const numbered = secs.filter(s => s.num);
const $o = cheerio.load(`<div>${mdi.render(outlineMd)}</div>`, null, false);
$o('li').each((_, li) => { const own = $o(li).clone().children('ul,ol').remove().end().text().trim(); if (/^(Quick Revision|Sources|References)$/i.test(own)) $o(li).remove(); });
let topN = 0;
$o('div > ul > li').each((_, li) => { topN++; $o(li).addClass('o1').prepend(`<span class="on">${pad(topN)}</span>`); });
const outlineHtml = $o('div').html();
const words = modTitle.split(' ');
const titleHtml = words.length > 1 ? words.slice(0, -1).join(' ') + `<br><span class="it">${words[words.length - 1]}</span>` : modTitle;
const ASSET = process.env.VS_ASSETS || path.join(__dirname, 'assets');
const b64 = f => 'data:image/svg+xml;base64,' + fs.readFileSync(path.join(ASSET, f)).toString('base64');
const SEM = process.env.VS_SEM || '7', YEAR = process.env.VS_YEAR || '4';
const L = { vault: 'https://mantavyam.gitbook.io/vaultscapes/sem-' + SEM, app: 'https://play.google.com/store/apps/details?id=com.mantavyam.vaultscapes', web: 'https://vaultscapes.in/', demo: 'https://youtu.be/OgTFFl5Nnuo?si=uig056UwmFmHs_0p' };
const cover = `
<section class="cover">
  <canvas class="ascii-bg" aria-hidden="true"></canvas>
  <div class="cover-in">
    <div class="cover-top">
      <a class="cover-wm" href="${L.web}"><img src="${b64('wordmark/vaultscapes-wordmark-white.svg')}" alt="Vaultscapes"></a>
      <span class="t-meta on-accent">B.Tech Y${YEAR} · Semester ${SEM}</span>
    </div>
    <div class="cover-mid">
      <div class="cover-code">${CODE}</div>
      <div class="cover-subject">${SUBJECT}</div>
      <div class="cover-module"><span class="cm-no">Module ${pad(modNo)}</span>${modTitle}</div>
    </div>
    <div class="cover-foot">
      <div class="cover-kpis">
        <div><div class="k">${pad(total)}</div><div class="l">Sections</div></div>
        <div><div class="k">${pad(pyqN)}</div><div class="l">PYQ links</div></div>
        <div><div class="k">${pad(figN + mermaidN)}</div><div class="l">Figures</div></div>
      </div>
      <div class="cover-pitch">
        <p>From scattered chaos to structured clarity. Vaultscapes is built for how students learn and designed for how institutions scale—curated semester resources, PYQs, and an AI knowledge base, all in one place.</p>
        <div class="cover-cta"><a class="btn" href="${L.app}">Get it on Android</a><a class="demo" href="${L.demo}">Watch Demo</a></div>
      </div>
      <div class="cover-links t-meta on-accent"><a href="${L.vault}">Vault</a><a href="${L.app}">App</a><a href="${L.web}">Website</a></div>
    </div>
  </div>
</section>
<div class="brand-hdr"><a href="${L.vault}">Vault</a><a href="${L.app}">App</a><a href="${L.web}">Website</a><a class="mk-logo" href="${L.web}"><img src="${b64('mark/vaultscapes-mark-ikb.svg')}" alt="Vaultscapes"></a></div>
<img class="brand-wm" src="${b64('wordmark/vaultscapes-wordmark-black.svg')}" alt="" aria-hidden="true">`;
const contents = `
<section class="contents">
  <div class="chrome-min"><span>${CODE} · Module ${pad(modNo)}</span><span>Contents</span></div>
  <div class="t-cat accent">Index</div>
  <h2 class="contents-title">Contents</h2>
  <div class="outline">${outlineHtml}</div>
</section>`;

const css = fs.readFileSync(path.join(HERE, 'swiss-print.css'), 'utf8');
const doc = `<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>${CODE} M${modNo} · ${modTitle}</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:ital,wght@0,200;0,300;0,400;0,500;0,600;1,200;1,300;1,400&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@${require('katex/package.json').version}/dist/katex.min.css">
<style>${css}</style>
</head><body>
${cover}
<div class="flow">
${contents}
${$.html()}
</div>
<script>${fs.readFileSync(path.join(HERE, 'ascii.js'), 'utf8')}</script>
</body></html>`;
fs.writeFileSync(out, doc);
console.log(JSON.stringify({ out, sections: total, pyq: pyqN, images: figN, mermaid: mermaidN, math: maths.length, mathErr }));
