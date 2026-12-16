"""Tai O, 114–121 seconds. Sun Ki Bridge looking along the tidal creek."""
from math import sin, cos, pi, atan2, tau
import random
import types
import copy

import bpy
import numpy as np
from mathutils import Vector
import geometry
import look
from shots.taio import model as old

camera = old.camera
terrain = old.terrain
pt, box, pole, bead, mesh = old.pt, old.box, old.pole, old.bead, old.mesh
FIRST, LAST = 6841, 7260
HEADING = old.A + atan2(-4.10, -15.20)


def variant(fn, **changes):
    """Override selected builders for one invocation without mutating the r02 module."""
    return types.FunctionType(fn.__code__, dict(fn.__globals__, **changes), fn.__name__, fn.__defaults__)


def surface(ctx, name, palette, kind):
    mat = bpy.data.materials.new('Tai O · ' + name)
    mat.use_nodes = True
    g = look.G(mat)
    p = mat.node_tree.nodes.get('Principled BSDF')
    def setp(k, v):
        g.feed(v, p.inputs[k])
    pos = g.node('TexCoord').outputs['Object']
    stretched = g.node('VectorMath')
    stretched.operation = 'MULTIPLY'
    g.feed(pos, stretched.inputs[0])
    stretched.inputs[1].default_value = (1, 1, .108 if kind in ('wood','tin') else 1)
    fine = g.noise(stretched.outputs[0], 22 if kind=='wood' else 10, 3)
    patch = g.noise(stretched.outputs[0], 1.6 if kind=='wood' else .75, 4)
    factor = g.fn('ADD', g.fn('MULTIPLY', patch, .68), g.fn('MULTIPLY', fine, .32))
    col = g.ramp(factor, list(zip((.28,.46,.62,.75), palette)))
    bump = g.node('Bump')
    bump.inputs['Distance'].default_value = {'wood':.013, 'tin':.006, 'mud':.025}.get(kind,.008)
    bump.inputs['Strength'].default_value = .54
    g.feed(fine,bump.inputs['Height'])
    if kind != 'mud':
        edge = g.node('Bevel')
        edge.samples = 2
        edge.inputs['Radius'].default_value = .006
        g.feed(edge.outputs[0],bump.inputs['Normal'])
    setp('Normal', bump.outputs[0])
    if kind=='mud':
        # A wet sheen in the shallows gives lit posts a second, broken reflection.
        pool = g.fn('LESS_THAN',patch,.437)
        setp('Roughness',g.fn('SUBTRACT',g.fn('ADD',.12,g.fn('MULTIPLY',factor,.49)),
                             g.fn('MULTIPLY',pool,.175)))
        setp('Coat Weight',g.fn('ADD',.24,g.fn('MULTIPLY',pool,.68)))
        setp('Coat Roughness',g.fn('SUBTRACT',.25,g.fn('MULTIPLY',pool,.16)))
        setp('Coat IOR',1.333)
    elif kind=='wood':
        height = g.node('SeparateXYZ')
        g.feed(g.node('NewGeometry').outputs['Position'],height.inputs[0])
        tide = g.fn('LESS_THAN',height.outputs[2],g.fn('ADD',1.64,g.fn('MULTIPLY',patch,.54)))
        col = g.mix(col,g.mix(look.rgb('3e4533'),look.rgb('806e54'),fine),tide)
        setp('Roughness',g.fn('SUBTRACT',.72,g.fn('MULTIPLY',tide,.37)))
    elif kind=='tin':
        # Isolated galvanized patches show through old paint and oxidation.
        exposed = g.fn('GREATER_THAN',factor,.63)
        col = g.mix(col,look.rgb('b7bcc1'),exposed)
        setp('Metallic',exposed)
        setp('Roughness',g.fn('SUBTRACT',.66,g.fn('MULTIPLY',exposed,.28)))
    elif kind=='glass':
        setp('Roughness',.18)
        setp('Emission Color',col)
        setp('Emission Strength',1.95)
        setp('Coat Weight',.32)
    setp('Base Color',col)
    look.atmosphere(ctx,g,p)
    return mat


