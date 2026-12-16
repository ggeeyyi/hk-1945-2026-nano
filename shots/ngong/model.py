"""Ngong Ping geometry for stage2.ngong.film. Lengths default to metres."""
from math import sin, cos, tau, radians
import numpy as np

B=np.array([-26754.92,-4176.96,483.5])
A=np.array([-26951.66,-3543.93,486.])
D=np.array([-26535.96,-2669.94,601])-A
L=np.linalg.norm(D[:2])
U=D/L
R=np.array([U[1],-U[0],0])
ac=radians(42.8)
# Local axes point right as viewed, forward, up.
C,S=cos(ac),sin(ac)
BASIS=np.array([(-C,S,0),(S,C,0),(0,0,1)])

def camera(ctx):
    # Camera calibration uses the unloaded cable.
    def rope(s):
        return A+s*U-[0,0,148*s/L*(1-s/L)]
    eye=[-26795.32,-3182.45,490.72]+rope(350+(ctx.u-.5)*8*3.12)-rope(350)
    return tuple(eye),(-26801.5,-4178.76,495.2),135.

def clip(x):
    return np.clip(x,0,1)

def terrain(ctx,x,y,z):
    if ctx.year<1993: return z
    x,y=x-B[0],y-B[1]
    z=z+clip((33-np.hypot(x,y))/9)*(483.1-z)
    t=x*S+y*C
    cut=clip((11-abs(x*C-y*S))/6)*clip((t-22)/5)*clip((144-t)/5)
    return z+cut*np.minimum(0,482-(t-24)*.356-z)

def mat(label,color,metal=0,rough=.55):
    import bpy
    m=bpy.data.materials.new('昂坪 · '+label)
    m.use_nodes=True
    p=m.node_tree.nodes['Principled BSDF'].inputs
    rgb=(v/255 for v in bytes.fromhex(color[1:]))
    linear=tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb)+(1,)
    m.diffuse_color=p['Base Color'].default_value=linear
    p['Roughness'].default_value=rough
    p['Metallic'].default_value=metal
    p['IOR'].default_value=1.47
    return m

def spline(keys,n=4):
    p=np.asarray(keys,float)
    q=np.vstack((p[0],p,p[-1]))
    a,b,c,d=(q[i:i+len(p)-1,None] for i in range(4))
    u=np.arange(n)[:,None]/n
    points=b+u*.5*(c-a+u*(2*a-5*b+4*c-d+u*(-a+3*b-3*c+d)))
    return np.vstack((points.reshape(-1,p.shape[1]),p[-1]))

def circle(n):
    t=np.arange(n)*tau/n
    return np.cos(t),np.sin(t)

def cm(rows):
    return np.asarray(rows)/100

