"""Kowloon Point and Star Ferry in HK80 metres relative to (835000,817000)."""
from math import pi,tau,sin,cos,radians,tan,atan2,hypot,sqrt
from pathlib import Path
import json
import numpy as np

PIER=[(x/100,y/100) for x,y in json.loads(Path(__file__).with_name('outlines.json').read_text())['pier_cm']]
TOWER=(512.01,186.3,4.2)
BRICK='#ad5438'
GRANITE='#cfbaa2'
TRIM='#f1e3c9'
IRON='#293136'
SHADOW='#222832'
TEAL='#1b5949'
PINE='#307363'
OFFWHITE='#e2e5df'
DEG=pi/180
SIDES=(-1,1)

def camera(ctx):
    a=min(1.,max(0.,ctx.u/.92))
    p=a*a*(3-2*a)
    x,y,z=489-124*p,269-238*p,25.8+17.2*p**3
    az=radians(192.25+13.43*p)
    el=radians(2+1.8*p-5*sin(pi*p)**2)
    return (x,y,z),(x+1400*sin(az),y+1400*cos(az),z+1400*tan(el)),24.

def terrain(ctx,x,y,z):
    if ctx.shot not in ('tst','peak','lion'):return z
    area=(x>=325)&(x<=648)&(y>=90)&(y<=277)
    X,Y,Z=x[area],y[area],z[area]
    if ctx.shot=='tst' or ctx.year<1989:
        Z=np.minimum(4.08,Z)
    # Cut water under both spans and beyond the modern quay.
    for px,py in ((350,179),(402.75,123.5)):
        dx,dy=X-px,Y-py
        st=dx*.615+dy*.788
        Z[(st>-16)&(st<63)&(abs(.788*dx-.615*dy)<16)]=-.8
    if ctx.shot=='tst' and ctx.year>=1989:
        Z[((X-493)*.965+(Y-175)*.271<2)&(X>473)&(Y<177)]=-.8
        Z[(X>508)&(Y<114+(X-515)*.084)]=-.8
    z[area]=Z
    return z

class Local:
    """Rigid frame. cm takes box centres and dimensions in centimetres."""
    def __init__(self,ctx,name,origin=(0,0,0),angle=0):
        self.ctx,self.name,self.o,self.angle=ctx,name,origin,angle
        self.c,self.s=cos(angle),sin(angle)
    def p(self,x,y,z):
        return (self.o[0]+x*self.c-y*self.s,self.o[1]+x*self.s+y*self.c,self.o[2]+z)
    def at(self,x,y,z,a=0):return Local(self.ctx,self.name,self.p(x,y,z),self.angle+a)
    def b(self,x,y,z,w,d,h,m,rot=0):
        self.ctx.box(self.name,self.p(x,y,z),(w,d,h),m,self.angle+rot)
    def cm(self,x,y,z,w,d,h,m):
        self.b(x/100,y/100,z/100,w/100,d/100,h/100,m)
    def cy(self,a,b,r,m,n=10,r2=None):
        self.ctx.cyl(self.name,self.p(*a),self.p(*b),r,m,n,r2)
    def v(self,x,y,z0,z1,r,m,n=10,r2=None):
        self.cy((x,y,z0),(x,y,z1),r,m,n,r2)
    def orb(self,x,y,z,w,d,h,m,n=12):
        self.ctx.sphere(self.name,self.p(x,y,z),(w,d,h),m,n)
    def poly(self,pts,z,h,m):
        self.ctx.poly(self.name,[self.p(x,y,0)[:2] for x,y in pts],self.o[2]+z,self.o[2]+z+h,m)
    def mesh(self,pts,faces,m):self.ctx.mesh(self.name,[self.p(*pt) for pt in pts],faces,m)
    def rod(self,ps,r,m,n=6):
        self.ctx.line(self.name,[self.p(*pt) for pt in ps],r,m,n)
    def beam(self,a,b,z,w,h,m):
        x,y=a;u,v=b
        self.b((x+u)/2,(y+v)/2,z,hypot(u-x,v-y),w,h,m,atan2(v-y,u-x))
    def beveled(self,x,y,z,w,d,h,r,m):
        w/=2
        d/=2
        r=min(r,w/2,d/2,h*.4)
        def ring(k,a,b,c):
            return [(x+u,y+v,k) for u,v in (
                (c-a,-b),(a-c,-b),(a,c-b),(a,b-c),
                (a-c,b),(c-a,b),(-a,b-c),(-a,c-b))]
        end=w-r,d-r,.1*r
        self.loft([ring(z,*end),ring(z+r,w,d,r),ring(z+h-r,w,d,r),ring(z+h,*end)],m)
    def loft(self,rings,m):
        n=len(rings[0])
        last=n*(len(rings)-1)
        fs=[tuple(reversed(range(n))),tuple(range(last,last+n))]
        for j in range(0,last,n):
            fs.extend((j+i,j+(i+1)%n,j+n+(i+1)%n,j+n+i) for i in range(n))
        self.mesh(sum(rings,[]),fs,m)
    def disc(self,x,y,z,r,t,m,n=36):
        self.cy((x,y+t/2,z),(x,y-t/2,z),r,m,n)
    def hoop(self,x,y,z,r,r2,m,n=40,a0=0,a1=tau):
        ps=[]
        for i in range(n+1):
            a=a0+(a1-a0)*i/n
            ps.extend((x+t*cos(a),y,z+t*sin(a)) for t in (r,r2))
        self.mesh(ps,[(i,i+2,i+3,i+1) for i in range(0,2*n,2)],m)