def materials(ctx):
    return {
        'wood':surface(ctx,'salt stained piles',('443429','87684e','af8c69','d2baa0'),'wood'),
        'mud':surface(ctx,'intertidal silt',('555544','88806b','a8997e','c8b698'),'mud'),
        'tin':surface(ctx,'zinc',('775245','939e9f','c2c5be','b9bbad'),'tin'),
        'rust':surface(ctx,'patched iron',('5c453b','88604c','a2927b','b9bbad'),'tin'),
        'blue':surface(ctx,'faded enamel',('5d544b','52798b','94a8ac','b9bbad'),'tin'),
        'lamp':surface(ctx,'kitchen window',('805331','ca8e5e','ffe4b4','fff0d8'),'glass'),
        'cold':surface(ctx,'work room window',('50625f','78a6ae','c2d9d4','f2fbef'),'glass'),
    }


def mudflats(ctx, mats):
    # Same measured channel coordinates as r02. Keep the berth and thalweg submerged.
    rng = random.Random(1933)
    for side, limits in ((-1,old.LEFT),(1,old.RIGHT)):
        vs, fs = [], []
        def tide(y,d):
            foot = (1.85 if side<0 else 1.55) + .6*sin(y*.31+side) + .34*sin(y*.68)
            if side < 0 and 43 < y < 57:
                foot -= .95 * sin((y-43)*pi/14)
            z = (.116*(d+foot) + .062*sin(y*1.61+.71*d) + .045*sin(3.2*y-2*d)
                +.031*cos(4.48*d+2.79*y)*sin(5.28*y) - .085*max(0,sin(.84*y+.26*d))**12)
            return ctx.sea + min(.73,z)
        # Fine shore cuts and lateral ridges near the boarding ladders.
        ys = np.r_[np.arange(-8,54,.153),np.arange(54,80,.24),np.arange(80,245,.88)]
        ds = np.r_[np.arange(-4.,2.,.21),np.linspace(2,11,9)]
        for i,y in enumerate(ys):
            edge = float(np.interp(y,old.STATIONS,limits))
            for j,d in enumerate(ds):
                vs.append((edge+side*d,y,tide(y,d)+rng.uniform(-.019,.019)))
                n = len(vs)-1
                if i*j:
                    fs.append((n-len(ds)-1,n-len(ds),n,n-1))
        mesh(ctx,vs,fs,mats['mud'],side<0)
        for i in range(137):
            y = rng.uniform(9,66)
            d = rng.uniform(-1.94,.45)
            for j in range(rng.randint(3,9)):
                b = y+rng.uniform(-.46,.46)
                a = d+rng.uniform(-.19,.19)
                x = float(np.interp(b,old.STATIONS,limits))+side*a
                r = rng.uniform(.022,.113)
                bead(ctx,(x,b,tide(b,a)),(r,r*1.43,r*.57),rng.choice(('#605749','#867863','#ac9f84','#6c6755')),5)
        # Short lines of tidal debris caught where the last rising tide stopped.
        for i in range(42):
            b = rng.uniform(13,48)
            a = rng.uniform(-1.98,-.42)
            for j in range(rng.randint(4,12)):
                b += rng.uniform(.04,.11)
                a += rng.uniform(-.07,.07)
                x = float(np.interp(b,old.STATIONS,limits))+side*a
                z = tide(b,a)+.006
                size = rng.uniform(.045,.16)
                bead(ctx,(x,b,z),(.056,size,.034),rng.choice(('#494d33','#735f40','#474134','#9c8c69')),5)
                if j==1:
                    pole(ctx,(x,b,z),(x+.17,b+.41,z+.04),.027,'#746853',5,.009)


