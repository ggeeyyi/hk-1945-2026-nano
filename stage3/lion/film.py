"""Lion Rock. Both years share the surveyed ridge and inferred granite fractures."""
from itertools import combinations, product
import numpy as np
from numpy import linalg, sin
from shots.lion.model import HERE, camera, terrain, _tors
from stage2.lion.film import _node, _interp, _skin, _material, _bushes, _grass

prefix='Lion Rock · '

def _granite(ctx):
    import bpy
    from look import rgb, atmosphere
    from stage2.sky.film import Graph

    mat=bpy.data.materials.new(prefix+'coarse weathered granite')
    mat.use_nodes=True
    g=Graph(mat.node_tree)
    p=g.t.nodes['Principled BSDF']
    geo=g.node('NewGeometry').outputs
    pos,normal=geo['Position'],geo['Normal']
    up=_node(g,'SeparateXYZ',normal).outputs[2]
    add,mul,sub,_,high,*_=g.ops()
    ramp=g.map

    vein=g.noise(pos,.31,4)
    damage=g.noise(pos,1.85,3,.63)
    warp=add(mul(vein,.98),mul(damage,.27))
    stain=g.noise(pos,.68,4,.596)
    def crack(axis,span,mask,width,shift):
        q=add(g.vec('DOT_PRODUCT',pos,axis),shift)
        edge=g.fn('PINGPONG',q,span)
        return mul(sub(1,ramp(edge,.008,width)),ramp(mask,.456,.609))

    seam=high(crack((.91,.35,-.18),1.865,stain,.102,warp),
              crack((-.27,.38,1),1.595,damage,.072,add(mul(stain,.79),mul(vein,-.53))))
    streak=g.vec('MULTIPLY',pos,(1.41,1.18,.155))
    wet=ramp(g.noise(streak,.84,4,.61),.49,.666)
    crown=ramp(up,.22,.91)
    shade=mul(wet,sub(.84,mul(crown,.68)))
    tone=add(mul(vein,.6),mul(g.noise(pos,.109),.4))
    base=g.ramp(tone,zip((.27,.42,.5,.58,.71),'544c43 827768 a69b8d bcae99 d4c5a7'.split()))
    base=g.mix(base,rgb('493f34'),shade)
    base=g.mix(base,rgb('c6b690'),mul(mul(ramp(damage,.53,.69),crown),.52))
    grain=g.noise(pos,12,2,.54)
    minerals=g.ramp(grain,zip((.27,.395,.51,.635,.78),'383532 605952 a59a8c dfd9cc e1d5c8'.split()))
    base=g.mix(base,minerals,.305)
    fleck=g.noise(pos,4.9,3,.55)
    for color,k,a,b in [('995c39',.53,(stain,.493,.655),(fleck,.368,.588)),
                        ('e6decc',.47,(fleck,.525,.635),(grain,.454,.631))]:
        base=g.mix(base,rgb(color),mul(mul(ramp(*a),ramp(*b)),k))
    g.feed(g.mix(base,rgb('372f2a'),mul(seam,.31)),p.inputs['Base Color'])
    g.feed(add(.62,mul(g.noise(pos,3.2,2),.3)),p.inputs['Roughness'])
    g.feed(.255,p.inputs['Specular IOR Level'])
    height=add(add(mul(damage,.61),mul(vein,.91)),mul(seam,-.36))
    for h,s,d in ((height,.69,.123),(grain,.26,.022)):
        normal=_node(g,'Bump',Strength=s,Distance=d,Height=h,Normal=normal).outputs[0]
    g.feed(normal,p.inputs['Normal'])
    atmosphere(ctx,g,p)
    return mat

def _cell(planes,center,verts,faces):
    # Intersect triples of planes and keep vertices inside all half-spaces.
    n,d=planes[:,:3],planes[:,3]
    t=np.array(list(combinations(range(len(d)),3)))
    t=t[abs(linalg.det(n[t]))>1e-7]
    v=linalg.solve(n[t],d[t,None])[...,0]
    inside=(v@n.T<=d+1e-7).all(1)
    t,v=t[inside],v[inside]
    start=len(verts)
    for i,normal in enumerate(n):
        ids=np.where(t==i)[0]
        if len(ids)<3:continue
        q=v[ids]
        q-=q.mean(0)
        a=q[linalg.norm(q,axis=1).argmax()]
        angle=np.arctan2(q@np.cross(normal,a),q@a)
        faces.append(start+ids[angle.argsort()])
    verts.extend(v+center)

