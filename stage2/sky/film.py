"""The same analytic daylight and maritime haze for every shot, Blender 4.5.

sky(ctx) initializes the light rig once. atmosphere(ctx,g,p) terminates each
surface shader with a single shared, time-invariant node group. All animation
is a function of the frame and the solar direction supplied by timing.py.
"""
import math
import bpy
from mathutils import Vector


def smooth(a,b,x):
    t=max(0.,min(1.,(x-a)/(b-a)))
    return t*t*(3.-2.*t)


def blend(a,b,x):
    return tuple(i+(j-i)*x for i,j in zip(a,b))


def values(frame,az,alt):
    t=(frame-1)/60.
    e,a=math.radians(alt),math.radians(az)
    sun=(math.cos(e)*math.sin(a),math.cos(e)*math.cos(a),math.sin(e))
    west=smooth(150,220,az)
    # Light adapts continuously to height. Raise the late-day contrast and
    # warm the low western key, while retaining a cool skylight in shadows.
    day=smooth(-8.5,8.,alt)
    blue=smooth(-15,-3.,alt)
    rose=smooth(-7,-.5,alt)*(1.-smooth(1.,11.,alt))
    low=1.-smooth(2.,27.,alt)
    gold=west*(1.-smooth(15.,36.,alt))*smooth(-1.8,6.,alt)
    am=(1.-west)*(1.-smooth(13.,35.,alt))
    disk=smooth(-.45,.65,alt)
    strength=disk*(1.85+2.55*smooth(-1.,10.,alt)+2.0*gold+.48*am)
    key=blend((1.,.955,.87),(1.,.47,.18),low)
    key=blend(key,(1.,.53,.209),gold*.91)
    key=blend(key,(1.,.285,.103),1.-smooth(-1.,4.,alt))
    # Radiances in scene-linear RGB. The horizon is brighter and warmer than
    # the airlight on terrain, leaving a small separation at the distant ridge.
    def palette(night,twilight,noon,morning,evening,belt):
        dusk=blend(night,twilight,blue)
        daylight=blend(blend(noon,morning,am),evening,gold)
        return blend(blend(dusk,daylight,day),belt,rose)
    horizon=palette((.048,.065,.112),(.255,.232,.289),(.97,1.11,1.28),
                    (1.33,.96,.667),(1.13,.852,.679),(1.19,.514,.257))
    sky=palette((.009,.023,.063),(.071,.143,.289),(.215,.473,.798),
                (.430,.561,.747),(.346,.495,.702),(.294,.366,.538))
    zenith=palette((.002,.005,.018),(.014,.040,.121),(.055,.170,.421),
                   (.085,.181,.378),(.068,.151,.325),(.047,.118,.279))
    haze=palette((.021,.037,.075),(.12,.138,.193),(.485,.641,.82),
                 (.819,.693,.614),(.704,.583,.519),(.556,.344,.299))
    cloud=palette((.019,.030,.053),(.131,.124,.185),(.634,.717,.844),
                  (.716,.606,.557),(.623,.534,.524),(.450,.258,.272))
    edge=palette((.042,.056,.090),(.306,.223,.237),(1.88,1.86,1.78),
                 (1.94,1.43,.999),(1.88,1.19,.635),(1.97,.735,.279))
    # A broad diffuse share of light avoids crushing rock and buildings
    # shaded by the Peak. The blue-hour illumination decays into city glow.
    fill=palette((.057,.078,.125),(.175,.209,.285),(.122,.138,.155),
                 (.134,.149,.171),(.111,.128,.153),(.122,.152,.203))
    # E-folding distance in m. Dawn mist eases gradually, with no 1950 cut.
    visibility=10900.+9400.*day-3100.*am-1500.*gold-2400.*rose
    glow=(.11*blue+day*(.27+.32*low)+.84*rose)
    halo=tuple(x*glow for x in blend((1.15,1.08,.9),(1.82,.756,.262),max(low,rose)))
    return dict(sun=sun,strength=strength,colour=key,disc=tuple(85*x*disk for x in key),
                horizon=horizon,sky=sky,zenith=zenith,haze=haze,visibility=visibility,
                cloud=cloud,edge=edge,fill=fill,halo=halo,drift=(.0048*t,-.0023*t,.00027*t))


def link(name,data=None):
    ob=bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(ob)
    return ob


