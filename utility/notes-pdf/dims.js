// fetch and cache natural pixel sizes of all remote images used in the notes
const fs = require('fs'), path = require('path'); const sizeOf = require('image-size');
const F = path.join(__dirname, 'dims.json');
const cache = fs.existsSync(F) ? JSON.parse(fs.readFileSync(F)) : {};
const urls = new Set();
for (const f of process.argv.slice(2)) for (const m of fs.readFileSync(f, 'utf8').matchAll(/^!\[[^\]]*\]\(([^)\s]+)/mg)) urls.add(m[1]);
(async () => {
  for (const u of urls) {
    if (cache[u]) continue;
    try {
      const r = await fetch(u, { headers: { 'User-Agent': 'Mozilla/5.0' } });
      const buf = Buffer.from(await r.arrayBuffer());
      const d = sizeOf(buf); cache[u] = { w: d.width, h: d.height };
    } catch (e) { cache[u] = { err: String(e).slice(0, 80) }; }
  }
  fs.writeFileSync(F, JSON.stringify(cache, null, 1));
  const bad = Object.entries(cache).filter(([, v]) => v.err);
  console.log('images', urls.size, 'failed', bad.length); bad.forEach(b => console.log(b[0].slice(0, 90), b[1].err));
})();
