"""Analyze all 9 camera moves and shutter endpoints without rendering or building meshes."""
import sys, math, importlib, csv
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(p).resolve()) for p in ('tools/film','tools','.')]
import engine, numpy as np
from mathutils import Euler,Vector
D=Path('stage2/fogcheck')
def unit(v):return v/np.linalg.norm(v,axis=-1,keepdims=True)
def error(x,y):return np.degrees(2*np.arcsin(np.clip(np.linalg.norm(unit(x)-unit(y),axis=-1)*0.5,0,1)))
def rotation(arr):
    return np.asarray([list(Euler(row,'XYZ').to_matrix()) for row in arr])
def sample(x,idx,idx1,blend):
    x=x.astype(np.float32)
    return x[idx]+(x[idx1]-x[idx])*blend.astype(np.float32)
with open(D/'shutter.csv','w') as fp:
    w=csv.writer(fp)
    w.writerow('shot,frame,sub,raw_error_deg,unwrap_error_deg,atan2_error_deg,old_up_error_deg,atan2_up_error_deg'.split(','))
    for name,a,b,label in engine.SHOTS:
        frame=np.arange(a*60+1,b*60+1)
        ctx=engine.Context(int(frame[0]),begin=int(frame[0]),end=int(frame[-1]),preview=True,revision=3)
        fn=engine.peak if name=='peak' else importlib.import_module('stage2.'+name+'.film').camera
        raw=[];analytic=[];direction=[]
        for f in frame:
            ctx.update(int(f))
            eye,target,lens=fn(ctx)
            d=Vector(target)-Vector(eye)
            direction.append(tuple(d))
            raw.append(tuple(d.to_track_quat('-Z','Y').to_euler()))
            x,y,z=d
            analytic.append((math.atan2(math.hypot(x,y),-z),0.,math.atan2(-x,y)))
        raw=np.asarray(raw)
        old=np.unwrap(raw,axis=0)
        new=np.unwrap(np.asarray(analytic),axis=0)
        sec=np.repeat(frame,3)
        sub=np.tile([-.25,0.,.25],len(frame))
        t=np.clip(sec+sub-frame[0],0,len(frame)-1)
        i=t.astype(int);j=np.minimum(i+1,len(frame)-1)
        alpha=(t-i)[:,None]
        rays=unit(np.array(direction))
        expected=unit(rays[i]+alpha*(rays[j]-rays[i]))
        expected_right=unit(np.cross(expected,(0,0,1)))
        expected_up=np.cross(expected_right,expected)
        mats=[rotation(sample(x,i,j,alpha)) for x in (raw,old,new)]
        errors=[error(-m[:,:,2],expected) for m in mats]+[error(m[:,:,1],expected_up) for m in mats[1:]]
        w.writerows(zip([name]*len(sec),sec,sub,*errors))
        print(name,frame[0],frame[-1],'max int', [float(v[sub==0].max()) for v in errors], 'max all', [float(v.max()) for v in errors], 'at', [float((sec+sub)[v.argmax()]) for v in errors], 'bad raw/old/new',[(sec+sub)[v>.01].tolist()[:20] for v in errors[:3]],flush=True)
