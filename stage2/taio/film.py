"""Tai O tidal creek from Sun Ki Bridge."""
from math import sin, cos, pi, tau, atan2
from random import Random
from copy import copy
from types import FunctionType
import bpy
import numpy as np
import look
from geometry import link
from shots.taio import model as old
from shots.taio.model import camera, terrain, pt, box, pole, bead, mesh


def variant(fn, **changes):
    return FunctionType(fn.__code__,fn.__globals__ | changes,fn.__name__,fn.__defaults__)


def materials(ctx):
    def surface(name,colors,kind='tin'):
        mat=bpy.data.materials.new('Tai O · '+name)
        mat.use_nodes=True
        g=look.G(mat)
        p=g.t.nodes['Principled BSDF']
        def setp(k,v): g.feed(v,p.inputs[k])
        def mul(a,b): return g.fn('MULTIPLY',a,b)
        def lower(a,b,x): return g.fn('SUBTRACT',a,mul(b,x))
        wood=kind=='wood'
        pos=g.node('TexCoord').outputs['Object']
        stretch=g.node('VectorMath')
        stretch.operation='MULTIPLY'
        g.feed(pos,stretch.inputs[0])
        g.feed((1,1,.108 if wood or kind=='tin' else 1),stretch.inputs[1])
        uv=stretch.outputs[0]
        fine=g.noise(uv,22 if wood else 10)
        patch=g.noise(uv,1.6 if wood else .75,4)
        f=g.fn('ADD',mul(patch,.68),mul(fine,.32))
        col=g.ramp(f,zip((.28,.46,.62,.75),colors.split()))
        bump=g.node('Bump')
        b=bump.inputs
        b['Distance'].default_value=dict(wood=.013,tin=.006,mud=.025,glass=.008)[kind]
        b['Strength'].default_value=.54
        g.feed(fine,b['Height'])
        if kind!='mud':
            edge=g.node('Bevel')
            edge.samples=2
            edge.inputs['Radius'].default_value=.006
            g.feed(edge.outputs[0],b['Normal'])
        setp('Normal',bump.outputs[0])
        if kind=='mud':
            pool=g.fn('LESS_THAN',patch,.437)
            setp('Roughness',lower(g.fn('ADD',.12,mul(f,.49)),pool,.175))
            setp('Coat Weight',g.fn('ADD',.24,mul(pool,.68)))
            setp('Coat Roughness',lower(.25,pool,.16))
            setp('Coat IOR',1.333)
        elif wood:
            h=g.node('SeparateXYZ')
            g.feed(g.node('NewGeometry').outputs['Position'],h.inputs[0])
            tide=g.fn('LESS_THAN',h.outputs[2],g.fn('ADD',1.64,mul(patch,.54)))
            col=g.mix(col,g.mix(look.rgb('3e4533'),look.rgb('806e54'),fine),tide)
            setp('Roughness',lower(.72,tide,.37))
        elif kind=='tin':
            exposed=g.fn('GREATER_THAN',f,.63)
            col=g.mix(col,look.rgb('b7bcc1'),exposed)
            setp('Metallic',exposed)
            setp('Roughness',lower(.66,exposed,.28))
        else:
            setp('Roughness',.18)
            setp('Emission Color',col)
            setp('Emission Strength',1.95)
            setp('Coat Weight',.32)
        setp('Base Color',col)
        look.atmosphere(ctx,g,p)
        return mat

    return dict(
        wood=surface('salt stained piles','443429 87684e af8c69 d2baa0','wood'),
        mud=surface('intertidal silt','555544 88806b a8997e c8b698','mud'),
        tin=surface('zinc','775245 939e9f c2c5be b9bbad'),
        rust=surface('patched iron','5c453b 88604c a2927b b9bbad'),
        blue=surface('faded enamel','5d544b 52798b 94a8ac b9bbad'),
        lamp=surface('kitchen window','805331 ca8e5e ffe4b4 fff0d8','glass'),
        cold=surface('work room window','50625f 78a6ae c2d9d4 f2fbef','glass'))


def grid(rows,w,flip=False):
    a,b=(w,1) if flip else (1,w)
    return [(i,i+a,i+w+1,i+b) for i in range((rows-1)*w) if (i+1)%w]


