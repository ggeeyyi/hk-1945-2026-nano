"""Check local references only. No URL requests."""
from pathlib import Path
from urllib.parse import urlsplit,unquote
import re
import sys
from collections import Counter
root=Path.cwd().resolve()
targets=['REPORT.md','stage3/README.md','stage3/assets/README.md','stage3/REVIEW.md','stage3/meter/preview.md','stage3/transition/README.md']
seen=0
invalid=[]
for source in targets:
    md=Path(source)
    links=re.findall(r'\]\(([^)\n]*)\)',md.read_text())
    for link in links:
        parsed=urlsplit(link)
        if parsed.scheme or link.startswith('#'):continue
        p=(md.parent/unquote(parsed.path)).resolve()
        if not p.is_relative_to(root) or not p.exists() or (p.is_file() and not p.stat().st_size):
            invalid.append((source,link))
        seen+=1
print('project references',seen,'missing or empty',len(invalid))
for item in invalid:print(item)
issues=Path('issue.md').read_text().splitlines()
ids=[]
for line in issues:
    if not re.match(r'^\| [FG]-?\d+ ',line):continue
    columns=[s.strip() for s in line.split('|')[1:-1]]
    ids.append(columns[0])
    if len(columns)!=6 or not columns[-1].startswith(('已解决：','不解决：','已撤回：')):
        invalid.append(columns[0])
        print('status or format',columns[0])
print('issue ids',len(ids),'unique',len(set(ids)))
sys.exit(int(bool(invalid) or len(ids)!=len(set(ids))))
