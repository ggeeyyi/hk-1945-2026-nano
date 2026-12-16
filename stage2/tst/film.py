"""Night at Kowloon Point. Shared camera, sky, sea and lights from the film pipeline."""
from math import atan2, cos, sin, radians, pi, tau, hypot, sqrt
from random import Random
from types import SimpleNamespace
from functools import partial
import numpy as np
import bpy
import geometry
import look
from shots.tst import model as s

camera=s.camera
terrain=s.terrain
START=7261
LAST=8160
UNIT=(1.,1.,1.)

def rgb(x):
    return tuple((int(x[i:i+2],16)/255.)**2.2 for i in (0,2,4))+(1.,)

def lightmat(ctx,key,colour,energy):
    return s.pane(ctx,'Film · '+key,energy,rgb(colour)[:3])

def finish(ctx,key,name,a,b,joint,wh,amount,coarse=False):
    """Brick laid around the rotated tower, rain-stained ashlar or paving, in metres."""
    m=look.material(ctx,key).copy()
    m.name='TST • '+name
    nodes=m.node_tree.nodes;links=m.node_tree.links
    p=nodes.get('Principled BSDF')
    def make(tag):return nodes.new('ShaderNode'+tag)
    def feed(src,dst):
        if isinstance(src,bpy.types.NodeSocket): links.new(src,dst)
        else:dst.default_value=src
    def mix(k,x,y):
        n=make('MixRGB');feed(k,n.inputs[0]);feed(x,n.inputs[1]);feed(y,n.inputs[2]);return n.outputs[0]
    def vec(op,x,y):
        n=make('VectorMath');n.operation=op;feed(x,n.inputs[0]);feed(y,n.inputs[1])
        return n.outputs[1 if op=='DOT_PRODUCT' else 0]
    def noise(pos,scale,d=3.):
        n=make('TexNoise');feed(pos,n.inputs[0]);n.inputs['Scale'].default_value=scale
        n.inputs['Detail'].default_value=d;return n.outputs[0]
    pos=make('TexCoord').outputs['Object']
    weather=noise(vec('MULTIPLY',pos,(2.8,2.8,.17)),1.8)
    grain=noise(pos,29.,2.)
    if wh:
        brick=make('TexBrick')
        brick.inputs['Color1'].default_value=rgb(a)
        brick.inputs['Color2'].default_value=rgb(b)
        brick.inputs['Mortar'].default_value=rgb(joint)
        brick.inputs['Scale'].default_value=1.
        brick.inputs['Mortar Size'].default_value=wh[2]
        brick.inputs['Mortar Smooth'].default_value=.65
        brick.inputs['Brick Width'].default_value=wh[0]
        brick.inputs['Row Height'].default_value=wh[1]
        if not coarse:
            # Dot with the two orthogonal local axes added together. Each vertical
            # face then has unit horizontal scale, even across the corner quoins.
            v=make('CombineXYZ')
            feed(vec('DOT_PRODUCT',pos,(1.40985,.11096,0.)),v.inputs[0])
            feed(vec('DOT_PRODUCT',pos,(0.,0.,1.)),v.inputs[1]);pos=v.outputs[0]
        feed(pos,brick.inputs[0]); col=brick.outputs['Color'];relief=brick.outputs['Fac']
    else:
        col=mix(grain,rgb(a),rgb(b));relief=grain
    # Material variation is fixed in local coordinates, including when reused on a moving part.
    dark=make('MixRGB');dark.blend_type='MULTIPLY';feed(weather,dark.inputs[0])
    feed(col,dark.inputs[1]);feed(rgb('91887e'),dark.inputs[2])
    feed(dark.outputs[0],p.inputs['Base Color'])
    p.inputs['Roughness'].default_value=.48 if coarse else .76
    bump=make('Bump');bump.invert=bool(wh);bump.inputs['Strength'].default_value=.48
    bump.inputs['Distance'].default_value=amount;feed(relief,bump.inputs['Height'])
    prev=p.inputs['Normal'].links
    if prev:feed(prev[0].from_socket,bump.inputs['Normal'])
    feed(bump.outputs['Normal'],p.inputs['Normal'])
    return m

