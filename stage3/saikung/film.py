"""Po Pin Chau coast. Static geology, vegetation and East Dam with analytic surf.
All coordinates are local metres in HK80. See shots/saikung for the survey.
"""
import math
from math import sin, cos, pi, tau, floor, hypot, sqrt
import numpy as np
from random import Random
from shots.saikung import model as survey
from shots.saikung.model import camera, terrain
from geometry import direct
import bpy
from look import G, rgb, atmosphere, material

def planar(g,p,scale,origin=(22060.,7410.,0.)):
    n=g.node('VectorMath'); n.operation='SUBTRACT'; g.feed(p,n.inputs[0]); g.feed(origin,n.inputs[1])
    m=g.node('VectorMath');m.operation='MULTIPLY';g.feed(n.outputs[0],m.inputs[0]);g.feed(scale,m.inputs[1])
    return m.outputs[0]

def coastal(ctx,name):
    m=bpy.data.materials.new('Sai Kung | '+name);m.use_nodes=True
    g=G(m);bs=m.node_tree.nodes.get('Principled BSDF')
    atmosphere(ctx,g,bs)
    return m,g,bs

def stone(ctx,name,tone,manmade=False):
    m,g,p=coastal(ctx,name)
    geo=g.node('NewGeometry')
    pos=geo.outputs['Position']
    q=planar(g,pos,(1.,1.,1.))
    n=g.node('SeparateXYZ');g.feed(q,n.inputs[0]);x,y,z=n.outputs
    broad=g.noise(planar(g,pos,(1.,1.,.41)),.46,4)
    streak=g.noise(planar(g,pos,(2.4,1.85,.48)),1.92,5,.64)
    flakes=g.noise(planar(g,pos,(.78,1.1,1.7)),7.6,4,.61)
    fine=g.noise(q,34.,2)
    def mul(x,y):return g.fn('MULTIPLY',x,y)
    def add(x,y):return g.fn('ADD',x,y)
    def sub(x,y):return g.fn('SUBTRACT',x,y)
    def clamp(x):return g.fn('MINIMUM',1.,g.fn('MAXIMUM',0.,x))
    texture=add(mul(broad,.34),add(mul(streak,.31),mul(flakes,.35)))
    color=rgb(tone)
    def shade(a):return tuple(i*a for i in color[:3])+(1.,)
    dry=g.mix(shade(.25),shade(1.40),clamp(mul(sub(texture,.34),3.1)))
    # Natural rock is flecked and stained along the joints. Cross joints
    # come from local geometric damage, with no periodic painted stratigraphy.
    if not manmade:
        field=g.noise(planar(g,pos,(.85,1.3,.8)),.078,5,.62)
        band=clamp(mul(sub(field,.39),4.1))
        dry=g.mix(dry,g.mix(shade(.095),shade(1.57),band),.53)
        grain=g.noise(planar(g,pos,(4.25,3.4,.24)),1.1,4,.63)
        fracture=clamp(mul(sub(.379,add(mul(grain,.65),mul(streak,.35))),13.5))
        dry=g.mix(dry,rgb('3e3025'),mul(fracture,.68))
        patina=clamp(mul(sub(add(mul(grain,.78),mul(flakes,.22)),.605),9.8))
        dry=g.mix(dry,rgb('c8b6a3'),mul(patina,.27))
        dry=g.mix(dry,rgb('926340'),mul(clamp(mul(sub(streak,.56),6.)),.48))
        dry=g.mix(dry,rgb('5a5943'),mul(clamp(mul(sub(broad,.63),5.5)),.62))
    else:
        dry=g.mix(dry,rgb('52483b'),mul(clamp(mul(sub(streak,.53),6.5)),.4))
    wet=clamp(mul(sub(add(2.08,add(mul(broad,1.63),mul(flakes,.52))),z),1.64))
    seaweed=g.mix(rgb('191c19'),rgb('594d3e'),flakes)
    damp=g.mix(dry,seaweed,.8)
    g.feed(g.mix(dry,damp,wet),p.inputs['Base Color'])
    g.feed(sub(.81,mul(wet,.57)),p.inputs['Roughness'])
    last=None
    if not manmade:
        hr=g.node('Bump');hr.inputs['Strength'].default_value=.67;hr.inputs['Distance'].default_value=.049
        g.feed(sub(.98,mul(fracture,.68)),hr.inputs['Height'])
        last=hr.outputs['Normal']
    if manmade:
        b=g.node('Bevel');b.samples=2;b.inputs['Radius'].default_value=.045;last=b.outputs[0]
    for h,strength,distance in ((add(mul(flakes,.54),mul(streak,.46)),.86,.095 if not manmade else .035),(fine,.60,.007)):
        b=g.node('Bump');b.inputs['Strength'].default_value=strength;b.inputs['Distance'].default_value=distance
        g.feed(h,b.inputs['Height'])
        if last is not None:g.feed(last,b.inputs['Normal'])
        last=b.outputs[0]
    g.feed(last,p.inputs['Normal'])
    return m

