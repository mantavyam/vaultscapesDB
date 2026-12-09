import re,sys
from pathlib import Path
R=Path('/Users/mantavyam/Projects/vaultscapesDB')
for n in range(1,9):
    print(f'=== sem-{n}')
    for p in sorted((R/f'sem-{n}').rglob('*.md')):
        if p.name=='SUMMARY.md': continue
        t=p.read_text()
        m=re.search(r'^## Resources.*?\n(.*?)(?=^## )',t,re.M|re.S)
        res=m.group(1) if m else ''
        blocks=re.findall(r'<details>\s*<summary>(.*?)</summary>(.*?)</details>',res,re.S)
        tree=sum(1 for s,b in blocks if re.search(r'^\s*[*-] (?!\[)',b,re.M))
        f=[]
        if '\\[⤓]' in t: f.append('bracket-lines')
        if '<table><thead><tr><th width="80">[⤓]' in t: f.append('html-btn-table')
        if '| Content Preview' in t: f.append('md-preview-table')
        if '| Notes | Web | PDF' in t: f.append('notes4col')
        if '▶︎' in t: f.append('yt-arrow')
        if 'youtu' in t and '▶︎' not in t: f.append('yt-other')
        if '{% embed url="https://drive' in t or '{% embed url="https://docs' in t: f.append('drive-embeds')
        if 'hint style' in t: f.append('hint')
        qd=re.findall(r'^## (Questions? Directory.*)$',t,re.M)
        h3=[h for h in re.findall(r'^### (.+)$',t,re.M)][:14]
        sm=[s.strip()[:34] for s,b in blocks][:7]
        print(f"  {str(p.relative_to(R/f'sem-{n}')):28} mods={len(blocks):2} tree={tree:2} fmt={','.join(f)}")
        print(f"      summaries={sm}")
        print(f"      h3={h3}")