def swap(ctx,old,new):
    if old in ctx.parts:ctx.parts[new]=ctx.parts.pop(old)

def bevel(obs,width):
    for ob in obs:
        if ob.type!='MESH' or any(m.type=='BEVEL' for m in ob.modifiers):continue
        m=ob.modifiers.new('TST · soften arrises','BEVEL')
        m.width=width;m.segments=2;m.limit_method='ANGLE';m.angle_limit=.65
        m.use_clamp_overlap=True;m.harden_normals=True

def emit(ctx,tag,width=0.):
    objects=ctx.flush('TST • '+tag)
    if width:bevel(objects,width)
    return objects

def clock(ctx):
    s.clock(ctx,True)
    t=s.Local(ctx,'KCR',s.TOWER,radians(-40.5))
    # Granite pediments, cut ashlar joints, arch keystones and bronze louvers.
    for j in range(4):
        f=t.at(0,0,0,j*pi/2)
        f.b(0,-3.66,19.88,2.02,.31,.18,s.GRANITE)
        f.mesh([(-1.,-3.79,19.91),(1.,-3.79,19.91),(0,-3.79,20.43)],[(0,1,2)],s.GRANITE)
        f.rod([(-1.09,-3.88,19.91),(0,-3.88,20.51),(1.09,-3.88,19.91)],.058,s.TRIM,8)
        for xp in (-1.08,1.08):
            f.b(xp,-3.64,1.85,.14,.32,2.61,'stone')
            for n in range(6):f.b(xp,-3.803,.81+n*.399,.16,.065,.018,s.IRON)
        for n in range(11):
            a=n*pi/10
            f.cy((.92*cos(a),-3.714,3.04+.92*sin(a)),(1.13*cos(a),-3.714,3.04+1.13*sin(a)),.012,'stone',5)
        for x in (-.92,.92):
            f.b(x,-3.58,26.86,.085,.19,3.25,s.GRANITE)
        for i in range(24):
            a=i*tau/24
            f.cy((1.592*cos(a),-3.686,26.95+1.592*sin(a)),(1.726*cos(a),-3.686,26.95+1.726*sin(a)),.009,'stone',5)
        for i in range(9):
            f.b(.72*(i-4),-3.717,31.99,.23,.24,.23,s.TRIM)
        for k in (-1,1):
            f.b(.57*k,-3.8,2.08,.14,.08,.49,'gold')
            f.b(1.42*k,-3.62,4.91,.20,.2,.14,'metal')
    swap(ctx,s.BRICK,finish(ctx,s.BRICK,'Fired red brick','c87154','8f432e','aa917d',(.237,.088,.006),.009))
    swap(ctx,s.GRANITE,finish(ctx,s.GRANITE,'Rain-washed granite','ecd9c3','a68f78',None,None,.008))
    emit(ctx,'KCR clock',.018)

class Details:
    """Reuse the surveyed promenade with pinnate leaves and the old berth layout."""
    def __init__(self,ctx):self.ctx=ctx
    def __getattr__(self,k):return getattr(self.ctx,k)
    def mesh(self,name,vs,fs,m):
        if name!='tst_terrace' or len(vs)!=24 or len(fs)!=14:return self.ctx.mesh(name,vs,fs,m)
        # Each original frond has seven strips with a raised midrib.
        points=np.asarray(vs).reshape(8,3,3)
        self.ctx.line('Palm ribs',points[:,1].tolist(),.029,'#746c43',5)
        V=[];F=[]
        for j in range(1,26):
            f=j*6.95/26; i=int(f); f-=i
            row=(1-f)*points[i]+f*points[i+1]
            centre=row[1];axis=points[i+1,1]-points[i,1]
            for k in (0,2):
                start=centre+.065*(k-1)*axis
                tip=row[k]+axis*.45+[0.,0.,-.22*(1-j/30)]
                u=len(V)
                V.extend([start-axis*.103,start+axis*.103,tip+.03*axis,tip-.02*axis])
                F.append((u,u+1,u+2,u+3))
        self.ctx.mesh('Palm leaflets',[tuple(v) for v in V],F,m)

