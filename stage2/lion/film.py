import numpy as np
from numpy import arange, clip, cos, pi, sin, stack
from shots.lion.model import camera, terrain

def build(ctx):
    from stage3.lion import film
    film.build(ctx)

def _node(g,kind,*values,**inputs):
    n=g.node(kind)
    for v,s in zip(values,n.inputs):g.feed(v,s)
    for k,v in inputs.items():g.feed(v,n.inputs[k])
    return n

def _ramp(g,x,lo,hi):
    n=_node(g,'MapRange',x,lo,hi)
    n.interpolation_type='SMOOTHSTEP'
    return n.outputs[0]

def _skin(ctx,grid,stone):
    from geometry import direct
    from look import G
    ground=stone.copy()
    ground.name='Lion Rock · eroded grassland'
    g=G(ground)
    p=g.t.nodes['Principled BSDF'].inputs
    pos=g.node('NewGeometry').outputs['Position']
    joint=g.node('Attribute')
    joint.attribute_name='Exposed joint'
    def add(a,b):return g.fn('ADD',a,b)
    def mul(a,b):return g.fn('MULTIPLY',a,b)
    f=g.noise(pos,2.8,4,.71)
    blend=_ramp(g,add(joint.outputs['Fac'],mul(f,.76)),.64,1.2)
    fleck=g.noise(pos,.13,5,.61)
    m=g.noise(pos,.034,4,.64)
    tone=add(mul(f,.26),add(mul(fleck,.44),mul(m,.3)))
    colors='4f422c 78653a a99960 c7af74' if ctx.year<1947 else '192e21 344725 5e6934 948757'
    grass=g.ramp(tone,zip((.22,.438,.55,.74),colors.split()))
    base=p['Base Color']
    g.feed(g.mix(grass,base.links[0].from_socket,blend),base)
    normal=p['Normal']
    b=_node(g,'Bump',Strength=.52,Distance=.21,Height=f,Normal=normal.links[0].from_socket)
    g.feed(b.outputs['Normal'],normal)

    z=grid['z']
    w=z.shape[1]
    k=arange(z.size,dtype='i').reshape(z.shape)[:-1,:-1].reshape(-1,1)
    verts=stack((*np.meshgrid(grid['x'],grid['y']),z),-1)
    mesh=direct('Lion Rock · west shoulder',verts,k+[0,1,w+1,w],4,[ground],smooth=True).data
    attr=mesh.attributes.new('Exposed joint','FLOAT','POINT')
    attr.data.foreach_set('value',grid['rock'].astype('f').ravel())
    ctx.stats['lion_patch']=len(k)

def _material(ctx,title,leaf):
    import bpy
    from look import G,atmosphere
    mat=bpy.data.materials.new(title)
    mat.use_nodes=True
    g=G(mat)
    p=g.t.nodes['Principled BSDF']
    a=g.node('Attribute')
    a.attribute_name='Foliage'
    color=a.outputs['Color']
    g.feed(color,p.inputs['Base Color'])
    g.feed(.66 if leaf else .88,p.inputs['Roughness'])
    g.feed(.22 if leaf else .14,p.inputs['Specular IOR Level'])
    if leaf:
        glow=_node(g,'BsdfTranslucent',Color=color)
        p=_node(g,'MixShader',.205,p.outputs[0],glow.outputs[0])
    atmosphere(ctx,g,p)
    return mat

def _colored(name,v,faces,mat,colors,smooth=False):
    from geometry import direct
    if not len(v):return 0
    n,w,_=v.shape
    indices=arange(n,dtype='i')[:,None,None]*w+faces
    mesh=direct(name,v,indices,len(faces[0]),[mat],smooth=smooth).data
    rgba=np.ones((n,w,4),'f')
    rgba[...,:3]=clip(colors,0,1)**2.2
    attr=mesh.color_attributes.new(name='Foliage',type='BYTE_COLOR',domain='POINT')
    attr.data.foreach_set('color',rgba.ravel())
    return len(mesh.polygons)

def _ids(count):
    return arange(len(count)).repeat(count)

def _dir(a,z=0):
    return np.c_[cos(a),sin(a),np.broadcast_to(z,a.shape)]

def _tint(t,colors):
    a,b=np.array(colors)
    return a+(b-a)*clip(t,0,1)[:,None,None]

def _stems(root,tip,r,mat):
    def unit(v):
        return v/np.maximum(1e-8,np.linalg.norm(v,axis=1,keepdims=True))
    axis=tip-root
    normal=unit(np.cross(axis,[.26,.81,0]))
    side=unit(np.cross(axis,normal))
    a=arange(3)[:,None]*pi*2/3
    span=normal[:,None]*cos(a)+side[:,None]*sin(a)
    r=r[:,None,None]
    v=np.hstack((root[:,None]+r*span,tip[:,None]+.27*r*span))
    return _colored('Lion Rock · bent stems',v,[(0,1,4,3),(1,2,5,4),(2,0,3,5)],
                    mat,[.254,.196,.105],True)

