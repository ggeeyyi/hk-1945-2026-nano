"""Two fixed-year shots. Reuse the HK80 measurements, the r04 track and a static seeded plant population."""
from types import SimpleNamespace
import numpy as np
from shots.lion import model as ridge

def camera(ctx):
    return ridge.camera(SimpleNamespace(round=4,u=ctx.u))

def terrain(ctx,x,y,z):
    return ridge.terrain(ctx,x,y,z)

def _ramp(g,x,lo,hi):
    n=g.node('MapRange')
    n.interpolation_type='SMOOTHSTEP'
    g.feed(x,n.inputs[0]); n.inputs[1].default_value=lo; n.inputs[2].default_value=hi
    return n.outputs[0]

def _grain(ctx):
    """Granite extends through both the exposed rock faces and the turf underneath."""
    from look import G,rgb
    stone=ridge._granite(ctx)
    g=G(stone)
    p=stone.node_tree.nodes.get('Principled BSDF')
    coord=g.node('NewGeometry')
    pos=coord.outputs['Position']
    normal=g.node('SeparateXYZ'); g.feed(coord.outputs['Normal'],normal.inputs[0])
    rain=g.node('VectorMath'); rain.operation='MULTIPLY'; rain.inputs[1].default_value=(1.68,1.49,.185)
    g.feed(pos,rain.inputs[0])
    dark=_ramp(g,g.noise(rain.outputs[0],.72,4),.52,.71)
    pits=g.noise(pos,12.,3,.66)
    patch=g.noise(pos,1.38,4,.61)
    rough=g.noise(pos,.58,5,.7)
    light=_ramp(g,normal.outputs[2],.3,.87)
    dry=g.fn('MULTIPLY',light,_ramp(g,patch,.54,.68))
    old=p.inputs['Base Color'].links[0].from_socket
    # Weathering runs down joint faces and lichen flecks collect on shallow ledges.
    washed=g.mix(old,rgb('55514a'),g.fn('MULTIPLY',dark,.68))
    bleached=g.mix(washed,rgb('a89d74'),g.fn('MULTIPLY',dry,.52))
    gran=g.mix(bleached,g.ramp(pits,[(.27,'372f2e'),(.46,'887e70'),(.7,'ded2c4')]),.245)
    g.feed(gran,p.inputs['Base Color'])
    g.feed(g.fn('ADD',.636,g.fn('MULTIPLY',rough,.35)),p.inputs['Roughness'])
    b=g.node('Bump')
    b.inputs['Strength'].default_value=.38; b.inputs['Distance'].default_value=.035
    g.feed(p.inputs['Normal'].links[0].from_socket,b.inputs['Normal']);g.feed(pits,b.inputs['Height'])
    g.feed(b.outputs['Normal'],p.inputs['Normal'])
    return stone

def _skin(ctx,surface,stone):
    import bpy
    from geometry import direct
    from look import G,rgb
    x,y,z=surface['x'],surface['y'],surface['z']
    X,Y=np.meshgrid(x,y)
    width=len(x)
    k=np.arange(z.size,dtype=np.int32).reshape(z.shape)[:-1,:-1].ravel()
    faces=np.column_stack((k,k+1,k+width+1,k+width))
    ground=stone.copy(); ground.name='Lion Rock · eroded grassland'
    g=G(ground)
    p=g.t.nodes.get('Principled BSDF')
    pos=g.node('NewGeometry').outputs['Position']
    fac=g.node('Attribute'); fac.attribute_name='Exposed joint'
    slope=fac.outputs['Fac']
    f=g.noise(pos,2.8,4,.71)
    blend=_ramp(g,g.fn('ADD',slope,g.fn('MULTIPLY',f,.76)),.64,1.2)
    fleck=g.noise(pos,.13,5,.61); m=g.noise(pos,.034,4,.64)
    tone=g.fn('ADD',g.fn('MULTIPLY',f,.26),
              g.fn('ADD',g.fn('MULTIPLY',fleck,.44),g.fn('MULTIPLY',m,.30)))
    c=['4f422c','78653a','a99960','c7af74'] if ctx.year<1947 else ['192e21','344725','5e6934','948757']
    grass=g.ramp(tone,list(zip((.22,.438,.55,.74),c)))
    color=g.mix(grass,p.inputs['Base Color'].links[0].from_socket,blend)
    g.feed(color,p.inputs['Base Color'])
    b=g.node('Bump')
    b.inputs['Strength'].default_value=.52; b.inputs['Distance'].default_value=.21
    g.feed(f,b.inputs['Height']);g.feed(p.inputs['Normal'].links[0].from_socket,b.inputs['Normal'])
    g.feed(b.outputs['Normal'],p.inputs['Normal'])
    ob=direct('Lion Rock · west shoulder',np.stack((X,Y,z),axis=-1),faces,4,[ground],smooth=True)
    attr=ob.data.attributes.new('Exposed joint','FLOAT','POINT')
    attr.data.foreach_set('value',np.ascontiguousarray(surface['rock'],np.float32).ravel())
    ctx.stats['lion_patch']=len(faces)