class Batch:
    def __init__(self):
        self.vertices=[];self.indices=[];self.slots=[];self.counts=[]
    def face(self,idx,slot):
        self.indices.extend(idx);self.slots.append(slot);self.counts.append(len(idx))
    def sweep(self,rings,slot,top=None):
        n=len(rings[0]);off=len(self.vertices);f=self.face
        self.vertices.extend(rings[0]);f(tuple(range(off+n-1,off-1,-1)),slot)
        for k,ring in enumerate(rings[1:]):
            self.vertices.extend(ring)
            for j in range(n):
                a=off+j;b=off+(j+1)%n
                f((a,b,b+n,a+n),slot)
            off+=n
        f(tuple(range(off,off+n)),slot if top is None else top)
    def submit(self,name,mats):
        if self.slots:
            ob=direct('Sai Kung | '+name,self.vertices,self.indices,self.counts,mats,self.slots)
            ob['coastal_faces']=len(self.slots)
            self.vertices.clear();self.indices.clear();self.slots.clear();self.counts.clear()
            return ob

SHORE=np.asarray(survey.A['shore'])
def edge(x):
    return np.interp(x,SHORE[:,0],SHORE[:,1])

def prism(b,r,x,y,z0,z1,rad,close):
    """A bounded six-facet cross-section carried by a gently tilted joint set.

    Bend and fracture elevations are estimated within the surveyed rock face.
    The short transverse notches are local damage, not complete rings.
    """
    xx=x-22055.
    yy=y-7405.
    bank=.105*xx+.073*yy
    yaw=pi/6-.11+.105*sin(.139*xx-.067*yy)+r.uniform(-.065,.065)
    hexagon=[]
    for j in range(6):
        a=yaw+j*tau/6+r.uniform(-.045,.045)
        d=rad*r.uniform(.950,1.046)
        hexagon.append((d*cos(a),d*sin(a)))
    if close:
        # Tiny bevels leave broad, sharply turning flats between paired edges.
        section=[]
        for j,(u,v) in enumerate(hexagon):
            for direction in (-1,1):
                s=r.uniform(.024,.073)
                uu,vv=hexagon[(j+direction)%6]
                section.append((u+s*(uu-u),v+s*(vv-v)))
    else:
        section=hexagon
    palette=(0,0,1,2,2,3,3,7) if sin(bank*1.4)<.73 else (0,3,3,4,7)
    slot=r.choice(palette)
    # Rotation of each joint set changes across the promontory. Gentle curvature
    # increases gradually with height, without a periodic swell of the body.
    lean_x=-.052+.026*sin(bank-.8)
    lean_y=-.040+.019*sin(bank+.44)
    curvature=.45+.42*sin(.090*xx+.054*yy+.8)
    shift=r.uniform(-.022,.022)
    def center(z):
        q=max(0.,z-2.)
        arc=q*q/(q+13.)
        return (x+lean_x*z-.061*curvature*arc+shift*q*.19,
                y+lean_y*z-.076*curvature*arc+shift*q*.13)
    # A fractured cap tilted seaward exposes hexagonal ends even from a low eye.
    slope=r.uniform(.39,.91) if z1<8. or r.random()<.43 else r.uniform(.02,.38)
    az=r.uniform(-.69,.29)
    qx=-slope*cos(az)
    qy=-slope*sin(az)
    chip=r.randrange(6)
    chipped=r.uniform(.07,.25) if r.random()<.68 else .029
    tilt=[qx*u+qy*v+r.uniform(-.018,.018) for u,v in section]
    chip_h=r.uniform(.06,.20)
    # Six uninterrupted arrises on ordinary levels. The shape along each
    # arris stays correlated, instead of drawing a new random radius per ring.
    phases=[r.uniform(0.,tau) for j in range(6)]
    def layer(z,top=0,notch=None):
        result=[]
        for i,(u,v) in enumerate(section):
            j=i//2 if close else i
            cut=0.
            dz=0.
            if top:
                dz=tilt[i]-(chip_h if j==chip else 0.)
                if top==2:cut=(.018 if not close else .045)+(chipped if j==chip else 0.)
            elif notch:
                site,depth,offset,lip=notch
                dist=min((site-j)%6,(j-site)%6)
                influence=1. if dist==0 else .43 if dist==1 else 0.
                cut=depth*influence
                dz=(.24*u-.16*v)+offset*(1.1-influence)+lip*(.32+influence)
            px,py=center(z+dz)
            width=1.-cut+.010*sin(.37*z+phases[j])+.005*sin(.78*z+xx)
            result.append((px+width*u,py+width*v,z+dz))
        return result
    levels=[layer(z0)]
    cursor=z0
    def fill(limit):
        nonlocal cursor
        count=max(1,math.ceil((limit-cursor)/(3.2 if close else 4.8)))
        for j in range(1,count):
            levels.append(layer(cursor+(limit-cursor)*j/count))
    if close:
        z=z0+r.uniform(1.6,4.9)
        while z<z1-1.65:
            fill(z-.17)
            # Narrow individual inward fractures, ending within adjacent facets.
            site=r.choice((0,0,1,4,5,5))
            depth=r.uniform(.093,.29)
            offset=r.uniform(-.16,.16)
            for lip,frac in ((-.093,0.),(0.,depth),(.065,.015)):
                levels.append(layer(z,notch=(site,frac,offset,lip)))
            cursor=z+.17
            z+=r.uniform(3.1,7.2)
    fill(z1-.88)
    if close:
        levels.append(layer(z1-r.uniform(.065,.137),1))
    levels.append(layer(z1,2))
    b.sweep(levels,slot,r.choice((0,1,2,5)) if z1>3.0 else 6)