def task_light(xyz,watts,cool=False,parent=None):
    lamp = bpy.data.lights.new('Tai O · work light','POINT')
    lamp.energy = watts
    lamp.color = (.72,.91,1.) if cool else (1.,.61,.31)
    lamp.shadow_soft_size = .34
    ob = geometry.link(lamp.name,lamp)
    ob.parent = parent
    ob.location = xyz
    return ob


def corrugated(ctx,x0,x1,y0,y1,z,rise,mat,arch):
    """Ribbed roofing with a folded drip edge, lapped sheets and occasional replacement panels."""
    if y0>93:
        old.roof(ctx,x0,x1,y0,y1,z,rise,mat,arch)
        return
    x0,x1 = sorted((x0,x1))
    def profile(t):
        return z+rise*(4*t*(1-t) if arch else 1-abs(2*t-1))
    n = 12 if arch else 2
    old.roof(ctx,x0,x1,y0,y1,z,rise,mat,arch)
    for x in np.linspace(x0,x1,max(3,round((x1-x0)/.74))):
        pts = [pt(x,y0+(y1-y0)*k/n,profile(k/n)+.023) for k in range(n+1)]
        ctx.line('Tai O tin seam',pts,.021,'#afb5b3',5)
    for y in (y0,y1):
        pole(ctx,(x0,y,z-.023),(x1,y,z-.023),.06,'#a4a79c',8)


