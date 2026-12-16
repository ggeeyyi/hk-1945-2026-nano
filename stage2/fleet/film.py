"""Time-independent geometry and absolute-frame transforms for Kai Tak and Victoria Harbour."""
import math, random
from math import sin, cos, radians, pi
import numpy as np
from assets.kaitak import model as kt
from geometry import Context, direct
from look import material
from timing import frame_year

BASE=kt.BASE
CLEAR=kt.CLEAR
terrain=kt.terrain
Local=kt.Local
ZERO=(0.,0.,0.)
UNIT=(1.,1.,1.)

def yearframe(y):
    return 1081+(y-1945)*(3600/81)

def ease(x):
    u=min(1.,max(0.,x))
    return u*u*(3-2*u)

def interval(ctx,y0,y1):
    return frame_year(ctx.end+1)>=y0 and frame_year(ctx.begin-1)<y1

def gain(f,start,end,n=56):
    a=1 if start<=1945 else ease((f-yearframe(start))/n)
    b=1 if end>2026 else ease((yearframe(end)-f)/n)
    return a*b

def animate(ctx,ob,fn):
    ctx.key_object(ob,fn)
    ad=ob.animation_data
    if ad and ad.action and ad.action.slots and not ad.action_slot:
        ad.action_slot=ad.action.slots[0]

class Piece(Context):
    """Collect multiple materials into one animated object per rigid body."""
    def __init__(self,owner,y=1945,only=None):
        self.owner=owner
        self.year=y
        self.round=6
        self.sea=0
        self.parts={}
        self.only=only
        self.z=owner.z
    def mesh(self,name,vs,fs,mat):
        if self.only and name not in self.only:return
        if name.startswith('kaitak_old'):
            mat={'#d8cdb9':'#968773','#c6bdad':'#aba194','#6a734c':'#626741'}.get(mat,mat)
        super().mesh(name,vs,fs,mat)
    def body(self,label,pivot=ZERO,edge=.045):
        verts=[]; indices=[]; counts=[]; slots=[]; mats=[]
        for key,(v,fs) in self.parts.items():
            if not fs: continue
            o=len(verts)
            verts.extend(v)
            for face in fs:
                indices.extend(i+o for i in face)
                counts.append(len(face))
            slots.extend([len(mats)]*len(fs))
            mats.append(material(self.owner,key))
        assert counts,label
        ob=direct('Fleet · '+label,np.asarray(verts)-np.asarray(pivot),indices,counts,mats,slots)
        if edge:
            b=ob.modifiers.new('Machined edge','BEVEL')
            b.width=edge;b.segments=2;b.limit_method='ANGLE';b.angle_limit=.65
            b.use_clamp_overlap=True
        self.owner.stats['fleet_faces']=self.owner.stats.get('fleet_faces',0)+len(counts)
        return ob

def place(ctx,part,key,start,end=2040,z=BASE,frames=56,edge=.10):
    ob=part.body(key,(0,0,z),edge)
    def transform(f):
        k=gain(f,start,end,frames)
        # Remain beneath terrain and water even on a runway or pier foundation.
        return (0,0,z-11*(1-ease(k*7))),ZERO,(1.,1.,max(.00005,k))
    animate(ctx,ob,transform)
    return ob

