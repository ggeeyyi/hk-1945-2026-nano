"""F-14. Keep the surveyed ridge and paired track. Fracture directions, depths,
exfoliation benches, crystal clusters and weathering are inferred, not surveyed.
Local units are metres. Both years use exactly the same parent rock.
"""
from itertools import combinations
import numpy as np
from stage2.lion import film as old
from shots.lion import model as ridge

camera = old.camera
terrain = old.terrain


def _granite(ctx):
    import bpy
    from look import G, rgb, atmosphere
    mat = bpy.data.materials.new('Lion Rock · coarse weathered granite')
    mat.use_nodes = True
    g = G(mat)
    p = g.t.nodes.get('Principled BSDF')
    geo = g.node('NewGeometry')
    xyz = geo.outputs['Position']
    n = g.node('SeparateXYZ')
    g.feed(geo.outputs['Normal'], n.inputs[0])
    add = lambda a,b:g.fn('ADD',a,b)
    mul = lambda a,b:g.fn('MULTIPLY',a,b)
    remap = lambda x,lo,hi:old._ramp(g,x,lo,hi)
    def dot(axis):
        v = g.node('VectorMath')
        v.operation = 'DOT_PRODUCT'
        g.feed(xyz, v.inputs[0])
        v.inputs[1].default_value = axis
        return v.outputs['Value']

    # Unequal, interrupted secondary fractures across the larger geometric cuts.
    veins = g.noise(xyz, .31, 4, .58)
    damage = g.noise(xyz, 1.85, 3, .63)
    warp = add(mul(veins,.98),mul(damage,.27))
    stain_map = g.noise(xyz,.68,4,.596)
    def crack(axis,spacing,mask,width,warp):
        q = add(dot(axis),warp)
        edge = g.fn('PINGPONG',q,spacing*.5)
        return mul(g.fn('SUBTRACT',1,remap(edge,.008,width)),remap(mask,.456,.609))
    seam = g.fn('MAXIMUM',crack((.91,.35,-.18),3.73,stain_map,.102,warp),
                crack((-.27,.38,1.),3.19,damage,.072,add(mul(stain_map,.79),mul(veins,-.53))))
    striae = g.node('VectorMath')
    striae.operation = 'MULTIPLY'
    g.feed(xyz,striae.inputs[0])
    striae.inputs[1].default_value = (1.41,1.18,.155)
    wet = remap(g.noise(striae.outputs[0],.84,4,.61),.49,.666)
    crown = remap(n.outputs[2],.22,.91)
    stain = mul(wet,g.fn('SUBTRACT',.84,mul(crown,.68)))
    base = g.ramp(add(mul(veins,.60),mul(g.noise(xyz,.109,3),.40)),
                  [(.27,'544c43'),(.42,'827768'),(.50,'a69b8d'),(.58,'bcae99'),(.71,'d4c5a7')])
    base = g.mix(base,rgb('493f34'),stain)
    base = g.mix(base,rgb('c6b690'),mul(mul(remap(damage,.53,.69),crown),.52))
    # Bound the contrast of dark mica and pale quartz clusters at moving-camera scale.
    grains = g.noise(xyz,12.,2,.54)
    minerals = g.ramp(grains,[(.27,'383532'),(.395,'605952'),(.51,'a59a8c'),(.635,'dfd9cc'),(.78,'e1d5c8')])
    base = g.mix(base,minerals,.305)
    flecks = g.noise(xyz,4.9,3,.55)
    oxide = mul(remap(stain_map,.493,.655),remap(flecks,.368,.588))
    base = g.mix(base,rgb('995c39'),mul(oxide,.53))
    quartz = mul(remap(flecks,.525,.635),remap(grains,.454,.631))
    base = g.mix(base,rgb('e6decc'),mul(quartz,.47))
    g.feed(g.mix(base,rgb('372f2a'),mul(seam,.31)),p.inputs['Base Color'])
    g.feed(add(.62,mul(g.noise(xyz,3.2,2),.30)),p.inputs['Roughness'])
    p.inputs['Specular IOR Level'].default_value=.255
    height = add(add(mul(damage,.61),mul(veins,.91)),mul(seam,-.36))
    normal = geo.outputs['Normal']
    for field, strength, distance in ((height,.69,.123),(grains,.26,.022)):
        bump=g.node('Bump')
        bump.inputs['Strength'].default_value=strength
        bump.inputs['Distance'].default_value=distance
        g.feed(field,bump.inputs['Height'])
        g.feed(normal,bump.inputs['Normal'])
        normal=bump.outputs['Normal']
    g.feed(normal,p.inputs['Normal'])
    atmosphere(ctx,g,p)
    return mat


