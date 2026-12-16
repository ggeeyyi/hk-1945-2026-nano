import sys,bpy
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path('tools/film').resolve()),str(Path().resolve())]
from geometry import Context
from stage2.tst import distant
from timing import frame_year
for lo,hi in [(721,5040),(361,720),(5041,5460),(1660,1660),(4481,4481)]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.frame_end=8160;sc.frame_set(lo)
    ctx=Context(lo,6,begin=lo,end=hi)
    ctx.haze=(.027,.033,.069);ctx.visibility=7300.
    from stage2.sky.film import sky
    sky(ctx)
    distant.build(ctx)
    print('Interval',lo,hi,ctx.shot,len(sc.objects),ctx.stats)
    assert ctx.stats['tst_distant_faces']>100
    for ob in sc.objects:
        if not ob.name.startswith("TST distant"):continue
        assert not ob.data.validate(),ob.name
        assert not ob.animation_data or ob.animation_data.action_slot,ob.name
    for f in (lo,hi,(lo+hi)//2,lo):
        sc.frame_set(f)
        key='tst_steam' if frame_year(f)<1958 else 'tst_diesel'
        ob=sc.objects['TST distant · '+key]
        x,y=distant.sailing(f)
        assert abs(ob.location.x-x)+abs(ob.location.y-y)<.001,(ob.name,f,ob.location,x,y)
        print('FRAME',f,frame_year(f),key,tuple(round(k,3) for k in ob.location))
print('PASS')

# A full outbound hull including the bow and all wake fragments fits inside
# a 55 m radius. Compare every CAD centre against the most extensive fills.
import numpy as np
land=np.load('assets/city/first.npy',mmap_mode='r').astype('f')+1900
with np.load('stage2/coast/arrival.npz') as a:
    land.flat[a['flat']]=a['year']
j,i=np.where(land[1180:1440,1300:1500]<=2026.)
shore=np.stack((4.*(i+1300)-5500.,4.*(j+1180)-5500.),axis=-1)
pts=np.array([distant.sailing(f) for f in range(361,5461)])
minimum=min(float(np.sum((shore[None,:,:]-batch[:,None,:])**2,axis=-1).min()**.5)
            for batch in np.array_split(pts,85))
speed=np.linalg.norm(np.diff(pts,axis=0),axis=-1)*60.
print('PASS clearance',minimum,'speed range',speed.min(),speed.max())
assert minimum>55
