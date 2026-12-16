"""Ngong Ping · 5941–6420. All masses persist for the entire sequence. See NOTES.md."""
import math
from math import sin, cos, atan2, atan, pi, tau
import numpy as np
from shots.ngong import model as base
from shots.ngong.model import Group,mat,A,B,L,R,U,BASIS,camera,terrain

# The shot calibration is fixed to base.camera; only the loaded rope sag changes.
SAG=37.31
def rope(s,lane=0.):
    return A+s*U+R*lane-np.array([0.,0.,4*SAG*s/L*(1.-s/L)])

def s_at(f):
    return 350+3.8*(f-6180.5)/60.

def travel(f,grip):
    s=s_at(f)
    grade=U[2]-4*SAG/L*(1-2*s/L)
    return tuple(rope(s,3.7)),(atan(grade) if grip else 0.,0.,atan2(R[1],R[0])),(1.,1.,1.)

def add_motion(ctx,g,grip):
    import bpy
    before=set(bpy.data.objects)
    g.finish()
    parts=set(bpy.data.objects)-before
    root=bpy.data.objects.new('昂坪 · '+('滚轮吊头' if grip else '垂悬车体'),None)
    bpy.context.scene.collection.objects.link(root)
    for ob in parts: ob.parent=root
    ctx.key_object(root,lambda f:travel(f,grip))
    return root

def bump(g,p,value,strength,distance):
    n=g.node('Bump')
    n.inputs['Strength'].default_value=strength
    n.inputs['Distance'].default_value=distance
    g.feed(value,n.inputs['Height'])
    g.feed(n.outputs[0],p.inputs['Normal'])

def weather(m):
    from look import G,rgb
    g=G(m)
    p=m.node_tree.nodes['Principled BSDF']
    pos=g.node('TexCoord').outputs['Object']
    statue=any(name in m.name for name in ('青铜','刻线','螺髻','鎏金面','磨光铜'))
    warm='鎏金面' in m.name
    original=tuple(p.inputs['Base Color'].default_value)
    ox=g.noise(pos,.51 if statue else 2.7,5,.61)
    fine=g.noise(pos,8 if statue else 39.,4,.53)
    streak=g.node('VectorMath')
    streak.operation='MULTIPLY'
    g.feed(pos,streak.inputs[0])
    streak.inputs[1].default_value=(2.3,2.3,.25)
    rain=g.noise(streak.outputs[0],1.6 if statue else 6.,3)
    value=g.fn('ADD',g.fn('MULTIPLY',ox,.56),g.fn('MULTIPLY',rain,.44))
    dark=tuple(c*.40 for c in original[:3])+(1.,)
    pale=tuple(c*1.68 for c in original[:3])+(1.,)
    if statue:
        dark=rgb('473124' if warm else '2d312e')
        pale=rgb('b28356' if warm else '8f7051')
    ramp=g.ramp(value,[(.24,dark),(.48,original),(.71,pale)])
    g.feed(ramp,p.inputs['Base Color'])
    rough=p.inputs['Roughness'].default_value
    g.feed(g.fn('ADD',rough-.13,g.fn('MULTIPLY',fine,.28)),p.inputs['Roughness'])
    bump(g,p,fine,.24 if statue else .16,.028 if statue else .0017)
    if ('蓝漆' in m.name or '铝' in m.name): p.inputs['Coat Weight'].default_value=.36

def glass_material():
    from look import G
    m=mat('车窗 · 夹胶玻璃','#53616d',.67,.085)
    g=G(m)
    p=m.node_tree.nodes['Principled BSDF']
    p.inputs['Coat Weight'].default_value=.9
    p.inputs['Coat Roughness'].default_value=.047
    pos=g.node('TexCoord').outputs['Object']
    warp=g.noise(pos,1.7,3,.44)
    marks=g.noise(pos,34.,2)
    streak=g.node('VectorMath')
    streak.operation='MULTIPLY'
    g.feed(pos,streak.inputs[0])
    streak.inputs[1].default_value=(39.,39.,2.8)
    wet=g.noise(streak.outputs[0],1.,3,.43)
    ripple=g.fn('ADD',warp,g.fn('MULTIPLY',wet,.028))
    bump(g,p,ripple,.25,.0097)
    g.feed(g.fn('ADD',.023,g.fn('MULTIPLY',marks,.077)),p.inputs['Roughness'])
    reflect=g.node('Fresnel')
    reflect.inputs['IOR'].default_value=1.61
    mix=g.node('MixShader')
    through=g.node('BsdfTransparent')
    through.inputs[0].default_value=(.72,.85,.88,1.)
    g.feed(g.fn('ADD',.49,g.fn('MULTIPLY',reflect.outputs[0],.43)),mix.inputs[0])
    g.feed(through.outputs[0],mix.inputs[1])
    g.feed(p.outputs[0],mix.inputs[2])
    g.feed(mix.outputs[0],m.node_tree.nodes['Material Output'].inputs[0])
    return m

