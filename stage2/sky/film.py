from math import radians,sin,cos
from functools import partial
import bpy
from mathutils import Vector
from geometry import link


def values(frame,az,alt):
    def s(a,b,x=alt):
        t=max(0.,min(1.,(x-a)/(b-a)))
        return t*t*(3-2*t)

    def blend(a,b,t):
        return tuple(i+(j-i)*t for i,j in zip(a,b))

    t=(frame-1)/60
    e,a=radians(alt),radians(az)
    west=s(150,220,az)
    day,blue=s(-8.5,8),s(-15,-3)
    rose=s(-7,-.5)*(1-s(1,11))
    low=1-s(2,27)
    gold=west*(1-s(15,36))*s(-1.8,6)
    am=(1-west)*(1-s(13,35))
    disk=s(-.45,.65)
    key=blend((1,.955,.87),(1,.47,.18),low)
    key=blend(key,(1,.53,.209),gold*.91)
    key=blend(key,(1,.285,.103),1-s(-1,4))
    glow=.11*blue+day*(.27+.32*low)+.84*rose

    # Linear RGB in thousandths, one triplet per lighting condition.
    def palette(*rgb):
        it=iter(x/1000 for x in rgb)
        night,dusk,noon,dawn,sunset,belt=zip(it,it,it)
        light=blend(blend(noon,dawn,am),sunset,gold)
        return blend(blend(blend(night,dusk,blue),light,day),belt,rose)

    return dict(
        sun=(cos(e)*sin(a),cos(e)*cos(a),sin(e)),
        strength=disk*(1.85+2.55*s(-1,10)+2*gold+.48*am),
        colour=key,disc=tuple(85*x*disk for x in key),
        horizon=palette(48,65,112, 255,232,289, 970,1110,1280, 1330,960,667, 1130,852,679, 1190,514,257),
        sky=palette(9,23,63, 71,143,289, 215,473,798, 430,561,747, 346,495,702, 294,366,538),
        zenith=palette(2,5,18, 14,40,121, 55,170,421, 85,181,378, 68,151,325, 47,118,279),
        haze=palette(21,37,75, 120,138,193, 485,641,820, 819,693,614, 704,583,519, 556,344,299),
        cloud=palette(19,30,53, 131,124,185, 634,717,844, 716,606,557, 623,534,524, 450,258,272),
        edge=palette(42,56,90, 306,223,237, 1880,1860,1780, 1940,1430,999, 1880,1190,635, 1970,735,279),
        fill=palette(57,78,125, 175,209,285, 122,138,155, 134,149,171, 111,128,153, 122,152,203),
        visibility=10900+9400*day-3100*am-1500*gold-2400*rose,
        halo=tuple(x*glow for x in blend((1.15,1.08,.9),(1.82,.756,.262),max(low,rose))),
        drift=(.0048*t,-.0023*t,.00027*t))


def sky(ctx):
    world=bpy.context.scene.world=bpy.data.worlds.new('Hong Kong · daylight and dusk')
    world.use_nodes=True
    world.cycles.sampling_method='MANUAL'
    world.cycles.sample_map_resolution=256

    g=Graph(world.node_tree)
    add,mul,sub,div,high,power,exp=g.ops()
    vec,mix,ramp=g.vec,g.mix,g.map
    ray=g.node('TexCoord').outputs['Generated']
    z=vec('DOT_PRODUCT',ray,(0,0,1))
    h=high(z,0)
    sun=high(vec('DOT_PRODUCT',ray,'sun'),0)
    clear=mix('horizon','sky',sub(1,exp(mul(h,-7))))
    clear=mix(clear,'zenith',ramp(h,.12,.94))

    # Two cloud layers share a projected direction and drift.
    weather=vec('ADD',vec('SCALE',ray,div(1,add(h,.154))),'drift')
    def cloud(size,*args):
        return g.noise(vec('MULTIPLY',weather,size),*args)
    field=cloud((.85,1.21,.79),1.38,5,.56)
    cirrus=cloud((.73,2.94,1.12),1.8,4,.53)
    cover=high(ramp(field,.512,.648),mul(ramp(cirrus,.488,.635),.28))
    cover=mul(cover,ramp(h,.009,.099))
    rim=sub(1,ramp(field,.547,.692))
    shade=add(mul(rim,.47),mul(sun,.34))
    col=mix(clear,mix('cloud','edge',shade),cover)
    col=mix(col,'halo',add(power(sun,8),mul(power(sun,155),1.9)),'ADD')
    light=g.node('LightPath').outputs
    circle=ramp(sun,cos(radians(.30)),cos(radians(.235)))
    col=mix('haze',col,ramp(h,0,.055))
    disc=mul(mul(circle,light['Is Camera Ray']),sub(1,mul(.77,cover)))
    col=mix(col,'disc',disc,'ADD')
    col=mix(col,'fill',light['Is Diffuse Ray'],'ADD')
    col=vec('SCALE',col,add(.18,mul(.82,ramp(z,-.29,-.028))))
    bg=g.t.nodes['Background'].inputs
    g.feed(col,bg['Color'])
    bg['Strength'].default_value=1

    tint,length=_air(ctx)
    name='Hong Kong · sun'
    lamp=bpy.data.lights.new(name,'SUN')
    lamp.angle=radians(.56)
    ob=link(name,lamp)

    @ctx.on_frame
    def update(c):
        data=values(c.frame,c.az,c.alt)
        c.visibility=data['visibility']
        c.haze=data['haze']
        tint.location=tuple(v*8192 for v in c.haze)
        length.location=(c.visibility,0,0)
        for name,dst in g.bind.items():
            dst.default_value=data[name]+((1,) if dst.type=='RGBA' else ())
        lamp.energy=data['strength']
        lamp.color=data['colour']
        ob.rotation_euler=(-Vector(data['sun'])).to_track_quat('-Z','Y').to_euler()
    update(ctx)


