from itertools import pairwise, product
from math import atan2, cos, degrees, dist, pi, radians, sin
from random import Random
import numpy as np
from assets.kaitak import model as kt
from assets.kaitak.model import BASE, CLOSE, Local
from geometry import Context, direct
from look import material
from timing import frame_year

ZERO=(0,0,0)
SIDES=(-1,1)

def yearframe(y):
    return 1081+(y-1945)*(3600/81)

def ease(x):
    u=min(1,max(0,x))
    return u*u*(3-2*u)

def gain(f,start,end,n):
    a=1 if start<=1945 else ease((f-yearframe(start))/n)
    return a if end>2026 else a*ease((yearframe(end)-f)/n)

class Fleet(Context):
    sea=0

    def __init__(self,c):
        self.scene=c
        self.z=c.z
        self.parts={}
        self.first=frame_year(c.begin-1)
        self.last=frame_year(c.end+1)

    def active(self,start,end=2040):
        return self.first<end and self.last>=start

    def visible(self,start,end):
        # Build overlapping airport extensions as separate animated objects.
        return self.year==start

    def local(self,*args):
        return Local(self,'',*args)

    def strips(self):
        for i,(_,x,y,a,l,r,w) in enumerate(kt.RUNWAYS):
            yield self.local(x,y,a),l,w,i*.09

    def body(self,name,edge,motion,z=0):
        c=self.scene
        verts,indices,counts,slots,mats=[],[],[],[],[]
        for key,(v,faces) in self.parts.items():
            offset=len(verts)
            verts.extend(v)
            counts.extend(map(len,faces))
            indices.extend(offset+i for face in faces for i in face)
            slots.extend([len(mats)]*len(faces))
            mats.append(material(c,key))
        self.parts.clear()
        ob=direct('Fleet · '+name,np.asarray(verts)-(0,0,z),indices,counts,mats,slots)
        b=ob.modifiers.new('Machined edge','BEVEL')
        b.width=edge
        b.segments=2
        b.limit_method='ANGLE'
        b.angle_limit=.65
        b.use_clamp_overlap=True
        c.stats['fleet_faces']=c.stats.get('fleet_faces',0)+len(counts)
        c.key_object(ob,motion)

    def place(self,name,start,end=2040,n=56,edge=.1,z=BASE):
        def grow(f):
            k=gain(f,start,end,n)
            return (0,0,z-11*(1-ease(k*7))),ZERO,(1,1,max(.00005,k))
        self.body(name,edge,grow,z)

def old_field(p):
    kt.early(p)
    paint={'#d8cdb9':'#968773','#c6bdad':'#aba194','#6a734c':'#626741'}
    p.parts={paint.get(k,k):v for k,v in p.parts.items()}
    rng=Random(3476)
    u=rng.uniform
    for g,l,w,dz in p.strips():
        for s in SIDES:
            for i in range(100,int(l)-85,37):
                if (i>1050 if dz else 790<i<1120):continue
                g.box(i,s*(w/2+5),.082,36,5,.044,'#b59e74')
                g.box(i,s*(w/2+11),.082,36,2,.037,'#646c52')
                g.box(i,s*w*.23,.291+dz,37,u(3,8),.012,
                      rng.choice(('#ac9e89','#b9b1a3','#bdb6a6')))
    for _ in range(430):
        x,y=u(3190,4120),u(4180,4810)
        if any(abs((x-a)*(d-b)-(y-b)*(c-a))/dist((a,b),(c,d))<w/2+52
               for (a,b),(c,d),r,w in kt.STRIPS):continue
        g=p.local(x,y,u(-10,16))
        g.poly([(-27,-10),(21,-8),(31,6),(-17,9)],.071,u(.03,.08),
               rng.choice(('#767754','#837f59','#897c53','#787448','#606743')))

    rng=Random(8267)
    road=[(2980,3990),(3170,4185),(3195,4380),(3128,4740),(3180,4920),
          (3330,5030),(3560,5105),(3750,5050),(4000,4940),(4180,4770),
          (4295,4570),(4490,4370),(4488,4134),(4170,4108),(3690,4130)]
    for _ in range(3):
        road=[((3*x+u)/4,(3*y+v)/4) for a,b in pairwise(road)
              for (x,y),(u,v) in ((a,b),(b,a))]
    for a,b in pairwise(road):
        d=dist(a,b)
        g=p.local(*a,degrees(atan2(b[1]-a[1],b[0]-a[0])))
        g.box(d*.5,0,-.6,d+2,21,.75,'#756a53')
        g.box(d*.5,0,.152,d+1,14,.032,'#ccb791')
        if rng.random()<.45:
            p.sphere(g.key,g.p(d*.4,13,2),(3.5,4,3.8),'#444b32',n=7)
    box=p.local(3324,4890,-34.36).box
    box(343,151,.131,663,14,.045,'#b7a17e')
    for j in range(8):
        x=75+j*68
        box(x,191,.14,42,72,.04,'#a89b85')
        box(x,108,.13,11,91,.04,'#b6ab91')
        if j in (1,3,4,7):
            box(x,211,.18,34,28,6.3,'#776d59')
            box(x,211,6.48,35,29,.4,'#5b5646')
    for g,l,w,dz in p.strips():
        for s in SIDES:g.box(l/2,w*.34*s,.31+dz,l,2,.012,'#b6a994')
        for t in (64,l-64):g.box(t,0,.33+dz,4,w*.62,.02,'#cfbfa7')
    for x,y,ang in ((3255,4420,11),(3470,4344,21),(3640,4460,18),(3835,4770,-26)):
        g=p.local(x,y,ang)
        for j,k in product(range(-3,4),range(-2,3)):
            g.box(27*j,19*k,.135,25,17,.033,rng.choice(('#6b693a','#89804a','#786541','#52603b')))
        g.box(0,53,.14,190,7,.04,'#a49074')
        for j in range(6):
            g.box(j*15-50,68,.166,12,11,rng.uniform(2,5),'#75644b')
    p.place('old crossing',1945,1958,40,.02)