def housing(ctx, mats):
    def house(c,b,span,j):
        # Match the initial r02 random draws so additions meet the existing deck and eaves.
        side = b['side']
        x,y0,y1,depth = span
        if b['id']==1109685264 and j==0:
            # Follow the projecting landing around the right corner. Preserve the back wall.
            x,y1,depth = x-1.08,y1+3.88,depth+1.08
            span = (x,y0,y1,depth)
        y,w = (y0+y1)*.5,(y1-y0-.12)*.5
        rng = random.Random(b['id']*100+j)
        R = rng.uniform
        z = b['base']+R(-.13,.18)
        top = max(b['top']+(R(-.55,.42) if y<140 else 0),z+1.98)
        gap = min(R(1.1,2.7),depth*.39)
        eave = top-min(.4,(top-z)*.12)
        front = -R(.35,1.65)
        H = eave-z
        r = random.Random(541*j+b['id'])
        sheet = r.choice([mats[k] for k in ['tin','tin','tin','blue','rust']])
        def do_box(ctx,p,size,m,rot=0):
            if m=='window':
                m = mats['lamp' if (j+side)%4 else 'cold']
            elif m in old.PAINT and size[2]>.89:
                if j%3==0:
                    m = sheet
            box(ctx,p,size,m,rot)
            if y<92 and abs(size[2]-.115)<.0001 and size[0]>1.5:
                upper_roof(ctx,p,size,sheet,side,r,j)
        def do_pole(ctx,p,q,rad,m,n=7,r2=None):
            if m in old.WOOD or m=='#332f27':
                m = mats['wood']
            pole(ctx,p,q,rad,m,n,r2)
        variant(old.house,roof=corrugated,box=do_box,pole=do_pole,ROOF=(sheet,)*len(old.ROOF))(c,b,span,j)
        if y>80 or y<10:
            return
        def p(d,s,h): return x+side*d,y+s,z+h
        def beam(a,b,radius,m): pole(c,p(*a),p(*b),radius,m)
        # Corner flashing, pipe elbows, raised seams and hand-fitted door frames.
        for s in np.arange(-w+.19,w,.79):
            box(c,p(gap-.012,s,H*.5),(.031,.034,H),sheet)
        for s in (-.63,-.21,.12):
            for k in (-1,1):
                box(c,p(gap-.113,w*(s+k*.15),H*.55),(.034,.044,H*.45),'#cfd1c4')
                box(c,p(gap-.113,w*s,H*(.55+k*.213)),(.04,w*.32,.046),'#b1b9af')
        beam((gap-.11,-w+.04,H-.04),(gap-.31,-w+.04,H-.23),.057,'#d0d1c2')
        beam((gap-.31,-w+.04,H-.23),(gap-.31,-w+.04,-.45),.048,'#d0d1c2')
        # Fasteners and irregular ironwood collars at the salt line.
        for s in (-w+.21,w-.21):
            for h in (-.23,-.32):
                beam((front+.016,s,h),(front+.245,s,h),.034,'#605649')
            beam((front+.13,s,-.46),(front+.13,s,-.39),.16,'#8a7455')
            # Oyster growth on the pile and clotted wrack against its upstream face.
            for i in range(22):
                a = r.uniform(0,tau)
                height = r.uniform(1.34,1.92)
                bead(c,p(front+.18+.135*cos(a),s+.135*sin(a),height-z),
                     (.04,.039,.059),r.choice(('#665544','#736d52','#a09782','#575739')),5)
        # Under-deck fittings light timbers and mud, preserving pools of darkness between houses.
        if (j+side)%3 or y<30:
            at = p(front+.43,-w*.43,-.42)
            box(c,at,(.21,.47,.089),'#79817d')
            box(c,p(front+.43,-w*.43,-.47),(.16,.42,.049),'light')
            task_light(pt(*p(front+.32,-w*.43,-.61)),r.uniform(19,33),j%3==1)
        # Rope ladder handles, dock fenders, tackle and loose utility cables.
        for offset in (-.31,.31):
            s = w-.47+offset
            beam((front+.24,s,.32),(front+.25,s,.88),.026,'#a4b4ae')
            beam((front+.25,s,.88),(front+.64,s,.88),.026,'#a4b4ae')
            beam((front+.64,s,.88),(front+.64,s,.03),.026,'#a4b4ae')
        if j%2==0:
            yc = -.43*w
            ring = [pt(*p(front-.087,yc+.263*cos(i*tau/18),-.35+.263*sin(i*tau/18))) for i in range(19)]
            c.line('Tied tyre',ring,.075,'#3e4141',7)
            beam((front-.088,yc,-.13),(front+.12,yc+.05,.53),.022,'#ae9679')
        for height in (1.99,2.07):
            points = [pt(*p(front+.35,(2*t-1)*(w-.15),height-.46*t*(1-t))) for t in np.linspace(0,1,9)]
            c.line('Sagging clothesline',points,.011,'#554f42',5)
        if j%3!=1:
            for i in range(r.randint(2,5)):
                a = front+.32
                s = -w+.48+i*.63
                hem = r.uniform(.49,.86)
                vs = [p(a+.046*sin(2*u+.8*k)+k*.027,s+.063*u,1.89-.043*u/7-hem*k/4-.021*cos(1.2*u))
                      for k in range(5) for u in range(8)]
                fs = [(h,h+1,h+9,h+8) for h in range(32) if h%8!=7]
                mesh(c,vs,fs,r.choice(('#9dacb2','#e1c9a3','#794040','#dfdcd0','#5d8798')))
        # Narrow timber slats, baskets, polystyrene fish boxes and greenery.
        for i in range(3):
            box(c,p(front-.007,0,-.044-i*.052),(.032,w*2,.037),r.choice(old.WOOD))
        if j%3!=2:
            for k in range(r.randint(1,3)):
                box(c,p(front+.5,-w+.6,.15+k*.302),(.54,.78,.293),'#c7c8b9')
                box(c,p(front+.5,-w+.6,.291+k*.302),(.56,.80,.04),'#e9e4cd')
                box(c,p(front+.215,-w+.6,.187+k*.302),(.022,.16,.05),'#63574b')
        if j%2 or y<30:
            fronds(c,p(front+.21,-w+.32,.48),r)
    variant(old.village,house=house)(ctx)


