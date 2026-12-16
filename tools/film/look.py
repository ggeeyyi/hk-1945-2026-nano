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
from stage2.sky.film import sky,atmosphere
def material(ctx,key):
    if isinstance(key,bpy.types.Material):return key
    if key in ctx.mats:return ctx.mats[key]
    if key=='water':
        from stage2.water.film import material as sea
        return sea(ctx)
    m=bpy.data.materials.new('HK · '+str(key));ctx.mats[key]=m;m.use_nodes=True
    g=G(m);p=g.t.nodes.get('Principled BSDF');pos=g.node('NewGeometry').outputs['Position']
    def setp(k,v):g.feed(v,p.inputs[k])
    if key=='terrain':
        # Layers reflect topography, season-independent scrub and increasing forest cover.
        H=g.node('SeparateXYZ');g.feed(pos,H.inputs[0]);h=H.outputs[2]
        tilt=g.node('SeparateXYZ');g.feed(g.node('NewGeometry').outputs['Normal'],tilt.inputs[0])
        v=g.noise(pos,.0048,5);fine=g.noise(pos,.15,4,.62)
        v=g.fn('ADD',g.fn('MULTIPLY',v,.74),g.fn('MULTIPLY',fine,.26))
        clock=link('Forest • year',None)
        @ctx.on_frame
        def update(c):clock.location.x=c.year-1945
        update(ctx)
        tex=g.node('TexCoord');tex.object=clock
        h2=g.node('SeparateXYZ');g.feed(tex.outputs['Object'],h2.inputs[0])
        years=g.fn('SUBTRACT',H.outputs[0],h2.outputs[0])
        tree=g.fn('DIVIDE',years,40)
        dry=g.ramp(v,[(.17,'544d39'),(.37,'71663f'),(.48,'968550'),(.64,'b8a675'),(.82,'d4ba80')])
        woods=g.ramp(v,[(.24,'182d26'),(.41,'2e482d'),(.55,'526234'),(.67,'7d843f'),(.84,'ad9d6b')])
        rock=g.mix(rgb('635c57'),rgb('bda891'),fine)
        base=g.mix(dry,woods,tree)
        base=g.mix(base,rock,g.fn('MULTIPLY',g.fn('SUBTRACT',.82,tilt.outputs[2]),3.8))
        low=g.fn('MULTIPLY',g.fn('SUBTRACT',3.6,h),.5)
        base=g.mix(base,g.mix(rgb('675d49'),rgb('aa9471'),fine),low)
        if ctx.shot in ('peak','lion','tst'):
            from geometry import ROOT
            from timing import YEARS,frame_year
            ax=frame_year(ctx.begin);bx=frame_year(ctx.end)
            lo=max(i for i,y in enumerate(YEARS) if y<=ax)
            hi=min(i for i,y in enumerate(YEARS) if y>=bx)
            offset=g.node('VectorMath');offset.operation='ADD';g.feed(pos,offset.inputs[0]);offset.inputs[1].default_value=(5502,5502,0.)
            remap=g.node('VectorMath');remap.operation='DIVIDE';g.feed(offset.outputs[0],remap.inputs[0]);remap.inputs[1].default_value=(16004,13804,10000.)
            for i in range(lo,hi+1):
                year=YEARS[i]
                tex=g.node('TexImage')
                tex.image=bpy.data.images.load(str(ROOT/f'assets/city/surface-{year}.png'))
                tex.image.colorspace_settings.name='Non-Color';tex.extension='CLIP'
                g.feed(remap.outputs[0],tex.inputs[0]);level=tex.outputs[0]
                paving=g.mix(rgb('907c63' if year<1960 else '827f77'),rgb('505252'),g.fn('GREATER_THAN',level,.83))
                layer=g.mix(base,paving,g.fn('MULTIPLY',level,1.32))
                if i==lo:surface=layer
                else:
                    prev=YEARS[i-1]
                    surface=g.mix(surface,layer,g.fn('DIVIDE',g.fn('SUBTRACT',years,prev-1945),year-prev))
            base=surface
            if ctx.shot=='peak':
                # War-time scrub and later subtropical ground cover under the
                # park groves. Leave streets and paving outside these gardens.
                def reserve(x,y,w,d):
                    def radius(i,v,span):
                        a=g.fn('DIVIDE',g.fn('SUBTRACT',H.outputs[i],v),span)
                        return g.fn('MULTIPLY',a,a)
                    r=g.fn('ADD',radius(0,x,w),radius(1,y,d))
                    return g.fn('SUBTRACT',1.,r)
                area=g.fn('MAXIMUM',reserve(-920,-1510,350,178),reserve(-317,-1550,328,139))
                relief=g.fn('ADD',g.fn('MULTIPLY',v,1.34),-.68)
                mask=g.fn('MULTIPLY',g.fn('ADD',area,relief),3.6)
                mask=g.fn('MULTIPLY',mask,g.fn('GREATER_THAN',h,12.))
                cover=g.mix(g.mix(rgb('695a3b'),rgb('9c8257'),v),woods,tree)
                base=g.mix(base,cover,mask)
                if ctx.revision>=4:
                    from stage3.streets.film import ground
                    base=ground(ctx,g,base,pos,h,years)
        setp('Base Color',base)
        bump=g.node('Bump');bump.inputs['Strength'].default_value=.64;bump.inputs['Distance'].default_value=1.7
        g.feed(fine,bump.inputs['Height']);setp('Normal',bump.outputs[0]);setp('Roughness',.93)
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
        setp('Base Color',c)
        if ctx.revision>=4 and ctx.shot=='peak':
            from stage3.cladding.film import decorate
        else:
            from stage2.cladding.film import decorate
        decorate(ctx,m,key,g,p,pos)
    atmosphere(ctx,g,p)
    return m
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

    image=t.nodes.new('CompositorNodeImage');image.location=(760,-340)
    tone=t.nodes.new('CompositorNodeExposure');tone.location=(950,-370);tone.inputs[1].default_value=1.65
    over=t.nodes.new('CompositorNodeAlphaOver');over.location=(1130,0);d.location=(1420,0)
    t.links.new(image.outputs[0],tone.inputs[0]);t.links.new(c.outputs[0],over.inputs[1]);t.links.new(tone.outputs[0],over.inputs[2]);t.links.new(over.outputs[0],d.inputs[0])
    from geometry import ROOT
    def title(ctx):
        fn=str(ROOT/f'stage2/audit/type/{scene.render.resolution_x}/{ctx.shot}-{int(ctx.year)}.png')
        if image.image and image.image.filepath==fn:return
        old=image.image;image.image=bpy.data.images.load(fn)
        if old:bpy.data.images.remove(old)
    return title
