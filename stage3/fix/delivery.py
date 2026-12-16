"""Cross-check links, preview decode and final handoff. No job execution."""
from pathlib import Path
from urllib.parse import urlsplit,unquote
import re,hashlib,json,csv
root=Path.cwd()
here=root/'stage3/fix'
def load(name):
    return json.loads((here/name).read_bytes())
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
release=(here.parent/'release.txt').read_text().strip()
preview=load('preview.check.json')
mp4=preview['mp4']
assert str(mp4['fps'])=='60' and mp4['seconds']==136
assert mp4['decoded']==mp4['timestamps_checked']==mp4['durations_checked']==8160
assert sha(here/'preview.mp4')==preview['sha256']
checks=load('audit/summary.json')
assert checks['decoded']==checks['year_top_match']==8160 and checks['comparisons']==8151
assert checks['label_count']==3840 and not checks['errors']
assert load('validate.json')['status']=='PASS'
plan=load('../preflight.json')
assert plan['assets']==172 and plan['launch_files']==8 and not plan['submitted']
assert plan['frames']==plan['unique_frames']==8160 and plan['workers']==32
assert plan['release']==load('final64/plan_check.json')['release']==load('validate.json')['release']==release
with open('stage3/predict/blocks.csv') as f:
    blocks=list(csv.DictReader(f))
assert len(blocks)==plan['commands']
assert sorted(int(x) for row in blocks for x in range(int(row['start']),int(row['end'])+1))==list(range(1,8161))
assert load('stills/summary.json')['decoded']==15 and load('final64/audit/summary.json')['decoded']==64
assert load('meter/preview.json')['complete']
assert len(list(csv.DictReader((here/'comparison.csv').open())))==48
targets=[]
for url in re.findall(r'\]\(([^)\n]+)\)',(here/'README.md').read_text()):
    parsed=urlsplit(url)
    if parsed.scheme or url.startswith('#'):continue
    p=(here/unquote(parsed.path)).resolve()
    assert p.is_relative_to(root) and p.exists() and (p.is_dir() or p.stat().st_size>0),p
    targets.append(url)
verified={str(p.relative_to(root)):sha(p) for p in [
    root/'film.blend',root/'stage3/launch.sha256',root/'stage3/resources.sha256',
    root/'stage3/predict/blocks.csv',root/'stage3/preflight.json',
    here/'preview.mp4',here/'preview.check.json',here/'audit/summary.json',here/'validate.json']}
out=dict(preflight=plan,local_references=len(targets),sha256=verified)
(here/'delivery.json').write_text(json.dumps(out,indent=2)+'\n')
print('Verified checksums, preview, motion audit and schedule.',len(targets),'local references.')
