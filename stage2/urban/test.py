"""No-render Blender timing and geometry regression, run from project root."""
import sys
sys.dont_write_bytecode=True
sys.path[:0]=['tools/film','.']
import math,time,bpy
import numpy as np
from geometry import Context,ROOT
from timing import frame_year
from stage2.urban import film
from stage2.sky.film import sky
d=dict(np.load(ROOT/'assets/city/data.npz'))
up,full,fall,down=film.schedule(d).T
start=d['start'];end=d['end']
year=np.array([frame_year(i) for i in range(1,8161)])
assert np.all(year[np.clip(up-1,0,8159)]>=start)
assert np.all(year[np.clip(down-1,0,8159)]<end)
assert np.all((up<full)&(full<=fall)&(fall<down))
assert np.all(fall>=1081)
peak=film.field(d,'peak')
print('peak earliest fall',fall[peak].min(),'2026 first rise',up[peak&(start==2026)].min(),
      'last full',full[peak].max(),'total new in 2026',int((peak&(start==2026)).sum()))
print('schedule PASS',len(start),'estimated',d['estimated'].sum(),'single-year',np.sum(end-start==1),flush=True)
for shot,cams in film.VIEWS.items():
    keep=film.field(d,shot)
    for u in np.linspace(0.,1.,121):
        ex,ey,a,lens=np.array(cams[0])*(1-u)+np.array(cams[-1])*u
        s,c=math.sin(math.radians(a)),math.cos(math.radians(a))
        x,y=d['x']-ex,d['y']-ey
        fwd=x*s+y*c
        old=(fwd>(150 if shot=='tst' else -100))&(np.abs(x*c-y*s)<fwd*19.8/lens+220)
        assert not np.any(old&(~keep)),(shot,u,np.flatnonzero(old&(~keep))[:20])
    print('frustum envelope contains old crop',shot,'121 samples',flush=True)

def build(a,b):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    c=Context(a,begin=a,end=b)
    sky(c)
    t=time.monotonic()
    film.build(c)
    print('build',c.shot,a,b,round(time.monotonic()-t,3),'seconds',flush=True)
    return c

def probe(c,f):
    i=math.floor(f)
    c.update(max(c.first,min(c.last,i)))
    for fn in c.callbacks:fn(c)
    bpy.context.scene.frame_set(i,subframe=f-i)
    graph=bpy.context.evaluated_depsgraph_get()
    top=np.full(len(start),-np.inf,'f')
    for ob in bpy.context.scene.objects:
        if not ob.name.startswith('HK building'):continue
        me=ob.evaluated_get(graph).data
        assert me.attributes['wallcoord'].domain=='CORNER'
        assert me.attributes['roofpart'].domain=='FACE'
        nv=len(me.vertices);nf=len(me.polygons)
        ids=np.empty(nf,'i')
        me.attributes['parcel'].data.foreach_get('value',ids)
        for name,arr in [('wallheight',d['h']),('wallbase',d['z']),('start',start),('end',end)]:
            values=np.empty(nf,arr.dtype)
            me.attributes[name].data.foreach_get('value',values)
            assert np.array_equal(values,arr[ids])
        co=np.empty((nv,3),'f');me.vertices.foreach_get('co',co.ravel())
        assert np.all(np.isfinite(co))
        lo=np.empty(len(me.loops),'i');me.loops.foreach_get('vertex_index',lo)
        p=np.empty(nf,'i');me.polygons.foreach_get('loop_start',p)
        vertex_ids=np.full(nv,-1,'i')
        vertex_ids[lo]=np.repeat(ids,np.diff(np.r_[p,len(lo)]))
        assert np.min(vertex_ids)>=0
        np.maximum.at(top,vertex_ids,co[:,2])
    yr=frame_year(f)
    forbidden=(start>yr)|(end<=yr)
    assert not np.any((top>-10)&forbidden),(f,np.max(top[forbidden]))
    full_here=(full<=f)&(f<=fall)&film.field(d,c.shot)
    assert np.allclose(top[full_here],(d['z']+d['h'])[full_here],rtol=0,atol=.0002)
    top[top<-10]=-np.inf
    print('sample',f,yr,'above -10',int(np.isfinite(top).sum()),'fully risen',int(full_here.sum()),flush=True)
    return top

for a,b,samples in [(361,540,[361]),(901,1080,[901,1080,1081]),(1081,1260,[1125,1163]),
                    (2831,3010,[2900,2900.25,2900.75,2901]),(4645,4824,[4680.75,4681,4710,4824]),
                    (5041,5220,[5041]),(7981,8160,[8160])]:
    c=build(a,b)
    result=[probe(c,f) for f in samples]
    if a==2831:
        ok=np.isfinite(result[1])&np.isfinite(result[0])
        moving=np.abs(result[1][ok]-result[0][ok])>1e-4
        assert moving.any()
        print('quarter-frame moving parcels',int(moving.sum()))
    if a in [1081,2831,4645]:
        for j in ([0,2] if a==4645 else [1]):
            fr=samples[j];integer=round(fr)
            one=probe(build(integer,integer),fr)
            assert np.allclose(result[j],one,atol=.0002,rtol=0)
            print('isolated/segment top match PASS',fr,flush=True)
print('PASS',flush=True)
