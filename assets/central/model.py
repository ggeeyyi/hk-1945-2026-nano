"""Central & waterfront massing. Pure, frame-addressable builder used by the common Cycles scene."""
import json
import math
from math import cos, sin, radians, tau, pi, sqrt
from pathlib import Path
import csv

HERE=Path(__file__).resolve().parent
ITEMS=json.loads((HERE/'geometry.json').read_text(encoding='utf-8'))
COLD='#9aafb6'
JADE='#406875'
AZURE='#436778'
BRONZE='#645953'
STONE='#bcaa8c'
WARM='#ecd9b9'
GUN='#384954'
SILVER='#c3d1d3'
ZINC='#697879'
TILE='#805349'
INDIGO='#36586d'
PINK='#b08e80'

def clearance(ctx):
    with (HERE/'clear.csv').open(encoding='utf-8') as f:
        return [(*ctx.xy(float(r['lon']),float(r['lat'])),float(r['width']),float(r['depth']),radians(float(r['deg']))) for r in csv.DictReader(f) if ctx.visible(r['start'],r['end'] or None)]

def xyrect(w,d,cut=0,x=0,y=0):
    a,b=w*.5,d*.5
    p=[(-a,-b),(a,-b),(a,b),(-a,b)] if not cut else [
        (-a+cut,-b),(a-cut,-b),(a,-b+cut),(a,b-cut),(a-cut,b),(-a+cut,b),(-a,b-cut),(-a,-b+cut)]
    return [(x+u,y+v) for u,v in p]

def oval(a,b,n=20,degree=2):
    def powr(v):return math.copysign(abs(v)**(2/degree),v)
    return [(a*powr(cos(tau*i/n)),b*powr(sin(tau*i/n))) for i in range(n)]

def rescale(p,k,dx=0,dy=0):
    return [(u*k+dx,v*k+dy) for u,v in p]

def edges(p):
    return zip(p,p[1:]+p[:1])

class Site:
    """Per-building basis centered on its surveyed minimum rotated rectangle."""
    def __init__(self,ctx,item,index):
        self.ctx=ctx
        self.name=item['id']
        self.kind=item['kind']
        self.h=item['height']
        self.idx=index
        self.night=ctx.night
        r=item['parts'][index]
        self.r=r
        self.w,self.d=r['w'],r['d']
        self.x,self.y=ctx.xy(r['lon'],r['lat'])
        self.z=r['base']
        self.a=radians(r['ang'])
        self.c,self.s=cos(self.a),sin(self.a)
        self.p=r['poly'] or xyrect(self.w,self.d,.65)
        self.low=min(-1.6,min(ctx.z(*self.xyz(x,y,0)[:2])-self.z-1.2 for x,y in self.p))

    def xyz(self,x,y,z):
        return (self.x+x*self.c-y*self.s,self.y+x*self.s+y*self.c,self.z+z)
    def box(self,x,y,z0,w,d,z1,m,rot=0):
        self.ctx.box(self.name,self.xyz(x,y,(z0+z1)*.5),(w,d,z1-z0),m,self.a+rot)
    def bar(self,a,b,r,m,n=8,r2=None):
        self.ctx.cyl(self.name,self.xyz(*a),self.xyz(*b),r,m,n=n,r2=r2)
    def poly(self,p,z0,z1,m):
        self.ctx.poly(self.name,[self.xyz(x,y,0)[:2] for x,y in p],self.z+z0,self.z+z1,m)
    def mesh(self,v,f,m):
        self.ctx.mesh(self.name,[self.xyz(*p) for p in v],f,m)
    def skin(self,layers,m,cap=True):
        """CCW rings, lower to upper. Quads except on twisted faces."""
        n=len(layers[0])
        assert n>=3 and all(len(p)==n for p in layers)
        v=[pt for p in layers for pt in p]
        f=[tuple(range(n-1,-1,-1)),tuple(range(len(v)-n,len(v)))] if cap else []
        for j in range(len(layers)-1):
            for i in range(n):
                a=j*n+i;b=j*n+(i+1)%n
                f.append((a,b,b+n,a+n))
        self.mesh(v,f,m)
    def loft(self,p,levels,m):
        self.skin([[(x*k,y*k,z) for x,y in p] for z,k in levels],m)
    def ell(self,x,y,z,rx,ry,rz,m,n=16):
        self.ctx.sphere(self.name,self.xyz(x,y,z),(rx,ry,rz),m,n=n)
    def cap(self,p,z,depth=.8,m=COLD,k=1.01):
        self.poly(rescale(p,k),z-depth,z,m)
    def shell(self,p,z0,z1,colour,rails,stories,trim=.35,swell=1.012):
        self.poly(p,z0,z1,colour)
        for i in range(1,stories+1):
            self.cap(p,z0+(z1-z0)*i/stories,trim,rails,swell)
    def light(self,i,j=0,default='dark',mod=5):
        return ('light' if (i*397+j*61+i*j*13+53)%mod==0 else 'window') if self.night and (i*331+j*77+i*j*29+103)%23<8 else default
    def strip(self,p,floors,material=JADE,spacing=6,rate=.70):
        # One ribbon for each daylight storey and a deterministic irregular rhythm after sunset.
        for j,(z,height) in enumerate(floors):
            for i,((a,b),(c,d)) in enumerate(edges(p)):
                ax,ay=c-a,d-b
                length=math.hypot(ax,ay)
                if length<2: continue
                count=max(1,round(length/spacing)) if self.night else 1
                for k in range(count):
                    t=(k+.5)/count
                    mat=self.light(i*7+k,j,material)
                    self.box(a+ax*t+ay*.06/length,b+ay*t-ax*.06/length,z,length/count*(rate if count>1 else .94),.19,z+height,mat,math.atan2(ay,ax))