def _bushes(ctx,grid,leaf,bark):
    rng=np.random.default_rng(480708)
    U=rng.uniform
    modern=ctx.year>=1947
    shrubs=grid['shrubs']
    x,y,z,*_,seed=shrubs.T
    ok=(y<=6752)&(y>6600)&(x>1970)&(x<2220)&(z>382)&(z<484.2)
    roots=shrubs[ok&(seed<(1 if modern else .19))]
    ctx.stats['lion_roots']=len(roots)
    z,r,w=roots[:,2:5].T
    r=np.minimum(r*(1.26 if modern else .42),3.7 if modern else .69)
    low=clip((z-414)/48,0,1)
    i=_ids(clip(np.rint((2.7+r*3.4)*(.72+.54*low)+w*2),3,14).astype(int))
    n=len(i)
    root=roots[i,:3].astype(float)
    root[:,2]-=.13
    length=r[i]
    phi=U(0,2*pi,n)
    width=length*U(.13,1,n)
    shoot=_dir(phi)*width[:,None]
    shoot[:,0]+=.18*length
    shoot[:,2]=.11+length*U(.81,1.41,n)-.54*width

    # Split shoots into twigs, then distribute leaves along each twig.
    t=_ids(rng.integers(3,7,n)+(2*low[i]).astype(int))
    n=len(t)
    start=root[t]+shoot[t]*U(.48,.95,(n,1))
    angle=phi[t]+U(-2,2,n)
    size=length[t]*U(.19,.45,n)
    tip=start+_dir(angle,U(.31,1.21,n))*size[:,None]
    radius=np.r_[clip(.026*length,.012,.055),clip(.027*size,.005,.018)]
    ctx.stats['lion_branches']=_stems(np.r_[root,start],np.r_[root+shoot,tip],radius,bark)

    count=clip((5+low[i[t]]*3.3+size*3).astype(int),5,12)
    j=_ids(count)
    n=len(j)
    order=arange(n)-(count.cumsum()-count)[j]
    frac=.14+.86*(order+.5)/count[j]
    az=angle[j]+order*2.4+U(-.4,.4,n)
    base=start[j]+(tip-start)[j]*frac[:,None]
    side=_dir(az+pi/2,U(-.75,.75,n))
    vec=_dir(az,U(-.52,.67,n))
    scale=clip(.075+size[j]*.26,.082,.29)*U(.65,1.35,n)
    vec*=scale[:,None]
    side*=(scale*U(.175,.34,n))[:,None]
    mid=base+vec*.47
    mid[:,2]+=scale*.14
    v=stack((base,mid+side,base+vec,mid-side),1)
    dry=.14+(.95-w[i[t[j]]])*.49+rng.normal(0,.129,n)+.14*frac
    colors=([.108,.185,.101],[.564,.623,.219]) if modern else ([.186,.204,.089],[.647,.567,.279])
    ctx.stats['lion_leaf_polys']=_colored('Lion Rock · windward leaves',v,
                                         [(0,2,1),(0,3,2)],leaf,_tint(dry,colors))

def _interp(grid,x,y):
    def cell(a,p):
        i=clip(a.searchsorted(p)-1,0,len(a)-2)
        return i,(p-a[i])/(a[i+1]-a[i])
    i,u=cell(grid['x'],x)
    j,v=cell(grid['y'],y)
    def sample(f):
        def row(k):return (1-u)*f[k,i]+u*f[k,i+1]
        return (1-v)*row(j)+v*row(j+1)
    return tuple(sample(grid[k]) for k in ('z','rock','wet'))

def _grass(ctx,grid,leaf):
    rng=np.random.default_rng(90041)
    U=rng.uniform
    x,y=np.r_[U((1990,6660),(2165,6750),(29000,2)),U((2027,6674),(2115,6724),(35500,2))].T
    h,rock,w=_interp(grid,x,y)
    wave=.29*sin(.74*x+.39*y)+.23*sin(.29*x-.57*y)+.15*sin(1.31*x+.66*y)
    keep=(h>416)&(h<489)&(rock<.77)&(rng.random(len(x))<(.64+wave)*(1-rock)**1.7)
    x,y,h,w,wave=(p[keep] for p in (x,y,h,w,wave))
    stem=(.11+.18*w+.09*wave)*U(.72,1.81,len(x))
    i=_ids(rng.integers(3,8,len(x)))
    n=len(i)
    angle=U(-pi,pi,n)
    side=_dir(angle+pi/2)*U(.008,.033,(n,1))
    extent=stem[i]*U(.51,1.39,n)
    rad=_dir(angle)
    root=np.c_[x[i],y[i],h[i]-extent*.27-.036]+rad*(extent*.15)[:,None]
    blade=rad*(extent*.42)[:,None]
    blade[:,0]+=.48*extent
    mid=root+blade*.29
    mid[:,2]+=.79*extent
    tip=root+blade
    tip[:,2]+=extent*U(1,1.45,n)
    v=stack((root-side,root+side,mid+side*.59,mid-side*.59,tip),1)
    colors=([.308,.377,.116],[.718,.669,.324]) if ctx.year>=1947 else ([.439,.382,.166],[.869,.74,.424])
    dry=.83-w[i]*.56+rng.normal(0,.15,n)+.095*wave[i]
    col=_tint(dry,colors)*np.array([.52,.56,.85,.88,1.12])[:,None]
    ctx.stats['lion_blades']=n
    ctx.stats['lion_grass']=_colored('Lion Rock · ridge sedge',v,
                                    [(0,1,2),(0,2,3),(3,2,4)],leaf,col,True)