def _clipped(normals, bounds):
    """Intersect half-spaces in local coordinates and order each plane's edge loop."""
    tri = np.array(list(combinations(range(len(bounds)),3)))
    m = normals[tri]
    ok = np.abs(np.linalg.det(m)) > 1.e-7
    tri = tri[ok]
    v = np.linalg.solve(m[ok],bounds[tri][...,None])[...,0]
    ok = (v @ normals.T <= bounds+1.e-7).all(axis=1)
    tri, v = tri[ok], v[ok]
    faces=[]
    for i, normal in enumerate(normals):
        ids = np.where((tri == i).any(axis=1))[0]
        if len(ids)<3: continue
        q = v[ids] - v[ids].mean(axis=0)
        axis = q[np.argmax(np.linalg.norm(q,axis=1))]
        side = np.cross(normal,axis)
        faces.append(ids[np.argsort(np.arctan2(q@side,q@axis))].tolist())
    return v, faces


def _scarp(ctx,grid,stone):
    """Fit oriented planes against the prior tor envelope, then open the joints."""
    import bpy
    from geometry import direct
    before=set(bpy.context.scene.objects)
    ridge._tors(ctx,stone)
    template,=set(bpy.context.scene.objects)-before
    mesh=template.data
    cloud=np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get('co',cloud.ravel())
    bpy.data.objects.remove(template,do_unlink=True)
    bpy.data.meshes.remove(mesh)
    # shots/lion/weathered.py returns 18 large supports followed by loose blocks.
    big=cloud[:18*162].reshape(-1,162,3).astype(float)
    loose=cloud[18*162:].reshape(-1,42,3).astype(float)
    rng=np.random.default_rng(19450541)
    # Cleavage planes across the north face, steep cross joints and sheeting.
    primary=np.array([[.91,.35,-.18],[-.39,1.,.13],[-.18,.23,1.]])
    edges=np.array([[a,b,c] for a in (-1,0,1) for b in (-1,0,1)
                    for c in (-1,0,1) if abs(a)+abs(b)+abs(c)==2])
    vertices=[]; faces=[]; pieces=0; ranges=[]
    # Additional beds embedded along the exposed DTM face. Avoid the grass and
    # western skyline, follow local height and recess each heel beneath ground.
    ledges=[]
    for x,y in ((2067,6685),(2070,6686),(2074,6687),(2078,6685),(2082,6684),
                (2086,6684),(2091,6687),(2097,6688),(2103,6687),(2066,6689),
                (2072,6690),(2078,6689),(2083,6689),(2061,6682),(2063,6689),
                (2081,6679),(2086,6677),(2092,6676),(2077,6681)):
        z,rock,_=old._interp(grid,np.array([x]),np.array([y]))
        if rock[0]<.48: continue
        rx,ry,h=rng.uniform([2.3,1.7,2.35],[4.35,3.5,4.8])
        cap=min(491.1,z[0]+rng.uniform(.31,1.2))
        ledges.append(np.array((x,y,cap-h))+np.array((rx,ry,h))*np.array(
            [(i,j,k) for i in (-1,1) for j in (-1,1) for k in (-1,1)]))

    for index,points in enumerate([*big,*ledges,*loose]):
        large=index<len(big)+len(ledges)
        center=.5*(points.max(axis=0)+points.min(axis=0))
        points=points-center
        axes=primary+rng.normal(0,.085,(3,3))
        bevel=edges@axes+rng.normal(0,.17,(12,3))
        normals=np.vstack((axes,-axes,bevel))
        normals/=np.linalg.norm(normals,axis=1)[:,None]
        support=(points@normals.T).max(axis=0)
        # Exfoliation truncates edges unequally. Preserve the old crown elevation.
        support[:6]*=rng.uniform(.90,1.,6)
        support[6:]*=rng.uniform(.78,.994,12)
        n=normals[2]
        cuts=[[]]
        if large:
            # Split only some of the sub-blocks a second time. Material continues
            # across the voids in world space; the dark slots are actual cavities.
            i = 0 if index%4 else 1
            q=normals[i]
            shift=rng.uniform(-.29,.25)*support[i]
            gap=rng.uniform(.048,.116)
            cuts=[[(q,shift-gap)],[(-q,-shift-gap)]]
            if index<len(big) or rng.random()<.4:
                half=cuts.pop(rng.integers(2))
                dz=support[2]*rng.uniform(-.15,.56)
                cuts.extend([half+[(n,dz-.061)],half+[(-n,-dz-.061)]])
        for section in cuts:
            d=support.copy()
            if large:
                d-=rng.uniform(0,.36,len(d))
            ns=np.vstack([normals]+[a for a,b in section])
            ds=np.r_[d,np.asarray([b for a,b in section])]
            # Keep top and bottom within the old profile, without a level table.
            ns=np.vstack((ns,[0,0,1],[0,0,-1]))
            ds=np.r_[ds,points[:,2].max(),-points[:,2].min()]
            v,polys=_clipped(ns,ds)
            if not polys:continue
            offset=len(vertices)
            vertices.extend(v+center)
            faces.extend([[j+offset for j in face] for face in polys])
            ranges.append((offset,len(vertices),.119 if large else .059))
            pieces+=1
    ob=direct('Lion Rock · west escarpment',vertices,
              [i for face in faces for i in face],[len(face) for face in faces],[stone])
    # Weld slivers separately within each convex cell. Never weld the two lips
    # of a fracture. Tiny edges otherwise cap the bevel on the whole mountain.
    import bmesh
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    ordered=bm.verts[:]
    for i,j,limit in ranges:
        bmesh.ops.remove_doubles(bm,verts=ordered[i:j],dist=limit)
    bm.normal_update()
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    # Small real bevels catch grazing sunlight. Preserve the large planar normals.
    mod=ob.modifiers.new('Granite spalls','BEVEL')
    mod.width=.042; mod.segments=2; mod.angle_limit=.27
    mod.use_clamp_overlap=True
    ctx.stats.update(lion_tor=len(ob.data.polygons),lion_blocks=pieces,lion_benches=len(ledges))


