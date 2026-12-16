from pathlib import Path
import hashlib,json,csv,sys
plan=json.loads(Path('stage3/fix/final64/plan.json').read_text())
release=Path('stage3/release.txt').read_text().strip()
frames=[i for job in plan for i in job]
assert len(plan)==8 and len(set(frames))==len(frames)==64
directory=Path('stage3/fix/final64/bench')
assert sorted(map(int,[p.stem for p in directory.glob('[0-9]*.json')]))==sorted(frames)
devices=set()
result=[]
for k,job in enumerate(plan):
    data=[json.loads((directory/f'{i:04}.json').read_text()) for i in job]
    device={m['device'] for m in data}
    assert len(device)==1
    devices.update(device)
    for f,d in zip(job,data):
        assert f==d['frame'] and d['revision']==4 and d['release']==release
        record=d.pop('record_sha256')
        assert record==hashlib.sha256(json.dumps(d,sort_keys=True,allow_nan=False).encode()).hexdigest()
        assert d['samples']==192 and d['seed']==1945 and d['shutter']==.5 and d['height']==2160
    result.append(dict(index=k+1,device=data[0]['device'],frames=job,render_s=sum(d['render_s'] for d in data),total_s=sum(d['total_s'] for d in data)))
assert len(devices)==8
report=json.loads(Path('stage3/fix/final64/audit/summary.json').read_text())
assert report['decoded']==report['year_top_match']==64 and report['errors']==0
Path('stage3/fix/final64/plan_check.json').write_text(json.dumps(dict(release=release,devices=sorted(devices),jobs=result),indent=2)+'\n')
print('64 frames, signed release',release,'8 devices, 8 assignments verified')