def _scarp(ctx,granite):
    """Refine the same surveyed outcrop, without a second ground layer."""
    import bpy,bmesh
    before=set(bpy.context.scene.objects)
    ridge._tors(ctx,granite)
    block,=set(bpy.context.scene.objects)-before
    me=block.data
    bm=bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=2,use_grid_fill=True)
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    a=np.empty((len(me.vertices),3),np.float32); norm=np.empty_like(a)
    me.vertices.foreach_get('co',a.ravel());me.vertices.foreach_get('normal',norm.ravel())
    x,y,z=a.T
    # Break up the smooth, almost flat northwest crest. Offsets stay below the
    # 5 m input cell size. Keep the crown low behind the projecting western crag.
    head=np.exp(-((x-2066.7)/6.)**2-((y-6676.)/6.9)**2)
    brow=head*np.exp(-((z-477.)/5.8)**2)
    nose=head*np.exp(-((z-467.5)/4.2)**2)
    gap=head*np.exp(-((z-471.)/1.65)**2)
    a[:,0]-=1.68*brow+2.1*nose-.44*gap
    a[:,1]-=.87*nose
    groove=np.abs(np.sin(.89*x-.33*y+.24*z+.13*np.sin(1.8*z+.42*y)))
    grain=(.086*np.sin(1.15*x+.72*y+.54*z)*np.sin(1.53*y+.31*z)+.045*np.cos(2.88*x+1.26*z))
    offset=grain-.156*np.exp(-(groove/.133)**2)
    a+=norm*offset[:,None]
    me.vertices.foreach_set('co',a.ravel())
    me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
    me.update()
    me.set_sharp_from_angle(angle=.62)
    ctx.stats['lion_tor']=len(me.polygons)

def _material(ctx,title,leaf):
    """One shared shader with individual leaf tints and a thin, diffuse backlit component."""
    import bpy
    from look import G,atmosphere
    mat=bpy.data.materials.new(title);mat.use_nodes=True
    g=G(mat); p=g.t.nodes.get('Principled BSDF')
    a=g.node('Attribute');a.attribute_name='Foliage'
    g.feed(a.outputs['Color'],p.inputs['Base Color'])
    p.inputs['Roughness'].default_value=.66 if leaf else .88
    p.inputs['Specular IOR Level'].default_value=.22 if leaf else .14
    if leaf:
        glow=g.node('BsdfTranslucent');g.feed(a.outputs['Color'],glow.inputs['Color'])
        diffuse=g.node('MixShader');diffuse.inputs[0].default_value=.205
        g.feed(p.outputs[0],diffuse.inputs[1]);g.feed(glow.outputs[0],diffuse.inputs[2])
        atmosphere(ctx,g,diffuse)
    else:atmosphere(ctx,g,p)
    return mat

def _colored(name,verts,indices,mat,colors,smooth=False):
    from geometry import direct
    if len(verts)==0:return 0
    nv=verts.shape[1]
    faces=indices[None,:,:]+np.arange(len(verts),dtype=np.int32)[:,None,None]*nv
    ob=direct(name,verts,faces,indices.shape[1],[mat],smooth=smooth)
    # Constant linearly encoded colour per blade, separate value at tip and base for the grass.
    linear=np.empty((*verts.shape[:2],4),np.float32)
    linear[:,:,:3]=np.clip(colors,0.,1.)**2.2
    linear[:,:,3]=1.
    attr=ob.data.color_attributes.new(name='Foliage',type='BYTE_COLOR',domain='POINT')
    attr.data.foreach_set('color',linear.ravel())
    return len(ob.data.polygons)

def _vertical(angle):
    return np.c_[np.cos(angle),np.sin(angle),np.zeros(len(angle))]

