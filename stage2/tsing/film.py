"""Ma Wan Channel at dusk. Distances in metres."""
from copy import copy
from itertools import pairwise
from math import atan2, cos, sin, pi, hypot, tan, radians
from random import Random
from types import SimpleNamespace
import bpy
import numpy as np
from geometry import ROOT, link
from look import G, atmosphere, material, rgb
from shots.tsing.model import Alignment, CAST, DATA, build as build_site, profile, sweep, terrain

ONE=1,1,1
sides=-1,1

def camera(c):
    h=112+18*c.u
    a=radians(218)
    return (-8606.,7245.,h),(-8606+1000*sin(a),7245+1000*cos(a),h-1000*tan(radians(4.5))),22.5

def seconds(f):
    return (f-6630.5)/60

def finish(c,name,paint,rough,metal=0,glow=0):
    m=bpy.data.materials.new('Ma Wan · '+name)
    m.use_nodes=True
    g=G(m)
    p=g.t.nodes['Principled BSDF']
    def put(key,value): g.feed(value,p.inputs[key])
    col=rgb(paint)
    m.diffuse_color=col
    put('Metallic',metal)
    put('Roughness',rough)
    put('Base Color',col)
    if glow:
        put('Emission Color',col)
        put('Emission Strength',glow)
    else:
        cement=name in ('cast','base')
        low,strength,depth=(.62,.32,.025) if cement else (
            (.48,.54,.82) if name.startswith('Foliage') else (.78,.12,.008))
        pos=g.node('TexCoord').outputs['Object']
        n=g.noise(pos,.38 if cement else 1.5,4)
        def shade(k): return tuple(x*k for x in col[:3])+(1,)
        base=g.mix(shade(low),shade(1.35),n)
        if cement:
            streak=g.node('VectorMath')
            streak.operation='MULTIPLY'
            g.feed(pos,streak.inputs[0])
            g.feed((1.2,1.2,.067),streak.inputs[1])
            runs=g.noise(streak.outputs[0],1.4,4)
            tint=g.ramp(runs,[(.24,'4a463f'),(.48,'efe9df'),(.76,'ffffff')])
            base=g.mix(base,tint,.58,'MULTIPLY')
            wear=g.fn('MAXIMUM',0,g.fn('SUBTRACT',.46,g.noise(pos,.051,4)))
            base=g.mix(base,rgb('766859'),g.fn('MULTIPLY',wear,1.08))
        put('Base Color',base)
        put('Roughness',g.fn('ADD',rough-.11,g.fn('MULTIPLY',n,.22)))
        bump=g.node('Bump')
        g.feed(strength,bump.inputs['Strength'])
        g.feed(depth,bump.inputs['Distance'])
        g.feed(g.noise(pos,5.5 if cement else 1),bump.inputs['Height'])
        put('Normal',bump.outputs[0])
    atmosphere(c,g,p)
    return m

def collect(c):
    b=copy(c)
    b.parts={}
    return b

def solid(c,b,name,bevel=0,segments=1):
    mesh=bpy.data.meshes.new(name)
    verts,faces,slots=[],[],[]
    for key,(v,f) in b.parts.items():
        start=len(verts)
        verts.extend(v)
        faces.extend(tuple(i+start for i in face) for face in f)
        slots.extend([len(mesh.materials)]*len(f))
        mesh.materials.append(material(c,key))
    mesh.from_pydata(verts,[],faces)
    mesh.polygons.foreach_set('material_index',np.asarray(slots,'i'))
    mesh.update()
    obj=link(name,mesh)
    if bevel:
        mod=obj.modifiers.new('Rolled or cast edge','BEVEL')
        mod.limit_method='ANGLE'
        mod.angle_limit=.54
        mod.width=bevel
        mod.segments=segments
        mod.harden_normals=True
    return obj

