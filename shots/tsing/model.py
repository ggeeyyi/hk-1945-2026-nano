import json
from itertools import pairwise
from math import atan2, ceil, cos, hypot, pi, sin
from pathlib import Path
from random import Random
import numpy as np

DATA=json.loads(Path(__file__).with_name('geometry.json').read_text())

def path(steps):
    # First XY and successive edge vectors in mm. Accumulate before converting to metres.
    return (np.array(steps).reshape(-1,2).cumsum(0)/1000).tolist()

for key in ('shore','viaduct','islet','reclamation'):
    DATA[key]=path(DATA[key])
for key in ('access','hzmb'):
    DATA[key]=list(map(path,DATA[key]))

STONE='#b7b2a6'
CAST='#c8c5bb'
PIER='#968f83'
STEEL='#82898a'
CHORD='#adb5b7'
GAP='#38444b'
WHITE='#d3d4cb'
WIRE='#929999'

def terrain(ctx,x,y,z):
    if ctx.round<3 or not ctx.visible(1997): return z
    east,north=np.array(DATA['shore']).T
    lo,hi=north[0],north[-1]
    mask=(x>-8756)&(x<-8509)&(y>lo)&(y<hi)
    u,v=x[mask],y[mask]
    pad=np.interp(u-np.interp(v,north,east),[-18,-5,4,9,16,23],[-1,-1,-.6,2.8,4.96,5.25])
    w=np.clip((v-lo)/22,0,1)*np.clip((hi-v)/18,0,1)
    w*=np.clip((-8509-u)/50,0,1)
    z[mask]=(1-w)*z[mask]+w*pad
    return z

def rect(a,b,low,high):
    return [(a,low),(b,low),(b,high),(a,high)]

def sweep(ctx,name,rings,mat):
    n=len(rings[0])
    vertices=[p for ring in rings for p in ring]
    end=len(vertices)
    faces=[]
    for i in range(end-n):
        j=i+1 if (i+1)%n else i+1-n
        faces.append((i,j,j+n,i+n))
    faces.extend((tuple(reversed(range(n))),tuple(range(end-n,end))))
    ctx.mesh(name,vertices,faces,mat)

class Alignment:
    def __init__(self,ctx,key):
        self.ctx=ctx
        self.x,self.y,self.c,self.s=DATA[key]
        self.a=atan2(self.s,self.c)

    def __call__(self,u,v,h):
        return self.x+u*self.c-v*self.s,self.y+u*self.s+v*self.c,h

    def box(self,name,u,v,h,l,w,t,mat):
        self.ctx.box(name,self(u,v,h),(l,w,t),mat,self.a)

    def rod(self,name,a,b,r,n=5,mat=STEEL,r2=None):
        self.ctx.cyl(name,self(*a),self(*b),r,mat,n,r2)

    def pier(self,name,u,v,sections,mat,n=5,across=False):
        rings=[]
        for z,l,w,r in sections:
            a,b=l/2,w/2
            r=min(r,a*.998,b*.998)
            ring=[]
            for k,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
                for i in range(n+1):
                    t=(k+i/n)*pi/2
                    x=sx*(a-r)+r*cos(t)
                    y=sy*(b-r)+r*sin(t)
                    # Crossheads run along +v with the section in (-u,height).
                    ring.append(self(u-x,z,v+y) if across else self(u+x,v+y,z))
            rings.append(ring)
        sweep(self.ctx,name,rings,mat)

def profile(u):
    t=u/688.5
    return 75+2*t-4*t*t