def _stems(root,tip,r,mat):
    n=len(root)
    # Narrow taper from older to younger branches.
    ang=np.arange(3)*np.pi*2/3
    axis=tip-root
    normal=np.cross(axis,[.26,.81,.0])
    normal/=np.maximum(1.e-8,np.linalg.norm(normal,axis=1,keepdims=True))
    side=np.cross(axis,normal);side/=np.maximum(1.e-8,np.linalg.norm(side,axis=1,keepdims=True))
    span=normal[:,None,:]*np.cos(ang)[None,:,None]+side[:,None,:]*np.sin(ang)[None,:,None]
    verts=np.concatenate((root[:,None,:]+r[:,None,None]*span,tip[:,None,:]+.27*r[:,None,None]*span),axis=1)
    return _colored('Lion Rock · bent stems',verts,np.array([(0,1,4,3),(1,2,5,4),(2,0,3,5)]),mat,
                    np.array([[[.254,.196,.105]]]),smooth=True)

def _bushes(ctx,grid,leaf,bark):
    # Roots and species do not depend on frame, lens, or the position on the track.
    rng=np.random.default_rng(480708)
    modern=ctx.year>=1947
    x,y,z,r,w,s,seed=grid['shrubs'].T
    # An envelope containing all camera frusta. Include a few more metres around the silhouette.
    ok=(y<=6752)&(y>6600)&(x>1970)&(x<2220)&(z>382)&(z<484.2)
    ok&=seed<(1. if modern else .19)
    x,y,z,r,w=x[ok],y[ok],z[ok],r[ok],w[ok]
    r=np.minimum(r*(1.26 if modern else .42),3.7 if modern else .69)
    low=np.clip((z-414)/48,0.,1.)
    # Main shoots divided at different heights. No filled ellipsoid or identical sub-crowns.
    count=np.clip(np.rint((2.7+r*3.4)*(.72+.54*low)+w*2.),3,14).astype(int)
    ids=np.repeat(np.arange(len(x)),count)
    roots=np.c_[x,y,z]
    root=roots[ids].astype(float);root[:,2]-=.13
    length=r[ids]
    phi=rng.uniform(0,np.pi*2,len(ids))
    crownwidth=length*rng.uniform(.13,1.,len(ids))
    shoot=_vertical(phi)*crownwidth[:,None]
    shoot[:,0]+=.18*length
    shoot[:,2]=.11+length*rng.uniform(.81,1.41,len(ids))-.54*crownwidth
    fork=root+shoot
    close=low[ids]
    tid=np.repeat(np.arange(len(ids)),rng.integers(3,7,len(ids))+(2*close).astype(int))
    branch_start=root[tid]+shoot[tid]*rng.uniform(.48,.95,(len(tid),1))
    angle=phi[tid]+rng.uniform(-2.,2.,len(tid))
    bsize=length[tid]*rng.uniform(.19,.45,len(tid))
    bdir=_vertical(angle)
    bdir[:,2]=rng.uniform(.31,1.21,len(tid))
    tip=branch_start+bdir*bsize[:,None]
    ctx.stats['lion_roots']=len(roots)
    ctx.stats['lion_branches']=_stems(np.vstack((root,branch_start)),np.vstack((fork,tip)),
                 np.r_[np.clip(.026*length,.012,.055),np.clip(.027*bsize,.005,.018)],bark)
    # Six to twelve tapered leaves per twig, alternating in pitch and azimuth.
    nleaves=np.clip((5.+close[tid]*3.3+bsize*3.).astype(int),5,12)
    j=np.repeat(np.arange(len(tid)),nleaves)
    order=np.arange(len(j))-np.repeat(np.cumsum(nleaves)-nleaves,nleaves)
    frac=.14+.86*(order+.5)/nleaves[j]
    az=angle[j]+order*2.4+rng.uniform(-.4,.4,len(j))
    bases=branch_start[j]+(tip[j]-branch_start[j])*frac[:,None]
    vec=_vertical(az)
    side=_vertical(az+np.pi*.5)
    side[:,2]=rng.uniform(-.75,.75,len(j))
    vec[:,2]=rng.uniform(-.52,.67,len(j))
    scale=np.clip(.075+bsize[j]*.26,.082,.29)*rng.uniform(.65,1.35,len(j))
    vec*=scale[:,None]
    side*=(scale*rng.uniform(.175,.34,len(j)))[:,None]
    mid=bases+vec*.47
    mid[:,2]+=scale*.14
    verts=np.stack((bases,mid+side,bases+vec,mid-side),axis=1)
    dry=np.clip(.14+(.95-w[ids[tid[j]]])*.49+rng.normal(0,.129,len(j))+.14*frac,0.,1.)
    deep=np.array([.108,.185,.101]) if modern else np.array([.186,.204,.089])
    pale=np.array([.564,.623,.219]) if modern else np.array([.647,.567,.279])
    color=deep+(pale-deep)*dry[:,None]
    ctx.stats['lion_leaf_polys']=_colored('Lion Rock · windward leaves',verts,
                          np.array([(0,2,1),(0,3,2)]),leaf,color[:,None,:])