def mudflats(c,mud):
    r=Random(1933)
    R=r.uniform
    ys=np.r_[np.arange(-8,54,.153),np.arange(54,80,.24),np.arange(80,245,.88)]
    ds=np.r_[np.arange(-4.,2.,.21),np.linspace(2,11,9)]
    faces=grid(len(ys),len(ds))
    for side,limits in ((-1,old.LEFT),(1,old.RIGHT)):
        def shore(y,d,dz=0):
            x=float(np.interp(y,old.STATIONS,limits))+side*d
            foot=(1.85 if side<0 else 1.55)+.6*sin(y*.31+side)+.34*sin(y*.68)
            if side<0 and 43<y<57: foot-=.95*sin((y-43)*pi/14)
            z=(.116*(d+foot)+.062*sin(y*1.61+.71*d)+.045*sin(3.2*y-2*d)
               +.031*cos(4.48*d+2.79*y)*sin(5.28*y)-.085*max(0,sin(.84*y+.26*d))**12)
            return x,y,c.sea+min(.73,z)+dz
        mesh(c,[shore(y,d,R(-.019,.019)) for y in ys for d in ds],faces,mud,side<0)
        for i in range(137):
            y,d=R(9,66),R(-1.94,.45)
            for j in range(r.randint(3,9)):
                p=shore(y+R(-.46,.46),d+R(-.19,.19))
                a=R(.022,.113)
                bead(c,p,(a,a*1.43,a*.57),r.choice(('#605749','#867863','#ac9f84','#6c6755')),5)
        for i in range(42):
            y,d=R(13,48),R(-1.98,-.42)
            for j in range(r.randint(4,12)):
                y+=R(.04,.11)
                d+=R(-.07,.07)
                x,b,z=shore(y,d,.006)
                bead(c,(x,b,z),(.056,R(.045,.16),.034),r.choice(('#494d33','#735f40','#474134','#9c8c69')),5)
                if j==1: pole(c,(x,b,z),(x+.17,b+.41,z+.04),.027,'#746853',5,.009)


def light(p,watts,cool=False,parent=None):
    m=bpy.data.lights.new('Tai O · work light','POINT')
    m.energy=watts
    m.color=(.72,.91,1) if cool else (1,.61,.31)
    m.shadow_soft_size=.34
    ob=link(m.name,m)
    ob.parent=parent
    ob.location=p


def corrugated(c,x0,x1,y0,y1,z,rise,mat,arch):
    old.roof(c,x0,x1,y0,y1,z,rise,mat,arch)
    if y0>93: return
    x0,x1=sorted((x0,x1))
    n=12 if arch else 2
    def profile(t): return z+rise*(4*t*(1-t) if arch else 1-abs(2*t-1))+.023
    section=[(y0+(y1-y0)*k/n,profile(k/n)) for k in range(n+1)]
    for x in np.linspace(x0,x1,max(3,round((x1-x0)/.74))):
        c.line('Tai O tin seam',[pt(x,*p) for p in section],.021,'#afb5b3',5)
    for y in (y0,y1): pole(c,(x0,y,z-.023),(x1,y,z-.023),.06,'#a4a79c',8)


