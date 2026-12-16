"""Night at Kowloon Point."""
from math import atan2,cos,sin,radians,pi,tau,hypot
from random import Random
from types import SimpleNamespace
import numpy as np
import bpy
from geometry import direct,link
from look import rgb,material,atmosphere
from stage2.sky.film import Graph
from shots.tst import model as s
from .distant import bevel,PIER,BERTH

camera=s.camera
terrain=s.terrain
START=7261
UNIT=(1,1,1)


def lightmat(ctx,key,colour,energy):
    return s.pane(ctx,'Film · '+key,energy,rgb(colour)[:3])


def surface(g,color,rough,height,strength,distance,invert=False):
    p=g.t.nodes['Principled BSDF'].inputs
    g.feed(color,p['Base Color'])
    g.feed(rough,p['Roughness'])
    b=g.node('Bump')
    b.invert=invert
    for k,v in [('Strength',strength),('Distance',distance),('Height',height)]:
        g.feed(v,b.inputs[k])
    normal=p['Normal']
    if normal.links:g.feed(normal.links[0].from_socket,b.inputs['Normal'])
    g.feed(b.outputs[0],normal)


def finish(ctx,key,name,a,b,joint=None,wh=None,amount=.009,coarse=False):
    m=material(ctx,key).copy()
    m.name='TST • '+name
    g=Graph(m.node_tree)
    pos=g.node('TexCoord').outputs['Object']
    weather=g.noise(g.vec('MULTIPLY',pos,(2.8,2.8,.17)),1.8,3,.5)
    grain=g.noise(pos,29,2,.5)
    if wh:
        brick=g.node('TexBrick')
        for k,v in [('Color1',rgb(a)),('Color2',rgb(b)),('Mortar',rgb(joint)),('Scale',1),
                    ('Mortar Size',wh[2]),('Mortar Smooth',.65),('Brick Width',wh[0]),('Row Height',wh[1])]:
            g.feed(v,brick.inputs[k])
        if not coarse:
            # Sum the tower's horizontal axes so the courses wrap around corners.
            v=g.node('CombineXYZ')
            for i,axis in enumerate(((1.40985,.11096,0),(0,0,1))):
                g.feed(g.vec('DOT_PRODUCT',pos,axis),v.inputs[i])
            pos=v.outputs[0]
        g.feed(pos,brick.inputs[0])
        col,relief=brick.outputs['Color'],brick.outputs['Fac']
    else:
        col,relief=g.mix(rgb(a),rgb(b),grain),grain
    surface(g,g.mix(col,rgb('91887e'),weather,'MULTIPLY'),.48 if coarse else .76,relief,.48,amount,bool(wh))
    ctx.parts[m]=ctx.parts.pop(key)


def emit(ctx,tag,width=0,parent=None):
    objects=ctx.flush('TST • '+tag)
    for ob in objects:
        if width:bevel(ob,width,True)
        if parent:ob.parent=parent
    return objects


def clock(ctx):
    s.clock(ctx,True)
    t=s.Local(ctx,'KCR',s.TOWER,radians(-40.5))
    for j in range(4):
        f=t.at(0,0,0,j*pi/2)
        f.cm(0,-366,1988,202,31,18,s.GRANITE)
        f.mesh([(-1,-3.79,19.91),(1,-3.79,19.91),(0,-3.79,20.43)],[(0,1,2)],s.GRANITE)
        f.rod([(-1.09,-3.88,19.91),(0,-3.88,20.51),(1.09,-3.88,19.91)],.058,s.TRIM,8)
        for x in (-108,108):
            f.cm(x,-364,185,14,32,261,'stone')
            for n in range(6):f.cm(x,-380.3,81+n*39.9,16,6.5,1.8,s.IRON)

        def joints(n,arc,steps,y,z,r,R,width):
            for i in range(n):
                a=i*arc/steps
                def point(d):return d*cos(a),y,z+d*sin(a)
                f.cy(point(r),point(R),width,'stone',5)
        joints(11,pi,10,-3.714,3.04,.92,1.13,.012)
        for x in (-92,92):f.cm(x,-358,2686,8.5,19,325,s.GRANITE)
        joints(24,tau,24,-3.686,26.95,1.592,1.726,.009)
        for i in range(-4,5):f.cm(72*i,-371.7,3199,23,24,23,s.TRIM)
        for k in s.SIDES:
            f.cm(57*k,-380,208,14,8,49,'gold')
            f.cm(142*k,-362,491,20,20,14,'metal')
    finish(ctx,s.BRICK,'Fired red brick','c87154','8f432e','aa917d',(.237,.088,.006))
    finish(ctx,s.GRANITE,'Rain-washed granite','ecd9c3','a68f78',amount=.008)
    emit(ctx,'KCR clock',.018)


