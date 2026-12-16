from math import sin,cos,atan,atan2,pi,tau
import numpy as np
import bpy
from geometry import direct,link
from look import G,atmosphere
from shots.ngong import model as base
from shots.ngong.model import Group,mat,A,B,L,R,U,BASIS,camera,terrain
from shots.lion.weathered import _spheres

sag_factor=4*37.31
zero=(0,0,0)
unit=(1,1,1)
sides=(-1,1)
bsdf='Principled BSDF'

def finish(g):
    before=set(bpy.data.objects)
    g.finish()
    return set(bpy.data.objects)-before

def rope(s,lane=0):
    return A+s*U+R*lane-[0,0,sag_factor*s/L*(1-s/L)]

def move(ctx,g,grip=False):
    parts=finish(g)
    root=link('昂坪 · '+('滚轮吊头' if grip else '垂悬车体'),None)
    for ob in parts: ob.parent=root
    def pose(f):
        s=350+3.8*(f-6180.5)/60
        pitch=atan(U[2]-sag_factor/L*(1-2*s/L)) if grip else 0
        return rope(s,3.7),(pitch,0,atan2(R[1],R[0])),unit
    return ctx.key_object(root,pose)

class Shader(G):
    def node(self,k,*values,**inputs):
        n=super().node(k)
        for i,v in enumerate(values): self.feed(v,n.inputs[i])
        for key,v in inputs.items(): self.feed(v,n.inputs[key])
        return n

    def scale(self,pos,xyz):
        n=self.node('VectorMath',pos,xyz)
        n.operation='MULTIPLY'
        return n.outputs[0]

    def add(self,a,b,k):
        return self.fn('ADD',a,self.fn('MULTIPLY',b,k))

    def blend(self,a,b,t):
        return self.add(self.fn('MULTIPLY',a,t),b,1-t)

    def bump(self,p,h,s,d):
        n=self.node('Bump',Height=h,Strength=s,Distance=d)
        self.feed(n.outputs[0],p['Normal'])

def surface(m):
    g=Shader(m)
    return g,g.t.nodes[bsdf].inputs,g.node('TexCoord').outputs['Object']

def weather(m):
    g,p,pos=surface(m)
    statue=any(k in m.name for k in ('青铜','刻线','螺髻','鎏金面','磨光铜'))
    ox=g.noise(pos,.51 if statue else 2.7,5,.61)
    fine=g.noise(pos,8 if statue else 39,4,.53)
    rain=g.noise(g.scale(pos,(2.3,2.3,.25)),1.6 if statue else 6)
    color=p['Base Color']
    mid=tuple(color.default_value)
    if statue:
        dark,pale=('473124','b28356') if '鎏金面' in m.name else ('2d312e','8f7051')
    else:
        dark,pale=([c*k for c in mid] for k in (.4,1.68))
    g.feed(g.ramp(g.blend(ox,rain,.56),[(.24,dark),(.48,mid),(.71,pale)]),color)
    rough=p['Roughness']
    g.feed(g.add(rough.default_value-.13,fine,.28),rough)
    g.bump(p,fine,.24 if statue else .16,.028 if statue else .0017)
    if '蓝漆' in m.name or '铝' in m.name: p['Coat Weight'].default_value=.36

def glass_material():
    m=mat('车窗 · 夹胶玻璃','#53616d',.67,.085)
    g,p,pos=surface(m)
    p['Coat Weight'].default_value=.9
    p['Coat Roughness'].default_value=.047
    warp=g.noise(pos,1.7,3,.44)
    marks=g.noise(pos,34,2)
    wet=g.noise(g.scale(pos,(39,39,2.8)),1,3,.43)
    g.bump(p,g.add(warp,wet,.028),.25,.0097)
    g.feed(g.add(.023,marks,.077),p['Roughness'])
    reflect=g.node('Fresnel',IOR=1.61)
    mix=g.node('MixShader')
    through=g.node('BsdfTransparent',(.72,.85,.88,1))
    g.feed(g.add(.49,reflect.outputs[0],.43),mix.inputs[0])
    g.feed(through.outputs[0],mix.inputs[1])
    g.feed(g.t.nodes[bsdf].outputs[0],mix.inputs[2])
    g.feed(mix.outputs[0],g.t.nodes['Material Output'].inputs[0])
    return m

def mm(values):
    return np.asarray(values)/1000