def bridge(c,m):
    core=collect(c)
    b=copy(c)
    # The site model marks the heavy castings with the TMB prefix.
    coatings={'luminaire':m.road,'beacon':m.red,'main cable':m.wire,'hanger':m.wire,
              'taper fairing':m.steel,'stainless lip':m.steel,'cable band':m.steel}
    def dispatch(name,v,f,paint):
        if name.startswith('TMB |'):
            core.mesh(name,v,f,m.cast if paint==CAST else m.base)
        else:
            c.mesh(name,v,f,coatings.get(name,paint))
    b.mesh=dispatch
    build_site(b)
    solid(c,core,'Tsing Ma | chamfered towers, pylons and anchorages',.16,3)
    p=Alignment(c,'tmb')
    box=p.box
    for s in sides:
        v=s*13.35
        for i in range(60):
            u=36*i-1156.5
            z=profile(u)
            p.rod('column',(u,v,z),(u,v,z+10.4),.119,6,m.steel,.084)
            p.rod('arm',(u,v,z+10.34),(u,v-s*1.9,z+11.2),.089,5,m.steel)
            box('shade',u,v-s*2.02,z+11.38,.56,1.19,.1,m.steel)
            box('lens',u,v-s*2.02,z+11.18,.48,1.06,.28,m.road)
    def width(z): return 18-(z-8.5)*9/192.3
    for u in (-688.5,688.5):
        for v in (-20,20):
            for j in range(1,47):
                h=6.25+4.15*j
                p.pier('joint',u,v,[(z,width(h)+.096,6.072,2.95) for z in (h,h+.1)],'#8d877c',6)
            for z in (107.3,151.9,192):
                box('hatch',u+width(z)/2,v,z+.6,.23,1.32,2.34,'#817d75')
                box('lamp',u+3.2,v*.72,z+5.1,.46,.49,.35,m.amber)
            box('light',u+2.3,v,208.6,.8,.8,.72,m.red)
        for z in (33,107.3,151.9,192):
            for v in (-13,13):
                box('beacon',u+3,v,z+4.9,.5,.48,.42,m.amber)
        for v in (-13.2,13.2):
            for t in (u-12,u+12):
                box('joint',t,v*.58,profile(t)+.026,.36,11.7,.06,'#353638')
    for s in sides:
        for i in range(-64,54):
            if abs(i)==38: continue  # tower stations
            u=i*18
            z=profile(u)
            for t in range(u,u+18,3):
                box('post',t,s*13.15,profile(t)+1.11,.13,.15,.45,m.steel)
            if not i%2:
                box('reflector',u,s*13.26,z+1.3,.28,.18,.23,m.amber)
            if -57<=i<38:
                for j in sides:
                    p.rod('thimble',(u+j*.37,18*s,z-2.22),(u,18*s,z+.9),.079,6,m.steel)
    for year,((x,y),(a,d)) in DATA['strip']:
        if not c.visible(year): continue
        dx,dy=(a-x)/3800,(d-y)/3800
        for n in range(-12,64):
            for v in (-29,29):
                c.sphere('runway',(a-dx*n*60-dy*v,d-dy*n*60+dx*v,9.2),
                         (1.25,1.25,.66),m.air if n>=0 else m.amber,6)
    for road in DATA['hzmb'][::2]:
        for (x,y),(a,d) in pairwise(road):
            length=hypot(a-x,d-y)
            for u in np.arange(0,length,88)/length:
                t=x+u*(a-x)
                c.box('lamp',(t,y+u*(d-y),25+11*max(0,1-abs(t+29000)/2200)),(1.5,1.5,.85),m.amber)
    return p

# Most deck and body parts are centred across their vehicle.
def blocks(b):
    def box(x,z,l,w,h,paint,y=0):
        b.box('',(x,y,z),(l,w,h),paint)
    return box

def vehicle(c,m,rng,idx,kind):
    b=collect(c)
    box=blocks(b)
    pick=rng.choice
    paint=pick(('#9aabb2','#bcb9b0','#dcdad4','#394551','#22343d','#773d34','#626b6a','#7e8483'))
    L,W={'car':(4.6,1.83),'coach':(11.8,2.53),'truck':(13.1,2.52)}[kind]
    box(0,.66,L,W,.77,paint)
    if kind=='car':
        box(-.21,1.18,L*.61,W*.9,.47,m.glass)
        box(-.2,1.448,L*.51,W*.84,.13,paint)
        box(.13,1.24,.13,W*.92,.47,paint)
    elif kind=='truck':
        box(L*.41,1.9,L*.18,W,2.56,'#d8d8d2')
        box(L*.43,2.56,L*.146,W+.014,.88,m.glass)
        box(-L*.105,2.49,L*.785,W,2.98,pick(('#9a5842','#8b9291','#485c70','#576d5d','#cdb589')))
    else:
        box(0,2.14,L,W,3.65,pick(('#b99c67','#c4b592','#a14936')))
        for z in (1.62,3.18):
            box(0,z,L+.02,W+.03,.96,m.glass)
        box(0,4.06,L-.16,W-.07,.18,'#d6cfbc')
        box(-2,4.23,2.1,1.6,.28,paint)
    r=.32 if kind=='car' else .49
    for s in sides:
        for x in (-L*.31,L*.31):
            b.cyl('tyre',(x,s*W/2,r),(x,s*(W/2-.31),r),r,'#232529',8)
        for d,light in ((1,m.head),(-1,m.red)):
            box(d*(L/2+.02),.68,.11,.34,.22,light,.38*s*W)
    return solid(c,b,f'Route 8 | {kind}{idx}',.055)

