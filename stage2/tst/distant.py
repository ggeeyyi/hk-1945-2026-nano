"""Victoria Harbour, long views. Rigid bodies are built once for each shot interval."""
from math import atan2, cos, radians, sin
from types import SimpleNamespace
import numpy as np
from geometry import Context, direct
from look import material
from timing import frame_year
from shots.tst import model as s

ZERO=(0.,0.,0.)
AXIS=(cos(radians(-50.5)),sin(radians(-50.5)))


def terrain(ctx,x,y,z):
    # Avoid changing the static quay mesh when a peak job is split at 1989.
    proxy=SimpleNamespace(shot=ctx.shot,year=1945 if ctx.shot=='peak' else ctx.year,sea=ctx.sea)
    return s.terrain(proxy,x,y,z)


def ease(v):
    u=max(0.,min(1.,v))
    return u*u*(3.-2.*u)


def gain(year,start,end):
    return ease((year-start)/1.35)*ease((end-year)/1.35)


class Piece(Context):
    """Material batches on one object. Split the surveyed pier at the cross-hall midpoint."""
    def __init__(self,owner,year,side=0,only=None):
        self.owner,self.year,self.side,self.only=owner,year,side,only
        self.parts={}
        self.night=False
        self.round=1
        self.sea=0.

    def distance(self,x,y):
        return self.side*((x-417.85)*AXIS[0]+(y-205.)*AXIS[1])

    def box(self,name,center,size,mat,rot=0.):
        if self.side and size[0]>80:
            x,y,z=center
            d=self.side*size[0]*.25
            center=(x+d*cos(rot),y+d*sin(rot),z)
            size=(size[0]*.5,size[1],size[2])
        super().box(name,center,size,mat,rot)

    def poly(self,name,pts,z0,z1,mat):
        if self.side:
            clipped=[]
            a=pts[-1]
            for b in pts:
                da,db=self.distance(*a),self.distance(*b)
                if (da<0.)!=(db<0.):
                    clipped.append(tuple(u+(v-u)*da/(da-db) for u,v in zip(a,b)))
                if db>=0.:clipped.append(b)
                a=b
            pts=clipped
        super().poly(name,pts,z0,z1,mat)

    def mesh(self,name,verts,faces,mat):
        if self.only and self.only!=name:return
        if self.side and sum(self.distance(x,y) for x,y,z in verts)<0.:return
        super().mesh(name,verts,faces,mat)

    def body(self,label,z=0.,bevel=.06):
        xyz=[];indices=[];counts=[];slots=[];mats=[]
        for key,(verts,faces) in self.parts.items():
            offset=len(xyz)
            xyz.extend(verts)
            for face in faces:
                indices.extend(i+offset for i in face)
                counts.append(len(face))
            slots.extend([len(mats)]*len(faces))
            mats.append(material(self.owner,key))
        if not counts:raise ValueError(label)
        ob=direct('TST distant · '+label,np.asarray(xyz)-[0.,0.,z],indices,counts,mats,slots)
        if bevel:
            b=ob.modifiers.new('Masonry edge','BEVEL')
            b.width=bevel;b.segments=2;b.limit_method='ANGLE';b.angle_limit=.65
            b.use_clamp_overlap=True
        stats=self.owner.stats
        stats['tst_distant_faces']=stats.get('tst_distant_faces',0)+len(counts)
        return ob


def sailing(f):
    # The offshore corridor follows the three Central landings. Blend course
    # changes over the reclamation periods to avoid teleporting a moving ferry.
    y=frame_year(f)
    a=ease((y-1945.)/25.)
    b=ease((y-1983.)/37.)
    tx=451.-60.*a;ty=195.-65.*a
    cx=-554.6+146.4*a+49.2*b;cy=-1049.+124.*a+395.*b
    u=.451-.00225*((f-721.)/60.)
    return tx+(cx-tx)*u,ty+(cy-ty)*u


def vessel(f,sea,start,end,berthed=False):
    t=(f-1.)/60.
    if berthed:
        h=radians(52.1)
        shift=1.2*sin(t*.41)
        x,y=373.1+shift*cos(h),184.9+shift*sin(h)
    else:
        x,y=sailing(f)
        dx,dy=sailing(f+1);sx,sy=sailing(f-1)
        h=atan2(dy-sy,dx-sx)
    k=gain(frame_year(f),start,end)
    z=sea+.035*sin(1.94*t)-5.*(1.-ease(6.*k))
    return (x,y,z),(.003*sin(t*1.36),.002*cos(t*2.13),h),(1.,1.,max(.00005,k))


def build(ctx):
    if ctx.shot not in ('peak','lion'):return
    first,last=frame_year(ctx.begin-1),frame_year(ctx.end+1)
    # Dates follow shots/tst/rows.csv. End is exclusive, incl. old station demolition.
    for key,start,end,year,base,side,fn,args in (
        ('tst_clock',1915,2100,1945,4.2,0,s.clock,(False,)),
        ('tst_station',1915,1978,1945,4.15,0,s.station,()),
        ('tst_oldpier',1914,1957,1945,1.25,0,s.pier,(False,)),
        ('tst_pier',1957,2100,1958,1.25,-1,s.pier,(False,)),
        ('tst_pier_east',1958,2100,1958,1.25,1,s.pier,(False,)),
        ('tst_terrace',1989,2100,1989,0.,0,s.seafront,(False,)),
        ('tst_deck',2006,2100,2006,4.16,0,s.seafront,(True,)),
    ):
        if last<start or first>=end:continue
        p=Piece(ctx,year,side,key if key=='tst_deck' else None)
        fn(p,*args)
        obj=p.body(key,base)
        def transform(f,start=start,end=end,base=base):
            k=gain(frame_year(f),start,end)
            return (0.,0.,base-9.*(1.-ease(k*7.))),ZERO,(1.,1.,max(k,.00005))
        ctx.key_object(obj,transform)

    for key,start,end,modern,berthed in (
        ('tst_steam',1898,1958,False,False),
        ('tst_diesel',1958,2100,True,False),
        ('tst_diesel_berth',1958,2100,True,True),
    ):
        if last<start or first>=end:continue
        p=Piece(ctx,start)
        s.ferry(p,0.,0.,0.,modern,False)
        if not berthed:
            for d in (-1,1):
                p.mesh(key,[(-7,d*3,.15),(-25,d*6.8,.15),(-52,d*11,.14),
                            (-32,d*6.6,.15),(-16,d*4,.15)],[(0,1,2,3,4)],'#a7c2be')
        obj=p.body(key,bevel=.025)
        ctx.key_object(obj,lambda f,a=start,b=end,m=berthed:vessel(f,ctx.sea,a,b,m))