def lump(b,r,x,y,z,radius,h,slot,near):
    count=r.choice((5,6,7)) if near else 5
    yaw=r.uniform(-pi,pi)
    a,bx=cos(yaw),sin(yaw)
    points=[]
    for j in range(count):
        phi=tau*(j+r.uniform(-.19,.19))/count
        u=radius*cos(phi)*r.uniform(.82,1.15);v=radius*sin(phi)*r.uniform(.6,.99)
        points.append((a*u-bx*v,bx*u+a*v))
    tilt=r.uniform(-.49,.33)
    lean=r.uniform(-.32,.45)
    rings=[]
    for t,s in ((-.85,.71),(.07,1.),(.76,.76),(1.,.46)) if near else ((-.92,.68),(.05,1.),(.77,.68)):
        vs=[]
        for u,v in points:
            d=s*r.uniform(.85,1.07)
            vs.append((x+u*d+lean*t*h,y+v*d,z+t*h+d*(tilt*u+.19*v)+h*r.uniform(-.15,.14)))
        rings.append(vs)
    b.sweep(rings,slot)

def cliff(ctx):
    r=Random(781003)
    b=Batch()
    mats=[stone(ctx,'Rhyolite '+str(i),tone) for i,tone in enumerate(
        ['b0957b','c4aa8c','c1ab91','a48b73','816750','d2b793','776250','906953','655341'])]
    step=1.265
    X,Y=np.meshgrid(np.arange(21925,22111,step),np.arange(7354,7481,step*sqrt(.75)))
    X[1::2]+=.5*step
    D=edge(X)-Y
    mask=(D>=-1)&(D<28)
    X,Y,D=X[mask],Y[mask],D[mask]
    orig=ctx.dem
    H=survey.sample(orig,(X+35000)*.2,(Y+17000)*.2)
    for x,y,d,h in zip(X.tolist(),Y.tolist(),D.tolist(),H.tolist()):
        if h<1.32:continue
        ripple=.79*sin(.32*x+.067*y)+.51*sin(.8*x+.43*y)
        band=d+ripple
        rift=6.75+1.7*sin(x*.214)+.72*sin(.4*x)
        if band<rift:
            ht=1.28+.31*d+1.2*sin(x*.41+.10*y)+.51*sin(x*.88+.17*y)+r.uniform(-.69,.93)
            if ht<1.28:continue
        else:
            rise=6.6+1.57*sin(x*.15+.46*y)+.57*sin(.95*x)
            ht=h+rise*max(0.,min(1.,(24.-d)/9.))+r.uniform(-1.9,1.28)+1.26*sin(x*.45+y*.16)
            if d>23:ht-=.4*(d-23.)
        # Staggered tide-cut benches, primarily in the two rows at the cliff toe.
        # Groups of shorter columns precede the taller main shafts. The upper
        # edge still follows the measured ground, including its inland slope.
        bench=band-rift
        if x>21995 and -2.6<bench<2.8:
            stepfield=sin(.45*(x-22040)+.27*(y-7410))+.54*sin(.91*x+.19*y)
            if bench<0:
                ht=max(ht,3.0+1.42*(bench+2.6)/2.6+.88*stepfield+r.uniform(-.41,.44))
            elif bench<1.7+.70*stepfield:
                ht=min(ht,4.83+1.42*bench+1.15*stepfield+r.uniform(-.85,.86))
        # Preserve the headland's surveyed profile and recess the splash rim.
        z0=-1.8 if d<10 else max(-1.8,h-8.)
        close=(x>22004 and d<18)
        if ht-z0<.85:continue
        if close and ht-z0<1.51:continue
        prism(b,r,x+r.uniform(-.059,.059),y+r.uniform(-.059,.059),z0,ht,step*(.546 if close else .57),close)
    shafts=b.submit('Six-sided jointed rhyolite',mats)
    ctx.stats['saikung_shafts']=shafts['coastal_faces']
    # Smaller eroded blocks, nested in irregular clusters rather than an even berm.
    for i in range(515):
        x=r.uniform(21970,22110); y=float(edge(x))+r.uniform(-5.5,1.6)
        hm=r.uniform(.43,1.15)
        for j in range(r.randrange(3,11)):
            xp=x+r.gauss(0,1.09);yp=y+r.gauss(0,.8)
            size=hm*(r.uniform(.43,1.) if j<2 else r.uniform(.12,.46))
            ground=ctx.z(xp,yp)
            z=1.14+.14*size if ground<2.6 else ground-.74*size
            if z>4.5:continue
            lump(b,r,xp,yp,z,size,size*r.uniform(.23,1.15),r.choice([2,3,4,6,7]),xp>21996)
    for i in range(110):
        x=r.uniform(22008,22096)
        y=float(edge(x))+r.uniform(.35,3.65)
        if r.random()<.3:
            # Fallen jointed pieces expose their true six-sided ends towards camera.
            z=r.uniform(1.13,1.62);rad=r.uniform(.27,.64)
            axis=r.uniform(-.92,-.24)
            u,v=cos(axis),sin(axis)
            bank=r.uniform(.32,.69)
            tilt=sqrt(1-bank*bank)
            poly=[]
            for j in range(6):
                t=pi/6+j*pi/3
                p=rad*cos(t);q=rad*sin(t)
                poly.append((-v*p-u*bank*q,u*p-v*bank*q,tilt*q))
            rings=[]
            for shift,sz in ((-1.25,.93),(-.21,1.02),(.42,1.),(.49,.87)):
                rings.append([(x+u*tilt*shift+dx*sz,y+v*tilt*shift+dy*sz,z+bank*shift+dz*sz)
                              for dx,dy,dz in poly])
            b.sweep(rings,r.randrange(4),r.choice((1,2,5)))
    for j in range(5):
        for i in range(110):
            x=21888.+i*1.55+.76*(j%2);y=7874
            while y<7950 and ctx.z(x,y)<2.4:y+=1.5
            y+=j*1.32
            prism(b,r,x,y,-1.,max(2.,ctx.z(x,y)+r.uniform(.45,1.9)),.9,False)
    toe=b.submit('Tidal shelves and fallen pieces',mats)
    ctx.stats['saikung_scree']=toe['coastal_faces']

