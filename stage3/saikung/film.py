"""Po Pin Chau and East Dam, in local HK80 metres."""
from math import sin,cos,pi,tau,hypot,sqrt,ceil,atan2
from random import Random
import bpy
import numpy as np
from geometry import direct
from look import rgb,atmosphere,material
from stage2.sky.film import Graph
from shots.saikung import model as survey
from shots.saikung.model import camera,terrain

prefix='Sai Kung | '

def edge(x):
    return np.interp(x,*survey.A['shore'].T)

def coastal(ctx,name):
    m=bpy.data.materials.new(prefix+name)
    m.use_nodes=True
    g=Graph(m.node_tree)
    p=g.t.nodes['Principled BSDF']
    atmosphere(ctx,g,p)
    return m,g,p

def planar(g,p,scale=(1,1,1)):
    return g.vec('MULTIPLY',g.vec('SUBTRACT',p,(22060,7410,0)),scale)

def bump(g,h,s,d,normal=None):
    b=g.node('Bump')
    if callable(h):h=h()
    for key,v in zip(('Strength','Distance','Height','Normal'),(s,d,h,normal)):
        if v is not None:g.feed(v,b.inputs[key])
    return b.outputs[0]

def stone(ctx,name,tone,concrete):
    m,g,p=coastal(ctx,name)
    pos=g.node('NewGeometry').outputs['Position']
    q=planar(g,pos)
    n=g.node('SeparateXYZ')
    g.feed(q,n.inputs[0])
    def noise(scale,*args):return g.noise(planar(g,pos,scale),*args)
    broad=noise((1,1,.41),.46,4)
    streak=noise((2.4,1.85,.48),1.92,5,.64)
    flakes=noise((.78,1.1,1.7),7.6,4,.61)
    fine=g.noise(q,34,2)
    add,mul,sub,_,high,*_=g.ops()
    mix=g.mix
    def pair(x,k,y,l):return add(mul(x,k),mul(y,l))
    def mask(x,y,k):return g.fn('MINIMUM',1,high(0,mul(sub(x,y),k)))
    color=rgb(tone)[:3]
    def shade(k):return tuple(i*k for i in color)+(1,)
    def stain(t,x,y,k,w):return mix(dry,rgb(t),mul(mask(x,y,k),w))
    dry=mix(shade(.25),shade(1.4),mask(add(mul(broad,.34),pair(streak,.31,flakes,.35)),.34,3.1))
    if concrete:
        dry=stain('52483b',streak,.53,6.5,.4)
    else:
        field=noise((.85,1.3,.8),.078,5,.62)
        dry=mix(dry,mix(shade(.095),shade(1.57),mask(field,.39,4.1)),.53)
        grain=noise((4.25,3.4,.24),1.1,4,.63)
        crack=mask(.379,pair(grain,.65,streak,.35),13.5)
        dry=mix(dry,rgb('3e3025'),mul(crack,.68))
        dry=stain('c8b6a3',pair(grain,.78,flakes,.22),.605,9.8,.27)
        dry=stain('926340',streak,.56,6,.48)
        dry=stain('5a5943',broad,.63,5.5,.62)
    wet=mask(add(2.08,pair(broad,1.63,flakes,.52)),n.outputs[2],1.64)
    damp=mix(dry,mix(rgb('191c19'),rgb('594d3e'),flakes),.8)
    g.feed(mix(dry,damp,wet),p.inputs['Base Color'])
    g.feed(sub(.81,mul(wet,.57)),p.inputs['Roughness'])
    if concrete:
        node=g.node('Bevel')
        node.samples=2
        node.inputs['Radius'].default_value=.045
        normal=node.outputs[0]
    else:
        normal=bump(g,lambda:sub(.98,mul(crack,.68)),.67,.049)
    normal=bump(g,pair(flakes,.54,streak,.46),.86,.035 if concrete else .095,normal)
    g.feed(bump(g,fine,.6,.007,normal),p.inputs['Normal'])
    return m

def stones(ctx,name,tones):
    return [stone(ctx,f'{name} {i}',t,name=='Dolos') for i,t in enumerate(tones.split())]