def traffic(c,p,m):
    rng=Random(198004)
    uniform=rng.uniform
    count=0
    for s in sides:
        for lane in range(3):
            speed=s*(25.9-3.6*lane+uniform(-.8,.8))
            v=s*(4.17+3.38*lane)
            x=-1090+uniform(20,110)
            end=min(878,963-abs(speed)*3.5)
            def path(f):
                u=x+speed*seconds(f)
                slope=s*(2-8*u/688.5)/688.5
                return p(u,v,profile(u)+.045),(0,-slope,p.a+(pi if s<0 else 0)),ONE
            while x<end:
                q=rng.random()
                kind='car' if not lane or q<.66 else 'truck' if q<.9 else 'coach'
                c.key_object(vehicle(c,m,rng,count,kind),path)
                count+=1
                x+=uniform(51,161) if lane else uniform(82,184)
    c.stats['tsing_vehicles']=count

def vessel(c,p,m,idx,station,offset,L,B,speed,turn,cargo):
    b=collect(c)
    rng=Random(2530+idx)
    H=4.5 if cargo else 1.62
    box=blocks(b)
    def pole(a,d,r,paint): b.cyl('mast',a,d,r,paint,7)
    section=((-.69,-.7),(.69,-.7),(.91,-.13),(1,.86),(.96,1),(-.96,1),(-1,.86),(-.91,-.13))
    hull=[[(x*L,.5*B*w*t,H*(z+dh*max(0,z))) for t,z in section]
          for x,w,dh in [(-.499,.73,.07),(-.465,.95,0),(-.34,1,0),(.23,1,0),
                         (.34,.84,.06),(.44,.54,.18),(.49,.2,.32),(.5,.028,.38)]]
    sweep(b,'hull',hull,'#263b48' if cargo else '#e3dbcc')
    for s in sides:
        for band,color in ((3,'#985041' if cargo else '#20405b'),(4,'#e6d6b5')):
            b.line('sheer',[r[band if s>0 else 9-band] for r in hull],.14 if cargo else .081,color)
    if cargo:
        colors=('#a05441','#adada0','#35646a','#516784','#bea461','#7e493c','#8c3c31')
        for k in range(5):
            x=(-.233+k*.126)*L
            for j in range(-2,3):
                y=j*2.58
                for level in range(rng.randint(1,3)):
                    h=H+1.29+level*2.61
                    box(x,h,L*.118,2.42,2.54,rng.choice(colors),y)
                    if abs(j)==2:
                        for s in sides:
                            box(x+.055*L*s,h,.13,.14,2.5,'#716963',y+.595*j)
        aft=-L*.383
        box(aft,H+3.1,.102*L,.73*B,6.2,'#e4ddcb')
        box(aft,H+6.92,.107*L,.97*B,1.5,m.glass)
        box(aft,H+7.87,.114*L,B,.46,'#d2c8b0')
        box(-.462*L,H+4.8,3.2,.28*B,9.6,'#a26e45')
        box(-.462*L,H+9.94,3.2,.28*B,.75,'#29363b')
        for s in sides:
            box(aft,H+5,4.9,1.9,1.1,'#c36329',s*.45*B)
        for x in (aft,.411*L):
            pole((x,0,H),(x,0,H+14),.17,'#aaa393')
            pole((x,-2.3,H+12),(x,2.3,H+12),.12,'#c9c9be')
            box(x,H+14,.42,.42,.51,m.head)
    else:
        box(-.04*L,H+.75,.56*L,.75*B,1.5,m.glass)
        box(-.04*L,H+1.64,.59*L,.81*B,.32,'#c7c8b9')
        box(.08*L,H+2.3,.24*L,.53*B,1.15,m.glass)
        box(.08*L,H+2.95,.27*L,.59*B,.21,'#f1e9db')
        pole((.05*L,0,H+3),(.05*L,0,H+5.3),.09,'#908a7b')
        for t in range(6):
            box((-.285+.094*t)*L,H+.7,.12,.77*B,1.5,'#d7d4c7')
        for s in sides:
            box(.1*L,H+2.8,.25,.25,.22,m.red if s>0 else m.green,s*.29*B)
    craft=solid(c,b,f'Shipping | {idx}',.08,2)

    # Keep the wake at sea level as the hull rolls.
    foam=collect(c)
    uniform=rng.uniform
    tail=min(135,speed*12)
    for s in sides:
        for lane in range(4):
            v,quads=[],[]
            for j in range(58):
                t=j/57
                x=L*.37-t*(.95*L+tail)
                y=s*(B*.44+(L*.37-x)*(.065+.047*lane)+uniform(-.35,.35))
                dy=(1-t)**.84*uniform(.14,1.2)
                h=uniform(.034,.13)
                v.extend([(x,y-dy,h),(x,y+dy,h)])
                if j and rng.random()>.08+t*.35:
                    i=2*j
                    quads.append((i-2,i-1,i+1,i))
            foam.mesh('wake',v,quads,m.wash if lane else m.foam)
    wash=solid(c,foam,f'Wake | {idx}')
    def motion(f,hull=True):
        t=seconds(f)
        x,y,z=p(station+speed*t*cos(turn),offset+speed*t*sin(turn),c.sea)
        yaw=p.a+turn
        if not hull: return (x,y,z),(0,0,yaw),ONE
        w=.85*t+idx
        return (x,y,z+.087*sin(w)),(.012*sin(w*1.12),.004*cos(w),yaw),ONE
    c.key_object(craft,motion)
    c.key_object(wash,lambda f:motion(f,False))