def fronds(c,p,r):
    x,y,z = p
    pole(c,(x,y,z-.48),(x,y,z-.1),.131,'#955741',9,.203)
    for i in range(24):
        a = i*2.4
        h = r.uniform(.25,.88)
        w = r.uniform(.024,.067)
        length = r.uniform(.19,.46)
        vs = []
        for j in range(5):
            t = j/4
            for side in (-1,1):
                d = side*w*(sin(t*pi)**.6+.06)
                vs.append((x+length*t*cos(a)-d*sin(a),y+length*t*sin(a)+d*cos(a),z-.11+h*t*(1.75-t)))
        mesh(c,vs,[(j,j+1,j+3,j+2) for j in range(0,8,2)],r.choice(old.FOLIAGE))


def upper_roof(c,p,size,mat,side,r,j):
    x,y,z = p
    a,b,_ = size
    front = x-side*a*.5
    # Variable pitches over the setback service rooms.
    dz = r.uniform(.22,.68)
    offset = r.uniform(-.25,.25)*b
    sections = [(-b*.5,.04),(offset,dz),(b*.5,.04)]
    if j%3==0:
        sections[0] = (-b*.5,dz*.78)
    vs = [(u,y+dy,z+h) for u in (front,x+side*a*.5) for dy,h in sections]
    mesh(c,vs,[(0,3,4,1),(1,4,5,2),(0,1,2),(3,5,4)],mat,side<0)
    for k in range(3):
        pole(c,vs[k],vs[k+3],.034,'#b8b5ac',6)
    for i in range(max(1,int(b/.66))):
        s = y-.5*b+.19+i*.66
        pole(c,(front+.058*side,s,z-.09),(front+.058*side,s,z-.88),.015,mat,5)
    # Vent hoods, domestic water tanks and roof-mounted services.
    if j%3==1:
        base = (x+side*a*.14,y+b*.11)
        box(c,(*base,z+dz+.015),(1.32,1.16,.09),'#615951')
        for i in (-.49,.49):
            pole(c,(base[0],base[1]+i,z),(base[0],base[1]+i,z+dz),.056,'metal')
        pole(c,(*base,z+dz),(*base,z+dz+.97),.48,'#aab5b7',18)
        for h in (.13,.44,.82,.96):
            pole(c,(*base,z+dz+h),(*base,z+dz+h+.04),.503,'metal',18)
        pole(c,(*base,z+dz+.95),(*base,z+dz+1.02),.48,'metal',18,.27)
    elif j%3==2:
        for i in range(2):
            at = x+side*(i*.42),y+offset
            pole(c,(*at,z+.08),(*at,z+dz+.43),.087,'metal',8)
            pole(c,(*at,z+dz+.39),(*at,z+dz+.55),.15,'#807b70',9,.061)
    else:
        u = x+side*a*.28
        pole(c,(u,y,z),(u,y,z+dz+1.6),.028,'metal',6)
        for k in range(5):
            pole(c,(u-.43,y,z+dz+1.16+.09*k),(u+.43,y,z+dz+1.16+.09*k),.016,'#acb4b8',5)