def villages(p):
    rng=Random(795712)
    jitter=rng.uniform
    def ground(x,y):
        return BASE if 3100<x<4200 and 4750<y<5090 else max(3.5,p.z(x,y))
    for cx,cy,ang in ((2905,4750,9),(3048,5070,12),(3558,5322,14),(4090,5220,-29)):
        g=p.local(cx,cy,ang,0)
        for row,col in product(range(-2,3),range(-3,4)):
            x,y=col*39+jitter(-3,3),row*29+jitter(-2,2)
            if not row and abs(col)<3:
                for j in SIDES:
                    u,v,_=g.p(x+j*7,y)
                    bb=p.local(u,v,ang+jitter(-7,7),ground(u,v))
                    bb.box(0,0,-3,11,9,7.2,'#b4a488')
                    for s in SIDES:
                        bb.face([(-6,s*5,4),(6,s*5,4),(6,0,5.7),(-6,0,5.7)],'#675648')
                continue
            pts=[g.p(x+u,y+v)[:2] for u,v in ((-17,-13),(18,-12),(17,12),(-16,11))]
            h=[ground(*v) for v in pts]
            if max(h)-min(h)>5:continue
            p.mesh('rural',[(*pt,q+.47) for pt,q in zip(pts,h)],[(0,1,2),(0,2,3)],
                   rng.choice(('#7c8448','#a69e67','#b79d70','#837d54','#536745')))
        for i in (-80,80):
            pts=[g.p(u,i)[:2] for u in range(-138,139,14)]
            p.line('lanes',[(*pt,ground(*pt)-1.3) for pt in pts],2.6,'#af976f')
    p.place('1947 field groups',1945,1958,51,.035)

def airfield(p):
    if p.active(1945,1958):
        old_field(p)
        villages(p)
    if p.active(1946,1958):
        for g,l,w,dz in p.strips():
            for t in range(95,int(l)-75,67):g.box(t,0,.32+dz,21,1.6,.04,'cream')
        p.place('old markings',1946,1958,30,.012)
    g=p.local(*kt.THRESHOLD,kt.AXIS)
    box=g.box
    apron=p.local(3270,3960,45).box
    for start,base,stop in ((1958,0,2529),(1974,2529,3390)):
        if not p.active(start,2010):continue
        l,x=stop-base,(stop+base)/2
        box(x,7,-3.6,l,177,3.78,'#818454')
        box(x,0,.18,l,61,.1,'#494e4e')
        box(x,87,.18,l,24,.07,'#a3a194')
        box(x,-92,-5,l,8,5.81,'#b3ad9c')
        for i in range(base+18,stop,58):box(i,-92,.812,.65,8,.025,'#706d62')
        for i in (58,265,665,1130,1750,2180,2460,2630,3015,3328):
            if not base<=i<stop:continue
            box(i,56,.192,25,82,.073,'#a39d93')
            for s in SIDES:g.poly([(i+12*s,75),(i+40*s,75),(i+12*s,48)],.21,.06,'#a09d97')
        if start==1958:
            apron(2,0,-3.85,566,313,4.14,'#b6ae9d')
            apron(-312,0,-3.9,240,76,4.2,'#ada38e')
            for i in range(-265,271,31):
                apron(i,0,.30,.65,303,.04,'#998e81')
        p.place(f'paving {start}',start,2010,41,.037)
        if p.active(start,CLOSE):
            for d in (-29.8,29.8):box(x,d,.286,l,1.5,.045,'white')
            for i in range(base+45,stop-50,54):box(i,0,.29,28,1.45,.04,'white')
            for y in (*range(-23,0,4),*range(3,24,4)):
                box(stop-65,y,.33,28,2.25,.038,'white')
                if not base:box(65,y,.33,28,2.25,.038,'white')
            box(x,87,.26,l,.95,.033,'#d9b75c')
            p.place(f'active {start}',start,CLOSE,30,.012)
    if p.active(CLOSE,2010):
        for i in range(260,3390,700):
            for a in (-45,45):box(i,0,.32,56,3,.046,'#c7bc8e',a)
        p.place('decommissioned',CLOSE,2010,25)
    if p.active(1976,2010):
        apron(136,-277,-3.86,302,244,4.18,'#aba796')
        p.place('cargo apron',1976,2010)
    buildings(p)
    aircraft(p,g)

