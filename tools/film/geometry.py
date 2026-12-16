from pathlib import Path
from math import sin,cos,pi,tau
from mathutils import Vector
import bpy
import numpy as np
from timing import frame_year,solar

ROOT=Path(__file__).resolve().parents[2]

def link(name,mesh):
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(ob)
    return ob

def direct(name,verts,indices,counts,materials,slots=None,smooth=False):
    m=bpy.data.meshes.new(name)
    v=np.asarray(verts,'f').ravel()
    ix=np.asarray(indices,'i').ravel()
    if not np.isfinite(v).all():raise ValueError(name)
    if isinstance(counts,int):start=np.arange(0,ix.size,counts,dtype='i')
    else:
        c=np.asarray(counts,'i')
        start=np.cumsum(c,dtype='i')-c
    def put(data,n,key,values):
        data.add(n)
        data.foreach_set(key,values)
    put(m.vertices,v.size//3,'co',v)
    put(m.loops,ix.size,'vertex_index',ix)
    put(m.polygons,len(start),'loop_start',start)
    for mat in materials:m.materials.append(mat)
    if slots is not None:m.polygons.foreach_set('material_index',np.asarray(slots,'i'))
    m.polygons.foreach_set('use_smooth',np.full(len(start),smooth,bool))
    m.update(calc_edges=True)
    return link(name,m)

def prism(n):
    return (tuple(reversed(range(n))),tuple(range(n,2*n)),
            *((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)))

BOX=((0,3,2,1),*prism(4)[1:])

class Context:
    sea=1.25
    round=6

    def __init__(self,shot,first,last,begin,end):
        self.shot=shot
        self.first,self.last=first,last
        self.begin,self.end=begin,end
        self.update(begin)
        self.callbacks=[]
        self.parts,self.mats,self.stats={},{},{}
        self.proj=np.load(ROOT/'tools/stage1/xy.npy')
        self.dem=np.load(ROOT/'assets/terrain/original5.npy',mmap_mode='r')

    def update(self,f):
        self.frame=f
        self.u=(f-self.first)/(self.last-self.first)
        self.year=frame_year(f)
        self.az,self.alt=solar(f)
        self.night=self.alt<0

    def xy(self,lon,lat):
        x,y=lon-114.15,lat-22.3
        return tuple(np.array([x**i*y**j for i in range(5) for j in range(5-i)])@self.proj)

    def z(self,x,y):
        i=int((x+35000)/5+.5)
        j=int((y+17000)/5+.5)
        return float(self.dem[j,i]) if 0<=i<12751 and 0<=j<9601 else 0.

    def visible(self,start,end=None):
        return (start is None or self.year>=float(start)) and (not end or self.year<float(end))

    def mesh(self,name,verts,faces,mat):
        if not len(verts) or not len(faces):return
        v,f=self.parts.setdefault(mat,([],[]))
        base=len(v)
        v.extend(verts)
        f.extend(tuple(base+int(i) for i in face) for face in faces if len(face)>=3)

    def box(self,name,center,size,mat,rot=0):
        x,y,z=center
        a,b,c=(abs(t)/2 for t in size)
        u,v=cos(rot),sin(rot)
        self.mesh(name,[(x+i*u-j*v,y+j*u+i*v,z+k) for k in (-c,c)
                        for i,j in ((-a,-b),(a,-b),(a,b),(-a,b))],BOX,mat)

    def poly(self,name,points,z0,z1,mat):
        p=list(points)
        if len(p)>2 and tuple(p[-1])==tuple(p[0]):p.pop()
        if len(p)<3:return
        if sum(x*b-y*a for (x,y),(a,b) in zip(p,p[1:]+p[:1]))<0:p.reverse()
        self.mesh(name,[(x,y,z) for z in (z0,z1) for x,y in p],prism(len(p)),mat)

    def cyl(self,name,a,b,radius,mat,n=12,r2=None):
        a,b=Vector(a),Vector(b)
        axis=b-a
        if axis.length<1e-5:return
        axis.normalize()
        q=axis.orthogonal().normalized()
        s=axis.cross(q)
        n=int(n)
        ring=[q*cos(tau*i/n)+s*sin(tau*i/n) for i in range(n)]
        top=radius if r2 is None else max(r2,.0001)
        self.mesh(name,[tuple(p+d*r) for p,r in ((a,radius),(b,top)) for d in ring],prism(n),mat)

    def line(self,name,pts,radius,mat,n=6):
        for a,b in zip(pts,pts[1:]):self.cyl(name,a,b,radius,mat,n)

    def sphere(self,name,center,radii,mat,n=12):
        x,y,z=center
        a,b,c=radii if hasattr(radii,'__len__') else (radii,)*3
        k=max(3,n//2)
        v=[(x,y,z-c)]
        ring=[(cos(tau*i/n),sin(tau*i/n)) for i in range(n)]
        for j in range(1,k):
            t=pi*(j/k-.5)
            dx,dy,h=a*cos(t),b*cos(t),z+c*sin(t)
            v.extend((x+dx*u,y+dy*w,h) for u,w in ring)
        v.append((x,y,z+c))
        faces=[]
        for i in range(n):
            l,r=i+1,(i+1)%n+1
            faces.append((0,r,l))
            for j in range(k-2):
                faces.append((l,r,r+n,l+n))
                l+=n
                r+=n
            faces.append((l,r,len(v)-1))
        self.mesh(name,v,faces,mat)

    def flush(self,prefix):
        from look import material
        objects=[]
        for key,(v,f) in self.parts.items():
            if not f:continue
            mat=material(self,key)
            name=prefix+' / '+mat.name
            m=bpy.data.meshes.new(name)
            m.from_pydata(v,[],f)
            m.materials.append(mat)
            m.update()
            objects.append(link(name,m))
        self.parts.clear()
        return objects

    def on_frame(self,fn):
        self.callbacks.append(fn)
        return fn

    def key_object(self,ob,fn):
        # Include shutter samples on either side, without crossing a cut.
        frames=range(max(self.first,self.begin-1),min(self.last,self.end+1)+1)
        values=[fn(f) for f in frames]
        ob.rotation_mode='XYZ'
        for key,rows in zip(('location','rotation_euler','scale'),zip(*values)):
            a=np.array(rows,float)
            setattr(ob,key,a[0])
            if key=='rotation_euler':a=np.unwrap(a,axis=0)
            for i,v in enumerate(a.T):
                if v.min()==v.max():continue
                ad=ob.animation_data_create()
                if not ad.action:ad.action=bpy.data.actions.new(ob.name+' • motion')
                curve=ad.action.fcurves.new(key,index=i)
                pts=curve.keyframe_points
                pts.add(len(frames))
                pts.foreach_set('co',np.column_stack((frames,v)).astype('f').ravel())
                for p in pts:p.interpolation='LINEAR'
                curve.update()
        ad=ob.animation_data
        if ad and ad.action and ad.action.slots:ad.action_slot=ad.action.slots[0]
        return ob
