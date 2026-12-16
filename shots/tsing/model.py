"""Lantau Link looking southwest from Tsing Yi. All coordinates in local mPD.

No scene-global state, photograph textures, or compositing. Stage-one massing.
"""
from math import sin,cos,atan2,tan,radians,pi,hypot,ceil
from pathlib import Path
import json
import numpy as np

DATA=json.loads(Path(__file__).with_name('geometry.json').read_text())
STONE='#b7b2a6'
CAST='#c8c5bb'
PIER='#968f83'
STEEL='#82898a'
CHORD='#adb5b7'
GAP='#38444b'
SHOULDER='#82898c'
WHITE='#d3d4cb'
WIRE='#929999'

def camera(ctx):
    heading=radians(218.)
    eye=(-8606.,7245.,142.+28.*ctx.u)
    target=(eye[0]+1000*sin(heading),eye[1]+1000*cos(heading),eye[2]-1000*tan(radians(6.8)))
    return eye,target,22.5

def terrain(ctx,x,y,z):
    """Trim the coarse DEM only under the Tsing Yi service apron and shore."""
    if ctx.round<3 or not ctx.visible(1997):return z
    a=np.array(DATA['shore'])
    mask=(x>-8756)&(x<-8509)&(y>a[0,1])&(y<a[-1,1])
    b=x[mask]
    s=y[mask]
    d=b-np.interp(s,a[:,1],a[:,0])
    # Datum near the pylon is +5 mPD. Breakwater toe follows the survey line.
    pad=np.interp(d,[-18,-5,4,9,16,23],[-1,-1,-.6,2.8,4.96,5.25])
    mix=np.clip((s-a[0,1])/22.,0,1)*np.clip((a[-1,1]-s)/18.,0,1)
    mix*=np.clip((-8509-b)/50.,0,1)
    z[mask]=(1.-mix)*z[mask]+mix*pad
    return z

def sweep(ctx,name,rings,mat,cap=True):
    """Loft counter-clockwise rings in increasing local axial order."""
    n=len(rings[0])
    verts=[a for ring in rings for a in ring]
    faces=[]
    for i in range(0,len(verts)-n,n):
        for j in range(n):
            a,b=i+j,i+(j+1)%n
            faces.append((a,b,b+n,a+n))
    if cap:
        faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
    ctx.mesh(name,verts,faces,mat)

def rounded(a,b,r,n=4):
    """Half-length, half-breadth and corner radius of a pier or box."""
    a,b=a*.5,b*.5
    r=min(r,a*.998,b*.998)
    return [(x*(a-r)+r*cos((k+i/n)*pi/2),y*(b-r)+r*sin((k+i/n)*pi/2))
            for k,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))) for i in range(n+1)]

class Alignment:
    def __init__(self,ctx,key):
        self.ctx=ctx
        self.x,self.y=DATA[key]['center']
        self.c,self.s=DATA[key]['ax']
        self.a=atan2(self.s,self.c)
    def __call__(self,u,v,h):
        return self.x+u*self.c-v*self.s,self.y+u*self.s+v*self.c,h
    def box(self,name,u,v,h,l,w,t,mat):
        self.ctx.box(name,self(u,v,h),(l,w,t),mat,self.a)
    def pier(self,name,u,v,sections,mat,n=5):
        rings=[[self(u+dx,v+dy,z) for dx,dy in rounded(l,w,r,n)] for z,l,w,r in sections]
        sweep(self.ctx,name,rings,mat)
    def transverse(self,name,u,z,sections,mat):
        # Looking along +v, the right-handed section is (-u,z).
        sweep(self.ctx,name,[[self(u-x,v,z+h) for x,h in rounded(l,t,r,3)]
                             for v,l,t,r in sections],mat)

def profile(u):
    """DTM-derived upper carriageway, 75 mid, 69 west and 73 east."""
    t=u/688.5
    return 75.+2.*t-4.*t*t