def old_bank(b):
    h=b.h
    # Low Art Deco base, flanking wings and a setback crown on the central block.
    if b.kind=='hsbc0':
        b.poly(xyrect(60,35,2),b.low,13,STONE)
        b.poly(xyrect(57,33,1.5),13,48,WARM)
        b.poly(xyrect(39,32,1.5),46,56,WARM)
        b.poly(xyrect(27,29,1.5),54,64,WARM)
        b.poly(xyrect(17,19,1),62,h,'cream')
        for w,d,z in ((60,35,13),(57,33,48),(39,32,56),(27,29,64),(17,19,h)):
            b.cap(xyrect(w,d,1),z,1.2,STONE,1.025)
        for sign in (-1,1):
            for j in range(-7,8):
                top=61 if abs(j)<=3 else (53 if abs(j)<=5 else 46)
                x=j*3.58
                b.box(x,sign*16.5,15,1.7,.3,46,GUN)
                if top>46:b.box(x,sign*16.0,48,1.58,.3,min(55,top),GUN)
                if top>55:b.box(x,sign*14.5,56,1.55,.3,top,GUN)
                if j%2==0:b.box(x,sign*17.51,2,1.5,.26,11.5,BRONZE)
            for j in range(-3,4):
                b.box(sign*28.5,j*3.8,14, .28,1.7,45,GUN)
            for j in range(-5,6):
                b.box(j*3.58,sign*16.38,13,.44,1.12,48,WARM)
        for i in range(7):b.cap(xyrect(57,33,1.5),18+4*i,.48,STONE)
    elif b.kind=='boc0':
        b.poly(b.p,b.low,18,STONE)
        p=xyrect(28,30,3,0,4)
        b.poly(p,17,62,'cream')
        for sz,start,end in ((24,62,69),(20,69,73),(13,73,h)):
            b.poly(xyrect(sz,sz,2,0,4),start,end,WARM)
        for sign in (-1,1):
            for i in range(-3,4):
                b.box(i*3.1,4+15*sign,19,1.36,.26,61,BRONZE)
                b.box(14*sign,4+i*3.1,19,.27,1.4,61,BRONZE)
            for i in range(-2,3):b.box(i*4,4+12*sign,63,1.7,.25,68,BRONZE)
        for j in range(10):b.cap(p,22+j*4.1,.29,STONE)
    else:
        p=xyrect(22,54,.85)
        b.poly(p,b.low,14,'stone')
        b.shell(p,14,66,GUN,'cream',14,1.25)
        b.box(0,0,66,18,43,h,STONE)
        for s in (-1,1):
            for j in range(-4,5):b.box(11*s,j*5.25,14,.4,.55,66,WARM)