class Group:
    """Batch in local coordinates to keep joints precise 27 km from the origin."""
    def __init__(self,name,origin,frame=np.eye(3)):
        self.name,self.origin,self.frame=name,origin,frame
        self.flip=np.linalg.det(frame)<0
        self.batches={}

    def rings(self,rings,m,cap=True,smooth=True,bevel=0):
        v,f=self.batches.setdefault((m,smooth,bevel),([],[]))
        start=len(v)
        n=len(rings[0])
        v.extend(np.reshape(rings,(-1,3)))
        last=len(v)-n
        for k in range(start,last,n):
            for a in range(k,k+n):
                b=k if a==k+n-1 else a+1
                f.append((a,b,b+n,a+n))
        if cap:
            f.extend((range(start+n-1,start-1,-1),range(last,last+n)))

    def finish(self):
        import bpy
        from geometry import link
        for (m,smooth,bevel),(verts,faces) in self.batches.items():
            me=bpy.data.meshes.new(self.name+' / '+m.name)
            if self.flip: faces=[f[::-1] for f in faces]
            me.from_pydata((np.asarray(verts)@self.frame).tolist(),[],faces)
            me.materials.append(m)
            me.update()
            ob=link(me.name,me)
            ob.location=self.origin
            if smooth: me.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
            if bevel:
                mod=ob.modifiers.new('圆角','BEVEL')
                mod.width=bevel
                mod.segments=2
                mod.angle_limit=radians(34)
                mod.harden_normals=True
        self.batches.clear()

    def loft_cm(self,keys,m,n,k=4,relief=None):
        # Height, centre x/y, radii x/y
        c,s=circle(n)
        rings=[]
        for z,x,y,rx,ry in spline(cm(keys),k):
            x,y=x+rx*c,y+ry*s
            if relief: x,y=relief(z,x,y,c,s)
            rings.append(np.column_stack((x,y,np.full(n,z))))
        self.rings(rings,m)

    def egg(self,c,r,m,n=12,v=7):
        x,y=circle(n)
        self.rings([np.column_stack((x*cos(a),y*cos(a),np.full(n,sin(a))))*r+c
                    for a in np.linspace(-1.54,1.54,v)],m)

    def tube(self,guide,m,n=10,k=3):
        p=spline(guide,k)
        tangent=np.gradient(p[:,:3],axis=0)
        tangent/=np.maximum(np.linalg.norm(tangent,axis=1,keepdims=True),1e-8)
        q=np.eye(3)[np.argmin(abs(tangent[0]))]
        rings=[]
        c,s=circle(n)
        for point,d in zip(p,tangent):
            q=q-d*np.dot(q,d)
            q/=max(np.linalg.norm(q),1e-8)
            rings.append(point[:3]+q*c[:,None]*point[3]+np.cross(d,q)*s[:,None]*point[-1])
        self.rings(rings,m)

def gaussian(x): return np.exp(-x*x)

def head(g,bronze,shade,hair,burnished):
    def features(z,x,y,c,s):
        a=abs(x)
        def bump(d,h,rz,offset,rx):
            return d*gaussian((z-h)/rz)*gaussian((a-offset)/rx)
        nose=bump(.52,17.5,1.09,0,.34)+bump(.55,16.99,.35,0,.46)
        brow=z-18.85-.25*np.sin((a-.5)*1.95)
        return x,y+clip(s)**3*(
            nose+bump(.19,16.9,.21,.42,.18)+bump(.23,17.14,.55,1.61,.84)
            -bump(.20,18.28,.39,1.24,.78)+.19*gaussian(brow/.24)*gaussian((a-1.34)/.99)
            +bump(.20,16.02,.31,0,1.1)+bump(.15,15.16,.28,0,.95))
    g.loft_cm([(1443,0,192,27,51),(1462,0,138,114,136),(1505,0,71,194,244),
            (1595,0,23,257,322),(1715,0,14,288,342),(1852,0,19,294,335),
            (1975,0,39,298,305),(2085,0,52,265,247),(2192,0,49,194,194),
            (2232,0,52,84,94)],bronze,104,6,features)
    g.egg((0,3.57,18.96),(.125,.085,.125),burnished)
    for sign in (-1,1):
        # Mirror the facial contours, measured in mm.
        def contour(m,points,n=8,k=4):
            g.tube(np.array(points)*[sign,1,1,1]/1000,m,n,k)
        contour(shade,[(390,3590,18820,30),(870,3530,19050,88),(1530,3240,19100,105),(2250,2500,18890,25)])
        contour(bronze,[(490,3480,18270,35),(1130,3260,18270,145),(1730,2950,18300,140),(2180,2520,18460,18)])
        contour(shade,[(560,3510,18140,25),(1100,3340,18130,51),(1650,3050,18190,60),(2080,2630,18340,10)])
        contour(bronze,[(200,3580,16980,120),(450,3740,16880,200),(670,3600,16840,80)])
        contour(bronze,[(0,3690,16150,100),(270,3650,16210,160),(740,3520,16190,91),(970,3340,16250,13)])
        contour(bronze,[(0,3690,15940,160),(600,3510,16000,100),(950,3310,16240,20)])
        contour(shade,[(0,3801,16067,30),(380,3720,16080,36),(930,3440,16230,10)])
        g.egg((sign*2.92,.14,16.69),(.44,.52,2.02),bronze,14,12)
        contour(bronze,[(2710,950,17750,200),(3120,490,18740,280),
               (3340,-180,18300,230),(3160,-430,16900,250),(3190,10,15240,340),
               (2950,480,14680,480),(2780,540,15530,200)],13,5)
        contour(shade,[(3250,560,18060,100),(3210,440,17540,130),(3090,510,16620,35)])

    g.loft_cm([(1978,0,24,290,319),(2045,0,27,312,321),(2116,0,32,292,290),
            (2183,0,36,225,225),(2274,0,39,136,136),(2303,0,40,51,51)],hair,42,3)
    for row,(z,r) in enumerate(cm([(1710,304),(1760,312),(1810,313),(1860,312),(1910,313),(1960,313),
                                (2009,315),(2060,310),(2110,293),(2155,258),(2188,215),
                                (2227,182),(2261,153),(2290,102),(2294,51)])):
        count=round(tau*r/.565)
        for j in range(count):
            a=tau*(j+.5*(row%2))/count
            if z<18.6+1.34*sin(a): continue
            g.egg([r*cos(a),.32+(r+.07)*sin(a),z],(.315,.315,min(.29,23.181-z)),hair,7,5)
    g.egg([0,.34,22.89],(.48,.48,.291),hair)

