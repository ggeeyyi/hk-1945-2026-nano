"""CPU-only check using a subset of existing stage-two metadata. No trial CSV outputs."""
import csv
import datetime
import statistics
import tempfile
import json
from pathlib import Path

import measure

stage = Path(__file__).resolve().parents[2] / 'stage2'
files = {}
selected = {}
with (stage/'timing/frames.csv').open() as f:
    for row in csv.DictReader(f):
        if row['directory'] != 'clips/peak':
            continue
        device = int(row['device'])
        name = files.setdefault(device,row['monitor'])
        if name == row['monitor'] and len(selected.setdefault(device,[])) < 8:
            selected[device].append(row)
refs = {int(r['frame']):r for group in selected.values() for r in group}
paths = [stage/'clips/peak'/f'{f:04d}.json' for f in sorted(refs, reverse=True)]
logs = [stage/'gpu'/f for f in files.values()]
frames, rows, result = measure.measure(paths,logs)
assert len(rows)==9 and len(frames)==64 and len(files)==8
assert [r['frame'] for r in frames] == sorted(refs)
assert set(measure.FIELDS)==set(frames[0])
assert len(json.loads(json.dumps(result,allow_nan=False))['devices'])==8
for frame in frames:
    ref=refs[frame['frame']]
    assert frame['monitor']==ref['monitor']
    for field in ('render_s','build_s','total_s','gpu_pct','coverage_pct'):
        assert abs(frame[field]-float(ref[field]))<.00001
    assert frame['observations']==int(ref['samples_inside'])
    assert abs(frame['sample_gpu_pct']-float(ref['raw_pct']))<.00001
print('PASS 64 row timings, frame order, timestamps, telemetry and render means against stage2/timing/frames.csv')

# Independent UTC conversion and trapezoidal integration over each measured span.
samples={}
for d,name in files.items():
    with (stage/'gpu'/name).open() as f:
        samples[d]=[(datetime.datetime.strptime(t+' -0800','%Y/%m/%d %H:%M:%S.%f %z').timestamp(),int(u),int(m))
                    for t,idx,u,m,power in csv.reader(f,skipinitialspace=True)]
first=min(s[0][0] for s in samples.values())
last=max(s[-1][0] for s in samples.values())
means=[]
for d,s in samples.items():
    integral=sum((b[0]-a[0])*(a[1]+b[1])/2 for a,b in zip(s,s[1:]))
    means.append(integral/(last-first))
    assert abs(rows[d]['window_gpu_pct']-means[-1])<.00001
    assert rows[d]['peak_mib']==max(x[2] for x in s)
for r in frames:
    peak=max(m for t,u,m in samples[r['device']] if r['begin']<=t<r['end'])
    assert r['peak_mib']==peak
assert abs(rows[-1]['window_gpu_pct']-statistics.mean(means))<.00001
assert abs(rows[-1]['window_s']-(last-first))<.000001
print('PASS common-window trapezoids and exact in-frame memory peaks',rows[-1]['window_s'],'s',rows[-1]['window_gpu_pct'],'%')

empty = measure.measure([],[],True)
assert empty[1][-1]['window_gpu_pct'] is None
partial = measure.measure(paths[:1],[],True)
assert partial[0][0]['gpu_pct'] is None
partial = measure.measure(paths[:7],logs[:2],True)
assert partial[2]['partial'] and len(partial[0])==7 and partial[2]['monitors']==2
assert sum(d['window_gpu_pct']==0 for d in partial[1][:8])==6
for bad,meters in ((paths[:63],logs),(paths,logs[:-1]),(paths,logs+logs[:1]),(paths[:63]+paths[:1],logs)):
    try:
        measure.measure(bad,meters)
    except ValueError:
        continue
    raise AssertionError('Strict mode accepted incomplete or duplicate input')
print('PASS empty, incomplete and duplicate input checks')
here=measure.HERE
with tempfile.TemporaryDirectory(dir=here) as tmp:
    measure.HERE=Path(tmp)
    measure.write('frames.csv',frames,measure.FIELDS)
    measure.write('devices.csv',rows)
    measure.write('summary.json',result)
    with (measure.HERE/'frames.csv').open() as fp:
        assert [int(r['frame']) for r in csv.DictReader(fp)]==sorted(refs)
    with (measure.HERE/'devices.csv').open() as fp:
        assert [r['device'] for r in csv.DictReader(fp)]==list('01234567')+['all']
    assert json.loads((measure.HERE/'summary.json').read_text())==result
    measure.HERE=here
print('PASS CSV and JSON roundtrip in isolated temporary output')