def hsbc(b):
    # North, centre and south tranches span between four double rows of masts.
    b.poly(xyrect(64,51,2),b.low,.75,'stone')
    b.box(0,0,.7,30,22,15,'glass')
    heights=(118.4,176.9,147.2)
    frame='light' if b.night else SILVER
    for bay,hh in enumerate(heights):
        y=(bay-1)*17
        p=xyrect(51.6,16.84,.44,0,y)
        b.poly(p,12,hh-3,AZURE)
        for z in range(16,int(hh-3),4):
            b.poly(xyrect(52,17,.32,0,y),z-.53,z,'metal')
        b.box(0,y,hh-3,52,16.98,hh,'metal')
        b.box(0,y,hh,23,11,min(b.h,hh+1.7),GUN)
        for s in (-1,1):
            x=s*29.8
            b.box(x,y,3.5,5.9,12.4,hh-4,COLD)
            b.box(x+s*3,y,5,.5,6.8,hh-6,GUN)
            for z in range(13,int(hh-5),12):
                b.box(x,y,z,7,12.8,z+.94,SILVER)
        b.strip(p,[(j,2.18) for j in range(14,int(hh)-5,4)],JADE,5)
    for k,ht in enumerate((119.5,b.h,b.h,149.)):
        y=-25.5+17*k
        for x in (-26,26):
            for u in (-1,1):
                b.bar((x+u*1.16,y,0),(x+u*1.16,y,ht),.83,SILVER)
            for z in range(12,int(ht)-1,4):b.box(x,y,z,3.8,1.9,z+.75,'metal')
        for z in (13,46,79,111,143,168):
            if z+7.4>ht:continue
            # V-shaped suspension members and double-storey bow-ties.
            for x in (-26,26):
                b.bar((x,y,z+7),(0,y,z),.78,frame)
                b.bar((x,y,z),(x*.70,y,z+4.9),.45,SILVER)
            b.box(0,y,z-.64,54,1.4,z+.36,frame)
            b.box(0,y,z+6.4,54,1.1,z+7.2,SILVER)

def boc(b):
    # Triangular plan quadrants share the tower axis. A floor ends in a sloping plane.
    # Large silver braces run in 52 m modules along the external curtain wall.
    b.poly(xyrect(55,55,1.65),b.low,8.0,'stone')
    p=xyrect(52,52)
    line='light' if b.night else SILVER
    # End levels by facade in local order S/E/N/W.
    levels=((263,315),(211,237),(107,133),(159,185))
    for k,(a,c) in enumerate(edges(p)):
        z,t=levels[k]
        tri=[a,c,(0,0)]
        tip=[(*a,z),(*c,z),(0,0,t)]
        b.skin([[(*q,7.9) for q in tri],tip],(INDIGO,AZURE,JADE,'glass')[k])
        b.mesh([(x,y,u+.05) for x,y,u in tip],[(0,1,2)],COLD)
        for v,w in edges(tip):
            b.bar(v,w,.75,line)
        for v in (a,c):
            b.bar((*v,8),(*v,z),.91,'metal')
        # X-bracing on each visible outside plane.
        for u in range(3,z,52):
            if u+52>z:continue
            for v,w in ((a,c),(c,a)):b.bar((*v,u),(*w,u+52),.81,line)
        for u in range(12,z,4):
            x=(a[0]+c[0])/52;y=(a[1]+c[1])/52
            b.bar((a[0]+x*.09,a[1]+y*.09,u),(c[0]+x*.09,c[1]+y*.09,u),.125,b.light(k,u,AZURE) if b.night and u%12==0 else ZINC,5)
        # Two exposed radial walls above the neighbouring quarter get an alternating chevron.
        for v,neighbour in ((a,levels[(k-1)%4]),(c,levels[(k+1)%4])):
            if neighbour[0]>=z:continue
            start=neighbour[0]
            for u in range(start,z,52):
                if u+52>z:break
                b.bar((*v,u+52),(0,0,u+26),.78,line)
                b.bar((0,0,u+26),(*v,u),.78,line)
    # Twin masts anchored across the summit.
    for sign in (-1,1):
        x=sign*5.1
        b.bar((x,-6,294),(x,-6,326),.99,COLD,10,.68)
        b.bar((x,-6,326),(x,-6,b.h),.69,line,10,.28)
    b.bar((0,0,131),(0,0,315),.9,SILVER)

def jardine(b):
    p=xyrect(54.4,34.8,1.75)
    b.poly(rescale(p,.84),b.low,10,GUN)
    for s in (-1,1):
        for x in (-22,-9,9,22):b.box(x,s*15.6,0,2.15,2,13,'concrete')
    b.poly(p,9,173,'#d0cfc0')
    b.cap(p,173,2.8,COLD)
    b.poly(rescale(p,.86),173,b.h,'metal')
    b.cap(rescale(p,.86),b.h,.7,ZINC)
    # 46 rows of round portholes, two long and two short walls.
    for j in range(46):
        z=11.45+j*3.46+(1.6 if j>=15 else 0)+(1.6 if j>=31 else 0)
        for side in (-1,1):
            for i in range(12):
                u=(i-5.5)*4.16
                b.bar((u,side*17.36,z),(u,side*17.53,z),1.14,b.light(i+side*3,j,GUN),9)
            for i in range(7):
                v=(i-3)*4.22
                b.bar((side*27.16,v,z),(side*27.33,v,z),1.14,b.light(i+side*11,j,GUN),9)
    for u in (63.9,120.9):b.cap(p,u,1.55,'metal')

