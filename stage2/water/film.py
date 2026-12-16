from math import cos,sin,radians,tau,sqrt
from functools import partial
import numpy as np

CX,CY=22055.,7408.

# Length and amplitude in metres, heading from +X in degrees, phase in radians.
SWELL=tuple((tau*cos(radians(h))/L,tau*sin(radians(h))/L,sqrt(9.81*tau/L),a,p)
            for L,a,h,p in [
    (32.6,.079,149,.73),(21.37,.08,167,1.35),(16.9,.053,177,3.94),
    (12.18,.038,127,4.68),(10.84,.037,159,5.18),(8.03,.028,199,1.96),
    (6.35,.024,145,4.07),(4.31,.018,119,.46),(3.289,.013,158,2.77),(2.62,.008,183,5.82)])

def _waves(x,y):
    x,y=np.asarray(x)-CX,np.asarray(y)-CY
    f=np.clip((224-np.hypot(x,y))/102,0,1)
    phases=[(kx*x+ky*y+p,w,a) for kx,ky,w,a,p in SWELL]
    return f*f*(3-2*f),phases

def _rise(sec,gain,phases):
    return gain*sum(a*np.sin(p-w*sec) for p,w,a in phases)

def height(x,y,sec):
    return 1.25+_rise(sec,*_waves(x,y))

def _shelf(ctx,x,y):
    from shots.saikung.model import sheet,sample,YEAR
    dem,x0,y0=sheet(ctx.year>=YEAR)
    i,j=round((CX-x0)/5)-73,round((CY-y0)/5)-73
    d=np.where(dem[j:j+147,i:i+147]>=ctx.sea,0,100).astype('f')
    cost=np.hypot(*np.mgrid[-1:2,-1:2]).round(3).astype('f')
    for _ in range(16):
        neighbors=np.lib.stride_tricks.sliding_window_view(np.pad(d,1,'edge'),(3,3))
        d=(neighbors+cost).min((2,3))
    u=np.clip((x-x0)/5-i,0,len(d)-1.01)
    v=np.clip((y-y0)/5-j,0,len(d)-1.01)
    return np.exp(-.248*sample(d,u,v))

def ocean(ctx):
    from geometry import direct
    h=np.r_[.4:76.1:.4,76.6:97.1:.6,98:131,132:174:2,176:230:4,280]
    offsets=np.r_[-h[::-1],0,h]
    n=len(offsets)+2
    x,y=(np.r_[-85000,c+offsets,85000].astype('f') for c in (CX,CY))
    x,y=np.tile(x,n),np.repeat(y,n)
    xyz=np.column_stack((x,y,np.full_like(x,ctx.sea)))
    faces=np.arange(n*n).reshape(n,n)[:-1,:-1].reshape(-1,1)+[0,1,n+1,n]
    water=direct('HK water',xyz,faces,4,[material(ctx)],smooth=True)
    ctx.stats['sea_quads']=len(faces)
    mesh=water.data
    gain,phases=_waves(x,y)
    shelf=mesh.attributes.new('hk_shelf','FLOAT','POINT')
    shelf.data.foreach_set('value',(_shelf(ctx,x,y)*gain).astype('f'))

    @ctx.on_frame
    def move(c):
        xyz[:,2]=c.sea+_rise((c.frame-1)/60,gain,phases)
        mesh.vertices.foreach_set('co',xyz.ravel())
        mesh.update()
    move(ctx)
    return water

