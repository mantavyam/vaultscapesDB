// print the page each figure marker lands on: node figpage.js <pdf>
const { execFileSync } = require('child_process');
const x = execFileSync('pdftotext', ['-bbox', process.argv[2], '-'], { maxBuffer: 1 << 28 }).toString();
const out = [];
x.split('<page ').slice(1).forEach((pg, i) => { for (const m of pg.matchAll(/yMin="([\d.]+)"[^>]*>QQ([FD]\d+)QQ</g)) out.push(`${m[2]}@p${i + 1}:${Math.round(+m[1])}`); });
console.log(out.join(' '));
