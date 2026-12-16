"""F-12. Peak daylight facades. Modelled detail and weathering outside this
shot still use stage2. Ordinary building uses and finishes are estimates from
age, height and existing colour, not a survey of individual flats.
"""
if __name__ == '__main__':
    import sys
    from pathlib import Path
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(Path.cwd() / 'tools/film'), str(Path.cwd())]

from stage2.cladding import film as base
from stage2.cladding.film import _Net, _group, _src, _put, _color, F, V, C


def _day(city):
    n = _Net('Peak • ' + ('streets' if city else 'landmarks'),
             [('Colour',C), ('Roughness',F), ('Position',V), ('Age',F), ('Bevel',V),
              ('Ripple',V), ('Pitch',F), ('Office',F)],
             [('Base Color',C), ('Roughness',F), ('Metallic',F), ('Coat Weight',F),
              ('Coat Roughness',F), ('Normal',V)])
    col, rough, pos, age, bevel, ripple, pitch, office = list(n.i.outputs)[:8]
    f, mul, add, sub, mad = n.fn, n.mul, n.add, n.sub, n.mad
    def lerp(a,b,t):
        return mad(t,sub(b,a),a)
    def scaled(c,k):
        return n.vmath('SCALE',c,k)
    height, start = n.attr('wallheight'), n.attr('start')
    x,y,z = n.split(pos)
    nx,ny,nz = n.split(n.node('NewGeometry').outputs['True Normal'])
    above = sub(z,n.attr('wallbase'))
    detail = n.ramp(n.node('CameraData').outputs['View Distance'],4000.,1100.)
    if city:
        block = f('ROUND',n.attr('parcel'))
        along = n.attr('wallcoord')
        roof = n.attr('roofpart')
        allowed = mul(f('LESS_THAN',roof,.5),n.ramp(f('ABSOLUTE',nz),.82,.33))
    else:
        block = mad(f('ROUND',height),137.,f('ROUND',start))
        along = sub(mul(nx,y),mul(ny,x))
        allowed = mul(f('GREATER_THAN',height,42.),f('GREATER_THAN',start,1890.))
    wall = mul(allowed,n.ramp(f('ABSOLUTE',nz),.3,.075),n.ramp(above,.16,.48))
    style,paint,depth = n.seed(block,f('ROUND',height),f('ROUND',start))
    finish,ratio,facing = n.seed(block,211.,f('ROUND',height))
    # Some blue palette slots are multi-wing residential blocks. Treat a
    # subset as tile-clad with inset glazing rather than continuous glass.
    tinted = office
    if city:
        office = mul(tinted,n.ramp(ratio,.32,.88))
    plain = sub(1.,office)
    # Fit complete storeys to the measured envelope and retain a taller
    # industrial floor with grouped clerestories on some post-war blocks.
    if city:
        old = mul(plain,f('LESS_THAN',start,1958.))
        works = mul(sub(plain,old),f('LESS_THAN',height,65.),
                    f('LESS_THAN',start,1993.),f('GREATER_THAN',style,.64))
        pitch = sub(pitch,mul(sub(tinted,office),.72))
        pitch = add(add(pitch,mul(old,.46)),mad(works,.93,mad(depth,.28,-.14)))
        count = f('MAXIMUM',1.,f('ROUND',f('DIVIDE',height,pitch)))
        pitch = lerp(pitch,f('DIVIDE',height,count),n.ramp(height,4.,7.))
        bay = lerp(mad(depth,1.12,2.08),1.62,works)
        bay = lerp(bay,mad(style,.58,1.24),office)
        plaster = n.palette(paint,[(0.,'90796b'),(.19,'cac3a6'),(.4,'8da6a0'),
                                   (.59,'ceab90'),(.8,'adb4bd'),(1.,'e3daaf')])
        col = scaled(n.mix(col,plaster,mul(.44,plain)),mad(depth,.39,.71))
        tile = n.palette(facing,[(0.,'85644f'),(.27,'b38d75'),(.53,'9f998a'),
                                  (.75,'667369'),(1.,'425360')])
        col = n.mix(col,tile,mul(tinted,mad(office,-.45,.84)))
        # Waterproof membrane seams, patches and pooling. Separate aged
        # brown/charcoal roof stock on the early shophouses and gables.
        decks = n.palette(style,[(0.,'444544'),(.28,'605c56'),(.46,'818683'),
                                 (.67,'6e635a'),(.8,'999382'),(1.,'545d60')])
        clay = n.palette(finish,[(0.,'453d39'),(.3,'724837'),(.57,'94654e'),
                                 (.8,'524f4e'),(1.,'71695c')])
        deck = n.mix(decks,clay,old)
        # F-19. A continuous field across the whole roof, with soft courses
        # aligned to this building's eaves. No world-space diamond grid,
        # per-tile white noise or face-indexed material changes.
        course=n.attr('deck_course')
        freq=lerp(mad(facing,.136,.31),mad(facing,.15,.78),old)
        across=mad(course,freq,finish)
        distance=f('ABSOLUTE',sub(f('FRACT',add(across,.5)),.5))
        joints=n.ramp(distance,.082,.006)
        pond = n.ramp(n.noise(pos,.211,3.)[0],.46,.73)
        wet = mul(pond,mad(age,.52,.33))
        loss = add(mul(joints,.13,detail),mul(wet,.31))
        deck = scaled(deck,mad(loss,-.94,.918))
        deck = scaled(deck,mad(f('GREATER_THAN',roof,1.5),-.21,1.))
        col = n.mix(deck,col,allowed)
        rough = lerp(mad(wet,-.42,.86),lerp(.72,rough,office),allowed)
    else:
        bay = lerp(2.25,1.5,office)
        old = works = 0.
    ribbon = add(office,works)
    home = sub(1.,ribbon)
    u,v = f('DIVIDE',along,bay),f('DIVIDE',above,pitch)
    i,j = f('FLOOR',u),f('FLOOR',v)
    a,b = sub(f('FRACT',u),.5),sub(f('FRACT',v),.54)
    dx,dy = f('ABSOLUTE',a),f('ABSOLUTE',b)
    # Stable random values per riser, whole tenant, individual pane and floor.
    riser,span,unused = n.seed(i,block,51.)
    tenant,tint,drop = n.seed(f('FLOOR',mul(u,.36)),j,block)
    pane,slope,lean = n.seed(i,j,add(block,121.))
    course = n.seed(block,j,101.)[0]
    wide = mad(span,.116,mad(style,.08,.247))
    width = lerp(wide,mad(facing,.068,.418),ribbon)
    half = lerp(mad(old,.079,mad(depth,.078,.222)),mad(office,mad(finish,.112,.061),.265),ribbon)
    # Vertical stairs and service shafts interrupt residential windows.
    shaft = mul(home,f('LESS_THAN',riser,.167))
    width = mad(shaft,-.184,width)
    tx = n.ramp(sub(width,dx),-.026,.034)
    ty = n.ramp(sub(half,dy),-.022,.028)
    aperture = mul(tx,ty)
    mean = mul(width,half,3.78)
    glass = mul(wall,lerp(mean,aperture,detail))

    # Riser tiles, deep lintels, weather on the walls below the sills, and
    # dark horizontal spandrels on continuous curtain walls.
    tile = n.palette(depth,[(0.,'586765'),(.32,'925d46'),(.61,'476975'),(1.,'ae9265')])
    strip = mul(wall,home,f('LESS_THAN',riser,.303))
    col = n.mix(col,tile,mul(strip,.58))
    shadow = mul(n.ramp(b,.21,.428),n.ramp(b,.47,.425))
    run = mul(tx,n.ramp(b,-.12,-.34),age,mad(riser,.29,.06))
    course_dark = mul(wall,detail,add(mul(shadow,mad(ribbon,-.17,.53)),run))
    col = scaled(col,sub(1.,course_dark))
    # Each block has its own substrate. Individual dark interiors, blinds
    # and warm/cool curtains sit behind the glossy coat and never emit light.
    stock = n.palette(style,[(0.,'355864'),(.24,'7b979b'),(.58,'42617b'),
                             (.82,'425350'),(1.,'886b57')])
    stock = n.mix(stock,col,.34 if city else .62)
    if city:
        bronze = n.palette(facing,[(0.,'846e5d'),(.38,'716552'),(.6,'3c4945'),(1.,'476474')])
        stock = n.mix(stock,bronze,mul(tinted,.65))
    cloth = n.palette(tint,[(0.,'9d775b'),(.38,'e3c795'),(.61,'c5cec9'),(1.,'7292a1')])
    blinds = mul(f('LESS_THAN',tenant,mad(office,-.135,.27)),
                 n.ramp(add(b,mad(drop,.68,-.28)),-.04,.02))
    interior = n.mix(stock,cloth,mul(blinds,mad(pane,.31,.45)))
    lit = mad(tenant,.32,mad(pane,.16,mad(course,.23,.29)))
    dark = f('LESS_THAN',tenant,.19)
    gain = mad(dark,-.19,lit)
    interior = scaled(interior,lerp(.68,gain,detail))
    # A shaded reveal on the top of the window and a narrow lower return.
    edge = sub(half,dy)
    reveal = mul(n.ramp(edge,.079,.014),n.ramp(b,-.04,.03),detail)
    interior = scaled(interior,mad(reveal,-.46,1.))
    sill = mul(wall,detail,tx,n.ramp(f('ABSOLUTE',add(b,add(half,.04))),.038,.01))
    col = n.mix(col,_color('bcb7a5'),mul(sill,mad(tinted,-.43,.54)))
    col = n.mix(col,interior,glass)

    # Per-lite installation error and a small continuous bow. Actual Cycles
    # glossy rays see the surrounding scene and the world, with no baked sky.
    tilt = add(mad(slope,.026,-.013),mul(a,.018))
    lift = add(mad(lean,.024,-.012),mul(b,.024))
    relief = n.xyz(mul(ny,tilt,-1.),mul(nx,tilt),lift)
    offset = n.vmath('ADD',ripple,scaled(relief,mul(glass,detail)))
    normal = n.vmath('NORMALIZE',n.vmath('ADD',bevel,offset))
    dust = mad(finish,.096,mad(age,.048,mad(pane,.024,.034)))
    metal = mul(glass,mad(tinted,.41,.25),mad(blinds,-.64,1.))
    coat = mul(glass,mad(tinted,.17,.83))
    return n.finish(col,lerp(rough,add(dust,.025),glass),metal,coat,dust,normal)


