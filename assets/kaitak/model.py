"""Kai Tak, the Cross-Harbour Tunnel and Victoria Harbour traffic, HK80 local metres.

The main scene provides the surrounding land, atmospheric perspective and water.
This module creates no global Blender state or additional rendering configuration.
"""
from math import cos, sin, radians, atan2, pi, hypot, copysign
import random
import numpy as np

STRIPS = (((3324,4890),(4380,4168),77,112),
          ((2896,3936),(4219,4464),47,72))
THRESHOLD = (2856,3724)
AXIS = -43.85
BASE = 5.82
CLOSE = 1998+186/365
CLEAR = [
    ('oldwest',3250,4150,765,686,24,1945,1958),
    ('oldeast',3780,4616,1350,765,-33.6,1945,1958),
    ('oldapron',3630,4396,1080,595,-2,1945,1958),
    ('prewar',3150,4280,215,83,45,1945,1965),
    ('northapron',3272,4022,828,535,45,1958,2012),
    ('northedge',3560,4140,456,325,-44,1958,2012),
    ('southapron',3533,3540,511,385,-44,1976,2022),
    ('cargo',3830,3990,248,107,-44,1976,2005),
    ('cargo2',4015,3765,241,80,46,1991,''),
    ('strip13',3768,2848,2600,318,AXIS,1958,2022),
    ('strip31',4991,1673,922,318,AXIS,1974,2013),
    ('storage',4867,1821,870,344,AXIS,2013,''),
    ('cruise',4960,1634,880,108,-44,2013,''),
    ('north',1635,995,312,90,99,1972,''),
    ('south',1879,-927,155,39,55,1972,''),
    ('stadium',3379,3357,260,315,1,2025,''),
    ('arena',3312,3735,292,173,-70.1,2025,''),
    ('youth',3103,3606,229,165,90,2025,''),
    ('airside',3456,4319,153,124,45.8,2023,'')
]
for i,(a,b,r,w) in enumerate(STRIPS):
    dx,dy=b[0]-a[0],b[1]-a[1]
    CLEAR.append(('old'+str(i+1),(a[0]+b[0])/2,(a[1]+b[1])/2,
                  round(hypot(dx,dy)+2*r+42),2*r+45,round(atan2(dy,dx)*180/pi,3),1945,1958))

def terrain(ctx,x,y,z):
    """Flatten only in-period airport footprints already on the coast team's land mask."""
    if ctx.shot not in ('peak','lion','tst'):
        return z
    x,y,z=np.broadcast_arrays(x,y,z)
    region=(z>2)&(x>2500)&(x<5550)&(y>1200)&(y<5310)
    if not region.any():
        return z
    xx,yy=x[region],y[region]
    score=np.zeros_like(xx,dtype=float)
    for key,xc,yc,w,d,a,start,end in CLEAR:
        if xc<2500 or ctx.year<start or end and ctx.year>=end:continue
        c,s=cos(radians(a)),sin(radians(a))
        dx,dy=xx-xc,yy-yc
        edge=np.maximum(abs(dx*c+dy*s)-w/2,abs(dy*c-dx*s)-d/2)
        score=np.maximum(score,np.clip(1-edge/20,0,1))
    out=z.copy()
    out[region]+=score*(BASE-out[region])
    return out


class Local:
    """Plan-aligned construction frame. Incoming elevations are relative to its floor."""
    def __init__(self,c,key,x,y,a=0,z=BASE):
        self.ctx=c
        self.key='kaitak_'+key
        self.x,self.y,self.z=x,y,z
        self.rot=radians(a)
        self.c,self.s=cos(self.rot),sin(self.rot)
    def p(self,x,y,z=0):
        return self.x+self.c*x-self.s*y, self.y+self.s*x+self.c*y, self.z+z
    def box(self,x,y,z,w,d,h,mat,a=0):
        self.ctx.box(self.key,self.p(x,y,z+h/2),(w,d,h),mat,self.rot+radians(a))
    def disk(self,x,y,z,r,h,mat,n=20,r2=None):
        self.ctx.cyl(self.key,self.p(x,y,z),self.p(x,y,z+h),r,mat,n=n,r2=r2)
    def bar(self,a,b,r,mat,n=6):
        self.ctx.cyl(self.key,self.p(*a),self.p(*b),r,mat,n=n)
    def face(self,ps,mat):
        self.ctx.mesh(self.key,[self.p(*p) for p in ps],[tuple(range(len(ps)))],mat)
    def poly(self,ps,z,h,mat):
        self.ctx.poly(self.key,[self.p(x,y)[:2] for x,y in ps],self.z+z,self.z+z+h,mat)
    def band(self,lo,hi,mat):
        n=len(lo)
        self.ctx.mesh(self.key,[self.p(*p) for p in lo+hi],
                      [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],mat)