def robes(g,bronze,cloth):
    def relief(z,x,y,c,s):
        front=clip(s*2)
        fold=z-6.05-.69*x-.083*x*x
        vertical=(abs(x)-4.32-.106*(9-z)+.18*np.sin(z*.54))
        radius=(front*(.30*gaussian(fold/.34)+.14*gaussian((fold+1.85)/.32)
                +.22*gaussian((fold+2.75)/.48)-.16*gaussian((fold+.45)/.27)
                +.17*gaussian((z-5.16-.33*x-.041*x*x)/.26))
                +.24*gaussian(vertical/.29)+.15*gaussian((vertical+.57)/.18)
                +.10*gaussian((vertical-.71)/.21)+.065*np.sin(c*39+z*.64)*clip(-s))
        return x+c*radius,y+s*radius
    g.loft_cm([(100,0,-152,540,464),(340,0,-153,602,506),(510,0,-114,595,506),
            (730,0,-92,570,488),(935,0,-90,588,459),(1167,0,-79,600,416),
            (1277,0,-60,584,348),(1344,0,-46,518,286),(1390,0,-27,300,254),
            (1469,0,-4,224,213),(1559,0,-3,237,221)],bronze,108,5,relief)
    for k in (0,.49):
        g.tube([(-2.3,.2,14.65-k,.04),(-1.8,1.48,14.38-k,.115),(0,2.24,14.2-k,.11),
                (1.8,1.48,14.38-k,.115),(2.3,.2,14.65-k,.04)],bronze,10,6)

    # Pleated sleeves
    for h in (-1,1):
        def drapery(z,x,y,c,s):
            phase=15*np.arctan2(c,s)+.24*z+np.sin(z*.56+s*1.9)
            pleats=(.16*np.sin(phase)+.04*np.sin(2*phase+1.1))*(.22+.78*clip((13-z)/4))
            pleats+=clip((h*c+s)*.65)*(.19*np.sin(2.56*z+s*4.)+.05*np.sin(4*z+s*6.))*gaussian((z-5.1)/3.)
            return x+c*pleats,y+s*pleats
        g.loft_cm([(68,h*615,-70,192,366),(284,h*651,-57,258,390),
                (545,h*662,-12,224,366),(716,h*653,-41,195,314),
                (974,h*609,-95,174,266),(1180,h*562,-100,177,242),
                (1274,h*528,-85,166,206),(1335,h*477,-76,126,127),
                (1352,h*420,-54,41,48)],cloth,63,5,drapery)
        for j in range(4):
            g.tube([(h*(4.55-j*.29),.54+j*.27,13.23+.11*j,.13),
                    (h*(5.39-j*.38),1.38+j*.40,11.6,.216),
                    (h*(5.98-j*.41),1.85+.44*j,8.84+.1*j,.244),
                    (h*(6.53-j*.51),3.04+.22*j,6.37,.25),
                    (h*(7.7-j*.6),4.14-.1*j,2.6,.08)],cloth,10,5)

    # Gathered cloth over the legs
    def lap(z,x,y,c,s):
        drape=.16*np.sin(4*z+.62*x+s*3)*clip(s+.45)
        return x+drape*c,y+drape*s
    g.loft_cm([(0,0,46,854,702),(31,0,36,972,702),(111,0,55,1022,688),
            (215,0,56,990,646),(318,0,33,803,521)],cloth,72,4,lap)
    for h in (-1,1):
        g.egg((h*6.23,2.83,2.33),(3.92,3.82,2.0),cloth,32,17)
        g.tube([(h*9.7,2.53,2.,.55),(h*8.35,4.4,2.51,1.70),(h*6.6,5.46,2.5,1.88),
                (h*3.78,6.25,2.,1.72),(h*.46,6.54,1.6+.39*h,1.59),
                (-h*2.3,6.36,1.5+.49*h,1.21),(-h*5.66,5.15,2.01+.42*h,.4)],cloth,23,4)
        for j in range(4):
            g.tube([(h*9.65,3.56,1.45+j*.18,.07),(h*8.21,5.28,1.87+j*.39,.20),
                    (h*6.76,6.76,1.51+.55*j,.165),(h*4.43,7.82,1.2+.46*j,.125),
                    (h*1.27,8.13,.59+j*.47,.08)],cloth,8,5)
    g.tube(cm([(-441,520,248,100),(-184,553,324,89),(31,541,356,76),
            (200,513,378,76),(318,478,399,24)]),bronze,17,5)
    for j in range(5):
        g.egg((2.95-.07*j,5.70-j*.38,3.88),(.45,.22,.25-.016*j),bronze,10,6)
    for j in range(-3,4):
        x=j*.48
        g.tube([(x*1.6,4.,4.18,.08),(x*1.35,5.57,3.97,.245),(x,6.82,3.34,.21),
                (x*.91,7.95,2.87,.244),(x*1.04,8.33,1.66,.23),(x*1.6,8.1,.16,.135)],cloth,9,4)