def towers(p):
    p.ctx.poly('Ma Wan',DATA['islet'],-1,3.4,'#726f69')
    p.pier('Ma Wan',-695.5,0,[(3,108,135,41),(5.8,99,126,37)],PIER,10)
    p.pier('Tsing Yi',688.5,0,[(-2,85,100,24),(5.1,72,95,21)],PIER,8)
    for u,h in [(-688.5,6.1),(688.5,5)]:
        for v in (-20,20):
            p.pier('TMB | caissons',u,v,[(-1,29,18,8),(h+.5,26,15,7),(h+1,25,14,6)],PIER)
            p.pier('TMB | tapered shaft',u,v,[(h,18.1,6.2,3),(h+2.5,18,6,2.95),
                (70,15.15,6,2.95),(149,11.5,6,2.95),(200.8,9,6,2.95),(202,9.4,6.2,3)],CAST,9)
            p.pier('TMB | saddle plinth',u,v,[(200.5,9.3,6,2.8),(202.5,13.4,7.5,2.6),
                (204,14.6,8.3,2.45),(204.6,14.6,8.3,2.45)],STONE)
            p.pier('TMB | saddle housing',u,v,[(204.5,14.5,8.2,2.45),(206.4,13.6,8,2.4),
                (207.5,10.6,7.5,2.2),(208,7.2,6.7,2.1)],WHITE)
            p.pier('seam',u,v,[(204.4,14.74,8.43,2.5),(204.82,14.75,8.44,2.5)],STEEL)
            p.rod('terminal',(u,v,207),(u,v,214.4),.11,6)
            p.rod('beacon base',(u+3,v,207),(u+3,v,208.5),.39,8,GAP)
            p.rod('beacon',(u+3,v,208.45),(u+3,v,209.2),.28,8,'#ce5940')
        for z,l,t in [(33,9,7),(107.3,8.7,8.8),(151.9,7.7,8.4),(192,6.9,7.7)]:
            sections=[(v,l+q*.7,t+q,1.1) for v,q in
                [(-18.5,4.6),(-16.5,2.4),(-15,.5),(-14,0),(14,0),(15,.5),(16.5,2.4),(18.5,4.6)]]
            p.pier('TMB | tower crosshead',u,z,sections,STONE,3,across=True)
            if z<70: continue
            top=z+t/2+1.1
            for x in (u-.41*l,u+.41*l):
                p.rod('rail',(x,-17,top),(x,17,top),.065)
                for y in range(-16,17,2):
                    p.rod('post',(x,y,top-1.15),(x,y,top),.065)
    for u in (-1120.5,-1044,760.5,832.5,904.5,976.5):
        z=profile(u)-7.25
        p.pier('approach',u,0,[(-2,23,47,5),(7,20,44,4)],PIER)
        for v in (-12,12):
            p.pier('TMB | side span pier',u,v,[(3,8,6,2.8),(z-5,6,5.3,2.5),
                (z-2,7,9,2.5),(z,9,13,2.5)],CAST)
    for u,z in [(-1143.5,39),(988.5,51)]:
        p.pier('TMB | anchorage',u,0,[(-2,86,62,3),(18,86,61,3),(z,61,55,3)],PIER)
        for v in (-18,18):
            p.pier('TMB | cable intake',u,v,[(z-5,47,16,3),(z+4,26,13,3)],STONE)

def deck(p):
    stations=[i*9-1183.5 for i in range(241)]
    for s in (-1,1):
        def prism(name,section,mat):
            q=section[::s]
            sweep(p.ctx,name,[[p(u,s*v,profile(u)+dz) for v,dz in q] for u in stations],mat)
        prism('deck',rect(1.75,13.4,-7.2,-.3),GAP)
        prism('road',rect(1.75,13.4,-.35,0),'#54595b')
        prism('chord',[(1.75,-7.25),(13.5,-7.25),(15.6,-6.25),(13.4,-6.49),(1.75,-6.49)],STEEL)
        prism('taper fairing',[(13.36,-7.2),(20.45,-4.47),(20.5,-4.02),
            (19.9,-3.3),(15.55,-.47),(13.36,-.13)],CHORD)
        prism('stainless lip',[(20.4,-4.5),(20.62,-4.52),(20.61,-3.95),(20.41,-3.94)],STEEL)
        for v in (2,13.15):
            prism('parapet',[(v-.24,0),(v+.24,0),(v+.13,.95),(v-.13,.95)],STONE)
            p.ctx.line('rail',[p(u,s*v,profile(u)+1.26) for u in stations],.096,WHITE,n=5)
        for v in (2.48,12.72):
            prism('shoulder',rect(v-.087,v+.087,.02,.034),WHITE)
        for i,u in enumerate(stations[:-1]):
            z=profile(u)
            if i%4==0:
                a,b=s*13.45,s*20.5
                p.rod('joint',(u,a,z-.04),(u,b,z-4.06),.097)
                p.rod('joint',(u,b,z-4.32),(u,a,z-7.19),.087)
            for v in (5.87,9.28):
                p.box('dash',u,s*v,z+.03,3,.15,.035,WHITE)
            if i%4==1:
                v=s*13.35
                p.rod('column',(u,v,z),(u,v,z+10.4),.126,6,r2=.083)
                p.rod('neck',(u,v,z+10.35),(u,v-s*1.9,z+11.2),.092)
                p.box('luminaire',u,v-s*2.02,z+11.22,.48,1.06,.24,WHITE)
    v=1.9
    for a,b in pairwise(stations):
        for dz in (-.45,-6.9):
            p.rod('tie',(a,v,profile(a)+dz),(b,-v,profile(b)+dz),.18)
        v=-v

