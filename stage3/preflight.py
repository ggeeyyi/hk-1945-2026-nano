"""Read-only project check. Execute only the command printer, never the generated commands."""
import csv
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
def hash_check(name):
    rows=(root/name).read_text().splitlines()
    seen=set()
    for row in rows:
        sha, rel=row.split('  ',1)
        path=root/rel
        if rel in seen or not path.resolve().is_relative_to(root):
            raise ValueError(rel)
        seen.add(rel)
        with path.open('rb') as fp:
            if hashlib.file_digest(fp, 'sha256').hexdigest()!=sha:
                raise ValueError('Changed release input '+rel)
    return len(seen)

launch=hash_check('stage3/launch.sha256')
resources=hash_check('stage3/resources.sha256')
with (root/'stage3/predict/blocks.csv').open() as fp:
    plan=list(csv.DictReader(fp))
covered=[]
for worker in range(32):
    lines=subprocess.check_output([sys.executable,'-B','stage3/worker.py',str(worker)],
                                  text=True,cwd=root).splitlines()
    rows=sorted((r for r in plan if int(r['worker'])==worker),key=lambda r:int(r['order']))
    if len(rows)!=len(lines) or not rows:raise ValueError(('command count',worker))
    for pos,(cmd,row) in enumerate(zip(lines,rows),1):
        a,b=int(row['start']),int(row['end'])
        expected=['blender','-b','film.blend','-t','8','--python-exit-code','1','-P',
                  'render_frames.py','--','--start',str(a),'--end',str(b),'--out','frames']
        if shlex.split(cmd)!=expected or pos!=int(row['order']) or b-a+1!=int(row['frames']):
            raise ValueError(('command mismatch',worker,row))
        covered.extend(range(a,b+1))
if sorted(covered)!=list(range(1,8161)):raise ValueError('coverage')
print(json.dumps(dict(release=(root/'stage3/release.txt').read_text().strip(),
                      launch_files=launch,assets=resources,workers=32,commands=len(plan),
                      unique_frames=len(set(covered)),frames=len(covered),
                      submitted=False),indent=2))