def center(b):
    # Two interpenetrating squares produce alternating shallow and steep facets.
    p=[((30.1 if i%2==0 else 22.95)*cos(i*pi/8), (30.1 if i%2==0 else 22.95)*sin(i*pi/8)) for i in range(16)]
    a=radians(11.72)-b.a
    p=[(x*cos(a)-y*sin(a),x*sin(a)+y*cos(a)) for x,y in p]
    b.poly(rescale(p,.53),b.low,28,'metal')
    for i,(x,y) in enumerate(p[::2]):
        b.bar((x*.68,y*.68,-1),(x*.91,y*.91,29),1.25,COLD)
        b.bar((x*.68,y*.68,0),(x*.28,y*.28,25),.66,'metal')
    b.loft(p,[(20,.83),(27,1),(274,1),(291.7,.7)],AZURE)
    for j in range(1,65):
        z=26+j*3.79
        b.cap(p,z,.43,b.light(33,j,ZINC) if j%3==0 else COLD,1.004)
    for x,y in p[::2]:
        b.bar((x,y,27),(x,y,274),.41,COLD)
        b.bar((x,y,274),(.53*x,.53*y,299),.41,SILVER)
    for u in (80,139,199,257):b.cap(p,u,2,GUN,1.009)
    b.loft(p,[(291.6,.65),(304,.35),(310,.19)],'metal')
    b.bar((0,0,298),(0,0,329),2.5,COLD,12,.87)
    b.bar((0,0,329),(0,0,b.h),.86,'light' if b.night else SILVER,10,.38)

def ifc(b):
    p=b.p
    second=b.kind=='ifc2'
    levels=[(2,.95),(23,1),(228,1),(329,.945),(369,.877),(389,.756),(396,.70)] if second else [(2,.93),(24,1),(160,1),(190,.952),(202,.85)]
    b.poly(rescale(p,.9),b.low,3,BRONZE)
    b.loft(p,levels,'glass')
    def ratio(z):
        for (u,k),(v,l) in zip(levels,levels[1:]):
            if z<=v:return k+(l-k)*(z-u)/(v-u)
        return levels[-1][1]
    # Silver curtain wall ribs and grouped stepped fins above the occupied roof.
    for i,(x,y) in enumerate(p):
        b.ctx.line(b.name,[b.xyz(x*k,y*k,z) for z,k in levels],.23,COLD,n=6)
    for j,z in enumerate(range(19,levels[-1][0],4 if second else 5)):
        k=ratio(z)
        b.cap(rescale(p,k),z,.22 if second else .35,b.light(1,j,ZINC) if j%5==0 else ZINC,1.005)
    for z in ((97,196,292,367) if second else (95,180)):
        b.cap(rescale(p,ratio(z)),z,1.8,COLD,1.013)
    zz,kr=levels[-1]
    b.loft(p,[(zz-.15,kr*.95),(b.h-2,kr*.76)],COLD)
    for side in range(4):
        a=side*pi*.5
        for i in range(-4,5):
            # Blade edges follow the taper, outer blades stop below the central pair.
            s=.5*b.w*ratio(zz-13)
            u=i*b.w*.067
            x,y=cos(a)*u-sin(a)*s, sin(a)*u+cos(a)*s
            top=b.h-(abs(i)/4)**1.3*(16.5 if second else 8.4)
            start=zz-(25 if second else 13)
            b.bar((x*1.055,y*1.055,start),(x*.88,y*.88,top-.5),.61,'light' if b.night and i%2==0 else SILVER,6,.44)
            if i==0:b.box(x*.88,y*.88,top-1.2,1.5,1.5,top,SILVER)

def henderson(b):
    # A dozen subtly bulging plates trace the rounded, waisted glass envelope.
    p=oval(19.5,23.1,36,3.4)
    def ring(z,k):
        shift=1.1*sin(z*.046)
        return [(x*k+shift+1.1*cos(z*.06)*sin(2*pi*i/len(p)),y*k,z) for i,(x,y) in enumerate(p)]
    b.poly(rescale(p,.44),b.low,23,'metal')
    for i,(x,y) in enumerate(p[::6]):
        b.bar((x*.54,y*.54,0),(x*.91,y*.91,21),1.43,SILVER,12,2.3)
    profiles=[(11,.60),(14,.815),(19,.955),(24,.98),(32,.96),(41,1.01),(45,.95),(53,.92),(65,1.01),(75,1.015),(84,.944),(93,.955),(105,1.0),(114,.97),(122,.949),(137,1.02),(149,.96),(161,.985),(168,.925),(173,.855),(178,.82),(181,.72),(b.h,.60)]
    rings=[ring(z,k) for z,k in profiles]
    b.skin(rings,'glass')
    for j,(z,k) in enumerate(profiles[1:-1]):
        layer=ring(z,k*1.01)
        b.poly([p[:2] for p in layer],z-.43,z+.24,b.light(14,j,SILVER))
    for i in range(0,len(p),3):
        b.ctx.line(b.name,[b.xyz(q[i][0],q[i][1],min(q[i][2],b.h-.18)) for q in rings],.16,COLD,n=5)