def housing(ctx,mats):
    def house(c,b,span,j):
        side=b['side']
        x,y0,y1,depth=span
        if b['id']==1109685264 and not j:
            x,y1,depth=x-1.08,y1+3.88,depth+1.08
        y=(y0+y1)/2
        r=Random(541*j+b['id'])
        R=r.uniform
        sheet=mats[r.choice(('tin','tin','tin','blue','rust'))]
        # Use the deck and main wall dimensions drawn by the village builder.
        parts=[]
        def panel(c,p,size,m,rot=0):
            a,w,h=size
            if not parts or len(parts)==1 and m in old.PAINT: parts.append((p,size))
            if m=='window': m=mats['lamp' if (j+side)%4 else 'cold']
            elif m in old.PAINT and h>.89 and not j%3: m=sheet
            box(c,p,size,m,rot)
            if y<92 and abs(h-.115)<.0001 and a>1.5: upper_roof(c,p,a,w,sheet,side,R,j%3)
        def pile(c,p,q,a,m,*args):
            pole(c,p,q,a,mats['wood'] if m in old.WOOD or m=='#332f27' else m,*args)
        variant(old.house,roof=corrugated,box=panel,pole=pile,ROOF=(sheet,)*len(old.ROOF))(c,b,(x,y0,y1,depth),j)
        if not 10<=y<=80: return
        (_,_,z),(length,width,t)=parts[0]
        body,_,H=parts[1][1]
        z+=t/2
        front,gap,w=depth-length,depth-body,width/2
        def p(d,s,h): return x+side*d,y+s,z+h
        def B(d,s,h,a,b,t,m): box(c,p(d,s,h),(a,b,t),m)
        def beam(a,b,r,m): pole(c,p(*a),p(*b),r,m)
        for s in np.arange(-w+.19,w,.79): B(gap-.012,s,H*.5,.031,.034,H,sheet)
        for s in (-.63,-.21,.12):
            for k in (-1,1):
                B(gap-.113,w*(s+k*.15),H*.55,.034,.044,H*.45,'#cfd1c4')
                B(gap-.113,w*s,H*(.55+k*.213),.04,w*.32,.046,'#b1b9af')
        elbow=gap-.31,-w+.04,H-.23
        beam((gap-.11,-w+.04,H-.04),elbow,.057,'#d0d1c2')
        beam(elbow,(gap-.31,-w+.04,-.45),.048,'#d0d1c2')
        for s in (-w+.21,w-.21):
            for h in (-.23,-.32):
                beam((front+.016,s,h),(front+.245,s,h),.034,'#605649')
            beam((front+.13,s,-.46),(front+.13,s,-.39),.16,'#8a7455')
            for i in range(22):
                a=R(0,tau)
                bead(c,p(front+.18+.135*cos(a),s+.135*sin(a),R(1.34,1.92)-z),
                     (.04,.039,.059),r.choice(('#665544','#736d52','#a09782','#575739')),5)
        yc=-.43*w
        if (j+side)%3 or y<30:
            B(front+.43,yc,-.42,.21,.47,.089,'#79817d')
            B(front+.43,yc,-.47,.16,.42,.049,'light')
            light(pt(*p(front+.32,yc,-.61)),R(19,33),j%3==1)
        for offset in (-.31,.31):
            s=w-.47+offset
            rail=[pt(*p(front+d,s,h)) for d,h in ((.24,.32),(.25,.88),(.64,.88),(.64,.03))]
            c.line('Ladder',rail,.026,'#a4b4ae',7)
        if not j%2:
            ring=[pt(*p(front-.087,yc+.263*cos(i*tau/18),-.35+.263*sin(i*tau/18))) for i in range(19)]
            c.line('Tied tyre',ring,.075,'#3e4141',7)
            beam((front-.088,yc,-.13),(front+.12,yc+.05,.53),.022,'#ae9679')
        for h in (1.99,2.07):
            pts=[pt(*p(front+.35,(2*t-1)*(w-.15),h-.46*t*(1-t))) for t in np.linspace(0,1,9)]
            c.line('Clothesline',pts,.011,'#554f42',5)
        if j%3!=1:
            for i in range(r.randint(2,5)):
                hem=R(.49,.86)
                vs=[p(front+.32+.046*sin(2*u+.8*k)+k*.027,-w+.48+i*.63+.063*u,
                      1.89-.043*u/7-hem*k/4-.021*cos(1.2*u)) for k in range(5) for u in range(8)]
                mesh(c,vs,grid(5,8),r.choice(('#9dacb2','#e1c9a3','#794040','#dfdcd0','#5d8798')))
        for i in range(3): B(front-.007,0,-.044-i*.052,.032,width,.037,r.choice(old.WOOD))
        if j%3!=2:
            for k in range(r.randint(1,3)):
                B(front+.5,-w+.6,.15+k*.302,.54,.78,.293,'#c7c8b9')
                B(front+.5,-w+.6,.291+k*.302,.56,.8,.04,'#e9e4cd')
                B(front+.215,-w+.6,.187+k*.302,.022,.16,.05,'#63574b')
        if j%2 or y<30: fronds(c,p(front+.21,-w+.32,.48),r)
    variant(old.village,house=house)(ctx)


def fronds(c,p,r):
    x,y,z=p
    pole(c,(x,y,z-.48),(x,y,z-.1),.131,'#955741',9,.203)
    for i in range(24):
        u,v=cos(i*2.4),sin(i*2.4)
        h,w,l=r.uniform(.25,.88),r.uniform(.024,.067),r.uniform(.19,.46)
        vs=[]
        for j in range(5):
            t=j/4
            a=w*(sin(t*pi)**.6+.06)
            for d in (-a,a):
                vs.append((x+l*t*u-d*v,y+l*t*v+d*u,z-.11+h*t*(1.75-t)))
        mesh(c,vs,grid(5,2),r.choice(old.FOLIAGE))