def mudras(g,bronze,cloth,burnished):
    # Raised right hand
    g.tube(cm([(-670,-21,600,177),(-712,248,597,178),(-681,510,709,154),
            (-664,632,852,130),(-653,669,918,92)]),cloth,21,5)
    g.loft_cm([(212,-620,416,146,175),(370,-654,404,179,223),(680,-681,448,155,196),
            (838,-668,596,139,138),(876,-669,652,123,110)],cloth,29)
    g.loft_cm([(838,-666,641,92,91),(913,-640,693,99,88),(1012,-631,731,149,84),
            (1108,-641,760,149,62),(1182,-639,765,139,49),(1210,-640,760,113,31)],bronze,32)
    for x,tip,r,drift in [(-7.53,13.40,.314,-.17),(-6.86,14.01,.35,-.05),
             (-6.13,14.30,.36,.12),(-5.43,14.09,.35,.09)]:
        g.tube([(x,7.71,11.34,.41),(x,7.70,11.95,r),(x+.52*drift,7.79,(12+tip)*.5,r*.91),
                (x+drift,7.93,tip-.25,r*.79),(x+drift,7.99,tip-.08,r*.57),(x+drift,8.,tip,.05)],bronze)
    g.tube(cm([(-585,747,940,47),(-526,780,1013,59),(-474,801,1100,41),
            (-450,809,1178,31),(-449,813,1199,14)]),bronze,11,4)
    g.egg((-6.39,8.14,10.65),(.62,.12,.62),burnished,21,9)
    for a in np.arange(8)*tau/8:
        g.tube([(-6.39,8.25,10.65,.038),(-6.39+.55*cos(a),8.225,10.65+.55*sin(a),.04)],bronze,6,1)

    # Open left hand
    g.tube(cm([(673,3,550,171),(724,264,501,181),(709,420,495,151),
            (645,550,483,132)]),cloth,21,5)
    g.tube(cm([(681,453,494,94),(630,578,484,101),(581,675,451,112)]),bronze,15,3)
    g.egg((5.58,7.24,4.42),(1.52,1.51,.62),bronze,24,14)
    g.egg((5.52,7.27,5.),(.55,.53,.13),burnished)
    for j in range(4):
        x=4.49+.63*j
        y=10.52-.065*(j-1)**2-.12*j
        r=.34-.014*j
        g.tube([(x,7.81,4.39,r*1.29),(x-.05,8.66,4.31,r),(x-.20,9.42,4.21,r*.94),
                (x-.26,y-.32,4.04,r*.79),(x-.3,y,4.16,.066)],bronze,11,3)
    g.tube(cm([(476,688,472,56),(407,744,486,47),(357,817,498,36),(324,867,518,9)]),bronze,11,4)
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
    robes(g,bronze,cloth)
    mudras(g,bronze,cloth,burnished)
    g.finish()

    g=Group('莲花座',B,BASIS)
    g.loft_cm([(753,0,0,900,900),(781,0,0,982,982),(962,0,0,1029,1029),
            (1054,0,0,1067,1067),(1081.9,0,0,1019,1019)],shade,80,3)
    # Both tiers share one fluted petal profile.
    x,y=circle(30)
    z,dist,wide,bulge=spline(cm([(0,929,112,27),(55,972,150,43),(200,1031,185,72),
                                  (252,1072,161,57),(288,1071,104,38),(316,1098,12,18)]),3).T[:,:,None]
    w=wide*y
    radius=dist+bulge*x+.082*np.cos(w*10)*np.maximum(x,0)
    for tier,m in enumerate((bronze,cloth)):
        r=radius-.24*tier
        height=np.broadcast_to(z+7.62+.16*tier,r.shape)
        for j in range(18):
            a=tau*(j+.5*tier)/18
            c,s=cos(a),sin(a)
            g.rings(np.stack((c*r-s*w,s*r+c*w,height),axis=-1),m)
    g.finish()

