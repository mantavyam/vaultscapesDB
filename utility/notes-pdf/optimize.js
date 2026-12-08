// Iteratively reposition figures to minimise page-bottom whitespace in Firefox print output.
// usage: node optimize.js <input.md> <out.html> <out.pdf>
const fs = require('fs'), path = require('path');
const { execFileSync } = require('child_process');
const puppeteer = require('puppeteer');
const [src, outHtml, outPdf, seedF, minGapArg] = process.argv.slice(2);
const MINGAP = +(minGapArg || 34), RANGE = seedF ? 5 : 3;
const HERE = __dirname, TMP = path.join(HERE, 'opt-tmp'); fs.mkdirSync(TMP, { recursive: true });
const PT = 72 / 25.4, TOP = 14 * PT, BOTTOM = 842 - 9 * PT;   // A4 content box in pt
const base = path.basename(src, '.md');

function build(moves, html) {
  const mf = path.join(TMP, base + '.moves.json'); fs.writeFileSync(mf, JSON.stringify(moves));
  execFileSync('node', [path.join(HERE, 'build.js'), src, html, mf], { stdio: 'pipe' });
}
function analyse(pdf) {
  const x = execFileSync('pdftotext', ['-bbox', pdf, '-'], { maxBuffer: 1 << 28 }).toString();
  const pages = x.split('<page ').slice(1).map(pg => {
    const words = [...pg.matchAll(/<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)<\/word>/g)]
      .map(m => ({ y0: +m[2], y1: +m[4], t: m[5] }));
    const marks = words.filter(w => /^QQ[FDSH]\d+QQ$/.test(w.t)).map(w => ({ id: w.t.slice(2, -2), y: w.y0 }));
    const text = words.filter(w => !/^QQ[FDSH]\d+QQ$/.test(w.t));
    const last = text.length ? Math.max(...text.map(w => w.y1)) : TOP;
    // orphan heading: a heading marker whose heading is the last thing on the page
    const orph = marks.filter(m => m.id[0] === 'H' && m.y > BOTTOM - 110 && last - m.y < 34).map(m => m.id);
    return { marks, last, orph };
  });
  const problems = [], gaps = [];
  let waste = 0;
  for (let p = 2; p < pages.length - 1; p++) {            // skip cover (0) and contents (1); last page free
    const g = BOTTOM - pages[p].last;
    const atTop = pages[p + 1].marks.filter(m => m.y < TOP + 14);
    waste += Math.max(0, g);
    if (g > MINGAP) {
      atTop.filter(m => m.id[0] !== 'H').forEach(m => problems.push({ fid: m.id, gap: g, page: p + 1 }));
      gaps.push({ page: p + 1, gap: Math.round(g), cause: atTop.map(m => m.id).join(',') || 'text' });
    }
  }
  const orphans = pages.slice(2).flatMap(p => p.orph);
  return { pages: pages.length, waste: Math.round(waste), problems: problems.filter(p => p.fid[0] !== 'H'), gaps, orphans };
}