def buildings(p):
    for key,start,end in (('prewar',1946,1965),('terminal',1962,2005),('cargo',1976,2005),('cargo2',1991,2040)):
        if not p.active(start,end):continue
        p.year=start
        kt.aviation_buildings(p)
        p.place(key,start,end)
    box=p.local(3270,4190,45).box
    if p.active(1974,2005):
        box(0,-104,4,21,140,7,'#ece8d5')
        for x in (-115,-68,65,112):
            box(x,-65,5,6,63,4,'cream')
            box(x,-95,4,9,10,6,'#818883')
        p.place('jetways',1974,2005)
    if p.active(1981,2005):
        box(0,63,-1,217,52,18,'stone')
        for z in range(4,17,4):box(0,63,z,220,54,.8,'#766f62')
        for x in (-140,140):box(x,0,0,37,66,17,'#c8bb9d')
        p.place('wings and parking',1981,2005)
    if p.active(1972):
        p.year=2026
        kt.portals(p)
        p.place('tunnel',1972,z=4.9)
    if p.active(1972,2024):
        p.year=1972
        kt.portals(p)
        p.place('booths',1972,2024,z=5)
    if p.active(2013):
        kt.pier(p)
        g=Local(p,'cruise')
        for x in range(-395,400,7):
            g.box(x,-31,6.5,.48,1.4,14.4,'#c3c1ae')
        p.place('Cruise terminal',2013,edge=.15)
        kt.liner(p,*ZERO)
        x,y,_=g.p(175,-90)
        def dock(f):
            k=gain(f,2013.84,2040,46)
            return (x,y,p.scene.sea+.07*sin(f*.021)-3*(1-k)),(0,0,g.rot),(1,1,max(.0001,k))
        p.body('berth 1',.08,dock)
    if p.active(2023):
        kt.airside(p)
        box=Local(p,'airside').box
        for h in range(61,210,4):
            box(23,15,h,54.5,59.4,.36,'#7393a5')
        p.place('AIRSIDE',2023,edge=.087)
    if p.active(2025):
        kt.stadium(p)
        g=Local(p,'stadium')
        for a,b in zip(kt.loop(99,123,61.2,.73),kt.loop(47,75,64.3,.33)):
            g.bar(a,b,.33,'#a8aeb3')
        for i in range(48):
            u=pi*i/24
            g.bar((90*cos(u),113*sin(u),5),(110*cos(u),137*sin(u),40),.39,'#787a92')
        p.place('Sports Park',2025,n=43,edge=.09)

def aircraft(p,runway):
    for start,end,l,x,y,h in ((1947,1958,20,3120,4130,25),(1958,1962,29,3155,3890,135),
       (1962,1970,43,3155,3890,135),(1970,CLOSE,67,3155,3890,135),
       (1976,CLOSE,53,3550,3810,176)):
        if not p.active(start,end):continue
        g=p.local(x,y,h-90)
        for i in range(2 if start==1947 else 3):
            kt.plane(g,i*(l+12),0,l,90,jet=start>=1962)
        p.place(f'stands {start}',start,end,38,.03)
    for start,end,l,direction in ((1959,1962,30,-1),(1963,1969,44,1),(1971,1977,66,-1),
                                 (1979,1987,69,1),(1988,CLOSE,69,-1)):
        if not p.active(start,end):continue
        g=p.local(*ZERO,0)
        kt.plane(g,0,0,l,0,0,jet=start>=1962)
        for s in SIDES:
            g.box(0,s*l*.045,l*.091,.61*l,.22,.36,'#466070')
            if start<1962:
                g.disk(1,s*l*.2,1,.56,1,'metal')
        first=yearframe(start)
        span=yearframe(end)-first
        def flight(f):
            u=max(0,min(1,(f-first)/span))
            q=u if direction>0 else 1-u
            x=415+(3760 if start<1977 else 4700)*q**1.46
            rise=max(0.,x-(1610 if start<1977 else 1930))
            k=gain(f,start,end,36)
            z=BASE+.48+.103*rise*ease(rise/540)-380*(1-ease(k*30))
            rot=0,-direction*.125*ease(rise/250),runway.rot+(pi if direction<0 else 0)
            return (*runway.p(x,0)[:2],z),rot,(max(.0001,k),)*3
        p.body(f'airborne {start}',.022,flight)

