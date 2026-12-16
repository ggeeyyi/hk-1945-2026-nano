from math import radians
from geometry import link
from look import G
from timing import peakframe
from stage2.landmarks.film import ROWS,collect,dates,fraction,make_mesh


def finish(ctx,year,old,new):
    start=peakframe(year)
    if ctx.end+1<start: return old
    if ctx.begin-1>start+60: return new
    mat=old.copy()
    mat.name=f'Repaint {year} / {old.name}'
    g=G(mat)
    weight=g.node('Value').outputs[0]

    def tints(m):
        return next(n.inputs[1:] for n in m.node_tree.nodes if n.type=='MIX_RGB')

    for a,b in zip(tints(mat),tints(new)):
        g.feed(g.mix(a.default_value,b.default_value,weight),a)

    # Default Bezier handles span thirds.
    for i in range(2):
        weight.default_value=i
        weight.keyframe_insert('default_value',frame=start+60*i)
    weight.default_value=g.t.animation_data.action.fcurves[0].evaluate(ctx.frame)
    return mat


def build(ctx):
    if ctx.shot not in ('peak','lion','tst'): return []
    objects=[]
    faces=0
    for key,a,b,z,parts in collect(ctx):
        row=ROWS[key]
        paints=[]
        mesh=make_mesh(ctx,key,parts,z,a,b,paints)
        for _,slot,*paint in paints:
            mesh.materials[slot]=finish(ctx,*paint)
        ob=link(key if (a,b)==dates(row) else f'{key}_{a:g}_{b:g}',mesh)
        ob['registry_id']=key
        objects.append(ob)
        faces+=len(mesh.polygons)
        if row['grade']=='A':
            bevel=ob.modifiers.new('Edge highlights','BEVEL')
            bevel.width=.045
            bevel.angle_limit=radians(38)
        ob.location.z=z
        if fraction(ctx.begin-1,a,b)<1 or fraction(ctx.end+1,a,b)<1:
            ctx.key_object(ob,lambda f: ((0,0,z),(0,0,0),(1,1,fraction(f,a,b))))

            @ctx.on_frame
            def update(c,ob=ob,a=a,b=b):
                hide=not fraction(c.frame,a,b)
                if ob.hide_render!=hide: ob.hide_render=hide
            update(ctx)
    ctx.stats['Landmarks']=faces
    return objects