def passengers(g):
    # Seated adults, head size, shoulder spans, hair, posture and clothing vary per seat.
    skin=mat('旅客 · 肤色','#bc8060',0,.58)
    hair=mat('旅客 · 头发','#2b211f',0,.65)
    coat=[mat('旅客 · 衣料',col,0,.68) for col in ['#855145','#b8a37d','#455665','#383438']]
    for idx,(x,y,top,aim) in enumerate([(.61,.37,-3.39,2.48),(.57,-.21,-3.51,2.98),(-.55,.38,-3.43,.86),(-.61,-.29,-3.37,.23)]):
        c=coat[idx]
        direction=np.array([cos(aim),sin(aim),0.])
        tangent=np.array([-sin(aim),cos(aim),0.])
        P=lambda a,b,z: np.array((x,y,top+z))+direction*a+tangent*b
        def ell(a,b,z,d,m):
            g.egg(P(a,b,z),d,m,15,9)
        def tube(pts,m):
            g.tube([(*P(*p[:3]),p[3]) for p in pts],m,10,3)
        tube([(-.04,0,-.43,.082),(.012,0,-.23,.076),(.065,0,-.055,.063)],skin)
        # Head, jaw, nasal bridge, ears, eye line and hair cap.
        ell(.055,0,0,(.116,.112,.145),skin)
        ell(.099,0,-.060,(.078,.082,.089),skin)
        tube([(.146,0,.036,.015),(.185,0,-.024,.027),(.157,0,-.044,.014)],skin)
        ell(.034,0,.071,(.133,.127,.104),hair)
        ell(-.014,0,.002,(.085,.124,.129),hair)
        if idx in (0,2):
            ell(-.066,0,-.082,(.082,.131,.167),hair)
            if idx==2:ell(-.113,.008,.087,(.078,.074,.083),hair)
        ell(-.006,0,-.516,(.169,.185,.332),c)
        tube([(-.025,-.217,-.304,.054),(-.019,-.136,-.273,.097),(-.01,0,-.261,.115),
              (-.019,.14,-.274,.091),(-.031,.208,-.317,.054)],c)
        for side in (-1,1):
            ell(.032,side*.106,-.027,(.03,.026,.047),skin)
            ell(.155,side*.052,.006,(.011,.017,.008),hair)
            wrist=.04 if idx==2 and side<0 else -.468
            tube([(-.024,side*.186,-.287,.077),(.064,side*.207,-.465,.079),
                  (.18,side*.192,-.495,.065),(.329,side*.151,wrist-.036,.047)],c)
            ell(.345,side*.14,wrist,(.054,.042,.081),skin)
        if idx==2:
            device=mat('暗色手机','#212529',.52,.26)
            g.tube([(*P(.355,-.129,-.021),.038,.013),(*P(.362,-.13,.128),.038,.013)],device,8,1)
        tube([(.028,-.084,-.16,.033),(.105,0,-.22,.025),(.02,.094,-.16,.035)],c)
        tube([(.02,-.104,-.20,.022),(-.086,0,-.171,.026),(.016,.11,-.21,.02)],c)

