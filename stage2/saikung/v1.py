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
    dry=g.mix(shade(.43),shade(1.65),clamp(mul(sub(texture,.34),3.)))
    # Lichen, iron streaks, and discontinuous oblique pale mineral seams.
    if not manmade:
        inclined=add(add(mul(x,.36),mul(y,.23)),mul(streak,.73))
        seam=clamp(sub(1.,mul(g.fn('ABSOLUTE',g.fn('SINE',mul(sub(z,inclined),.84))),14.)))
        dry=g.mix(dry,rgb('dfc9a8'),mul(seam,.42))
        dry=g.mix(dry,rgb('926340'),mul(clamp(mul(sub(streak,.56),6.)),.48))
        dry=g.mix(dry,rgb('5a5943'),mul(clamp(mul(sub(broad,.63),5.5)),.62))
    else:
        dry=g.mix(dry,rgb('52483b'),mul(clamp(mul(sub(streak,.53),6.5)),.4))
    wet=clamp(mul(sub(add(1.64,add(mul(broad,1.3),mul(flakes,.48))),z),2.4))
    seaweed=g.mix(rgb('302c24'),rgb('726853'),flakes)
    damp=g.mix(dry,seaweed,.60)
    g.feed(g.mix(dry,damp,wet),p.inputs['Base Color'])
    g.feed(sub(.81,mul(wet,.57)),p.inputs['Roughness'])
    last=None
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
    # The hexagon persists vertically. Corner cuts are short relative to each
    # facet. The radius is close to half of the measured 1.2 m across-flats width.
    a=pi/6+.065*sin(x*.21+y*.16)+r.uniform(-.062,.062)
    pts=[]
    for j in range(6):
        t=j*tau/6.+a+r.uniform(-.037,.037)
        d=rad*r.uniform(.951,1.054)
        pts.append((cos(t)*d,sin(t)*d))
    if close:
        # Two tangencies per corner are a true geometric chamfer.
        pts=[(u*(1.-w)+pts[(i+j)%6][0]*w,v*(1.-w)+pts[(i+j)%6][1]*w)
             for i,(u,v) in enumerate(pts) for j,w in ((-1,r.uniform(.038,.102)),(1,r.uniform(.035,.092)))]
    col=r.randrange(5)
    if sin(.15*x+.085*y)>.79:col=4
    # Corners and short oblique shear planes chip back in the splash zone.
    sx=r.uniform(-.24,.14);sy=r.uniform(-.13,.30)
    if z1<5.5:
        sx=r.uniform(-.63,-.21);sy=r.uniform(.12,.37)
    base=.08*sin(.19*x+.09*y)
    strain=.52+.45*sin(.081*x+.062*y)
    def ring(z,d,top,chip):
        warp=strain*(sin(.33*z-.92)+.48)
        cx=x+warp*.56-.086*z
        cy=y+warp*.71-.068*z
        qx=sx if top else .26
        qy=sy if top else .16
        ring=[]
        for i,(u,v) in enumerate(pts):
            c=d*(r.uniform(.957,1.023) if close else 1.)
            if chip and i//2==chip-1:c*=r.uniform(.8,.96)
            dz=qx*u+qy*v+base
            rough=.018 if not top else .034
            ring.append((cx+c*u,cy+c*v,z+dz+r.uniform(-rough,rough)))
        return ring
    # Most joints run across only part of the cliff face, with unbroken
    # slightly bowed shafts remaining between them.
    phase=.26*(x-22000)+.16*(y-7400)+.21*sin(x*.41)
    cuts=[z0]
    if close:
        t=phase+3.95*math.ceil((z0+1.2-phase)/3.95)
        while t<z1-1.6:
            if r.random()<.46:cuts.append(t+r.uniform(-.22,.22))
            t+=3.95
    cuts.append(z1)
    for i,(lo,hi) in enumerate(zip(cuts,cuts[1:])):
        last=i==len(cuts)-2
        chip=r.randint(0,6)
        rings=[ring(lo+.01,.9 if i else 1.,False,chip)]
        if close and i:rings.append(ring(lo+.086,.99,False,chip))
        n=max(1,round((hi-lo)/(1.38 if close else 3.2)))
        for j in range(1,n):
            h=lo+j*(hi-lo)/n
            rings.append(ring(h,1.+.025*sin(h*1.8+x),False,r.randint(0,6)))
        if close:rings.append(ring(hi-.084,.997,last,chip))
        rings.append(ring(hi,.903 if close else .96,last,chip))
        b.sweep(rings,col,5 if last else col)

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
        ['bc9f82','c8aa8b','bda083','b7997e','a78970','d9be9c','91816a','ab8870'])]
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
            ht=2.7+.24*d+.56*sin(x*.43+.85*y)+r.uniform(-.25,.5)
        else:
            rise=6.6+1.57*sin(x*.15+.46*y)+.57*sin(.95*x)
            ht=h+rise*max(0.,min(1.,(24.-d)/9.))+r.uniform(-.93,.57)
            if d>23:ht-=.4*(d-23.)
        # Preserve the headland's surveyed profile and recess the splash rim.
        z0=-1.8 if d<10 else max(-1.8,h-8.)
        close=(x>22004 and d<18)
        if ht-z0<.85:continue
        prism(b,r,x+r.uniform(-.038,.038),y+r.uniform(-.038,.038),z0,ht,step*.572,close)
    shafts=b.submit('Six-sided jointed rhyolite',mats)
    ctx.stats['saikung_shafts']=shafts['coastal_faces']
    # Smaller eroded blocks, nested in irregular clusters rather than an even berm.
    for i in range(360):
        x=r.uniform(21970,22110); y=float(edge(x))+r.uniform(-5.5,1.6)
        hm=r.uniform(.43,1.15)
        for j in range(r.randrange(3,11)):
            xp=x+r.gauss(0,1.09);yp=y+r.gauss(0,.8)
            size=hm*(r.uniform(.43,1.) if j<2 else r.uniform(.12,.46))
            ground=ctx.z(xp,yp)
            z=1.1+.18*size if ground<2.6 else ground-.38*size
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
    ns=340;nv=22;nw=4
    x0=rng.uniform(21990.,22109.,(ns,1,1))
    s=np.linspace(-1.,1.,nv)[None,:,None]
    l=rng.uniform(.35,2.38,(ns,1,1))
    v=np.linspace(-1.,1.,nw)[None,None,:]
    along=x0+s*l
    across=(.025+rng.uniform(.07,.47,(ns,1,1)))*(1.03-s*s)*v
    off=rng.gamma(2.,.62,(ns,1,1))-.6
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
        zz=height(xx,yy,t)+.018+.056*pulse*radii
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