def airfield(c):
    if interval(c,1945,1958):
        p=Piece(c,1945)
        kt.early(p)
        # 1947 HD28 grass plots and service lanes. Preserve the intersection and turning circles.
        rng=random.Random(3476)
        for j,(a,b,r,w) in enumerate(kt.STRIPS):
            dx,dy=b[0]-a[0],b[1]-a[1]; length=math.hypot(dx,dy)
            g=Local(p,'pave',*a,math.degrees(math.atan2(dy,dx)))
            for d in (-1,1):
                for x in range(100,int(length)-85,37):
                    if (j==0 and 790<x<1120) or (j==1 and x>1050):continue
                    g.box(x,d*(w*.5+5),.082,36,5,.044,'#b59e74')
                    g.box(x,d*(w*.5+11),.082,36,2,.037,'#646c52')
                    g.box(x,d*w*.23,.291+j*.09,37,rng.uniform(3,8),.012,
                          rng.choice(('#ac9e89','#b9b1a3','#bdb6a6')))
        # Patches kept on the grass and clear of both runway axes.
        for i in range(430):
            x,y=rng.uniform(3190,4120),rng.uniform(4180,4810)
            if any(abs((x-a[0])*(b[1]-a[1])-(y-a[1])*(b[0]-a[0]))/
                   math.dist(a,b)<w/2+52 for a,b,r,w in kt.STRIPS):continue
            g=Local(p,'grass',x,y,rng.uniform(-10,16))
            g.poly([(-27,-10),(21,-8),(31,6),(-17,9)],.071,rng.uniform(.03,.08),
                   rng.choice(('#767754','#837f59','#897c53','#787448','#606743')))
        surface(p)
        place(c,p,'old crossing',1945,1958,frames=40,edge=.02)
        villages(c)
    if interval(c,1946,1958):
        p=Piece(c,1950)
        for i,(a,b,r,w) in enumerate(kt.STRIPS):
            g=Local(p,'centre',*a,math.degrees(math.atan2(b[1]-a[1],b[0]-a[0])))
            for x in range(95,int(math.dist(a,b))-75,67):g.box(x,0,.32+i*.09,21,1.6,.04,'cream')
        place(c,p,'old markings',1946,1958,frames=30,edge=.012)
    for start,base,stop in ((1958,0,2529),(1974,2529,3390)):
        if not interval(c,start,2010):continue
        l=stop-base;x=(stop+base)*.5
        p=Piece(c)
        g=Local(p,'pavement',*kt.THRESHOLD,kt.AXIS)
        g.box(x,7,-3.6,l,177,3.78,'#818454')
        g.box(x,0,.18,l,61,.1,'#494e4e')
        g.box(x,87,.18,l,24,.07,'#a3a194')
        g.box(x,-92,-5,l,8,5.81,'#b3ad9c')
        for i in range(base+18,stop,58):g.box(i,-92,.812,.65,8,.025,'#706d62')
        for i in (58,265,665,1130,1750,2180,2460,2630,3015,3328):
            if not base<=i<stop:continue
            g.box(i,56,.192,25,82,.073,'#a39d93')
            for s in (-1,1):g.poly([(i+12*s,75),(i+40*s,75),(i+12*s,48)],.21,.06,'#a09d97')
        if start==1958:
            apron=Local(p,'apron',3270,3960,45)
            apron.box(2,0,-3.85,566,313,4.14,'#b6ae9d')
            apron.box(-312,0,-3.9,240,76,4.2,'#ada38e')
            for i in range(-265,271,31):
                apron.box(i,0,.30,.65,303,.04,'#998e81')
        place(c,p,'paving '+str(start),start,2010,frames=41,edge=.037)
        if interval(c,start,kt.CLOSE):
            p=Piece(c)
            g=Local(p,'markings',*kt.THRESHOLD,kt.AXIS)
            for d in (-29.8,29.8):g.box(x,d,.286,l,1.5,.045,'white')
            for i in range(base+45,stop-50,54):g.box(i,0,.29,28,1.45,.04,'white')
            for y in (-23,-19,-15,-11,-7,-3,3,7,11,15,19,23):
                g.box(stop-65,y,.33,28,2.25,.038,'white')
                if not base:g.box(65,y,.33,28,2.25,.038,'white')
            g.box(x,87,.26,l,.95,.033,'#d9b75c')
            place(c,p,'active '+str(start),start,kt.CLOSE,frames=30,edge=.012)
    if interval(c,kt.CLOSE,2010):
        p=Piece(c)
        g=Local(p,'closed',*kt.THRESHOLD,kt.AXIS)
        for i in range(260,3390,700):
            for a in (-45,45):g.box(i,0,.32,56,3,.046,'#c7bc8e',a)
        place(c,p,'decommissioned',kt.CLOSE,2010,frames=25)
    if interval(c,1976,2010):
        p=Piece(c);g=Local(p,'cargo',3270,3960,45)
        g.box(136,-277,-3.86,302,244,4.18,'#aba796')
        place(c,p,'cargo apron',1976,2010)