class Graph:
    def __init__(self,t):
        self.t=t
        self.bind={}

    def new(self,kind):
        return self.t.nodes.new('ShaderNode'+kind)

    def feed(self,x,dst):
        if isinstance(x,bpy.types.NodeSocket):
            self.t.links.new(x,dst)
        else:
            dst.default_value=x

    def math(self,op,x,y=0.):
        n=self.new('Math')
        n.operation=op
        self.feed(x,n.inputs[0])
        self.feed(y,n.inputs[1])
        return n.outputs[0]

    def vec(self,op,x,y):
        n=self.new('VectorMath')
        n.operation=op
        self.feed(x,n.inputs[0])
        dst=n.inputs['Scale'] if op=='SCALE' else n.inputs[1]
        if isinstance(y,str):
            n.label=y
            self.bind[y]=dst
        else:
            self.feed(y,dst)
        return n.outputs['Value' if op=='DOT_PRODUCT' else 'Vector']

    def mix(self,x,y,z,mode='MIX'):
        n=self.new('MixRGB')
        n.blend_type=mode
        self.feed(z,n.inputs[0])
        for i,v in enumerate([x,y],1):
            if isinstance(v,str):
                self.bind[v]=n.inputs[i]
                n.label=v
            else:
                self.feed(v,n.inputs[i])
        return n.outputs[0]

    def map(self,x,a,b):
        n=self.new('MapRange')
        n.interpolation_type='SMOOTHSTEP'
        self.feed(x,n.inputs[0])
        n.inputs[1].default_value=a
        n.inputs[2].default_value=b
        return n.outputs[0]

    def noise(self,x,scale,detail,roughness=.56):
        n=self.new('TexNoise')
        self.feed(x,n.inputs[0])
        n.inputs['Scale'].default_value=scale
        n.inputs['Detail'].default_value=detail
        n.inputs['Roughness'].default_value=roughness
        return n.outputs['Fac']