def cables(p):
    def z(u):
        if abs(u)<=688.5: return 78.58+(206-78.58)*(u/688.5)**2
        length,drop,sag=(455,167,33) if u<0 else (300,155,3.8)
        t=(abs(u)-688.5)/length
        return 206-drop*t-sag*t*(1-t)
    for v in (-18,18):
        for a,b,n in [(-1143.5,-688.5,60),(-688.5,688.5,255),(688.5,988.5,33)]:
            us=[a+(b-a)*i/n for i in range(n+1)]
            for name,h,r,m,k in [('main cable',0,.55,WIRE,12),('handrail',1.58,.06,STEEL,5)]:
                p.ctx.line(name,[p(u,v,z(u)+h) for u in us],r,m,n=k)
            for u in us[1:-1:2]:
                p.rod('post',(u,v,z(u)+.53),(u,v,z(u)+1.6),.064)
        for u in range(-1026,684,18):
            h,d=z(u),profile(u)
            if abs(abs(u)-688.5)<10 or h<d: continue
            a,b=u-.62,u+.62
            p.rod('cable band',(a,v,z(a)),(b,v,z(b)),.683,9)
            p.rod('hanger',(u,v,h-.4),(u,v,d-2.6),.134,6,'#78858a')
            p.rod('socket',(u,v,d-2.5),(u,v,d-.91),.3,7)

def span(c,name,a,b,w,t,mat):
    dx,dy=b[0]-a[0],b[1]-a[1]
    d=hypot(dx,dy)
    if d<.01: return
    q=rect(-w/2,w/2,-t,0)
    sweep(c,name,[[(x-dy*v/d,y+dx*v/d,z+h) for v,h in q] for x,y,z in (a,b)],mat)

def coast(c):
    shore=DATA['shore']
    for section,mat in [
        ([(-4,-2),(25,-2),(25,5.1),(7.7,5.1),(-3,-.3)],'#88837b'),
        (rect(7.65,9.15,4.92,5.7),'#b3ada2'),(rect(9.13,14.1,5,5.23),'#9a9587')]:
        sweep(c,'quay',[[(x+d,y,z) for d,z in reversed(section)] for x,y in shore],mat)
    rng=Random(1544485943)
    uniform=rng.uniform
    for (x,y),(a,b) in pairwise(shore):
        for _ in range(round(hypot(a-x,b-y)*2.7)):
            t=rng.random()
            d=uniform(0,7.2)
            c.box('riprap',(x+(a-x)*t+d,y+(b-y)*t,1.25+.5*d+uniform(-.15,.18)),
                (uniform(.73,1.48),uniform(.75,1.44),uniform(.68,1.11)),
                rng.choice(('#746f62','#8f887e','#665f59','#8b8379')),rng.random()*pi)
    for road in DATA['access']:
        for a,b in pairwise(road):
            span(c,'hardstand',(*a,5.38),(*b,5.38),6.4,.55,'#b6afa2')
            span(c,'service',(*a,5.41),(*b,5.41),5.55,.28,'#737575')