def decorate(ctx,m,key,g,p,pos):
    token = key.lower() if isinstance(key,str) else ''
    city = token.startswith('city:')
    s = (token[5:] if city else token).lstrip('#')
    if ctx.shot != 'peak' or not (city or s in base._PANES):
        return base.decorate(ctx,m,key,g,p,pos)
    t = m.node_tree
    groups = base._shared(ctx)
    name = 'peak_streets' if city else 'peak_landmarks'
    if name not in groups:
        groups[name] = _day(city)
    office = s in base._CITY_GLASS if city else s not in base._RESIDENTIAL
    pitch = (3.84 if office else 3.04) if city else base._PANES[s]
    clock = _group(t,groups['clock'],{})
    weather = _group(t,groups['patina'],{
        'Colour':_src(p.inputs['Base Color']), 'Roughness':.245 if office else .75,
        'Position':pos, 'Year':clock.outputs['Year'], 'Smooth':float(office)})
    bevel = g.node('Bevel')
    bevel.samples = 2
    bevel.inputs['Radius'].default_value = .103 if city else .041
    values = {k:weather.outputs[k] for k in ('Colour','Age','Roughness','Ripple')}
    values.update(Position=pos,Bevel=bevel.outputs[0],Pitch=pitch,Office=float(office))
    facade = _group(t,groups[name],values)
    clock.location,weather.location,bevel.location,facade.location = (
        (-1200,310),(-920,220),(-815,-276),(-490,265))
    for out in facade.outputs:
        _put(t,p.inputs[out.name],out)
    _put(t,p.inputs['Coat Normal'],facade.outputs['Normal'])
    _put(t,p.inputs['Coat IOR'],1.78)


if __name__ == '__main__':
    import bpy
    import look
    from types import SimpleNamespace
    callbacks = []
    ctx = SimpleNamespace(shot='peak',year=1985.,alt=64.,on_frame=callbacks.append)
    for key in ('city:c7aa86','city:567487','glass','#555757','metal'):
        m = bpy.data.materials.new(key)
        m.use_nodes = True
        g = look.G(m)
        p = g.t.nodes.get('Principled BSDF')
        p.inputs['Base Color'].default_value = look.rgb(key.removeprefix('city:'))
        decorate(ctx,m,key,g,p,g.node('NewGeometry').outputs['Position'])
        assert all(link.is_valid for link in g.t.links)
        assert p.inputs['Coat Normal'].is_linked == (key != 'metal')
    for label,tree in ctx._hk_finish_groups.items():
        assert all(link.is_valid for link in tree.links)
        print(label,len(tree.nodes))