def surface(p):
    # Approximate edge of the airfield from HD28 and the 1947 Lion Rock view.
    rng=random.Random(8267)
    road=[(2980,3990),(3170,4185),(3195,4380),(3128,4740),(3180,4920),
          (3330,5030),(3560,5105),(3750,5050),(4000,4940),(4180,4770),
          (4295,4570),(4490,4370),(4488,4134),(4170,4108),(3690,4130)]
    for _ in range(3):
        road=[pt for a,b in zip(road,road[1:]) for pt in
              [(a[0]*k+b[0]*(1-k),a[1]*k+b[1]*(1-k)) for k in (.75,.25)]]
    for a,b in zip(road,road[1:]):
        d=math.dist(a,b)
        g=Local(p,'boundary',*a,math.degrees(math.atan2(b[1]-a[1],b[0]-a[0])))
        g.box(d*.5,0,-.6,d+2,21,.75,'#756a53')
        g.box(d*.5,0,.152,d+1,14,.032,'#ccb791')
        if rng.random()<.45:
            g.ctx.sphere(g.key,g.p(d*.4,13,2),(3.5,4,3.8),'#444b32',n=7)
    a=Local(p,'dispersal',3324,4890,-34.36)
    a.box(343,151,.131,663,14,.045,'#b7a17e')
    for j in range(8):
        x=75+j*68
        a.box(x,191,.14,42,72,.04,'#a89b85')
        a.box(x,108,.13,11,91,.04,'#b6ab91')
        if j in (1,3,4,7):
            a.box(x,211,.18,34,28,6.3,'#776d59')
            a.box(x,211,6.48,35,29,.4,'#5b5646')
    for i,(u,v,r,w) in enumerate(kt.STRIPS):
        g=Local(p,'edge',*u,math.degrees(math.atan2(v[1]-u[1],v[0]-u[0])))
        for sign in (-1,1):
            g.box(math.dist(u,v)/2,w*.34*sign,.31+i*.09,math.dist(u,v),2,.012,'#b6a994')
        for x in (64,math.dist(u,v)-64):
            g.box(x,0,.33+i*.09,4,w*.62,.02,'#cfbfa7')
    for x,y,ang in ((3255,4420,11),(3470,4344,21),(3640,4460,18),(3835,4770,-26)):
        g=Local(p,'plots',x,y,ang)
        for j in range(-3,4):
            for k in range(-2,3):
                g.box(27*j,19*k,.135,25,17,.033,rng.choice(('#6b693a','#89804a','#786541','#52603b')))
        g.box(0,53,.14,190,7,.04,'#a49074')
        for j in range(6):
            g.box(j*15-50,68,.166,12,11,rng.uniform(2,5),'#75644b')

def villages(c):
    # Field and village groups correspond to named places Nga Tsin Wai and Tai Hom
    # on HD28. Plots and individual huts are approximate, never repeated modern streets.
    p=Piece(c);rng=random.Random(795712)
    def z(x,y):return max(3.5,float(c.z(x,y)))
    def ground(x,y):
        return BASE if 3100<x<4200 and 4750<y<5090 else z(x,y)
    for cx,cy,ang in ((2905,4750,9),(3048,5070,12),(3558,5322,14),(4090,5220,-29)):
        g=Local(p,'rural',cx,cy,ang,0)
        for row in range(-2,3):
            for col in range(-3,4):
                x=col*39+rng.uniform(-3,3);y=row*29+rng.uniform(-2,2)
                p0=g.p(x,y)
                if row==0 and -2<=col<=2:
                    for j in (-1,1):
                        u,v,_=g.p(x+j*7,y)
                        h=ground(u,v)
                        bb=Local(p,'hamlet',u,v,ang+rng.uniform(-7,7),h)
                        bb.box(0,0,-3,11,9,7.2,'#b4a488')
                        for s in (-1,1):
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
    place(c,p,'1947 field groups',1945,1958,frames=51,edge=.035)