def fixture(ctx,x,y,z,r,color,power):
    p=s.Local(ctx,'quay lights',(x,y,z))
    p.v(0,0,-.06,.06,r,s.IRON)
    p.v(0,0,-.075,-.06,r*.89,lightmat(ctx,'quay',color,2.2))
    s.spot('TST • seawall wash',(x,y,z-.10),(x-.89,y-1.81,1.27),power,83,.45,rgb(color)[:3])

def waterfront(ctx):
    lightmat2=lightmat(ctx,'pier canopies','ffeece',2.85)
    lower=lightmat(ctx,'pontoon windows','ffc780',.84)
    opal=lightmat(ctx,'pier girders','d6ece8',.36)
    r=Random(679)
    s.pane(ctx,'pier warm',1.14,(1.,.69,.41))
    s.pane(ctx,'pier cool',1.89,(.61,.84,.95))
    s.pier(ctx,True);s.seafront(Details(ctx),True)
    p=s.Local(ctx,'quay dress')
    q=p.at(417.85,205.,0.,radians(-50.5))
    # The lower concourse is recessed behind the piers. Backlight the passengers.
    for j in range(20):
        x=-39.2+j*4.02
        q.v(x,6.51,.4,3.13,.35,s.IRON,8)
        q.b(x,6.41,6.22,.33,.32,8.17,opal)
        q.b(x+1.9,6.28,10.32,3.36,.15,.087,lightmat2)
        q.b(x+1.9,6.32,7.69,3.99,.28,.15,s.TEAL)
        q.b(x+1.9,5.71,5.45,3.71,.14,1.82,lower if j%4 else 'glass')
        q.b(x+1.9,6.26,6.54,3.21,.18,.1,lightmat2)
        q.b(x+1.9,6.42,4.46,4.05,.16,.93,s.PINE)
        for k in range(3):
            q.b(x+1.+k,6.26,8.91,.079,.15,2.54,s.IRON)
        for k in range(j%3):
            u=x+1.25+k*.65
            q.orb(u,6.06,5.41,.127,.106,.15,s.IRON,7)
            q.orb(u,6.05,4.93,.221,.15,.382,r.choice(JACKETS),7)
        if j%4==0:
            s.spot('TST • concourse',q.p(x,6.77,9.9),q.p(x,9.,4.22),390.,145.,1.7,(1.,.75,.48))
    for x in (-32.,-16.,.4,16.,32.):
        q.b(x,2.26,11.29,3.79,2.68,.99,'metal')
        for j in range(6):q.b(x-1.36+j*.55,3.65,11.27,.26,.14,.71,s.IRON)
        q.cy((x-2.8,1.24,11.22),(x+2.8,1.24,11.22),.15,s.PINE)
    # Metal expansion strips, glass balustrade posts and lamps on the underside.
    for j in range(13):
        x=523+j*9.74;y=118.1+.058*(x-523)
        p.b(x,y+4.62,10.084,.068,8.03,.022,'metal',.056)
        p.b(x,y,8.78,.35,.57,.25,s.IRON)
        fixture(ctx,x,y,8.59,.18,'ffcc8f',113.)
    for j in range(7):
        x=496.34+2.13*j;y=170.2-7.37*j
        fixture(ctx,x,y,8.33,.17,'fff0c8',135.)
    for xx,yy in ((350.,179.),(402.8,123.5)):
        q=p.at(xx,yy,0.,radians(52.1))
        for j in range(12):
            x=j*4.63
            q.b(x,0,10.837,.06,13.3,.072,'stone')
            for d in (-1.,1.):
                q.v(x,d*6.86,1.,4.95,.17,s.IRON,8)
                q.b(x,d*6.95,3.78,.32,.16,.13,lightmat(ctx,'berth','d7ebe7',1.1))
                if j%3==1:
                    a=q.p(x,d*6.95,3.31);b=q.p(x,d*9.,1.14)
                    s.spot('TST • berth',a,b,56.,113,.47,(.57,.74,1.))
            if j%3==0:
                q.b(x,1.3,11.11,1.38,2.14,.54,'metal')
                for n in range(5):q.b(x-.44+n*.22,1.3,11.397,.058,1.93,.02,s.IRON)
    swap(ctx,'#b7ad9f',finish(ctx,'#b7ad9f','Promenade setts','a89d8c','837d70','655e55',(.89,.56,.014),.009,True))
    swap(ctx,'#c9cbbf',finish(ctx,'#c9cbbf','Pier roof','a8aba5','8e877c','70756f',(4.6,3.7,.024),.016,True))
    emit(ctx,'quay',.011)

