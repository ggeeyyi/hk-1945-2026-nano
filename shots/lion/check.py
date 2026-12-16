"""Numerical reprojection checks only. Does not render images."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
import model
from pathlib import Path
from types import SimpleNamespace
import json,sys
from scipy.optimize import least_squares
sys.path.append(str(model.HERE.parents[1]))
from assets.kaitak.model import STRIPS, BASE
from scipy.ndimage import map_coordinates
from pyproj import Transformer
local=Transformer.from_crs(2326,4326,always_xy=True)
z=np.load(model.HERE.parents[1]/'assets/terrain/original5.npy',mmap_mode='r')
def project(eye,gaze,lens,xyz):
    forward=np.asarray(gaze)-eye; forward/=np.linalg.norm(forward)
    right=np.cross(forward,[0,0,1]); right/=np.linalg.norm(right)
    up=np.cross(right,forward)
    rel=np.asarray(xyz)-eye
    depth=rel@forward
    return np.c_[.5+(rel@right)*lens/36./depth,.5-(rel@up)*lens/20.25/depth]
runway=np.array([(x,y,BASE) for a,b,_,_ in STRIPS for x,y in (a,b)])
points={'west head':(2080,6675,490),'nose':(2066,6673,475),'crest':(2100,6680,485),
        'Kai Tak (centre)':tuple(runway.mean(axis=0)),'ICC':(-447.73,1269.90,490),'Victoria Peak':(-1980,-1760,552),'Harbour':(1200,0,1.25)}
points.update({f'Kai Tak {i+1}':tuple(pt)for i,pt in enumerate(runway)})

def old_fit():
    measured=np.array([[286,284],[161,208],[580,240],[113,224]],float)
    results=[]
    for eye in [np.array([2080.,6675.,492.]),np.array([2135.,6675.,493.]),np.array([2325.,6760.,496.])]:
        def residual(d):
            az,pitch,lens=d
            a=np.deg2rad(az)
            gaze=eye+[np.sin(a)*100,np.cos(a)*100,np.tan(np.deg2rad(pitch))*100]
            proj=(project(eye,gaze,lens,runway)-.5)*[640,360]+[320,188]
            return (proj-measured).ravel()
        fit=least_squares(residual,[147,-7,55])
        results.append(dict(eye=eye.tolist(),heading=fit.x[0],pitch=fit.x[1],focal_mm=fit.x[2],
                            rms_px=np.sqrt(np.mean(fit.fun**2))))
    return results
def check(u,r=1):
    eye,target,lens=model.camera(SimpleNamespace(u=u,year=1945,round=r))
    assert (eye,target,lens)==model.camera(SimpleNamespace(u=u,year=2026,round=r))
    eu=np.array(eye)
    proj=project(eu,target,lens,np.array(list(points.values())))
    q=np.linspace(0,1,1500)
    da=eu+(runway[:,None,:]-eu)*q[None,:,None]
    d=da[da[:,:,1]>6000]
    altitude=d[:,2]-map_coordinates(z,[(d[:,1]+17000)/5,(d[:,0]+35000)/5],order=1,output=np.float32)
    return dict(u=u,eye=eye,target=target,lonlat=local.transform(eye[0]+835000,eye[1]+817000),lens=lens,
                kai_tak_clearance_m=round(float(altitude.min()),2),normalized_xy=dict(zip(points,proj.round(4).tolist())))
if __name__=='__main__':
    history=old_fit()
    print('1947',history)
    (model.HERE/'fit_1947.json').write_text(json.dumps(history,indent=2)+'\n')
    for r in (1,4):
        rows=[check(i/60.,r) for i in range(61)]
        print('Round and signed minimum terrain clearance',r,min(a['kai_tak_clearance_m'] for a in rows))
        name='projection.json' if r==1 else 'projection_r04.json'
        (model.HERE/name).write_text(json.dumps(rows[::15],indent=2)+'\n')