class Details:
    def __init__(self,ctx):self.ctx=ctx
    def __getattr__(self,k):return getattr(self.ctx,k)
    def mesh(self,name,vs,fs,m):
        c=self.ctx
        if name!='tst_terrace' or len(vs)!=24 or len(fs)!=14:return c.mesh(name,vs,fs,m)
        # Subdivide the seven strips on each frond into paired leaflets.
        points=np.asarray(vs).reshape(8,3,3)
        c.line('Palm ribs',points[:,1].tolist(),.029,'#746c43',5)
        verts=[]
        for j in range(1,26):
            f=j*6.95/26
            i=int(f)
            f-=i
            a,b=points[i:i+2]
            row=(1-f)*a+f*b
            axis=b[1]-a[1]
            for k in (0,2):
                start=row[1]+.065*(k-1)*axis
                tip=row[k]+axis*.45+[0,0,-.22*(1-j/30)]
                verts.extend([start-axis*.103,start+axis*.103,tip+.03*axis,tip-.02*axis])
        c.mesh('Palm leaflets',list(map(tuple,verts)),[range(i,i+4) for i in range(0,len(verts),4)],m)


def fixture(ctx,x,y,z,r,color,power):
    p=s.Local(ctx,'quay lights',(x,y,z))
    p.v(0,0,-.06,.06,r,s.IRON)
    p.v(0,0,-.075,-.06,r*.89,lightmat(ctx,'quay',color,2.2))
    s.spot('TST • seawall wash',(x,y,z-.10),(x-.89,y-1.81,1.27),power,83,.45,rgb(color)[:3])