def path(index,f):
    u=(f-START)/(LAST-START)
    if index==0:
        if u<0:
            a,b,c=s.ship_position(SimpleNamespace(round=6,u=0.))
            return a+97.*u/np.tan(c),b+97.*u,c
        return s.ship_position(SimpleNamespace(round=6,u=u))
    if index==1:
        # The Central service along the pontoon is only easing off the berth.
        a=radians(52.1);r=2.50*u*u
        return 373.1-r*cos(a),184.9-r*sin(a),a
    return -258.-51.*u,-338.-68.*u,atan2(-68.,-51.)

def ship_pose(index,sea,f):
    x,y,a=path(index,f)
    t=(f-START)/60.
    # A very small sea state. Damped local motion for the moored ferry.
    w=.31 if index==1 else 1.
    h=sea+w*(.043*sin(2.14*t+index)+.019*sin(3.4*t+.6*index))
    return (x,y,h),(.006*w*sin(2.28*t+index),.003*w*sin(1.71*t+index),a),UNIT

def foam_material(ctx):
    """White water lies on top of the common surface only where the hull has passed."""
    m=bpy.data.materials.new('TST • aerated wake');m.use_nodes=True
    g=look.G(m);p=m.node_tree.nodes.get('Principled BSDF')
    pos=g.node('NewGeometry').outputs['Position']
    n=g.noise(pos,.72,4)
    f=g.noise(pos,7.,3)
    a=g.node('Attribute');a.attribute_name='tst_foam'
    marbling=g.fn('MULTIPLY',g.fn('ADD',n,g.fn('MULTIPLY',f,.44)),1.19)
    swirls=g.fn('MULTIPLY',g.fn('SUBTRACT',marbling,.786),7.2)
    alpha=g.fn('MULTIPLY',a.outputs['Fac'],g.fn('MAXIMUM',swirls,.03))
    g.feed(alpha,p.inputs['Alpha'])
    g.feed(g.mix(rgb('31585d'),rgb('e9e9e3'),marbling),p.inputs['Base Color'])
    p.inputs['Emission Color'].default_value=(.35,.52,.64,1.)
    p.inputs['Emission Strength'].default_value=.089
    p.inputs['Roughness'].default_value=.32
    bump=g.node('Bump');bump.inputs['Strength'].default_value=.68;bump.inputs['Distance'].default_value=.18
    g.feed(f,bump.inputs['Height']);g.feed(bump.outputs[0],p.inputs['Normal'])
    look.atmosphere(ctx,g,p)
    return m

