"""Estimated 1945 streets. Map data © OpenStreetMap contributors, ODbL."""
from pathlib import Path


def ground(ctx,g,base,pos,h,years):
    from timing import frame_year
    if ctx.shot!='peak' or frame_year(ctx.begin)>=1985:
        return base

    import bpy
    from look import rgb

    def node(kind,*values):
        n=g.node(kind)
        for socket,value in zip(n.inputs,values):
            g.feed(value,socket)
        return n

    def smooth(x,lo,hi):
        n=node('MapRange',x,lo,hi)
        n.interpolation_type='SMOOTHSTEP'
        n.clamp=True
        return n.outputs[0]

    def fade(x,lo,hi):
        return g.fn('SUBTRACT',1,smooth(x,lo,hi))

    def mul(a,b):
        return g.fn('MULTIPLY',a,b)

    def add(a,b):
        return g.fn('ADD',a,b)

    # The mask spans 4096 cells of 1.25 m from the southwest corner.
    offset=node('VectorMath',pos,(2112,2080,0))
    offset.operation='ADD'
    uv=node('VectorMath',offset.outputs[0])
    uv.operation='SCALE'
    uv.inputs['Scale'].default_value=1/5120
    tex=node('TexImage',uv.outputs[0])
    tex.label='1945 · carriageways / contact / courtyards'
    tex.image=bpy.data.images.load(str(Path(__file__).resolve().with_name('blocks.png')),check_existing=True)
    tex.image.colorspace_settings.name='Non-Color'
    tex.extension='CLIP'
    tex.interpolation='Linear'
    lane,contact,urban=node('SeparateXYZ',tex.outputs[0]).outputs
    _,north,up=node('SeparateXYZ',g.node('NewGeometry').outputs['Normal']).outputs

    patch=g.noise(pos,.026,4,.59)
    grain=g.noise(pos,.33,2,.64)
    detail=add(mul(.7,patch),mul(.3,grain))
    soil=g.ramp(detail,[(.23,'44372f'),(.41,'614937'),(.56,'786045'),(.75,'998263')])
    scrub=g.ramp(detail,[(.23,'1f3321'),(.42,'34452b'),(.53,'495d31'),(.7,'768341')])
    cover=g.noise(pos,.012,3,.56)
    vein=g.noise(pos,.084,3,.53)
    stone=add(mul(.66,vein),mul(.34,grain))
    rock=g.ramp(stone,[(.31,'302d28'),(.46,'51483d'),(.55,'675b4c'),(.68,'8b7962')])
    slope=smooth(add(up,mul(g.fn('SUBTRACT',vein,.5),.28)),.7,.88)
    shelter=add(cover,mul(north,.14))
    earth=g.mix(soil,scrub,smooth(shelter,.29,.51))
    natural=g.mix(rock,earth,slope)

    paving=g.ramp(detail,[(.28,'494741'),(.5,'625d57'),(.78,'796f5e')])
    asphalt=g.ramp(detail,[(.3,'22252a'),(.5,'303337'),(.71,'454647')])
    yards=g.mix(natural,paving,mul(smooth(up,.79,.958),smooth(urban,.14,.82)))
    trail=mul(smooth(up,.61,.82),smooth(lane,.18,.79))
    gutter=mul(smooth(lane,.42,.65),fade(lane,.7,.98))
    asphalt=g.mix(asphalt,rgb('1a1c20'),mul(.58,gutter))
    surface=g.mix(yards,asphalt,trail)
    shade=mul(fade(years,10,29),smooth(contact,.05,.97))
    roads=g.mix(surface,rgb('26201b'),mul(.34,shade),'MULTIPLY')

    relief=mul(smooth(h,1.65,3.35),fade(h,135,255))
    ctx.stats['street_mask']='1945 inferred'
    return g.mix(base,roads,mul(relief,fade(years,10,40)))
