"""Historical waterfront and ferries for the Peak and Lion Rock views."""
from math import atan2,cos,radians,sin
import numpy as np
from geometry import Context,direct
from look import material
from timing import frame_year
from shots.tst import model as s

PIER=radians(-50.5)
BERTH=radians(52.1)


def bevel(ob,width,harden=False):
    b=ob.modifiers.new('TST · soften arrises' if harden else 'Masonry edge','BEVEL')
    b.width=width
    b.segments=2
    b.limit_method='ANGLE'
    b.angle_limit=.65
    b.use_clamp_overlap=True
    b.harden_normals=harden


def ease(x):
    u=max(0,min(1,x))
    return u*u*(3-2*u)


def gain(f,start,end):
    y=frame_year(f)
    return ease((y-start)/1.35)*ease((end-y)/1.35)


class Piece(Context):
    """Split the modern pier along the cross-hall midpoint for phased construction."""
    night=False
    sea=0
    dx,dy=cos(PIER),sin(PIER)
    def __init__(self,year,side=0):
        self.year,self.side=year,side
        self.parts={}

    def distance(self,x,y):
        return self.side*((x-417.85)*self.dx+(y-205)*self.dy)

    def box(self,name,center,size,mat,rot=0):
        w,d,h=size
        if self.side and w>80:
            x,y,z=center
            a=self.side*w/4
            center=x+a*cos(rot),y+a*sin(rot),z
            size=w/2,d,h
        super().box(name,center,size,mat,rot)

    def poly(self,name,pts,z0,z1,mat):
        if self.side:
            clipped=[]
            a=pts[-1]
            da=self.distance(*a)
            for b in pts:
                db=self.distance(*b)
                if (da<0)!=(db<0):
                    clipped.append(tuple(u+(v-u)*da/(da-db) for u,v in zip(a,b)))
                if db>=0:clipped.append(b)
                a,da=b,db
            pts=clipped
        super().poly(name,pts,z0,z1,mat)

    def mesh(self,name,verts,faces,mat):
        if self.side and sum(self.distance(x,y) for x,y,z in verts)<0:return
        super().mesh(name,verts,faces,mat)

    def body(self,ctx,key,z=0,width=.06):
        xyz,indices,counts,slots,mats=[],[],[],[],[]
        for mat,(verts,faces) in self.parts.items():
            offset=len(xyz)
            xyz.extend(verts)
            indices.extend(i+offset for face in faces for i in face)
            counts.extend(map(len,faces))
            slots.extend([len(mats)]*len(faces))
            mats.append(material(ctx,mat))
        ob=direct('TST distant · tst_'+key,np.asarray(xyz)-(0,0,z),indices,counts,mats,slots)
        bevel(ob,width)
        ctx.stats['tst_distant_faces']=ctx.stats.get('tst_distant_faces',0)+len(counts)
        return ob


def sailing(f):
    # Blend course changes as Central's landing moves with reclamation.
    y=frame_year(f)
    a=ease((y-1945)/25)
    b=ease((y-1983)/37)
    x,y=451-60*a,195-65*a
    u=.451-.00225*((f-721)/60)
    return x+(-554.6+146.4*a+49.2*b-x)*u,y+(-1049+124*a+395*b-y)*u


def vessel(f,sea,k,berthed):
    t=(f-1)/60
    if berthed:
        h=BERTH
        shift=1.2*sin(t*.41)
        x,y=373.1+shift*cos(h),184.9+shift*sin(h)
    else:
        x,y=sailing(f)
        dx,dy=sailing(f+1)
        sx,sy=sailing(f-1)
        h=atan2(dy-sy,dx-sx)
    z=sea+.035*sin(1.94*t)-5*(1-ease(6*k))
    return (x,y,z),(.003*sin(t*1.36),.002*cos(t*2.13),h),(1,1,max(.00005,k))


def build(ctx):
    if ctx.shot not in ('peak','lion'):return
    first,last=frame_year(ctx.begin-1),frame_year(ctx.end+1)

    def place(key,fn,start,base,end=2100,side=0):
        if last<start or first>=end:return
        p=Piece(start,side)
        fn(p)
        def transform(f):
            k=gain(f,start,end)
            return (0,0,base-9*(1-ease(k*7))),(0,0,0),(1,1,max(k,.00005))
        ctx.key_object(p.body(ctx,key,base),transform)

    def pier(p):s.pier(p,False)
    place('clock',lambda p:s.clock(p,False),1915,4.2)
    place('station',s.station,1915,4.15,1978)
    place('oldpier',pier,1914,1.25,1957)
    place('pier',pier,1957,1.25,side=-1)
    place('pier_east',pier,1958,1.25,side=1)
    place('terrace',lambda p:s.seafront(p,False),1989,0)
    place('deck',s.deck,2006,4.16)

    def ferry(key,start=1958,end=2100,berthed=False):
        if last<start or first>=end:return
        p=Piece(start)
        s.ferry(p,0,0,0,start>=1958)
        if not berthed:
            for d in s.SIDES:
                p.mesh(key,[(-7,d*3,.15),(-25,d*6.8,.15),(-52,d*11,.14),
                            (-32,d*6.6,.15),(-16,d*4,.15)],[(0,1,2,3,4)],'#a7c2be')
        ctx.key_object(p.body(ctx,key,width=.025),lambda f:vessel(f,ctx.sea,gain(f,start,end),berthed))

    ferry('steam',1898,1958)
    ferry('diesel')
    ferry('diesel_berth',berthed=True)