def upper_roof(c,p,a,b,mat,side,R,kind):
    x,y,z=p
    front=x-side*a*.5
    dz=R(.22,.68)
    top=z+dz
    offset=R(-.25,.25)*b
    sections=((-b*.5,.04 if kind else dz*.78),(offset,dz),(b*.5,.04))
    vs=[(u,y+d,z+h) for u in (front,x+side*a*.5) for d,h in sections]
    mesh(c,vs,[(0,3,4,1),(1,4,5,2),(0,1,2),(3,5,4)],mat,side<0)
    for k in range(3): pole(c,vs[k],vs[k+3],.034,'#b8b5ac',6)
    def post(x,y,a,b,*args): pole(c,(x,y,a),(x,y,b),*args)
    for i in range(max(1,int(b/.66))):
        post(front+.058*side,y-.5*b+.19+i*.66,z-.09,z-.88,.015,mat,5)
    if kind==1:
        u,v=x+side*a*.14,y+b*.11
        box(c,(u,v,top+.015),(1.32,1.16,.09),'#615951')
        for i in (-.49,.49): post(u,v+i,z,top,.056,'metal')
        post(u,v,top,top+.97,.48,'#aab5b7',18)
        for h in (.13,.44,.82,.96): post(u,v,top+h,top+h+.04,.503,'metal',18)
        post(u,v,top+.95,top+1.02,.48,'metal',18,.27)
    elif kind==2:
        for u in (x,x+side*.42):
            post(u,y+offset,z+.08,top+.43,.087,'metal',8)
            post(u,y+offset,top+.39,top+.55,.15,'#807b70',9,.061)
    else:
        u=x+side*a*.28
        post(u,y,z,top+1.6,.028,'metal',6)
        for k in range(5):
            h=top+1.16+.09*k
            pole(c,(u-.43,y,h),(u+.43,y,h),.016,'#acb4b8',5)


def hillside(c):
    r=Random(1487)
    R=r.uniform
    def ground(x,y): return c.z(*pt(x,y,0)[:2])
    # Two staggered rings per crown, with individual leaves along the near skyline.
    faces=[]
    for i in range(1,8):
        j=i%7+1
        faces.extend([(0,j,i),(i,j,j+7,i+7),(i+7,j+7,15)])
    blades=[(i,i+1,i+2,i+3) for i in range(0,44*4,4)]
    for i in range(3800):
        y=R(43,477)
        x=R(-.75*y,.51*y)+8
        if abs(x-10)<51 and y<318: continue
        z=ground(x,y)
        if z<8: continue
        radius=R(1.46,2.73)
        for j in range(9 if y<180 else 5):
            if j:
                h=radius*R(.22,.64)
                u,v,a=x+R(-1.8,1.8),y+R(-1.48,1.48),z+R(.21,.78)*radius
            else:
                h,u,v,a=.92*radius,x,y,z-.78
            vs=[(u,v,a-h*.9)]
            for k in range(2):
                for l in range(7):
                    t=(l+.37*k)*tau/7
                    q=h*R(.62,1.14)*(1-.24*k)
                    vs.append((u+q*cos(t),v+q*sin(t),a+h*(k*.83+R(-.36,.13))))
            vs.append((u+.15*h,v-.18*h,a+h*R(.86,1.29)))
            mesh(c,vs,faces,r.choice(('#52663c','#445636','#344c37','#536642','#66784d','#4e633b')))
            if y<180 and j and x<0:
                leaves=[]
                for k in range(44):
                    t=R(-pi,.48)
                    size=R(.067,.197)
                    d=h*R(.55,1.1)
                    X,Y,Z=u+d*cos(t),v+d*sin(t),a+h*R(-.13,.98)
                    t+=R(-1.12,1.12)
                    dx,dy,dz=size*cos(t),size*sin(t),R(-.46,.92)*size
                    leaves.extend([(X,Y,Z),(X+dx-.34*dy,Y+dy+.34*dx,Z+dz+.047),
                                   (X+2*dx,Y+2*dy,Z+2*dz),(X+dx+.34*dy,Y+dy-.34*dx,Z+dz)])
                mesh(c,leaves,blades,r.choice(('#526f3d','#557443','#84914d','#637b46','#405e32')))
    distances=np.arange(431,2911,17)
    for slope in np.linspace(-.42,.31,235):
        k=np.argmax([(ground(7.8+slope*d,d)-6.2)/d for d in distances])
        for off in (0,1,3,7,13):
            d=distances[max(0,k-off)]+R(-7,7)
            x=7.8+slope*d+R(-2,2)
            z=ground(x,d)
            if z<10: continue
            h=R(1.8,4.75)
            bead(c,(x,d,z-.43),(h*1.39,h,h*.94),r.choice(old.FOLIAGE),6)