class Batch:
    def __init__(self):
        self.verts,self.ids,self.sizes,self.slots=[],[],[],[]

    def sweep(self,rings,slot,top=None,caps_first=False):
        def face(ids,color=slot):
            self.ids.extend(ids)
            self.sizes.append(len(ids))
            self.slots.append(color)
        n=len(rings[0])
        start=len(self.verts)
        for ring in rings:self.verts.extend(ring)
        end=len(self.verts)
        face(range(start,start+n)[::-1])
        cap=range(end-n,end)
        if caps_first:face(cap)
        for i in range(start,end-n):
            j=i+1 if (i+1-start)%n else i+1-n
            face((i,j,j+n,i+n))
        if not caps_first:face(cap,slot if top is None else top)

    def submit(self,ctx,key,name,mats):
        ob=direct(prefix+name,self.verts,self.ids,self.sizes,mats,self.slots)
        ctx.stats['saikung_'+key]=ob['coastal_faces']=len(self.slots)

def prism(b,r,x,y,z0,z1,rad,near):
    R=r.uniform
    X,Y=x-22055,y-7405
    bank=.105*X+.073*Y
    yaw=pi/6-.11+.105*sin(.139*X-.067*Y)+R(-.065,.065)
    corners=[]
    for j in range(6):
        a=yaw+j*tau/6+R(-.045,.045)
        d=rad*R(.95,1.046)
        corners.append((d*cos(a),d*sin(a)))
    section=corners
    if near:
        section=[]
        for j,(u,v) in enumerate(corners):
            for k in (j-1,(j+1)%6):
                s=R(.024,.073)
                a,bv=corners[k]
                section.append((u+s*(a-u),v+s*(bv-v)))
    slot=r.choice((0,0,1,2,2,3,3,7) if sin(bank*1.4)<.73 else (0,3,3,4,7))
    dx=-.052+.026*sin(bank-.8)
    dy=-.04+.019*sin(bank+.44)
    bend=.45+.42*sin(.09*X+.054*Y+.8)
    shift=R(-.022,.022)
    slope=R(.39,.91) if z1<8 or r.random()<.43 else R(.02,.38)
    az=R(-.69,.29)
    chip=r.randrange(6)
    damage=R(.07,.25) if r.random()<.68 else .029
    tilt=[-slope*cos(az)*u-slope*sin(az)*v+R(-.018,.018) for u,v in section]
    drop=R(.06,.2)
    phases=[R(0,tau) for _ in corners]
    rings=[]

    # Each near corner splits into two edges with a shared phase and notch.
    def layer(z,cap=0,site=None,depth=0,offset=0,lip=0):
        ring=[]
        for i,(u,v) in enumerate(section):
            j=i//2 if near else i
            cut=dz=0
            if cap:
                dz=tilt[i]-drop*(j==chip)
                if cap==2:cut=(.045 if near else .018)+damage*(j==chip)
            elif site is not None:
                f=(1,.43,0,0,0,.43)[(site-j)%6]
                cut=depth*f
                dz=.24*u-.16*v+offset*(1.1-f)+lip*(.32+f)
            h=z+dz
            q=max(0,h-2)
            arc=q*q/(q+13)
            w=1-cut+.01*sin(.37*z+phases[j])+.005*sin(.78*z+X)
            ring.append((x+dx*h-.061*bend*arc+shift*q*.19+w*u,
                         y+dy*h-.076*bend*arc+shift*q*.13+w*v,h))
        rings.append(ring)

    def fill(end):
        d=end-cursor
        n=ceil(d/(3.2 if near else 4.8))
        for j in range(1,n):layer(cursor+d*j/n)

    layer(z0)
    cursor=z0
    if near:
        z=z0+R(1.6,4.9)
        while z<z1-1.65:
            fill(z-.17)
            site=r.choice((0,0,1,4,5,5))
            depth,offset=R(.093,.29),R(-.16,.16)
            for lip,d in ((-.093,0),(0,depth),(.065,.015)):
                layer(z,0,site,d,offset,lip)
            cursor=z+.17
            z+=R(3.1,7.2)
    fill(z1-.88)
    if near:layer(z1-R(.065,.137),1)
    layer(z1,2)
    b.sweep(rings,slot,r.choice((0,1,2,5)) if z1>3 else 6)

def lump(b,r,x,y,z,radius,h,slot):
    R=r.uniform
    near=x>21996
    n=r.choice((5,6,7)) if near else 5
    yaw=R(-pi,pi)
    a,s=cos(yaw),sin(yaw)
    points=[]
    for j in range(n):
        t=tau*(j+R(-.19,.19))/n
        u,v=radius*cos(t)*R(.82,1.15),radius*sin(t)*R(.6,.99)
        points.append((a*u-s*v,s*u+a*v))
    tilt,lean=R(-.49,.33),R(-.32,.45)
    rings=[]
    for t,k in ((-.85,.71),(.07,1),(.76,.76),(1,.46)) if near else ((-.92,.68),(.05,1),(.77,.68)):
        ring=[]
        for u,v in points:
            d=k*R(.85,1.07)
            ring.append((x+u*d+lean*t*h,y+v*d,z+t*h+d*(tilt*u+.19*v)+h*R(-.15,.14)))
        rings.append(ring)
    b.sweep(rings,slot)

