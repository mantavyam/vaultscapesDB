// render one module with a given moves file and print gaps: node check.js <md> <moves.json> <out.pdf>
const { execFileSync } = require('child_process'); const path = require('path');
const [md, mv, pdf] = process.argv.slice(2);
const html = pdf.replace(/\.pdf$/, '.html');
execFileSync('node', [path.join(__dirname, 'build.js'), md, html, mv], { stdio: 'pipe' });
execFileSync('node', [path.join(__dirname, 'pdf.js'), html, pdf], { stdio: 'pipe' });
const PT = 72 / 25.4, TOP = 14 * PT, BOTTOM = 842 - 9 * PT;
const x = execFileSync('pdftotext', ['-bbox', pdf, '-'], { maxBuffer: 1 << 28 }).toString();
const pages = x.split('<page ').slice(1).map(pg => {
  const w = [...pg.matchAll(/yMin="([\d.]+)" xMax="[\d.]+" yMax="([\d.]+)">([^<]*)</g)].map(m => ({ y0: +m[1], y1: +m[2], t: m[3] }));
  const mk = w.filter(v => /^QQ[FDSH]\d+QQ$/.test(v.t)), tx = w.filter(v => !/^QQ[FDSH]\d+QQ$/.test(v.t));
  return { last: tx.length ? Math.max(...tx.map(v => v.y1)) : TOP, top: mk.filter(m => m.y0 < TOP + 14).map(m => m.t.slice(2, -2)), orph: mk.filter(m => m.t[2] === 'H' && m.y0 > BOTTOM - 80 && (tx.length ? Math.max(...tx.map(v => v.y1)) : 0) - m.y0 < 30).map(m => m.t.slice(2, -2)) };
});
let waste = 0; const gaps = [];
for (let p = 2; p < pages.length - 1; p++) { const g = BOTTOM - pages[p].last; waste += Math.max(0, g); if (g > 45) gaps.push(`p${p + 1}:${Math.round(g)}${pages[p + 1].top.length ? '(' + pages[p + 1].top.join(',') + ')' : ''}`); }
const orph = pages.flatMap((p, i) => p.orph.map(o => `p${i + 1}:${o}`));
console.log(`pages=${pages.length} waste=${Math.round(waste)} gaps>45: ${gaps.join(' ')}${orph.length ? '  ORPHANS ' + orph.join(' ') : ''}`);