def spot(name,position,focus,power,angle,size=.25,color=(1,.64,.32)):
    import bpy
    from mathutils import Vector
    from geometry import link
    lamp=bpy.data.lights.new(name,"SPOT")
    lamp.color=color;lamp.energy=power;lamp.shadow_soft_size=size
    lamp.spot_size=radians(angle);lamp.spot_blend=.68
    ob=link(name,lamp)
    ob.location=position
    ob.rotation_euler=(Vector(focus)-Vector(position)).to_track_quat("-Z","Y").to_euler()

def pane(ctx,key,strength,color):
    from look import material
    if key not in ctx.mats:
        m=material(ctx,'glass').copy()
        m.name='TST • '+key
        inputs=m.node_tree.nodes['Principled BSDF'].inputs
        for field,value in (('Emission Color',(*color,1)),('Emission Strength',strength)):
            for link in list(inputs[field].links):
                m.node_tree.links.remove(link)
            inputs[field].default_value=value
        ctx.mats[key]=m
    return ctx.mats[key]

def dial(g,near):
    z=26.95
    g.disc(0,-3.55,z,1.74,.25,GRANITE)
    g.disc(0,-3.69,z,1.56,.1,TRIM)
    g.disc(0,-3.76,z,1.45,.085,'#242324')
    if not near:return
    g.hoop(0,-3.81,z,1.38,1.405,'light',64)
    g.hoop(0,-3.81,z,.87,.91,'gold',56)
    marks='XII I II III IV V VI VII VIII IX X XI'.split()
    def ray(r,t=0,y=-3.825):
        return r*sin(a)+t*cos(a),y,z+r*cos(a)-t*sin(a)
    for k in range(60):
        a=k*tau/60
        if k%5:
            g.cy(ray(1.32),ray(1.38),.013,'light',5)
            continue
        g.cy(ray(1.28),ray(1.38),.023,'light',5)
        mark=marks[k//5]
        for j,s in enumerate(mark):
            c=(j-(len(mark)-1)/2)*.103
            for sign in ((0,) if s=='I' else SIDES):
                g.cy(ray(.96,c+sign*(.048 if s=='X' else 0)),
                     ray(1.23,c-sign*.054),.022 if sign else .027,'light',5)
    g.disc(0,-3.865,z,.14,.09,'gold',20)
    for a,l,w in ((radians(242),.86,.067),(radians(24),1.27,.044)):
        g.cy(ray(-.18,y=-3.94),ray(l,y=-3.94),w,'light',8,w/2)

# stage2.tst schedules historical pieces and supplies the night glazing.
def clock(ctx,near):
    t=Local(ctx,"tst_clock",TOWER,radians(-40.5))
    t.beveled(0,0,-.55,6.98,7.04,32.97,.11,BRICK)
    for sx in SIDES:
        for sy in SIDES:
            if near:
                for j in range(39):
                    d=1.19 if j%2 else 1.36
                    u=3.6-d/2
                    t.beveled(sx*u,sy*u,.57+.805*j,d,d,.788,.027,GRANITE)
            else:t.cm(294*sx,294*sy,1600,129,129,3200,GRANITE)
    for z,w,h,m in [(-25,768,100,'stone'),(73,742,22,GRANITE),(2925,730,27,GRANITE),
                    (3203,756,35,GRANITE),(3237,797,17,TRIM),(3251,756,32,GRANITE)]:
        t.beveled(0,0,z/100,w/100,w/100,h/100,.063,m)
    for side in range(4):
        f=t.at(0,0,0,side*pi/2)
        dial(f,near)
        for x in (-112,0,112):
            f.cm(x,-354.8,3080,70,13,202,SHADOW)
            if near:
                for i in range(6):f.cm(x,-362.2,3009+i*29,75,12,6.1,'metal')
                for dx in (-39,39):f.cm(x+dx,-361,3080,8.5,19.5,223,GRANITE)
        if not near:continue
        f.cm(0,-353,1834,161,21,305,GRANITE)
        f.cm(0,-366.1,1834,126,10,267,SHADOW)
        for x in (-35,0,35):f.cm(x,-373.3,1834,4.3,4.2,267,'stone')
        f.cm(0,-373.3,1834,128,5.2,9,'stone')
        f.cm(0,-370,1681,183,44,17,'cream')
        f.disc(0,-3.57,3.01,1.07,.09,GRANITE)
        f.disc(0,-3.65,3.01,.91,.08,'window')
        f.cm(0,-357,183,215,19,288,GRANITE)
        f.cm(0,-371,183,181,12,288,'#4b332a')
        f.cm(0,-379,189,6.4,5.5,295,'gold')
        for i in range(7):
            f.cy((0,-3.78,3.22),(.89*cos(i*pi/6),-3.78,3.09+.89*sin(i*pi/6)),.031,'dark',6)
        for x in (-2.53,2.53):
            f.b(x,-6.1,.24,.44,.41,.46,IRON)
            f.b(x,-6.1,.48,.36,.35,.025,'light')
            spot('TST • base wash',f.p(x,-6.1,.56),f.p(x*.67,-3.4,15),4700,59,.49,(1,.82,.53))
        spot('TST • belfry',f.p(0,-4.1,33.12),f.p(0,-2.53,39.8),590,76,.4,(1,.81,.56))
        spot('TST • crown',f.p(0,-3.22,40.68),f.p(0,-1.97,43.01),58,84,.35,(1,.85,.64))
    def octagon(r,z,h,m):
        t.poly([(r*cos(pi/8+i*pi/4),r*sin(pi/8+i*pi/4)) for i in range(8)],z,h,m)
    octagon(3.65,32.8,2.34,BRICK)
    octagon(3.85,35.09,.22,TRIM)
    octagon(2.76,35.3,4.58,BRICK)
    for j in range(8):
        f=t.at(0,0,0,j*pi/4)
        f.cm(0,-256.6,3755,118,15,301,SHADOW)
        f.cm(0,-341.1,3395,180,11,138,BRICK)
        f.cm(131,-335,3390,29,21,205,TRIM)
        f.v(.984,-2.57,35.38,39.66,.173,TRIM,10,.15)
        f.b(1.05,-2.62,39.72,.55,.59,.37,TRIM)
        if near:
            f.b(-.984,-2.62,35.65,.47,.47,.69,TRIM)
            f.v(-.984,-2.57,35.5,39.68,.148,TRIM,10,.129)
            f.cy((1.16,-3.29,35.37),(1.05,-2.59,36.72),.17,TRIM,8)
            for row in range(3):
                for x in (-.34,0,.34):
                    z=36.58+row*.9
                    f.rod([(x+u,-2.68,z+v) for u,v in
                           ((0,-.4),(.17,0),(0,.4),(-.17,0),(0,-.4))],.019,GRANITE,4)
    octagon(3.09,39.81,.52,GRANITE)
    octagon(3.28,40.29,.25,TRIM)
    octagon(2.78,40.53,.55,'cream')
    octagon(2.89,41.04,.18,TRIM)
    t.v(0,0,41.15,41.73,2.53,GRANITE,24)
    t.orb(0,0,41.63,2.51,2.51,2.37,'cream',28)
    for j in range(4):
        a=j*pi/2
        t.cy((.48*cos(a),.48*sin(a),43.8),(.078*cos(a),.078*sin(a),48.5),.039,'metal',6)
    t.v(0,0,43.99,51,.079,'metal',8,.033)
    if near:
        for i in range(5):t.v(0,0,44.46+i*.87,44.49+i*.87,.46-i*.078,'metal',8)

def pitched(f,x,y,z,w,d,h,m):
    a,b=w*.5,d*.5
    f.mesh([(x+u,y+v,z+k) for u in (-a,a) for v,k in ((-b,0),(b,0),(0,h))],
           [(0,2,1),(3,4,5),(0,1,4,3),(0,3,5,2),(2,5,4,1)],m)

def station(ctx):
    t=Local(ctx,'tst_station',(512,186.3,4.15),radians(4.6))
    t.b(117,29,-1.8,240,59,3.55,'stone')
    t.b(121,29,.05,242,60,.35,'#928679')
    t.b(6.7,31,6.55,12.7,55,13,BRICK)
    t.b(20,6.2,6,34,12.4,12.6,BRICK)
    t.b(18,54,6.2,27,11.9,12.25,BRICK)
    pitched(t,20,6.2,12.26,35,13,3.4,'#655047')
    pitched(t,18,54,12.23,28,12.7,3.4,'#655047')
    facade=t.at(.15,30.8,0,-pi/2)
    pitched(facade,0,6.2,12.96,55.6,13.8,3.64,'#6c5148')
    for wall,n in [(facade,13),(t.at(20,0,0),8)]:
        width=n*4.05
        for j in range(n):
            x=(j-(n-1)/2)*4.05
            for y,r,h in ((4.58,1.27,3.85),(10.19,.94,2.28)):
                wall.b(x,-.12,y-.49*h,2*r,.33,h,SHADOW)
                wall.disc(x,-.14,y,r,.32,SHADOW,12)
                wall.hoop(x,-.33,y,r,r+.28,GRANITE,10,0,pi)
            wall.v(x-2.02,-.39,.3,12.23,.32,GRANITE,8,.26)
            wall.b(x-2.02,-.49,12.06,1.1,.9,.5,'cream')
        for h in (.6,6.2,7,12.24,12.95):
            wall.b(0,-.29,h,width+.64,.92,.41,GRANITE)
        pitched(wall.at(0,-.38,12.99,pi/2),0,0,0,1.45,13,2.81,GRANITE)
    for y in (13.1,27.8,42.5):
        t.b(129,y,.55,184,6,.78,'concrete')
        pitched(t,125,y,5.2,177,7.1,1.22,'#8a8272')
        for j in range(16):t.b(39+j*11,y,3,.25,.46,4.8,'dark')
        for v in (y+4.74,y+6.18):t.b(131,v,.43,200,.16,.19,'dark')
    t.b(78,-2.8,-.68,52,8,1.12,'stone')
    for j in range(9):t.v(54+j*6,-5.5,-4.1,-.75,.48,'dark',6)

def pier(ctx,near):
    # Distant shots split the modern pier at the cross-hall for phased construction.
    if ctx.year<1957:
        for x,y,a in ((434,204,-40),(468,184,-24)):
            p=Local(ctx,'tst_oldpier',(x,y,3.65),a*DEG)
            p.b(0,0,-.46,40,11,.93,'stone')
            p.b(0,1,1.8,32,5.8,3.56,'cream')
            for u in range(-18,19,4):p.b(u,-4,.16,.27,.27,7,IRON)
            pitched(p,0,0,3.46,38,10,1.67,'#685f52')
        return
    if near:
        warm=ctx.mats['pier warm']
        cool=ctx.mats['pier cool']
    for z,top,m in ((2.71,3.71,'stone'),(6.84,7.23,OFFWHITE),(10.42,10.8,'#c9cbbf')):
        ctx.poly('tst_pier',PIER,z,top,m)
    for name,x,y in (('tst_pier',350,179),('tst_pier_east',402.8,123.5)):
        p=Local(ctx,name,(x,y,0),52.1*DEG)
        p.cm(2800,0,700,5970,750,684,'#a1a794')
        p.v(0,0,3.63,10.48,5.54,OFFWHITE,16)
        for s in SIDES:
            p.cm(2800,s*585,918,5700,20,238,SHADOW)
            p.cm(2790,s*615,785,5600,49,121,'cream')
            p.cm(2900,s*640,507,5700,18,117,TEAL)
            p.cm(2800,s*663,1023,5700,23,22,PINE)
            for j in range(15):
                u=120+j*392
                p.v(u/100,s*5.87,.2,2.97,.46,IRON,7)
                p.cm(u,s*616,704,44,47,678,'cream')
                if near:
                    p.cm(u,s*688,262,45,39,326,IRON)
                    u+=194
                    p.cm(u,s*598,919,331,14,171,'glass' if j%3==1 else cool)
                    p.cm(u,s*612,919,8.2,19,182,TEAL)
                    p.cm(u,s*436,668,218,33,8,'light')
        p.cm(3400,0,1102,3400,193,47,'metal')
        for u in range(19,50,5):p.b(u,0,11.46,2.2,1.61,.52,'stone')
    p=Local(ctx,'tst_pier',(417.85,205,0),-50.5*DEG)
    for z,h,m in ((312,114,'stone'),(698,42,OFFWHITE),(1064,40,OFFWHITE)):
        p.cm(0,52,z,8180,1236,h,m)
    p.cm(0,-80,710,8180,800,663,OFFWHITE)
    for s in (1,-1):
        p.cm(0,53+s*548,889,8180,18,263,SHADOW)
        p.cm(0,53+s*563,754,8180,33,86,PINE)
        for j in range(20):
            u=-3920+j*402
            p.cm(u,s*564+53,600,43,49,902,OFFWHITE)
            if near:
                u+=197
                mat='glass' if j%5==2 else cool if j%4==1 else warm
                p.cm(u,s*565+53,888,337,16,188,mat)
                p.cm(u,s*574+53,888,17,15,194,PINE)
                p.cm(u,s*546+53,658,277,21,14,'light')
    if near:
        for x in (-2100,1900):
            p.cm(x,360,1139,1400,28,116,'cream')
            p.cm(x,379,1164,1390,13,16,'light')
            for i in range(4):p.cm(x-600+i*400,359,1101,12,15,90,IRON)
        p.cm(0,820,679,6600,351,24,PINE)

def ferry(ctx,x,y,ang,modern=True,near=False):
    p=Local(ctx,"tst_diesel" if modern else "tst_steam",(x,y,ctx.sea),ang)
    a,b=(17.815,4.285) if modern else (15.4,3.58)
    def rim(A,B,z,sheer=0):
        ring=[]
        for i in range(40):
            co,si=cos(i*tau/40),sin(i*tau/40)
            ring.append((A*co,B*si*sqrt(1+.88*co*co),z+sheer*abs(co)**4))
        return ring
    p.loft([rim(a-.96,b-.82,-1.65),rim(a-.26,b-.09,.47,.13),rim(a,b,1.34,.29)],TEAL if modern else '#253934')
    p.loft([rim(a+.03,b+.02,1.22,.31),rim(a+.03,b+.02,1.45,.31)],IRON)
    p.loft([rim(a-.13,b-.1,1.43,.29),rim(a-.13,b-.1,1.56,.29)],'#95795e')
    if not modern:
        p.cm(0,0,241,2140,580,170,'#b7aa93')
        p.cm(0,0,338,2600,612,24,OFFWHITE)
        p.cm(0,0,412,2200,540,150,SHADOW)
        p.cm(0,0,500,2340,585,21,'cream')
        p.v(0,0,4.8,7.92,.69,IRON,12)
        for s in SIDES:
            p.cm(0,s*278,374,2180,13,63,OFFWHITE)
            p.cm(s*1100,0,440,290,360,163,'cream')
            for j in range(11):p.cm(j*192-960,s*272,432,12,20,142,'cream')
        return
    warm=ctx.mats['ferry interior'] if near else 'window'
    saloon=ctx.mats['ferry glass'] if near else 'light'
    p.cm(0,0,240,2400,360,182,'#786149')
    p.cm(0,0,362,3120,738,24,OFFWHITE)
    p.beveled(0,0,3.7,31.4,7.29,.78,.17,OFFWHITE)
    p.beveled(0,0,5.69,31.82,7.32,.2,.07,OFFWHITE)
    p.cm(0,0,486,2976,694,153,SHADOW)
    for side in SIDES:
        for s in SIDES:
            p.cm(s*1550,0,501,22,685,137,OFFWHITE)
            y=side*141
            p.cm(s*1567,y,501,14,216,97,warm if near else 'glass')
            if near:
                p.cm(s*1579,y,501,13,6.7,108,'cream')
                p.cm(s*1578,y,430,12,262,8.4,PINE)
                p.cm(s*1579,y,561,13,262,7.6,OFFWHITE)
                p.cm(s*1525,side*250,341,112,24,7.4,saloon)
                p.v(s*16.34,side*1.19,1.71,2.32,.16,IRON,8)
                p.cm(s*1417,side*241,305,13,18,151,OFFWHITE)
                p.cy((s*13.2,side*3,2.46),(s*16.1,side*1.29,2.41),.046,OFFWHITE,5)
            p.cm(s*1143,side*353,495,816,17,123,OFFWHITE)
            p.cm(s*962,0,612,294,466,72,'cream')
            p.cm(s*962,0,655,343,502,18,'#5a6d68')
            for j in range(8):
                col=saloon if ctx.night and (j+s)%4 else 'glass'
                if near and (j+side)%3==0:col=warm
                p.cm(s*(798+j*98.5),side*364,503,78,9.6,88,col)
            p.cm(s*431,side*365,500,578,8,106,warm if ctx.night else '#91613a')
            for j in range(5):p.cm((149+j*141)*s,side*372,511,7.1,9,134,'cream')
        p.cm(0,side*356,462,284,27,224,TEAL)
        p.cm(0,side*374,457,235,14,177,'cream')
        p.cm(0,side*359,369,3000,18,17,TEAL)
        p.cm(0,side*367,179,2310,19,48,TEAL)
        p.cm(0,side*362,331,2250,12,12,'light' if ctx.night else 'cream')
        for i in range(15):
            u=(i-7)*182
            p.v(u/100,3.53*side,1.72,3.64,.071,TEAL,6)
            if near and abs(u)<1030:
                p.cm(u,side*201,252,165,22,119,warm if i%3 else SHADOW)
        if not near:continue
        p.cy((-12.6,side*3.7,5.71),(12.6,side*3.7,5.71),.049,OFFWHITE,6)
        for j in range(-6,7):
            p.cm(j*175,side*364,278,7,7,159,'cream')
            p.cm(j*175,side*358,333,79,14,10,saloon)
        p.cm(0,side*376,332,2250,12,12,TEAL)
        for x in (-54,0,54):p.cm(x,side*383,463,6.5,4.5,159,TEAL)
        for x in range(-9,10,6):
            spot('TST • saloon lights',p.p(x,side*3.1,3.23),p.p(x,side*3.65,1.22),32,125,.7,(1,.76,.38))
        for k in range(2):
            y,z=side*3.74,2.18+k*.21
            p.cy((-12,y,z),(12,y,z),.026,TEAL,5)
        for j in range(-7,8):
            face=p.at(j*1.88,side*3.82,4.04,pi if side==1 else 0)
            face.hoop(0,0,0,.255,.36,'cream',16)
            for i in range(4):
                a0=i*pi/2
                face.hoop(0,-.016,0,.255,.36,'#b4543a',3,a0,a0+.19)
        for u in (-7,-5.8,-4.6,-3.4,-2.2,2.2,3.4,4.6,5.8,7):
            p.disc(u,side*3.86,1.25,.32,.2,IRON,10)
        p.v(side*12.76,0,5.9,9.12,.043,OFFWHITE,6)
        p.rod([(side*10,0,5.97),(side*12.76,0,9.1),(side*15,0,5.98)],.022,'metal',5)
        p.orb(side*12.76,0,9.2,.1,.1,.11,'light',8)
    p.v(0,0,5.85,7.76,.87,TEAL,14,.7)
    p.v(0,0,7.5,7.89,.78,IRON,14)
    for s in SIDES:
        p.orb(s*4.09,0,5.91,3.73,2.83,.86,'cream',16)
        p.b(s*4.08,0,6.02,5.7,2.3,.22,'#a2967a')
        if near:
            exterior=p.at(0,s*.842,6.85,pi if s==1 else 0)
            star=[(sin(i*pi/5)*r,0,cos(i*pi/5)*r) for i,r in enumerate((.51,.24)*5)]
            exterior.mesh(star,[range(9,-1,-1)],'cream')
    if near:
        for xx in (-8,8):
            spot('TST • ferry deck',p.p(xx,0,7.71),p.p(xx,0,5.8),60,141,1.22,(1,.81,.63))

def ship_position(ctx):
    a=ctx.u
    y=13+97*a-14*a*a
    wave=sin(tau*a)
    rise=sin(pi*a)**2
    dxdy=.0068*(y-43)+4.4*tau*(cos(tau*a)*rise+.5*wave**2)/(97-28*a)
    return 360+.0034*(y-43)**2+4.4*wave*rise,y,atan2(1,dxdy)

def palm(p,k):
    h=8.5+1.3*sin(k*1.73)
    p.v(0,0,0,.48,1.02,'stone',12,.92)
    p.v(0,0,.48,h,.26,'#84705a',9,.156)
    p.v(0,0,h-.83,h+.07,.21,'#726d41',9,.35)
    faces=[(i,i+3,i+4,i+1) for i in range(21) if i%3!=2]
    for j in range(14):
        a=j*2.4+k*.51
        c,s=cos(a),sin(a)
        length=3.35+sin(j*.92+k*.35)*.72
        slope=(j%4)*.39-.43
        vertices=[]
        for i in range(8):
            u=i/7
            w=.43*sin(pi*u)**.68+.014
            z=h+(slope+1.76)*length*u-length*2.06*u*u
            x,y=length*u*c,length*u*s
            vertices.extend(((x+s*w,y-c*w,z),(x,y,z+.19),(x-s*w,y+c*w,z)))
        p.mesh(vertices,faces,('#344e38','#52643f','#4e6539')[j%3])

def deck(ctx):
    p=Local(ctx,"tst_deck")
    for a,b in [((501,172),(516,122)),((516,122),(643,129))]:
        p.beam(a,b,9.26,8.6,1.21,'#b29d86')
        p.beam(a,b,9.95,8.65,.24,'#d0c8b8')
        u,v=b[0]-a[0],b[1]-a[1]
        t=p.at(a[0],a[1],0,atan2(v,u))
        l=hypot(u,v)
        for s in SIDES:
            for z in (10.34,10.75,11.12):t.b(l/2,s*4.01,z,l,.095,.086,'metal')
            t.b(l/2,s*4.25,9.84,l,.13,.12,'light')
            steps=int(l/1.72)
            for j in range(steps+1):t.v(l*j/steps,s*4,10.04,11.12,.051,'metal',6)
        for j in range(int(l/7.8)):
            dx=(j+.53)*7.8
            t.v(dx,0,4,8.98,.45,'stone',12,.69)
            t.b(dx,0,8.62,1.43,8.01,.55,'stone')
            t.b(dx,3.3,8.39,1.04,.27,.15,'light')
    t=p.at(497,184,4.16,-72*DEG)
    for j in range(31):
        h=(j+1)*5.9/31
        t.b(j*.404,0,h/2,.41,5.24,h,'stone')
        t.b(j*.404,0,h,.41,5.31,.055,'cream')
    for v in (-2.49,2.49):
        t.cy((0,v,1),(12.12,v,6.93),.068,'metal',8)
        for j in range(8):t.v(1.68*j,v,.78*j,1.03+.78*j,.047,'metal',6)

def seafront(ctx,near):
    # The distant builder requests the terrace and deck as separate pieces.
    if getattr(ctx,'only',None)=='tst_deck':return deck(ctx)
    p=Local(ctx,'tst_terrace')
    edge=[(394,249),(456,174),(464,169),(474,181),(493,175),(509,116),(515,111),(648,122)]
    p.poly(edge+[(648,185),(585,180),(510,250),(509,272),(405,269)],-.54,4.7,'#b7ad9f')
    if not near:return
    for a,b in zip(edge,edge[1:]):
        p.beam(a,b,2.3,.57,4.14,'stone')
        p.beam(a,b,4.31,.63,.28,'cream')
        p.beam(a,b,5.24,.08,.1,'metal')
        n=int(hypot(b[0]-a[0],b[1]-a[1])/2)
        for j in range(n+1):
            f=j/n
            p.v((1-f)*a[0]+f*b[0],(1-f)*a[1]+f*b[1],4.22,5.27,.048,'metal',6)
    for a,b in [((519,179),(541,160)),((546,156),(568,138))]:
        p.beam(a,b,4.32,7.42,.38,'cream')
        p.beam(a,b,4.52,6.63,.041,'#26686b')
    deck(ctx)
    p.poly([(448,257),(462,211),(478,208),(499,243),(514,269),(490,265),(473,233),(463,257)],4.16,.042,'#55575a')
    p.poly([(459,251),(465,225),(476,216),(485,242),(474,255)],4.18,.27,'#526042')
    p.v(469,218,4.25,4.68,5.83,GRANITE,24)
    p.v(469,218,4.68,4.69,5.23,'#2e5a66',24)
    for j in range(7):p.orb(469+3.6*cos(j*tau/7),218+3.6*sin(j*tau/7),4.72,.135,.135,.082,'light',6)
    for j in range(18):p.b(506,192+j*3.52,4.17,14,.075,.018,'stone')
    for j in range(8):p.b(505+j*1.9,219,4.18,.068,41,.018,'stone')
    for i,(x,y) in enumerate([(502,240),(493,231),(494,222),(495,213),(492,204),(490,195),
                                (478,242),(474,235),(468,238),(464,231),(453,223),(462,197),
                                (531,182),(542,173),(554,162),(565,152)]):
        palm(p.at(x,y,4.2),i)
    for i,(x,y) in enumerate([(500,247),(496,226),(491,207),(486,189),(485,181),(516,169),
                              (521,143),(536,139),(451,210),(448,233),(459,217),(468,195)]):
        p.v(x,y,4.17,9.68,.091,'metal',8,.062)
        p.v(x,y,9.62,9.93,.43,'light',10,.32)
        p.v(x,y,9.92,10.19,.53,TEAL,10,.095)
        if i%2==0:
            spot('TST • concourse lamp',(x,y,9.46),(x,y,4),190,127,.42)
    for x,y in [(499,232),(494,211),(490,196),(459,222),(455,215),(481,190)]:
        p.b(x,y,4.44,.57,2.61,.37,GRANITE)
        p.b(x,y,4.67,.61,2.63,.17,'#8d684a')
    q=p.at(*TOWER[:2],4.18,-40.5*DEG)
    for j,m in enumerate(('cream','stone',GRANITE)):
        s=8.1+j*.72
        q.beveled(0,0,.105-.048*j,s,s,.055,.012,m)
    for r in (7.15,7.47,11.75):
        arc=[(r*cos(a),r*sin(a)) for a in (pi*.16+j*.089 for j in range(21))]
        for a,b in zip(arc,arc[1:]):q.beam(a,b,.027,.154,.023,'stone')
    for k in range(8):
        for j in range(11):
            x,y=495+2.17*k,187+2.17*j
            if (x-512)**2+(y-186)**2<58:continue
            p.b(x,y,4.167,2.12,2.12,.013,('#c4b8a9','#bab1a6','#c7bdaf')[(k*11+j*7)%3])
    led=pane(ctx,'planter LED',.94,(1,.61,.28))
    for x,y,a in ((470,187,12),(476,190,12),(483,192,12),(492,194,12),(506,212,86),(507,218,86),(508,224,86)):
        l=p.at(x,y,4.16,a*DEG)
        l.beveled(0,0,0,5.45,1.08,.57,.088,GRANITE)
        l.b(0,0,.57,5.1,.84,.081,'#41483b')
        l.b(0,.57,.31,5.21,.047,.069,led)
        for j in range(7):
            l.orb((j-3)*.72,0,.72,.52,.44,.46+.19*sin(4*x+j),'#455f3e' if j%2 else '#64764d',8)
    posts=[(484-5*i,201-2*i) for i in range(5)]
    for x,y in posts+[(498,195),(503,190),(508,195),(513,200),(491,219),(487,215)]:
        p.v(x,y,4.2,5.05,.094,'metal',8)
        p.v(x,y,4.97,5.13,.104,'light',8)
        p.v(x,y,5.13,5.19,.107,IRON,8)
    for j in range(5):
        p.b(463+j*1.26,207-j*.065,4.222,.63,5.31,.031,OFFWHITE,.046)
    for j in range(18):
        a=j*pi/9
        p.v(469+3.4*cos(a),218+3.4*sin(a),4.73,5.2+.22*cos(3*a),.043,OFFWHITE,6,.014)