def cliff(ctx):
    r=Random(781003)
    R=r.uniform
    b=Batch()
    mats=stones(ctx,'Rhyolite','b0957b c4aa8c c1ab91 a48b73 816750 d2b793 776250 906953 655341')
    step=1.265
    X,Y=np.meshgrid(np.arange(21925,22111,step),np.arange(7354,7481,step*sqrt(.75)))
    X[1::2]+=.5*step
    D=edge(X)-Y
    mask=(D>=-1)&(D<28)
    X,Y,D=X[mask],Y[mask],D[mask]
    H=survey.sample(ctx.dem,(X+35000)*.2,(Y+17000)*.2)
    for x,y,d,h in np.column_stack((X,Y,D,H)).tolist():
        if h<1.32:continue
        ripple=.79*sin(.32*x+.067*y)+.51*sin(.8*x+.43*y)
        bench=d+ripple-(6.75+1.7*sin(x*.214)+.72*sin(.4*x))
        if bench<0:
            z=1.28+.31*d+1.2*sin(x*.41+.1*y)+.51*sin(x*.88+.17*y)+R(-.69,.93)
            if z<1.28:continue
        else:
            rise=6.6+1.57*sin(x*.15+.46*y)+.57*sin(.95*x)
            z=h+rise*max(0,min(1,(24-d)/9))+R(-1.9,1.28)+1.26*sin(x*.45+y*.16)
            if d>23:z-=.4*(d-23)
        if x>21995 and -2.6<bench<2.8:
            f=sin(.45*(x-22040)+.27*(y-7410))+.54*sin(.91*x+.19*y)
            if bench<0:z=max(z,3+1.42*(bench+2.6)/2.6+.88*f+R(-.41,.44))
            elif bench<1.7+.7*f:z=min(z,4.83+1.42*bench+1.15*f+R(-.85,.86))
        base=-1.8 if d<10 else max(-1.8,h-8)
        near=x>22004 and d<18
        if z-base>=(1.51 if near else .85):
            prism(b,r,x+R(-.059,.059),y+R(-.059,.059),base,z,step*(.546 if near else .57),near)
    b.submit(ctx,'shafts','Six-sided jointed rhyolite',mats)

    b=Batch()
    for _ in range(515):
        x=R(21970,22110)
        y=float(edge(x))+R(-5.5,1.6)
        scale=R(.43,1.15)
        for j in range(r.randrange(3,11)):
            u,v=x+r.gauss(0,1.09),y+r.gauss(0,.8)
            d=scale*(R(.43,1) if j<2 else R(.12,.46))
            h=ctx.z(u,v)
            z=1.14+.14*d if h<2.6 else h-.74*d
            if z<=4.5:lump(b,r,u,v,z,d,d*R(.23,1.15),r.choice((2,3,4,6,7)))
    for _ in range(110):
        x=R(22008,22096)
        y=float(edge(x))+R(.35,3.65)
        if r.random()>=.3:continue
        z,rad,a,k=R(1.13,1.62),R(.27,.64),R(-.92,-.24),R(.32,.69)
        u,v,t=cos(a),sin(a),sqrt(1-k*k)
        poly=[]
        for j in range(6):
            a=pi/6+j*pi/3
            p,q=rad*cos(a),rad*sin(a)
            poly.append((-v*p-u*k*q,u*p-v*k*q,t*q))
        rings=[[(x+u*t*s+dx*w,y+v*t*s+dy*w,z+k*s+dz*w) for dx,dy,dz in poly]
               for s,w in ((-1.25,.93),(-.21,1.02),(.42,1),(.49,.87))]
        b.sweep(rings,r.randrange(4),r.choice((1,2,5)))
    for j in range(5):
        for i in range(110):
            x,y=21888+i*1.55+.76*(j%2),7874
            while y<7950 and ctx.z(x,y)<2.4:y+=1.5
            y+=j*1.32
            prism(b,r,x,y,-1,max(2,ctx.z(x,y)+R(.45,1.9)),.9,False)
    b.submit(ctx,'scree','Tidal shelves and fallen pieces',mats)