def dais(ctx):
    def point(x,y,z): return B+np.array([x,y,z])@BASIS
    def cyl(*args): ctx.cyl('天坛',*args)
    stone='#bba88b'
    marble='#d9d0bc'
    for layer,(z0,z1,r,count) in enumerate([(-4.,0.,26.5,96),(0.,3.64,18.43,72),(3.64,7.6,13.29,52)]):
        cyl(point(0,0,z0),point(0,0,z1),r,'#95826c',96,r-.22)
        for dz,offset,matkey in [(-.66,-.05,stone),(-.35,.14,marble),(-.16,.32,stone)]:
            cyl(point(0,0,z1+dz),point(0,0,z1+dz+.16),r+offset,matkey,96)
        def rail(a,h): return point((r-.24)*sin(a),(r-.24)*cos(a),z1+h)
        for i in range(count):
            a=tau*i/count+.5*tau/count
            b=a+tau/count
            if abs(sin(a+tau/(2*count)))*(r-.23)<(5.5 if layer==0 else 2.) and cos(a)>.1:
                continue
            cyl(rail(a,-.06),rail(a,1.12),.19,marble,6,.135)
            cyl(rail(a,1.12),rail(a,1.31),.15,marble,6,.055)
            for h in (.21,.80):
                cyl(rail(a,h),rail(b,h),.118,marble,6)
            mid=(a+b)*.5
            cyl(rail(mid,.19),rail(mid,.82),.115,marble,5)
    for i in range(36):
        a=(i+.5)*tau/36
        for h,r in ((.51,18.4),(7.08,13.2)):
            x,y=sin(a)*r,cos(a)*r
            cyl(point(x,y,h-.34),point(x,y,h),.15,stone,7,.34)
    for n,y,z,run,rise,w,t in [(18,24,0,.296,.196,.34,.46),(22,18.42,3.52,.265,.182,.37,.45)]:
        for k in range(n):
            ctx.box('天坛阶',point(0,y-k*run,z+rise*k),[3.3,w,t],marble,-ac)
    for i in range(268):
        t=i/267
        depth=25.+t*113.5
        h=.05-t*41.42
        ctx.box('登山石阶',point(0,depth,h-1.96),[8.5,.47,3.96],marble if i%16==0 else stone,-ac)
    for side in [-4.12,-.58,.58,4.12]:
        pts=[]
        for k in range(47):
            depth=25.+k*113.5/46
            h=.1-41.42*k/46
            p=point(side,depth,h)
            q=point(side,depth,h+1.10)
            cyl(p,q,.149,marble,6)
            pts.append(q)
        ctx.line('扶手',pts,.124,marble,6)
    for angle in (-35,-55,-75,35,55,75):
        a=radians(angle)
        p=point(21.45*sin(a),21.45*cos(a),0)
        def at(z): return p+[0,0,z]
        cyl(p,at(.64),1.26,'#8f7652',10)
        cyl(at(.6),at(2.6),.86,'#66513c',11,.40)
        ctx.sphere('六天母',at(2.93),(.41,.41,.51),'#5e5344',9)
        cyl(at(2.05),p+(B-p)*.067+[0,0,2.63],.21,'#5e5344',8,.16)