def waterfront(ctx):
    canopy=lightmat(ctx,'pier canopies','ffeece',2.85)
    lower=lightmat(ctx,'pontoon windows','ffc780',.84)
    opal=lightmat(ctx,'pier girders','d6ece8',.36)
    r=Random(679)
    s.pane(ctx,'pier warm',1.14,(1,.69,.41))
    s.pane(ctx,'pier cool',1.89,(.61,.84,.95))
    s.pier(ctx,True)
    s.seafront(Details(ctx),True)
    p=s.Local(ctx,'quay dress')
    q=p.at(417.85,205,0,PIER)
    for j in range(20):
        x=-3920+j*402
        q.v(x/100,6.51,.4,3.13,.35,s.IRON,8)
        q.cm(x,641,622,33,32,817,opal)
        u=x+190
        q.cm(u,628,1032,336,15,8.7,canopy)
        q.cm(u,632,769,399,28,15,s.TEAL)
        q.cm(u,571,545,371,14,182,lower if j%4 else 'glass')
        q.cm(u,626,654,321,18,10,canopy)
        q.cm(u,642,446,405,16,93,s.PINE)
        for k in (100,200,300):q.cm(x+k,626,891,7.9,15,254,s.IRON)
        for k in range(j%3):
            u=(x+125+k*65)/100
            q.orb(u,6.06,5.41,.127,.106,.15,s.IRON,7)
            q.orb(u,6.05,4.93,.221,.15,.382,r.choice(JACKETS),7)
        if j%4==0:
            s.spot('TST • concourse',q.p(x/100,6.77,9.9),q.p(x/100,9,4.22),390,145,1.7,(1,.75,.48))
    for x in (-3200,-1600,40,1600,3200):
        q.cm(x,226,1129,379,268,99,'metal')
        for j in range(6):q.cm(x-136+j*55,365,1127,26,14,71,s.IRON)
        q.cy((x/100-2.8,1.24,11.22),(x/100+2.8,1.24,11.22),.15,s.PINE)
    for j in range(13):
        x=523+j*9.74
        y=118.1+.058*(x-523)
        p.b(x,y+4.62,10.084,.068,8.03,.022,'metal',.056)
        p.b(x,y,8.78,.35,.57,.25,s.IRON)
        fixture(ctx,x,y,8.59,.18,'ffcc8f',113)
    for j in range(7):
        fixture(ctx,496.34+2.13*j,170.2-7.37*j,8.33,.17,'fff0c8',135)
    for xx,yy in ((350,179),(402.8,123.5)):
        q=p.at(xx,yy,0,BERTH)
        for j in range(12):
            x=j*463
            q.cm(x,0,1083.7,6,1330,7.2,'stone')
            for d in s.SIDES:
                q.v(x/100,d*6.86,1,4.95,.17,s.IRON,8)
                q.cm(x,d*695,378,32,16,13,lightmat(ctx,'berth','d7ebe7',1.1))
                if j%3==1:
                    s.spot('TST • berth',q.p(x/100,d*6.95,3.31),q.p(x/100,d*9,1.14),56,113,.47,(.57,.74,1))
            if j%3==0:
                q.cm(x,130,1111,138,214,54,'metal')
                for n in range(5):q.cm(x-44+n*22,130,1139.7,5.8,193,2,s.IRON)
    finish(ctx,'#b7ad9f','Promenade setts','a89d8c','837d70','655e55',(.89,.56,.014),coarse=True)
    finish(ctx,'#c9cbbf','Pier roof','a8aba5','8e877c','70756f',(4.6,3.7,.024),.016,True)
    emit(ctx,'quay',.011)


def path(k,f):
    u=(f-START)/(8160-START)
    if k==0:
        x,y,a=s.ship_position(SimpleNamespace(u=max(u,0)))
        if u<0:return x+97*u/np.tan(a),y+97*u,a
        return x,y,a
    if k==1:
        a=BERTH
        r=2.5*u*u
        return 373.1-r*cos(a),184.9-r*sin(a),a
    return -258-51*u,-338-68*u,atan2(-68,-51)


def ship_pose(k,sea,f):
    x,y,a=path(k,f)
    t=(f-START)/60
    w=.31 if k==1 else 1
    h=sea+w*(.043*sin(2.14*t+k)+.019*sin(3.4*t+.6*k))
    return (x,y,h),(.006*w*sin(2.28*t+k),.003*w*sin(1.71*t+k),a),UNIT


def foam_material(ctx):
    m=bpy.data.materials.new('TST • aerated wake')
    m.use_nodes=True
    g=Graph(m.node_tree)
    p=g.t.nodes['Principled BSDF']
    add,mul,sub,_,high,*_=g.ops()
    pos=g.node('NewGeometry').outputs['Position']
    n=g.noise(pos,.72,4)
    f=g.noise(pos,7)
    a=g.node('Attribute')
    a.attribute_name='tst_foam'
    marbling=mul(add(n,mul(f,.44)),1.19)
    swirls=mul(sub(marbling,.786),7.2)
    g.feed(mul(a.outputs['Fac'],high(swirls,.03)),p.inputs['Alpha'])
    surface(g,g.mix(rgb('31585d'),rgb('e9e9e3'),marbling),.32,f,.68,.18)
    g.feed((.35,.52,.64,1),p.inputs['Emission Color'])
    g.feed(.089,p.inputs['Emission Strength'])
    atmosphere(ctx,g,p)
    return m


