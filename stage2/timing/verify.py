"""Read-only checks. No imports from the summarizer, no GPU calls, no parallelism."""
from pathlib import Path
import csv, json, datetime as dt, math, statistics
from collections import defaultdict
from functools import lru_cache
from bisect import bisect_left

folder=Path(__file__).resolve().parent
stage=folder.parent
def rows(name):
    with (folder/name).open(encoding='utf8') as f:
        return list(csv.DictReader(f))
all_frames=rows('frames.csv')
all_summary=rows('summary.csv')
all_monitors=rows('monitors.csv')
by_dir=defaultdict(list)
for row in all_frames:
    by_dir[row['directory']].append(row)
assert len({(r['directory'],r['frame']) for r in all_frames})==len(all_frames)
assert len({(r['device'],r['begin'],r['end']) for r in all_frames})==len(all_frames)
expected={'fogcheck/before':range(5941,6421),'recheck':range(6114,6118),
          'look03':[181,901,2859,4861,6181,8160],
          'clips/saikung':range(90,210),'clips/peak':range(3370,3490),'clips/tst':range(7660,7780)}
for k,frames in expected.items():
    assert sorted(int(r['frame']) for r in by_dir.get(k,[]))==list(frames),k
for f in range(6114,6118):
    name=f'{f}.json'
    original=json.loads((stage/'fogcheck/before'/name).read_text())
    assert original==json.loads((stage/'fogcheck/v1'/name).read_text())
    assert original['begin']!=json.loads((stage/'recheck'/name).read_text())['begin']
print('Archive verified. Four v1 copies excluded. Four recheck frames are separate renders.')
@lru_cache(maxsize=4)
def samples(name,device):
    stamps=[];util=[]
    with (stage/'gpu'/name).open() as inp:
        for t,idx,y,v,p in csv.reader(inp,skipinitialspace=True):
            sec=dt.datetime.fromisoformat(t.replace('/','-')+'-08:00').timestamp()
            assert int(idx)==device
            stamps.append(sec);util.append(int(y))
    return stamps,util
for k in sorted(by_dir):
    data=by_dir[k]
    total=next(r for r in all_summary if r['directory']==k and r['shot']=='all')
    shots=[r for r in all_summary if r['directory']==k and r['shot']!='all']
    assert len(data)==int(total['frames'])==sum(int(r['frames']) for r in shots)
    assert abs(statistics.median(float(r['render_s']) for r in data)-float(total['render_p50_s']))<.000001
    dev=[r for r in rows('devices.csv') if r['directory']==k]
    assert len(dev)==8
    assert abs(statistics.mean(float(r['gpu_wall_pct']) for r in dev)-float(total['gpu8_pct']))<.00002
    assert sum(int(r['frames']) for r in dev)==len(data)
    assert 0<=float(total['gpu8_pct'])<=100.00001
    assert float(total['gpu8_all_activity_pct'])>=float(total['gpu8_pct'])-.00001
    if k=='preview':continue
    # Check unweighted means and every frame timestamp with a fixed UTC-8 conversion.
    count=raw=0
    for r in data:
        src=json.loads((stage/k/(r['frame'].zfill(4)+'.json')).read_text())
        assert src['frame']==int(r['frame'])
        assert src['begin']==float(r['begin']) and src['end']==float(r['end'])
        assert r['status']=='ok',r
        stamps,util=samples(r['monitor'],int(r['device']))
        sample=util[bisect_left(stamps,src['begin']):bisect_left(stamps,src['end'])]
        assert len(sample)==int(r['samples_inside'])
        if sample:assert abs(statistics.mean(sample)-float(r['raw_pct']))<.00001
        raw+=sum(sample);count+=len(sample)
    assert abs(raw/count-float(total['sample_mean_pct']))<.00001
    print(k,len(data),'frames',count,'raw samples',round(raw/count,3),'% vs time-weighted',total['render_gpu_pct'],'%')
linked=sum(int(m['frames']) for m in all_monitors)
assert linked==sum(bool(r['monitor']) for r in all_frames)
four=rows('4k.csv')
assert sum(int(r['frames']) for r in four)==sum(r['width']=='3840' for r in all_frames)
for s in four:
    data=[r for r in by_dir[s['directory']] if int(s['start'])<=int(r['frame'])<=int(s['end'])]
    assert len(data)==int(s['frames'])
    assert max(int(r['peak_mib']) for r in data)==int(s['peak_mib'])
    for key,is_first in [('cold',True),('warm',False)]:
        times=[float(r['render_s']) for r in data if (float(r['build_s'])>0)==is_first]
        assert len(times)==int(s[key])
        if times:assert abs(statistics.median(times)-float(s[key+'_render_p50_s']))<.000001
assert not [o for o in rows('errors.csv') if o['level']=='error'], 'Check errors.csv'
print('PASS',len(all_frames),'frames;',linked,'linked;',len(all_monitors),'monitors.')