def passengers(g):
    skin=mat('旅客 · 肤色','#bc8060',0,.58)
    hair=mat('旅客 · 头发','#2b211f',0,.65)
    coat=[mat('旅客 · 衣料',col,0,.68) for col in ['#855145','#b8a37d','#455665','#383438']]
    for idx,(x,y,top,aim) in enumerate([(.61,.37,-3.39,2.48),(.57,-.21,-3.51,2.98),(-.55,.38,-3.43,.86),(-.61,-.29,-3.37,.23)]):
        c=coat[idx]
        u,v=cos(aim),sin(aim)
        def point(a,b,z):
            return x+u*a/1000-v*b/1000,y+v*a/1000+u*b/1000,top+z/1000
        def ell(a,b,z,w,h,d,m):
            g.egg(point(a,b,z),mm((w,h,d)),m,15,9)
        def tube(path,m,n=10,k=3):
            g.tube([(*point(a,b,z),*mm(r)) for a,b,z,*r in path],m,n,k)
        tube([(-40,0,-430,82),(12,0,-230,76),(65,0,-55,63)],skin)
        ell(55,0,0,116,112,145,skin)
        ell(99,0,-60,78,82,89,skin)
        tube([(146,0,36,15),(185,0,-24,27),(157,0,-44,14)],skin)
        ell(34,0,71,133,127,104,hair)
        ell(-14,0,2,85,124,129,hair)
        if idx in (0,2):
            ell(-66,0,-82,82,131,167,hair)
            if idx==2:ell(-113,8,87,78,74,83,hair)
        ell(-6,0,-516,169,185,332,c)
        tube([(-25,-217,-304,54),(-19,-136,-273,97),(-10,0,-261,115),
              (-19,140,-274,91),(-31,208,-317,54)],c)
        for s in sides:
            ell(32,s*106,-27,30,26,47,skin)
            ell(155,s*52,6,11,17,8,hair)
            wrist=40 if idx==2 and s<0 else -468
            tube([(-24,s*186,-287,77),(64,s*207,-465,79),
                  (180,s*192,-495,65),(329,s*151,wrist-36,47)],c)
            ell(345,s*140,wrist,54,42,81,skin)
        if idx==2:
            device=mat('暗色手机','#212529',.52,.26)
            tube([(355,-129,-21,38,13),(362,-130,128,38,13)],device,8,1)
        tube([(28,-84,-160,33),(105,0,-220,25),(20,94,-160,35)],c)
        tube([(20,-104,-200,22),(-86,0,-171,26),(16,110,-210,20)],c)