def wake(ctx,index,mat):
    n,delay=(90,685) if index==0 else (50,910)
    # Rows follow past hull positions. Columns span the crest of each strip.
    u=np.linspace(0,1,n)[:,None]
    q=np.linspace(-1,1,5)
    profile=1-q*q
    strips=[(side,*wave) for side in s.SIDES for wave in (
        ('bow',0,0,0,.9),('aft',0,0,1.94,.83),('aft',1,2,1.57,.59),
        ('aft',2,4.3,1.19,.31),('wash',0,0,2.75,.95))]
    coords=np.zeros((len(strips),n,5,3),'f')
    faces,opacity=[],[]
    for z,(side,mode,crest,offset,half,power) in enumerate(strips):
        envelope=(np.sin(u*pi)**.42 if mode=='bow' else
                  (1-u)**1.24*(.75+.25*np.sin(33*u+side+2*crest)))
        opacity.append(power*envelope*profile)
        for j in range(n-1):
            for k in range(4):
                i=(z*n+j)*5+k
                faces.append((i,i+1,i+6,i+5)[::side])
    m=direct('TST • wake %d'%index,coords,faces,4,[mat],smooth=True).data
    m.attributes.new('tst_foam','FLOAT','POINT').data.foreach_set('value',np.asarray(opacity,'f').ravel())

    @ctx.on_frame
    def evaluate(c):
        t=(c.frame-START)/60
        samples=np.array([path(index,c.frame-h) for h in u[:,0]*delay]).T[:,:,None]
        for z,(side,mode,crest,offset,half,power) in enumerate(strips):
            bow=mode=='bow'
            x,y,a=samples[:,:1] if bow else samples
            w=.49*np.sin(32*u-1.48*t+side+crest)+.31*np.cos(71*u+1.8*t+offset)
            d=-15.5+1.6*crest
            if bow:
                d=17.55-34*u
                spread=1.02+3.49*np.sqrt(np.maximum(0,1-((d-1.5)/16.99)**2))+.34*u
                width=.34+.3*u
            elif mode=='aft':
                spread=2.87+offset+(14.2+crest*4)*u+(1.2+u)*w+.68*np.sin(11*u+side+t*.52)
                width=half*(.55+1.54*u+.28*np.sin(23*u+side+t*.85))
            else:
                spread=1.14+2.91*u+1.21*w
                width=half*(.77+1.63*u+.31*w)
            dy=side*(spread+width*q)
            co,si=np.cos(a),np.sin(a)
            v=coords[z]
            v[:,:,0]=x+co*d-si*dy
            v[:,:,1]=y+si*d+co*dy
            v[:,:,2]=c.sea+.012+(.06 if bow else .028)*(1+w)*profile+.003*z
        m.vertices.foreach_set('co',coords.ravel())
        m.update()
    evaluate(ctx)
    ctx.stats['TST wake '+str(index)]=len(faces)


