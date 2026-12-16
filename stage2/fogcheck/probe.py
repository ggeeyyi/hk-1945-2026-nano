"""CPU-only geometry diagnostic. Stops engine.build before CUDA setup."""
import sys,inspect,csv,time
sys.dont_write_bytecode=True
from pathlib import Path
from types import SimpleNamespace
sys.path[:0]=[str(Path(p).resolve()) for p in ('tools/film','tools','.')]
import engine
import numpy as np,bpy,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D=Path('stage2/fogcheck')
src=inspect.getsource(engine.build).split('    gpu=cuda_setup.')[0]
assert 'render.render' not in src and 'enable_cuda' not in src
exec(src+'    return ctx,sc\n',engine.__dict__)
ctx,sc=engine.build([5941],SimpleNamespace(mode='preview',revision=3))
def update(f):
    base=round(f)
    ctx.update(base)
    for fn in ctx.callbacks:fn(ctx)
    sc.frame_set(math.floor(f),subframe=f-math.floor(f))
update(6116)
cam=sc.camera
sun=next(o for o in sc.objects if o.type=='LIGHT' and o.data.type=='SUN')
objects=[o for o in sc.objects if o.type=='MESH' and not o.hide_render]
print('Objects',len(objects),'lights',[(o.name,o.data.type,o.data.energy,tuple(o.location)) for o in sc.objects if o.type=='LIGHT'],flush=True)
ref=Vector(cam.location)
stat=[];dyn=[];trees={}
dg=bpy.context.evaluated_depsgraph_get()
for ob in objects:
    bb=[Vector(v) for v in ob.bound_box]
    is_dyn=ob.parent or ob.animation_data or ob.constraints
    total=(ob,bb)
    (dyn if is_dyn else stat).append(total)
    if is_dyn:continue
    center=sum(bb,Vector())/8
    if (ob.matrix_world@center-ref).length-(bb[0]-center).length>105:continue
    o=ob.evaluated_get(dg);m=o.data
    vertices=np.empty(3*len(m.vertices),'f4')
    m.vertices.foreach_get('co',vertices)
    v=vertices.reshape(-1,3)@np.asarray(o.matrix_world.to_3x3()).T+np.asarray(o.matrix_world.translation)
    dis=np.linalg.norm(v-np.asarray(ref),axis=1)
    print('Nearest vertices',ob.name,round(float(dis.min()),4),len(m.vertices),flush=True)
    if dis.min()>115 and ob.name!='HK terrain':continue
    if len(m.vertices)>60000 and len(m.loops)==4*len(m.polygons):
        # Large quads, retain only nearby geometry for 50 m frustum tests.
        loops=np.empty(len(m.loops),'i')
        m.loops.foreach_get('vertex_index',loops)
        quads=loops.reshape(-1,4)
        f=quads[(dis[quads]<120).any(axis=1)]
        if len(f)==0:continue
        ids,ii=np.unique(f,return_inverse=True)
        trees[ob.name]=BVHTree.FromPolygons(v[ids].tolist(),ii.reshape(-1,4).tolist())
    else:
        trees[ob.name]=BVHTree.FromPolygons(v.tolist(),[tuple(p.vertices) for p in m.polygons])
print('static BVH',trees.keys(),'animated objects',[(o.name,tuple(o.matrix_world.translation)) for o,bb in dyn],flush=True)
rays=[Vector((x*(36/270),y*(20.25/270),-1)).normalized() for x in np.linspace(-1,1,11) for y in np.linspace(-1,1,7)]
log=[]
angles=[]
for f in sorted(list(range(5941,6421))+[x+q for x in range(6113,6120) for q in (-.25,.25)]):
    update(f)
    w=cam.matrix_world.copy();eye=w.translation;quat=w.to_quaternion();fw=quat@Vector((0,0,-1));sd=sun.matrix_world.to_quaternion()@Vector((0,0,1))
    e=cam.rotation_euler.copy()
    angles.append((f,*e,*fw,*sd,sun.data.energy))
    nearest=100.;who='none';hits=0;sh=[]
    for name,t in trees.items():
        for ray in rays:
            p,n,j,d=t.ray_cast(eye,quat@ray,55.)
            if j is not None:
                hits+=1
                if d<nearest:nearest,who=d,name
        if t.ray_cast(eye,sd,55.)[2] is not None:sh.append(name)
    inv=w.inverted()
    mov=10000.;mn='';cloud=10000.;candidates=[]
    for ob,bb in dyn:
        mat=inv@ob.matrix_world
        pts=np.array([tuple(mat@v) for v in bb])
        low=pts.min(axis=0); high=pts.max(axis=0)
        closest=np.linalg.norm(np.maximum(np.maximum(low,-high),0.))
        if '流云' in ob.name:cloud=min(cloud,closest)
        if closest<mov:mov,mn=closest,ob.name
        if closest<55 and low[2]<-.13:
            candidates.append(ob.name)
    row=(f,*eye,nearest,who,hits,mov,mn,cloud,','.join(candidates),','.join(sh),*e,*fw,*sd,sun.data.energy)
    log.append(row)
    if f in [5941,6420] or 6114<=f<=6118:print('sample',row,flush=True)
with open(D/'frames.csv','w') as fp:
    writer=csv.writer(fp)
    writer.writerow('f,x,y,z,near,name,hits,dynamic_bbox_min,dynamic_name,cloud_bbox_min,near_dynamic,local_sun_blockers,rx,ry,rz,fx,fy,fz,sx,sy,sz,power'.split(','))
    writer.writerows(log)
a=np.asarray(angles)
print('max component changes per sampled interval',np.abs(np.diff(a[:,1:],axis=0)).max(axis=0))
print('rows',len(log),'hits',sum(x[6] for x in log),'nearest dyn bbox',min(x[7] for x in log),'cloud min',min(x[9] for x in log),'sun blockers',set(x[11] for x in log))
