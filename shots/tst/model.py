"""Kowloon Point and Star Ferry, metres in HK80 less (835000,817000).
Sources, dates, photograph calibration and tolerances are in SOURCES.md.
All visible objects are built afresh from the supplied context.
"""
from math import pi,tau,sin,cos,radians,tan,atan2,hypot,sqrt
from pathlib import Path
import json
import numpy as np

SURVEY=json.loads(Path(__file__).with_name("outlines.json").read_text())
TOWER=(512.01,186.30,4.2)
BRICK='#ad5438'
GRANITE='#cfbaa2'
TRIM='#f1e3c9'
IRON='#293136'
SHADOW='#222832'
TEAL='#1b5949'
PINE='#307363'
OFFWHITE='#e2e5df'
DEG=pi/180

def camera(ctx):
    """A single track and rise, turning gradually toward Central. 1.2 s hold."""
    a=min(1.,max(0.,ctx.u/.92))
    p=a*a*(3.-2.*a)
    if ctx.round>=2:
        x,y,z=489.-124.*p,269.-238.*p,25.8+17.2*p**3
        az=radians(192.25+13.43*p)
        el=radians(2.+1.8*p-5.*sin(pi*p)**2)
    else:
        x,y,z=489.-19.*p,269.-220.*p,25.8+35.2*p
        az=radians(192.25+16.15*p)
        el=radians(2.+1.8*p-3.9*sin(pi*p)**2)
    return (x,y,z),(x+1400*sin(az),y+1400*cos(az),z+1400*tan(el)),24.

def terrain(ctx,x,y,z):
    """DTM sees roof tops of the viewing deck and piers. Inset under the quays."""
    if ctx.shot not in ('tst','peak','lion'):return z
    area=(x>=325)&(x<=648)&(y>=90)&(y<=277)
    X,Y,Z=x[area],y[area],z[area]
    if ctx.shot=='tst' or ctx.year<1989:
        Z=np.where((Z>ctx.sea),np.minimum(4.08,Z),Z)
    # The shared shoreline treats solid piers as land. Restore water below both spans.
    for px,py in ((350.,179.),(402.75,123.5)):
        dx,dy=X-px,Y-py
        st=dx*.615+dy*.788
        Z=np.where((st>-16)&(st<63)&(abs(.788*dx-.615*dy)<16),-.8,Z)
    # Hide coarse lips on the seaward side, below a vertical hard quay.
    if ctx.shot=='tst' and ctx.year>=1989:
        Z=np.where(((X-493)*.965+(Y-175)*.271<2)&(X>473)&(Y<177),-.8,Z)
        Z=np.where((X>508)&(Y<114+(X-515)*.084),-.8,Z)
    z[area]=Z
    return z

class Local:
    """Rigid frame for the tower, its four sides, the ships and their two decks."""
    def __init__(self,ctx,name,origin=(0.,0.,0.),angle=0.):
        self.ctx=ctx
        self.name=name
        self.o=origin
        self.angle=angle
        self.c,self.s=cos(angle),sin(angle)
    def p(self,x,y,z):
        return (self.o[0]+x*self.c-y*self.s,self.o[1]+x*self.s+y*self.c,self.o[2]+z)
    def at(self,x,y,z,a=0.):return Local(self.ctx,self.name,self.p(x,y,z),self.angle+a)
    def b(self,x,y,z,w,d,h,m,rot=0.):
        self.ctx.box(self.name,self.p(x,y,z),(w,d,h),m,self.angle+rot)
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
    def beveled(self,x,y,z0,w,d,h,r,m):
        w*=.5;d*=.5;r=min(r,w*.5,d*.5,h*.4)
        def ring(W,D,R,z):
            return [(x+u,y+v,z) for u,v in ((-W+R,-D),(W-R,-D),(W,-D+R),(W,D-R),(W-R,D),(-W+R,D),(-W,D-R),(-W,-D+R))]
        rings=[ring(w-r,d-r,.1*r,z0),ring(w,d,r,z0+r),ring(w,d,r,z0+h-r),ring(w-r,d-r,.1*r,z0+h)]
        self.loft(rings,m)
    def loft(self,rings,m):
        n=len(rings[0])
        last=n*(len(rings)-1)
        fs=[tuple(reversed(range(n))),tuple(range(last,last+n))]
        for j in range(0,last,n):
            fs.extend((j+i,j+(i+1)%n,j+n+(i+1)%n,j+n+i) for i in range(n))
        self.mesh(sum(rings,[]),fs,m)
    def disc(self,x,y,z,r,t,m,n=36):
        self.cy((x,y+t/2,z),(x,y-t/2,z),r,m,n)
    def hoop(self,x,y,z,r,r2,m,n=40,a0=0.,a1=tau):
        ps=[]
        for i in range(n+1):
            a=a0+(a1-a0)*i/n
            ps.extend([(x+r*cos(a),y,z+r*sin(a)),(x+r2*cos(a),y,z+r2*sin(a))])
        self.mesh(ps,[(i,i+2,i+3,i+1) for i in range(0,2*n,2)],m)