def boat(ctx,k):
    parent=link('TST • vessel %d'%k,None)
    parent.empty_display_size=.5
    before=set(bpy.data.objects)
    local=Details(ctx)
    local.sea=0
    s.pane(ctx,'ferry interior',1.14,(1,.55,.20))
    s.pane(ctx,'ferry glass',1.73,(1,.83,.6))
    s.ferry(local,0,0,0,True,k!=2)
    p=s.Local(ctx,'TST boat')
    white=lightmat(ctx,'deck fluorescent','d5edf2',3.45)
    paint=lightmat(ctx,'painted cabin','edf4ea',.46)
    green=lightmat(ctx,'enamel','2e8968',.58)
    canvas=lightmat(ctx,'cork ring','fff4db',.91)
    amber=lightmat(ctx,'lower saloon','ffb45d',2.33)
    red=lightmat(ctx,'canvas strips','fa5536',.67)
    cool=lightmat(ctx,'upper saloon','c7e8fd',1.98)
    side_lights=[lightmat(ctx,'starboard','46cf98',6.2),lightmat(ctx,'port','eb6244',6.6)]
    if k!=2:
        p.v(0,0,6.03,7.83,1.01,green,18,.84)
        p.v(0,0,7.81,8.09,.91,s.IRON,18)
        p.v(0,0,7.73,7.83,.92,paint,18)
        p.beveled(0,0,5.77,31.98,7.52,.135,.051,paint)
        for x in (-4.09,4.09):
            p.orb(x,0,5.98,3.72,2.91,.91,paint,16)
    r=Random(318+k)
    for sign,lamp in zip(s.SIDES,side_lights):
        p.cm(0,sign*372,354,2950,12,7.6,s.OFFWHITE)
        p.cm(0,sign*368,579,3010,8.2,8,'#275847')
        p.cm(1390,sign*381,572,36,19,19,lamp)
        if k==2:continue
        q=p.at(0,0,0,pi if sign<0 else 0)
        star=[(sin(j*pi/5)*d,1.015,7.11+cos(j*pi/5)*d) for j,d in enumerate((.62,.266)*5)]
        q.mesh(star,[range(10)],white)
        q.cm(0,379,387,3083,15,54,paint)
        q.cm(0,382,355,2971,16,17,green)
        q.cm(0,386,564,3104,15,16,green)
        q.cm(0,391,541,244,15,27,paint)
        q.cm(0,389,486,156,13,128,green)
        q.cm(0,384,198,2521,11,13,green)
        q.cm(0,385,231,2497,12,8.3,green)
        for i in range(15):
            u=(i-7)*188
            x=u/100
            q.disc(x,3.90,4.07,.423,.067,s.PINE,16)
            q.hoop(x,3.956,4.07,.247,.397,canvas,16)
            for j in range(4):
                a=j*pi/2+.55
                q.hoop(x,3.965,4.07,.247,.397,red,3,a,a+.31)
            q.cm(u,387,308,11.6,13.1,94,paint)
            q.cm(u,384,237,12.4,11.8,52,green)
            if 0<i<14:
                q.cm(u,336,272,157,8.1,96,
                    r.choice([amber,amber,cool,'glass',paint]))
                if i%3:
                    q.orb(x+.19,3.57,2.93,.137,.128,.164,s.IRON,8)
                    q.orb(x+.19,3.54,2.57,.226,.152,.334,r.choice(JACKETS),8)
            if 0<abs(i-7)<4:
                q.cm(u,379,504,173,7.7,91,r.choice((amber,cool,paint)))
                q.cm(u,386,501,10.2,11.1,111,paint)
        for x in (-1460,-762,-128,128,762,1460):
            q.cm(x,388,493,23,14,131,paint)
        q.cm(1577,0,404,13,682,36,paint)
        q.cm(1584,0,556,14,681,14,green)
        q.orb(12.76,0,9.24,.156,.156,.146,white,8)
        q.v(12.76,0,6,9.13,.059,paint,6)
        for x in (-10,0,10):
            s.spot('TST • gunwale light',q.p(x,3.91,3.41),q.p(x,4.54,.1),156,126,.8,(1,.71,.39))
        for i in range(9):
            q.cm(840+32*i,0,667.2,7.6,427,8,'#879288')
        for i in range(5):
            q.cm(810+i*152,370,555,105,11,6.1,white)
        for i in range(12):
            u=i*225-1237.5
            q.cm(u,370,313,12.5,12.5,52,'cream')
            q.cm(u,315,334,182,29,4.1,white)
        for j in range(7):
            y=(j-3)*.83
            q.v(15.74-.26*abs(y),y,1.8,3.5,.049,s.TEAL,6)
        q.cy((15.75,-2.82,2.46),(15.75,2.82,2.46),.051,s.OFFWHITE,6)
        q.cm(840,0,681,235,241,18,'#47574c')
        for j in range(3):
            q.v(6.5+j*.39,2,5.91,6.41,.093,'metal',7)
        q.cm(1572,0,384,11,562,4.1,white)
        for j in range(13):q.cm(130+j*49,375,500,4.8,5.9,106,'#d6dbcf')
        q.cm(0,384,495,12,11,132,s.PINE)
    for ob in set(bpy.data.objects)-before:
        if ob.type=='LIGHT':ob.parent=parent
    emit(ctx,'Ferry %d'%k,.016,parent)
    ctx.key_object(parent,lambda f:ship_pose(k,ctx.sea,f))