def atmosphere(ctx,g,p):
    air=g.node('Group')
    air.node_tree=ctx._air_group
    air.label='Maritime air'
    g.feed(p.outputs[0],air.inputs[0])
    out=g.t.nodes.get('Material Output') or next(n for n in g.t.nodes if n.type=='OUTPUT_MATERIAL')
    g.feed(air.outputs[0],out.inputs['Surface'])
    return air


# look imports sky and atmosphere, so both must be defined first.
from look import G


class Graph(G):
    def __init__(self,tree):
        self.t=tree
        self.bind={}

    def feed(self,x,dst):
        if isinstance(x,str):
            dst.node.label=x
            self.bind[x]=dst
        else:
            super().feed(x,dst)

    def ops(self):
        return (partial(self.fn,k) for k in 'ADD MULTIPLY SUBTRACT DIVIDE MAXIMUM POWER EXPONENT'.split())

    def vec(self,op,x,y):
        n=self.node('VectorMath')
        n.operation=op
        self.feed(x,n.inputs[0])
        self.feed(y,n.inputs['Scale' if op=='SCALE' else 1])
        return n.outputs['Value' if op=='DOT_PRODUCT' else 'Vector']

    def map(self,x,a,b):
        n=self.node('MapRange')
        n.interpolation_type='SMOOTHSTEP'
        for v,i in zip((x,a,b),n.inputs):
            self.feed(v,i)
        return n.outputs[0]


def _air(ctx):
    tree=ctx._air_group=bpy.data.node_groups.new('Hong Kong · maritime air','ShaderNodeTree')
    for io in ('INPUT','OUTPUT'):
        tree.interface.new_socket(name='Surface',in_out=io,socket_type='NodeSocketShader')
    entry=tree.nodes.new('NodeGroupInput')
    end=tree.nodes.new('NodeGroupOutput')
    g=Graph(tree)
    add,mul,sub,div,high,_,exp=g.ops()
    point=g.node('NewGeometry').outputs['Position']

    # World minus object coordinates recovers the empty's translation.
    def uniform(name):
        ob=link(name,None)
        coords=g.node('TexCoord')
        coords.object=ob
        return ob,g.vec('SUBTRACT',point,coords.outputs['Object'])
    tint,c=uniform('Airlight RGB × 8192')
    length,d=uniform('Air e-folding distance (m)')
    c=g.vec('SCALE',c,1/8192)
    d=high(g.vec('DOT_PRODUCT',d,(1,0,0)),500)
    path=g.node('LightPath').outputs
    r=path['Ray Length']
    depth=mul(div(r,d),add(.64,mul(.36,g.map(r,200,3100))))
    trans=exp(mul(-1,depth))
    visible=high(path['Is Camera Ray'],path['Is Glossy Ray'])
    amount=mul(visible,sub(1,trans))
    emiss=g.node('Emission')
    g.feed(c,emiss.inputs[0])
    mix=g.node('MixShader')
    for v,i in zip((amount,entry.outputs[0],emiss.outputs[0]),mix.inputs):
        g.feed(v,i)
    g.feed(mix.outputs[0],end.inputs[0])
    return tint,length
