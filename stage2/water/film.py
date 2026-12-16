"""Hong Kong sea surface for Cycles 4.5. All XY and elevations are local HK80 metres."""
from math import sin,cos,radians,tau,sqrt
from pathlib import Path
import numpy as np

# Wavelength, amplitude, counter-clockwise propagation azimuth from +X and initial phase.
# Separate directions break a long crest into moving patches; no looping coordinates.
SWELL = tuple((tau*cos(radians(a))/L,tau*sin(radians(a))/L,
               sqrt(9.81*tau/L),amp,phase)
              for L,amp,a,phase in [
                  (32.6,.079,149,.73),(21.37,.080,167,1.35),
                  (16.9,.053,177,3.94),(12.18,.038,127,4.68),
                  (10.84,.037,159,5.18),(8.03,.028,199,1.96),
                  (6.35,.024,145,4.07),(4.31,.018,119,.46),
                  (3.289,.013,158,2.77),(2.62,.008,183,5.82)])
CX,CY=22055.,7408.

def _taper(radius):
    f=np.clip((224.-radius)/102.,0.,1.)
    return f*f*(3.-2.*f)

def _gain(x,y):
    return _taper(np.hypot(x,y))

def height(x,y,sec):
    """Free surface in mPD at global seconds. Scalars or broadcastable NumPy coordinates."""
    x=np.asarray(x)-CX
    y=np.asarray(y)-CY
    z=sum(a*np.sin(x*k+y*l+phase-om*sec) for k,l,om,a,phase in SWELL)
    return 1.25+_gain(x,y)*z

def _coast_mask(ctx,x,y):
    # Local shore distance proxy from the two existing terrain surveys. This
    # controls suspended sediment and the brightness of water over shelves.
    with np.load(Path(__file__).resolve().parents[2]/'shots/saikung/terrain.npz') as f:
        dem=f['present' if ctx.year>=1978 else 'historic']
        x0,y0=float(f['x0']),float(f['y0'])
    xstart=round((CX-x0)/5)-73
    ystart=round((CY-y0)/5)-73
    tile=dem[ystart:ystart+147,xstart:xstart+147]
    dist=np.where(tile>=ctx.sea,0.,100.).astype('f')
    for _ in range(16):
        q=np.pad(dist,1,mode='edge')
        dist=np.minimum.reduce([dist,q[1:-1,:-2]+1,q[1:-1,2:]+1,q[:-2,1:-1]+1,q[2:,1:-1]+1,
                                q[:-2,:-2]+1.414,q[:-2,2:]+1.414,q[2:,:-2]+1.414,q[2:,2:]+1.414])
    u=np.clip((x-x0)/5-xstart,0,len(tile[0])-1.01)
    v=np.clip((y-y0)/5-ystart,0,len(tile)-1.01)
    i=u.astype(np.int32);j=v.astype(np.int32)
    dx=u-i;dy=v-j
    d=(1-dy)*((1-dx)*dist[j,i]+dx*dist[j,i+1])+dy*((1-dx)*dist[j+1,i]+dx*dist[j+1,i+1])
    return np.ascontiguousarray(np.exp(-d*.248)*_gain(x-CX,y-CY),'f')

