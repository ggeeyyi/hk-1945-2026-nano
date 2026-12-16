"""Shared preview look. All sky, water and lighting are Cycles nodes and lights."""
import math
from mathutils import Vector
import bpy
from geometry import link
COLORS={'stone':'948b7e','concrete':'b4afa4','cream':'e3d7c0','roof':'695851','brick':'a56951',
        'metal':'8f9b9f','glass':'517583','dark':'343c41','green':'546444','gold':'bf9054','white':'eee9df','light':'ffdca0','window':'efb06f'}
def rgb(s):
    if not isinstance(s,str): return tuple(s[:3])+(1.,)
    s=COLORS.get(s,s).lstrip('#')
    if len(s)==3:s=''.join(i*2 for i in s)
    if len(s) not in (6,8): raise ValueError(s)
    return tuple((int(s[i:i+2],16)/255.)**2.2 for i in (0,2,4))+(1.,)
class G:
    def __init__(self,m):
        self.t=m.node_tree
    def node(self,k):
        return self.t.nodes.new('ShaderNode'+k)
    def feed(self,v,s):
        if isinstance(v,bpy.types.NodeSocket):self.t.links.new(v,s)
        else:s.default_value=v
    def fn(self,op,a,b=0):
        n=self.node('Math');n.operation=op
        self.feed(a,n.inputs[0]);self.feed(b,n.inputs[1]);return n.outputs[0]
    def noise(self,pos,scale,detail=3,rough=.58):
        n=self.node('TexNoise')
        self.feed(pos,n.inputs[0]);n.inputs['Scale'].default_value=scale
        n.inputs['Detail'].default_value=detail;n.inputs['Roughness'].default_value=rough
        return n.outputs[0]
    def mix(self,c1,c2,a,op='MIX'):
        n=self.node('MixRGB');n.blend_type=op
        self.feed(a,n.inputs[0]);self.feed(c1,n.inputs[1]);self.feed(c2,n.inputs[2])
        return n.outputs[0]
    def ramp(self,x,colors):
        n=self.node('ValToRGB')
        self.feed(x,n.inputs[0])
        e=n.color_ramp.elements;e.remove(e[1])
        for i,(p,c) in enumerate(colors):
            z=e.new(p) if i else e[0];z.position=p;z.color=rgb(c)
        return n.outputs[0]
def atmosphere(ctx,g,p):
    # Distance attenuation with in-scattered sky radiance, varying through the day.
    cam=g.node('CameraData').outputs['View Distance']
    d=ctx.visibility
    trans=g.fn('EXPONENT',g.fn('DIVIDE',cam,-d))
    sky=g.node('Emission')
    sky.inputs[0].default_value=(*ctx.haze,1.)
    mix=g.node('MixShader')
    g.feed(trans,mix.inputs[0]);g.feed(sky.outputs[0],mix.inputs[1]);g.feed(p.outputs[0],mix.inputs[2])
    g.feed(mix.outputs[0],g.t.nodes.get('Material Output').inputs[0])