def car(ctx):
    g=Group('昂坪 360 · 车厢',(0.,0.,0.))
    navy=mat('蓝漆','#16406a',.42,.31)
    seal=mat('胶条','#171d23',.1,.58)
    steel=mat('阳极氧化铝','#acaba5',.66,.30)
    black=mat('吊架','#424749',.62,.38)
    glass=glass_material()
    def box(p,d,m,bevel=.012):
        x,y,z=p
        w,b,h=np.array(d)*.5
        rings=[[(x-w,y-b,u),(x+w,y-b,u),(x+w,y+b,u),(x-w,y+b,u)] for u in (z-h,z+h)]
        g.rings(rings,m,smooth=False,bevel=bevel)
    def line(path,r,m,n=9):
        g.tube([(*p,r) for p in path],m,n,1)
    def slab(seq,m,cap=True,bevel=.0):
        rings=[]
        if m==glass:
            seq=base.spline(seq,5)
        for z,w,b in seq:
            cut=.101
            corners=[(-w+cut,-b,z),(w-cut,-b,z),(w,-b+cut,z),(w,b-cut,z),
                          (w-cut,b,z),(-w+cut,b,z),(-w,b-cut,z),(-w,-b+cut,z)]
            if m==glass:
                ring=[]
                for j,c in enumerate(corners):
                    if j%2:
                        ring.append(c)
                        continue
                    outward=np.array([(0.,-1.,0.),(1.,0.,0.),(0.,1.,0.),(-1.,0.,0.)][j//2])
                    for f in np.linspace(0.,1.,13)[:-1]:
                        ring.append((1.-f)*np.array(c)+f*np.array(corners[j+1])+outward*.036*f*(1-f))
                corners=ring
            rings.append(corners)
        g.rings(rings,m,cap=cap,smooth=m==glass,bevel=bevel)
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
    # Door reveal, hinge plates, hex heads, drainage channel, louvre fins.
    for h in (-1,1):
        for x in (-.732,.732):
            box((x,.883*h,-2.58),(.084,.077,.143),steel,.013)
            for z in (-2.63,-2.536):
                line([(x,.902*h,z),(x,.934*h,z)],.015,black,6)
        for x in (-.008,.008):
            line([(x,h*.826,-4.77),(x,h*.871,-4.45),(x,h*.948,-4.05)],.009,seal)
        for k in range(7):
            z=-4.735+.098*k
            v=(z+4.78)/.78
            line([(-.809,h*(.79+.15*v),z),(.81,h*(.79+.15*v),z)],.010,black,7)
        for y in (-.64,.64):
            for z in (-4.51,-4.19):
                x0=.954+(z+4.51)*.135
                box((x0*h,y,z),(.029,.18,.057),steel,.008)
                for a in (-.06,.06):
                    line([((x0+.012)*h,y+a,z),((x0+.026)*h,y+a,z)],.011,seal,6)
        line([(.734,.038*h,-1.55),(.76,.056*h,-.3)],.021,black)
        line([(.002,.21*h,-2.20),(.24,.23*h,-2.09),(.64,.067*h,-1.71)],.018,black)
        for j in range(6):
            line([(-.67,h*(.21+j*.07),-2.366),(.67,h*(.21+j*.07),-2.366)],.018,black,7)
    passengers(g)
    body=add_motion(ctx,g,False)
    import bpy
    # Small warm LED beneath roof; it rides with the cabin and lights the occupants only.
    lamp=bpy.data.lights.new('车内顶灯','AREA')
    lamp.shape='RECTANGLE'
    lamp.size=.81
    lamp.size_y=.24
    lamp.color=(1.,.74,.50)
    lamp.energy=2.4
    lamp.use_custom_distance=True
    lamp.cutoff_distance=1.54
    ob=bpy.data.objects.new(lamp.name,lamp)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent=body
    ob.location=(0.,.16,-2.89)
    g=Group('昂坪 360 · 吊头',(0.,0.,0.))
    # Closely spaced roller bogies follow the derivative of the loaded cable.
    for h in (-1,1):
        line([(.038,.26*h,-.3),(.034,.49*h,-.03)],.061,black)
        line([(.69,.091*h,-.29),(.0,.236*h,-.31)],.031,black)
        for i in range(5):
            y=h*(.121+i*.122)
            z=.094
            line([(-.146,y,z),(.146,y,z)],.064,seal,17)
            line([(-.177,y,z),(.177,y,z)],.046,steel,15)
            for side in (-1,1):
                line([(side*.151,y,z),(side*.189,y,z)],.023,black,6)
        box((0,.326*h,-.079),(.235,.54,.055),steel,.009)
    line([(.089,-.63,-.059),(.09,.63,-.059)],.066,steel)
    line([(-.15,-.396,-.33),(-.15,.396,-.33)],.067,black)
    for sign in (-1,1):
        line([(.115,.27*sign,-.05),(.06,.21*sign,-.19),(-.064,.21*sign,-.32)],.054,steel,12)
        line([(-.16,sign*.295,-.32),(.072,.295*sign,-.32)],.049,steel,12)
    line([(0,-.32,-.369),(0,.32,-.369)],.038,seal,10)
    add_motion(ctx,g,True)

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
    import bpy
    before=set(bpy.data.materials)
    base.statue(3)
    made=set(bpy.data.materials)-before
    get=lambda name:next(m for m in made if m.name.endswith(name))
    cast=get('袈裟')
    shaded=get('刻线')
    buff=get('磨光铜')
    skin=get('鎏金面')
    skin.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.291,.161,.075,1.)
    raised=Group('天坛大佛 · 浮雕',B+[0,0,10.819],BASIS)
    # The cloth folds follow shoulder to lap. Taper both ends back into the casting.
    for j in range(5):
        raised.tube([(-4.5,1.75,5.6-j*.38,.032),(-2.69,3.48,5.91-.57*j,.108),
                     (-.14,4.09,6.86-.82*j,.13),(1.78,3.71,8.12-.84*j,.156),
                     (3.21,2.59,10.31-.96*j,.116),(3.66,1.96,12.78-.87*j,.042)],cast,13,7)
    for j in range(5):
        raised.tube([(5.06+j*.17,1.41,11.48,.058),(6.16+j*.18,2.14,8.14,.115),
                     (6.97+.21*j,2.91,6.18,.18),(7.62+.23*j,3.24,4.18-.12*j,.095),
                     (7.89+.24*j,3.02,2.31,.037)],cast,9,5)
    for side in (-1,1):
        raised.tube([(side*.4,3.62,18.57,.032),(side*.94,3.44,18.72,.076),
                     (side*1.63,3.025,18.82,.095),(side*2.21,2.56,18.64,.024)],skin,10,5)
        raised.tube([(side*.58,3.54,18.14,.023),(side*1.18,3.34,18.115,.057),
                     (side*1.68,3.07,18.17,.061),(side*2.12,2.65,18.36,.013)],shaded,8,5)
        raised.egg((side*.38,3.92,16.83),(.104,.073,.065),shaded,12,6)
    # Fine incised wheel and finger creases. Opaque bronze receives the same haze as the dais.
    for a in (0.,1.):
        raised.tube([(-6.39+.52*cos(t),8.239-.018*a,10.65+.52*sin(t),.031)
                     for t in np.linspace(pi*a,pi+pi*a,17)],buff,7,1)
    for i,x in enumerate((-7.53,-6.86,-6.13,-5.43)):
        for j in range(2):
            z=11.87+.61*j
            raised.tube([(x-.2,8.,z,.016),(x,8.101,z-.04,.028),(x+.22,8.,z+.04,.016)],cast,7,3)
    raised.finish()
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

def foliage_material(ctx,near):
    from look import G,atmosphere
    m=mat('山坡灌木' if near else '常绿林','#526739',.0,.81)
    g=G(m)
    p=m.node_tree.nodes['Principled BSDF']
    pos=g.node('TexCoord').outputs['Object']
    wide=g.noise(pos,.053,4,.64)
    leaf=g.noise(pos,1.12 if near else .73,4,.59)
    value=g.fn('ADD',g.fn('MULTIPLY',wide,.52),g.fn('MULTIPLY',leaf,.48))
    palette=[(.22,'10231c'),(.38,'1d3426'),(.51,'30452c'),(.62,'495535'),(.74,'737044')] if near else [
        (.23,'102319'),(.41,'1d3823'),(.50,'32482a'),(.61,'4f5d34'),(.74,'737749')]
    g.feed(g.ramp(value,palette),p.inputs['Base Color'])
    bump(g,p,g.noise(pos,3.9,3,.67),.88,.21)
    p.inputs['Specular IOR Level'].default_value=.14
    atmosphere(ctx,g,p)
    return m

def forest(ctx):
    """Terrain-conforming tree crowns and shrubs on the two actual ridgelines."""
    from geometry import direct
    rng=np.random.default_rng(20060918)
    phi=(1+math.sqrt(5))/2
    ico=np.array([(-1,phi,0),(1,phi,0),(-1,-phi,0),(1,-phi,0),(0,-1,phi),(0,1,phi),
                  (0,-1,-phi),(0,1,-phi),(phi,0,-1),(phi,0,1),(-phi,0,-1),(-phi,0,1)])/math.sqrt(1+phi**2)
    fs=np.array([(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),
                 (10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),
                 (2,4,11),(6,2,10),(8,6,7),(9,8,1)],dtype=np.int32)
    def facets(tag,center,radii,m):
        # Independent rotation and non-radial surface scatter at three scales.
        n=len(center)
        a=rng.uniform(0,tau,(n,1))
        vertex=ico[None,:,:]+rng.normal(0,.103,(n,12,3))
        x,y=vertex[:,:,0].copy(),vertex[:,:,1].copy()
        vertex[:,:,0]=np.cos(a)*x-np.sin(a)*y
        vertex[:,:,1]=np.sin(a)*x+np.cos(a)*y
        shell=center[:,None,:]+radii[:,None,:]*vertex
        idx=fs[None,:,:]+(np.arange(n,dtype=np.int32)*12)[:,None,None]
        ob=direct(tag,shell,idx,3,[m],smooth=True)
        ob.location=B
    for near in (True,False):
        count=5170 if near else 4630
        d=rng.uniform(305.,495.,count) if near else rng.uniform(818.,1081.,count)
        dx=rng.uniform(-.161,.161,count)*d-26795.-B[0]
        dy=-3182.-d-B[1]
        x=dx+B[0]
        y=dy+B[1]
        # Match the 10m grid interpolation of the master terrain, including on steep flanks.
        i=np.floor(x/10)*10
        j=np.floor(y/10)*10
        dz=np.zeros(count)
        for h in (0,10):
            for k in (0,10):
                sample=np.array([ctx.z(a+h,b+k) for a,b in zip(i,j)])
                dz+=sample*(1-np.abs(x-i-h)*.1)*(1-np.abs(y-j-k)*.1)
        # Curved stand boundaries and clustered recruitment avoid regularly spaced dots.
        warped_x=dx+6.2*np.cos(.112*dy)+3.13*np.sin(.241*dy-.38*dx)
        warped_y=dy+4.8*np.sin(.077*dx+.076*dy)
        field=.77*np.sin(.15*warped_x-.163*dy)+np.cos(.14*warped_y)+.48*np.sin(.107*dx+.262*warped_y)
        mask=(dz>490.-.075*d-5.)&(field+1.79>rng.uniform(-1.,.5,count))
        mask&=(np.hypot(dx,dy)>32.8)
        mask&=~((np.abs(dx*cos(base.ac)-dy*sin(base.ac))<8)&(dy>0)&(dy<108))
        r=rng.uniform(.69,1.71,count) if near else rng.uniform(1.42,4.05,count)
        r*=np.clip(1.0+.14*field,.52,1.27)
        r=np.where((np.abs(dx)<28)&(dy>0),r*.68,r)
        size=r[mask]
        origin=np.stack((dx,dy,dz-B[2]),axis=1)[mask]
        n=len(origin)
        m=foliage_material(ctx,near)
        spread=size[:,None]*rng.uniform([1.18,.92,.45],[1.75,1.43,.81],(n,3))
        spread[:,2]*=.87 if near else 1.16
        canopy=origin+np.array([0.,0.,1.])*size[:,None]*rng.uniform(.02,.31 if near else .68,(n,1))
        facets('山坡 · 绿篱' if near else '山坡 · 阔叶',canopy,spread,m)
        off=12 if near else 13
        angle=rng.uniform(0,tau,(n,off))
        elev=rng.uniform(-.24,1.39,(n,off))
        ray=np.stack((np.cos(elev)*np.cos(angle),np.cos(elev)*np.sin(angle),np.sin(elev)),axis=-1)
        clump=canopy[:,None,:]+spread[:,None,:]*ray*rng.uniform(.58,1.01,(n,off,1))
        subsize=spread[:,None,:]*rng.uniform(.19,.48,(n,off,3))
        facets('山坡 · 冠层',clump.reshape(-1,3),subsize.reshape(-1,3),m)
        # Fine silhouette clusters. Small, asymmetrical folded leaves at the edge of each crown.
        # Split twigs extend out from the mass at uneven lengths and stand out on the ridge.
        branch=ray*rng.uniform(.67,1.53,(n,off,1))*subsize
        branch[:,:,2]+=rng.uniform(.075,.32 if near else .42,(n,off))
        branch0=clump.reshape(-1,3)
        branch1=(clump+branch).reshape(-1,3)
        delta=branch1-branch0
        side=np.stack((-delta[:,1],delta[:,0],np.zeros(len(delta))),axis=-1)
        side/=(np.linalg.norm(side,axis=1,keepdims=True)+.001)
        split=branch1+side*rng.uniform(-.22,.22,(len(delta),1))-.14*delta
        ridge=(branch0+.55*delta)
        nodes=np.stack((branch0-.023*side,branch0+.023*side,branch1+.008*side,branch1-.008*side,
                        ridge-.016*side,ridge+.016*side,split+.007*side,split-.007*side),axis=1)
        ob=direct('山坡 · 分枝',nodes,np.arange(len(delta)*8,dtype=np.int32),4,[m])
        ob.location=B
        leafcount=13 if near else 8
        size0=.163 if near else .208
        tip=np.where(rng.random((len(delta),leafcount,1))>.5,branch1[:,None,:],split[:,None,:])
        start=(tip-delta[:,None,:]*rng.uniform(-.04,.7,(len(delta),leafcount,1))).reshape(-1,3)
        total=len(start)
        tilt=rng.uniform(-.5,1.3,(total,1))
        az=rng.uniform(0,tau,(total,1))
        unit=rng.uniform(.41,1.91,(total,1))*size0
        u=np.hstack((np.cos(az)*np.cos(tilt),np.sin(az)*np.cos(tilt),np.sin(tilt)))*unit
        v=np.hstack((-np.sin(az),np.cos(az),az*0))*unit*.295
        pos=np.stack((start,start+.57*u-v,start+u+[0,0,-.039],start+.42*u+v),axis=1)
        ids=np.arange(total*4,dtype=np.int32)
        ob=direct('山坡 · 枝梢',pos,ids,4,[m])
        ob.location=B
        ctx.stats['ngong_shrubs' if near else 'ngong_broadleaf']=int(n)

def drifting_clouds(ctx):
    import bpy
    from look import G
    m=bpy.data.materials.new('木鱼峰 · 湿雾云带')
    m.use_nodes=True
    g=G(m)
    g.t.nodes.remove(g.t.nodes['Principled BSDF'])
    coords=g.node('TexCoord')
    dist=g.node('VectorMath')
    dist.operation='DISTANCE'
    g.feed(coords.outputs['Generated'],dist.inputs[0])
    dist.inputs[1].default_value=(.5,.5,.5)
    border=g.fn('MAXIMUM',0.,g.fn('SUBTRACT',1.,g.fn('MULTIPLY',dist.outputs[1],2.14)))
    flow=g.node('VectorMath')
    flow.operation='MULTIPLY'
    g.feed(coords.outputs['Object'],flow.inputs[0])
    flow.inputs[1].default_value=(.038,.048,.064)
    v=g.noise(flow.outputs[0],1.,4,.57)
    w=g.noise(flow.outputs[0],.29,3,.56)
    cloud=g.fn('ADD',g.fn('MULTIPLY',v,.72),g.fn('MULTIPLY',w,.28))
    density=g.fn('MULTIPLY',g.fn('MAXIMUM',0.,g.fn('SUBTRACT',cloud,.438)),border)
    scatter=g.node('VolumeScatter')
    g.feed(g.fn('MULTIPLY',density,.25),scatter.inputs['Density'])
    scatter.inputs['Anisotropy'].default_value=.21
    scatter.inputs['Color'].default_value=(.98,.971,.956,1.)
    g.feed(scatter.outputs[0],g.t.nodes['Material Output'].inputs['Volume'])
    layers=[(-26908,-3960,460,154,52,24),(-26695,-4016,464,115,42,26),
            (-26704,-4510,483,370,89,41),(-26893,-3770,453,177,64,22),
            (-26712,-3870,439,113,39,16),(-26945,-4710,515,272,55,24),
            (-26835,-3638,466,88,48,15),(-26764,-3700,453,105,49,25)]
    for i,(x,y,z,w,d,h) in enumerate(layers):
        before=set(bpy.data.objects)
        g0=Group('山间流云 %02d'%i,(x,y,z))
        g0.egg((0.,0.,0.),(w,d,h),m,22,16)
        g0.finish()
        ob,=set(bpy.data.objects)-before
        def cloud_motion(f,p=(x,y,z),j=i):
            dt=(f-6180.5)/60.
            return (p[0]+(1.3+.17*j)*dt,p[1]+.42*dt,p[2]+.12*dt),(0.,0.,0.),(1.,1.,1.)
        ctx.key_object(ob,cloud_motion)

def build(ctx):
    import bpy
    from look import atmosphere,G
    before=set(bpy.data.materials)
    if ctx.visible(1970):base.monastery(ctx)
    if ctx.visible(1993):copper(ctx)
    if ctx.visible(2006):cable(ctx)
    for m in set(bpy.data.materials)-before:
        p=m.node_tree.nodes.get('Principled BSDF')
        if not p or '夹胶' in m.name:continue
        if '旅客' not in m.name:weather(m)
        atmosphere(ctx,G(m),p)
    forest(ctx)
    drifting_clouds(ctx)