def ocean(ctx):
    """Create a single seamless mesh including the outer sea. For Sai Kung only."""
    from geometry import direct
    from look import material as shared_material
    # Flat distant rings are joined directly to the detailed nearshore lattice.
    halves=np.r_[np.arange(.4,76.1,.4),np.arange(76.6,97.1,.6),
                 np.arange(98.,131.,1.),np.arange(132.,174.,2.),np.arange(176.,230.,4.),280.]
    dx=np.r_[-halves[::-1],0.,halves]
    xx,yy=np.meshgrid(np.r_[-85000.,CX+dx,85000.],np.r_[-85000.,CY+dx,85000.])
    x=xx.flatten().astype(np.float32);y=yy.flatten().astype(np.float32)
    n=xx.shape[1]
    index=(np.arange(n-1)[:,None]*n+np.arange(n-1)).ravel()
    f=index[:,None]+np.array([0,1,1+n,n])
    xyz=np.column_stack((x,y,np.full_like(x,ctx.sea)))
    water=direct('HK water',xyz,f,4,[shared_material(ctx,'water')],smooth=True)
    mesh=water.data
    shelf=mesh.attributes.new('hk_shelf','FLOAT','POINT')
    shelf.data.foreach_set('value',_coast_mask(ctx,x,y))
    x-=CX;y-=CY
    gain=_gain(x,y)
    # Cache phase, never the height of a previous frame.
    phase=[(k*x+l*y+offset,om,a) for k,l,om,a,offset in SWELL]
    z=np.empty_like(x)
    wave=np.empty_like(x)
    def move(c):
        t=(c.frame-1)/60.
        z.fill(0)
        for phi,om,a in phase:
            np.subtract(phi,om*t,out=wave)
            np.sin(wave,out=wave)
            np.multiply(wave,a,out=wave)
            np.add(z,wave,out=z)
        xyz[:,2]=c.sea+gain*z
        mesh.vertices.foreach_set('co',xyz.ravel())
        mesh.update()
    move(ctx)
    ctx.on_frame(move)
    ctx.stats['sea_quads']=len(f)
    return water