def exchange(b):
    p=b.p
    if b.idx:
        b.shell(p,b.low,b.h-4,'metal',PINK,10,1.3)
        b.poly(rescale(p,.93),b.h-4,b.h,COLD)
        return
    b.shell(p,b.low,b.h-3,'glass',PINK,44 if b.kind!='ex3' else 32,.91,1.011)
    for i,(x,y) in enumerate(p):
        if i%2==0:b.bar((x,y,3),(x,y,b.h-2),.48,PINK)
    for j in (0.31,0.62,.94):b.cap(p,b.h*j,1.85,PINK)
    b.poly(rescale(p,.93),b.h-3,b.h,'metal')
    b.strip(p,[(u,2.25) for u in range(20,int(b.h-5),8)],AZURE,4.4)

def ck(b):
    p=xyrect(47.5,47.5,1.1)
    b.poly(rescale(p,.85),b.low,16,'stone')
    b.shell(p,13,b.h-1.3,'glass',ZINC,62,.42,1.006)
    for s in (-1,1):
        for i in range(-9,10):
            x=i*2.44
            b.box(x,23.8*s,13,.26,.23,b.h-1,COLD)
            b.box(s*23.8,x,13,.23,.26,b.h-1,COLD)
    if b.night:b.strip(p,[(u,2.4) for u in range(15,280,4)],AZURE)
    b.cap(p,b.h,1.58,COLD,1.018)

def secondary(b):
    k=b.kind
    p=b.p;h=b.h
    if k=='scb':
        # Continuous stair-step setbacks on the narrow Des Voeux Road plot.
        for j,(lo,hi) in enumerate(zip((0,67,104,137,161,177),(67,104,137,161,177,h))):
            q=[(x*(1-.054*j),y*(1-.103*j)) for x,y in p]
            b.poly(q,b.low if j==0 else lo-.1,hi,BRONZE)
            b.cap(q,hi,1.2,'stone')
            for i,(x,y) in enumerate(q):
                if not i%2:b.bar((x,y,lo),(x,y,hi),.46,'stone')
    elif k=='aia':
        # The sail is off-centre; the high edge faces the harbour.
        p=xyrect(39.7,40.8,2.7)
        b.shell(p,b.low,155,'glass',COLD,32,.46)
        b.skin([[(*v,155) for v in p],[(x+.8,y*.98,170.5+14.5*(y/20.4)) for x,y in p]],'glass')
        for i in range(0,13):
            x=(i-6)*2.83
            b.bar((x,20.46,14),(x+.83,20.08,184.5),.29,SILVER)
            b.bar((x,-20.46,14),(x+.83,-20.08,155.7),.29,COLD)
        b.box(-17,-1,7,6,34,158,'metal')
        b.strip(p,[(u,2) for u in range(15,150,8)],AZURE,5)
    elif k=='cosco':
        b.poly(p,b.low,195,'glass')
        b.loft(p,[(194,1),(202,.90),(214,.68),(219,.58)],'metal')
        for x,y in p:
            b.bar((x,y,29),(x,y,196),.43,COLD)
        for z in range(34,189,8):b.cap(p,z,.65,COLD)
        b.bar((0,0,218),(0,0,h),1.5,SILVER,10,.7)
    elif k=='chater' and b.idx:
        b.shell(p,b.low,b.r['h'],GUN,COLD,4,.56)
    elif k=='ck2':
        b.poly(p,b.low,195,INDIGO)
        for s in (-1,1):
            for i in range(-12,13):b.box(i*1.91,s*14.43,3,.28,.22,201,COLD)
        b.strip(p,[(u,2.5) for u in range(14,194,5)],JADE,5.2)
        b.loft(p,[(195,1),(h,.97)],'metal')
    elif k in ('garden','icbc','fsh','fsp','chater','club','world'):
        # Measured non-rectangular footprints. Architectural crown, belts and fins per tower.
        mat,band,n,top,trim={
          'garden':(AZURE,SILVER,46,7,.77),'icbc':(AZURE,SILVER,36,6,.77),
          'fsh':(JADE,'cream',41,6,.94),'fsp':(JADE,'cream',51,6,.92),
          'chater':(INDIGO,'metal',28,6,.75),'club':(GUN,'cream',18,5,1.68),
          'world':(JADE,'stone',22,9,1.08)
        }[k]
        b.shell(p,b.low,h-top,mat,band,n,trim,1.01)
        b.poly(rescale(p,.94),h-top,h,band)
        for i,(x,y) in enumerate(p):
            if i%3==0:b.bar((x,y,3),(x,y,h-top),.37,band)
        if b.night:b.strip(p,[(u,1.94) for u in range(10,int(h-top-3),8)],mat,5.5)