def early(c):
    # HD28-1947 shows the old airfield crossing well north of the future runway.
    g=Local(c,'oldfield',0,0)
    grass=[(2764,3830),(2890,3685),(3545,4102),(4460,4106),(4510,4300),
           (4280,4500),(4100,4940),(3720,5188),(3430,5194),(3250,5080),
           (3085,4820),(3135,4400),(3060,4230),(2790,4012)]
    contrast=c.round>=2
    g.poly(grass,-4.8,4.87,'#6a734c' if contrast else '#92905f')
    for i,(a,b,r,w) in enumerate(STRIPS):
        dx,dy=b[0]-a[0],b[1]-a[1]
        l=hypot(dx,dy)
        f=Local(c,'old'+str(i+1),*a,atan2(dy,dx)*180/pi)
        z=.25+i*.09
        edge='#d8cdb9' if contrast else '#baa98c'
        f.box(l/2,0,-1,l,w,z+1,edge)
        for x in (0,l):
            f.disk(x,0,-1,r,z+1.015,edge if contrast else '#bfaf90',n=28)
        f.box(l/2,0,z,l+1,w*.69,.025,'#c6bdad' if contrast else '#b0a48e')
        if contrast:
            for x in range(86,int(l)-77,35):
                f.box(x,0,z+.03,1.5,w*.84,.01,'#938c81')
        if c.year>=1946:
            for side in (-1,1):
                f.box(l/2,side*(w*.44),z,l,1.6,.02,'#f1e4c8')
            for x in (55,l-55):
                f.box(x,0,z+.04,5,w*.68,.025,'cream')
            if c.year>=1950:
                for x in range(95,int(l)-80,67):
                    f.box(x,0,z+.04,21,1.45,.02,'cream')


def plane(f,x,y,l,heading,z=.47,jet=True):
    """A parked airliner with tapered wings, tail plane, fin and paired nacelles."""
    g=Local(f.ctx,'parked',*f.p(x,y)[:2],f.rot*180/pi+heading,f.z+z)
    w=l*.046
    h=w*1.85
    rings=[[(x*l, r*w*cos(i*pi/5), h+r*w*sin(i*pi/5)) for i in range(10)]
           for x,r in ((-.5,.05),(-.35,.75),(-.26,1),(.34,1),(.44,.82),(.49,.4),(.5,.04))]
    for lo,hi in zip(rings,rings[1:]):
        g.band(lo,hi,'#e6e3d6')
    g.face(rings[0][::-1],'#e6e3d6')
    g.face(rings[-1],'#e6e3d6')
    for s in (-1,1):
        tip=-.085*l if jet else -.025*l
        g.poly([(.16*l,0),(tip,l*.43*s),(tip-.06*l,l*.44*s),(-.08*l,0)],h*.84,.6,'#d4d2c8')
        g.poly([(-.31*l,0),(-.43*l,.16*l*s),(-.49*l,.16*l*s),(-.43*l,0)],h,.55,'#bac2bf')
        for d in ((.16,.32) if l>55 else (.20,)):
            g.bar((.13*l-.37*d*l,s*d*l,h*.51),(.02*l-.37*d*l,s*d*l,h*.51),w*.52,'#657474')
    g.face([(-.46*l,0,h),(-.28*l,0,h),(-.415*l,0,h+l*.165),(-.5*l,0,h+.17*l)],'#28585e')
    for dx,dy in ((.32,0),(-.05,.055),(-.05,-.055)):
        g.bar((l*dx,l*dy,-.12),(l*dx,l*dy,h),.31,'dark')