JACKETS=('#7f4336','#32627a','#61655d','#c7b08e','#2d343b','#92623e','#afbcac','#484557','#c3c1bd','#bc8f40','#733342')
PANTS=('#28303a','#423e3d','#4a5c63','#454843','#354555')
def torso(g,a,skin,hair,pose,walk=False):
    # Body sections in millimeters, facing +X.
    sections=((770,165,118,0),(950,158,115,0),(1200,175,125,12),
              (1350,209,106,14),(1413,160,83,18),(1440,81,68,24))
    g.loft([[(x/1000+d/1000*cos(i*pi/5),w/1000*sin(i*pi/5),z/1000)
             for i in range(10)] for z,w,d,x in sections],a)
    g.v(.03,0,1.39,1.53,.064,skin,8)
    g.orb(.048,0,1.586,.107,.092,.139,skin,8)
    g.orb(.019,0,1.655,.115,.106,.104,hair,8)
    if pose==3:
        g.orb(-.045,0,1.52,.069,.115,.18,hair,8)
    elif pose==2:
        g.cm(11,0,168,17,18,1.8,a)
    if pose in (0,2):
        g.beveled(-.136,0,.946,.169,.26,.374,.041,PANTS[pose])
        for y in (-.092,.092):
            g.rod([(-.11,y,1.22),(-.05,y,1.41),(.07,y,1.37),(.115,y,1.18)],.016,PANTS[pose],5)
    if walk:return
    for side in s.SIDES:
        shoulder=(.016,.184*side,1.333)
        if pose==1:
            elbow=.177,.237*side,1.134
            hand=.313,.063*side,1.341
        else:
            elbow=-.037,.237*side,1.06
            hand=(.134,.127*side,.974) if pose==3 else (.079,.219*side,.835)
        g.cy(shoulder,elbow,.069,a,7,.056)
        g.cy(elbow,hand,.052,skin if pose==2 else a,7,.033)
        g.orb(*hand,.035,.033,.058,skin,6)
    if pose==1:
        g.b(.319,0,1.391,.017,.086,.15,s.IRON)
        g.b(.301,0,1.391,.007,.073,.13,'light')


def standing(ctx,r,x,y,z,angle,pose):
    g=s.Local(ctx,'visitors',(x,y,z),angle)
    rise=r.uniform(-.04,.085)
    colour=r.choice(JACKETS)
    legs=r.choice(PANTS)
    skin=r.choice(('#a76b4a','#ba8966','#bb917c','#8a5b44'))
    torso(g.at(0,0,rise),colour,skin,r.choice(('#141a1f','#33271f','#382c24','#36322f')),pose)
    for side in s.SIDES:
        st=side*r.uniform(.04,.17)
        knee=.045+st*.46,.11*side,.48
        g.cy((0,.084*side,.875+rise),knee,.092,legs,7,.068)
        g.cy(knee,(st,.12*side,.079),.072,legs,7,.04)
        g.b(st+.048,.12*side,.055,.229,.101,.103,'dark' if pose!=3 else 'white')