def surf(ctx):
    from stage2.water.film import height
    # A shallow moving lace of bubbles above the shared displaced water. The
    # ribbons follow the measured promontory, without introducing a second sea.
    foam,g,p=coastal(ctx,'Aerated water on the wash line')
    xyz=planar(g,g.node('NewGeometry').outputs['Position'],(1,1,1))
    noise=g.noise(xyz,5.2,3,.6)
    color=g.mix(rgb('669794'),rgb('f4fff7'),g.fn('MULTIPLY',noise,1.49))
    g.feed(color,p.inputs['Base Color']);p.inputs['Roughness'].default_value=.31
    b=g.node('Bump');b.inputs['Distance'].default_value=.042;b.inputs['Strength'].default_value=.76
    g.feed(noise,b.inputs['Height']);g.feed(b.outputs[0],p.inputs['Normal'])
    # Break up the sheets with porous edges and denser backscatter at the crests.
    attr=g.node('Attribute');attr.attribute_name='Surf'
    threshold=g.fn('SUBTRACT',noise,g.fn('MULTIPLY',.24,attr.outputs['Fac']))
    g.feed(g.ramp(threshold,[(.19,'ffffff'),(.30,'f8f8f8'),(.38,'eeeeee'),(.49,'000000')]),p.inputs['Alpha'])
    rng=np.random.default_rng(314398)
    ns=650;nv=23;nw=5
    x0=rng.uniform(21990.,22109.,(ns,1,1))
    s=np.linspace(-1.,1.,nv)[None,:,None]
    l=rng.uniform(.35,2.38,(ns,1,1))
    v=np.linspace(-1.,1.,nw)[None,None,:]
    along=x0+s*l
    across=(.025+rng.uniform(.13,.59,(ns,1,1)))*(1.03-s*s)*v
    off=rng.gamma(2.,.94,(ns,1,1))+.3
    x=(along+.57*across)
    y=edge(x0)-.63*s*l+off+across+.16*np.sin(4.*s+x0)+.035*rng.normal(size=x.shape)
    seed=rng.uniform(-.28,.28,(ns,1,1))
    radii=np.maximum(0.,1.-v*v)*(1-s*s)
    ids=np.arange(ns*nv*nw).reshape((ns,nv,nw))
    f=np.stack((ids[:,:-1,:-1],ids[:,1:,:-1],ids[:,1:,1:],ids[:,:-1,1:]),axis=-1)
    pos=np.stack((x,y,np.full_like(x,ctx.sea)),axis=-1).astype('f4')
    ob=direct('Sai Kung | Breaking swash',pos,f,4,[foam],smooth=True)
    ob.visible_shadow=False
    attr=ob.data.attributes.new('Surf','FLOAT','POINT')
    # Small ballistic droplets have a short life. Start and end submerged.
    N=1480
    center=rng.integers(0,ns,N)
    px=x0[center,0,0]+rng.normal(0,.32,N)
    py=edge(px)+rng.uniform(.35,1.7,N)
    ta=rng.uniform(0,tau,N);vv=rng.uniform(.45,1.65,N)
    grav=rng.uniform(1.9,4.4,N)
    phase=rng.uniform(.0,1.,N)
    size=rng.uniform(.006,.028,(N,1,1))
    axes=np.array([[-.82,0,0],[.82,0,0],[0,-.83,0],[0,.83,0],[0,0,1.4],[0,0,-1.4]],'f4')[None,:,:]*size
    idx=np.array([[0,2,4],[2,1,4],[1,3,4],[3,0,4],[2,0,5],[1,2,5],[3,1,5],[0,3,5]])[None,:,:]+(np.arange(N)*6)[:,None,None]
    bubbles=material(ctx,'#cbe0d8')
    sp=direct('Sai Kung | Wavelets against rhyolite',axes,idx,3,[bubbles],smooth=True)
    sp.visible_shadow=False
    ctx.stats['saikung_surf']=len(ob.data.polygons)+len(sp.data.polygons)
    def update(c):
        t=(c.frame-1)/60.
        ph=2.74*t+x0*.67+seed+.31*s+.22*np.sin(x0*1.1-t)
        pulse=.5+.5*np.cos(ph)
        xx=x-.48*np.sin(ph)+.09*np.cos(2.33*t+s*4+x0)
        yy=y-.43*np.sin(ph)+.12*np.sin(3.*t+s*3+x0)
        zz=height(xx,yy,t)+.019+.098*pulse*radii
        pos[...,0]=xx;pos[...,1]=yy;pos[...,2]=zz
        ob.data.vertices.foreach_set('co',pos.ravel())
        attr.data.foreach_set('value',np.asarray((.52+.66*pulse)*radii,dtype='f4').ravel())
        ob.data.update()
        travel=np.mod(t+phase*1.56,1.56)
        force=np.clip(.45+.72*np.cos(2.74*(t-travel)+px*.67),0.,1.)
        wx=px+travel*vv*np.cos(ta)
        wy=py+travel*vv*np.sin(ta)
        wz=height(wx,wy,t)-.115+travel*(grav*force-4.905*travel)
        centers=np.stack((wx,wy,np.maximum(wz,-.8)),axis=-1)
        sp.data.vertices.foreach_set('co',np.asarray(axes+centers[:,None,:],dtype='f4').ravel())
        sp.data.update()
    ctx.on_frame(update)