def hillside(c):
    # Irregular clumps with a frayed silhouette. Root all foliage on surveyed terrain.
    r = random.Random(1487)
    for i in range(3800):
        y = r.uniform(43,477)
        x = r.uniform(-.75*y,.51*y)+8
        if abs(x-10)<51 and y<318:
            continue
        z = c.z(*pt(x,y,0)[:2])
        if z<8:
            continue
        radius = r.uniform(1.46,2.73)
        count = 9 if y<180 else 5
        for j in range(count):
            h = radius*r.uniform(.22,.64) if j else .92*radius
            u = x+r.uniform(-1.8,1.8) if j else x
            v = y+r.uniform(-1.48,1.48) if j else y
            a = z+r.uniform(.21,.78)*radius if j else z-.78
            # The upper ring has independent heights and radial offsets.
            n = 7
            vs = [(u,v,a-h*.9)]
            for k in range(2):
                for l in range(n):
                    t = (l+.37*k)*tau/n
                    q = h*r.uniform(.62,1.14)*(1-.24*k)
                    vs.append((u+q*cos(t),v+q*sin(t),a+h*(k*.83+r.uniform(-.36,.13))))
            vs.append((u+.15*h,v-.18*h,a+h*r.uniform(.86,1.29)))
            fs = []
            for l in range(n):
                u1,v1 = l+1,(l+1)%n+1
                fs.extend([(0,v1,u1),(u1,v1,v1+n,u1+n),(u1+n,v1+n,2*n+1)])
            mesh(c,vs,fs,r.choice(('#52663c','#445636','#344c37','#536642','#66784d','#4e633b')))
            if y<180 and j and x<0:
                # Separate leaf blades at the skyline and on the camera-facing fringe.
                leaves,faces = [],[]
                for k in range(44):
                    theta = r.uniform(-pi,.48)
                    size = r.uniform(.067,.197)
                    rad = h*r.uniform(.55,1.1)
                    ex = u+rad*cos(theta)
                    ey = v+rad*sin(theta)
                    ez = a+h*r.uniform(-.13,.98)
                    rot = theta+r.uniform(-1.12,1.12)
                    vx,vy = size*cos(rot),size*sin(rot)
                    dz = r.uniform(-.46,.92)*size
                    n0 = len(leaves)
                    leaves.extend([(ex,ey,ez),(ex+vx-.34*vy,ey+vy+.34*vx,ez+dz+.047),
                                   (ex+2*vx,ey+2*vy,ez+2*dz),(ex+vx+.34*vy,ey+vy-.34*vx,ez+dz)])
                    faces.append((n0,n0+1,n0+2,n0+3))
                mesh(c,leaves,faces,r.choice(('#526f3d','#557443','#84914d','#637b46','#405e32')))
    # Find the far ridge by measuring skyline elevation along fixed bearings in the DTM.
    # Terrain samples are evaluated at a single camera station for all 420 frames.
    for slope in np.linspace(-.42,.31,235):
        distances = np.arange(431,2911,17)
        points = [pt(7.8+slope*d,d,0)[:2] for d in distances]
        z0 = np.array([c.z(*q) for q in points])
        k = int(np.argmax((z0-6.2)/distances))
        for off in (0,1,3,7,13):
            dist = distances[max(0,k-off)]+r.uniform(-7,7)
            x = 7.8+slope*dist+r.uniform(-2,2)
            z = c.z(*pt(x,dist,0)[:2])
            if z<10:
                continue
            h = r.uniform(1.8,4.75)
            bead(c,(x,dist,z-.43),(h*1.39,h,h*.94),r.choice(old.FOLIAGE),6)


def boat_pose(f, hull=True):
    t = (f-FIRST)/60
    u = (f-FIRST)/(LAST-FIRST)
    position = pt(7.38+4.10*u,36.75-15.20*u,1.25+(.023*sin(3.11*t) if hull else 0))
    angle = (.011*sin(3.11*t+.74),.023*sin(2.17*t),HEADING) if hull else (0.,0.,HEADING)
    return position,angle,(1.,1.,1.)