def wake(ctx,index,mat):
    # Each station stores a delay and transverse coordinate. Vertices keep the same
    # indices at all frames. Past locations are evaluated analytically, not accumulated.
    near=index==0
    n=90 if near else 50
    stations=np.linspace(0.,1.,n)
    strips=[];opacity=[];faces=[]
    def add(mode,side,crest,offset,half,power):
        start=len(strips)*n*5
        q=np.linspace(-1,1,5)
        strips.append((mode,side,crest,offset,half,q))
        envelope=(np.sin(stations*pi)**.42 if mode=='bow' else
                  (1.-stations)**1.24*(.75+.25*np.sin(33*stations+side+2*crest)))
        opacity.extend((power*envelope[:,None]*(1-q**2)[None,:]).ravel().tolist())
        for j in range(n-1):
            for k in range(4):
                i=start+5*j+k
                faces.append((i,i+1,i+6,i+5) if side==1 else (i+5,i+6,i+1,i))
    for side in (-1,1):
        # Bow wave and two laterally separating crests, then turbulent screw water.
        add('bow',side,0,0,.4,.9)
        add('aft',side,0,0,1.94,.83)
        add('aft',side,1,2.0,1.57,.59)
        add('aft',side,2,4.3,1.19,.31)
        add('wash',side,0,0,2.75,.95)
    coords=np.zeros((len(opacity),3),'f')
    m=geometry.direct('TST • wake %d'%index,coords,np.asarray(faces,'i'),4,[mat],smooth=True).data
    m.attributes.new('tst_foam','FLOAT','POINT').data.foreach_set('value',np.asarray(opacity,'f'))
    v=coords.reshape(len(strips),n,5,3)
    def evaluate(c):
        t=(c.frame-START)/60.
        x0,y0,a0=path(index,c.frame)
        samples=np.array([path(index,c.frame-h) for h in stations*(685. if near else 910.)])
        ax,ay,angle=samples.T
        for z,(mode,side,crest,offset,half,q) in enumerate(strips):
            u=stations
            w=.49*np.sin(32*u-1.48*t+side+crest)+.31*np.cos(71*u+1.8*t+offset)
            if mode=='bow':
                x,y,a=x0,y0,np.full_like(u,a0)
                d=17.55-34.*u
                spread=1.02+3.49*np.sqrt(np.maximum(0.,1.-((d-1.5)/16.99)**2))+.34*u
                width=.34+.3*u
            else:
                x,y,a=ax,ay,angle
                d=-15.5+1.6*crest
                if mode=='aft':
                    spread=2.87+offset+(14.2+crest*4.)*u+(1.2+u)*w+.68*np.sin(11*u+side+t*.52)
                    width=half*(.55+1.54*u+.28*np.sin(23*u+side+t*.85))
                else:
                    spread=1.14+2.91*u+1.21*w;width=half*(.77+1.63*u+.31*w)
            xc=x+np.cos(a)*d;yc=y+np.sin(a)*d
            dy=side*(spread[:,None]+np.asarray(width)[:,None]*q[None,:])
            v[z,:,:,0]=xc[:,None]-np.sin(a)[:,None]*dy
            v[z,:,:,1]=yc[:,None]+np.cos(a)[:,None]*dy
            v[z,:,:,2]=c.sea+.012+(.06 if mode=='bow' else .028)*(1.+w[:,None])*(1.-q*q)[None,:]+.003*z
        m.vertices.foreach_set('co',coords.ravel())
        m.update()
    evaluate(ctx);ctx.on_frame(evaluate)
    ctx.stats['TST wake '+str(index)]=len(faces)

