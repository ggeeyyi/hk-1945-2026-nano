"""Upper bound on endpoint displacement between serial frames at 1280 and 3840."""
from pathlib import Path
import os,sys
sys.path[:0]=[os.getcwd(),os.path.join(os.getcwd(),'tools/film')]
import numpy as np, bpy
from geometry import Context
from stage2.trees import film
bpy.ops.wm.read_factory_settings(use_empty=True)
ctx=Context(2718)
ctx.eye=(-1830.4199304456615,-1521.283101362091,417.5)
ctx.target=(1824.1186493978535,744.6268192736222,-504.34012427384266)
ctx.lens=25.8;ctx.visibility=14000.;ctx.haze=(.49,.59,.61)
keys=film.understorey(ctx)
d=np.array(ctx.target)-np.asarray(ctx.eye);d/=np.linalg.norm(d)
screen=film.projection(ctx)
# For each vertex p(t) linear in key weight k, projected derivative equals
# |screen(p1)-screen(p0)| * depth0*depth1 / depth(k)^2. Bound using min depth.
upper=0
for key,(a,b) in keys:
    vs=[]
    for target in (key.relative_key,key):
        v=np.empty((len(target.data),3),dtype='f')
        target.data.foreach_get('co',v.ravel());vs.append(v)
    (x0,y0),(x1,y1)=[screen(v) for v in vs]
    z0,z1=[(v-ctx.eye)@d for v in vs]
    assert z0.min()>0 and z1.min()>0
    maximum=np.hypot(x1-x0,y1-y0)*np.maximum(z0/z1,z1/z0)
    # Max smoothstep slope 1.5. Clip to vertices that can intersect the frame.
    rates=maximum*(1.5*81/(60*60))/(b-a)
    included=(np.minimum(y0,y1)<722)&(np.maximum(x0,x1)>-2)&(np.minimum(x0,x1)<1282)
    if included.any():upper=max(upper,float(rates[included].max()))
print('Conservative analytical upper bound for nominal projected movement per frame')
print('at 1280 px',round(upper,6),'at 3840 px',round(upper*3,6))
print('at 3840 px during 180 degree exposure',round(upper*1.5,6))
print('max color weight change',round(1.5*81/(60*60)/(1994.-1948.),7))