def car(ctx):
    g=Group('昂坪 360 · 车厢',zero)
    navy=mat('蓝漆','#16406a',.42,.31)
    seal=mat('胶条','#171d23',.1,.58)
    steel=mat('阳极氧化铝','#acaba5',.66,.30)
    black=mat('吊架','#424749',.62,.38)
    glass=glass_material()
    # Cabin dimensions are in millimetres relative to the cable.
    def box(x,y,z,w,d,h,m,bevel=12):
        rings=[[(x+i*w/2,y+j*d/2,z+k*h/2) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))] for k in sides]
        g.rings(mm(rings),m,smooth=False,bevel=bevel/1000)

    def line(path,r,m,n=9,k=1):
        g.tube(mm([(*p,r) for p in path]),m,n,k)

    def slab(seq,m,bevel=0):
        rings=[]
        seq=mm(seq)
        if m==glass: seq=base.spline(seq,5)
        for z,w,b in seq:
            a,d=w-.101,b-.101
            ring=[(-a,-b,z),(a,-b,z),(w,-d,z),(w,d,z),(a,b,z),(-a,b,z),(-w,d,z),(-w,-d,z)]
            if m==glass:
                start,end=np.array(ring).reshape(4,2,3).transpose(1,0,2)
                normal=np.array([(0,-1,0),(1,0,0),(0,1,0),(-1,0,0)])
                t=np.linspace(0,1,13)[:,None]
                ring=((1-t)*start[:,None]+t*end[:,None]+normal[:,None]*.036*t*(1-t)).reshape(-1,3)
            rings.append(ring)
        g.rings(rings,m,cap=bool(bevel),smooth=m==glass,bevel=bevel/1000)

    slab([(-4840,895,780),(-4780,890,780),(-4320,973,875),(-4000,1019,929)],navy,10)
    slab([(-4910,910,791),(-4820,920,805)],steel,14)
    slab([(-4940,790,710),(-4900,840,750)],seal,11)
    slab([(-4040,1032,940),(-3973,1044,950)],steel,11)
    slab([(-4000,1022,933),(-3760,1045,948),(-3540,1042,950),(-3110,995,911),
          (-2970,971,904),(-2780,935,875)],glass)
    slab([(-2845,965,884),(-2795,964,892),(-2630,918,854)],navy,18)
    slab([(-2660,967,898),(-2605,980,905),(-2500,889,828)],steel,16)
    slab([(-2540,833,757),(-2440,763,716)],seal,14)
    slab([(-2430,746,692),(-2383,740,685)],steel,10)
    for z,a,b in [(-4710,920,803),(-4610,931,819),(-4500,955,844),(-4390,970,868),
                  (-4280,991,889),(-4170,1010,916),(-2970,988,911),(-2860,959,900)]:
        slab([(z,a,b),(z+21,a,b)],seal)
    for h in sides:
        for k in sides:
            path=[(-4890,860,736),(-4380,950,825),(-4000,1005,900),(-3670,1031,920),
                (-3190,975,890),(-2890,934,844),(-2550,891,801),(-2381,800,730)]
            line([(a*h,b*k,z) for z,a,b in path],67,steel,10,2)
            for dx,dy in ((0,120),(130,0)):
                line([((a-dx)*h,(b-dy)*k,z) for z,a,b in path[2:-1]],21,seal)
            for z,w,d in [(-2590,935,858),(-4820,895,790),(-3980,1032,940)]:
                g.egg(mm((h*(w-70),k*d,z)),(.025,)*3,black,8,4)
        for k in (-560,560):
            line([(k,h*936,-4010),(k,h*952,-3650),(k,h*900,-3050),(k,h*882,-2805)],19,seal)
        for k in (-470,0,470):
            line([(h*1020,k,-4010),(h*1055,k,-3620),(h*976,k,-3020),(h*946,k,-2805)],19,seal)
        box(0,h*890,-2936,1730,52,42,seal)
        box(0,h*890,-2830,1760,42,41,black)
        box(h*987,0,-2925,34,1640,39,seal)
        box(0,h*727,-2397,1650,37,39,black)
        box(h*773,0,-2438,46,1430,130,steel)
        box(h*735,0,-4440,410,1310,170,seal)
    for j in range(14):
        for h in sides:
            box(-780+120*j,h*894,-2889,14,24,125,seal,3)
    box(0,0,-2358,480,890,140,black)
    box(0,0,-2293,320,520,180,steel)
    for h in sides:
        box(0,160*h,-2180,155,118,340,black)
        line([(0,150*h,-2100),(612,150*h,-1740)],35,steel)
        line([(0,145*h,-2040),(-170,550*h,-2340)],25,black)
    g.tube(mm([(0,0,-2120,100),(113,0,-2000,115),(637,0,-1620,90),
            (752,0,-1480,92),(773,0,-460,101),(690,0,-180,134),
            (330,0,-123,120),(40,0,-160,130)]),steel,11,4)
    for h in sides:
        for x in (-732,732):
            box(x,883*h,-2580,84,77,143,steel,13)
            for z in (-2630,-2536):
                line([(x,902*h,z),(x,934*h,z)],15,black,6)
        for x in (-8,8):
            line([(x,h*826,-4770),(x,h*871,-4450),(x,h*948,-4050)],9,seal)
        for k in range(7):
            z=-4735+98*k
            y=h*(790+150*(z+4780)/780)
            line([(-809,y,z),(810,y,z)],10,black,7)
        for y in (-640,640):
            for z in (-4510,-4190):
                x0=954+(z+4510)*.135
                box(x0*h,y,z,29,180,57,steel,8)
                for a in (-60,60):
                    line([((x0+12)*h,y+a,z),((x0+26)*h,y+a,z)],11,seal,6)
        line([(734,38*h,-1550),(760,56*h,-300)],21,black)
        line([(2,210*h,-2200),(240,230*h,-2090),(640,67*h,-1710)],18,black)
        for j in range(6):
            line([(x,h*(210+j*70),-2366) for x in (-670,670)],18,black,7)
    passengers(g)
    body=move(ctx,g)
    lamp=bpy.data.lights.new('车内顶灯','AREA')
    lamp.shape='RECTANGLE'
    lamp.size=.81
    lamp.size_y=.24
    lamp.color=(1.,.74,.50)
    lamp.energy=2.4
    lamp.use_custom_distance=True
    lamp.cutoff_distance=1.54
    ob=link(lamp.name,lamp)
    ob.parent=body
    ob.location=(0,.16,-2.89)

    g=Group('昂坪 360 · 吊头',zero)
    for h in sides:
        line([(38,260*h,-300),(34,490*h,-30)],61,black)
        line([(690,91*h,-290),(0,236*h,-310)],31,black)
        for i in range(5):
            y=h*(121+i*122)
            z=94
            line([(-146,y,z),(146,y,z)],64,seal,17)
            line([(-177,y,z),(177,y,z)],46,steel,15)
            for s in sides:
                line([(s*151,y,z),(s*189,y,z)],23,black,6)
        box(0,326*h,-79,235,540,55,steel,9)
    line([(89,-630,-59),(90,630,-59)],66,steel)
    line([(-150,-396,-330),(-150,396,-330)],67,black)
    for sign in sides:
        line([(115,270*sign,-50),(60,210*sign,-190),(-64,210*sign,-320)],54,steel,12)
        line([(-160,sign*295,-320),(72,295*sign,-320)],49,steel,12)
    line([(0,-320,-369),(0,320,-369)],38,seal,10)
    move(ctx,g,True)