def boat(ctx,k,sea):
    # Use a local assembly so every lamp, rail and all glazing use the same transform.
    parent=geometry.link('TST • vessel %d'%k,None)
    parent.empty_display_size=.5
    before=set(bpy.data.objects)
    local=Details(ctx);local.sea=0.
    s.pane(ctx,'ferry interior',1.14,(1.,.55,.20))
    s.pane(ctx,'ferry glass',1.73,(1.,.83,.6))
    s.ferry(local,0.,0.,0.,True,k!=2)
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
        p.v(0.,0.,6.03,7.83,1.01,green,18,.84)
        p.v(0.,0.,7.81,8.09,.91,s.IRON,18)
        p.v(0.,0.,7.73,7.83,.92,paint,18)
        p.beveled(0.,0.,5.77,31.98,7.52,.135,.051,paint)
        for x in (-4.09,4.09):
            p.orb(x,0.,5.98,3.72,2.91,.91,paint,16)
    r=Random(318+k)
    for sign in (-1,1):
        p.b(0,sign*3.72,3.54,29.5,.12,.076,s.OFFWHITE)
        p.b(0,sign*3.68,5.79,30.1,.082,.08,'#275847')
        p.b(13.9,sign*3.81,5.72,.36,.19,.19,side_lights[sign>0])
        if k==2:continue
        q=p.at(0,0,0,pi if sign<0 else 0)
        # White star, enamelled upper saloon, rail stanchions and life rings.
        # The hull remains dark while deck fittings catch fluorescent spill.
        star=[(sin(j*pi/5)*(.62 if j%2==0 else .266),1.015,
               7.11+cos(j*pi/5)*(.62 if j%2==0 else .266)) for j in range(10)]
        q.mesh(star,[tuple(range(10))],white)
        q.b(0.,3.79,3.87,30.83,.15,.54,paint)
        q.b(0.,3.82,3.55,29.71,.16,.17,green)
        q.b(0.,3.86,5.64,31.04,.15,.16,green)
        q.b(0.,3.91,5.41,2.44,.15,.27,paint)
        q.b(0.,3.89,4.86,1.56,.13,1.28,green)
        q.b(0.,3.84,1.98,25.21,.11,.13,green)
        q.b(0.,3.85,2.31,24.97,.12,.083,green)
        for i in range(15):
            x=(i-7)*1.88
            q.disc(x,3.90,4.07,.423,.067,s.PINE,16)
            q.hoop(x,3.956,4.07,.247,.397,canvas,16)
            for j in range(4):
                a=j*pi/2+.55
                q.hoop(x,3.965,4.07,.247,.397,red,3,a,a+.31)
            q.b(x,3.87,3.08,.116,.131,.94,paint)
            q.b(x,3.84,2.37,.124,.118,.52,green)
            if 0<i<14:
                q.b(x,3.36,2.72,1.57,.081,.96,
                    r.choice([amber,amber,cool,'glass',paint]))
                if i%3:
                    q.orb(x+.19,3.57,2.93,.137,.128,.164,s.IRON,8)
                    q.orb(x+.19,3.54,2.57,.226,.152,.334,r.choice(JACKETS),8)
            if 0<abs(i-7)<4:
                q.b(x,3.79,5.04,1.73,.077,.91,r.choice((amber,cool,paint)))
                q.b(x,3.86,5.01,.102,.111,1.11,paint)
        for x in (-14.6,-7.62,-1.28,1.28,7.62,14.6):
            q.b(x,3.88,4.93,.23,.14,1.31,paint)
        q.b(15.77,0.,4.04,.13,6.82,.36,paint)
        q.b(15.84,0.,5.56,.14,6.81,.14,green)
        q.orb(12.76,0,9.24,.156,.156,.146,white,8)
        q.v(12.76,0.,6.,9.13,.059,paint,6)
        for x in (-10.,0.,10.):
            s.spot('TST • gunwale light',q.p(x,3.91,3.41),q.p(x,4.54,.1),156.,126.,.8,(1.,.71,.39))
        for i in range(9):
            q.b(8.4+.32*i,0,6.672,.076,4.27,.08,'#879288')
        for i in range(5):
            q.b(8.1+i*1.52,3.70,5.55,1.05,.11,.061,white)
        for i in range(12):
            u=i*2.25-12.375
            q.b(u,3.70,3.13,.125,.125,.52,'cream')
            q.b(u,3.15,3.34,1.82,.29,.041,white)
        for j in range(7):
            y=(j-3)*.83
            q.v(15.74-.26*abs(y),y,1.8,3.5,.049,s.TEAL,6)
        q.cy((15.75,-2.82,2.46),(15.75,2.82,2.46),.051,s.OFFWHITE,6)
        q.b(8.4,0,6.81,2.35,2.41,.18,'#47574c')
        for j in range(3):
            q.v(6.5+j*.39,2.,5.91,6.41,.093,'metal',7)
        q.b(15.72,0,3.84,.11,5.62,.041,white)
        # Warm cabin silhouettes and rails break up the large bright strip.
        for j in range(13):
            x=1.3+j*.49
            q.b(x,3.75,5.,.048,.059,1.06,'#d6dbcf')
        q.b(0,3.84,4.95,.12,.11,1.32,s.PINE)
    for ob in set(bpy.data.objects)-before:
        if ob.type=='LIGHT':ob.parent=parent
    for ob in emit(ctx,'Ferry %d'%k,.016):ob.parent=parent
    ctx.key_object(parent,partial(ship_pose,k,sea))
    return parent