def buildings(c):
    for key,start,end in (('prewar',1946,1965),('terminal',1962,2005),('cargo',1976,2005),('cargo2',1991,2040)):
        if not interval(c,start,end):continue
        p=Piece(c,start,{'kaitak_'+key})
        kt.aviation_buildings(p)
        place(c,p,key,start,end)
    if interval(c,1974,2005):
        p=Piece(c);g=Local(p,'bridges',3270,4190,45)
        g.box(0,-104,4,21,140,7,'#ece8d5')
        for x in (-115,-68,65,112):
            g.box(x,-65,5,6,63,4,'cream')
            g.box(x,-95,4,9,10,6,'#818883')
        place(c,p,'jetways',1974,2005)
    if interval(c,1981,2005):
        p=Piece(c);g=Local(p,'parking',3270,4190,45)
        g.box(0,63,-1,217,52,18,'stone')
        for z in range(4,17,4):g.box(0,63,z,220,54,.8,'#766f62')
        for x in (-140,140):g.box(x,0,0,37,66,17,'#c8bb9d')
        place(c,p,'wings and parking',1981,2005)
    if interval(c,1972,2040):
        p=Piece(c,2026)
        kt.portals(p);place(c,p,'tunnel',1972,z=4.9)
    if interval(c,1972,2024):
        p=Piece(c,1972,{'kaitak_canopy'})
        kt.portals(p);place(c,p,'booths',1972,2024,z=5)
    if interval(c,2013,2040):
        p=Piece(c,2013,{'kaitak_cruise'})
        kt.pier(p)
        g=Local(p,'cruise',4960,1634,-44)
        for x in range(-395,400,7):
            g.box(x,-31,6.5,.48,1.4,14.4,'#c3c1ae')
        place(c,p,'Cruise terminal',2013,edge=.15)
        p=Piece(c)
        kt.liner(p,0,0,0)
        ob=p.body('berth 1',edge=.08)
        x,y,_=g.p(175,-90)
        def dock(f):
            k=gain(f,2013.84,2040,46)
            return (x,y,c.sea+.07*sin(f*.021)-3*(1-k)),(0,0,radians(-44)),(1,1,max(.0001,k))
        animate(c,ob,dock)
    if interval(c,2023,2040):
        p=Piece(c);kt.airside(p)
        g=Local(p,'louvers',3456,4319,45.8)
        for h in range(61,210,4):
            g.box(23,15,h,54.5,59.4,.36,'#7393a5')
        place(c,p,'AIRSIDE',2023,edge=.087)
    if interval(c,2025,2040):
        p=Piece(c);kt.stadium(p)
        g=Local(p,'roof',3379,3357,1)
        for a,b in zip(kt.loop(99,123,61.2,.73),kt.loop(47,75,64.3,.33)):
            g.bar(a,b,.33,'#a8aeb3')
        for i in range(0,48):
            u=2*pi*i/48
            g.bar((90*cos(u),113*sin(u),5),(110*cos(u),137*sin(u),40),.39,'#787a92')
        place(c,p,'Sports Park',2025,frames=43,edge=.09)

def aircraft(c):
    for start,end,l,x,y,h in ((1947,1958,20,3120,4130,25),(1958,1962,29,3155,3890,135),
       (1962,1970,43,3155,3890,135),(1970,kt.CLOSE,67,3155,3890,135),
       (1976,kt.CLOSE,53,3550,3810,176)):
        if not interval(c,start,end):continue
        p=Piece(c);g=Local(p,'parking',x,y,h-90)
        for i in range(2 if start==1947 else 3):
            kt.plane(g,i*(l+12),0,l,90,jet=start>=1962)
        place(c,p,'stands '+str(start),start,end,frames=38,edge=.03)
    for start,end,l,direction in ((1959,1962,30,-1),(1963,1969,44,1),(1971,1977,66,-1),
                                 (1979,1987,69,1),(1988,kt.CLOSE,69,-1)):
        if not interval(c,start,end):continue
        p=Piece(c);g=Local(p,'aircraft',0,0,0,0)
        kt.plane(g,0,0,l,0,0,jet=start>=1962)
        for s in (-1,1):
            g.box(0,s*l*.045,l*.091,.61*l,.22,.36,'#466070')
            if start<1962:
                g.disk(1,s*l*.2,1,.56,1,'metal')
        ob=p.body('airborne '+str(start),edge=.022)
        def flight(f):
            u=max(0,min(1,(f-yearframe(start))/(yearframe(end)-yearframe(start))))
            q=u if direction>0 else 1-u
            # Time-compressed roll and climb viewed over Kowloon Bay.
            x=415+(3760 if start<1977 else 4700)*q**1.46
            rise=max(0.,x-(1610 if start<1977 else 1930))
            a=radians(kt.AXIS)
            k=gain(f,start,end,36)
            return (kt.THRESHOLD[0]+x*cos(a),kt.THRESHOLD[1]+x*sin(a),
                    BASE+.48+.103*rise*ease(rise/540)-380*(1-ease(k*30))),(
                    0,-direction*.125*ease(rise/250),a+(pi if direction<0 else 0)),(max(.0001,k),)*3
        animate(c,ob,flight)