def build(ctx):
    if ctx.shot!='lion':return
    with np.load(ridge.HERE/'surface.npz') as src:
        grid={k:src[k] for k in src.files}
    stone=_granite(ctx)
    x,y=np.meshgrid(grid['x']-2075.,grid['y']-6680.)
    z=grid['z']-480.
    strength=np.clip((grid['rock']-.58)/.36,0,1)*np.clip((z+45)/22,0,1)
    strength*=np.clip((46.-np.hypot(x,y))/17.,0.,1.)
    # Weathered slots, receding treads below the face. Leave rooted turf intact.
    a=.91*x+.35*y-.18*z+.25*np.sin(.87*y+.21*z)
    b=z-.18*x+.23*y
    slots=np.exp(-(np.sin(.74*a+.33*np.sin(.26*y))/.187)**2)
    beds=np.arctan(3.15*np.sin(1.42*b+.3*np.cos(.42*x)))
    skin=dict(grid,z=grid['z']-strength*(.49+.44*slots+.27*beds))
    old._skin(ctx,skin,stone)
    _scarp(ctx,grid,stone)
    leaf=old._material(ctx,'Lion Rock · broadleaf and sedge',True)
    bark=old._material(ctx,'Lion Rock · twigs',False)
    old._bushes(ctx,grid,leaf,bark)
    old._grass(ctx,skin,leaf)