JACKETS=('#7f4336','#32627a','#61655d','#c7b08e','#2d343b','#92623e','#afbcac','#484557','#c3c1bd','#bc8f40','#733342')
PANTS=('#28303a','#423e3d','#4a5c63','#454843','#354555')
def torso(g,r,a,skin,hair,pose,walk=False):
    # Forward is +X. Rounded shoulders, tucked waist and a separate hairline.
    outlines=[]
    for z,w,d,x in ((.77,.165,.118,0),(.95,.158,.115,0),(1.20,.175,.125,.012),(1.35,.209,.106,.014),(1.413,.16,.083,.018),(1.44,.081,.068,.024)):
        outlines.append([(x+d*cos(i*pi/5),w*sin(i*pi/5),z) for i in range(10)])
    g.loft(outlines,a)
    g.v(.03,0,1.39,1.53,.064,skin,8)
    g.orb(.048,0,1.586,.107,.092,.139,skin,8)
    g.orb(.019,0,1.655,.115,.106,.104,hair,8)
    if pose==3:
        g.orb(-.045,0,1.52,.069,.115,.18,hair,8)
    elif pose==2:
        g.b(.11,0,1.68,.17,.18,.018,a)
    if pose in (0,2):
        g.beveled(-.136,0,.946,.169,.26,.374,.041,PANTS[pose])
        for y in (-.092,.092):
            g.rod([(-.11,y,1.22),(-.05,y,1.41),(.07,y,1.37),(.115,y,1.18)],.016,PANTS[pose],5)
    if walk:return
    for side in (-1,1):
        shoulder=(.016,.184*side,1.333)
        elbow=(.177 if pose==1 else -.037,.237*side,1.134 if pose==1 else 1.06)
        hand=(.313,side*.063,1.341) if pose==1 else ((.134,side*.127,.974) if pose==3 else (.079,side*.219,.835))
        g.cy(shoulder,elbow,.069,a,7,.056)
        g.cy(elbow,hand,.052,skin if pose==2 else a,7,.033)
        g.orb(*hand,.035,.033,.058,skin,6)
    if pose==1:
        g.b(.319,0,1.391,.017,.086,.15,s.IRON)
        g.b(.301,0,1.391,.007,.073,.13,'light')

def standing(ctx,r,x,y,z,angle,pose):
    g=s.Local(ctx,'visitors',(x,y,z),angle)
    rise=r.uniform(-.04,.085)
    colour=r.choice(JACKETS);legs=r.choice(PANTS);skin=r.choice(('#a76b4a','#ba8966','#bb917c','#8a5b44'))
    torso(g.at(0,0,rise),r,colour,skin,r.choice(('#141a1f','#33271f','#382c24','#36322f')),pose)
    for side in (-1,1):
        st=side*r.uniform(.04,.17)
        g.cy((0.,.084*side,.875+rise),(.045+st*.46,.11*side,.48),.092,legs,7,.068)
        g.cy((.045+st*.46,.11*side,.48),(st,.12*side,.079),.072,legs,7,.04)
        g.b(st+.048,.12*side,.055,.229,.101,.103,'dark' if pose!=3 else 'white')

def walking(ctx,k,x,y,z,heading,speed):
    # Six simple walkers with opposite arm and leg swing and analytically planted feet.
    r=Random(2923+k)
    root=geometry.link('TST • stroller %d'%k,None)
    def pace(f):
        d=(f-START)/60.*speed
        return (x+d*cos(heading),y+d*sin(heading),z),(0.,0.,heading),UNIT
    ctx.key_object(root,pace)
    g=s.Local(ctx,'walker')
    a=r.choice(JACKETS);pants=r.choice(PANTS);skin='#af7d60'
    torso(g,r,a,skin,'#252427',k%4,True)
    for ob in emit(ctx,'Visitor %d'%k):ob.parent=root
    stride=1.13+.031*(k%3)
    for side in (-1,1):
        def cycle(f,side=side):
            phase=((f-START)/60.*speed/stride+k*.179+(0 if side==1 else .5))%1
            swing=max(0.,2.*phase-1.)
            xx=stride*(.25-phase) if not swing else stride*(-.25-.5*swing+3.*swing*swing-2.*swing**3)
            zz=.087+.101*sin(swing*pi)**2
            L=.459
            phi=atan2(xx,.891-zz)
            bend=np.arccos(min(1.,hypot(xx,.891-zz)/(2*L)))
            thigh=phi+bend
            return [((0.,side*.088,.891),(0.,-thigh,0.),UNIT),
                    ((L*sin(thigh),side*.088,.891-L*cos(thigh)),(0.,bend-phi,0.),UNIT),
                    ((xx,side*.088,zz),(0.,-.14*sin(tau*swing),0.),UNIT),
                    ((0.,side*.188,1.34),(0.,.31*cos(tau*phase),0.),UNIT)]
        g.cy((0,0,0),(0,0,-.459),.087,pants,7,.064)
        g.orb(0,0,-.459,.066,.066,.066,pants,6)
        g.cy((0,0,0),(0,0,-.459),.065,'#343a40',7,.043)
        g.b(.043,0,-.031,.227,.102,.105,s.IRON)
        g.cy((0,0,0),(0,0,-.282),.067,a,7,.051)
        g.cy((0,0,-.282),(.116,0,-.494),.052,a,7,.033)
        for j,ob in enumerate(emit(ctx,'Stride %d %d'%(k,side))):
            ob.parent=root
            ctx.key_object(ob,lambda f,j=j:cycle(f)[j])