def cable(ctx):
    wire=mat('钢索','#504c42',.74,.43)
    guide=Group('昂坪360 · 双索',A)
    for lane in (-3.7,3.7):
        for r,offset in ((.031,0.),(.021,.32)):
            pts=[(*(rope(s,lane)-A-[0,0,offset]),r) for s in np.linspace(0,L,941)]
            guide.tube(pts,wire,12,1)
    guide.finish()
    car(ctx)

def copper(ctx):
    before=set(bpy.data.materials)
    base.statue(3)
    made=set(bpy.data.materials)-before
    get=lambda name:next(m for m in made if m.name.endswith(name))
    cast,shaded,buff,skin=map(get,('袈裟','刻线','磨光铜','鎏金面'))
    skin.node_tree.nodes[bsdf].inputs['Base Color'].default_value=(.291,.161,.075,1.)
    g=Group('天坛大佛 · 浮雕',B+[0,0,10.819],BASIS)
    for j in range(5):
        g.tube([(-4.5,1.75,5.6-j*.38,.032),(-2.69,3.48,5.91-.57*j,.108),
                (-.14,4.09,6.86-.82*j,.13),(1.78,3.71,8.12-.84*j,.156),
                (3.21,2.59,10.31-.96*j,.116),(3.66,1.96,12.78-.87*j,.042)],cast,13,7)
    for j in range(5):
        g.tube([(5.06+j*.17,1.41,11.48,.058),(6.16+j*.18,2.14,8.14,.115),
                (6.97+.21*j,2.91,6.18,.18),(7.62+.23*j,3.24,4.18-.12*j,.095),
                (7.89+.24*j,3.02,2.31,.037)],cast,9,5)
    for s in sides:
        g.tube([(s*.4,3.62,18.57,.032),(s*.94,3.44,18.72,.076),
                (s*1.63,3.025,18.82,.095),(s*2.21,2.56,18.64,.024)],skin,10,5)
        g.tube([(s*.58,3.54,18.14,.023),(s*1.18,3.34,18.115,.057),
                (s*1.68,3.07,18.17,.061),(s*2.12,2.65,18.36,.013)],shaded,8,5)
        g.egg((s*.38,3.92,16.83),(.104,.073,.065),shaded,12,6)
    for a in (0,1):
        g.tube([(-6.39+.52*cos(t),8.239-.018*a,10.65+.52*sin(t),.031)
                for t in np.linspace(pi*a,pi+pi*a,17)],buff,7,1)
    for x in (-7.53,-6.86,-6.13,-5.43):
        for z in (11.87,12.48):
            g.tube([(x-.2,8.,z,.016),(x,8.101,z-.04,.028),(x+.22,8.,z+.04,.016)],cast,7,3)
    g.finish()
    base.dais(ctx)
    slab=mat('石阶勾缝','#65584b',0.,.78)
    for radius,z,h in [(18.4,.08,3.09),(13.23,3.74,3.17)]:
        for j in range(60):
            t=j*tau/60
            v=np.array([cos(t),sin(t),0])
            ctx.cyl('花岗岩接缝',B+radius*v+[0,0,z],B+(radius-.16)*v+[0,0,z+h],.033,slab,6)
        for j in range(1,4):
            r=radius-.051*j
            path=[B+[r*cos(t),r*sin(t),z+.76*j] for t in np.linspace(0,tau,121)]
            ctx.line('花岗岩横缝',path,.034,slab,5)