def first_routes():
    rng=random.Random(911737)
    for i in range(92):
        small=rng.random()<.39
        l=rng.uniform(9,17) if small else rng.uniform(18,35)
        if i%3==0:x,y=rng.uniform(-2250,-630),rng.uniform(-137,422)
        elif i%3==1:x,y=rng.uniform(510,2120),rng.uniform(-590,46)
        else:x,y=rng.uniform(-4110,-1990),rng.uniform(-95,590)
        a=rng.uniform(-31,29)+180*(i%2)
        tint=rng.randrange(6)
        end=rng.uniform(1953,1989)+(2 if small else 0)
        if (round(x),round(y)) in {(-2786,67),(-1620,139),(-664,60),(1864,-399)}:continue
        if i==91:end=1991
        yield ('skiff' if small else 'junk',x,y,a,l,1945,end,tint,1.07)
    for i,(x,y,a,l,end) in enumerate((
            (-745,-548,164,23,1961),(-702,-463,-8,14,1954),(-863,-394,4,34,1965),
            (-620,-273,199,25,1977),(-579,-550,19,12,1967),(-770,-312,166,14,1959),
            (-492,-55,151,28,1964),(-237,95,-11,28,1970),(-56,198,226,12,1958),
            (-260,272,8,31,1975),(-381,-640,187,27,1979),(-240,-797,-12,17,1962),
            (137,-724,212,16,1968),(247,-915,8,29,1964),(410,-698,132,14,1956),
            (-872,-547,42,13,1957),(-885,-506,12,12,1955),(-300,-282,29,26,1975))):
        yield ('skiff' if l<18 else 'junk',x,y,a,l,1945,end,i%6,1.07)
    for i,(x,y,l,a) in enumerate((
            (-2720,65,139,-8),(-2030,230,96,182),(1390,94,117,-6),
            (2020,420,73,169),(2820,84,164,4),(-1290,785,92,-23),
            (-3590,-107,141,13),(635,-185,72,-5),(-1520,116,136,176),
            (-2700,990,110,21),(1800,-238,83,13),(2800,649,147,8))):
        yield ('cargo',x,y,a,l,1950+i*.31,1972 if i>5 else 2040,i%4,1.8)
    for i,(x,y,l,a) in enumerate(((-3120,635,184,15),(-2350,820,145,178),
                            (-3870,211,162,184),(2070,-207,114,-6),(2810,628,110,20))):
        yield ('container',x,y,a,l,1972+i*.65 if i<=2 else 1981+i*.55,2040,i%4,2.2)
    for i,(x,y,a,l,speed) in enumerate(((-845,12,2,34,4.6),(2200,-164,185,29,4.1),
                       (-386,71,-3,22,3.2),(1350,-400,180,26,4.2))):
        yield ('launch',x,y,a,l,1976+i*6,2040,i, speed)

def routes():
    for i,q in enumerate(first_routes()):
        typ,x,y,a,l,start,end,tint,v=q
        if typ=='junk':
            if i%6==4 and end<1991:continue
            l*= (.72,.89,1.08,.92,1.15)[i%5]
        yield (typ,x,y,a,l,start,end,tint,v)
    for i,(x,y,l,a) in enumerate(((-921,-211,31,8),(-888,-191,17,11),(-854,-243,24,-12),
            (-927,-265,14,4),(-321,405,26,124),(-288,420,39,115),(-281,458,19,125),
            (350,-323,12,140),(376,-346,29,142),(310,-335,35,127),(385,-372,12,167))):
        yield ('junk' if l>18 else 'skiff',x,y,a,l,1945,1958+.9*i,i%6,.82)
    for q in (('cargo',-805,-130,27,126,1965,1993,1,.42),
              ('lighter',-370,-205,206,81,1969,1994,0,.08),
              ('tug',-457,-247,202,27,1969,1994,1,.08),
              ('cargo',550,-411,18,119,1972,1999,2,.52),
              ('tug',653,-370,33,35,1972,1999,2,.57),
              ('lighter',-25,193,18,77,1962,1997,0,.03)):
        yield q