def jet(c,m):
    b=collect(c)
    (ax,ay),(x,y)=DATA['strip'][0][1]
    yaw=atan2(ay-y,ax-x)
    b.sphere('fuselage',(0,0,0),(33,3.3,3.2),'#c9c7bb',18)
    for s in sides:
        b.poly('wing',[(5,0),(-8,31*s),(-12,31*s),(-5,0)],-.8,.24,'#bdc3c2')
        b.poly('tail',[(-21,0),(-28,13*s),(-31,13*s),(-26,0)],2,2.7,'#abb3b3')
        b.cyl('engine',(5,s*10,-2),(-2,s*10,-2),1.7,'#838681',12)
        b.sphere('light',(-9,31*s,0),(.6,.6,.5),m.red if s>0 else m.green,8)
    b.mesh('fin',[(u,v,h) for v in (-.3,.3) for u,h in ((-20,1),(-28,12),(-32,12),(-31,1))],
           [(0,1,2,3),(7,6,5,4),(0,4,5,1),(2,6,7,3),(3,7,4,0),(1,5,6,2)],'#435951')
    def path(f):
        d=8400-74*(f-6630.5)/60
        return (x-d*cos(yaw),y-d*sin(yaw),25+d*tan(radians(3))),(0,-.036,yaw),ONE
    c.key_object(solid(c,b,'Chek Lap Kok | approach',.16),path)