def tmb_towers(P):
    c=P.ctx
    # The offshore foundation is absent after removing the false DEM deck.
    xy=DATA['islet']
    c.poly('Ma Wan | rock armour',xy,-1.,3.4,'#726f69')
    west=-688.5
    P.pier('Ma Wan | revetment',west-7,0,[(3,108,135,41),(5.8,99,126,37)],PIER,10)
    P.pier('Tsing Yi | revetment',688.5,0,[(-2,85,100,24),(5.1,72,95,21)],PIER,8)
    for u in (-688.5,688.5):
        base=6.1 if u<0 else 5.
        for side in (-1,1):
            v=20*side
            P.pier('TMB | caissons',u,v,[(-1,29,18,8),(base+.5,26,15,7),
                                          (base+1,25,14,6)],PIER)
            P.pier('TMB | tapered shaft',u,v,[
                (base,18.1,6.2,3.0),(base+2.5,18,6,2.95),
                (70,15.15,6,2.95),(149,11.5,6,2.95),(200.8,9,6,2.95),
                (202,9.4,6.2,3.)],CAST,9)
            # Saddles flare out on both sides above the taper.
            P.pier('TMB | saddle plinth',u,v,[(200.5,9.3,6,2.8),(202.5,13.4,7.5,2.6),
                      (204,14.6,8.3,2.45),(204.6,14.6,8.3,2.45)],STONE)
            P.pier('TMB | saddle housing',u,v,[(204.5,14.5,8.2,2.45),(206.4,13.6,8,2.4),
                      (207.5,10.6,7.5,2.2),(208,7.2,6.7,2.1)],WHITE)
            P.pier('TMB | saddle seam',u,v,[(204.4,14.74,8.43,2.5),(204.82,14.75,8.44,2.5)],STEEL)
            c.cyl('TMB | air terminal',P(u,v,207),P(u,v,214.4),.11,STEEL,n=6)
            c.cyl('TMB | beacon base',P(u+3,v,207),P(u+3,v,208.5),.39,GAP,n=8)
            c.cyl('TMB | beacon',P(u+3,v,208.45),P(u+3,v,209.2),.28,'#ce5940',n=8)
        for z,l,t in [(33,9,7),(107.3,8.7,8.8),(151.9,7.7,8.4),(192,6.9,7.7)]:
            # Short cast haunches at the ends of the three upper crossbeams.
            sections=[(v,l+q*.7,t+q,1.1) for v,q in
                      [(-18.5,4.6),(-16.5,2.4),(-15,.5),(-14,0),(14,0),(15,.5),(16.5,2.4),(18.5,4.6)]]
            P.transverse('TMB | tower crosshead',u,z,sections,STONE)
            if z>70:
                for dx in (-.41*l,.41*l):
                    h=z+.5*t+1.10
                    c.cyl('TMB | maintenance rail',P(u+dx,-17,h),P(u+dx,17,h),.065,STEEL,n=5)
                    for y in range(-16,17,2):
                        c.cyl('TMB | stanchion',P(u+dx,y,h-1.15),P(u+dx,y,h),.065,STEEL,n=5)

def approaches(P):
    for u in [-1120.5,-1044,760.5,832.5,904.5,976.5]:
        z=profile(u)-7.25
        P.pier('TMB | approach base',u,0,[(-2,23,47,5),(7,20,44,4)],PIER)
        for v in (-12,12):
            P.pier('TMB | side span pier',u,v,[(3,8,6,2.8),(z-5,6,5.3,2.5),
                  (z-2,7,9,2.5),(z,9,13,2.5)],CAST)
    for side,u,z in [(-1,-1143.5,39.),(1,988.5,51.)]:
        # Each block sits below the highway grade. Saddle slots face the span.
        P.pier('TMB | anchorage',u,0,[(-2,86,62,3),(18,86,61,3),(z,61,55,3)],PIER)
        for v in (-18,18):
            P.pier('TMB | cable intake',u,v,[(z-5,47,16,3),(z+4,26,13,3)],STONE)

def tmb_deck(P):
    c=P.ctx
    start,end=-1183.5,976.5
    stations=[start+9*i for i in range(241)]
    # A 3.5 m vent interrupts the two upper carriageways.
    for sign in (-1,1):
        def prism(name,q,mat):
            if sign<0:q=list(reversed(q))
            sweep(c,name,[[P(u,sign*v,profile(u)+dz) for v,dz in q] for u in stations],mat)
        prism('TMB | deck box',[(1.75,-7.2),(13.4,-7.2),(13.4,-.30),(1.75,-.30)],GAP)
        prism('TMB | upper carriageway',[(1.75,-.35),(13.4,-.35),(13.4,0),(1.75,0)],'#54595b')
        prism('TMB | lower chord',[(1.75,-7.25),(13.5,-7.25),(15.6,-6.25),(13.4,-6.49),(1.75,-6.49)],STEEL)
        prism('TMB | taper fairing',[(13.36,-7.2),(20.45,-4.47),(20.50,-4.02),
                  (19.9,-3.3),(15.55,-.47),(13.36,-.13)],CHORD)
        prism('TMB | stainless lip',[(20.40,-4.5),(20.62,-4.52),(20.61,-3.95),(20.41,-3.94)],STEEL)
        for v in (2.,13.15):
            prism('TMB | parapet',[(v-.24,0),(v+.24,0),(v+.13,.95),(v-.13,.95)],STONE)
            c.line('TMB | rail',[P(u,v*sign,profile(u)+1.26) for u in stations],.096,WHITE,n=5)
        for v in (2.48,12.72):
            prism('TMB | shoulder line',[(v-.087,.02),(v+.087,.02),(v+.087,.034),(v-.087,.034)],WHITE)
        for i,u in enumerate(stations[:-1]):
            z=profile(u)
            if i%4==0:
                c.cyl('TMB | panel joint',P(u,sign*13.45,z-.04),P(u,sign*20.5,z-4.06),.097,STEEL,n=5)
                c.cyl('TMB | panel joint',P(u,sign*20.5,z-4.32),P(u,sign*13.45,z-7.19),.087,STEEL,n=5)
            for v in (5.87,9.28):
                P.box('TMB | lane dash',u,sign*v,z+.03,3.0,.15,.035,WHITE)
            if i%4==1:
                v=sign*13.35
                c.cyl('TMB | lighting column',P(u,v,z),P(u,v,z+10.4),.126,STEEL,n=6,r2=.083)
                c.cyl('TMB | swan neck',P(u,v,z+10.35),P(u,v-sign*1.9,z+11.2),.092,STEEL,n=5)
                P.box('TMB | luminaire',u,v-sign*2.02,z+11.22,.48,1.06,.24,WHITE)
    # Upper and lower central apertures braced at alternating stations.
    for i,u in enumerate(stations[:-1]):
        v=(-1 if i%2 else 1)*1.9
        for dz in (-.45,-6.9):
            c.cyl('TMB | vent tie',P(u,v,profile(u)+dz),P(u+9,-v,profile(u+9)+dz),.18,STEEL,n=5)