def wake(g,l,w,speed):
    # Broken twin diverging crests, with a foaming turbulent strip at the stern.
    rng=random.Random(int(l*325))
    for s in (-1,1):
        for k in range(3):
            for j in range(12):
                t=j/12
                width=(1-t)*min(1.9,w*.19)
                if rng.random()<.29*t:continue
                def pt(t,m):
                    return (-l*.29-l*t*(.65+speed*.22),s*(w*.4+l*t*(.21+speed*.04)+
                             w*k*.092+width*m+rng.uniform(-.15,.15)),.14+.024*k)
                g.face([pt(t,0),pt(t,1),pt(t+.072,1),pt(t+.072,0)],
                       rng.choice(('#75948e','#b9c7ba','#8ba6a2','#729591')))
    for i in range(8):
        x=rng.uniform(-1.4,-.51)*l; y=rng.uniform(-.26,.26)*w
        g.face([(x,y,.105),(x+l*.19,y+.8,.11),(x+l*.06,y+1,.11)],'#9aaca8')

def ship(c,i,spec):
    kind,x,y,a,l,start,end,tint,speed=spec
    if not interval(c,start,end):return
    p=Piece(c);g=Local(p,'deck',0,0,0,0)
    w=l*(.244 if kind in ('skiff','junk','launch') else .164)
    if kind in ('skiff','junk'):
        kt.wooden(p,0,0,0,l,kind=='skiff',tint)
        if kind=='junk':
            # Vary rake, rig height and the reefing of the foresail.
            for s in (-1,1):
                g.bar((.01*l,0,.805*l),(-l*.34,s*w*.41,l*.083),.048,'#534b3f',4)
            factor=(.65,.85,1.,1.12,.91)[i%5]
            for col,(pts,faces) in p.parts.items():
                for k,(u,q,z) in enumerate(pts):
                    if z>.18*l:
                        span=1-.71*ease((u/l-.10)/.15) if i%4==1 else 1
                        pts[k]=(u,q+(z-.18*l)*(.14*(i%3-1)),.18*l+(z-.18*l)*factor*span)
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
        for s in (-1,1):
            for j in range(-3,4):
                g.disk(j*3,s*w*.47,1,.68,1.9,'dark',n=8)
    elif kind=='launch':
        kt.hull(g,l,w,l*.083,'#e3d9c9','#81483b')
        g.box(-l*.09,0,.083*l,l*.52,w*.78,2.5,'#556d78')
        g.box(-l*.08,0,.083*l+2.5,l*.56,w*.88,.53,'white')
        for j in range(5):
            g.box((j*.11-.31)*l,0,.083*l,.32,w*.81,2.4,'cream')
    else:
        kt.freighter(p,0,0,0,l,kind=='container',tint)
    if c.shot=='tst':
        for s in (-1,1):
            for j in range(6):
                g.box((j-3)*l*.061,s*w*.39,l*.12,.55,.43,.47,'light')
    if kind!='skiff' and speed>.5:wake(g,l,w,speed)
    ob=p.body(kind+' '+str(i),edge=.025 if l<40 else .073)
    angle=radians(a);dx=cos(angle);dy=sin(angle)
    def track(f):
        t=(f-1)/60
        k=gain(f,start,end,52)
        phase=t*1.33+i*1.27
        return ((x+speed*t*dx,y+speed*t*dy,c.sea+.043*sin(phase)-1.1*(1-k)),
                (.009*sin(phase+.45),.003*cos(phase)*min(1,29/l),angle),
                (1.,1.,max(.0001,k)))
    animate(c,ob,track)

def build(ctx):
    if ctx.shot not in ('peak','lion','tst'):return
    if ctx.shot!='tst':
        airfield(ctx);buildings(ctx);aircraft(ctx)
    for i,spec in enumerate(routes()):ship(ctx,i,spec)