def spot(name,position,focus,power,angle,size=.25,color=(1.,.64,.32)):
    import bpy
    from mathutils import Vector
    lamp=bpy.data.lights.new(name,"SPOT")
    lamp.color=color;lamp.energy=power;lamp.shadow_soft_size=size
    lamp.spot_size=radians(angle);lamp.spot_blend=.68
    ob=bpy.data.objects.new(name,lamp)
    bpy.context.scene.collection.objects.link(ob)
    ob.location=position
    ob.rotation_euler=(Vector(focus)-Vector(position)).to_track_quat("-Z","Y").to_euler()

def pane(ctx,key,strength,color):
    """Reuse shared haze/roughness; only change the luminance of individual glazing."""
    from look import material
    if key not in ctx.mats:
        m=material(ctx,'glass').copy()
        m.name='TST • '+key
        shader=m.node_tree.nodes.get('Principled BSDF')
        if ctx.round>=3:
            for field in ('Emission Color','Emission Strength'):
                for link in list(shader.inputs[field].links):
                    m.node_tree.links.remove(link)
        shader.inputs['Emission Color'].default_value=(*color,1.)
        shader.inputs['Emission Strength'].default_value=strength
        ctx.mats[key]=m
    return ctx.mats[key]

def dial(g,night,near):
    z=26.95
    g.disc(0,-3.55,z,1.74,.25,GRANITE)
    g.disc(0,-3.69,z,1.56,.10,TRIM)
    g.disc(0,-3.76,z,1.45,.085,'#242324')
    if not near:return
    ivory='light' if night else 'white'
    g.hoop(0,-3.81,z,1.38,1.405,ivory,64)
    g.hoop(0,-3.81,z,.87,.91,'gold',56)
    for k in range(60):
        a=k*tau/60
        def ray(r,t=0.,y=-3.825):
            return r*sin(a)+t*cos(a),y,z+r*cos(a)-t*sin(a)
        g.cy(ray(1.28 if k%5==0 else 1.32),ray(1.38),.023 if k%5==0 else .013,ivory,5)
        if k%5==0:
            # Radial strokes on a black dial. No added title or signage.
            mark=['XII','I','II','III','IV','V','VI','VII','VIII','IX','X','XI'][k//5]
            for j,s in enumerate(mark):
                c=(j-(len(mark)-1)/2)*.103
                if s=='I':g.cy(ray(.96,c),ray(1.23,c),.027,ivory,5)
                else:
                    for sign in (-1,1):
                        g.cy(ray(.96,c+sign*(.048 if s=='X' else 0)),ray(1.23,c-sign*.054),.022,ivory,5)
    g.disc(0,-3.865,z,.14,.09,'gold',20)
    for a,l,w in ((radians(242),.86,.067),(radians(24),1.27,.044)):
        g.cy((-.18*sin(a),-3.94,z-.18*cos(a)),(l*sin(a),-3.94,z+l*cos(a)),w,ivory,8,w*.5)

def clock(ctx,near):
    if not ctx.visible(1915):return
    t=Local(ctx,"tst_clock",TOWER,radians(-40.5))
    t.beveled(0,0,-.55,6.98,7.04,32.97,.11,BRICK)
    # Quoins are pale projecting ashlar. Alternate block lengths show the bond.
    for sx in (-1,1):
        for sy in (-1,1):
            if near:
                for j in range(39):
                    d=1.36 if j%2==0 else 1.19
                    t.beveled(sx*(3.6-.5*d),sy*(3.6-.5*d),.57+.805*j,d,d,.788,.027,GRANITE)
            else:t.b(2.94*sx,2.94*sy,16,1.29,1.29,32,GRANITE)
    for z,w,h,m in [(-.25,7.68,1.,'stone'),(.73,7.42,.22,GRANITE),(29.25,7.3,.27,GRANITE),
                    (32.03,7.56,.35,GRANITE),(32.37,7.97,.17,TRIM),(32.51,7.56,.32,GRANITE)]:
        t.beveled(0,0,z,w,w,h,.063,m)
    for side in range(4):
        f=t.at(0,0,0,side*pi/2)
        dial(f,ctx.night,near)
        for sx in (-1,0,1):
            f.b(sx*1.12,-3.548,30.8,.70,.13,2.02,SHADOW)
            if near:
                for i in range(6):
                    f.b(sx*1.12,-3.622,30.09+i*.29,.75,.12,.061,'metal')
                for dx in (-.39,.39):f.b(sx*1.12+dx,-3.61,30.8,.085,.195,2.23,GRANITE)
        if not near:continue
        f.b(0,-3.53,18.34,1.61,.21,3.05,GRANITE)
        f.b(0,-3.661,18.34,1.26,.10,2.67,SHADOW)
        for k in (-.35,0,.35):f.b(k,-3.733,18.34,.043,.042,2.67,'stone')
        f.b(0,-3.733,18.34,1.28,.052,.09,'stone')
        f.b(0,-3.70,16.81,1.83,.44,.17,'cream')
        f.disc(0,-3.57,3.01,1.07,.09,GRANITE)
        f.disc(0,-3.65,3.01,.91,.08,'window' if ctx.night else SHADOW)
        f.b(0,-3.57,1.83,2.15,.19,2.88,GRANITE)
        f.b(0,-3.71,1.83,1.81,.12,2.88,'#4b332a')
        f.b(0,-3.79,1.89,.064,.055,2.95,'gold')
        for i in range(7):
            f.cy((0,-3.78,3.22),(.89*cos(i*pi/6),-3.78,3.09+.89*sin(i*pi/6)),.031,'dark',6)
        if ctx.night and ctx.round>=2:
            for x in (-2.53,2.53):
                f.b(x,-6.1,.24,.44,.41,.46,IRON)
                f.b(x,-6.1,.48,.36,.35,.025,'light')
                spot('TST • base wash',f.p(x,-6.1,.56),f.p(x*.67,-3.4,15.),4700,59,.49,(1.,.82,.53))
            spot('TST • belfry',f.p(0,-4.1,33.12),f.p(0,-2.53,39.8),590,76,.4,(1.,.81,.56))
            spot('TST • crown',f.p(0,-3.22,40.68),f.p(0,-1.97,43.01),58,84,.35,(1.,.85,.64))
        elif ctx.night:
            f.b(0,-5.46,.21,.62,.42,.42,IRON)
            f.b(0,-5.46,.442,.54,.33,.035,'light')
            spot('TST • pier uplight',f.p(0,-5.46,.55),f.p(0,-3.5,13),3750,40)
            spot('TST • turret uplight',f.p(0,-3.9,32.94),f.p(0,-2.5,39),1100,58)
    def octagon(r):
        return [(r*cos(pi/8+i*pi/4),r*sin(pi/8+i*pi/4)) for i in range(8)]
    t.poly(octagon(3.65),32.8,2.34,BRICK)
    t.poly(octagon(3.85),35.09,.22,TRIM)
    t.poly(octagon(2.76),35.3,4.58,BRICK)
    for j in range(8):
        f=t.at(0,0,0,j*pi/4)
        f.b(0,-2.566,37.55,1.18,.15,3.01,SHADOW)
        f.b(0,-3.411,33.95,1.8,.11,1.38,BRICK)
        f.b(1.31,-3.35,33.9,.29,.21,2.05,TRIM)
        f.v(.984,-2.57,35.38,39.66,.173,TRIM,10,.15)
        f.b(1.05,-2.62,39.72,.55,.59,.37,TRIM)
        if near:
            f.b(-.984,-2.62,35.65,.47,.47,.69,TRIM)
            f.v(-.984,-2.57,35.5,39.68,.148,TRIM,10,.129)
            f.cy((1.16,-3.29,35.37),(1.05,-2.59,36.72),.17,TRIM,8)
            for row in range(3):
                for col in (-1,0,1):
                    xx=col*.34;zz=36.58+row*.9
                    f.rod([(xx,-2.68,zz-.4),(xx+.17,-2.68,zz),(xx,-2.68,zz+.4),(xx-.17,-2.68,zz),(xx,-2.68,zz-.4)],.019,GRANITE,4)
    for z,r,h,m in [(39.81,3.09,.52,GRANITE),(40.29,3.28,.25,TRIM),(40.53,2.78,.55,'cream'),(41.04,2.89,.18,TRIM)]:
        t.poly(octagon(r),z,h,m)
    t.v(0,0,41.15,41.73,2.53,GRANITE,24)
    t.orb(0,0,41.63,2.51,2.51,2.37,'cream',28)
    for j in range(4):
        a=j*pi/2
        t.cy((.48*cos(a),.48*sin(a),43.8),(.078*cos(a),.078*sin(a),48.5),.039,'metal',6)
    t.v(0,0,43.99,51.,.079,'metal',8,.033)
    if near:
        for i in range(5):t.v(0,0,44.46+i*.87,44.49+i*.87,.46-i*.078,'metal',8)

def pitched(f,x,y,z,w,d,h,m='roof'):
    a,b=w*.5,d*.5
    f.mesh([(x+u,y+v,z+k) for u in (-a,a) for v,k in ((-b,0),(b,0),(0,h))],
           [(0,2,1),(3,4,5),(0,1,4,3),(0,3,5,2),(2,5,4,1)],m)

def station(ctx):
    if not ctx.visible(1915,1978):return
    # 1947 HD28 and 1963 HD25 show tracks fanning east from the concourse.
    t=Local(ctx,'tst_station',(512.,186.3,4.15),radians(4.6))
    t.b(117.,29.,-1.8,240,59,3.55,'stone')
    t.b(121.,29.,.05,242,60,.35,'#928679')
    t.b(6.7,31.,6.55,12.7,55,13.,BRICK)
    t.b(20.,6.2,6.,34,12.4,12.6,BRICK)
    t.b(18.,54.,6.2,27,11.9,12.25,BRICK)
    pitched(t,20.,6.2,12.26,35.,13.,3.4,'#655047')
    pitched(t,18.,54.,12.23,28.,12.7,3.4,'#655047')
    facade=t.at(.15,30.8,0,-pi/2)
    pitched(facade,0,6.2,12.96,55.6,13.8,3.64,'#6c5148')
    for wall,n in [(facade,13),(t.at(20.,0,0),8)]:
        width=n*4.05
        for j in range(n):
            x=(j-(n-1)/2)*4.05
            for y,r,h in ((4.58,1.27,3.85),(10.19,.94,2.28)):
                wall.b(x,-.12,y-.49*h,2*r,.33,h,SHADOW)
                wall.disc(x,-.14,y,r,.32,SHADOW,12)
                wall.hoop(x,-.33,y,r,r+.28,GRANITE,10,0.,pi)
            wall.v(x-2.02,-.39,.3,12.23,.32,GRANITE,8,.26)
            wall.b(x-2.02,-.49,12.06,1.1,.9,.5,'cream')
        for h in (.6,6.2,7.,12.24,12.95):
            wall.b(0,-.29,h,width+.64,.92,.41,GRANITE)
        pitched(wall.at(0,-.38,12.99,pi/2),0,0,0,1.45,13.,2.81,GRANITE)
    # Light canopies over platforms taper into the marshalling yard.
    for y in (13.1,27.8,42.5):
        t.b(129,y,.55,184,6.,.78,'concrete')
        pitched(t,125,y,5.2,177,7.1,1.22,'#8a8272')
        for j in range(16):t.b(39+j*11.,y,3.,.25,.46,4.8,'dark')
        for v in (y+4.74,y+6.18):t.b(131,v,.43,200,.16,.19,'dark')
    t.b(78,-2.8,-.68,52,8.,1.12,'stone')
    for j in range(9):t.v(54+j*6.,-5.5,-4.1,-.75,.48,'dark',6)

def pier(ctx,near):
    lined=near and ctx.night and ctx.round>=2
    warm=pane(ctx,'pier warm',.63,(1.,.67,.39)) if lined else 'window'
    cool=pane(ctx,'pier cool',.87,(.65,.86,.92)) if lined else 'light'
    if ctx.visible(1914,1957):
        # Before the 1956-58 works, two side-on berths followed the seawall.
        for px,py,a in ((434,204,-40),(468,184,-24)):
            p=Local(ctx,'tst_oldpier',(px,py,3.65),a*DEG)
            p.b(0,0,-.46,40.,11.,.93,'stone')
            p.b(0,1.,1.8,32,5.8,3.56,'cream')
            for j in range(10):
                p.b(-18.+j*4.,-4.,.16,.27,.27,7.,IRON)
            pitched(p,0,0,3.46,38.,10.,1.67,'#685f52')
    if not ctx.visible(1957):return
    full=ctx.visible(1958)
    contour=SURVEY['pier']
    if full:
        # Exact measured roof outline includes both rounded ends.
        ctx.poly('tst_pier',contour,2.71,3.71,'stone')
        ctx.poly('tst_pier',contour,6.84,7.23,OFFWHITE)
        ctx.poly('tst_pier',contour,10.42,10.80,'#c9cbbf')
    for k,(x,y) in enumerate([(350.0,179.0),(402.8,123.5)]):
        if k and not full:continue
        p=Local(ctx,'tst_pier' if k==0 else 'tst_pier_east',(x,y,0.),52.1*DEG)
        if not full:
            for z0,z1 in ((2.71,3.71),(6.84,7.23),(10.42,10.8)):
                p.b(30,0,(z0+z1)/2,60,14.4,z1-z0,'cream')
                p.v(0,0,z0,z1,7.2,'cream',20)
        p.b(28,0,7.,59.7,7.5,6.84,'#a1a794')
        p.v(0,0,3.63,10.48,5.54,OFFWHITE,16)
        for side in (-1,1):
            p.b(28.,side*5.85,9.18,57.,.20,2.38,SHADOW)
            p.b(27.9,side*6.15,7.85,56.,.49,1.21,'cream')
            p.b(29.,side*6.4,5.07,57.,.18,1.17,TEAL)
            p.b(28,side*6.63,10.23,57.,.23,.22,PINE)
            for j in range(15):
                u=1.2+j*3.92
                p.v(u,5.87*side,.2,2.97,.46,IRON,7)
                p.b(u,6.16*side,7.04,.44,.47,6.78,'cream')
                if near:
                    p.b(u,6.88*side,2.62,.45,.39,3.26,IRON)
                    p.b(u+1.94,5.98*side,9.19,3.31,.14,1.71,cool if j%3!=1 else 'glass')
                    p.b(u+1.94,6.12*side,9.19,.082,.19,1.82,TEAL)
                    p.b(u+1.94,4.36*side,6.68,2.18,.33,.08,'light')
        p.b(34,0,11.02,34.,1.93,.47,'metal')
        for j in range(7):p.b(19+j*5.,0,11.46,2.2,1.61,.52,'stone')
    # Long concourse across both operating heads. Approaches remain open at grade.
    p=Local(ctx,'tst_pier',(417.85,205.0,0.),-50.5*DEG)
    length=81.8 if full else 40.9
    offset=0. if full else -20.45
    for z,h,c in [(3.12,1.14,'stone'),(6.98,.42,OFFWHITE),(10.64,.4,OFFWHITE)]:
        p.b(offset,.52,z,length,12.36,h,c)
    p.b(offset,-.8,7.1,length,8.,6.63,OFFWHITE)
    for sign in (1,-1):
        p.b(offset,.53+sign*5.48,8.89,length,.18,2.63,SHADOW)
        p.b(offset,.53+sign*5.63,7.54,length,.33,.86,PINE)
        for j in range(int(length//4.)):
            u=-39.2+j*4.02
            p.b(u,sign*5.64+.53,6.,.43,.49,9.02,OFFWHITE)
            if near:
                p.b(u+1.97,sign*5.65+.53,8.88,3.37,.16,1.88,(cool if lined and j%4==1 else warm) if j%5!=2 else 'glass')
                p.b(u+1.97,sign*5.74+.53,8.88,.17,.15,1.94,PINE)
                p.b(u+1.97,sign*5.46+.53,6.58,2.77,.21,.14,'light')
    if near:
        # Roof signs are blank luminaires, per the no-extra-lettering requirement.
        for x in (-21.,19.):
            p.b(x,3.6,11.39,14.,.28,1.16,'cream')
            p.b(x,3.79,11.64,13.9,.13,.16,'light')
            for i in range(4):p.b(x-6.+i*4.,3.59,11.01,.12,.15,.9,IRON)
        p.b(0,8.2,6.79,66.,3.51,.24,PINE)

def ferry(ctx,x,y,ang,modern=True,near=False):
    """A double-ended cross-harbour ferry. x axis along the keel."""
    p=Local(ctx,"tst_diesel" if modern else "tst_steam",(x,y,ctx.sea),ang)
    a,b=(17.815,4.285) if modern else (15.4,3.58)
    green=TEAL if modern else '#253934'
    lit=ctx.night and ctx.round>=2 and near
    warm=pane(ctx,'ferry interior',.49,(1.,.58,.23)) if lit else 'window'
    saloon=pane(ctx,'ferry glass',1.02,(1.,.81,.51)) if lit else 'light'
    def rim(A,B,z,sheer=0.):
        def pt(i):
            co,si=cos(i*tau/40),sin(i*tau/40)
            return (A*co,B*si*sqrt(1.+.88*co*co),z+sheer*abs(co)**4)
        return [pt(i) for i in range(40)]
    p.loft([rim(a-.96,b-.82,-1.65),rim(a-.26,b-.09,.47,.13),rim(a,b,1.34,.29)],green)
    p.loft([rim(a+.03,b+.02,1.22,.31),rim(a+.03,b+.02,1.45,.31)],IRON)
    p.loft([rim(a-.13,b-.10,1.43,.29),rim(a-.13,b-.10,1.56,.29)],'#95795e')
    if not modern:
        p.b(0,0,2.41,21.4,5.8,1.7,'#b7aa93')
        p.b(0,0,3.38,26,6.12,.24,OFFWHITE)
        p.b(0,0,4.12,22,5.4,1.5,SHADOW)
        p.b(0,0,5.,23.4,5.85,.21,'cream')
        p.v(0,0,4.8,7.92,.69,IRON,12)
        for s in (-1,1):
            p.b(0,s*2.78,3.74,21.8,.13,.63,OFFWHITE)
            p.b(s*11,0,4.4,2.9,3.6,1.63,'cream')
            for j in range(11):p.b(j*1.92-9.6,s*2.72,4.32,.12,.2,1.42,'cream')
        return
    # Open lower saloon with side gangways. The upper deck ends are squared off.
    p.b(0,0,2.4,24.,3.6,1.82,'#786149')
    p.b(0,0,3.62,31.2,7.38,.24,OFFWHITE)
    p.beveled(0,0,3.7,31.4,7.29,.78,.17,OFFWHITE)
    p.beveled(0,0,5.69,31.82,7.32,.20,.07,OFFWHITE)
    p.b(0,0,4.86,29.76,6.94,1.53,SHADOW)
    for side in (-1,1):
        # Two enclosed cabins per side with an open ventilation bay amidships.
        for s in (-1,1):
            p.b(s*15.5,0,5.01,.22,6.85,1.37,OFFWHITE)
            p.b(s*15.67,side*1.41,5.01,.14,2.16,.97,warm if lit and ctx.round>=3 else 'glass')
            if lit and ctx.round>=3:
                p.b(s*15.79,side*1.41,5.01,.13,.067,1.08,'cream')
                p.b(s*15.78,side*1.41,4.3,.12,2.62,.084,PINE)
                p.b(s*15.79,side*1.41,5.61,.13,2.62,.076,OFFWHITE)
                p.b(s*15.25,side*2.5,3.41,1.12,.24,.074,saloon)
                p.v(s*16.34,side*1.19,1.71,2.32,.16,IRON,8)
                p.b(s*14.17,side*2.41,3.05,.13,.18,1.51,OFFWHITE)
                p.cy((s*13.2,side*3.,2.46),(s*16.1,side*1.29,2.41),.046,OFFWHITE,5)
            p.b(s*11.43,3.53*side,4.95,8.16,.17,1.23,OFFWHITE)
            p.b(s*9.62,0,6.12,2.94,4.66,.72,'cream')
            p.b(s*9.62,0,6.55,3.43,5.02,.18,'#5a6d68')
            for j in range(8):
                col=saloon if (ctx.night and (j+int(s))%4!=0) else 'glass'
                if lit and (j+int(side))%3==0:col=warm
                p.b(s*(7.98+j*.985),side*3.64,5.03,.78,.096,.88,col)
            p.b(s*4.31,side*3.65,5.,5.78,.08,1.06,'#91613a' if not ctx.night else warm)
            for j in range(5):
                p.b((1.49+j*1.41)*s,side*3.72,5.11,.071,.09,1.34,'cream')
        p.b(0,side*3.56,4.62,2.84,.27,2.24,TEAL)
        p.b(0,side*3.74,4.57,2.35,.14,1.77,'cream')
        p.b(0,side*3.59,3.69,30.,.18,.17,TEAL)
        p.b(0,side*3.67,1.79,23.1,.19,.48,green)
        p.b(0,side*3.62,3.31,22.5,.12,.12,'light' if ctx.night else 'cream')
        for i in range(15):
            u=(i-7)*1.82
            p.v(u,3.53*side,1.72,3.64,.071,green,6)
            if near and abs(u)<10.3:
                p.b(u,side*2.01,2.52,1.65,.22,1.19,warm if i%3 else SHADOW)
        if near:
            if lit:
                p.cy((-12.6,side*3.7,5.71),(12.6,side*3.7,5.71),.049,OFFWHITE,6)
                for i in range(13):
                    p.b((i-6)*1.75,side*3.64,2.78,.07,.07,1.59,'cream')
                    p.b((i-6)*1.75,side*3.58,3.33,.79,.14,.10,saloon)
                p.b(0,side*3.76,3.32,22.5,.12,.12,green)
                for k in range(3):
                    p.b((k-1)*.54,side*3.83,4.63,.065,.045,1.59,TEAL)
                for xx in (-9.,-3.,3.,9.):
                    spot('TST • saloon lights',p.p(xx,side*3.1,3.23),p.p(xx,side*3.65,1.22),32,125,.7,(1.,.76,.38))
            for k in range(2):p.cy((-12.,side*3.74,2.18+k*.21),(12.,side*3.74,2.18+k*.21),.026,TEAL,5)
            for j in range(15):
                u=(j-7)*1.88
                face=p.at(u,side*3.82,4.04,pi if side==1 else 0)
                face.hoop(0,0,0,.255,.36,'cream',16)
                for i in range(4):
                    a0=i*pi/2
                    face.hoop(0,-.016,0,.255,.36,'#b4543a',3,a0,a0+.19)
            for u in (-7.,-5.8,-4.6,-3.4,-2.2,2.2,3.4,4.6,5.8,7.0):
                p.disc(u,side*3.86,1.25,.32,.20,IRON,10)
            p.v(side*12.76,0,5.9,9.12,.043,OFFWHITE,6)
            p.rod([(side*10.,0,5.97),(side*12.76,0,9.1),(side*15.,0,5.98)],.022,'metal',5)
            p.orb(side*12.76,0,9.2,.1,.1,.11,'light',8)
    # Low ventilator hump, funnel and roof centre well.
    p.v(0,0,5.85,7.76,.87,TEAL,14,.7)
    p.v(0,0,7.5,7.89,.78,IRON,14)
    for s in (-1,1):
        p.orb(s*4.09,0,5.91,3.73,2.83,.86,'cream',16)
        p.b(s*4.08,0,6.02,5.7,2.3,.22,'#a2967a')
        if near:
            exterior=p.at(0,s*.842,6.85,pi if s==1 else 0)
            star=[(sin(i*pi/5)*(.51 if i%2==0 else .24),0.,cos(i*pi/5)*(.51 if i%2==0 else .24)) for i in range(10)]
            exterior.mesh(star,[tuple(reversed(range(10)))],'cream')
    if near and ctx.night:
        for xx in (-8.,8.):
            spot('TST • ferry deck',p.p(xx,0,7.71),p.p(xx,0,5.8),60,141,1.22,(1.,.81,.63))

def ship_position(ctx):
    a=ctx.u
    if ctx.round>=4:
        # An inbound sailing on the same Wan Chai fairway clears the pier in the opening composition.
        y=13.+97.*a-14.*a*a
        dxdy=.0068*(y-43.)+4.4*tau*(cos(tau*a)*sin(pi*a)**2+.5*sin(tau*a)**2)/(97.-28.*a)
        return 360.+.0034*(y-43.)**2+4.4*sin(tau*a)*sin(pi*a)**2,y,atan2(1.,dxdy)
    if ctx.round>=3:
        y=67.-5.*a-4.*a*a-20.*a*a*a
        return 360.+(y-41.)*.142,y,atan2(-1.,-.142)
    if ctx.round>=2:
        return 367.-11.*a+4.*a*a,88.-49.*a,atan2(-49.,-11.+8.*a)
    return 360.8+3.0*a+10.*a*a,28.-54.*a,atan2(-54.,3.+20.*a)

def traffic(ctx,near):
    if not ctx.visible(1898):return
    modern=ctx.visible(1958)
    if near and ctx.visible(2006):
        # Wan Chai service departing via the bend off Kowloon Point.
        # Approximate analytic tangent passing three surveyed OSM route anchors.
        a=ctx.u
        ferry(ctx,*ship_position(ctx),True,True)
        ferry(ctx,373.1,184.9,52.1*DEG,True,True)
        if ctx.round>=3:
            ferry(ctx,-258.-51.*a,-338.-68.*a,atan2(-68.,-51.),True)
        else:
            ferry(ctx,173.-55.*a,-67.-42.*a,-2.50,True)
    else:
        # The historical Central landing moves seaward with successive reclamations.
        x,y=(-554.6,-1049.) if ctx.year<1957 else ((-408.2,-925.) if ctx.year<2006 else (-359.,-530.))
        u=(ctx.frame-1)/60
        k=.47+.085*sin(.072*u)
        px=391+(x-391)*k;py=130+(y-130)*k
        ferry(ctx,px,py,atan2(y-130,x-391),modern)
        if ctx.visible(1958):
            ferry(ctx,374.,186.,52.1*DEG,True)

def palm(p,k):
    """Stylised feather palms in the concourse. Vary crown angle and height by index."""
    h=8.5+1.3*sin(k*1.73)
    p.v(0,0,0.,.48,1.02,'stone',12,.92)
    p.v(0,0,.48,h,.26,'#84705a',9,.156)
    p.v(0,0,h-.83,h+.07,.21,'#726d41',9,.35)
    for j in range(14):
        a=j*2.4+k*.51
        l=3.35+sin(j*.92+k*.35)*.72
        slope=(j%4)*.39-.43
        vertices=[]
        for i in range(8):
            u=i/7
            w=.43*sin(pi*u)**.68+.014
            z=h+(slope+1.76)*l*u-l*2.06*u*u
            x=l*u*cos(a)
            y=l*u*sin(a)
            vertices.extend([(x-sin(a)*d,y+cos(a)*d,z+(.19 if d==0 else 0.)) for d in (-w,0.,w)])
        faces=[(i,i+3,i+4,i+1) for i in range(21) if i%3!=2]
        p.mesh(vertices,faces,('#344e38','#52643f','#4e6539')[j%3])

def seafront(ctx,near):
    if not ctx.visible(1989):return
    p=Local(ctx,"tst_terrace")
    west=[(394,249),(456,174),(464,169),(474,181),(493,175)]
    edge=[(493,175),(509,116),(515,111),(648,122)]
    p.poly(west+edge[1:]+[(648,185),(585,180),(510,250),(509,272),(405,269)],-.54,4.7,'#b7ad9f')
    if not near: return
    for a,b in zip(west+edge[1:],(west+edge[1:])[1:]):
        p.beam(a,b,2.3,.57,4.14,'stone')
        p.beam(a,b,4.31,.63,.28,'cream')
        p.beam(a,b,5.24,.08,.1,'metal')
        n=int(hypot(b[0]-a[0],b[1]-a[1])/2.)
        for j in range(n+1):
            f=j/n
            p.v((1-f)*a[0]+f*b[0],(1-f)*a[1]+f*b[1],4.22,5.27,.048,'metal',6)
    # The double reflection pool runs SSE from the clock on a -40.5 degree axis.
    for a,b in [((519,179),(541,160)),((546,156),(568,138))]:
        p.beam(a,b,4.32,7.42,.38,'cream')
        p.beam(a,b,4.52,6.63,.041,'#26686b')
    if ctx.visible(2006):
        p=Local(ctx,"tst_deck")
        for a,b in [((501,172),(516.,122)),((516.,122),(643.,129))]:
            p.beam(a,b,9.26,8.6,1.21,'#b29d86')
            p.beam(a,b,9.95,8.65,.24,'#d0c8b8')
            u,v=b[0]-a[0],b[1]-a[1]
            t=p.at(a[0],a[1],0,atan2(v,u))
            l=hypot(u,v)
            for s in (-1,1):
                for z in (10.34,10.75,11.12):t.b(l/2,s*4.01,z,l,.095,.086,'metal')
                t.b(l/2,s*4.25,9.84,l,.13,.12,'light')
                steps=int(l/1.72)
                for j in range(steps+1):t.v(l*j/steps,s*4.,10.04,11.12,.051,'metal',6)
            for j in range(int(l/7.8)):
                dx=(j+.53)*7.8
                t.v(dx,0,4.,8.98,.45,'stone',12,.69)
                t.b(dx,0,8.62,1.43,8.01,.55,'stone')
                t.b(dx,3.3,8.39,1.04,.27,.15,'light')
        stairs=p.at(497,184,4.16,-72*DEG)
        for j in range(31):
            h=(j+1)*5.90/31
            stairs.b(j*.404,0,h/2,.41,5.24,h,'stone')
            stairs.b(j*.404,0,h,.41,5.31,.055,'cream')
        for v in (-2.49,2.49):
            stairs.cy((0,v,1.),(12.12,v,6.93),.068,'metal',8)
            for j in range(8):stairs.v(1.68*j,v,.78*j,1.03+.78*j,.047,'metal',6)
    # Fountain, sidewalk, stone joint strips and Salisbury Road's turn-round.
    p=Local(ctx,"tst_terrace")
    p.poly([(448,257),(462,211),(478,208),(499,243),(514,269),(490,265),(473,233),(463,257)],4.16,.042,'#55575a')
    p.poly([(459,251),(465,225),(476,216),(485,242),(474,255)],4.18,.27,'#526042')
    p.v(469.,218.,4.25,4.68,5.83,GRANITE,24)
    p.v(469.,218.,4.68,4.69,5.23,'#2e5a66',24)
    for j in range(7):p.orb(469+3.6*cos(j*tau/7),218+3.6*sin(j*tau/7),4.72,.135,.135,.082,'light',6)
    for j in range(18):p.b(506.,192+j*3.52,4.17,14.,.075,.018,'stone')
    for j in range(8):
        p.b(505.+j*1.9,219.,4.18,.068,41.,.018,'stone')
    for i,(x,y) in enumerate([(502,240),(493,231),(494,222),(495,213),(492,204),(490,195),
                                (478,242),(474,235),(468,238),(464,231),(453,223),(462,197),
                                (531,182),(542,173),(554,162),(565,152)]):
        palm(p.at(x,y,4.2),i)
    for i,(x,y) in enumerate([(500,247),(496,226),(491,207),(486,189),(485,181),(516,169),(521,143),(536,139),(451,210),(448,233),(459,217),(468,195)]):
        p.v(x,y,4.17,9.68,.091,'metal',8,.062)
        p.v(x,y,9.62,9.93,.43,'light',10,.32)
        p.v(x,y,9.92,10.19,.53,TEAL,10,.095)
        if ctx.night and i%2==0:
            spot('TST • concourse lamp',(x,y,9.46),(x,y,4.0),190,127,.42)
    for x,y in [(499,232),(494,211),(490,196),(459,222),(455,215),(481,190)]:
        p.b(x,y,4.44,.57,2.61,.37,GRANITE)
        p.b(x,y,4.67,.61,2.63,.17,'#8d684a')
    if ctx.round>=2:
        q=p.at(TOWER[0],TOWER[1],4.18,-40.5*DEG)
        for j in range(3):
            s=8.1+j*.72
            q.beveled(0,0,.105-.048*j,s,s,.055,.012,('cream','stone',GRANITE)[j])
        for r in (7.15,7.47,11.75):
            for j in range(20):
                a,b=(pi*.16+j*.089),(pi*.16+(j+1)*.089)
                q.beam((r*cos(a),r*sin(a)),(r*cos(b),r*sin(b)),.027,.154,.023,'stone')
        for k in range(8):
            for j in range(11):
                x,y=495.+2.17*k,187.+2.17*j
                if (x-512.)**2+(y-186.)**2<58.:continue
                p.b(x,y,4.167,2.12,2.12,.013,('#c4b8a9','#bab1a6','#c7bdaf')[(k*11+j*7)%3])
        for x,y,a in ((470,187,12),(476,190,12),(483,192,12),(492,194,12),(506,212,86),(507,218,86),(508,224,86)):
            l=p.at(x,y,4.16,a*DEG)
            l.beveled(0,0,0.,5.45,1.08,.57,.088,GRANITE)
            l.b(0,0,.57,5.1,.84,.081,'#41483b')
            l.b(0,.57,.31,5.21,.047,.069,pane(ctx,'planter LED',.94,(1.,.61,.28)) if ctx.night else TRIM)
            for j in range(7):
                l.orb((j-3)*.72,0,.72,.52,.44,.46+.19*sin(4*x+j),'#455f3e' if j%2 else '#64764d',8)
        for x,y in ((484,201),(479,199),(474,197),(469,195),(464,193),(498,195),(503,190),(508,195),(513,200),(491,219),(487,215)):
            p.v(x,y,4.2,5.05,.094,'metal',8)
            p.v(x,y,4.97,5.13,.104,'light',8)
            p.v(x,y,5.13,5.19,.107,IRON,8)
        for j in range(5):
            p.b(463.+j*1.26,207.-j*.065,4.222,.63,5.31,.031,OFFWHITE,.046)
        for j in range(18):
            a=j*pi/9
            p.v(469.+3.4*cos(a),218+3.4*sin(a),4.73,5.2+.22*cos(3*a),.043,OFFWHITE,6,.014)

def build_harbour(ctx):
    clock(ctx,False)
    station(ctx)
    pier(ctx,False)
    seafront(ctx,False)
    traffic(ctx,False)

def build(ctx):
    clock(ctx,True)
    station(ctx)
    pier(ctx,True)
    seafront(ctx,True)
    traffic(ctx,True)