def material(ctx):
    """Dielectric water with a resolved, multi-directional wave slope spectrum."""
    import bpy
    from look import G,rgb,atmosphere
    if 'water' in ctx.mats:return ctx.mats['water']
    m=bpy.data.materials.new('HK · 海面 · water')
    m.use_nodes=True
    g=G(m)
    bsdf=g.t.nodes.get('Principled BSDF')
    geo=g.node('NewGeometry')
    world=geo.outputs['Position']
    dist=g.node('CameraData').outputs['View Distance']
    clock=g.node('Value')
    clock.label='Seconds from frame 1'
    sec=clock.outputs[0]
    def step(c):
        sec.default_value=(float(c.frame)-1.)/60.
    step(ctx)
    ctx.on_frame(step)
    def setp(k,a):g.feed(a,bsdf.inputs[k])
    def scalar(op,a,b):
        n=g.node('Math');n.operation=op
        g.feed(a,n.inputs[0]);g.feed(b,n.inputs[1])
        return n.outputs[0]
    def add(a,b):return scalar('ADD',a,b)
    def mul(a,b):return scalar('MULTIPLY',a,b)
    def clip(x):
        n=g.node('Clamp');g.feed(x,n.inputs[0])
        return n.outputs[0]
    def vector(op,a,b=None):
        n=g.node('VectorMath');n.operation=op
        g.feed(a,n.inputs[0])
        if b is not None:g.feed(b,n.inputs[3 if op=='SCALE' else 1])
        return n.outputs[1 if op=='DOT_PRODUCT' else 0]
    def linear(a,b):return vector('SCALE',a,b)
    def plus(a,b):return vector('ADD',a,b)
    def channel(p,i):
        n=g.node('SeparateXYZ');g.feed(p,n.inputs[0])
        return n.outputs[i]
    def vec(x,y,z):
        n=g.node('CombineXYZ')
        for k,v in enumerate((x,y,z)):g.feed(v,n.inputs[k])
        return n.outputs[0]
    def noise(uv,detail,rough=.53):
        n=g.node('TexNoise');n.noise_dimensions='3D'
        g.feed(uv,n.inputs['Vector'])
        n.inputs['Scale'].default_value=1.
        n.inputs['Detail'].default_value=detail
        n.inputs['Roughness'].default_value=rough
        return n.outputs['Fac'],n.outputs['Color']
    east=ctx.shot=='saikung'
    harbor=ctx.shot in ('tst','peak','lion')
    creek=ctx.shot=='taio'
    # Recenter before scaling to retain precision for capillary waves.
    origin=(CX,CY,0.) if east else ((-30986.,-3987.,0.) if creek else (0.,0.,0.))
    pos=vector('SUBTRACT',world,origin)
    def coords(wavelength,angle,ratio,speed,drift,zoff):
        a=radians(angle);dx=cos(a)/wavelength;dy=sin(a)/wavelength
        u=vector('DOT_PRODUCT',pos,(dx,dy,0.))
        v=vector('DOT_PRODUCT',pos,(-dy*ratio,dx*ratio,0.))
        return plus(vec(u,v,zoff),linear((-speed/wavelength,drift/wavelength,.048*speed/wavelength),sec))
    water_x=channel(world,0)
    plume,_=noise(coords(156.,154,.54,.22,.059,6.4),2.1)
    gust,_=noise(coords(31.7,128,.35,.63,.24,2.4),1.45)
    # Warm, silty inner estuary in the west, clear blue-green at High Island.
    salt=clip(add(mul(water_x,.000083333),.083333))
    silt=clip(add(mul(water_x,-.00005),-.18))
    clear=clip(add(mul(plume,2.3),-.63))
    dark=g.mix(rgb('123940'),rgb('103e50'),salt)
    pale=g.mix(rgb('2e5954'),rgb('237977'),salt)
    body=g.mix(dark,pale,clear)
    body=g.mix(body,g.mix(rgb('303f35'),rgb('5c6550'),clear),silt)
    if east:
        attr=g.node('Attribute');attr.attribute_name='hk_shelf'
        fac=mul(attr.outputs['Fac'],add(.44,mul(gust,.51)))
        body=g.mix(body,g.mix(rgb('217775'),rgb('3d9990'),clear),fac)
    setp('Base Color',body)
    setp('Metallic',0.)
    setp('IOR',1.333)
    setp('Specular IOR Level',.5)
    # A bent, anisotropic spectrum: short waves travel more slowly and at a
    # different heading. Explicit slopes avoid bump derivatives aliasing at
    # low incidence. Cross-crest fluctuations affect separate normal axes.
    def band(length,heading,spread,slope,rate,reach,seed,detail):
        a=radians(heading)
        c,s=cos(a),sin(a)
        uv=coords(length,heading,spread,rate,.047*rate,seed)
        longitudinal,col=noise(uv,detail,.49)
        transverse=channel(col,1)
        u=mul(add(longitudinal,-.5),slope)
        v=mul(add(transverse,-.5),slope*.55)
        gradient=plus(linear((c,s,0.),u),linear((-s,c,0.),v))
        if reach:
            gate=clip(add(1.4,mul(dist,-1./reach)))
            gradient=linear(gradient,gate)
        return gradient
    if east:
        bands=[(2.09,157,.31,.167,1.25,198,1.7,1.32),
               (.74,123,.44,.169,.75,95,5.7,.88),
               (.239,176,.29,.253,.37,112,4.3,.78),
               (.084,137,.42,.165,.208,55,7.2,.51)]
    elif creek:
        bands=[(1.5,122,.27,.099,.34,320,1.2,.93),
               (.57,158,.25,.122,.266,142,5.7,1.19),
               (.171,114,.43,.096,.19,79,2.1,.65),
               (.063,136,.41,.062,.146,34,3.6,.41)]
    else:
        # Night speculars break up over metres, instead of averaging all
        # chromatic information into an unbroken vertical column.
        bands=[(19.1,94,.45,.125,3.09,None,1.54,1.33),
               (7.16,128,.28,.197,1.93,2900,6.71,1.52),
               (3.15,87,.33,.295,1.33,1572,3.75,.88),
               (1.41,121,.31,.251,1.02,875,7.11,.73),
               (.472,146,.32,.143,.54,218,8.34,.52)]
    strength=add(.72 if east else .61,mul(gust,1.48 if east else .91))
    normal=None
    for spec in bands:
        vec3=band(*spec)
        normal=vec3 if normal is None else plus(normal,vec3)
    normal=plus(geo.outputs['Normal'],linear(normal,strength))
    setp('Normal',vector('NORMALIZE',normal))
    # Unresolved high-frequency waves become microfacet roughness at distance.
    low=.044 if ctx.shot=='tst' else (.077 if east else .054 if creek else .093)
    rough=add(low,mul(clip(add(-.4,mul(gust,1.9))),.048))
    blur=clip(mul(dist,1./(1800 if harbor else 840)))
    setp('Roughness',add(rough,mul(blur,.031)))
    atmosphere(ctx,g,bsdf)
    ctx.mats['water']=m
    return m