def wooden_routes():
    rng=Random(911737)
    u=rng.uniform
    areas=((-2250,-630,-137,422),(510,2120,-590,46),(-4110,-1990,-95,590))
    for i in range(92):
        small=rng.random()<.39
        l=u(9,17) if small else u(18,35)
        a,b,c,d=areas[i%3]
        x,y=u(a,b),u(c,d)
        angle=u(-31,29)+180*(i%2)
        tint=rng.randrange(6)
        end=u(1953,1989)+2*small
        if (round(x),round(y)) not in {(-2786,67),(-1620,139),(-664,60),(1864,-399)}:
            yield x,y,angle,l,1991 if i==91 else end,tint
    for i,row in enumerate((
            (-745,-548,164,23,1961),(-702,-463,-8,14,1954),(-863,-394,4,34,1965),
            (-620,-273,199,25,1977),(-579,-550,19,12,1967),(-770,-312,166,14,1959),
            (-492,-55,151,28,1964),(-237,95,-11,28,1970),(-56,198,226,12,1958),
            (-260,272,8,31,1975),(-381,-640,187,27,1979),(-240,-797,-12,17,1962),
            (137,-724,212,16,1968),(247,-915,8,29,1964),(410,-698,132,14,1956),
            (-872,-547,42,13,1957),(-885,-506,12,12,1955),(-300,-282,29,26,1975))):
        yield (*row,i%6)

def routes():
    for i,(x,y,a,l,end,tint) in enumerate(wooden_routes()):
        kind='skiff'
        if l>=18:
            kind='junk'
            if i%6==4 and end<1991:continue
            l*=(.72,.89,1.08,.92,1.15)[i%5]
        yield kind,x,y,a,l,1945,end,tint,1.07
    for i,(x,y,l,a) in enumerate((
            (-2720,65,139,-8),(-2030,230,96,182),(1390,94,117,-6),
            (2020,420,73,169),(2820,84,164,4),(-1290,785,92,-23),
            (-3590,-107,141,13),(635,-185,72,-5),(-1520,116,136,176),
            (-2700,990,110,21),(1800,-238,83,13),(2800,649,147,8))):
        yield 'cargo',x,y,a,l,1950+i*.31,1972 if i>5 else 2040,i%4,1.8
    for i,(x,y,l,a) in enumerate(((-3120,635,184,15),(-2350,820,145,178),
                            (-3870,211,162,184),(2070,-207,114,-6),(2810,628,110,20))):
        yield 'container',x,y,a,l,1972+i*.65 if i<=2 else 1981+i*.55,2040,i%4,2.2
    for i,(*pose,speed) in enumerate(((-845,12,2,34,4.6),(2200,-164,185,29,4.1),
                       (-386,71,-3,22,3.2),(1350,-400,180,26,4.2))):
        yield 'launch',*pose,1976+i*6,2040,i,speed
    for i,(x,y,l,a) in enumerate(((-921,-211,31,8),(-888,-191,17,11),(-854,-243,24,-12),
            (-927,-265,14,4),(-321,405,26,124),(-288,420,39,115),(-281,458,19,125),
            (350,-323,12,140),(376,-346,29,142),(310,-335,35,127),(385,-372,12,167))):
        yield ('junk' if l>18 else 'skiff',x,y,a,l,1945,1958+.9*i,i%6,.82)
    yield from (('cargo',-805,-130,27,126,1965,1993,1,.42),
              ('lighter',-370,-205,206,81,1969,1994,0,.08),
              ('tug',-457,-247,202,27,1969,1994,1,.08),
              ('cargo',550,-411,18,119,1972,1999,2,.52),
              ('tug',653,-370,33,35,1972,1999,2,.57),
              ('lighter',-25,193,18,77,1962,1997,0,.03))