def _world(scene):
    world=scene.world=bpy.data.worlds.new('Hong Kong · daylight and dusk')
    world.use_nodes=True
    # All narrow, bright illumination comes from the physical Sun lamp.
    world.cycles.sampling_method='MANUAL'
    world.cycles.sample_map_resolution=256
    g=Graph(world.node_tree)
    ray=g.new('TexCoord').outputs['Generated']
    z=g.vec('DOT_PRODUCT',ray,(0.,0.,1.))
    h=g.math('MAXIMUM',z,0.)
    facing=g.vec('DOT_PRODUCT',ray,'sun')
    sun=g.math('MAXIMUM',facing,0.)
    # Fast transition away from the narrow layer of horizon haze, then a
    # second falloff toward a deeper blue overhead. No camera-specific grade.
    falloff=g.math('SUBTRACT',1.,g.math('EXPONENT',g.math('MULTIPLY',h,-7.0)))
    clear=g.mix('horizon','sky',falloff)
    clear=g.mix(clear,'zenith',g.map(h,.12,.94))
    # Two heights of drifting cloud. A finite horizon denominator compresses
    # distant scales without aliasing into a white line at grazing incidence.
    inv=g.math('DIVIDE',1.,g.math('ADD',h,.154))
    plane=g.vec('SCALE',ray,inv)
    weather=g.vec('ADD',plane,'drift')
    deck=g.vec('MULTIPLY',weather,(.85,1.21,.79))
    field=g.noise(deck,1.38,5.0,.56)
    cirrus=g.noise(g.vec('MULTIPLY',weather,(.73,2.94,1.12)),1.8,4.,.53)
    lo=g.map(field,.512,.648)
    hi=g.math('MULTIPLY',g.map(cirrus,.488,.635),.28)
    cover=g.math('MAXIMUM',lo,hi)
    cover=g.math('MULTIPLY',cover,g.map(h,.009,.099))
    # Finer bright wisps and edges, darker centres. Warm side toward the sun.
    rim=g.math('SUBTRACT',1.,g.map(field,.547,.692))
    shade=g.math('ADD',g.math('MULTIPLY',rim,.47),g.math('MULTIPLY',sun,.34))
    deck_col=g.mix('cloud','edge',shade)
    col=g.mix(clear,deck_col,cover)
    # Broad forward-scatter lobe. Keep a single source of direct shadows.
    lobe=g.math('ADD',g.math('POWER',sun,8.),g.math('MULTIPLY',g.math('POWER',sun,155.),1.9))
    col=g.mix(col,'halo',lobe,'ADD')
    light=g.new('LightPath')
    circle=g.map(sun,math.cos(math.radians(.30)),math.cos(math.radians(.235)))
    col=g.mix('haze',col,g.map(h,.0,.055))
    disc=g.math('MULTIPLY',circle,light.outputs['Is Camera Ray'])
    disc=g.math('MULTIPLY',disc,g.math('SUBTRACT',1.,g.math('MULTIPLY',.77,cover)))
    col=g.mix(col,'disc',disc,'ADD')
    col=g.mix(col,'fill',light.outputs['Is Diffuse Ray'],'ADD')
    # Keep the unsampled lower hemisphere dim, as if lit by earth bounce.
    below=g.map(z,-.29,-.028)
    col=g.vec('SCALE',col,g.math('ADD',.18,g.math('MULTIPLY',.82,below)))
    bg=g.t.nodes.get('Background')
    g.feed(col,bg.inputs['Color'])
    bg.inputs['Strength'].default_value=1.
    for i,n in enumerate(g.t.nodes):
        n.location=(190*(i//7),-255*(i%7))
    return g.bind


def _air(ctx):
    tree=bpy.data.node_groups.new('Hong Kong · maritime air','ShaderNodeTree')
    tree.interface.new_socket(name='Surface',in_out='INPUT',socket_type='NodeSocketShader')
    tree.interface.new_socket(name='Surface',in_out='OUTPUT',socket_type='NodeSocketShader')
    entry=tree.nodes.new('NodeGroupInput')
    end=tree.nodes.new('NodeGroupOutput')
    g=Graph(tree)
    point=g.new('NewGeometry').outputs['Position']

    def uniform(name):
        # Empty transforms are uniform data for all surfaces. For a translation
        # T, world_position - empty_local_position == T. Updating T leaves all
        # surface graphs unchanged (including the hundreds of city materials).
        ob=link(name)
        ob.empty_display_size=.02
        ob.hide_select=True
        coords=g.new('TexCoord')
        coords.object=ob
        return ob,g.vec('SUBTRACT',point,coords.outputs['Object'])
    tint,c=uniform('Airlight RGB × 8192')
    length,d=uniform('Air e-folding distance (m)')
    c=g.vec('SCALE',c,1./8192.)
    d=g.vec('DOT_PRODUCT',d,(1.,0.,0.))
    d=g.math('MAXIMUM',d,500.)
    path=g.new('LightPath')
    distance=path.outputs['Ray Length']
    # The short-range taper preserves detail on rocks and street-level props.
    extinction=g.math('DIVIDE',distance,d)
    extinction=g.math('MULTIPLY',extinction,g.math('ADD',.64,g.math('MULTIPLY',.36,g.map(distance,200.,3100.))))
    trans=g.math('EXPONENT',g.math('MULTIPLY',-1.,extinction))
    visible=g.math('MAXIMUM',path.outputs['Is Camera Ray'],path.outputs['Is Glossy Ray'])
    amount=g.math('MULTIPLY',visible,g.math('SUBTRACT',1.,trans))
    emiss=g.new('Emission')
    g.feed(c,emiss.inputs[0])
    mix=g.new('MixShader')
    g.feed(amount,mix.inputs[0])
    g.feed(entry.outputs[0],mix.inputs[1])
    g.feed(emiss.outputs[0],mix.inputs[2])
    g.feed(mix.outputs[0],end.inputs[0])
    for i,n in enumerate(tree.nodes):
        n.location=(245*(i//4),-325*(i%4))
    ctx._air_group=tree
    return tint,length


def sky(ctx):
    """Build once before material construction, then update from absolute time."""
    scene=bpy.context.scene
    sockets=_world(scene)
    tint,length=_air(ctx)
    lamp=bpy.data.lights.new('Hong Kong · sun','SUN')
    lamp.angle=math.radians(.56)
    ob=link('Hong Kong · sun',lamp)

    def update(c):
        data=values(c.frame,c.az,c.alt)
        c.visibility=data['visibility']
        c.haze=data['haze']
        tint.location=tuple(v*8192. for v in c.haze)
        length.location=(c.visibility,0.,0.)
        for name,dst in sockets.items():
            dst.default_value=data[name]+((1.,) if dst.type=='RGBA' else ())
        lamp.energy=data['strength']
        lamp.color=data['colour']
        ob.rotation_euler=(-Vector(data['sun'])).to_track_quat('-Z','Y').to_euler()
    update(ctx)
    ctx.on_frame(update)


def atmosphere(ctx,g,p):
    """Connect the original surface (including city lights) to material output."""
    air=g.node('Group')
    air.node_tree=ctx._air_group
    air.label='Maritime air'
    g.feed(p.outputs[0],air.inputs[0])
    out=g.t.nodes.get('Material Output') or next(n for n in g.t.nodes if n.type=='OUTPUT_MATERIAL')
    g.feed(air.outputs[0],out.inputs['Surface'])
    return air