def classical(b):
    k=b.kind;w=b.w;d=b.d;h=b.h
    if k=='court':
        b.poly(b.p,b.low,4,STONE)
        b.box(0,0,4,w-6,d-7,18.55,WARM)
        for s in (-1,1):
            for j in range(-6,7):
                b.bar((s*17.78,j*5.19,3.95),(s*17.78,j*5.19,15.9),.65,'cream')
                b.box(s*16.3,j*5.19,5, .2,2.35,13,GUN)
            for j in range(-3,4):
                b.bar((j*5.1,s*33.5,4),(j*5.1,s*33.5,16),.64,'cream')
        b.cap(b.p,18.6,2.5,'cream')
        for y in (-20,20):
            pitched(b,0,y,33,22,18.55,23.1,TILE)
        b.bar((0,0,18.56),(0,0,22.6),10.1,STONE,24)
        b.ell(0,0,22.5,10.4,10.4,8.2,'roof',24)
        b.bar((0,0,30.4),(0,0,h),1.18,'cream')
        return
    if k=='cathedral':
        b.box(0,0,b.low,53,12,11.8,WARM)
        pitched(b,0,0,55,14,11.8,17.7,TILE)
        b.box(11,0,b.low,10,27,11,WARM)
        pitched(b,11,0,12,28,11,16.8,TILE,True)
        b.box(-20,0,10,9,10,24.3,WARM)
        for s in (-1,1):
            for t in (-1,1):b.box(-20+4.1*s,4.5*t,12,.95,.95,h,STONE)
            b.box(-20,s*5,17,3.45,.25,22.8,GUN)
            for j in range(-3,5):b.box(j*4.45,6.02*s,3,1.4,.28,9,BRONZE)
        return
    if k=='gov':
        b.poly(b.p,b.low,10.5,'cream')
        b.cap(b.p,11.3,1.1,'roof',1.02)
        b.box(0,0,8,15,14,21,WARM)
        pitched(b,0,0,18,18,21,h,'roof')
        for x in (-27,24):
            pitched(b,x,0,33,20,10.5,15.1,'roof')
        for j in range(-8,9):b.box(j*4,7.8,1,.84,1.2,10,WARM)
        return
    # Arcaded buildings: separate nested cores, columns, deep verandas and clay hips.
    z={'gpo0':18.1,'prince0':18.8,'club0':17.9}[k]
    b.box(0,0,b.low,w-6,d-6,z,BRONZE)
    for j in range(4):
        b.box(0,0,z*(j+1)/4-.85,w,d,z*(j+1)/4,WARM)
    for s in (-1,1):
        for i in range(-5,6):
            b.box(i*(w-2)/10,s*(d-1)*.5,b.low,.87,1,z,WARM)
            b.box(s*(w-1)*.5,i*(d-2)/10,b.low,1,.87,z,WARM)
    pitched(b,0,0,w+1,d+1,z,z+4.8,TILE)
    if k=='gpo0':
        x,y=w/2-6,d/2-6
        b.bar((x,y,0),(x,y,23),6.4,WARM,8)
        b.bar((x,y,23),(x,y,h),6.5,'roof',8,.5)
    else:
        for s in (-1,1):
            x,y=s*(w/2-5),d*.5-5
            b.box(x,y,2,10,10,z+2,'cream')
            pitched(b,x,y,11,11,z+2,h,TILE)

def pitched(b,x,y,w,d,z,h,m,across=False):
    def vert(u,v,k):return (x+u*w,y+v*d,k)
    base=[vert(u,v,z) for u,v in xyrect(1,1)]
    if across: base=base[1:]+base[:1]
    a,c=(vert(0,-.32,h),vert(0,.32,h)) if across else (vert(-.32,0,h),vert(.32,0,h))
    b.mesh(base+[a,c],[(3,2,1,0),(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4)],m)