def visitors(ctx):
    r=Random(194519)
    groups=[(502,190,4.18,-1.45),(497,185,4.17,-2.05),(507,200,4.17,1.55),
            (497,200.25,4.17,-.7),(483,182,4.17,-1.97),(475,185,4.17,-1.62),
            (469,181,4.17,-1.84),(457,187,4.17,-1.97),(452,199,4.17,2.01),
            (511,151,4.18,.43),(520,160,4.18,2.05),(527,154,4.18,-1.83),
            (496,173,10.07,-2.31),(505,146,10.07,-2.47),(511,130,10.07,-2.27),
            (521,119,10.07,-1.5),(528,119.9,10.07,-1.33),(542,120.8,10.07,-1.7),
            (557,122,10.07,-1.36),(582,123.5,10.07,-1.84),(601,124.6,10.07,-1.46)]
    count=0
    for i,(x,y,z,a) in enumerate(groups):
        if i==12:x,y=501.75,168.5
        if i==13:x,y=508.,146.
        if i==14:x,y=512.65,131.
        for j in range(r.choice([2,2,3,4])):
            d=j*.75
            standing(ctx,r,x-sin(a)*d+.1*sin(j*2.),y+cos(a)*d+.14*cos(j*2.),z,
                     a+r.uniform(-.4,.4)+(pi if i<12 and j==3 else 0.),(i+j)%4)
            count+=1
    # Small groups facing a friend taking a photograph, and couples in conversation.
    for i,(x,y,a) in enumerate(((500.,182.,-.94),(498.,189.,2.1),(484.,191.,-.36),
              (491.,183.,-.91),(474.,182.25,.37),(460.,191.,.64),(454.,204.,.16),
              (475.,201.,.69),(484.,203.,-.85),(503.,203.,-.77),(496.,196.,.95),
              (492.,188.,.21),(479.,185.,1.32),(489.,202.,-.24),(467.,192.,.09))):
        z=4.17
        standing(ctx,r,x,y,z,a,1 if i%2==0 else 0)
        gap=2.74 if i%2==0 else 1.32
        for j in range(2+(i%3==0)):
            d=(j-.5)*.68
            standing(ctx,r,x+gap*cos(a)-d*sin(a),y+gap*sin(a)+d*cos(a),z,
                     a+pi+r.uniform(-.19,.19),2+j%2)
            count+=1
        count+=1
    emit(ctx,'Waiting visitors')
    for k,(x,y,z,a,v) in enumerate([(481,197,4.17,.06,1.09),(483,198.5,4.17,.06,1.08),(504,194,4.18,pi+.08,1.29),
                (465,189,4.18,-.018,.94),(538,124.8,10.07,.058,1.29),(545,124.4,10.07,pi+.056,1.08)]):
        walking(ctx,k,x,y,z,a,v)
    ctx.stats['TST pedestrians']=count+6

def build(ctx):
    if ctx.shot!='tst':return
    if ctx.parts:ctx.flush('Before Kowloon Point')
    clock(ctx)
    waterfront(ctx)
    visitors(ctx)
    foam=foam_material(ctx)
    for i in range(3):
        boat(ctx,i,ctx.sea)
        if i!=1:wake(ctx,i,foam)