def later(c):
    l=2529 if c.year<1974 else 3390
    open_airport=c.year<CLOSE
    f=Local(c,'strip13' if l==2529 else ('strip31' if open_airport else 'disused'),*THRESHOLD,AXIS)
    # Weathered paved remnants survive closure until redevelopment. The
    # expanded strip occupies the same alignment as the 1958 one.
    f.box(l/2,8,-2.9,l+34,171,3,'#8d9667' if open_airport else '#a19172')
    pavement='#494e4f' if c.round>=2 else '#636462'
    f.box(l/2,0,.10,l,61,.10,pavement if open_airport else '#999183')
    if c.round>=2:
        f.box(l/2,-92,-5,l,8,5.8,'#bdb19c')
    f.box(l/2,87,.11,l-10,24,.057,'#999587' if open_airport else '#aba28d')
    for x in [58,265,665,1130,1750,2180,l-70]+([2630,3015] if l==3390 else []):
        f.box(x,56,.121,26,82,.048,'#9c978b')
        for s in (-1,1):
            f.poly([(x+13*s,75),(x+39*s,75),(x+13*s,51)],.128,.048,'#9c978b')
    for q in (0,l):
        f.disk(q+(-28 if q else 28),61,.1,36,.085,'#999688')
    if open_airport:
        for d in (-29.9,29.9):
            f.box(l/2,d,.2,l,1.3,.035,'white')
        for x in range(80,l-70,54):
            f.box(x,0,.20,28,1.25,.035,'white')
        for side in (0,l):
            sign=1 if not side else -1
            threshold=side+sign*(40 if l==2529 else (500 if not side else 150))
            for y in (-23,-19,-15,-11,-7,-3,3,7,11,15,19,23):
                f.box(threshold,y,.24,28,2.25,.03,'white')
            for y in (-17,17):
                f.box(threshold+sign*230,y,.24,50,7,.028,'white')
        f.box(l/2,87,.19,l-26,.95,.024,'#d9b75c')
    else:
        for x in range(260,l,700):
            for turn in (-45,45): f.box(x,0,.20,58,3,.045,'#c8bf95',turn)
    # The apron is banked against the southwest edge of Prince Edward Road.
    g=Local(c,'northapron',3270,3960,45)
    g.box(2,0,-3.85,566,313,4.14,'#b6ae9d')
    g.box(-312,0,-3.9,240,76,4.2,'#ada38e')
    if c.year>=1976:
        g.box(136,-277,-3.86,302,244,4.18,'#aba796')
    if open_airport:
        if c.year>=1970:
            plane(g,-191,47,68,90)
            plane(g,-109,42,62,90)
            plane(g,70,40,68,90)
            plane(g,161,40,68,90)
            if c.year>=1976:
                for x in (25,108,198):
                    plane(g,x,-314,55,180)
        else:
            for x in range(-180,180,64):
                plane(g,x,18,43 if c.year>=1962 else 29,90,jet=c.year>=1962)
        if c.year>=1981: plane(f,1225,87,70,180)
        if c.year>=1958: plane(f,l*.76,0,68 if c.year>=1970 else 40,0,jet=c.year>=1962)


