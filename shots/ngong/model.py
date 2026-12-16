"""Ngong Ping, 99–107 s. All lengths in metres. See SOURCES.md for measurements and estimates."""
import math
from math import sin, cos, pi, tau, radians, sqrt
from collections import defaultdict
import numpy as np

B = np.array([-26754.92,-4176.96,483.5])
A = np.array([-26951.66,-3543.93,486.])
F = np.array([-26535.96,-2669.94,601.])
D = F-A
L = np.linalg.norm(D[:2])
U = D/L
R = np.array([U[1],-U[0],0.])
ac = radians(42.8)
# statue local +x toward a viewer's right, +y forward, +z up
BASIS = np.array([(-cos(ac),sin(ac),0.),(sin(ac),cos(ac),0.),(0,0,1.)])
CAR = np.array([R,[U[0],U[1],0.],(0,0,1.)])
def rope(s,lane=0.):
    return A+s*U+R*lane-np.array((0.,0.,4*37*s/L*(1-s/L)))

def camera(ctx):
    # Fixed telephoto, constant speed parallel to the cable. No zoom or pan cuts.
    delta=(ctx.u-.5)*8*3.12
    if getattr(ctx,'round',2)>=3:
        eye=np.array([-26795.32,-3182.45,490.72])+rope(350+delta)-rope(350)
        return tuple(eye),(-26801.5,-4178.76,495.2),135.
    eye=np.array([-26795.58713,-3159.76937,491.13293])+rope(350+delta)-rope(350)
    return tuple(eye), (-26789.23,-4178.76,492.5),192.

def terrain(ctx,x,y,z):
    if ctx.year<1993: return z
    dx,dy=x-B[0],y-B[1]
    d=np.hypot(dx,dy)
    flatten=np.clip((33.-d)/9.,0.,1.)
    z=z+flatten*(483.1-z)
    stair=dx*sin(ac)+dy*cos(ac)
    halfwidth=np.abs(dx*cos(ac)-dy*sin(ac))
    cut=np.clip((11.-halfwidth)/6,0,1)*np.clip((stair-22)/5.,0,1)*np.clip((144-stair)/5.,0,1)
    return z+cut*np.minimum(0.,482.-(stair-24)*.356-z)