def _scarp(ctx,grid,stone):
    import bpy, bmesh
    objects=bpy.context.scene.objects
    before=set(objects)
    _tors(ctx,stone)
    ob,=set(objects)-before
    mesh=ob.data
    cloud=np.array([v.co[:] for v in mesh.vertices])
    big,loose=np.split(cloud,[18*162])

    rng=np.random.default_rng(19450541)
    U=rng.uniform
    # Fit ledges to the exposed rock between the original large blocks.
    x,y=np.array([(2067,6685),(2070,6686),(2074,6687),(2078,6685),(2082,6684),
                  (2086,6684),(2091,6687),(2061,6682),(2063,6689),(2081,6679),
                  (2086,6677),(2092,6676),(2077,6681)]).T
    z=_interp(grid,x,y)[0]
    r=U([2.3,1.7,2.35,.31],[4.35,3.5,4.8,1.2],(len(x),4))
    centers=np.c_[x,y,np.minimum(491.1,z+r[:,3])-r[:,2]]
    ledges=centers[:,None]+r[:,None,:3]*list(product((-1,1),repeat=3))
    blocks=[*big.reshape(-1,162,3),*ledges]
    edges=[e for e in product((-1,0,1),repeat=3) if e.count(0)==1]
    verts,faces,ranges=[],[],[]
    for i,p in enumerate([*blocks,*loose.reshape(-1,42,3)]):
        large=i<len(blocks)
        center=(p.max(0)+p.min(0))*.5
        p=p-center
        axes=[[.91,.35,-.18],[-.39,1,.13],[-.18,.23,1]]+rng.normal(0,.085,(3,3))
        n=np.vstack((axes,-axes,edges@axes+rng.normal(0,.17,(12,3))))
        n/=linalg.norm(n,axis=1,keepdims=True)
        support=(p@n.T).max(0)*np.r_[U(.9,1,6),U(.78,.994,12)]

        parts=[[]]
        def split(index,axis,shift,gap):
            half=parts.pop(index)
            for s in (1,-1):
                parts.append(half+[[*(s*n[axis]),s*shift*support[axis]-gap]])

        if large:
            split(0,int(i%4==0),U(-.29,.25),U(.048,.116))
            if i<18 or rng.random()<.4:
                split(rng.integers(2),2,U(-.15,.56),.061)
        z=p[:,2]
        for cuts in parts:
            d=support-U(0,.36,len(n)) if large else support
            planes=np.vstack((np.c_[n,d],*cuts,[0,0,1,z.max()],[0,0,-1,-z.min()]))
            start=len(verts)
            _cell(planes,center,verts,faces)
            if len(verts)>start:
                ranges.append((start,len(verts),.119 if large else .059))

    # Weld each piece separately to leave the fractures open.
    mesh.clear_geometry()
    mesh.from_pydata(verts,[],faces)
    bm=bmesh.new()
    bm.from_mesh(mesh)
    ordered=bm.verts[:]
    for i,j,limit in ranges:
        bmesh.ops.remove_doubles(bm,verts=ordered[i:j],dist=limit)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mod=ob.modifiers.new('Granite spalls','BEVEL')
    mod.width=.042
    mod.segments=2
    mod.angle_limit=.27
    mod.use_clamp_overlap=True
    ctx.stats.update(lion_tor=len(mesh.polygons),lion_blocks=len(ranges),lion_benches=len(ledges))

def build(ctx):
    if ctx.shot!='lion':return
    with np.load(HERE/'surface.npz') as src:
        grid=dict(src)
    stone=_granite(ctx)
    x,y=np.meshgrid(grid['x']-2075,grid['y']-6680)
    z=grid['z']-480
    def mask(x):return np.clip(x,0,1)
    strength=mask((grid['rock']-.58)/.36)*mask((z+45)/22)*mask((46-np.hypot(x,y))/17)
    a=.91*x+.35*y-.18*z+.25*sin(.87*y+.21*z)
    b=z-.18*x+.23*y
    slots=np.exp(-(sin(.74*a+.33*sin(.26*y))/.187)**2)
    beds=np.arctan(3.15*sin(1.42*b+.3*np.cos(.42*x)))
    skin=dict(grid,z=grid['z']-strength*(.49+.44*slots+.27*beds))
    _skin(ctx,skin,stone)
    _scarp(ctx,grid,stone)
    leaf=_material(ctx,prefix+'broadleaf and sedge',True)
    _bushes(ctx,grid,leaf,_material(ctx,prefix+'twigs',False))
    _grass(ctx,skin,leaf)