def hotel(b):
    k=b.kind;h=b.h
    if k=='murray':
        b.poly(b.p,b.low,11,'concrete')
        p=xyrect(30,50,.6)
        b.shell(p,10,86,GUN,'cream',23,.95)
        for s in (-1,1):
            for j in range(-6,7):b.box(s*15.1,j*3.8,9,1.77,.82,86.3,'cream',-.55)
            for j in range(-3,4):b.box(3.8*j,s*25,9,.82,1.77,86.3,'cream',-.55)
        b.box(0,0,86,23,42,h,ZINC)
        return
    if k=='gpo':
        b.shell(b.p,b.low,h-2,'concrete','cream',5,1.1)
        b.strip(b.p,[(u,2.3) for u in (5,9,13,17,21)],GUN,4)
        b.poly(rescale(b.p,.78),h-2,h,'metal')
        return
    p,n,top,base,mat,rim={
        'mandarin':(xyrect(43.5,45.6,.6),22,80,13,BRONZE,STONE if b.ctx.year<2006 else BRONZE),
        'hilton':(xyrect(59,24,.5),21,81,10,AZURE,'cream'),
        'furama':(xyrect(36,32,2),29,99,14,GUN,'cream'),
        'prince':(xyrect(42.8,61.7,1.25),22,77,14,GUN,'concrete'),
        'hutchison':(xyrect(50,27,1.1),21,95,12,BRONZE,'concrete')
    }[k]
    b.poly(b.p,b.low,base,'stone')
    b.cap(b.p,base,.92,WARM,1.02)
    b.shell(p,base,top,mat,rim,n,.86,1.031)
    b.strip(p,[(base+1+i*(top-base)/n,1.43) for i in range(n)],GUN if k!='mandarin' else BRONZE,4.2)
    if k=='furama':
        b.bar((0,0,top),(0,0,102),10.5,'concrete',24)
        b.bar((0,0,102),(0,0,h-1),15.1,GUN,32,17.3)
        b.bar((0,0,h-1),(0,0,h),17.6,'cream',32)
    else:
        b.poly(rescale(p,.87),top,h-1,mat)
        b.cap(rescale(p,.84),h,1.1,ZINC)
        if k=='mandarin':
            for s in (-1,1):
                for j in range(-3,4):b.box(j*6.75,s*23.4,base,.52,1.18,top,WARM if b.ctx.year<2006 else BRONZE)

def hall(b):
    if b.idx==0:
        b.shell(b.p,b.low,51,GUN,'cream',11,1.13)
        for s in (-1,1):b.box(s*16.44,0,0,.83,19.6,52.2,'cream')
        b.poly(rescale(b.p,.86),51,54,'concrete')
    elif b.idx==1:
        b.poly(b.p,b.low,17.9,'cream')
        b.cap(b.p,18.2,.72,ZINC)
        b.strip(b.p,[(4,2.6),(9,2.9)],GUN,6.7)
    else:
        b.box(0,0,b.low,b.w,6,.5,'stone')
        b.box(0,0,4.3,b.w,7,4.8,'cream')
        for i in range(-5,6):b.box(i*6,0,0,.86,.64,4.5,'concrete')

def wheel(b):
    b.box(0,0,b.low,14,28,1.8,'stone')
    z=31.0
    for side in (-1,1):
        for sy in (-1,1):
            b.bar((side*6,sy*12,1.25),(side*2.8,0,z),.66,'white')
    b.bar((-4,0,z),(4,0,z),1.94,'white',18)
    light='light' if b.night else 'cream'
    for i in range(42):
        a=tau*i/42;t=tau*(i+1)/42
        def p(x,r,theta):return (x,r*sin(theta),z+r*cos(theta))
        for x in (-1.15,1.15):
            b.bar(p(x,27.5,a),p(x,27.5,t),.26,light,6)
            b.bar(p(x,26.25,a),p(x,26.25,t),.19,'white',6)
            b.bar(p(x,27.5,a),p(x,26.25,t),.14,'white',5)
            b.bar((x*2.1,0,z),p(x,26.25,a),.075,'white',5)
        b.bar(p(-1.6,27.5,a),p(1.6,27.5,a),.2,'white',6)
        x,y,zc=p(0,27.5,a)
        b.box(x,y,zc-1.15,2.75,2.03,zc+1.05,GUN)
        b.box(x,y,zc+1.05,2.95,2.22,zc+1.50,light)
        b.box(x,y,zc-1.56,2.85,2.22,zc-1.12,'white')