def boat(ctx):
    # Keep the original 12 berths, 6.56 m skiff, operator and original r02 route.
    def stationary(c,x,y,angle,length,paint,canopy=None,hero=False):
        if not hero:
            if x==16.42 and y==24.7:
                x,y = 17.06,24.97
            old.boat(c,x,y,angle,length,paint,canopy)
    variant(old.craft,boat=stationary)(ctx)
    # Work close to (0,0,0) so the wake and boat retain millimetre geometry.
    ship = copy.copy(ctx)
    ship.parts = {}
    ship.sea = 0.
    hull = geometry.link('Tai O · red canopy launch',None)
    waves = geometry.link('Tai O · pressure ridges',None)
    hull.empty_display_size = waves.empty_display_size = .3
    def shape(c,vs,faces,m,reverse=False):
        if m!='water':
            c.mesh('Launch',vs,[f[::-1] for f in faces] if reverse else faces,m)
    def lamp(c,p,watts):
        task_light(p,watts+7,parent=hull)
    local = variant(old.boat,
        box=lambda c,p,s,m,rot=0:c.box('Launch',p,s,m,rot),
        pole=lambda c,p,q,r,m,n=6:c.cyl('Launch',p,q,r,m,n),
        bead=lambda c,p,r,m,n=7:c.sphere('Launch',p,r,m,n),
        mesh=shape,lamp=lamp)
    local(ship,0.,0.,0.,6.56,'#356e76','#b74c35',True)
    # Fenders, navigation lights, rub strips and canopy stitching.
    for side in (-1,1):
        for b in (-1.79,-.64,.51):
            a = side*1.096
            ship.cyl('Mooring cord',(a,b,.27),(a*.87,b,.56),.011,'#cea76f',6)
            ship.sphere('Fender',(a,b,.21),(.092,.094,.225),'#dbd3bd',10)
            ship.cyl('End cap',(a,b,.343),(a,b,.393),.067,'#23558e',8)
        ship.sphere('Navigation light',(side*1.01,.89,2.16),(.063,.063,.051),'#bb4325' if side<0 else '#2e826f',7)
    for y in (-2.6,-1.27,.08,1.039):
        line = [(x,y,2.39-.188*x*x) for x in np.linspace(-1.07,1.07,15)]
        ship.line('Canvas seam',line,.012,'#993734',5)
    ship.cyl('Mast',(0,-1.57,2.29),(0,-1.57,2.74),.023,'metal',8)
    ship.sphere('Mast lamp',(0,-1.57,2.75),(.04,.04,.077),'light',8)
    for ob in ship.flush('Tai O launch'):
        ob.parent = hull
    ctx.key_object(hull,boat_pose)
    # The pressure train follows the keel but does not pitch with the hull.
    rng = random.Random(448)
    for side in (-1,1):
        for band in range(4):
            vs,fs = [],[]
            for i in range(109):
                t = i/108
                y = 2.01-(10.8+.43*band)*t-.72*band
                x = side*(.738+(3.18+.11*band)*t+.068*sin(31*t+.76*band)+.03*cos(53*t-band))
                broken = .48+.36*cos(35*t+1.73*band+side)+.17*sin(74*t+band)
                h = (.061-.009*band)*(1-t)**.78*max(0.,broken)
                for k in range(7):
                    q = k/3-1
                    vs.append((x+.254*q,y,h*(1-q*q)**2-.014))
                    n = len(vs)-1
                    if k and i:
                        fs.append((n-8,n-1,n,n-7))
            ship.mesh('Water ridge',vs,fs,'water')
        for i in range(139):
            t = rng.random()**1.45
            y = -3.47-5.22*t
            x = side*(.06+rng.random()*(.25+.19*t))
            r = rng.uniform(.009,.046)*(1-.59*t)
            ship.sphere('Propeller wash',(x,y,.003),(r,r*2.6,r*.61),rng.choice(('#829b96','#aec4ba','#637f74')),5)
    for ob in ship.flush('Tai O wake'):
        ob.parent = waves
        if len(ob.data.materials) and ob.data.materials[0]==look.material(ctx,'water'):
            for poly in ob.data.polygons:
                poly.use_smooth = True
    ctx.key_object(waves,lambda f:boat_pose(f,False))


def build(ctx):
    if ctx.shot!='taio' or not ctx.visible(1945):
        return
    mats = materials(ctx)
    mudflats(ctx,mats)
    hillside(ctx)
    if ctx.visible(2005):
        housing(ctx,mats)
    if ctx.visible(2026):
        old.bridge(ctx)
    if ctx.visible(2022):
        boat(ctx)