def walking(ctx,k,x,y,z,heading,speed):
    r=Random(2923+k)
    root=link('TST • stroller %d'%k,None)
    def pace(f):
        d=(f-START)/60*speed
        return (x+d*cos(heading),y+d*sin(heading),z),(0,0,heading),UNIT
    ctx.key_object(root,pace)
    g=s.Local(ctx,'walker')
    a=r.choice(JACKETS)
    pants=r.choice(PANTS)
    torso(g,a,'#af7d60','#252427',k%4,True)
    emit(ctx,'Visitor %d'%k,parent=root)
    L=.459
    stride=1.13+.031*(k%3)
    for side in s.SIDES:
        def limb(x,z,angle,y=.088):return (x,side*y,z),(0,angle,0),UNIT
        def cycle(f,side=side):
            phase=((f-START)/60*speed/stride+k*.179+(0 if side==1 else .5))%1
            swing=max(0,2*phase-1)
            xx=stride*(.25-phase+3*swing*swing-2*swing**3)
            zz=.087+.101*sin(swing*pi)**2
            phi=atan2(xx,.891-zz)
            bend=np.arccos(min(1,hypot(xx,.891-zz)/(2*L)))
            thigh=phi+bend
            return (limb(0,.891,-thigh),limb(L*sin(thigh),.891-L*cos(thigh),bend-phi),
                    limb(xx,zz,-.14*sin(tau*swing)),limb(0,1.34,.31*cos(tau*phase),.188))
        g.v(0,0,0,-L,.087,pants,7,.064)
        g.orb(0,0,-L,.066,.066,.066,pants,6)
        g.v(0,0,0,-L,.065,'#343a40',7,.043)
        g.b(.043,0,-.031,.227,.102,.105,s.IRON)
        g.v(0,0,0,-.282,.067,a,7,.051)
        g.cy((0,0,-.282),(.116,0,-.494),.052,a,7,.033)
        for j,ob in enumerate(emit(ctx,'Stride %d %d'%(k,side),parent=root)):
            ctx.key_object(ob,lambda f,j=j:cycle(f)[j])


def visitors(ctx):
    r=Random(194519)
    groups=[(502,190,-1.45),(497,185,-2.05),(507,200,1.55),
            (497,200.25,-.7),(483,182,-1.97),(475,185,-1.62),
            (469,181,-1.84),(457,187,-1.97),(452,199,2.01),
            (511,151,.43),(520,160,2.05),(527,154,-1.83),
            (501.75,168.5,-2.31),(508,146,-2.47),(512.65,131,-2.27),
            (521,119,-1.5),(528,119.9,-1.33),(542,120.8,-1.7),
            (557,122,-1.36),(582,123.5,-1.84),(601,124.6,-1.46)]
    count=0
    for i,(x,y,a) in enumerate(groups):
        z=10.07 if i>=12 else 4.17 if 1<=i<=8 else 4.18
        for j in range(r.choice([2,2,3,4])):
            d=j*.75
            standing(ctx,r,x-sin(a)*d+.1*sin(j*2),y+cos(a)*d+.14*cos(j*2),z,
                     a+r.uniform(-.4,.4)+(pi if i<12 and j==3 else 0),(i+j)%4)
            count+=1
    for i,(x,y,a) in enumerate(((500,182,-.94),(498,189,2.1),(484,191,-.36),
              (491,183,-.91),(474,182.25,.37),(460,191,.64),(454,204,.16),
              (475,201,.69),(484,203,-.85),(503,203,-.77),(496,196,.95),
              (492,188,.21),(479,185,1.32),(489,202,-.24),(467,192,.09))):
        standing(ctx,r,x,y,4.17,a,1-i%2)
        gap=1.32 if i%2 else 2.74
        for j in range(2+(i%3==0)):
            d=(j-.5)*.68
            standing(ctx,r,x+gap*cos(a)-d*sin(a),y+gap*sin(a)+d*cos(a),4.17,
                     a+pi+r.uniform(-.19,.19),2+j%2)
            count+=1
        count+=1
    emit(ctx,'Waiting visitors')
    for k,args in enumerate([(481,197,4.17,.06,1.09),(483,198.5,4.17,.06,1.08),(504,194,4.18,pi+.08,1.29),
                (465,189,4.18,-.018,.94),(538,124.8,10.07,.058,1.29),(545,124.4,10.07,pi+.056,1.08)]):
        walking(ctx,k,*args)
    ctx.stats['TST pedestrians']=count+6


def build(ctx):
    if ctx.shot!='tst':return
    if ctx.parts:ctx.flush('Before Kowloon Point')
    clock(ctx)
    waterfront(ctx)
    visitors(ctx)
    foam=foam_material(ctx)
    for i in range(3):
        boat(ctx,i)
        if i!=1:wake(ctx,i,foam)
