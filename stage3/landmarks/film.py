"""F-16. Retain the stage-two component schedule, ease only paint pigments."""
import math
from geometry import link
from timing import peakframe
from stage2.landmarks.film import ROWS, collect, dates, fraction, make_mesh

REPAINT = {'central_mandarin': 2006, 'kowloon_art': 2019}
DURATION = 60


def pigment(material):
    # The five paints are opaque, non-glass finishes. The shared look mixes
    # two linear tints with a 3D noise texture before patina and lighting.
    node, = (n for n in material.node_tree.nodes if n.type == 'MIX_RGB'
             and n.inputs[0].is_linked and n.inputs[0].links[0].from_node.type == 'TEX_NOISE'
             and not n.inputs[1].is_linked and not n.inputs[2].is_linked)
    return node


def finish(ctx, key, year, old, new):
    assert REPAINT[key] == year
    first = peakframe(year)
    last = first + DURATION
    # Keep animated endpoints within one frame of either shutter edge.
    if ctx.end + 1 < first:
        return old
    if ctx.begin - 1 > last:
        return new
    mat = old.copy()
    mat.name = f'Repaint {year} / {old.name}'
    tree = mat.node_tree
    source = pigment(mat)
    target = pigment(new)
    weight = tree.nodes.new('ShaderNodeValue')
    weight.name = 'Repaint progress'
    weight.label = f'{year} · frames {first}–{last}'
    weight.location = (source.location.x - 490, source.location.y - 200)
    value = weight.outputs[0]
    for i in (1,2):
        mix = tree.nodes.new('ShaderNodeMixRGB')
        mix.name = f'Pigment {i}'
        mix.location = (source.location.x - 240, source.location.y - 180*i)
        mix.inputs[1].default_value = source.inputs[i].default_value[:]
        mix.inputs[2].default_value = target.inputs[i].default_value[:]
        tree.links.new(value,mix.inputs[0])
        tree.links.new(mix.outputs[0],source.inputs[i])
    for frame,v in ((first,0.),(last,1.)):
        value.default_value = v
        value.keyframe_insert(data_path='default_value',frame=frame)
    # Equal horizontal thirds give exactly 3t²−2t³ on the full frame axis.
    # A single global curve works for isolated frames and subframe evaluation.
    curve, = tree.animation_data.action.fcurves
    curve.extrapolation = 'CONSTANT'
    for point in curve.keyframe_points:
        point.interpolation = 'BEZIER'
        point.handle_left_type = point.handle_right_type = 'FREE'
        x,y = point.co
        point.handle_left = (x-DURATION/3,y)
        point.handle_right = (x+DURATION/3,y)
    curve.update()
    value.default_value = curve.evaluate(ctx.frame)
    return mat


def build(ctx):
    if ctx.shot not in ('peak','lion','tst'):
        return []
    objects, moving = [], []
    faces = bevels = 0
    for key,start,end,base,groups in collect(ctx):
        row = ROWS[key]
        tag = '' if (start,end)==dates(row) else f'_{start:g}_{end:g}'
        coatings = []
        me = make_mesh(ctx,key,groups,base,start,end,coatings)
        for mesh,slot,year,old,new in coatings:
            mesh.materials[slot] = finish(ctx,key,year,old,new)
        ob = link(key+tag,me)
        ob['registry_id'] = key
        objects.append(ob)
        faces += len(me.polygons)
        if row['grade']=='A':
            mod = ob.modifiers.new('Edge highlights','BEVEL')
            mod.width = .045
            mod.segments = 1
            mod.limit_method = 'ANGLE'
            mod.angle_limit = math.radians(38)
            mod.use_clamp_overlap = True
            bevels += 1
        ob.location.z = base
        if fraction(ctx.begin-1,start,end)<1 or fraction(ctx.end+1,start,end)<1:
            ctx.key_object(ob,lambda f: ((0,0,base),(0,0,0),(1,1,fraction(f,start,end))))
            moving.append((ob,start,end))

    @ctx.on_frame
    def update(c):
        for ob,start,end in moving:
            hide = fraction(c.frame,start,end)<=0.
            if ob.hide_render!=hide:
                ob.hide_render = hide
    update(ctx)
    ctx.stats['Landmarks'] = faces
    print('BUILT Landmarks',len(objects),'objects',faces,'faces',bevels,'bevels',flush=True)
    return objects