def surf(ctx):
    from stage2.water.film import height
    foam,g,p=coastal(ctx,'Aerated water on the wash line')
    noise=g.noise(planar(g,g.node('NewGeometry').outputs['Position']),5.2,3,.6)
    _,mul,sub,*_=g.ops()
    g.feed(g.mix(rgb('669794'),rgb('f4fff7'),mul(noise,1.49)),p.inputs['Base Color'])
    p.inputs['Roughness'].default_value=.31
    g.feed(bump(g,noise,.76,.042),p.inputs['Normal'])
    attr=g.node('Attribute')
    attr.attribute_name='Surf'
    mask=sub(noise,mul(.24,attr.outputs['Fac']))
    g.feed(g.ramp(mask,[(.19,'ffffff'),(.3,'f8f8f8'),(.38,'eeeeee'),(.49,'000000')]),p.inputs['Alpha'])

    r=np.random.default_rng(314398)
    n,N=650,1480
    shape=n,1,1
    def R(a,b,size=shape):return r.uniform(a,b,size)
    x0=R(21990,22109)
    s=np.linspace(-1,1,23)[:,None]
    v=np.linspace(-1,1,5)
    length=R(.35,2.38)
    width=(.025+R(.13,.59))*(1.03-s*s)*v
    off=r.gamma(2,.94,shape)+.3
    x=x0+s*length+.57*width
    y=edge(x0)-.63*s*length+off+width+.16*np.sin(4*s+x0)+.035*r.normal(size=x.shape)
    seed=R(-.28,.28)
    radii=(1-v*v)*(1-s*s)
    ids=np.arange(x.size).reshape(x.shape)[:,:-1,:-1,None]+[0,5,6,1]

    def mesh(name,points,faces,k,mat):
        ob=direct(prefix+name,points,faces,k,[mat],smooth=True)
        ob.visible_shadow=False
        return ob.data
    wash=mesh('Breaking swash',np.stack((x,y,np.full_like(x,ctx.sea)),-1),ids,4,foam)
    density=wash.attributes.new('Surf','FLOAT','POINT')

    px=x0.ravel()[r.integers(n,size=N)]+r.normal(0,.32,N)
    py=edge(px)+R(.35,1.7,N)
    angle,speed=R(0,tau,N),R(.45,1.65,N)
    grav,phase=R(1.9,4.4,N),R(0,1,N)
    axes=np.array([[-.82,0,0],[.82,0,0],[0,-.83,0],[0,.83,0],[0,0,1.4],[0,0,-1.4]],'f')*R(.006,.028,(N,1,1))
    rim=[0,2,1,3,0]
    edges=list(zip(rim,rim[1:]))
    faces=[(i,j,4) for i,j in edges]+[(j,i,5) for i,j in edges]
    spray=mesh('Wavelets against rhyolite',axes,6*np.arange(N)[:,None,None]+faces,3,material(ctx,'#cbe0d8'))
    ctx.stats['saikung_surf']=len(wash.polygons)+len(spray.polygons)

    def move(m,xyz):
        m.vertices.foreach_set('co',xyz.astype('f').ravel())
        m.update()

    @ctx.on_frame
    def update(c):
        t=(c.frame-1)/60
        ph=2.74*t+x0*.67+seed+.31*s+.22*np.sin(x0*1.1-t)
        pulse=.5+.5*np.cos(ph)
        wave=np.sin(ph)
        xx=x-.48*wave+.09*np.cos(2.33*t+s*4+x0)
        yy=y-.43*wave+.12*np.sin(3*t+s*3+x0)
        zz=height(xx,yy,t)+.019+.098*pulse*radii
        density.data.foreach_set('value',((.52+.66*pulse)*radii).astype('f').ravel())
        move(wash,np.stack((xx,yy,zz),-1))

        dt=(t+phase*1.56)%1.56
        force=np.clip(.45+.72*np.cos(2.74*(t-dt)+px*.67),0,1)
        wx=px+dt*speed*np.cos(angle)
        wy=py+dt*speed*np.sin(angle)
        wz=height(wx,wy,t)-.115+dt*(grav*force-4.905*dt)
        move(spray,axes+np.column_stack((wx,wy,np.maximum(wz,-.8)))[:,None])