def vegetation(ctx):
    # Shrub-sized irregular crowns on sheltered gullies, low scrub at the crest.
    # Use fixed world-space preferences so the postwar slope remains sparse.
    rng=np.random.default_rng(567370)
    n=29500
    x=rng.uniform(21200,22200,n);y=rng.uniform(7890,8590,n)
    z=terrain(ctx,x,y,np.zeros(n))
    sx=(terrain(ctx,x+3,y,np.zeros(n))-terrain(ctx,x-3,y,np.zeros(n)))/6.
    sy=(terrain(ctx,x,y+3,np.zeros(n))-terrain(ctx,x,y-3,np.zeros(n)))/6.
    patch=.31*np.sin(.027*x+.041*y)+.24*np.sin(.093*x-.028*y)+.19*np.cos(.085*x-.11*y)
    modern=ctx.visible(survey.YEAR)
    cover=(.54 if modern else .18)*np.clip(.88+patch,.08,1.2)
    grow=(z>8)&(sx*sx+sy*sy<1.45)&(rng.uniform(0,1,n)<cover)
    if modern:
        grow&=~((x<21655)&(y<8168)&(z<68))
        grow&=~((x<21875)&(y<7975)&(z<25))
    x=x[grow];y=y[grow];z=z[grow];n=len(x)
    radius=rng.uniform(.69,2.95,n)*(1. if modern else .69)
    mats=[material(ctx,c) for c in (['#324324','#546037','#404e23','#6b713e','#7b8244'] if modern else ['#757741','#9c8c58','#907c50','#655f36','#716d37'])]
    # Compact canopies with randomized lobe vertices at 600–1300 metres.
    q=np.arange(6)[None,:]*pi/3+rng.uniform(0,1.2,(n,1))
    a=np.cos(q)*radius[:,None];b=np.sin(q)*radius[:,None]
    rings=[]
    for k,(h,r) in enumerate([(-.8,.57),(.19,1.),(.69,.63)]):
        w=r*rng.uniform(.61,1.22,(n,6))
        rings.append(np.stack((x[:,None]+a*w,y[:,None]+b*w,
              z[:,None]+radius[:,None]*(h+rng.uniform(-.25,.25,(n,6)))),axis=-1))
    verts=np.concatenate(rings,axis=1)
    f=np.array([(k+i,k+(i+1)%6,k+(i+1)%6+6,k+6+i) for k in [0,6] for i in range(6)]+
               [(12+i,12+(i+1)%6,12+(i+2)%6,12+(i+3)%6) for i in [0,3]])
    faces=f[None,:,:]+(np.arange(n)*18)[:,None,None]
    slots=np.repeat(rng.integers(0,len(mats),n),len(f))
    ob=direct('Sai Kung | Gully scrub',verts,faces,4,mats,slots,smooth=True)
    ctx.stats['saikung_scrub']=len(ob.data.polygons)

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
    mats=[stone(ctx,'Dolos '+str(i),v,True) for i,v in enumerate(['949283','b1ad9c','c6bfaa','8b8579','aaa48f','8f8b81','79766d'])]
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
            rotZ=np.array([[cos(az),-sin(az),0.],[sin(az),cos(az),0.],[0.,0.,1.]])
            rotY=np.array([[cos(theta),0.,sin(theta)],[0.,1.,0.],[-sin(theta),0.,cos(theta)]])
            rotX=np.array([[1.,0.,0.],[0.,cos(phi),-sin(phi)],[0.,sin(phi),cos(phi)]])
            vd=raw@(rotZ@rotY@rotX).T+center
            off0=len(bch.vertices)
            bch.vertices.extend(vd.tolist())
            color=rng.choice((3,6)) if row<2 else rng.choice((0,1,3,4,5))
            if row>9:color=rng.choice((0,1,1,2,4))
            for j,f in enumerate(faces):
                bch.face(tuple(off0+k for k in f),color)
    ob=bch.submit('Interlocking dolosse',mats)
    ctx.stats['saikung_dolosse']=ob['coastal_faces']

def build(ctx):
    if ctx.shot!='saikung':return
    cliff(ctx)
    vegetation(ctx)
    civil(ctx)
    surf(ctx)