def ksm(p):
    c=p.ctx
    def grade(u):
        t=u/375
        return 57.8-3.2*t**2-1.4*t
    for u in range(-445,375,20):
        for v,w,t,m in [(0,32,6.9,STEEL),(-16.7,2,2.7,CHORD),(16.7,2,2.7,CHORD)]:
            span(c,'KSM',p(u,v,grade(u)),p(u+20,v,grade(u+20)),w,t,m)
    for u in (-215,215):
        for v in (-21.3,21.3):
            p.pier('shaft',u,v,[(0,10,6,2),(65,8.4,5.4,2),(150,6.5,5.3,2)],CAST)
            for side in (-1,1):
                step=9.05 if u*side<0 else 6.55
                for k in range(22):
                    x=u+side*(14+k*step)
                    p.rod('stay',(u,v,85+2.98*k),(x,v*.83,grade(x)),.14,5,WIRE)
        for h in (41,80,143):
            p.box('tie',u,0,h,6,42,5,STONE)
    for u in (-375,-295,295,375):
        p.box('pier',u,0,grade(u)/2-4,7,17,grade(u)-4,PIER)
    pts=DATA['viaduct']
    start=grade(375)
    rise=profile(-1183.5)-start
    n=len(pts)-1
    for i,(a,b) in enumerate(pairwise(pts)):
        z=start+rise*i/n
        span(c,'viaduct',(*a,z),(*b,z+rise/n),34,7.5,STEEL)
        if i%2:
            c.box('support',(*a,z/2-5),(6,18,z-3),PIER,atan2(b[1]-a[1],b[0]-a[0]))

def buildings(c,group):
    for i,(year,b,t,*steps) in enumerate(DATA[group]):
        if c.visible(year):
            yield i,b,t,path(steps)

def skyline(c):
    for i,b,t,xy in buildings(c,'houses'):
        x,y=[sum(axis)/len(xy) for axis in zip(*xy)]
        low=min(c.z(x,y)-1,b-2)
        if t-b<36:
            c.poly('house',xy,low,t,'#9a9890')
            continue
        def scale(s):
            return [(x+s*(a-x),y+s*(d-y)) for a,d in xy]
        mat=('#bbc1bf','#c1beb5','#9daeb0','#b8b8a9')[i%4]
        c.poly('tower',xy,low,t-1.4,mat)
        c.poly('roof',scale(.63),t-1.4,t,'#798484')
        strip=scale(1.012)
        for j in range(1,int((t-b-3)/3.2)):
            z=b+j*3.2
            c.poly('floor',strip,z,z+1.52,'#647b82')

def airport(c):
    if c.visible(2022):
        c.poly('reclamation',DATA['reclamation'],.2,6.6,'#aca597')
    for year,(a,b) in DATA['strip']:
        if c.visible(year):
            span(c,'runway',(*a,8.1),(*b,8.1),60,1.5,'#757e80')
    for _,b,t,xy in buildings(c,'terminals'):
        c.poly('hall',xy,min(b,4),t-4,'#647e89')
        c.poly('roof',xy,t-4,t,WHITE)
    if not c.visible(2018): return
    def z(x):
        return 16+11*max(0,1-abs(x+29000)/2200)
    for road in DATA['hzmb']:
        for a,b in pairwise(road):
            span(c,'viaduct',(*a,z(a[0])),(*b,z(b[0])),15,4.7,CHORD)
            n=ceil(hypot(b[1]-a[1],b[0]-a[0])/90)
            for j in range(n):
                x,y=[p+(q-p)*j/n for p,q in zip(a,b)]
                c.cyl('pier',(x,y,-.5),(x,y,z(x)-3),2.3,PIER,n=6)

def build(ctx):
    if ctx.visible(1997):
        p=Alignment(ctx,'tmb')
        towers(p)
        deck(p)
        cables(p)
        ksm(Alignment(ctx,'ksm'))
        if ctx.round>=3: coast(ctx)
    skyline(ctx)
    airport(ctx)
