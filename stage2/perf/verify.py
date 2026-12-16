"""Compare renderer stages and decoded RGB codes at identical frame numbers."""
from pathlib import Path
import re,sys,json,hashlib
import numpy as np
from PIL import Image
root=Path('stage2/perf')
method=sys.argv[1]
bench=root/method
baseline=Path('stage2/preview')
def stages(file):
    result={5941:{},5942:{},5943:{}}
    with file.open(encoding='utf-8',errors='replace') as stream:
        for s in stream:
            m=re.match(r'^Fra:(\d+) .*?Time:(\d+):(\d+\.\d+).*?\| (Updating Scene BVH \| Building|Updating Mesh \| Computing normals|Updating Scene BVH \| Copying BVH to device|Updating Objects Flags|Sample 0/4|Sample 4/4|Finished)\s*$',s)
            if m and int(m[1]) in result:
                result[int(m[1])].setdefault(m[4],60*int(m[2])+float(m[3]))
            if s.startswith('DONE ') and '/5943 ' in s:break
    for f,r in result.items():
        r['BVH_s']=round(r['Updating Mesh | Computing normals']-r['Updating Scene BVH | Building'],3)
        r['sample_s']=round(r['Sample 4/4']-r['Sample 0/4'],3)
    return result

def read(folder,f):
    data=json.loads((folder/f'{f}.json').read_text())
    p=folder/f'{f}.png'
    assert hashlib.sha256(p.read_bytes()).hexdigest()==data['sha256']
    rgb=np.asarray(Image.open(p).convert('RGB'),dtype=np.float32)
    assert rgb.shape==(540,960,3)
    return data,rgb

base_t=stages(Path('logs/prev-5941.log'))
meas_t=stages(Path(f'logs/perf-{method}.log'))
results=[]
for f in range(5941,5944):
    a,x=read(baseline,f)
    b,y=read(bench,f)
    for key in ('shot','frame','u','year','az','alt','eye','target','lens','samples','stats','engine','gpu','oidn_gpu','transform','composite','mode','width','revision'):
        assert a[key]==b[key],(f,key,a[key],b[key])
    u=np.abs(x-y)
    mx=u.max(axis=2)
    iy,ix=np.unravel_index(mx.argmax(),mx.shape)
    row=dict(frame=f,baseline=a['render_s'],bench=b['render_s'],base_t=base_t[f],measured_t=meas_t[f],
             max_xy=(int(ix),int(iy)),max_99th_percentile=float(np.percentile(mx,99)),
             mean_rgb_drift=[float(v) for v in np.mean(y-x,axis=(0,1),dtype=np.float64)],
             max_code_delta=int(mx.max()),rms_code_delta=float(np.sqrt(np.mean(u*u))),
             mean_code_delta=float(u.mean()),pixels_gt1=int((mx>1).sum()),pixels_gt10=int((mx>10).sum()),
             pixels_gt30=int((mx>30).sum()),pixels_gt100=int((mx>100).sum()))
    results.append(row)
    print({k:v for k,v in row.items() if k not in ('base_t','measured_t')},
          'BVH',base_t[f]['BVH_s'],meas_t[f]['BVH_s'],'sample',base_t[f]['sample_s'],meas_t[f]['sample_s'])
g=np.genfromtxt(bench/'device.csv',delimiter=',',usecols=(2,3),ndmin=2)
start,stop=results[1:]
for label in ('baseline','bench'):
    print(label,round((start[label]+stop[label])/2,4))
print('steady-state speedup', round((start['baseline']+stop['baseline'])/(start['bench']+stop['bench']),3))
print('GPU util peak, MB peak',g.max(axis=0))
(bench/'measurements.json').write_text(json.dumps(results,indent=2)+'\n')