def material(ctx,key):
    if isinstance(key,bpy.types.Material):return key
    if key in ctx.mats:return ctx.mats[key]
    m=bpy.data.materials.new('HK · '+str(key));ctx.mats[key]=m;m.use_nodes=True
    g=G(m);p=g.t.nodes.get('Principled BSDF');pos=g.node('NewGeometry').outputs['Position']
    def setp(k,v):g.feed(v,p.inputs[k])
    if key=='terrain':
        # Layers reflect topography, season-independent scrub and increasing forest cover.
        H=g.node('SeparateXYZ');g.feed(pos,H.inputs[0]);h=H.outputs[2]
        tilt=g.node('SeparateXYZ');g.feed(g.node('NewGeometry').outputs['Normal'],tilt.inputs[0])
        v=g.noise(pos,.0048,5);fine=g.noise(pos,.15,4,.62)
        v=g.fn('ADD',g.fn('MULTIPLY',v,.74),g.fn('MULTIPLY',fine,.26))
        tree=min(1.,max(0,(ctx.year-1945)/40))
        dry=g.ramp(v,[(.17,'544d39'),(.37,'71663f'),(.48,'968550'),(.64,'b8a675'),(.82,'d4ba80')])
        woods=g.ramp(v,[(.24,'182d26'),(.41,'2e482d'),(.55,'526234'),(.67,'7d843f'),(.84,'ad9d6b')])
        rock=g.mix(rgb('635c57'),rgb('bda891'),fine)
        base=g.mix(dry,woods,tree)
        base=g.mix(base,rock,g.fn('MULTIPLY',g.fn('SUBTRACT',.82,tilt.outputs[2]),3.8))
        low=g.fn('MULTIPLY',g.fn('SUBTRACT',3.6,h),.5)
        base=g.mix(base,g.mix(rgb('675d49'),rgb('aa9471'),fine),low)
        if ctx.shot in ('peak','lion','tst'):
            from geometry import ROOT
            year=max(k for k in (1945,1955,1965,1975,1985,1995,2005,2015,2026) if k<=ctx.year)
            tex=g.node('TexImage')
            tex.image=bpy.data.images.load(str(ROOT/f'assets/city/surface-{year}.png'))
            tex.image.colorspace_settings.name='Non-Color';tex.extension='CLIP'
            offset=g.node('VectorMath');offset.operation='ADD';g.feed(pos,offset.inputs[0]);offset.inputs[1].default_value=(5502,5502,0.)
            remap=g.node('VectorMath');remap.operation='DIVIDE';g.feed(offset.outputs[0],remap.inputs[0]);remap.inputs[1].default_value=(16004,13804,10000.)
            g.feed(remap.outputs[0],tex.inputs[0]);level=tex.outputs[0]
            paving=g.mix(rgb('817665' if year<1960 else '827f77'),rgb('505252'),g.fn('GREATER_THAN',level,.83))
            base=g.mix(base,paving,g.fn('MULTIPLY',level,1.32))
        setp('Base Color',base)
        bump=g.node('Bump');bump.inputs['Strength'].default_value=.64;bump.inputs['Distance'].default_value=1.7
        g.feed(fine,bump.inputs['Height']);setp('Normal',bump.outputs[0]);setp('Roughness',.93)
    elif key=='water':
        coast=ctx.shot=='saikung'
        vec=g.node('VectorMath');vec.operation='MULTIPLY';g.feed(pos,vec.inputs[0]);vec.inputs[1].default_value=(.42,1.,1.)
        a=g.noise(vec.outputs[0],.51,5,.53);b=g.noise(vec.outputs[0],.026,4)
        w=g.fn('ADD',a,g.fn('MULTIPLY',b,2.4))
        bump=g.node('Bump');bump.inputs['Strength'].default_value=.93;bump.inputs['Distance'].default_value=.215 if coast else .145
        g.feed(w,bump.inputs['Height']);setp('Normal',bump.outputs[0])
        setp('Base Color',g.mix(rgb('0b3745' if coast else '183c3a'),rgb('237678' if coast else '356163'),b))
        setp('Roughness',.145 if coast else .20);setp('IOR',1.333);setp('Metallic',.22)
    else:
        city=isinstance(key,str) and key.startswith('city:')
        s=key[5:] if city else key
        col=rgb(s)
        m.diffuse_color=col
        v=g.noise(pos,.19,3)
        c=g.mix(tuple(i*.58 for i in col[:3])+(1,),tuple(i*1.16 for i in col[:3])+(1,),v)
        glass=s in ('glass','metal','gold') or (city and s in ('567487','517184','829eaa','3f5f71'))
        setp('Roughness',.24 if glass else .68)
        if glass:setp('Metallic',.43)
        if city:
            # Position-derived sill and mullion intervals remain fixed across frames.
            pt=g.node('SeparateXYZ');g.feed(pos,pt.inputs[0]);x,y,z=pt.outputs
            normal=g.node('SeparateXYZ');g.feed(g.node('NewGeometry').outputs['Normal'],normal.inputs[0])
            fac=g.fn('LESS_THAN',g.fn('ABSOLUTE',normal.outputs[2]),.28)
            storey=g.fn('DIVIDE',z,3.25 if not glass else 3.85)
            hz=g.fn('FRACT',storey)
            origin=g.node('Attribute');origin.attribute_name='wallcoord'
            hx=g.fn('FRACT',g.fn('DIVIDE',origin.outputs['Fac'],2.7 if not glass else 2.1))
            win=g.fn('MULTIPLY',g.fn('GREATER_THAN',hz,.19 if glass else .39),g.fn('GREATER_THAN',hx,.09 if glass else .29))
            win=g.fn('MULTIPLY',win,fac)
            c=g.mix(c,rgb('263d46' if not glass else '31596b'),win)
            c=g.mix(c,rgb('646966'),g.fn('GREATER_THAN',normal.outputs[2],.78))
            if ctx.alt<7:
                seed=g.fn('ADD',g.fn('FLOOR',storey),g.fn('MULTIPLY',g.fn('FLOOR',g.fn('DIVIDE',origin.outputs['Fac'],2.7)),137.5))
                fate=g.fn('FRACT',g.fn('MULTIPLY',g.fn('SINE',seed),936.65))
                if ctx.round==1:
                    on=g.fn('MULTIPLY',g.fn('GREATER_THAN',fate,.58),win)
                    setp('Emission Color',g.mix(rgb('ffbe73'),rgb('d3edff'),g.fn('GREATER_THAN',fate,.87)))
                    setp('Emission Strength',g.fn('MULTIPLY',on,min(5,(7-ctx.alt)*.39)))
                else:
                    # Floor occupancy and light temperature vary with building and floor.
                    occupied=g.fn('GREATER_THAN',g.fn('FRACT',g.fn('MULTIPLY',g.fn('FLOOR',storey),.627)),.19)
                    on=g.fn('MULTIPLY',g.fn('MULTIPLY',g.fn('GREATER_THAN',fate,.72),win),occupied)
                    cool=s in ('567487','517184','829eaa','3f5f71','b5b7b0','b8987f','c1d0cc')
                    setp('Emission Color',g.mix(rgb('77abdb' if cool else 'faa45e'),rgb('d2efff' if cool else 'ffeac6'),g.fn('GREATER_THAN',fate,.92)))
                    setp('Emission Strength',g.fn('MULTIPLY',on,min(1.15,(7-ctx.alt)*.066)))
        if ctx.shot=='tst' and ctx.round>=2 and not city and (s in ('glass','metal','#406875','#436778','#384954','#36586d','#9aafb6')):
            pt=g.node('SeparateXYZ');g.feed(pos,pt.inputs[0]);x,y,z=pt.outputs
            height=g.fn('DIVIDE',z,4.12)
            u=g.fn('DIVIDE',g.fn('ADD',x,g.fn('MULTIPLY',y,.81)),2.75)
            panels=g.fn('MULTIPLY',g.fn('GREATER_THAN',g.fn('FRACT',height),.42),g.fn('GREATER_THAN',g.fn('FRACT',u),.13))
            fate=g.fn('FRACT',g.fn('MULTIPLY',g.fn('SINE',g.fn('ADD',g.fn('FLOOR',height),g.fn('MULTIPLY',g.fn('FLOOR',u),19))),341.29))
            panels=g.fn('MULTIPLY',panels,g.fn('GREATER_THAN',fate,.60))
            setp('Emission Color',g.mix(rgb('89a8c1'),rgb('ffce8f'),g.fn('GREATER_THAN',fate,.94)))
            setp('Emission Strength',g.fn('MULTIPLY',panels,1.5))
        if key in ('light','window'):
            setp('Emission Color',col);setp('Emission Strength',3.8 if ctx.alt<3 else .11)
        setp('Base Color',c)
        b=g.node('Bevel');b.samples=2;b.inputs['Radius'].default_value=.12 if city else .045
        setp('Normal',b.outputs[0])
    atmosphere(ctx,g,p)
    return m