def forest(ctx):
    rng=np.random.default_rng(20060918)
    rand=rng.uniform
    ico,faces=next(_spheres())
    # The first three of each four child triangles start at the parent corners.
    ico=ico[:12]
    faces=faces.reshape(-1,4,3)[:,:3,0].astype('i')

    def direction(a,t):
        return np.stack((np.cos(t)*np.cos(a),np.cos(t)*np.sin(a),np.sin(t)),-1)

    def facets(tag,center,radii):
        n=center.size//3
        a=rand(0,tau,(n,1))
        v=ico+rng.normal(0,.103,(n,12,3))
        x,y=v[:,:,0],v[:,:,1]
        v[:,:,0],v[:,:,1]=np.cos(a)*x-np.sin(a)*y,np.sin(a)*x+np.cos(a)*y
        shell=center.reshape(n,1,3)+radii.reshape(n,1,3)*v
        idx=faces+12*np.arange(n,dtype='i')[:,None,None]
        direct('山坡 · '+tag,shell,idx,3,[m],smooth=True).location=B

    def quads(tag,*points):
        v=np.stack(points,1)
        direct('山坡 · '+tag,v,np.arange(v.size//3,dtype='i'),4,[m]).location=B

    # Both ridges share one random sequence, including all branch and leaf draws.
    for near,count,lo,hi,r1,r2,off,leaves in (
        (True,5170,305,495,.69,1.71,12,13),
        (False,4630,818,1081,1.42,4.05,13,8)):
        d=rand(lo,hi,count)
        dx=rand(-.161,.161,count)*d-26795-B[0]
        dy=-3182-d-B[1]
        x,y=dx+B[0],dy+B[1]
        i,j=np.floor(x/10)*10,np.floor(y/10)*10
        dz=np.zeros(count)
        for h in (0,10):
            for k in (0,10):
                z=np.array([ctx.z(a,b) for a,b in zip(i+h,j+k)])
                dz+=z*(1-abs(x-i-h)*.1)*(1-abs(y-j-k)*.1)
        u=dx+6.2*np.cos(.112*dy)+3.13*np.sin(.241*dy-.38*dx)
        v=dy+4.8*np.sin(.077*dx+.076*dy)
        field=.77*np.sin(.15*u-.163*dy)+np.cos(.14*v)+.48*np.sin(.107*dx+.262*v)
        mask=(dz>485-.075*d)&(field+1.79>rand(-1,.5,count))&(np.hypot(dx,dy)>32.8)
        mask&=~((abs(dx*base.C-dy*base.S)<8)&(dy>0)&(dy<108))
        r=rand(r1,r2,count)*np.clip(1+.14*field,.52,1.27)
        r[(abs(dx)<28)&(dy>0)]*=.68
        size=r[mask,None]
        canopy=np.stack((dx,dy,dz-B[2]),1)[mask]
        n=len(canopy)
        ctx.stats['ngong_shrubs' if near else 'ngong_broadleaf']=n

        m=mat('山坡灌木' if near else '常绿林','#526739',0,.81)
        g,p,pos=surface(m)
        value=g.blend(g.noise(pos,.053,4,.64),g.noise(pos,1.12 if near else .73,4,.59),.52)
        palette=[(.22,'10231c'),(.38,'1d3426'),(.51,'30452c'),(.62,'495535'),(.74,'737044')] if near else [
            (.23,'102319'),(.41,'1d3823'),(.50,'32482a'),(.61,'4f5d34'),(.74,'737749')]
        g.feed(g.ramp(value,palette),p['Base Color'])
        g.bump(p,g.noise(pos,3.9,3,.67),.88,.21)
        p['Specular IOR Level'].default_value=.14
        atmosphere(ctx,g,g.t.nodes[bsdf])

        spread=size*rand([1.18,.92,.45],[1.75,1.43,.81],(n,3))
        spread[:,2]*=.87 if near else 1.16
        canopy[:,2]+=size[:,0]*rand(.02,.31 if near else .68,n)
        facets('绿篱' if near else '阔叶',canopy,spread)
        shape=n,off
        ray=direction(rand(0,tau,shape),rand(-.24,1.39,shape))
        clump=canopy[:,None]+spread[:,None]*ray*rand(.58,1.01,(n,off,1))
        sub=spread[:,None]*rand(.19,.48,ray.shape)
        facets('冠层',clump,sub)

        branch=ray*rand(.67,1.53,(n,off,1))*sub
        branch[:,:,2]+=rand(.075,.32 if near else .42,shape)
        a=clump.reshape(-1,3)
        b=(clump+branch).reshape(-1,3)
        delta=b-a
        side=np.cross([0,0,1],delta)
        side/=np.linalg.norm(side,axis=1,keepdims=True)+.001
        split=b+side*rand(-.22,.22,(len(b),1))-.14*delta
        ridge=a+.55*delta
        quads('分枝',a-.023*side,a+.023*side,b+.008*side,b-.008*side,
              ridge-.016*side,ridge+.016*side,split+.007*side,split-.007*side)

        shape=len(b),leaves,1
        tip=np.where(rng.random(shape)>.5,b[:,None],split[:,None])
        start=(tip-delta[:,None]*rand(-.04,.7,shape)).reshape(-1,3)
        t=rand(-.5,1.3,len(start))
        az=rand(0,tau,len(start))
        scale=rand(.41,1.91,(len(start),1))*(.163 if near else .208)
        u=direction(az,t)*scale
        v=np.stack((-np.sin(az),np.cos(az),az*0),1)*scale*.295
        quads('枝梢',start,start+.57*u-v,start+u-[0,0,.039],start+.42*u+v)

def drifting_clouds(ctx):
    m=bpy.data.materials.new('木鱼峰 · 湿雾云带')
    m.use_nodes=True
    g=Shader(m)
    g.t.nodes.remove(g.t.nodes[bsdf])
    coords=g.node('TexCoord').outputs
    dist=g.node('VectorMath',coords['Generated'],(.5,)*3)
    dist.operation='DISTANCE'
    border=g.fn('MAXIMUM',0,g.fn('SUBTRACT',1,g.fn('MULTIPLY',dist.outputs[1],2.14)))
    flow=g.scale(coords['Object'],(.038,.048,.064))
    cloud=g.blend(g.noise(flow,1,4,.57),g.noise(flow,.29,3,.56),.72)
    density=g.fn('MULTIPLY',g.fn('MAXIMUM',0,g.fn('SUBTRACT',cloud,.438)),border)
    scatter=g.node('VolumeScatter',Color=(.98,.971,.956,1),Anisotropy=.21)
    g.feed(g.fn('MULTIPLY',density,.25),scatter.inputs['Density'])
    g.feed(scatter.outputs[0],g.t.nodes['Material Output'].inputs['Volume'])
    layers=[(-26908,-3960,460,154,52,24),(-26695,-4016,464,115,42,26),
            (-26704,-4510,483,370,89,41),(-26893,-3770,453,177,64,22),
            (-26712,-3870,439,113,39,16),(-26945,-4710,515,272,55,24),
            (-26835,-3638,466,88,48,15),(-26764,-3700,453,105,49,25)]
    for i,(x,y,z,*size) in enumerate(layers):
        group=Group('山间流云 %02d'%i,(x,y,z))
        group.egg(zero,size,m,22,16)
        ob,=finish(group)
        def drift(f,x=x,y=y,z=z,i=i):
            dt=(f-6180.5)/60
            return (x+(1.3+.17*i)*dt,y+.42*dt,z+.12*dt),zero,unit
        ctx.key_object(ob,drift)

def build(ctx):
    before=set(bpy.data.materials)
    if ctx.visible(1970): base.monastery(ctx)
    if ctx.visible(1993): copper(ctx)
    if ctx.visible(2006): cable(ctx)
    for m in set(bpy.data.materials)-before:
        p=m.node_tree.nodes.get(bsdf)
        if p and '夹胶' not in m.name:
            if '旅客' not in m.name: weather(m)
            atmosphere(ctx,G(m),p)
    forest(ctx)
    drifting_clouds(ctx)
