from pathlib import Path
import bpy, math, importlib.util, os
import numpy as np
from mathutils import Vector
from timing import *
ROOT=Path(__file__).resolve().parents[2]
def module(path):
    spec=importlib.util.spec_from_file_location(path.parent.name+'_'+path.stem,str(path))
    m=importlib.util.module_from_spec(spec)
    import sys
    sys.modules[spec.name]=m
    spec.loader.exec_module(m)
    return m
def link(name,mesh):
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(ob)
    return ob
def direct(name,verts,indices,counts,materials,slots=None,smooth=False):
    me=bpy.data.meshes.new(name)
    v=np.ascontiguousarray(verts,dtype=np.float32).reshape(-1)
    if not np.all(np.isfinite(v)): raise ValueError(name+' non-finite vertex')
    me.vertices.add(v.size//3)
    me.vertices.foreach_set('co',v)
    ix=np.ascontiguousarray(indices,dtype=np.int32).ravel()
    me.loops.add(ix.size)
    me.loops.foreach_set('vertex_index',ix)
    if isinstance(counts,int):
        start=np.arange(0,ix.size,counts,dtype=np.int32)
    else:
        start=np.cumsum(counts,dtype=np.int32)-np.asarray(counts,np.int32)
    me.polygons.add(len(start))
    me.polygons.foreach_set('loop_start',start)
    for mat in materials: me.materials.append(mat)
    if slots is not None: me.polygons.foreach_set('material_index',np.asarray(slots,dtype=np.int32))
    me.polygons.foreach_set('use_smooth',np.full(len(start),smooth,bool))
    me.update(calc_edges=True)
    return link(name,me)
BOX=((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))
class Context:
    def __init__(self,f,r=6,year=None,begin=None,end=None,preview=False,revision=1):
        self.frame=f; self.round=r
        self.begin=begin or f;self.end=end or f;self.preview=preview;self.revision=revision;self.callbacks=[]
        self.shot,self.u,self.label=shot(f)
        self.first,self.last=next((60*a+1,60*b) for k,a,b,_ in SHOTS if a*60<f<=b*60)
        self.year=frame_year(f) if year is None else year
        self.sea=1.25
        self.az,self.alt=solar(f); self.night=self.alt<0
        self.proj=np.load(ROOT/'tools/stage1/xy.npy')
        self.dem=np.load(ROOT/'assets/terrain/original5.npy',mmap_mode='r')
        self.parts={}; self.mats={}; self.stats={}
        self.area=None
    def xy(self,lon,lat):
        x=lon-114.15; y=lat-22.3
        return tuple(np.array([x**i*y**j for i in range(5) for j in range(5-i)])@self.proj)
    def z(self,x,y):
        i=int((x+35000)/5+.5); j=int((y+17000)/5+.5)
        return float(self.dem[j,i]) if 0<=i<12751 and 0<=j<9601 else 0.
    def visible(self,start,end=None):
        return (start is None or self.year>=float(start)) and (not end or self.year<float(end))
    def mesh(self,name,verts,faces,mat):
        if not len(verts) or not len(faces): return
        v,f=self.parts.setdefault(mat,([],[]))
        offset=len(v)
        v.extend(verts)
        f.extend(tuple(offset+int(ix) for ix in face) for face in faces if len(face)>=3)
    def box(self,name,center_xyz,size_xyz,mat,rot=0):
        x,y,z=center_xyz; a,b,c=(abs(t)/2 for t in size_xyz)
        co=math.cos(rot); si=math.sin(rot)
        self.mesh(name,[(x+i*co-j*si,y+j*co+i*si,z+k) for k in (-c,c) for i,j in ((-a,-b),(a,-b),(a,b),(-a,b))],BOX,mat)
    def poly(self,name,xy_list,z0,z1,mat):
        p=list(xy_list)
        if len(p)>2 and tuple(p[-1])==tuple(p[0]): p.pop()
        n=len(p)
        if n<3:return
        if sum(x*yy-y*xx for (x,y),(xx,yy) in zip(p,p[1:]+p[:1]))<0:p.reverse()
        self.mesh(name,[(x,y,z) for z in (z0,z1) for x,y in p],
            [tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],mat)
    def cyl(self,name,a_xyz,b_xyz,radius,mat,n=12,r2=None):
        a,b=Vector(a_xyz),Vector(b_xyz)
        normal=b-a
        if normal.length<.00001:return
        normal.normalize()
        q=normal.orthogonal().normalized()
        s=normal.cross(q); n=int(n)
        dirs=[q*math.cos(math.tau*i/n)+s*math.sin(math.tau*i/n) for i in range(n)]
        r2=radius if r2 is None else max(r2,.0001)
        self.mesh(name,[tuple(a+d*radius) for d in dirs]+[tuple(b+d*r2) for d in dirs],
            [tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],mat)
    def line(self,name,pts_xyz,radius,mat,n=6):
        for a,b in zip(pts_xyz,pts_xyz[1:]): self.cyl(name,a,b,radius,mat,n)
    def sphere(self,name,center_xyz,radii_xyz,mat,n=12):
        x,y,z=center_xyz
        a,b,c=radii_xyz if hasattr(radii_xyz,'__len__') else [radii_xyz]*3
        k=max(3,n//2)
        v=[(x,y,z-c)]
        for j in range(1,k):
            z1=math.pi*(j/k-.5); t=math.cos(z1)
            v.extend((x+a*t*math.cos(math.tau*i/n),y+b*t*math.sin(math.tau*i/n),z+c*math.sin(z1)) for i in range(n))
        v.append((x,y,z+c))
        faces=[]
        for i in range(n):
            a1=1+i; b1=1+(i+1)%n
            faces.append((0,b1,a1))
            for j in range(k-2):
                faces.append((a1,b1,b1+n,a1+n));a1+=n;b1+=n
            faces.append((a1,b1,len(v)-1))
        self.mesh(name,v,faces,mat)
    def flush(self,prefix):
        from look import material
        total=0;objects=[]
        for key,(v,f) in self.parts.items():
            if not f: continue
            mat=material(self,key)
            name=prefix+' / '+mat.name
            me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.materials.append(mat);me.update()
            ob=link(name,me)
            objects.append(ob)
            total+=len(f)
        self.stats[prefix]=total
        print('BUILT',prefix,total,'faces',flush=True)
        self.parts.clear()
        return objects
    def on_frame(self,fn):
        self.callbacks.append(fn)
        return fn
    def update(self,f):
        self.frame=f
        k,self.u,self.label=shot(f)
        assert k==self.shot
        self.year=frame_year(f);self.az,self.alt=solar(f);self.night=self.alt<0
    def key_object(self,ob,fn):
        # Evaluate the two neighbouring shutter positions even for an isolated frame.
        start=max(self.first,self.begin-1);end=min(self.last,self.end+1)
        frames=list(range(start,end+1))
        values=[fn(f) for f in frames]
        if not all(len(t)==3 for t in values): raise ValueError(ob.name)
        ob.rotation_mode='XYZ'
        for channel,vals in zip(('location','rotation_euler','scale'),zip(*values)):
            arr=np.array(vals,dtype=float)
            if arr.shape!=(len(frames),3):raise ValueError((ob.name,channel,arr.shape))
            setattr(ob,channel,arr[0])
            if channel=='rotation_euler':arr=np.unwrap(arr,axis=0)
            for dim in range(3):
                v=arr[:,dim]
                if v.min()==v.max():continue
                if not ob.animation_data or not ob.animation_data.action:
                    ob.animation_data_create();ob.animation_data.action=bpy.data.actions.new(ob.name+' • motion')
                curve=ob.animation_data.action.fcurves.new(channel,index=dim)
                pts=curve.keyframe_points;pts.add(len(frames));pts.foreach_set('co',np.stack((frames,v),1).astype('f').ravel())
                for p in pts:p.interpolation='LINEAR'
                curve.update()
        ad=ob.animation_data
        if ad and ad.action and ad.action.slots:ad.action_slot=ad.action.slots[0]
        return ob