def cable(P):
    c=P.ctx
    def z(u):
        if u<-688.5:
            t=(-u-688.5)/455.
            return 206.-167.*t-33.*t*(1-t)
        if u>688.5:
            t=(u-688.5)/300.
            return 206.-155.*t-3.8*t*(1-t)
        return 78.58+(206.-78.58)*(u/688.5)**2
    for v in (-18.,18.):
        for a,b,n in [(-1143.5,-688.5,60),(-688.5,688.5,255),(688.5,988.5,33)]:
            us=[a+(b-a)*i/n for i in range(n+1)]
            c.line('TMB | main cable',[P(u,v,z(u)) for u in us],.55,WIRE,n=12)
            c.line('TMB | cable handrail',[P(u,v,z(u)+1.58) for u in us],.060,STEEL,n=5)
            for u in us[1:-1:2]:
                c.cyl('TMB | tie post',P(u,v,z(u)+.53),P(u,v,z(u)+1.60),.064,STEEL,n=5)
        # No hangers on the eastern side span (four 72 m girder bays).
        for i in range(-57,38):
            u=i*18.
            if abs(abs(u)-688.5)<10: continue
            h=z(u)
            if h<profile(u): continue
            c.cyl('TMB | cable band',P(u-.62,v,z(u-.62)),P(u+.62,v,z(u+.62)),.683,STEEL,n=9)
            # A single line represents each four-rope group at this distance.
            c.cyl('TMB | hanger',P(u,v,h-.4),P(u,v,profile(u)-2.6),.134,'#78858a',n=6)
            c.cyl('TMB | socket',P(u,v,profile(u)-2.5),P(u,v,profile(u)-.91),.30,STEEL,n=7)

def span(c,name,a,b,w,t,mat):
    x,y,z=a
    x2,y2,z2=b
    dx,dy=x2-x,y2-y
    d=hypot(dx,dy)
    if d<.01:return
    q=[(-w/2,-t),(w/2,-t),(w/2,0),(-w/2,0)]
    sweep(c,name,[[(i-dy*v/d,j+dx*v/d,k+h) for v,h in q] for i,j,k in (a,b)],mat)

def coast(c):
    """Splayed rock armour, continuous coping, and the mapped access tracks."""
    import random
    rnd=random.Random(1544485943)
    sh=DATA['shore']
    def ribbon(nodes,mat):
        # Sections go towards +x as the shore proceeds northwards.
        sweep(c,'Tsing Yi | quay',[[(x+d,y,z) for d,z in reversed(nodes)]
             for x,y in sh],mat)
    ribbon([(-4,-2),(25,-2),(25,5.1),(7.7,5.1),(-3,-.3)],'#88837b')
    ribbon([(7.65,4.92),(9.15,4.92),(9.15,5.7),(7.65,5.7)],'#b3ada2')
    ribbon([(9.13,5.),(14.1,5.),(14.1,5.23),(9.13,5.23)],'#9a9587')
    for a,b in zip(sh,sh[1:]):
        x,y=a
        d=hypot(b[0]-x,b[1]-y)
        for k in range(round(d*2.7)):
            t=rnd.random()
            off=rnd.uniform(0,7.2)
            cx=x+(b[0]-x)*t+off
            cy=y+(b[1]-y)*t
            h=1.25+.50*off+rnd.uniform(-.15,.18)
            c.box('Tsing Yi | riprap',(cx,cy,h),
                  (rnd.uniform(.73,1.48),rnd.uniform(.75,1.44),rnd.uniform(.68,1.11)),
                  rnd.choice(('#746f62','#8f887e','#665f59','#8b8379')),rnd.random()*pi)
    for p in DATA['access']:
        for a,b in zip(p,p[1:]):
            span(c,'Tsing Yi | hardstand',(*a,5.38),(*b,5.38),6.4,.55,'#b6afa2')
            span(c,'Tsing Yi | service',(*a,5.41),(*b,5.41),5.55,.28,'#737575')