def wake(g,l,w,speed):
    rng=Random(int(l*325))
    for s,k,j in product(SIDES,range(3),range(12)):
        t=j/12
        width=(1-t)*min(1.9,w*.19)
        if rng.random()<.29*t:continue
        def pt(t,m):
            return (-l*.29-l*t*(.65+speed*.22),s*(w*.4+l*t*(.21+speed*.04)+
                     w*k*.092+width*m+rng.uniform(-.15,.15)),.14+.024*k)
        g.face([pt(t,0),pt(t,1),pt(t+.072,1),pt(t+.072,0)],
               rng.choice(('#75948e','#b9c7ba','#8ba6a2','#729591')))
    for i in range(8):
        x,y=rng.uniform(-1.4,-.51)*l,rng.uniform(-.26,.26)*w
        g.face([(x,y,.105),(x+l*.19,y+.8,.11),(x+l*.06,y+1,.11)],'#9aaca8')

def ship(p,i,kind,x,y,a,l,start,end,tint,speed):
    if not p.active(start,end):return
    g=p.local(*ZERO,0)
    wooden=kind in ('skiff','junk')
    w=l*(.244 if wooden or kind=='launch' else .164)
    if wooden:
        kt.wooden(p,*ZERO,l,kind=='skiff',tint)
        if kind=='junk':
            for s in SIDES:
                g.bar((.01*l,0,.805*l),(-l*.34,s*w*.41,l*.083),.048,'#534b3f',4)
            factor=(.65,.85,1.,1.12,.91)[i%5]
            base=.18*l
            lean=.14*(i%3-1)
            for pts,_ in p.parts.values():
                for k,(u,q,z) in enumerate(pts):
                    if z>base:
                        span=1-.71*ease((u/l-.10)/.15) if i%4==1 else 1
                        pts[k]=(u,q+(z-base)*lean,base+(z-base)*factor*span)
    elif kind=='lighter':
        kt.hull(g,l,w,2.6,'#40382e','#704638')
        for j in range(-2,3):
            g.box(j*l*.144,0,2.6,l*.137,w*.86,1.5,'#6b5645')
            p.sphere(g.key,g.p(j*l*.144,0,4.1),(l*.069,w*.39,2.8),'#2d3032',n=9)
        g.box(-.405*l,0,2.6,6,7,3.5,'cream')
        g.bar((-.33*l,0,3),(-.33*l,0,16),.45,'metal')
        g.bar((-.33*l,0,5),(-.15*l,0,13),.35,'#a0814a')
    elif kind=='tug':
        kt.hull(g,l,w,2.7,'#384247','#6e382a')
        g.box(1,0,2.7,l*.36,w*.83,3.4,'cream')
        g.box(2,0,6.1,l*.28,w*.89,1.6,'#4b646c')
        g.box(2,0,7.7,l*.32,w*.91,.5,'white')
        g.disk(-5,0,2.7,1.12,6,'#995134')
        g.bar((2,0,8),(2,0,12),.17,'metal')
        for s,j in product(SIDES,range(-3,4)):
            g.disk(j*3,s*w*.47,1,.68,1.9,'dark',n=8)
    elif kind=='launch':
        h=l*.083
        kt.hull(g,l,w,h,'#e3d9c9','#81483b')
        g.box(-l*.09,0,h,l*.52,w*.78,2.5,'#556d78')
        g.box(-l*.08,0,h+2.5,l*.56,w*.88,.53,'white')
        for j in range(5):
            g.box((j*.11-.31)*l,0,h,.32,w*.81,2.4,'cream')
    else:
        kt.freighter(p,*ZERO,l,kind=='container',tint)
    if p.scene.shot=='tst':
        for s,j in product(SIDES,range(-3,3)):
            g.box(j*l*.061,s*w*.39,l*.12,.55,.43,.47,'light')
    if kind!='skiff' and speed>.5:wake(g,l,w,speed)
    angle=radians(a)
    dx,dy=cos(angle),sin(angle)
    def track(f):
        t=(f-1)/60
        k=gain(f,start,end,52)
        phase=t*1.33+i*1.27
        return ((x+speed*t*dx,y+speed*t*dy,p.scene.sea+.043*sin(phase)-1.1*(1-k)),
                (.009*sin(phase+.45),.003*cos(phase)*min(1,29/l),angle),
                (1.,1.,max(.0001,k)))
    p.body(f'{kind} {i}',.025 if l<40 else .073,track)

def build(ctx):
    if ctx.shot not in ('peak','lion','tst'):return
    p=Fleet(ctx)
    if ctx.shot!='tst':airfield(p)
    for i,spec in enumerate(routes()):ship(p,i,*spec)