def civil(ctx):
    if not ctx.visible(survey.CLOSE):return
    rock=Random(99498).choice
    tones='#bd9679 #bf9372 #a5795d #9d735b #c99776 #cdab8f #ab836e'.split()
    class Surface:
        def mesh(self,name,verts,faces,mat):
            if name=='Rockfill':mat=rock(tones)
            if mat=='#554c42':mat='#5c5448'
            ctx.mesh(name,verts,faces,mat)
    base=Surface()
    survey.breakwater(base)
    if not ctx.visible(survey.YEAR):return
    survey.dam(base)

    def stair(s,u=0,z=0):
        return 21408.2+.87*s+.493*u,7972-.493*s+.87*u,65.6-.556*s+z
    for i in range(338):
        ctx.box('Stair',stair(.32*i),(3.16,.337,.31),'#b4997f' if i%12 else '#715c4e',atan2(.87,.493))
    cyl=ctx.cyl
    for u in (-1.9,1.9):
        for j in range(0,108,9):
            cyl('Expansion joint',stair(j,u,-.21),stair(j+9-.08,u,-.21),.45,'#c5b093',6)
        cyl('Steel rail',stair(0,u,1.1),stair(108,u,1.1),.11,'#504c45',7)
        for k in range(0,108,2):
            cyl('Stanchion',stair(k,u),stair(k,u,1.1),.069,'#74675b',6)
    pts=np.asarray(survey.A['crest'])[4:-5]
    for p,q in zip(pts,pts[1:]):
        unit=(q-p)/np.linalg.norm(q-p)
        offset=unit[::-1]*[6.34,-6.34]
        cyl('Parapet',(*(p+offset),66.28),(*(q+offset),66.28),.18,'#cfc9b4',7)
        for j in np.arange(0,hypot(*(q-p)),4):
            v=p+offset+unit*j
            cyl('Road coping',(*v,65.41),(*v,66.34),.119,'#8c8170',6)

    a,b=np.array(survey.A['breakwater'])
    dx,dy=(b-a)/hypot(*(b-a))
    yaw=atan2(dy,dx)
    # Bevel the three arms of a dolos using the same octagonal profile.
    x=np.array([1,.71,-.71,-1,-1,-.71,.71,1])*.535
    shape=np.zeros((3,4,8,3))
    for arm,(axis,offset,h) in zip(shape,[(2,0,1.465),(0,-1.465,1.68),(1,1.465,1.68)]):
        arm[:,:,2]=offset
        arm[:,:,axis]=np.array([-h,.073-h,h-.073,h])[:,None]
        for i,coord in enumerate((x,np.roll(x,2)),1):
            arm[:,:,(axis+i)%3]+=coord*np.array([.88,1,1,.88])[:,None]
    raw=shape.reshape(-1,3)

    # Cyclically permute both axes of a Z rotation for Y and X.
    def rot(t,k):
        c,s=cos(t),sin(t)
        return np.roll([[c,-s,0],[s,c,0],[0,0,1]],k,(0,1))

    batch=Batch()
    mats=stones(ctx,'Dolos','858278 b1ad9c e2dac5 756f64 aaa48f 79776d 666159')
    r=Random(4557676)
    R,pick=r.uniform,r.choice
    for row in range(13):
        for i in range(184):
            s=2.55*i+row%2*1.2+R(-.33,.36)
            n=.15+row*2.43+R(-.42,.42)
            z=1.03+.532*n+R(-.58,.74)
            az=yaw+R(-.68,.62)
            theta=(pi/2 if r.random()<.36 else 0)+R(-.87,.74)
            phi=R(-pi,pi)
            # Keep the initial draws even when a crest unit is repositioned.
            crest=row==12
            if crest:
                az=yaw+R(-.29,.36)
                theta=R(-.49,.65)
                phi=pi+R(-.58,.58) if i%3 else R(-.85,1.1)
                z+=R(-.62,1.28)
            raised=crest and i%3==1 or row in (3,7,9) and (i+3*row)%5==2
            if raised:
                az=yaw+R(-.15,.18)
                theta=R(-.27,.32)
                phi=pi+R(.12,.42)
                z=1.03+.532*n+R(1.07,1.65)
                n-=.36
            elif row>=10:z-=.48
            center=(a[0]+dx*s-dy*n,a[1]+dy*s+dx*n,z)
            points=raw@(rot(az,0)@rot(theta,-1)@rot(phi,1)).T+center
            color=pick((3,6) if row<2 else (0,1,3,4,5))
            if row>9:color=pick((0,1,3,4,6))
            if raised:color=2 if crest else pick((1,2))
            for arm in points.reshape(shape.shape).tolist():
                batch.sweep(arm,color,caps_first=True)
    batch.submit(ctx,'dolosse','Interlocking dolosse',mats)

def build(ctx):
    if ctx.shot!='saikung':return
    from stage2.saikung.cover import fringe
    cliff(ctx)
    fringe(ctx)
    civil(ctx)
    surf(ctx)