(async () => {
  const browser = await puppeteer.launch({ browser: 'firefox', executablePath: '/Applications/Firefox.app/Contents/MacOS/firefox', headless: true, protocolTimeout: 300000, timeout: 120000 });
  const page = await browser.newPage();
  await page.setViewport({ width: 900, height: 1200 });
  async function render(html, pdf) {
    await page.goto('file://' + path.resolve(html), { waitUntil: 'networkidle0', timeout: 180000 });
    await page.evaluate(async () => {
      await document.fonts.ready;
      await Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })));
      window.dispatchEvent(new Event('beforeprint'));
    });
    await new Promise(r => setTimeout(r, 600));
    const dom = await page.evaluate(() => {
      const px = 0.75, out = {};
      const H = el => { const cs = getComputedStyle(el); return (el.getBoundingClientRect().height + parseFloat(cs.marginTop) + parseFloat(cs.marginBottom)) * px; };
      const head = el => el.matches('h2,h3,h4,h5,.open-keep') || !!el.querySelector(':scope > h3, :scope > h4, :scope > h5');
      document.querySelectorAll('.fig-unit[data-fid]').forEach(u => {
        if (u.parentElement.matches('.open-keep')) {
          const m0 = u.querySelector('img') || u.querySelector('svg');
          const sid = (u.parentElement.querySelector(':scope > .mk') || {}).textContent || '';
          out[u.dataset.fid] = { h: H(u.parentElement), mh: m0 ? m0.getBoundingClientRect().height * px : 0, next: [], prev: [], topic: 'section opener', cap: ((u.querySelector('.fig-cap') || {}).textContent || '').trim().slice(0, 70), glued: 0 };
          if (sid) out[sid.slice(2, -2)] = { alias: u.dataset.fid };
          return;
        }
        const inKeep = u.parentElement.matches('.keep');
        const f = inKeep ? u.parentElement : u;
        if (!f.parentElement.matches('.sec-body')) return;
        const next = [], prev = [];
        for (let e = f.nextElementSibling; e && !head(e); e = e.nextElementSibling) next.push(H(e));
        if (inKeep) prev.push(H(u.previousElementSibling));
        else for (let e = f.previousElementSibling; e && !e.matches('.open-keep'); e = e.previousElementSibling) { prev.push(H(e)); if (head(e)) break; }
        const m = u.querySelector('img') || u.querySelector('svg');
        let t = f.previousElementSibling; while (t && !head(t)) t = t.previousElementSibling;
        const ht = t ? (t.querySelector('h3,h4,h5') || t).textContent.trim().replace(/\s+/g, ' ') : '';
        const cap = (u.querySelector('.fig-cap') || {}).textContent || '';
        out[u.dataset.fid] = { h: H(f), mh: m ? m.getBoundingClientRect().height * px : 0, next, prev, topic: ht.slice(0, 70), cap: cap.trim().slice(0, 70), glued: u.querySelectorAll(':scope > p').length, h: H(f) };
      });
      return out;
    });
    await page.pdf({ path: pdf, format: 'A4', printBackground: true, preferCSSPageSize: true });
    return dom;
  }

  let moves = {}, best = null;
  const getM = v => typeof v === 'number' ? v : ((v && v.m) || 0), getH = v => (v && typeof v === 'object' && v.h) || 0;
  let runN = 0;
  async function trial(mv) {
    const html = path.join(TMP, `${base}.r${runN}.html`), pdf = path.join(TMP, `${base}.r${runN}.pdf`); runN++;
    build(mv, html);
    const dom = await render(html, pdf);
    return { a: analyse(pdf), dom, html, pdf, moves: mv };
  }
  const score = t => t.a.pages * 100000 + t.a.waste;
  let cur = await trial(seedF && fs.existsSync(seedF) ? JSON.parse(fs.readFileSync(seedF, 'utf8')) : {});
  console.error(`  base: pages=${cur.a.pages} waste=${cur.a.waste}pt fixable=${cur.a.problems.length}`);
  const done = new Set();
  for (let round = 0; round < 10; round++) {
    const PINS = (() => { const f = path.join(HERE, 'pins', base + '.json'); return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : {}; })();
    const pr = cur.a.problems.filter(p => !PINS[p.fid]).map(p => (cur.dom[p.fid] && cur.dom[p.fid].alias) ? { ...p, fid: cur.dom[p.fid].alias } : p).find(p => !done.has(p.fid) && !PINS[p.fid]);
    if (!pr) break;
    done.add(pr.fid);
    const d = cur.dom[pr.fid]; if (!d) continue;
    const c0 = cur.moves[pr.fid], cands = [];
    for (let k = 1; k <= Math.min(RANGE, d.next.length); k++) cands.push({ m: getM(c0) + k, h: getH(c0) });
    for (let k = 1; k <= Math.min(RANGE, d.prev.length); k++) cands.push({ m: getM(c0) - k, h: getH(c0) });
    const need = d.h - pr.gap + 6;
    if (d.mh && d.mh - need >= 0.5 * d.mh) cands.push({ m: getM(c0), h: d.mh - need });
    if (seedF && d.mh) [0.85, 0.7, 0.55].forEach(f => cands.push({ m: getM(c0), h: d.mh * f }));
    let bestT = cur;
    for (const c of cands) {
      const t = await trial({ ...cur.moves, [pr.fid]: c });
      const better = score(t) < score(bestT) - 20 || (score(t) <= score(bestT) && Math.abs(c.m) < Math.abs(getM(bestT.moves[pr.fid])));
      console.error(`    ${pr.fid} try m=${c.m} h=${c.h ? Math.round(c.h) : 0}: pages=${t.a.pages} waste=${t.a.waste}${better ? '  <' : ''}`);
      if (better) bestT = t;
    }
    cur = bestT;
  }
  // orphan headings: start them on the next page
  for (let r = 0; r < 3 && cur.a.orphans.length; r++) {
    const mv = { ...cur.moves }; cur.a.orphans.forEach(h => { mv[h] = { brk: 1 }; });
    const t = await trial(mv);
    const ok = t.a.pages <= cur.a.pages + 1 && t.a.waste <= cur.a.waste + 220 * cur.a.orphans.length;
    console.error(`    orphans ${cur.a.orphans.join(',')}: pages=${t.a.pages} waste=${t.a.waste} ${ok ? 'accepted' : 'rejected'}`);
    if (!ok) break;
    cur = t;
  }
  best = cur;
  const lastDom = best.dom || {};
  await browser.close();
  fs.copyFileSync(best.html, outHtml); fs.copyFileSync(best.pdf, outPdf);
  fs.writeFileSync(path.join(HERE, 'moves', base + '.json'), JSON.stringify(best.moves, null, 1));
  const report = Object.entries(best.moves).map(([fid, v]) => ({ fid, move: getM(v), shrinkTo: getH(v) ? Math.round(getH(v) / 0.75 * 25.4 / 96) + 'mm' : null, topic: (lastDom[fid] || {}).topic, caption: (lastDom[fid] || {}).cap, gluedText: (lastDom[fid] || {}).glued }));
  console.log(JSON.stringify({ doc: base, pages: best.a.pages, waste: best.a.waste, moved: report, gaps: best.a.gaps }));
})().catch(e => { console.error(e); process.exit(1); });