def mat(label,color,metal=.0,rough=.55,transmission=0.):
    import bpy
    m=bpy.data.materials.new('昂坪 · '+label)
    m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    rgb=[int(color[i:i+2],16)/255. for i in (1,3,5)]
    linear=tuple((v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for v in rgb)+(1.,)
    m.diffuse_color=linear
    p.inputs['Base Color'].default_value=linear
    p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    p.inputs['Transmission Weight'].default_value=transmission
    p.inputs['IOR'].default_value=1.47
    return m

def spline(keys,n=4):
    p=np.array(keys,dtype=float)
    q=np.concatenate((p[:1],p,p[-1:]))
    out=[]
    for i in range(1,len(q)-2):
        a,b,c,d=q[i-1:i+3]
        for u in np.arange(n)/n:
            out.append(b+u*.5*(c-a+u*(2*a-5*b+4*c-d+u*(-a+3*b-3*c+d))))
    return np.array(out+[p[-1]])

class Group:
    """Local geometric batches. Preserve precision of joints at 27 km from the grid origin."""
    def __init__(self,name,origin,frame=np.eye(3)):
        self.name,self.origin,self.frame=name,np.asarray(origin),frame
        self.flip=np.linalg.det(frame)<0
        self.batches=defaultdict(lambda:[[],[]])
    def faces(self,verts,faces,material,smooth=True,bevel=0.):
        v,f=self.batches[(material,smooth,bevel)]
        i=len(v)
        v.extend(verts)
        f.extend(tuple(i+j for j in face) for face in faces)
    def finish(self):
        import bpy
        for (m,smooth,bevel),(verts,faces) in self.batches.items():
            me=bpy.data.meshes.new(self.name+' / '+m.name)
            if self.flip: faces=[tuple(reversed(f)) for f in faces]
            me.from_pydata((np.asarray(verts)@self.frame).tolist(),[],faces)
            me.materials.append(m)
            me.update()
            ob=bpy.data.objects.new(me.name,me)
            ob.location=tuple(self.origin)
            bpy.context.scene.collection.objects.link(ob)
            if smooth: me.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
            if bevel:
                mod=ob.modifiers.new('圆角','BEVEL')
                mod.width=bevel
                mod.segments=2
                mod.angle_limit=radians(34)
                mod.harden_normals=True
        self.batches.clear()
    def rings(self,rings,m,cap=True,smooth=True,bevel=0.):
        n=len(rings[0])
        count=len(rings)
        last=(count-1)*n
        faces=[]
        for k in range(0,last,n):
            for i in range(n):
                a=k+i
                b=k+((i+1)%n)
                faces.append((a,b,b+n,a+n))
        if cap:
            faces.extend([tuple(reversed(range(n))),tuple(range(last,last+n))])
        self.faces(np.reshape(rings,(-1,3)),faces,m,smooth,bevel)
    def loft(self,keys,m,n=48,k=4,relief=None):
        t=np.arange(n)*tau/n
        st,ct=np.sin(t),np.cos(t)
        rings=[]
        for z,x,y,rx,ry in spline(keys,k):
            X,Y=x+rx*ct,y+ry*st
            if relief:
                X,Y=relief(z,X,Y,ct,st)
            rings.append(np.stack((X,Y,0*t+z),axis=-1))
        self.rings(rings,m)
    def egg(self,c,r,m,n=12,v=7):
        t=np.arange(n)*tau/n
        st,ct=np.sin(t),np.cos(t)
        rings=[]
        for a in np.linspace(-1.54,1.54,v):
            rings.append(np.stack((ct*cos(a),st*cos(a),0*t+sin(a)),axis=-1)*r+c)
        self.rings(rings,m)
    def tube(self,guide,m,n=10,k=3):
        p=spline(guide,k)
        tangent=np.gradient(p[:,:3],axis=0)
        tangent/=np.maximum(np.linalg.norm(tangent,axis=1)[:,None],1e-8)
        q=np.eye(3)[np.argmin(abs(tangent[0]))]
        rings=[]
        t=np.arange(n)*tau/n
        st,ct=np.sin(t)[:,None],np.cos(t)[:,None]
        for point,d in zip(p,tangent):
            q=q-d*np.dot(q,d)
            q=q/max(np.linalg.norm(q),1e-8)
            b=np.cross(d,q)
            rings.append(point[:3]+q*ct*point[3]+b*st*point[-1])
        self.rings(rings,m)

def gaussian(x): return np.exp(-x*x)

def head(g,bronze,shade,hair,burnished):
    # Asymmetric relief, cheeks and nose are integral to the head surface.
    def features(z,x,y,c,s):
        a=abs(x)
        y=y+np.clip(s,0.,1.)**3 * (
            .52*gaussian((z-17.50)/1.09)*gaussian(x/.34)
            +.55*gaussian((z-16.99)/.35)*gaussian(x/.46)
            +.19*gaussian((z-16.9)/.21)*gaussian((a-.42)/.18)
            +.23*gaussian((z-17.14)/.55)*gaussian((a-1.61)/.84)
            -.20*gaussian((z-18.28)/.39)*gaussian((a-1.24)/.78)
            +.19*gaussian((z-18.85-.25*np.sin((a-.5)*1.95))/.24)*gaussian((a-1.34)/.99)
            +.20*gaussian((z-16.02)/.31)*gaussian(x/1.1)
            +.15*gaussian((z-15.16)/.28)*gaussian(x/.95))
        return x,y
    g.loft([(14.43,0,1.92,.27,.51),(14.62,0,1.38,1.14,1.36),(15.05,0,.71,1.94,2.44),
            (15.95,0,.23,2.57,3.22),(17.15,0,.14,2.88,3.42),(18.52,0,.19,2.94,3.35),
            (19.75,0,.39,2.98,3.05),(20.85,0,.52,2.65,2.47),(21.92,0,.49,1.94,1.94),
            (22.32,0,.52,.84,.94)],bronze,104,6,features)
    # śrīvatsa/ūrṇā glint, lowered lids and tapered brow ridges
    g.egg((0,3.57,18.96),(.125,.085,.125),burnished)
    for sign in (-1,1):
        for material,curve in [
            (shade,[(.39,3.59,18.82,.03),(.87,3.53,19.05,.088),(1.53,3.24,19.1,.105),(2.25,2.50,18.89,.025)]),
            (bronze,[(.49,3.48,18.27,.035),(1.13,3.26,18.27,.145),(1.73,2.95,18.30,.14),(2.18,2.52,18.46,.018)]),
            (shade,[(.56,3.51,18.14,.025),(1.10,3.34,18.13,.051),(1.65,3.05,18.19,.06),(2.08,2.63,18.34,.01)]),
            (bronze,[(.2,3.58,16.98,.12),(.45,3.74,16.88,.20),(.67,3.60,16.84,.08)]),
            (bronze,[(0,3.69,16.15,.1),(.27,3.65,16.21,.16),(.74,3.52,16.19,.091),(.97,3.34,16.25,.013)]),
            (bronze,[(0,3.69,15.94,.16),(.60,3.51,16,.10),(.95,3.31,16.24,.02)]),
            (shade,[(0,3.801,16.067,.03),(.38,3.72,16.08,.036),(.93,3.44,16.23,.01)])]:
            g.tube([(sign*x,y,z,r) for x,y,z,r in curve],material,8,4)
        g.egg((sign*2.92,.14,16.69),(.44,.52,2.02),bronze,14,12)
        g.tube([(sign*x,y,z,r) for x,y,z,r in [(2.71,.95,17.75,.2),(3.12,.49,18.74,.28),
               (3.34,-.18,18.3,.23),(3.16,-.43,16.9,.25),(3.19,.01,15.24,.34),
               (2.95,.48,14.68,.48),(2.78,.54,15.53,.2)]],bronze,13,5)
        g.tube([(sign*3.25,.56,18.06,.1),(sign*3.21,.44,17.54,.13),(sign*3.09,.51,16.62,.035)],shade,8,4)
    # Small cast curls follow the receding lower hairline; the apex reaches exactly 23.181m.
    g.loft([(19.78,0,.24,2.90,3.19),(20.45,0,.27,3.12,3.21),(21.16,0,.32,2.92,2.9),
            (21.83,0,.36,2.25,2.25),(22.74,0,.39,1.36,1.36),(23.03,0,.4,.51,.51)],hair,42,3)
    for row,(z,r) in enumerate([(17.1,3.04),(17.6,3.12),(18.1,3.13),(18.6,3.12),(19.1,3.13),(19.6,3.13),
                                (20.09,3.15),(20.60,3.1),(21.10,2.93),(21.55,2.58),(21.88,2.15),
                                (22.27,1.82),(22.61,1.53),(22.9,1.02),(22.94,.51)]):
        count=round(tau*r/.565)
        for j in range(count):
            a=tau*(j+.5*(row%2))/count
            if z<18.6+1.34*sin(a): continue
            g.egg([r*cos(a),.32+(r+.07)*sin(a),z],(.315,.315,min(.29,23.181-z)),hair,7,5)
    g.egg([0,.34,22.89],(.48,.48,.291),hair)

def robes(g,bronze,shade,cloth):
    def relief(z,x,y,c,s):
        front=np.clip(s*2.,0.,1.)
        fold=z-6.05-.69*x-.083*x*x
        vertical=(abs(x)-4.32-.106*(9-z)+.18*np.sin(z*.54))
        radius=(front*(.30*gaussian(fold/.34)+.14*gaussian((fold+1.85)/.32)
                +.22*gaussian((fold+2.75)/.48)-.16*gaussian((fold+.45)/.27)
                +.17*gaussian((z-5.16-.33*x-.041*x*x)/.26))
                +.24*gaussian(vertical/.29)+.15*gaussian((vertical+.57)/.18)
                +.10*gaussian((vertical-.71)/.21)+.065*np.sin(c*39+z*.64)*np.clip(-s,0.,1.))
        return x+c*radius,y+s*radius
    g.loft([(1,0,-1.52,5.4,4.64),(3.4,0,-1.53,6.02,5.06),(5.1,0,-1.14,5.95,5.06),
            (7.3,0,-.92,5.7,4.88),(9.35,0,-.90,5.88,4.59),(11.67,0,-.79,6.0,4.16),
            (12.77,0,-.6,5.84,3.48),(13.44,0,-.46,5.18,2.86),(13.90,0,-.27,3.,2.54),
            (14.69,0,-.04,2.24,2.13),(15.59,0,-.03,2.37,2.21)],bronze,108,5,relief)
    for k in range(2):
        g.tube([(-2.3,.2,14.65-k*.49,.04),(-1.8,1.48,14.38-k*.49,.115),
                (0.,2.24,14.2-k*.49,.11),(1.8,1.48,14.38-k*.49,.115),(2.3,.2,14.65-k*.49,.04)],bronze,10,6)
    # Fuller sleeves at the elbows. Flared lower edge drapes around the raised forearm.
    for h in (-1,1):
        def drapery(z,x,y,c,s):
            phase=15*np.arctan2(c,s)+.24*z+np.sin(z*.56+s*1.9)
            pleats=(.16*np.sin(phase)+.04*np.sin(2*phase+1.1))*(.22+.78*np.clip((13.-z)/4.,0.,1.))
            pleats+=np.clip((h*c+s)*.65,0,1)*(.19*np.sin(2.56*z+s*4.)+.05*np.sin(4*z+s*6.))*gaussian((z-5.1)/3.)
            return x+c*pleats,y+s*pleats
        g.loft([(.68,h*6.15,-.7,1.92,3.66),(2.84,h*6.51,-.57,2.58,3.9),
                (5.45,h*6.62,-.12,2.24,3.66),(7.16,h*6.53,-.41,1.95,3.14),
                (9.74,h*6.09,-.95,1.74,2.66),(11.8,h*5.62,-1.,1.77,2.42),
                (12.74,h*5.28,-.85,1.66,2.06),(13.35,h*4.77,-.76,1.26,1.27),
                (13.52,h*4.20,-.54,.41,.48)],cloth,63,5,drapery)
        for j in range(4):
            g.tube([(h*(4.55-j*.29),.54+j*.27,13.23+.11*j,.13),
                    (h*(5.39-j*.38),1.38+j*.40,11.6,.216),
                    (h*(5.98-j*.41),1.85+.44*j,8.84+.1*j,.244),
                    (h*(6.53-j*.51),3.04+.22*j,6.37,.25),
                    (h*(7.7-j*.6),4.14-.1*j,2.6,.08)],cloth,10,5)
    # Cloth gathered across interlocked legs, robe edge, folded feet emerging from garments.
    def lap(z,x,y,c,s):
        drape=.16*np.sin(4*z+.62*x+s*3)*np.clip(s+.45,0,1)
        return x+drape*c,y+drape*s
    g.loft([(0,0,.46,8.54,7.02),(.31,0,.36,9.72,7.02),(1.11,0,.55,10.22,6.88),
            (2.15,0,.56,9.90,6.46),(3.18,0,.33,8.03,5.21)],cloth,72,4,lap)
    for h in (-1,1):
        g.egg((h*6.23,2.83,2.33),(3.92,3.82,2.0),cloth,32,17)
        g.tube([(h*9.7,2.53,2.,.55),(h*8.35,4.4,2.51,1.70),(h*6.6,5.46,2.5,1.88),
                (h*3.78,6.25,2.,1.72),(h*.46,6.54,1.6+.39*h,1.59),
                (-h*2.3,6.36,1.5+.49*h,1.21),(-h*5.66,5.15,2.01+.42*h,.4)],cloth,23,4)
        for j in range(4):
            g.tube([(h*9.65,3.56,1.45+j*.18,.07),(h*8.21,5.28,1.87+j*.39,.20),
                    (h*6.76,6.76,1.51+.55*j,.165),(h*4.43,7.82,1.2+.46*j,.125),
                    (h*1.27,8.13,.59+j*.47,.08)],cloth,8,5)
    g.tube([(-4.41,5.2,2.48,1.),(-1.84,5.53,3.24,.89),(.31,5.41,3.56,.76),
            (2.0,5.13,3.78,.76),(3.18,4.78,3.99,.24)],bronze,17,5)
    for j in range(5):
        g.egg((2.95-.07*j,5.70-j*.38,3.88),(.45,.22,.25-.016*j),bronze,10,6)
    for j in range(7):
        x=(j-3)*.48
        g.tube([(x*1.6,4.,4.18,.08),(x*1.35,5.57,3.97,.245),(x,6.82,3.34,.21),
                (x*.91,7.95,2.87,.244),(x*1.04,8.33,1.66,.23),(x*1.6,8.1,.16,.135)],cloth,9,4)

def mudras(g,bronze,cloth,burnished):
    # Abhaya, figure's right. Fingers curve and separate beyond a single palm/web.
    g.tube([(-6.7,-.21,6.,1.77),(-7.12,2.48,5.97,1.78),(-6.81,5.1,7.09,1.54),
            (-6.64,6.32,8.52,1.30),(-6.53,6.69,9.18,.92)],cloth,21,5)
    g.loft([(2.12,-6.2,4.16,1.46,1.75),(3.7,-6.54,4.04,1.79,2.23),(6.8,-6.81,4.48,1.55,1.96),
            (8.38,-6.68,5.96,1.39,1.38),(8.76,-6.69,6.52,1.23,1.10)],cloth,29,4)
    g.loft([(8.38,-6.66,6.41,.92,.91),(9.13,-6.4,6.93,.99,.88),(10.12,-6.31,7.31,1.49,.84),
            (11.08,-6.41,7.60,1.49,.62),(11.82,-6.39,7.65,1.39,.49),(12.1,-6.4,7.6,1.13,.31)],bronze,32,4)
    for j,(x,tip,r,drift) in enumerate([(-7.53,13.40,.314,-.17),(-6.86,14.01,.35,-.05),
             (-6.13,14.30,.36,.12),(-5.43,14.09,.35,.09)]):
        g.tube([(x,7.71,11.34,.41),(x,7.70,11.95,r),(x+.52*drift,7.79,(12+tip)*.5,r*.91),
                (x+drift,7.93,tip-.25,r*.79),(x+drift,7.99,tip-.08,r*.57),(x+drift,8.,tip,.05)],bronze,10,3)
    g.tube([(-5.85,7.47,9.4,.47),(-5.26,7.80,10.13,.59),(-4.74,8.01,11.,.41),
            (-4.50,8.09,11.78,.31),(-4.49,8.13,11.99,.14)],bronze,11,4)
    g.egg((-6.39,8.14,10.65),(.62,.12,.62),burnished,21,9)
    for a in np.arange(8)*tau/8:
        g.tube([(-6.39,8.25,10.65,.038),(-6.39+.55*cos(a),8.225,10.65+.55*sin(a),.04)],bronze,6,1)
    # Open left hand. Its wrist and forearm turn forward out of a cloth cuff.
    g.tube([(6.73,.03,5.5,1.71),(7.24,2.64,5.01,1.81),(7.09,4.2,4.95,1.51),
            (6.45,5.5,4.83,1.32)],cloth,21,5)
    g.tube([(6.81,4.53,4.94,.94),(6.30,5.78,4.84,1.01),(5.81,6.75,4.51,1.12)],bronze,15,3)
    g.egg((5.58,7.24,4.42),(1.52,1.51,.62),bronze,24,14)
    g.egg((5.52,7.27,5.),(.55,.53,.13),burnished)
    for j in range(4):
        x=4.49+.63*j
        y=10.52-.065*(j-1)**2-.12*j
        r=.34-.014*j
        g.tube([(x,7.81,4.39,r*1.29),(x-.05,8.66,4.31,r),(x-.20,9.42,4.21,r*.94),
                (x-.26,y-.32,4.04,r*.79),(x-.3,y,4.16,.066)],bronze,11,3)
    g.tube([(4.76,6.88,4.72,.56),(4.07,7.44,4.86,.47),(3.57,8.17,4.98,.36),(3.24,8.67,5.18,.09)],bronze,11,4)
    for j in range(4):
        g.tube([(6.52+j*.42,3.38,6.53-j*.16,.125),(7.14+j*.39,4.47,5.25-j*.12,.15),
                (7.78+j*.32,4.49,3.92-j*.52,.24),(8.75+.18*j,4.59,1.86-j*.38,.18)],cloth,9,4)

def statue(round_no):
    bronze=mat('青铜','#655245',.59,.43)
    cloth=mat('青铜 · 袈裟','#594d42',.63,.5)
    hair=mat('螺髻','#473d36',.56,.52)
    shade=mat('刻线','#30271f',.54,.44)
    burnished=mat('磨光铜','#927353',.77,.33)
    g=Group('天坛大佛',B+[0,0,10.819],BASIS)
    face=mat('青铜 · 鎏金面','#86674d',.48,.46) if round_no>1 else bronze
    head(g,face,shade,hair,burnished)
    robes(g,bronze,shade,cloth)
    mudras(g,bronze,cloth,burnished)
    g.finish()
    g=Group('莲花座',B,BASIS)
    g.loft([(7.53,0,0,9.,9.),(7.81,0,0,9.82,9.82),(9.62,0,0,10.29,10.29),
            (10.54,0,0,10.67,10.67),(10.819,0,0,10.19,10.19)],shade,80,3)
    for tier in range(2):
        for j in range(18):
            a=tau*(j+.5*tier)/18
            c,s=cos(a),sin(a)
            rings=[]
            for z,dist,wide,bulge in spline([(.00,9.29,1.12,.27),(.55,9.72,1.50,.43),
                 (2.,10.31,1.85,.72),(2.52,10.72,1.61,.57),(2.88,10.71,1.04,.38),(3.16,10.98,.12,.18)],3):
                t=np.arange(30)*tau/30
                w=wide*np.sin(t)
                r=dist+bulge*np.cos(t)+.082*np.cos(w*10)*np.maximum(np.cos(t),0)-(.24 if tier else 0)
                rings.append(np.stack((c*r-s*w,s*r+c*w,t*0+z+7.62+.16*tier),axis=1))
            g.rings(rings,bronze if not tier else cloth)
    g.finish()

def dais(ctx):
    point=lambda x,y,z:B+np.array([x,y,z])@BASIS
    granite='#bba88b'
    marble='#d9d0bc'
    for layer,(z0,z1,r,count) in enumerate([(-4.,0.,26.5,96),(0.,3.64,18.43,72),(3.64,7.6,13.29,52)]):
        ctx.cyl('天坛',point(0,0,z0),point(0,0,z1),r,'#95826c',96,r-.22)
        for dz,offset,matkey in [(-.66,-.05,granite),(-.35,.14,marble),(-.16,.32,granite)]:
            ctx.cyl('压顶',point(0,0,z1+dz),point(0,0,z1+dz+.16),r+offset,matkey,96)
        for i in range(count):
            a=tau*i/count+.5*tau/count
            b=a+tau/count
            if abs(sin(a+tau/(2*count)))*(r-.23)<(5.5 if layer==0 else 2.) and cos(a)>.1:
                continue
            def rail(angle,height):return point((r-.24)*sin(angle),(r-.24)*cos(angle),z1+height)
            ctx.cyl('栏柱',rail(a,-.06),rail(a,1.12),.19,marble,6,.135)
            ctx.cyl('珠头',rail(a,1.12),rail(a,1.31),.15,marble,6,.055)
            for h in (.21,.80):
                ctx.cyl('石栏',rail(a,h),rail(b,h),.118,marble,6)
            ctx.cyl('石栏',rail((a+b)*.5,.19),rail((a+b)*.5,.82),.115,marble,5)
    for i in range(36):
        a=(i+.5)*tau/36
        for h in (.51,7.08):
            r=18.4 if h<1 else 13.2
            ctx.cyl('檐托',point(sin(a)*r,cos(a)*r,h-.34),point(sin(a)*r,cos(a)*r,h),.15,granite,7,.34)
    for k in range(18):
        ctx.box('天坛内阶',point(0,24.-k*.296,.196*k),[3.30,.34,.46],marble,-ac)
    for k in range(22):
        ctx.box('天坛上阶',point(0,18.42-k*.265,3.52+.182*k),[3.3,.37,.45],marble,-ac)
    for i in range(268):
        t=i/267
        depth=25.+t*113.5
        h=.05-t*41.42
        ctx.box('登山石阶',point(0,depth,h-1.96),[8.5,.47,3.96],marble if i%16==0 else granite,-ac)
    for side in [-4.12,-.58,.58,4.12]:
        pts=[]
        for k in range(47):
            depth=25.+k*113.5/46
            h=.1-41.42*k/46
            p=point(side,depth,h)
            q=point(side,depth,h+1.10)
            ctx.cyl('石阶望柱',p,q,.149,marble,6)
            pts.append(q)
        ctx.line('扶手',pts,.124,marble,6)
    for side in (-1,1):
        for angle in (35,55,75):
            a=side*radians(angle)
            p=point(21.45*sin(a),21.45*cos(a),0)
            ctx.cyl('六天母',p,p+[0,0,.64],1.26,'#8f7652',10)
            ctx.cyl('六天母',p+[0,0,.6],p+[0,0,2.6],.86,'#66513c',11,.40)
            ctx.sphere('六天母',p+[0,0,2.93],(.41,.41,.51),'#5e5344',9)
            ctx.cyl('六天母',p+[0,0,2.05],p+(B-p)*.067+[0,0,2.63],.21,'#5e5344',8,.16)

def monastery(ctx):
    # Footprints of the two axial halls based on ways 46486825 and 486775882.
    for start,x,y,w,d,h,base in [(1970,-26458.27,-4007.06,26.82,12.66,18.,443.6),
                                   (2014,-26424.97,-4005.37,34.9,30.37,33.,443.7)]:
        if not ctx.visible(start):continue
        angle=.05
        def pt(a,b,c):return (x+cos(angle)*a-sin(angle)*b,y+sin(angle)*a+cos(angle)*b,base+c)
        ctx.box('石台',pt(0,0,-.8),(d+3.3,w+3.35,4.3),'#d4c2ac',angle)
        ctx.box('殿墙',pt(0,0,h*.38),(d-2,w-3,h*.71),'#ac4f2f',angle)
        for j in range(8):
            t=(j/7-.5)*(w-1.8)
            for sign in (-1,1):
                ctx.cyl('丹柱',pt(sign*d/2,t,1),pt(sign*d/2,t,h*.7),.49,'#902a17',10)
        for z,k in ((h*.60,.95),(h*.77,.83)):
            def eave(t,u):
                a=d*k*.58*(1-t)
                b=w*k*.62*(1.-t*.46)*u
                rise=h*.23-.41 if getattr(ctx,'round',2)>=3 else h*.204
                c=z+(1.9*u**8)*(1-t)+rise*t**1.62
                return a,b,c
            for side in (-1,1):
                verts=[]
                faces=[]
                for row in range(9):
                    for col in range(29):
                        a,b,c=eave(row/8.,col/14.-1.)
                        verts.append(pt(side*a,b,c))
                        if row and col:
                            i=len(verts)-1
                            q=(i-30,i-29,i,i-1)
                            faces.append(q if side==1 else q[::-1])
                ctx.mesh('歇山重檐',verts,faces,'#d88927')
                ctx.line('飞檐',verts[:29],.25,'#2e685e',8)
                ctx.line('正脊',verts[-29:],.41,'#d2983b',8)
                for col in [0,28]:
                    ctx.line('鸱尾',verts[col::29],.3,'#d2983b',8)
                    edge=[verts[j*29+col] for j in range(9)]
                    top=[pt(0.,eave(j/8.,col/14.-1.)[1],eave(j/8.,col/14.-1.)[2]-.1) for j in range(9)]
                    ctx.mesh('歇山',edge+top,[(i,i+1,10+i,9+i) for i in range(8)],'#cc812a')

def gondola(s,lane):
    # Origin follows the top running gear. The cabin hangs vertically, independent of cable pitch.
    g=Group('昂坪 360 · 车厢',rope(s,lane),CAR)
    navy=mat('蓝漆','#0e3260',.42,.32)
    seal=mat('胶条','#161e26',.1,.58)
    steel=mat('银灰铝','#c1c0b7',.68,.32)
    black=mat('吊架','#424749',.62,.38)
    glass=mat('弧面玻璃','#314a55',.36,.14,.0)
    # Thin, tinted glazing. A single shell avoids the lens effect of a closed solid.
    import bpy
    t=glass.node_tree
    mix=t.nodes.new('ShaderNodeMixShader')
    trans=t.nodes.new('ShaderNodeBsdfTransparent')
    trans.inputs[0].default_value=(.82,.91,.98,1.)
    mix.inputs[0].default_value=.51
    t.links.new(t.nodes['Principled BSDF'].outputs[0],mix.inputs[1])
    t.links.new(trans.outputs[0],mix.inputs[2])
    t.links.new(mix.outputs[0],t.nodes['Material Output'].inputs[0])
    def box(p,d,m,bevel=.012):
        x,y,z=p
        w,b,h=np.array(d)*.5
        rings=[[(x-w,y-b,u),(x+w,y-b,u),(x+w,y+b,u),(x-w,y+b,u)] for u in (z-h,z+h)]
        g.rings(rings,m,smooth=False,bevel=bevel)
    def line(path,r,m,n=9):
        g.tube([(*p,r) for p in path],m,n,1)
    def slab(seq,m,cap=True,bevel=.0):
        rings=[]
        for z,w,b in seq:
            cut=.101
            rings.append([(-w+cut,-b,z),(w-cut,-b,z),(w,-b+cut,z),(w,b-cut,z),
                          (w-cut,b,z),(-w+cut,b,z),(-w,b-cut,z),(-w,-b+cut,z)])
        g.rings(rings,m,cap=cap,smooth=False,bevel=bevel)
    slab([(-4.84,.895,.78),(-4.78,.89,.78),(-4.32,.973,.875),(-4.00,1.019,.929)],navy,True,.01)
    slab([(-4.91,.91,.791),(-4.82,.92,.805)],steel,True,.014)
    slab([(-4.94,.79,.71),(-4.90,.84,.75)],seal,True,.011)
    slab([(-4.04,1.032,.94),(-3.973,1.044,.95)],steel,True,.011)
    slab([(-4.,1.022,.933),(-3.76,1.045,.948),(-3.54,1.042,.95),(-3.11,.995,.911),
          (-2.97,.971,.904),(-2.78,.935,.875)],glass,False)
    slab([(-2.845,.965,.884),(-2.795,.964,.892),(-2.63,.918,.854)],navy,True,.018)
    slab([(-2.66,.967,.898),(-2.605,.98,.905),(-2.50,.889,.828)],steel,True,.016)
    slab([(-2.54,.833,.757),(-2.44,.763,.716)],seal,True,.014)
    slab([(-2.43,.746,.692),(-2.383,.74,.685)],steel,True,.01)
    for z,a,b in [(-4.71,.92,.803),(-4.61,.931,.819),(-4.50,.955,.844),(-4.39,.97,.868),
                  (-4.28,.991,.889),(-4.17,1.01,.916),(-2.97,.988,.911),(-2.86,.959,.90)]:
        slab([(z,a,b),(z+.021,a,b)],seal,False)
    for h in (-1,1):
        for k in (-1,1):
            # Corner aluminium stanchions, thicker than black weather seals.
            path=[(-4.89,.86,.736),(-4.38,.95,.825),(-4.,1.005,.9),(-3.67,1.031,.92),
                (-3.19,.975,.890),(-2.89,.934,.844),(-2.55,.891,.801),(-2.381,.80,.73)]
            g.tube([(a*h,b*k,z,.067) for z,a,b in path],steel,10,2)
            line([(a*h,(b-.12)*k,z) for z,a,b in path[2:-1]],.021,seal)
            line([((a-.13)*h,b*k,z) for z,a,b in path[2:-1]],.021,seal)
            for z,w,d in [(-2.59,.935,.858),(-4.82,.895,.79),(-3.98,1.032,.94)]:
                g.egg((h*(w-.07),k*d,z),(.025,.025,.025),black,8,4)
        for k in (-.56,.56):
            line([(k,h*.936,-4.01),(k,h*.952,-3.65),(k,h*.9,-3.05),(k,h*.882,-2.805)],.019,seal)
        for k in (-.47,0,.47):
            line([(h*1.02,k,-4.01),(h*1.055,k,-3.62),(h*.976,k,-3.02),(h*.946,k,-2.805)],.019,seal)
        box((.0,h*.89,-2.936),(1.73,.052,.042),seal)
        box((.0,h*.890,-2.83),(1.76,.042,.041),black)
        box((h*.987,0.,-2.925),(.034,1.64,.039),seal)
        box((.0,h*.727,-2.397),(1.65,.037,.039),black)
        box((h*.773,0.,-2.438),(.046,1.43,.13),steel)
        box((h*.735,0.,-4.44),(.41,1.31,.17),seal)
    for j in range(14):
        for h in (-1,1):
            box((-.78+.12*j,h*.894,-2.889),(.014,.024,.125),seal,.003)
    # S-shaped carrier and grip at two rope heights.
    box((0,0.,-2.358),(.48,.89,.14),black)
    box((0,0.,-2.293),(.32,.52,.18),steel)
    for h in (-1,1):
        box((0,.16*h,-2.18),(.155,.118,.34),black)
        line([(0.,.15*h,-2.10),(.612,.15*h,-1.74)],.035,steel)
        line([(.0,.145*h,-2.04),(-.17,.55*h,-2.34)],.025,black)
    g.tube([(0,0,-2.12,.10),(.113,0,-2.,.115),(.637,0,-1.62,.09),
            (.752,0,-1.48,.092),(.773,0,-.46,.101),(.69,0,-.18,.134),
            (.33,0,-.123,.12),(.04,0,-.16,.13)],steel,11,4)
    grade=(rope(s+1,lane)[2]-rope(s-1,lane)[2])/2.
    for h in (-1,1):
        line([(.75,.038*h,-1.55),(.76,.056*h,-.3)],.021,black)
        line([(.038,.26*h,-.3),(.034,.49*h,-.11)],.061,black)
        line([(.71,.163*h,-.32),(.0,.236*h,-.31)],.031,black)
        for i in range(5):
            y=h*(.14+i*.112)
            z=grade*y+.086
            line([(-.15,y,z),(.16,y,z)],.079,seal,11)
            line([(-.176,y,z),(.176,y,z)],.044,steel,9)
    line([(.089,-.63,grade*(-.63)-.059),(.09,.63,grade*.63-.059)],.066,steel)
    line([(-.15,-.396,-.33-grade*.396),(-.15,.396,-.33+grade*.396)],.068,black)
    # Seated passengers behind glazing give an honest scale without external image assets.
    skin=mat('旅客 · 肤色','#94634c',0,.56)
    jacket=mat('旅客 · 外衣','#874532',0,.68)
    for i,(x,y,h) in enumerate([(.61,.37,1.),(.54,-.15,.95),(-.58,.43,.98),(-.55,-.35,.9)]):
        g.egg((x,y,-4.08),(.197,.235,.395*h),jacket if i==2 else seal,11,6)
        z=-4.39+1.01*h
        g.egg((x*.92,y,z),(.13,.122,.166),skin,12,7)
        g.egg((x*.965,y,z+.064),(.149,.127,.131),seal,12,7)
        line([(x,y,-3.65),(x*.93,y,z-.13)],.066,skin)
    g.finish()

def cable(ctx):
    # Only the visible span is modelled. Both lanes, each with track and haul rope.
    for lane in (-3.7,3.7):
        path=[rope(s,lane) for s in np.linspace(0,L,201)]
        ctx.line('承载索',path,.033,'#383435',10)
        ctx.line('牵引索',[p-[0,0,.32] for p in path],.022,'#373434',9)
    gondola(350+3.8*8*(ctx.u-.5),3.7)

def first_canopy(ctx):
    # Broadleaf masses follow the real summit, without crossing the ledge and stair apron.
    import random
    rng=random.Random(16091993)
    choices=['#294132','#233b28','#3e512e','#4d5832','#596036']
    for i in range(1450):
        x=rng.uniform(-157.,102.)
        y=rng.uniform(-47.,118.)
        d=math.hypot(x,y)
        if d<32.5 or abs(x*cos(ac)-y*sin(ac))<10 and x*sin(ac)+y*cos(ac)>15:continue
        z=ctx.z(B[0]+x,B[1]+y)
        if z<435:continue
        r=rng.uniform(1.25,4.20)
        h=rng.uniform(1.,3.8)
        if y>0 and abs(x)<24:h*=.42
        c=(x+B[0],y+B[1],z+h)
        ctx.sphere('阔叶林冠',c,(r*1.16,r*.96,r*1.1+h*.67),rng.choice(choices),n=7)
        if i%2:
            ctx.sphere('山脊树冠',(c[0]-.52*r,c[1]+.43*r,c[2]+.55*r),(.94*r,.71*r,.82*r),rng.choice(choices),n=6)

def broadleaf(ctx):
    """Lobed evergreen crowns, laid out in stable terrain coordinates."""
    from look import G,rgb
    rng=np.random.default_rng(19931229)
    phi=(1+sqrt(5))/2
    vertices=[(-1,phi,0),(1,phi,0),(-1,-phi,0),(1,-phi,0),(0,-1,phi),(0,1,phi),
              (0,-1,-phi),(0,1,-phi),(phi,0,-1),(phi,0,1),(-phi,0,-1),(-phi,0,1)]
    faces=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),
           (10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),
           (2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    small=np.array(vertices)/np.sqrt(1+phi*phi)
    large=list(small)
    tris=[]
    edge={}
    def midpoint(a,b):
        pair=tuple(sorted([a,b]))
        if pair not in edge:
            v=small[a]+small[b]
            edge[pair]=len(large)
            large.append(v/np.linalg.norm(v))
        return edge[pair]
    for a,b,c in faces:
        i,j,k=midpoint(a,b),midpoint(b,c),midpoint(c,a)
        tris.extend([(a,i,k),(b,j,i),(c,k,j),(i,j,k)])
    large=np.array(large)
    leaves=mat('山脊常绿阔叶林','#475531',.0,.88)
    graph=G(leaves)
    p=graph.t.nodes['Principled BSDF']
    pos=graph.node('NewGeometry').outputs['Position']
    big=graph.noise(pos,.101,3,.56)
    fine=graph.noise(pos,1.68,3,.62)
    field=graph.fn('ADD',graph.fn('MULTIPLY',big,.52),graph.fn('MULTIPLY',fine,.48))
    col=graph.ramp(field,[(.28,'122d20'),(.45,'263c22'),(.53,'49562c'),(.65,'858645'),(.79,'a0995b')])
    graph.feed(col,p.inputs['Base Color'])
    bump=graph.node('Bump')
    graph.feed(fine,bump.inputs['Height'])
    bump.inputs['Strength'].default_value=.88
    bump.inputs['Distance'].default_value=.51
    graph.feed(bump.outputs[0],p.inputs['Normal'])
    trees=Group('木鱼峰 · 林冠',B)
    for i in range(1190):
        x,y=rng.uniform((-145,-41),(82,104))
        if math.hypot(x,y)<32.8 or abs(x*cos(ac)-y*sin(ac))<8 and x*sin(ac)+y*cos(ac)>15:continue
        z=ctx.z(B[0]+x,B[1]+y)-B[2]
        if z<-44:continue
        radius=rng.uniform(1.75,4.55)
        height=rng.uniform(.6,2.9)
        if z>-4. or x<0 and abs(x)<28:
            height*=.42
            radius*=.82
        cen=np.array([x,y,z+height])
        size=np.array([radius,radius*.97,radius*.91+height*.6])
        trees.faces(large*rng.uniform(.77,1.19,(len(large),1))*size+cen,tris,leaves)
        for j in range(3):
            v=large[rng.integers(len(large))].copy()
            v[2]=abs(v[2])
            twig=cen+v*.76*size
            trees.faces(small*rng.uniform(.70,1.3,(12,1))*size*rng.uniform(.36,.56)+twig,faces,leaves)
    trees.finish()

def mist(ctx):
    # Smoothly advected, local orographic wisps. The project supplies the only world.
    import bpy
    m=bpy.data.materials.new('昂坪 · 山腰云')
    m.use_nodes=True
    t=m.node_tree
    t.nodes.remove(t.nodes['Principled BSDF'])
    def plug(inp,val):
        if isinstance(val,bpy.types.NodeSocket):t.links.new(val,inp)
        else:inp.default_value=val
    def op(code,l,r):
        n=t.nodes.new('ShaderNodeMath')
        n.operation=code
        plug(n.inputs[0],l)
        plug(n.inputs[1],r)
        return n.outputs[0]
    pos=t.nodes.new('ShaderNodeTexCoord').outputs['Generated']
    dist=t.nodes.new('ShaderNodeVectorMath')
    dist.operation='DISTANCE'
    plug(dist.inputs[0],pos)
    plug(dist.inputs[1],(.5,.5,.5))
    border=op('MAXIMUM',0.,op('SUBTRACT',1.,op('MULTIPLY',dist.outputs[1],2.1)))
    noise=t.nodes.new('ShaderNodeTexNoise')
    plug(noise.inputs[0],pos)
    plug(noise.inputs['Scale'],4.1)
    plug(noise.inputs['Detail'],4.)
    plug(noise.inputs['Roughness'],.59)
    tangle=op('MAXIMUM',0.,op('SUBTRACT',noise.outputs[0],.42))
    density=op('MULTIPLY',.34,op('MULTIPLY',border,tangle))
    scat=t.nodes.new('ShaderNodeVolumeScatter')
    plug(scat.inputs['Density'],density)
    plug(scat.inputs['Color'],(.94,.97,1.,1.))
    plug(scat.inputs['Anisotropy'],.23)
    plug(t.nodes['Material Output'].inputs['Volume'],scat.outputs[0])
    # Use separate meshes for distinct generated coordinates and to prevent overlapping boundaries.
    for i,(x,y,z,w,d,h) in enumerate([(-26878,-3960,459,299,115,39),(-26634,-4027,464,171,77,40),
                                       (-26704,-4510,487,538,240,57)]):
        g=Group('山腰云 '+str(i),(x+16*(ctx.u-.5),y,z))
        g.egg((0.,0.,0.),(w*.5,d*.5,h*.5),m,17,12)
        g.finish()

def build(ctx):
    import bpy
    old=set(bpy.data.materials)
    if ctx.visible(1970):monastery(ctx)
    if ctx.visible(1993):
        dais(ctx)
        statue(ctx.round)
    if ctx.visible(2006):cable(ctx)
    if ctx.year>=1993:(first_canopy if ctx.round==1 else broadleaf)(ctx)
    mist(ctx)
    # Apply the common distance haze to all opaque local materials just as for ctx.mesh().
    if hasattr(ctx,'haze'):
        from look import atmosphere,G
        for m in set(bpy.data.materials)-old:
            p=m.node_tree.nodes.get('Principled BSDF')
            if p and '弧面玻璃' not in m.name:atmosphere(ctx,G(m),p)
