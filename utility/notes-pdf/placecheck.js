// Compare each figure's final topic in the built HTML against its topic in the markdown source.
// usage: node placecheck.js <md> <html>
const fs = require('fs'); const cheerio = require('cheerio');
const [mdF, htmlF] = process.argv.slice(2);
const md = fs.readFileSync(mdF, 'utf8').split('\n');
// source order: images and mermaid blocks with the heading they sit under
const src = []; let head = '', inFence = false, fenceLang = '';
md.forEach(l => {
  const f = l.match(/^```(\w*)/);
  if (f) { if (!inFence) { inFence = true; fenceLang = f[1]; if (fenceLang === 'mermaid') src.push({ kind: 'D', head }); } else inFence = false; return; }
  if (inFence) return;
  const h = l.match(/^#{2,6}\s+(.*)$/); if (h) { head = h[1].replace(/^\d+(\.\d+)*\.?\s+/, '').trim(); return; }
  if (/^!\[/.test(l)) src.push({ kind: 'F', head });
});
const $ = cheerio.load(fs.readFileSync(htmlF, 'utf8'));
const norm = s => s.replace(/QQ[A-Z]\d+QQ/g, '').replace(/\s+/g, ' ').trim();
const out = [];
let fN = 0, dN = 0;
const srcF = src.filter(s => s.kind === 'F'), srcD = src.filter(s => s.kind === 'D');
$('[data-fid]').each((_, u) => {
  const fid = $(u).attr('data-fid');
  const idx = parseInt(fid.slice(1), 10) - 1;
  const orig = (fid[0] === 'F' ? srcF : srcD)[idx];
  // final: nearest preceding heading in document order, and the heading right after
  const all = $('h2,h3,h4,h5,[data-fid]').toArray();
  const i = all.indexOf(u);
  let before = '', after = '';
  for (let j = i - 1; j >= 0; j--) if (!$(all[j]).is('[data-fid]')) { before = norm($(all[j]).find('.ht').text() || $(all[j]).text()).replace(/^\d+(\.\d+)*\s*/, ''); break; }
  for (let j = i + 1; j < all.length; j++) if (!$(all[j]).is('[data-fid]')) { after = norm($(all[j]).find('.ht').text() || $(all[j]).text()).replace(/^\d+(\.\d+)*\s*/, ''); break; }
  const o = orig ? norm(orig.head) : '?';
  const ok = before === o ? 'in-topic' : (after === o ? 'just-before-heading' : 'MISPLACED');
  out.push({ fid, status: ok, originalTopic: o, finalUnder: before, glued: $(u).children('p').length });
});
console.log(JSON.stringify(out));
