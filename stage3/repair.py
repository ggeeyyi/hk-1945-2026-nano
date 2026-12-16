"""Controlled damage test on copies of two production-quality frames."""
from pathlib import Path
import argparse, hashlib, json, shutil, subprocess
p=argparse.ArgumentParser()
p.add_argument('step',choices=['prepare','repaired','skipped'])
a=p.parse_args()
work=Path('stage3/repair')
dst=work/'inputs'
dst.mkdir(parents=True,exist_ok=True)
def inspect():
    return {path.name: [path.stat().st_mtime_ns,hashlib.sha256(path.read_bytes()).hexdigest()] for path in sorted(dst.glob('0*'))}
def report(k,info):
    (work/(k+'.json')).write_text(json.dumps(info,indent=2)+'\n')
def old(k):
    return json.loads((work/(k+'.json')).read_text())
if a.step=='prepare':
    for f in ('0539','0540'):
        for ext in ('json','png','jpg'):
            leaf=f+'.'+ext
            shutil.copy2(Path('stage3/bench')/leaf,dst/leaf)
    report('original',inspect())
    with (dst/'0540.png').open('r+b') as damaged:damaged.truncate(5000)
    report('damaged',inspect())
    command=['.venv/bin/python','-B','assemble.py',str(dst),'--out',str(work/'rejection.mp4'),'--check-only','--start','539','--end','540']
    assert subprocess.run(command).returncode==1
    assert list(old('rejection.inputs')['errors'])==['540'],old('rejection.inputs')
    print('Rejected only 540')
elif a.step=='repaired':
    files=inspect();report('repaired',files)
    assert all(value==old('original')[name] for name,value in files.items() if name.startswith('0539.'))
    assert files['0540.png']!=old('damaged')['0540.png']
    assert files['0540.png'][1]==json.loads((dst/'0540.json').read_text())['sha256']
    print('539 unchanged, 540 regenerated')
else:
    assert inspect()==old('repaired')
    report('passed',{'crc_and_sha':'passed','damaged_frame':540,'skipped_then_reused':539,'same_hash_and_mtime_after_second_pass':True})
    print('Both good frames skipped, all hashes and mtimes retained')