def sky(ctx):
    sc=bpy.context.scene;az,el=map(math.radians,[ctx.az,ctx.alt])
    sun=Vector((math.sin(az)*math.cos(el),math.cos(az)*math.cos(el),math.sin(el)))
    power=max(0,min(1.,(ctx.alt+2)/15))
    day=max(0,min(1,(ctx.alt+8)/16))
    warm=min(1.,max(0,(22-ctx.alt)/20))
    ctx.visibility=10100+5800*power if ctx.shot!='tst' else 9100
    if ctx.year<1950:ctx.visibility*=.88
    night=(.029,.051,.099)
    high=(.20,.36,.59)
    horizon=(.77+warm*.26,.92-warm*.135,1.15-warm*.32)
    def dim(a,b):return tuple(i*(1-day)+day*j for i,j in zip(a,b))
    ctx.haze=dim((.036,.050,.093),horizon)
    if ctx.shot in ('lion','peak','tst') and ctx.round>=2:
        ctx.visibility*=1.48
        ctx.haze=dim((.025,.038,.069),(.53+warm*.26,.69-warm*.09,.94-warm*.24))
    w=sc.world=bpy.data.worlds.new('HK · sky');w.use_nodes=True
    g=G(w);direction=g.node('TexCoord').outputs['Generated']
    s=g.node('SeparateXYZ');g.feed(direction,s.inputs[0])
    h=g.fn('MULTIPLY',s.outputs[2],1.85)
    col=g.ramp(h,[(0.,ctx.haze),(.46,dim(night,high)),(1.,dim((.003,.008,.026),(.065,.165,.35)))])
    dot=g.node('VectorMath');dot.operation='DOT_PRODUCT';g.feed(direction,dot.inputs[0]);dot.inputs[1].default_value=sun
    v=g.fn('MAXIMUM',dot.outputs[1],0.)
    k=day*(.28+.72*warm)
    for exponent,gain in ((14,1.45),(350,2.6),(30000,60)):
        col=g.mix(col,(1.55,.73,.32,1.),g.fn('MULTIPLY',g.fn('POWER',v,exponent),k*gain),'ADD') if exponent!=30000 else g.mix(col,(105.,65.,30.,1.),g.fn('MULTIPLY',g.fn('GREATER_THAN',v,.999987),day),'ADD')
    # Diffuse light from the cloud deck persists through nautical dusk.
    light=g.node('LightPath')
    dusk=max(0,1-abs(ctx.alt+4.)/8.)
    bounce=g.fn('MULTIPLY',light.outputs['Is Diffuse Ray'],.28+1.95*dusk)
    col=g.mix(col,(.34,.41,.52,1.),bounce,'ADD')
    back=w.node_tree.nodes.get('Background')
    g.feed(col,back.inputs[0]);back.inputs[1].default_value=1.
    data=bpy.data.lights.new('HK · sun','SUN');data.energy=max(0,min(1,(ctx.alt+.9)/5))*(2.4+power*2.15)
    data.angle=math.radians(.65)
    data.color=(1.,.94-.46*warm,.82-.58*warm)
    ob=link('HK · sun',data);ob.rotation_euler=(-sun).to_track_quat('-Z','Y').to_euler()
def composite(scene):
    scene.render.use_compositing=True;scene.render.compositor_device='GPU';scene.use_nodes=True
    scene.view_layers[0].use_pass_z=True
    t=scene.node_tree;t.nodes.clear()
    a,b,c,d=[t.nodes.new('CompositorNode'+key) for key in ('RLayers','Defocus','Glare','Composite')]
    b.use_zbuffer=True;b.use_preview=False;b.scene=scene;b.f_stop=32;b.blur_max=.45
    c.glare_type='FOG_GLOW';c.quality='HIGH';c.inputs['Threshold'].default_value=3.2
    c.inputs['Strength'].default_value=.035;c.inputs['Size'].default_value=.38
    for i,node in enumerate((a,b,c,d)):node.location=(i*360,0)
    t.links.new(a.outputs['Image'],b.inputs['Image']);t.links.new(a.outputs['Depth'],b.inputs['Z'])
    t.links.new(b.outputs[0],c.inputs[0]);t.links.new(c.outputs[0],d.inputs[0])
