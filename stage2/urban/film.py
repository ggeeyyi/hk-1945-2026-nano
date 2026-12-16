from math import sin,cos,radians
import numpy as np
from geometry import ROOT
from timing import active_parcels
from look import material

PALETTE='c7aa86 978070 dbc099 b8987f d1c6a6 e1d5c6 b5b7b0 c7ac9a c3bfb3 c1d0cc 567487 517184 829eaa 3f5f71'.split()
VIEWS={'peak':((-1830.42,-1521.283,58.2,25.8),),
       'lion':((2033,6795,166,24.5),(2061,6697,166,24.5)),
       'tst':((489,269,192.25,24),(365,31,205.68,24))}

def field(d,shot):
    keep=np.zeros(len(d['x']),bool)
    for i,(x,y,angle,lens) in enumerate(VIEWS[shot]):
        s,c=sin(radians(angle)),cos(radians(angle))
        dx,dy=d['x']-x,d['y']-y
        if not i:d['range']=np.hypot(dx,dy)
        along=dx*s+dy*c
        keep|=(along>(150 if shot=='tst' else -130))&(abs(dx*c-dy*s)<along*20.5/lens+290)
    return keep

def schedule(d):
    a,b=d['start'],d['end']
    k=(d['kind']-d['ix'])%4
    up=np.where(a<=1945,-10000,1081+((a-1945)*400+8)//9+k*4)
    down=np.where(b>2026,400000,1080+(b-1945)*400//9-k*2)
    room=(down-up)*44//100
    rise=np.minimum(room,54+k*4)
    assert np.all(rise>=8) and np.all((a>=d['land'])|(a<=1945))
    fall=down-np.minimum(room,63-k*3)
    return np.c_[up,up+rise,np.maximum(fall,1081),down]

def motion(ob,verts,owner,base,roof,times):
    a,b,c,d=times
    ob.shape_key_add(name='Basis',from_mix=False)
    for name,shift,frames in (
        ('Below grade',roof-base+1,(a+3,b,c,d-3)),
        ('Submerged',np.maximum(0,base+12),(a,a+3,d-3,d))):
        key=ob.shape_key_add(name=name,from_mix=False)
        co=verts.copy()
        co[:,2]-=shift[owner]
        key.data.foreach_set('co',co.ravel())
        for f,v,on in zip(frames,(1,0,0,1),(a,a,d,d)):
            if on:
                key.value=v
                key.keyframe_insert(data_path='value',frame=int(f))
    for fc in ob.data.shape_keys.animation_data.action.fcurves:
        pts=fc.keyframe_points
        for i,p in enumerate(pts):
            x,y=p.co
            p.interpolation='BEZIER'
            p.handle_left_type=p.handle_right_type='FREE'
            left=pts[i-1].co[0] if i else x-1
            right=pts[i+1].co[0] if i+1<len(pts) else x+1
            p.handle_left=(x-(x-left)/3,y)
            p.handle_right=(x+(right-x)/3,y)
        fc.update()
    ob.cycles.use_deform_motion=True

def parcels(ctx):
    with np.load(ROOT/'assets/city/data.npz') as archive:
        d=dict(archive)
    return d,active_parcels(d['start'],d['end'],ctx.year)

def build(ctx):
    from stage3.urban import film
    if ctx.shot=='peak':return film.build(ctx)

    d,keep=parcels(ctx)
    keep&=field(d,ctx.shot)
    if getattr(ctx,'mask',None) is not None:keep&=ctx.mask
    i=np.flatnonzero(keep)
    if not len(i):return
    d.update(centre=np.c_[d['x'],d['y']],survey_ix=d['ix'],old_low=np.full(len(keep),np.inf,'f'),
             roof=np.load(ROOT/'stage2/urban/roof.npy'))
    mats=[material(ctx,'city:'+c) for c in PALETTE]
    faces,plant,pitched=film.batch(ctx,d,i,(0,)*4,mats)
    stats=dict(C_tasks=1,C_batch_parcels=len(i),C_faces=faces,C_plant=plant,C_pitched=int(pitched))
    print('URBAN',stats,flush=True)
    ctx.stats.update(stats,C_visible=len(i),C_estimates=int(d['estimated'][i].sum()),
                     C_max_start=int(d['start'][i].max()),C_min_end=int(d['end'][i].min()))
