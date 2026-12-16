"""No render. Validate Blender evaluation, analytical image-space limits and deterministic timing."""
import sys,os,time,json,hashlib
from pathlib import Path
sys.path[:0]=[os.getcwd(),os.path.join(os.getcwd(),'tools/film')]
import numpy as np,bpy
from geometry import Context
from stage2.trees import film

def make(f):
    ctx=Context(f)
    ctx.eye=(-1830.4199304456615,-1521.283101362091,417.5)
    ctx.target=(1824.1186493978535,744.6268192736222,-504.34012427384266)
    ctx.lens=25.8;ctx.visibility=14000.;ctx.haze=(.49,.59,.61)
    t0=time.perf_counter()
    keys=film.understorey(ctx)
    print('build',ctx.stats,'time',round(time.perf_counter()-t0,4),'s')
    return ctx,keys
def call(ctx,f):
    ctx.update(f)
    for cb in ctx.callbacks:cb(ctx)
def check(ctx,keys,frames):
    dg=bpy.context.evaluated_depsgraph_get()
    screen=film.projection(ctx)
    targets={}
    perframe=[]
    for f in frames:
        call(ctx,f)
        t=time.perf_counter()
        bpy.context.view_layer.update()
        perframe.append(time.perf_counter()-t)
        pts=[];digest=hashlib.sha256()
        for ob in sorted(bpy.context.scene.objects,key=lambda ob:ob.name):
            if not ob.name.startswith('Peak · '):continue
            me=ob.evaluated_get(dg).data
            v=np.empty((len(me.vertices),3),np.float32)
            me.vertices.foreach_get('co',v.ravel());assert np.isfinite(v).all()
            digest.update(v.tobytes())
            if 'far' not in ob.name:pts.append(v)
        px,py=screen(np.concatenate(pts))
        ok=(px>=0)&(px<1280)&(py<=720)
        bins=np.full(16,720.)
        np.minimum.at(bins,(px[ok]/80).astype(int),py[ok])
        shape=[k.value for k,_ in keys]
        print(f,'year',round(ctx.year,4),'max key',round(max(shape),5),'Crest y by 80px',bins.round().astype(int).tolist(),'envelope',round(np.mean((720-bins)/720),4),digest.hexdigest()[:16],flush=True)
        if f in targets:assert targets[f]==digest.hexdigest()
        targets[f]=digest.hexdigest()
    print('mean Blender update (s)',np.mean(perframe))
    return targets
def run():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    c,k=make(901)
    for ob in bpy.context.scene.objects:
        assert not ob.data.validate(verbose=True)
    a=check(c,k,[901,1526,1970,2415,2859,3304,4193,4861,1970])
    vals=[];t=time.perf_counter()
    for f in range(721,5041):
        call(c,f);vals.append([key.value for key,period in k])
    d=np.diff(np.asarray(vals),axis=0)
    print('time 4320 callbacks (s)',time.perf_counter()-t,'max delta',d.max())
    assert d.min()>=0 and d.max()<.002
    bpy.ops.wm.read_factory_settings(use_empty=True)
    c,k=make(4861)
    b=check(c,k,[4861,1970,901])
    assert all(a[i]==b[i] for i in b)
    print('two builds identical at 1945 / 1965 / 2026')
run()
