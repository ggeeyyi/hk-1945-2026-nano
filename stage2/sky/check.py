"""Blender 4.5 construction and repeatability checks, deliberately no render."""
import sys,math
from pathlib import Path
sys.dont_write_bytecode=True
root=Path.cwd()
sys.path[:0]=[str(root/'tools'/'film'),str(root)]
import bpy
from mathutils import Vector
import geometry,look,timing
from stage2.sky import film

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=0.
current=geometry.Context(4861,begin=721,end=5040)
film.sky(current)
look.atmosphere=film.atmosphere
assert len(current.callbacks)==1
from stage2.water import film as water
materials=[water.material(current)]
for i in range(3):
    m=bpy.data.materials.new('probe')
    m.use_nodes=True
    g=look.G(m)
    p=g.t.nodes.get('Principled BSDF')
    film.atmosphere(current,g,p)
    materials.append(m)

def verify_tree(tree):
    assert all(ln.is_valid for ln in tree.links)
    assert all(not n.mute for n in tree.nodes)
    print(tree.name,len(tree.nodes),len(tree.links))

for m in materials:
    tree=m.node_tree
    verify_tree(tree)
    group=tree.nodes['Material Output'].inputs[0].links[0].from_node
    assert group.node_tree==current._air_group
    assert group.inputs[0].is_linked
verify_tree(current._air_group)
verify_tree(scene.world.node_tree)
assert scene.world.node_tree.nodes['Background'].inputs[0].is_linked
assert len(bpy.data.lights)==1
light=next(o for o in scene.objects if o.type=='LIGHT')

def read_frame(f):
    current.shot=timing.shot(f)[0]
    current.update(f)
    for cb in current.callbacks: cb(current)
    bpy.context.view_layer.update()
    d=film.values(f,current.az,current.alt)
    assert (light.matrix_world.to_3x3()@Vector((0,0,1))-Vector(d['sun'])).length<1.e-5
    assert abs(light.data.energy-d['strength'])<1.e-5
    state=tuple((o.name,tuple(o.location)) for o in scene.objects if o.type=='EMPTY')
    assert len(state)==2
    assert abs(current.visibility-bpy.data.objects['Air e-folding distance (m)'].location.x)<.003
    assert (Vector(current.haze)*8192.-bpy.data.objects['Airlight RGB × 8192'].location).length<.002
    print('f=%4d'%(f,), 'direction=%.2f/%.2f'%(current.az,current.alt),
          'power=%.3f'%light.data.energy,'visibility=%.0f'%current.visibility,
          'key',tuple(round(v,3) for v in light.data.color),'haze',tuple(round(v,3) for v in current.haze))
    return tuple(light.rotation_euler),light.data.energy,current.haze,state

a=read_frame(4861)
for f in [1,181,361,721,901,2859,4193,5040,5251,5701,6181,6601,6841,7051,7261,7711,8160]:
    read_frame(f)
assert a==read_frame(4861)
prev=None
max_change=0.
for f in range(1,8161):
    d=film.values(f,*timing.solar(f))
    assert abs(Vector(d['sun']).length-1.)<1.e-6
    assert d['strength']>=0 and d['visibility']>5000.
    if prev:
        max_change=max(max_change,abs(d['strength']-prev['strength']))
        assert abs(d['visibility']-prev['visibility'])<35.
    prev=d
assert max_change<.075
print('PASS. 8160 samples. Maximum adjacent direct energy change',max_change)