def ksm(P):
    c=P.ctx
    def grade(u):
        return 57.8-3.2*(u/375.)**2-1.4*(u/375.)
    def p(u,d=0):
        return P(u,d,grade(u))
    for i in range(41):
        u=-445+20*i
        span(c,'KSM | deck',p(u),p(u+20),32,6.9,STEEL)
        for v in (-16.7,16.7):
            span(c,'KSM | edge',p(u,v),p(u+20,v),2,2.7,CHORD)
    for u in (-215,215):
        for v in (-21.3,21.3):
            P.pier('KSM | shaft',u,v,[(0,10,6,2),(65,8.4,5.4,2),(150,6.5,5.3,2)],CAST)
            for side in (-1,1):
                for k in range(22):
                    s=u+side*(14+k*(9.05 if u*side<0 else 6.55))
                    c.cyl('KSM | stays',P(u,v,85+2.98*k),p(s,v*.83),.14,WIRE,n=5)
        for h in (41,80,143):
            P.box('KSM | tie',u,0,h,6,42,5,STONE)
    for u in (-375,-295,295,375):
        P.box('KSM | pier',u,0,grade(u)/2-4,7,17,grade(u)-4,PIER)
    pts=DATA['viaduct']
    for i,(a,b) in enumerate(zip(pts,pts[1:])):
        h0,h1=grade(375),profile(-1183.5)
        z=h0+(h1-h0)*i/(len(pts)-1)
        span(c,'Ma Wan | viaduct',(*a,z),(*b,z+(h1-h0)/(len(pts)-1)),34,7.5,STEEL)
        if i%2:
            c.box('Ma Wan | viaduct support',(*a,z/2-5),(6,18,z-3),PIER,atan2(b[1]-a[1],b[0]-a[0]))

def skyline(c):
    for i,(yr,b,t,xy,key) in enumerate(DATA['houses']):
        if not c.visible(yr): continue
        cx,cy=[sum(x)/len(x) for x in zip(*xy)]
        h=t-b
        low=min(float(c.z(cx,cy))-1,b-2)
        if h<36:
            c.poly(key,xy,low,t,'#9a9890')
            continue
        mat=('#bbc1bf','#c1beb5','#9daeb0','#b8b8a9')[i%4]
        c.poly(key,xy,low,t-1.4,mat)
        lxy=[(cx+.63*(x-cx),cy+.63*(y-cy)) for x,y in xy]
        c.poly(key+' | roof',lxy,t-1.4,t,'#798484')
        strip=[(cx+1.012*(x-cx),cy+1.012*(y-cy)) for x,y in xy]
        for j in range(1,int((h-3)/3.2)):
            z=b+j*3.2
            c.poly(key+' | floor',strip,z,z+1.52,'#647b82')

def airport(c):
    if c.visible(2022):
        c.poly('HKIA | north reclaimed land',DATA['reclamation'],.2,6.6,'#aca597')
    for yr,(a,b) in DATA['strip']:
        if not c.visible(yr): continue
        span(c,'HKIA | runway',(*a,8.1),(*b,8.1),60,1.5,'#757e80')
    for yr,b,t,xy in DATA['terminals']:
        if not c.visible(yr):continue
        c.poly('HKIA | hall',xy,min(b,4.),t-4.,'#647e89')
        c.poly('HKIA | roof',xy,t-4.,t,WHITE)
    if not c.visible(2018):return
    for pts in DATA['hzmb']:
        for a,b in zip(pts,pts[1:]):
            def z(x):
                return 16.+11.*max(0.,1.-abs(x+29000.)/2200.)
            span(c,'HKLR | viaduct',(*a,z(a[0])),(*b,z(b[0])),15.,4.7,CHORD)
            n=ceil(hypot(b[1]-a[1],b[0]-a[0])/90)
            for j in range(n):
                x,y=[p+(q-p)*j/n for p,q in zip(a,b)]
                c.cyl('HKLR | piers',(x,y,-.5),(x,y,z(x)-3.),2.3,PIER,n=6)

def build(ctx):
    if ctx.visible(1997):
        P=Alignment(ctx,'tmb')
        tmb_towers(P)
        approaches(P)
        tmb_deck(P)
        cable(P)
        ksm(Alignment(ctx,'ksm'))
        if ctx.round>=3: coast(ctx)
    skyline(ctx)
    airport(ctx)