def pier(b):
    # All quays are tied to the Hong Kong Principal Datum, independent of the seabed.
    k=b.kind;w,d,h=b.w,b.d,b.h
    b.box(0,0,-1,w,d,0,'stone')
    for s in (-1,1):
        for j in range(-4,5):b.bar((s*(w/2-1.4),j*d*.114,-6),(s*(w/2-1.4),j*d*.114,-.8),.53,GUN)
    if k=='queen':
        # Quay apron reaches the older southeastern edge of the reclamation.
        b.box(0,-14,-1,39,9,0,'stone')
        for s in (-1,1):
            b.box(s*13,0,5,9.9,19,5.65,'cream')
            b.box(s*13,6.1,0,5,5,5,'stone')
            for j in range(-2,3):b.bar((s*16,4*j,0),(s*16,4*j,5),.27,'cream')
        pitched(b,0,-5.3,18,9,5,h,'concrete')
        b.box(0,-5,4.65,19,9.5,5,'cream')
        return
    if k=='queen0':
        # Prewar Queen's Statue Wharf had its own narrow approach off the Praya.
        b.box(0,-37,-1,9,21,0,'stone')
        for s in (-1,1):
            b.box(s*4.3,-37,0,.28,21,.84,'cream')
            for j in (-32,-40):b.bar((s*3.7,j,-6),(s*3.7,j,-.8),.53,GUN)
        for s in (-1,1):
            for j in range(-4,5):b.bar((s*6.2,j*6,0),(s*6.2,j*6,6),.39,WARM)
        pitched(b,0,0,14,53,6,h,TILE,True)
        b.box(0,-24,5,14.5,4.3,7.2,WARM)
        return
    if k=='star4' and b.idx==2:
        b.shell(b.p,b.low,12.2,GUN,'cream',3,1.42)
        for i in range(-11,12):b.box(i*5.2,-9.9,0,.64,2.5,12.7,'cream')
        b.box(0,0,12.2,w,d,13.2,'cream')
        tower_y=0
    else:
        neo=k in ('star0','star4')
        top=(h if k=='star4' else (10.5 if neo else 9.1))
        for j in range(-5,6):
            for s in (-1,1):b.box(s*(w*.5-1.8),j*d*.09,0,.67,.69,top-3.8,'cream')
        b.box(0,0,3.42,w-1,d-.7,4.3,'concrete')
        b.box(0,0,4.3,w-5.2,d-4.1,top-4.15,GUN)
        if neo:
            b.box(0,0,top-4.1,w-1.5,d-1.1,top-3.36,'cream')
            pitched(b,0,0,w-1,d-1,top-3.4,top,TILE,True)
        else:
            b.box(0,0,top-3.7,w-.8,d-.48,top-2.86,'cream')
            b.box(0,0,top-2.86,w-5,d-5,top,GUN)
            b.box(0,0,top,w-1,d-1,top+.56,'cream')
        if k=='star4':return
        tower_y=-d*.43
    h=h-.7 if k=='star4' else h
    upper=h if k=='star' else h-4.2
    b.box(0,tower_y,3,6.7,6.7,upper,'cream')
    b.box(0,tower_y,upper-1.1,7.4,7.4,upper,'concrete')
    if k!='star':pitched(b,0,tower_y,7.8,7.8,upper,h,TILE)
    for dx,dy in ((1,0),(0,1),(-1,0),(0,-1)):
        b.bar((3.26*dx,tower_y+3.26*dy,upper-3.9),(3.46*dx,tower_y+3.46*dy,upper-3.9),1.92,GUN,16)
        b.bar((3.46*dx,tower_y+3.46*dy,upper-3.9),(3.56*dx,tower_y+3.56*dy,upper-3.9),1.65,'light' if b.night else WARM,16)

def podium(b):
    h=min(b.r.get('h',b.h),b.h)
    if b.kind=='ifcbase1' and b.idx==1:h-=.3
    p=b.p
    b.poly(p,b.low,h-1.1,GUN if h>16 else 'concrete')
    for j in range(4,int(h-1),5):
        b.cap(p,j,1.0,PINK if b.kind.startswith('ex') else COLD,1.007)
    b.cap(p,h-.18 if b.kind=='ifcbase2' else h,1.2,'stone',1.004)
    if b.kind=='ifcbase2':
        # Linear planted roof strip within the public podium, well below the office crown.
        for i in range(-4,4):b.box(22*i,9,h-.5,16,8,h,'green')

BUILDERS={
    old_bank:('hsbc0','boc0','scb0'),hsbc:('hsbc',),boc:('boc',),jardine:('jardine',),
    center:('center',),ifc:('ifc1','ifc2'),henderson:('henderson',),exchange:('ex1','ex2','ex3'),
    ck:('ck',),secondary:('scb','aia','cosco','chater','ck2','garden','icbc','fsh','fsp','club','world'),
    classical:('court','cathedral','gov','gpo0','club0','prince0'),
    hotel:('murray','gpo','mandarin','hilton','furama','prince','hutchison'),
    hall:('hall',),wheel:('wheel',),pier:('queen0','queen','star0','star','star4'),
    podium:('exbase','exbase3','ifcbase1','ifcbase2','fsbase','gardenbase')
}
BY_KIND={k:fn for fn,keys in BUILDERS.items() for k in keys}
def build(ctx):
    if ctx.shot not in {'peak','tst','lion'}:return
    for item in ITEMS:
        if ctx.visible(item['start'],item['end']):
            for j in range(len(item['parts'])):
                BY_KIND[item['kind']](Site(ctx,item,j))