def monastery(ctx):
    # Footprints of the two axial halls based on ways 46486825 and 486775882.
    for start,x,y,w,d,h,base in [(1970,-26458.27,-4007.06,26.82,12.66,18.,443.6),
                                   (2014,-26424.97,-4005.37,34.9,30.37,33.,443.7)]:
        if not ctx.visible(start):continue
        angle=.05
        co,si=cos(angle),sin(angle)
        def pt(a,b,c): return x+co*a-si*b,y+si*a+co*b,base+c
        ctx.box('石台',pt(0,0,-.8),(d+3.3,w+3.35,4.3),'#d4c2ac',angle)
        ctx.box('殿墙',pt(0,0,h*.38),(d-2,w-3,h*.71),'#ac4f2f',angle)
        for j in range(8):
            t=(j/7-.5)*(w-1.8)
            for sign in (-1,1):
                ctx.cyl('丹柱',pt(sign*d/2,t,1),pt(sign*d/2,t,h*.7),.49,'#902a17',10)
        rise=h*.23-.41
        for z,k in ((h*.60,.95),(h*.77,.83)):
            roof=[]
            for row in range(9):
                t=row/8
                a=d*k*.58*(1-t)
                for col in range(29):
                    u=col/14-1
                    roof.append((a,w*k*.62*(1-t*.46)*u,z+1.9*u**8*(1-t)+rise*t**1.62))
            faces=[(i-30,i-29,i,i-1) for i in range(30,len(roof)) if i%29]
            for side in (-1,1):
                v=[pt(side*a,b,c) for a,b,c in roof]
                ctx.mesh('歇山重檐',v,faces if side>0 else [q[::-1] for q in faces],'#d88927')
                ctx.line('飞檐',v[:29],.25,'#2e685e',8)
                ctx.line('正脊',v[-29:],.41,'#d2983b',8)
                for col in (0,28):
                    edge=v[col::29]
                    ctx.line('鸱尾',edge,.3,'#d2983b',8)
                    top=[pt(0,b,c-.1) for a,b,c in roof[col::29]]
                    ctx.mesh('歇山',edge+top,[(i,i+1,i+10,i+9) for i in range(8)],'#cc812a')