def boat(ctx):
    def stationary(c,x,y,*args):
        if (x,y)==(16.42,24.7): x,y=17.06,24.97
        old.boat(c,x,y,*args)
    variant(old.craft,boat=stationary)(ctx)
    ship=copy(ctx)
    ship.parts={}
    ship.sea=0.
    hull=link('Tai O · red canopy launch',None)
    waves=link('Tai O · pressure ridges',None)
    hull.empty_display_size=waves.empty_display_size=.3
    # Build the launch in local coordinates. Only the hull pitches and rolls.
    heading=old.A+atan2(-4.1,-15.2)
    def pose(f,moving=True):
        t=(f-ctx.first)/60
        u=(f-ctx.first)/(ctx.last-ctx.first)
        p=pt(7.38+4.1*u,36.75-15.2*u,1.25+(.023*sin(3.11*t) if moving else 0))
        angle=(.011*sin(3.11*t+.74),.023*sin(2.17*t),heading) if moving else (0,0,heading)
        return p,angle,(1,1,1)
    def shape(c,vs,faces,m,reverse=False):
        if m!='water': c.mesh('Launch',vs,[f[::-1] for f in faces] if reverse else faces,m)
    variant(old.boat,
        box=lambda c,*a:c.box('Launch',*a),
        pole=lambda c,*a:c.cyl('Launch',*a),
        bead=lambda c,*a:c.sphere('Launch',*a),
        mesh=shape,lamp=lambda c,p,w:light(p,w+7,parent=hull)
    )(ship,0.,0.,0.,6.56,'#356e76','#b74c35',True)
    for side in (-1,1):
        a=side*1.096
        for b in (-1.79,-.64,.51):
            ship.cyl('Mooring cord',(a,b,.27),(a*.87,b,.56),.011,'#cea76f',6)
            ship.sphere('Fender',(a,b,.21),(.092,.094,.225),'#dbd3bd',10)
            ship.cyl('End cap',(a,b,.343),(a,b,.393),.067,'#23558e',8)
        ship.sphere('Navigation light',(side*1.01,.89,2.16),(.063,.063,.051),'#bb4325' if side<0 else '#2e826f',7)
    for y in (-2.6,-1.27,.08,1.039):
        ship.line('Canvas seam',[(x,y,2.39-.188*x*x) for x in np.linspace(-1.07,1.07,15)],.012,'#993734',5)
    ship.cyl('Mast',(0,-1.57,2.29),(0,-1.57,2.74),.023,'metal',8)
    ship.sphere('Mast lamp',(0,-1.57,2.75),(.04,.04,.077),'light',8)
    for ob in ship.flush('Tai O launch'): ob.parent=hull
    ctx.key_object(hull,pose)
    r=Random(448)
    faces=grid(109,7,True)
    for side in (-1,1):
        for b in range(4):
            vs=[]
            for i in range(109):
                t=i/108
                y=2.01-(10.8+.43*b)*t-.72*b
                x=side*(.738+(3.18+.11*b)*t+.068*sin(31*t+.76*b)+.03*cos(53*t-b))
                broken=.48+.36*cos(35*t+1.73*b+side)+.17*sin(74*t+b)
                h=(.061-.009*b)*(1-t)**.78*max(0.,broken)
                for k in range(7):
                    q=k/3-1
                    vs.append((x+.254*q,y,h*(1-q*q)**2-.014))
            ship.mesh('Water ridge',vs,faces,'water')
        for i in range(139):
            t=r.random()**1.45
            x=side*(.06+r.random()*(.25+.19*t))
            a=r.uniform(.009,.046)*(1-.59*t)
            ship.sphere('Propeller wash',(x,-3.47-5.22*t,.003),(a,a*2.6,a*.61),r.choice(('#829b96','#aec4ba','#637f74')),5)
    for ob in ship.flush('Tai O wake'):
        ob.parent=waves
        if ob.data.materials[0]==look.material(ctx,'water'):
            for poly in ob.data.polygons: poly.use_smooth=True
    ctx.key_object(waves,lambda f:pose(f,False))


def build(ctx):
    if ctx.shot!='taio' or not ctx.visible(1945): return
    mats=materials(ctx)
    mudflats(ctx,mats['mud'])
    hillside(ctx)
    if ctx.visible(2005): housing(ctx,mats)
    if ctx.visible(2026): old.bridge(ctx)
    if ctx.visible(2022): boat(ctx)