def civil(ctx):
    if not ctx.visible(survey.CLOSE):return
    class Surface:
        """Reuse the survey's curved road and slope, intercept coarse armor only."""
        def __init__(self):
            self.rand=Random(99498)
            self.tones=['#bd9679','#bf9372','#a5795d','#9d735b','#c99776','#cdab8f','#ab836e']
        def visible(self,year): return False
        def mesh(self,name,verts,faces,mat):
            if name=='Rockfill':mat=self.rand.choice(self.tones)
            if name=='Cofferdam core':mat='#5c5448' if mat=='#554c42' else '#898073'
            ctx.mesh(name,verts,faces,mat)
        def cyl(self,*args,**kwargs):pass
    base=Surface()
    survey.breakwater(base)
    if not ctx.visible(survey.YEAR):return
    survey.dam(base)
    # Split concrete and bronze-grey safety rails reveal the real grade.
    # 0.18 m risers on 0.32 m treads from the surveyed centre of the crown.
    x,y=21408.2,7972.
    t=np.array([.493,.87]);down=np.array([.87,-.493])
    rot=math.atan2(t[1],t[0])
    def stair(s,u,z=0):
        return (x+down[0]*s+t[0]*u,y+down[1]*s+t[1]*u,65.60-.556*s+z)
    for i in range(338):
        ctx.box('Stair',stair(.32*i,0.),(3.16,.337,.31),'#b4997f' if i%12 else '#715c4e',rot)
    for u in (-1.9,1.9):
        for j in range(12):
            ctx.cyl('Expansion joint',stair(j*9.,u,-.21),stair((j+1)*9.-.08,u,-.21),.45,'#c5b093',n=6)
        ctx.cyl('Steel rail',stair(0,u,1.1),stair(108,u,1.1),.11,'#504c45',n=7)
        for k in range(0,108,2):
            ctx.cyl('Stanchion',stair(k,u),stair(k,u,1.1),.069,'#74675b',n=6)
    # Crest joints and low guardrail retain the original alignment and height.
    pts=np.asarray(survey.A['crest'])[4:-5]
    for p,q in zip(pts,pts[1:]):
        unit=(q-p)/np.linalg.norm(q-p)
        offset=np.array([unit[1],-unit[0]])*6.34
        ctx.cyl('Parapet',(p[0]+offset[0],p[1]+offset[1],66.28),(q[0]+offset[0],q[1]+offset[1],66.28),.18,'#cfc9b4',n=7)
        for j in np.arange(0,hypot(*(q-p)),4.):
            xx,yy=p+offset+unit*j
            ctx.cyl('Road coping',(xx,yy,65.41),(xx,yy,66.34),.119,'#8c8170',n=6)
    # 25-tonne interlocked units, top row against the dark crest presents a
    # two-sided T profile. The scale and 13 x 184 visible count remain unchanged.
    a,b=np.array(survey.A['breakwater']);length=hypot(*(b-a))
    dx,dy=(b-a)/length
    def d10(s,n,z):
        return np.array((a[0]+dx*s-dy*n,a[1]+dy*s+dx*n,z))
    corners=((1,.71),(.71,1),(-.71,1),(-1,.71),(-1,-.71),(-.71,-1),(.71,-1),(1,-.71))
    shape=[];faces=[]
    for axis,offset,size,w in ((2,0.,2.93,.535),(0,-1.465,3.36,.535),(1,1.465,3.36,.535)):
        start=len(shape)
        for u,scl in [(-size*.5,.88),(-size*.5+.073,1),(size*.5-.073,1),(size*.5,.88)]:
            for j,k in corners:
                v=[0.,0.,offset];v[axis]=u
                v[(axis+1)%3]+=w*j*scl;v[(axis+2)%3]+=w*k*scl
                shape.append(v)
        faces.extend([tuple(range(start+7,start-1,-1)),tuple(range(start+24,start+32))])
        for ring in range(3):
            for k in range(8):
                i=start+ring*8+k;j=start+ring*8+(k+1)%8
                faces.append((i,j,j+8,i+8))
    bch=Batch()
    raw=np.asarray(shape)
    mats=[stone(ctx,'Dolos '+str(i),v,True) for i,v in enumerate(['858278','b1ad9c','e2dac5','756f64','aaa48f','79776d','666159'])]
    rng=Random(4557676)
    yaw=math.atan2(dy,dx)
    for row in range(13):
        for i in range(184):
            s=2.55*i+(row%2)*1.2+rng.uniform(-.33,.36)
            n=.15+row*2.43+rng.uniform(-.42,.42)
            z=1.03+.532*n+rng.uniform(-.58,.74)
            center=d10(s,n,z)
            az=yaw+rng.uniform(-.68,.62)
            theta=(pi/2 if rng.random()<.36 else 0)+rng.uniform(-.87,.74)
            phi=rng.uniform(-pi,pi)
            if row==12:
                az=yaw+rng.uniform(-.29,.36)
                theta=rng.uniform(-.49,.65)
                phi=pi+rng.uniform(-.58,.58) if i%3 else rng.uniform(-.85,1.1)
                center[2]+=rng.uniform(-.62,1.28)
            # Relax every third crest unit against the neighbouring blocks.
            # The outer arm stands clear of the slope and faces the seaway.
            conspicuous=(row==12 and i%3==1) or (row in (3,7,9) and (i+3*row)%5==2)
            if conspicuous:
                az=yaw+rng.uniform(-.15,.18)
                theta=rng.uniform(-.27,.32)
                phi=pi+rng.uniform(.12,.42)
                center=d10(s,n-.36,1.03+.532*n+rng.uniform(1.07,1.65))
            elif row>=10:
                center[2]-=.48
            rotZ=np.array([[cos(az),-sin(az),0.],[sin(az),cos(az),0.],[0.,0.,1.]])
            rotY=np.array([[cos(theta),0.,sin(theta)],[0.,1.,0.],[-sin(theta),0.,cos(theta)]])
            rotX=np.array([[1.,0.,0.],[0.,cos(phi),-sin(phi)],[0.,sin(phi),cos(phi)]])
            vd=raw@(rotZ@rotY@rotX).T+center
            off0=len(bch.vertices)
            bch.vertices.extend(vd.tolist())
            color=rng.choice((3,6)) if row<2 else rng.choice((0,1,3,4,5))
            if row>9:color=rng.choice((0,1,3,4,6))
            if conspicuous:color=2 if row==12 else rng.choice((1,2))
            for j,f in enumerate(faces):
                bch.face(tuple(off0+k for k in f),color)
    ob=bch.submit('Interlocking dolosse',mats)
    ctx.stats['saikung_dolosse']=ob['coastal_faces']

def build(ctx):
    if ctx.shot!='saikung':return
    cliff(ctx)
    from stage2.saikung.cover import fringe
    fringe(ctx)
    civil(ctx)
    surf(ctx)
