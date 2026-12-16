from bisect import bisect_left,bisect_right
from geometry import bpy,link,ROOT,frame_year

COLORS=dict(stone='948b7e',concrete='b4afa4',cream='e3d7c0',roof='695851',brick='a56951',
            metal='8f9b9f',glass='517583',dark='343c41',green='546444',gold='bf9054',
            white='eee9df',light='ffdca0',window='efb06f')

def rgb(s):
    if not isinstance(s,str):return (*s[:3],1.)
    s=COLORS.get(s,s).lstrip('#')
    if len(s)==3:s=''.join(c*2 for c in s)
    return (*((c/255)**2.2 for c in bytes.fromhex(s[:6])),1.)

class G:
    def __init__(self,m):
        self.t=m.node_tree

    def feed(self,v,s):
        if isinstance(v,bpy.types.NodeSocket):self.t.links.new(v,s)
        else:s.default_value=v

    def node(self,k,*args,**inputs):
        n=self.t.nodes.new('ShaderNode'+k)
        for s,v in zip(n.inputs,args):self.feed(v,s)
        for key,v in inputs.items():self.feed(v,n.inputs[key])
        return n

    def fn(self,op,a,b=0):
        n=self.node('Math')
        n.operation=op
        self.feed(a,n.inputs[0])
        self.feed(b,n.inputs[1])
        return n.outputs[0]

    def noise(self,pos,scale,detail=3,rough=.58):
        return self.node('TexNoise',pos,Scale=scale,Detail=detail,Roughness=rough).outputs[0]

    def mix(self,c1,c2,a,op='MIX'):
        n=self.node('MixRGB',a,c1,c2)
        n.blend_type=op
        return n.outputs[0]

    def ramp(self,x,colors):
        n=self.node('ValToRGB',x)
        e=n.color_ramp.elements
        e.remove(e[1])
        for i,(p,c) in enumerate(colors):
            z=e.new(p) if i else e[0]
            z.position=p
            z.color=rgb(c)
        return n.outputs[0]

from stage2.sky.film import Graph,sky,atmosphere
from stage3.cladding.film import decorate

def terrain(ctx,g,pos):
    add,mul,sub,div,high,*_=g.ops()
    mix,node=g.mix,g.node
    x,y,h=node('SeparateXYZ',pos).outputs
    slope=node('SeparateXYZ',node('NewGeometry').outputs['Normal']).outputs[2]
    v=g.noise(pos,.0048,5)
    fine=g.noise(pos,.15,4,.62)
    v=add(mul(v,.74),mul(fine,.26))
    clock=link('Forest • year',None)
    @ctx.on_frame
    def update(c):clock.location.x=c.year-1945
    update(ctx)
    tex=node('TexCoord')
    tex.object=clock
    years=sub(x,node('SeparateXYZ',tex.outputs['Object']).outputs[0])
    tree=div(years,40)
    dry=g.ramp(v,[(.17,'544d39'),(.37,'71663f'),(.48,'968550'),(.64,'b8a675'),(.82,'d4ba80')])
    woods=g.ramp(v,[(.24,'182d26'),(.41,'2e482d'),(.55,'526234'),(.67,'7d843f'),(.84,'ad9d6b')])
    rock=mix(rgb('635c57'),rgb('bda891'),fine)
    base=mix(mix(dry,woods,tree),rock,mul(sub(.82,slope),3.8))
    low=mul(sub(3.6,h),.5)
    base=mix(base,mix(rgb('675d49'),rgb('aa9471'),fine),low)
    if ctx.shot in ('peak','lion','tst'):
        dates=[*range(1945,2020,10),2026]
        lo=bisect_right(dates,frame_year(ctx.begin))-1
        hi=bisect_left(dates,frame_year(ctx.end))
        uv=g.vec('DIVIDE',g.vec('ADD',pos,(5502,5502,0)),(16004,13804,10000))
        prev=None
        for year in dates[lo:hi+1]:
            tex=node('TexImage',uv)
            tex.image=bpy.data.images.load(str(ROOT/f'assets/city/surface-{year}.png'))
            tex.image.colorspace_settings.name='Non-Color'
            tex.extension='CLIP'
            level=tex.outputs[0]
            paving=mix(rgb('907c63' if year<1960 else '827f77'),rgb('505252'),g.fn('GREATER_THAN',level,.83))
            layer=mix(base,paving,mul(level,1.32))
            surface=mix(surface,layer,div(sub(years,prev-1945),year-prev)) if prev else layer
            prev=year
        base=surface
    if ctx.shot=='peak':
        from stage3.streets.film import ground
        def square(a,b,r):
            t=div(sub(a,b),r)
            return mul(t,t)
        def reserve(a,b,w,d):
            return sub(1,add(square(x,a,w),square(y,b,d)))
        area=high(reserve(-920,-1510,350,178),reserve(-317,-1550,328,139))
        mask=mul(add(area,add(mul(v,1.34),-.68)),3.6)
        mask=mul(mask,g.fn('GREATER_THAN',h,12))
        cover=mix(mix(rgb('695a3b'),rgb('9c8257'),v),woods,tree)
        base=ground(ctx,g,mix(base,cover,mask),pos,h,years)
    return base,fine