def material(ctx):
    import bpy
    from look import G,rgb,atmosphere
    from stage2.sky.film import Graph

    if 'water' in ctx.mats:return ctx.mats['water']
    m=bpy.data.materials.new('HK · 海面 · water')
    m.use_nodes=True
    g=G(m)
    p=g.t.nodes['Principled BSDF']
    geo=g.node('NewGeometry').outputs
    world=geo['Position']
    dist=g.node('CameraData').outputs['View Distance']
    sec=g.node('Value').outputs[0]
    sec.node.label='Seconds from frame 1'
    @ctx.on_frame
    def step(c):
        sec.default_value=(c.frame-1)/60
    step(ctx)

    vec=Graph(g.t).vec
    plus,scale=partial(vec,'ADD'),partial(vec,'SCALE')
    add,mul=partial(g.fn,'ADD'),partial(g.fn,'MULTIPLY')
    def outputs(kind,*args):
        n=g.node(kind)
        for v,socket in zip(args,n.inputs):g.feed(v,socket)
        return n.outputs
    def clip(v):return outputs('Clamp',v)[0]

    shot=ctx.shot
    east=shot=='saikung'
    # Each band gives length, heading, spread, slope, speed, range, seed and detail.
    if east:
        origin=(CX,CY,0)
        low=.077
        bands=[(2.09,157,.31,.167,1.25,198,1.7,1.32),
               (.74,123,.44,.169,.75,95,5.7,.88),
               (.239,176,.29,.253,.37,112,4.3,.78),
               (.084,137,.42,.165,.208,55,7.2,.51)]
    elif shot=='taio':
        origin=(-30986,-3987,0)
        low=.054
        bands=[(1.5,122,.27,.099,.34,320,1.2,.93),
               (.57,158,.25,.122,.266,142,5.7,1.19),
               (.171,114,.43,.096,.19,79,2.1,.65),
               (.063,136,.41,.062,.146,34,3.6,.41)]
    else:
        origin=(0,0,0)
        low=.044 if shot=='tst' else .093
        bands=[(19.1,94,.45,.125,3.09,None,1.54,1.33),
               (7.16,128,.28,.197,1.93,2900,6.71,1.52),
               (3.15,87,.33,.295,1.33,1572,3.75,.88),
               (1.41,121,.31,.251,1.02,875,7.11,.73),
               (.472,146,.32,.143,.54,218,8.34,.52)]

    pos=vec('SUBTRACT',world,origin)
    def noise(length,heading,spread,speed,drift,z,detail,rough=.53):
        a=radians(heading)
        x,y=cos(a)/length,sin(a)/length
        u=vec('DOT_PRODUCT',pos,(x,y,0))
        v=vec('DOT_PRODUCT',pos,(-y*spread,x*spread,0))
        uv=outputs('CombineXYZ',u,v,z)[0]
        flow=scale((-speed/length,drift/length,.048*speed/length),sec)
        return g.noise(plus(uv,flow),1,detail,rough)

    x=outputs('SeparateXYZ',world)[0]
    plume=noise(156,154,.54,.22,.059,6.4,2.1)
    gust=noise(31.7,128,.35,.63,.24,2.4,1.45)
    salt=clip(add(mul(x,.000083333),.083333))
    silt=clip(add(mul(x,-.00005),-.18))
    clear=clip(add(mul(plume,2.3),-.63))
    def tint(a,b,t=clear):return g.mix(rgb(a),rgb(b),t)
    body=g.mix(tint('123940','103e50',salt),tint('2e5954','237977',salt),clear)
    body=g.mix(body,tint('303f35','5c6550'),silt)
    if east:
        attr=g.node('Attribute')
        attr.attribute_name='hk_shelf'
        fac=mul(attr.outputs['Fac'],add(.44,mul(gust,.51)))
        body=g.mix(body,tint('217775','3d9990'),fac)
    g.feed(body,p.inputs['Base Color'])
    p.inputs['IOR'].default_value=1.333

    strength=add(.72 if east else .61,mul(gust,1.48 if east else .91))
    normal=None
    for length,heading,spread,slope,rate,reach,seed,detail in bands:
        a=radians(heading)
        c,s=cos(a),sin(a)
        wave=noise(length,heading,spread,rate,.047*rate,seed,detail,.49)
        cross=outputs('SeparateXYZ',wave.node.outputs['Color'])[1]
        u=mul(add(wave,-.5),slope)
        v=mul(add(cross,-.5),slope*.55)
        grad=plus(scale((c,s,0),u),scale((-s,c,0),v))
        if reach:grad=scale(grad,clip(add(1.4,mul(dist,-1/reach))))
        normal=grad if normal is None else plus(normal,grad)
    normal=plus(geo['Normal'],scale(normal,strength))
    g.feed(vec('NORMALIZE',normal,(0,0,0)),p.inputs['Normal'])
    rough=add(low,mul(clip(add(-.4,mul(gust,1.9))),.048))
    blur=clip(mul(dist,1/(1800 if shot in ('tst','peak','lion') else 840)))
    g.feed(add(rough,mul(blur,.031)),p.inputs['Roughness'])
    atmosphere(ctx,g,p)
    ctx.mats['water']=m
    return m