def _interp(grid,x,y):
    u=np.clip(np.searchsorted(grid['x'],x)-1,0,len(grid['x'])-2)
    v=np.clip(np.searchsorted(grid['y'],y)-1,0,len(grid['y'])-2)
    p=(x-grid['x'][u])/(grid['x'][u+1]-grid['x'][u])
    q=(y-grid['y'][v])/(grid['y'][v+1]-grid['y'][v])
    # Match the local grid's piecewise-linear patch rather than nearest DTM samples.
    def val(key):
        f=grid[key]
        return (1.-q)*((1.-p)*f[v,u]+p*f[v,u+1])+q*((1.-p)*f[v+1,u]+p*f[v+1,u+1])
    return val('z'),val('rock'),val('wet')

def _grass(ctx,grid,leaf):
    rng=np.random.default_rng(90041)
    modern=ctx.year>=1947
    # Dry patches between exposed stone, including the broken saddle behind the crown.
    pts=np.concatenate((rng.uniform((1990,6660),(2165,6750),(29000,2)),
                        rng.uniform((2027,6674),(2115,6724),(35500,2))))
    x,y=pts.T
    h,rock,w=_interp(grid,x,y)
    wave=.29*np.sin(.74*x+.39*y)+.23*np.sin(.29*x-.57*y)+.15*np.sin(1.31*x+.66*y)
    keep=(h>416)&(h<489.)&(rock<.77)&(rng.random(len(x))<(.64+wave)*(1.-rock)**1.7)
    x,y,h,w,wave=(p[keep] for p in (x,y,h,w,wave))
    stem=(.11+.18*w+.09*wave)*rng.uniform(.72,1.81,len(x))
    ids=np.repeat(np.arange(len(x)),rng.integers(3,8,len(x)))
    angle=rng.uniform(-np.pi,np.pi,len(ids))
    width=rng.uniform(.008,.033,len(ids))
    extent=stem[ids]*rng.uniform(.51,1.39,len(ids))
    roots=np.c_[x[ids],y[ids],h[ids]-extent*.27-.036]
    rad=_vertical(angle);roots+=rad*(extent*.15)[:,None]
    side=_vertical(angle+np.pi*.5)*width[:,None]
    blade=rad*(extent*.42)[:,None]
    blade[:,0]+=.48*extent
    middle=roots+blade*.29;middle[:,2]+=.79*extent
    tip=roots+blade;tip[:,2]+=extent*rng.uniform(1.,1.45,len(ids))
    verts=np.stack((roots-side,roots+side,middle+side*.59,middle-side*.59,tip),axis=1)
    green=np.array([.308,.377,.116]) if modern else np.array([.439,.382,.166])
    dry=np.array([.718,.669,.324]) if modern else np.array([.869,.74,.424])
    v=np.clip(.83-w[ids]*.56+rng.normal(0,.15,len(ids))+.095*wave[ids],0.,1.)
    col=(green+(dry-green)*v[:,None])[:,None,:]*np.array([.52,.56,.85,.88,1.12])[None,:,None]
    ctx.stats['lion_blades']=len(ids)
    ctx.stats['lion_grass']=_colored('Lion Rock · ridge sedge',verts,
                np.array([(0,1,2),(0,2,3),(3,2,4)]),leaf,col,True)

def build(ctx):
    if ctx.shot!='lion':return
    with np.load(ridge.HERE/'surface.npz') as source:
        grid={key:source[key] for key in source.files}
    stone=_grain(ctx)
    _skin(ctx,grid,stone)
    _scarp(ctx,stone)
    leaf=_material(ctx,'Lion Rock · broadleaf and sedge',True)
    bark=_material(ctx,'Lion Rock · twigs',False)
    _bushes(ctx,grid,leaf,bark)
    _grass(ctx,grid,leaf)