def material(ctx,key):
    if isinstance(key,bpy.types.Material):return key
    if key in ctx.mats:return ctx.mats[key]
    if key=='water':
        from stage2.water.film import material as sea
        return sea(ctx)
    m=ctx.mats[key]=bpy.data.materials.new('HK · '+str(key))
    m.use_nodes=True
    g=Graph(m.node_tree) if key=='terrain' else G(m)
    p=g.t.nodes['Principled BSDF']
    pos=g.node('NewGeometry').outputs['Position']
    def setp(k,v):g.feed(v,p.inputs[k])
    if key=='terrain':
        base,fine=terrain(ctx,g,pos)
        setp('Base Color',base)
        bump=g.node('Bump',Strength=.64,Distance=1.7,Height=fine)
        setp('Normal',bump.outputs[0])
        setp('Roughness',.93)
    else:
        col=m.diffuse_color=rgb(key.removeprefix('city:') if isinstance(key,str) else key)
        def tint(f):return (*[i*f for i in col[:3]],1)
        setp('Roughness',.68)
        setp('Base Color',g.mix(tint(.58),tint(1.16),g.noise(pos,.19)))
        decorate(ctx,m,key,g,p,pos)
    atmosphere(ctx,g,p)
    return m

def composite(scene):
    scene.render.compositor_device='GPU'
    scene.use_nodes=True
    scene.view_layers[0].use_pass_z=True
    t=scene.node_tree
    t.nodes.clear()
    a,b,c,d,image,tone,over=[t.nodes.new('CompositorNode'+k) for k in
        'RLayers Defocus Glare Composite Image Exposure AlphaOver'.split()]
    b.use_zbuffer=True
    b.scene=scene
    b.f_stop=32
    b.blur_max=.45
    c.glare_type='FOG_GLOW'
    c.quality='HIGH'
    for k,v in dict(Threshold=3.2,Strength=.035,Size=.38).items():c.inputs[k].default_value=v
    tone.inputs[1].default_value=1.65
    connect=t.links.new
    connect(a.outputs['Depth'],b.inputs['Z'])
    for src,dst,i in ((a,b,0),(b,c,0),(image,tone,0),(c,over,1),(tone,over,2),(over,d,0)):
        connect(src.outputs[0],dst.inputs[i])
    def title(ctx):
        fn=str(ROOT/f'stage2/audit/type/1920/{ctx.shot}-{int(ctx.year)}.png')
        old=image.image
        if old and old.filepath==fn:return
        image.image=bpy.data.images.load(fn)
        if old:bpy.data.images.remove(old)
    return title