def aviation_buildings(c):
    if c.visible(1946,1965):
        g=Local(c,'prewar',3150,4280,45)
        g.box(-52,0,-2,88,40,12,'cream')
        g.box(-52,0,10,90,42,2,'#71594d')
        for x in (12,47,82):
            g.box(x,0,-1,33,50,11,'stone')
            g.box(x,-26,0,28,1.1,8,'dark')
            for s in (-1,1):
                g.face([(x,-26,12),(x+s*17,-26,10),(x+s*17,26,10),(x,26,12)],'#6e736d')
    if c.visible(1962,2005):
        f=Local(c,'terminal',3270,4190,45)
        w=242 if c.year<1981 else 320
        f.box(0,0,-3,w,66,18,'#c8bb9d')
        f.box(0,-34,5,w,2,9,'#536865')
        f.box(0,0,15,w+6,73,2,'cream')
        f.box(0,4,17,w*.79,36,3,'stone')
        for x in range(-w//2+4,w//2-1,12):
            f.box(x,-35,1,1.7,2,14,'#e0d5ba')
        f.box(-56,-19,17,13,15,8,'cream')
        f.disk(-56,-19,25,11,3.2,'#42545a',n=8,r2=12)
        f.disk(-56,-19,28.2,12,.8,'cream',n=8)
        if c.year>=1974:
            f.box(0,-104,4,21,140,7,'#ece8d5')
            for i,x in enumerate((-130,-70,65,128)):
                f.box(x,-65,5,6,63,4,'cream')
                f.box(x,-95,4,9,10,6,'#818883')
            if c.year>=1981:
                f.box(0,63,-1,217,52,18,'stone')
                for z in range(4,17,4):f.box(0,63,z,220,54,.8,'#766f62')
    if c.visible(1976,2005):
        f=Local(c,'cargo',3830,3990,-44)
        f.box(0,0,-2,221,89,23,'#a69a8b')
        for x in range(-102,109,16):
            f.box(x,0,21,4,76,1,'#c3baab')
    if c.year>=1991:
        f=Local(c,'cargo2',4015,3765,46)
        f.box(0,0,-2,225,65,34,'#bbae97')
        for z in range(5,31,5):f.box(0,0,z,226,66,2,'#687271')
        if c.year>=2005:
            for x in range(-99,110,18):f.box(x,0,32,14,46,.7,'#576669')

def loop(rx,ry,z,power=.77,n=64,phase=0):
    def f(a):return copysign(abs(a)**power,a)
    return [(rx*f(cos(t)),ry*f(sin(t)),z)
            for t in (2*pi*(i+phase)/n for i in range(n))]


def stadium(c):
    f=Local(c,'stadium',3379,3357,1)
    f.poly([(x,y) for x,y,z in loop(128,151,0)],-3,10,'#cdbda8')
    f.band(loop(88,110,6),loop(99,122,22),'#3b586b')
    # Scaled triangular cladding and the high glass curtain facing the harbour.
    v=[]; idx=[[] for _ in range(6)]
    mats=['#7274ae','#546c9f','#97a8cb','#8d82af','#58839c','#334f63']
    n=80
    for row,(z,half) in enumerate(((8,.84),(16,.9),(25,.945),(34,.98),
                                    (43,1),(49,.997),(54,.975),(58,.934))):
        v.extend(loop(113*half,140*half,z,.73,n,(row%2)*.5))
        if not row:continue
        for q in range(n):
            a=(row-1)*n+q; b=(row-1)*n+(q+1)%n
            d=a+n; e=b+n
            for k,tri in enumerate(((a,b,d),(b,e,d)) if row%2 else ((a,b,e),(a,e,d))):
                x,y,_=v[a]
                j=5 if y<-80 and abs(x)<55 and row<5 else (q//6+row*2+k)%5
                idx[j].append(tri)
    for mat,faces in zip(mats,idx):
        ids=sorted(set(i for face in faces for i in face))
        mapping={v:i for i,v in enumerate(ids)}
        c.mesh(f.key,[f.p(*v[i]) for i in ids],[tuple(mapping[k] for k in tri) for tri in faces],mat)
    # Partly retracted roof, elliptical lip and shadowed seating bowl.
    f.band(loop(105.5,130.7,58,.73),loop(100,124,61,.73),'#91a1c2')
    f.band(loop(100,124,61,.73),loop(48,76,64,.33),'#ccccd0')
    f.band(loop(48,76,64,.33),loop(48,76,55,.33),'#425367')
    f.band(loop(47,73,31,.36),loop(73,101,53,.52),'#344959')
    f.box(0,0,29,151,205,3,'#243b45')
    f.box(0,0,32,73,112,1,'#567853')
    for s in (-1,1):
        f.box(59*s,0,63.4,38,147,1.6,'#dbdbd9')
        for j in range(6):f.box(s*(44+6*j),0,64.8,.8,145,.2,'#9fa6af')
        f.box(0,74*s,63.8,151,2.9,1.2,'#95a2ad')
    # The indoor arena is a wedge widening towards the stadium.
    a=Local(c,'arena',3312,3735)
    plan=[(-45,-123),(88,-89),(-16,165),(-55,131)]
    a.poly(plan,-3,43,'#bbbfc0')
    for h in (7,14,22,31,38):
        a.poly([(x*1.012,y*1.012) for x,y in plan],h,1.7,'#61787b')
    a.poly([(-126,44),(-84,-99),(-58,-125),(-76,95)],-3,25,'cream')
    # Youth track, alternating lanes and the west grandstand with asymmetric canopy.
    t=Local(c,'youth',3111,3604,1)
    for r,h,col in ((47,.35,'#b97359'),(43,.44,'#ddaf97'),(42,.49,'#bd795f'),(37,.52,'#6f8e61')):
        t.box(0,0,-1,r*2,95,1+h,col)
        for s in (-1,1):t.disk(0,47.5*s,-1,r,h+1.01,col,n=40)
    t.box(-63,0,0,31,161,12,'#a1a4a0')
    for k in range(5):t.box(-49-k*4,0,11+k*.96,4,153,1.1,'#497a8e')
    t.box(-81,0,-2,4,164,26,'stone')
    t.box(-65,0,24,47,171,2,'#d9d6c9')
    for dy in (-85,85):
        for dx in (-42,46):
            t.bar((dx,dy,0),(dx,dy,24),.65,'metal')
            t.box(dx,dy,24,7,1,2,'white')


def airside(c):
    f=Local(c,'airside',3456,4319,45.8)
    # Terraces step away from the tallest north-east corner; curved bays and fluting.
    for x,y,w,d,h in ((0,0,141,111,28),(-7,1,122,95,39),(2,1,106,78,54),
                      (-16,-15,64,45,141),(23,15,58,59,213)):
        plan=[(x+u,y+v) for u,v,_ in loop(w/2,d/2,0,.3,28)]
        f.poly(plan,-1,h+1,'#56727f' if h>55 else '#86969a')
        f.poly([(x+(u-x)*1.015,y+(v-y)*1.015) for u,v in plan],h-1,1,'#d2cec1')
        if h<=55:
            f.poly([(x+.95*(u-x),y+.94*(v-y)) for u,v in plan],h,.14,'#768758')
        else:
            for z in range(58,h-1,13):
                f.poly([(x+1.007*(u-x),y+1.007*(v-y)) for u,v in plan],z,.7,'#bdc8ca')
            for u,v in plan:
                f.bar((u,v,55),(u,v,h-.25),.48,'#bcc4bf',n=5)
            f.box(x,y,h-1,w*.8,d*.7,1,'metal')


def pier(c):
    f=Local(c,'cruise',4960,1634,-44)
    # Column-supported roof, full-length glazing, stepped garden and repeated
    # edge fins follow the 850 x 70 m Architectural Services Department envelope.
    f.box(0,-26,-5,850,70,5.7,'#beb8a9')
    f.box(0,0,-2,826,63,8,'#c4c0b9')
    f.box(0,1,6,810,62,16,'#597782')
    for z in (6,13,21):f.box(0,0,z,838,68,1.4,'#e5e4da')
    for x in range(-396,400,18):
        f.box(x,-30,7,1,2,14,'#c0c5c2')
        if x%36==0:
            for s in (-1,1):
                f.bar((x,-31,1),(x+9*s,-35,21),1.05,'#ebe6db')
    for j in range(17):
        x=50*(j-8)
        h=23+4*(.5+.5*cos(pi*x/213))
        f.box(x,0,22.3,50.1,70,h-22.3,'#d4d5cf')
        f.box(x,2,h,49.8,59,.6,'#80985f')
        f.box(x-5,-1,h+.6,39,6,.42,'#d1bd9b')
        f.box(x+16,-4,h+.6,7,48,.42,'#d1bd9b')
        for k in (-15,12):
            c.sphere(f.key,f.p(x-10,k,h+1.65),(9,6,1.35),'#527450',n=8)
    for x in (-298,-196,118,217,306):
        f.box(x,-43,9,7,25,4,'cream')
        f.box(x,-55,6,12,5,8,'#7d969a')
    # One representative large cruise ship at the seaward side of berth.
    liner(c,*f.p(175,-90)[:2],-44)


def portals(c):
    for key,x,y,a,l in (('north',1647,909,99,196),('south',1888,-916,-128,95)):
        z=max(3.45,float(c.z(x,y)))
        f=Local(c,key,x,y,a,z)
        w=34 if key=='north' else 18
        f.poly([(-7,-11),(l,-w),(l,w),(-7,11)],-.52,1.15,'#545656')
        for s in (-1,1):
            f.bar((0,11*s,1),(l,w*s,1),.58,'#c7c2b5')
            f.box(-5,11*s,-1,14,2,8.7,'#b1ab98')
            f.box(45,5.7*s,.64,89,.35,.09,'#ded7bd')
            f.box(.7,5.6*s,.62,.72,9.9,5.6,'#212933')
            f.box(.95,5.6*s,5.3,.97,5,.57,'#ab9760')
        f.box(-6,0,-1,15,1.9,8,'stone')
        f.box(-5,0,6.2,17,25,1.8,'#cbc7bb')
        f.box(-1,0,7.3,1.7,24,.65,'#46645f')
        f.bar((4,0,1),(l,0,1),.63,'#a59e8b')
        if key=='north' and c.year<2024:
            g=Local(c,'canopy',1623,1092,83, max(3.45,float(c.z(1623,1092))))
            g.box(0,0,5.5,12,81,1,'#c4b4a0')
            for i in range(-7,8):
                g.box(0,i*5,0,6,1.4,5.5,'#8d8a79')


def hull(f,l,w,h,mat,waterline):
    """Displacement hull, flared bow, transom and rising sheer."""
    plan=[(-.50,-.27),(-.40,-.47),(-.23,-.50),(.23,-.50),(.34,-.44),(.445,-.265),
          (.5,0),(.445,.265),(.34,.44),(.23,.50),(-.23,.50),(-.40,.47),(-.50,.27)]
    lower=[(x*l*.97,y*w*.85,-.95) for x,y in plan]
    boot=[(x*l*.99,y*w*.96,.13*h) for x,y in plan]
    upper=[(x*l,y*w,h*(1+.27*max(0,(x-.30)*5)+.14*max(0,(-x-.35)*6))) for x,y in plan]
    f.band(lower,boot,waterline)
    f.band(boot,upper,mat)
    f.face(upper,'#ad9b7d')


def liner(c,x,y,a):
    g=Local(c,'liners',x,y,a,c.sea)
    hull(g,307,38,11,'#dcd9c8','#8a4836')
    for i in range(8):
        g.box(-8-i*.5,0,11+i*3,262-i*3,36-.35*i,2.6,'#eae8de')
        g.box(-8-i*.5,0,12.6+i*3,262.5-i*3,36.2-.35*i,.9,'#506776')
    for s in (-1,1):
        for j in range(-5,5):
            g.box(j*19,18.8*s,13,15.5,3.1,3.1,'#cc7640')
    g.box(-12,0,35,184,31,4,'#d2d7cf')
    g.box(97,0,34,23,39,3,'#e4e4df')
    g.box(97,0,36,21,40,2,'#456478')
    g.box(-35,0,38,126,25,2,'#e4dfd2')
    g.box(-52,0,40,19,11,10,'#414f5b')
    g.box(-52,0,42,20,12,4,'#b05546')
    for dx in (-3,44):
        g.ctx.sphere(g.key,g.p(dx,0,43),(4,4,4),'white',n=10)
    g.bar((84,0,36),(84,0,54),.63,'white')


def wooden(c,x,y,a,l,sampan,tint):
    g=Local(c,'sail',x,y,a,c.sea)
    col=('#884e35','#a96342','#9d704f','#c09f78','#ba8258','#baa789')[tint]
    h=l*.071
    hull(g,l,.244*l,h,'#654939','#8d563f')
    g.box(-.26*l,0,h,.32*l,.17*l,.076*l,'#89654b')
    g.box(-.26*l,0,h+.076*l,.36*l,.19*l,.016*l,'#c5976b')
    if sampan:
        g.bar((-.45*l,0,h),(-.67*l,.09*l,.1),.074,'#96724b')
        return
    for mx,mz in ((.015,.77),(.295,.505),(-.355,.424)):
        mast=l*mz; u=mx*l; span=.398*mast
        g.bar((u,0,h),(u,0,mast+h),.104,'#5c4831')
        def batten(level,part):
            v=level/5
            d=span*(1-.28*v)*part
            return (u+.15*span-.86*d-.077*v*mast, .43*d+.07*span*(1-abs(2*part-1)),
                    h+(.09+.81*v)*mast+.33*d*v)
        for j in range(5):
            for k in (0,.5):
                g.face([batten(j,k),batten(j,k+.5),batten(j+1,k+.5),batten(j+1,k)],col)
            g.bar(batten(j,0),batten(j,1),.068,'#6b4d33',n=4)


def freighter(c,x,y,a,l,container,tint):
    g=Local(c,'containers' if container else 'freight',x,y,a,c.sea)
    w=l*.164; h=l*.06
    hull(g,l,w,h,('#404647','#556669','#394755','#4d564e')[tint],'#994c3c')
    b=-l*.31 if container else -l*.072
    for j in range(4 if container else 3):
        g.box(b,0,h+3*j,.139*l,w*.76,3,'#d6cebb')
        g.box(b,0,h+3*j+2,.145*l,w*.79,.8,'#55616a')
    g.box(b-.066*l,0,h+9,5.6,5,6,'#3c4347')
    g.disk(b,0,h+10,.56,9,'#cbbfa7',n=6)
    if container:
        for i in range(7):
            for j in range(4):
                z=3.18*(1+(2*i+j+tint)%3)
                col=('#687879','#9d6147','#76695d','#7b8a82','#465c76','#b38b53')[(i*7+j+3*tint)%6]
                g.box(l*(i*.076-.17),w*(j-1.5)*.21,h,.073*l,w*.19,z,col)
    else:
        for k in (-.31,.09,.26):
            g.box(k*l,0,h,.122*l,w*.63,1.4,'#83796b')
            u=l*(k+.069)
            g.bar((u,0,h),(u,0,h+14),.57,'#ad9065')
            g.bar((u,0,h+3),(u-.138*l,-.26*w,h+12),.4,'#c4aa76')


def fleet(c):
    # Phase-one distribution, not a census. The same anchored spots and seed
    # are used in both landward views. Leave room for both Star Ferry crossings.
    rng=random.Random(911737)
    t=(float(c.frame)-1)/60
    if c.year>=1950:
        for i,(x,y,l,a) in enumerate((
            (-2720,65,141,-8),(-2030,230,118,182),(1390,94,144,-6),
            (2020,420,127,169),(2820,84,122,4),(-1290,785,111,-23),
            (-3590,-107,146,13),(635,-185,108,-5),(-1520,116,146,176),
            (-2700,990,110,21),(1800,-238,115,13),(2800,649,150,8))):
            if c.year>=1972 and i>5:continue
            freighter(c,x+1.8*t*cos(radians(a)),y+1.8*t*sin(radians(a)),a,l,False,i%4)
    if c.year>=1972:
        for i,(x,y,l,a) in enumerate(((-3120,635,162,15),(-2350,820,159,178),
                            (-3870,211,141,184),(2070,-207,127,-6),(2810,628,118,20))):
            if c.year<1981 and i>2: continue
            freighter(c,x+2.2*t*cos(radians(a)),y+2.2*t*sin(radians(a)),a,l,True,i%4)
    if c.year>=1991:return
    if c.round>=2:
        # A small postwar inshore fleet near the former Praya, before reclamation.
        for i,(x,y,a,l,leave) in enumerate((
            (-745,-548,164,23,1961),(-702,-463,-8,14,1954),(-863,-394,4,34,1965),
            (-620,-273,199,25,1977),(-579,-550,19,12,1967),(-770,-312,166,14,1959),
            (-492,-55,151,28,1964),(-237,95,-11,28,1970),(-56,198,226,12,1958),
            (-260,272,8,31,1975),(-381,-640,187,27,1979),(-240,-797,-12,17,1962),
            (137,-724,212,16,1968),(247,-915,8,29,1964),(410,-698,132,14,1956),
            (-872,-547,42,13,1957),(-885,-506,12,12,1955),(-300,-282,29,26,1975))):
            if c.year<leave:
                wooden(c,x+1.07*t*cos(radians(a)),y+1.07*t*sin(radians(a)),a,l,l<18,i%6)
    for i in range(92):
        small=rng.random()<.39
        l=rng.uniform(9,17) if small else rng.uniform(18,35)
        if i%3==0:
            x,y=rng.uniform(-2250,-630),rng.uniform(-137,422)
        elif i%3==1:
            x,y=rng.uniform(510,2120),rng.uniform(-590,46)
        else:
            x,y=rng.uniform(-4110,-1990),rng.uniform(-95,590)
        a=rng.uniform(-31,29)+180*(i%2)
        tint=rng.randrange(6)
        leave=rng.uniform(1953,1989)+(2 if small else 0)
        if c.year>=leave:continue
        # Four seeded candidate anchorages encroach on neighbouring crossing tracks.
        if (round(x),round(y)) in {(-2786,67),(-1620,139),(-664,60),(1864,-399)}:continue
        wooden(c,x+1.07*t*cos(radians(a)),y+1.07*t*sin(radians(a)),a,l,small,tint)


def build(ctx):
    if ctx.shot not in ('peak','lion','tst'):return
    if ctx.shot!='tst':
        if ctx.year<1958:
            early(ctx)
        elif ctx.year<2010:
            later(ctx)
        aviation_buildings(ctx)
        if ctx.year>=2013:pier(ctx)
        if ctx.year>=2023:airside(ctx)
        if ctx.year>=2025:stadium(ctx)
    if ctx.year>=1972:portals(ctx)
    fleet(ctx)