def vegetation(c):
    rng=Random(7951)
    uniform=rng.uniform
    leaves=[finish(c,f'Foliage {i}',col,.87) for i,col in enumerate(
        ('434f34','66733a','2c4934','535b32','405531','6f7041'))]
    bark=finish(c,'Bark','594a37',.87)
    shore_x,shore_y=np.array(DATA['shore']).T
    def shore(y): return np.interp(y,shore_y,shore_x)
    roads=[edge for road in DATA['access'] for edge in pairwise(road)]
    def clear(x,y):
        for (a,b),(d,e) in roads:
            u,v=d-a,e-b
            t=max(0,min(1,((x-a)*u+(y-b)*v)/(u*u+v*v)))
            if hypot(x-a-u*t,y-b-v*t)<7: return False
        return True

    def canopy(x,y,h,r,n=9):
        rot=rng.random()*6.28
        shape=uniform(.65,1.33)
        verts=[(x,y,h-.37*r)]
        faces=[]
        for i,(alt,rad) in enumerate(((.1,.93),(.57,.76))):
            for j in range(n):
                a=j*2*pi/n+rot+i*.25
                u=r*rad*uniform(.73,1.29)
                verts.append((x+u*cos(a),y+u*sin(a)*shape,h+r*(alt+uniform(-.18,.18))))
        verts.append((x+.18*r*cos(rot),y+.15*r*sin(rot),h+.91*r))
        for a in range(1,n+1):
            d=a%n+1
            faces.extend([(0,d,a),(a,d,d+n,a+n),(a+n,d+n,2*n+1)])
        b.mesh('canopy',verts,faces,rng.choice(leaves))

    def tree(x,y,h,r,phase=None):
        if phase is None:
            b.cyl('trunk',(x,y,4.1),(x+.18,y-.08,h+.26*r),max(.08,r*.076),bark,6,.1)
            phase,n,spread,up,size=0,7,.58,(-.29,.52),(.45,.84)
        else:
            b.cyl('trunk',(x,y,3.9),(x+.28,y-.24,h+.23*r),r*.072,bark,6,.095)
            n,spread,up,size=8,.55,(-.32,.55),(.44,.83)
        for j in range(n):
            a=j*2.4+phase
            canopy(x+.58*r*cos(a),y+spread*r*sin(a),h+uniform(*up)*r,r*uniform(*size))

    def grove(name):
        faces=solid(c,b,name).data.polygons
        faces.foreach_set('use_smooth',np.ones(len(faces),bool))
        return len(faces)

    b=collect(c)
    for _ in range(420):
        y=uniform(6585,6990)
        x=shore(y)+uniform(22,64)
        if x>-8580 or 6715<y<6810 or not clear(x,y): continue
        r=uniform(.8,3.6)
        if rng.random()<.3: r*=1.32
        tree(x,y,5+r*1.1,r)

    dem=np.load(ROOT/'assets/terrain/dem.npz')['z']
    for _ in range(7600):
        x,y=uniform(-12700,-10175),uniform(4820,6410)
        h=float(dem[round((y+17000)/10),round((x+35000)/10)])
        if h<12 or h>180 or abs(y-6559.85-(x+9323.5)*.30)<41: continue
        if abs(y-5790-(x+11232)*.70)<46: continue
        if (sin(x*.037)+cos(y*.065))*1.3+rng.random()<-1: continue
        r=uniform(3,7)
        canopy(x,y,h+.16*r,r,6)
    total=grove('Ma Wan | exposed broadleaf and scrub')

    b=collect(c)
    rng.seed(71684)
    for gx,gy,radius,count in [(-8615,6863,17,25),(-8595,6898,21,32),
        (-8641,6926,27,42),(-8615,6982,35,74),(-8673,6962,22,32),
        (-8623,6821,9,11),(-8593,6850,16,19),(-8647,7040,14,18)]:
        for j in range(count):
            phase=uniform(0,2*pi)
            d=radius*rng.random()**.5
            x,y=gx+d*cos(phase),gy+d*sin(phase)
            if x<shore(y)+20 or x>-8565 or not clear(x,y): continue
            if abs(x+8664)<29 and y<6816: continue
            r=uniform(1,3.75) if j%5 else uniform(3.4,5.2)
            tree(x,y,5+r*uniform(.85,1.48),r,phase)
    c.stats['tsing_canopy_faces']=total+grove('Tsing Yi | apron shrub groups')

    for _ in range(510):
        y=uniform(6784,7010)
        d=uniform(-1.15,6)
        r=uniform(.35,.90)
        c.sphere('stone',(float(shore(y))+d,y,1.19+.49*d),(r,r*.82,.6*r),
                 rng.choice(('#645b50','#897869','#827569')),6)
    b=collect(c)
    for _ in range(9):
        center=uniform(6790,7000)
        for j in range(13):
            y=center+uniform(-6,6)
            x=float(shore(y))+uniform(15.5,19)
            if clear(x,y): canopy(x,y,5.35,uniform(.61,1.46))
    if b.parts: grove('Tsing Yi | verge')

def build(c):
    if not c.visible(1997): return
    m=SimpleNamespace()
    for name,*args in [
        ('cast','d2ccbb',.78),('base','b8b0a3',.84),('steel','b7b9b8',.33,.84),
        ('wire','999991',.46,.39),('glass','273943',.22,.36),
        ('head','ffe1b1',.26,0,5.2),('red','ff4930',.29,0,4.6),('green','69c591',.28,0,3.4),
        ('air','fff0bb',.36,0,16),('amber','ffbf69',.26,0,6),
        ('foam','b9c7c5',.64),('wash','788f8b',.43)]:
        setattr(m,name,finish(c,name,*args))
    m.road=finish(c,'Deck lamps','ffcf91',.35,0,9)
    power=m.road.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    @c.on_frame
    def settle(ctx):
        u=max(0,min(1,(3-ctx.alt)/3))
        power.default_value=9+21*u*u*(3-2*u)
    settle(c)
    p=bridge(c,m)
    traffic(c,p,m)
    vessel(c,p,m,1,230,233,103,17,5.35,1.50,True)
    vessel(c,p,m,2,493,190,23,6,10.1,-1.48,False)
    vessel(c,p,m,3,15,-1350,136,19,4.1,1.37,True)
    if c.visible(1998): jet(c,m)
    vegetation(c)
