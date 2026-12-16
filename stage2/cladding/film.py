"""Film materials for HK. Public entry point: decorate(ctx, m, key, g, p, pos).
Linear colours. Lengths and offsets in metres. Cycles 4.5, no frame handlers.
"""
import bpy

# Only glazings actually used by the landmark builders. Geometry must ALSO be
# dated, high enough for occupied floors and upright. No hue classifier.
_PANES = {
    'glass':4.0, '406875':3.94, '436778':3.87, '384954':3.55, '36586d':4.17,
    '395666':3.8, '406b80':3.86, '2d424e':3.64, '577e8d':3.78,
    '203e54':4.03, '466679':3.63, 'b38544':3.43, '536878':3.36,
    '608599':4.21, '556473':3.19, '777768':3.28, '4f7084':3.42,
    '4e7b83':3.7, '797973':4.0, '675f56':3.4, '646d6e':3.72, '97733f':3.65,
    '5c898a':3.32, '496670':4.0, '567982':4.0, '465966':4.1, '705c51':3.2,
    '555757':3.56, '667c7d':3.26, '5f7479':3.26, '68848e':3.26,
    '5a727e':3.26, '446979':3.26, '637878':3.26,
}
_CITY_GLASS={'567487','517184','829eaa','3f5f71'}
_RESIDENTIAL={'555757','667c7d','5f7479','68848e','5a727e','446979','637878'}
# Interface type, in Blender's scene-linear working space.
V='NodeSocketVector'
C='NodeSocketColor'
F='NodeSocketFloat'

def _color(hexcode):
    def conv(n):
        s=int(n,16)/255
        return s/12.92 if s<=.04045 else ((s+.055)/1.055)**2.4
    return tuple(conv(hexcode[i:i+2]) for i in (0,2,4))+(1.,)

def _put(t,s,v):
    if isinstance(v,bpy.types.NodeSocket):t.links.new(v,s)
    else:s.default_value=v

class _Net:
    """Small typed helpers avoid per-material copies of the procedural graph."""
    def __init__(self,label,ins,outs):
        self.t=bpy.data.node_groups.new('HK | '+label,'ShaderNodeTree')
        for name,kind in ins:self.t.interface.new_socket(name=name,in_out='INPUT',socket_type=kind)
        for name,kind in outs:self.t.interface.new_socket(name=name,in_out='OUTPUT',socket_type=kind)
        self.i=self.t.nodes.new('NodeGroupInput')
        self.o=self.t.nodes.new('NodeGroupOutput')
        self.i.location=(-340,0)
    def node(self,kind):
        n=self.t.nodes.new('ShaderNode'+kind)
        return n
    def fn(self,op,*args,clamp=False):
        t=self.node('Math');t.operation=op;t.use_clamp=clamp
        for i,v in enumerate(args):_put(self.t,t.inputs[i],v)
        return t.outputs[0]
    def add(self,a,b):return self.fn('ADD',a,b)
    def sub(self,a,b):return self.fn('SUBTRACT',a,b)
    def mul(self,*vals):
        r=vals[0]
        for q in vals[1:]:r=self.fn('MULTIPLY',r,q)
        return r
    def mad(self,x,k,b,clamp=False):return self.fn('MULTIPLY_ADD',x,k,b,clamp=clamp)
    def ramp(self,x,a,b):
        return self.mad(x,1/(b-a),-a/(b-a),True)
    def vmath(self,op,a,b=None):
        n=self.node('VectorMath');n.operation=op
        _put(self.t,n.inputs[0],a)
        if b is not None:_put(self.t,n.inputs[3 if op=='SCALE' else 1],b)
        return n.outputs[0]
    def mix(self,a,b,f,mode='MIX'):
        n=self.node('MixRGB');n.blend_type=mode
        for i,v in enumerate((f,a,b)):_put(self.t,n.inputs[i],v)
        return n.outputs[0]
    def split(self,p):
        n=self.node('SeparateXYZ');_put(self.t,n.inputs[0],p)
        return tuple(n.outputs)
    def xyz(self,*v):
        n=self.node('CombineXYZ')
        for i,x in enumerate(v):_put(self.t,n.inputs[i],x)
        return n.outputs[0]
    def attr(self,key):
        n=self.node('Attribute');n.attribute_name=key;n.label=key
        return n.outputs['Fac']
    def noise(self,p,scale,detail=2):
        n=self.node('TexNoise');n.noise_dimensions='3D'
        _put(self.t,n.inputs['Vector'],p)
        n.inputs['Scale'].default_value=scale
        n.inputs['Detail'].default_value=detail
        n.inputs['Roughness'].default_value=.56
        return n.outputs['Fac'],n.outputs['Color']
    def seed(self,a,b,c):
        n=self.node('TexWhiteNoise');n.noise_dimensions='3D'
        _put(self.t,n.inputs['Vector'],self.xyz(a,b,c))
        return self.split(n.outputs['Color'])
    def palette(self,source,entries):
        node=self.node('ValToRGB')
        ramp=node.color_ramp
        ramp.interpolation='EASE'
        ramp.elements.remove(ramp.elements[1])
        for j,(x,hexcode) in enumerate(entries):
            e=ramp.elements.new(x) if j else ramp.elements[0]
            e.position=x;e.color=_color(hexcode)
        _put(self.t,node.inputs[0],source)
        return node.outputs['Color']
    def finish(self,*values):
        for index,val in enumerate(values):_put(self.t,self.o.inputs[index],val)
        # Lay nodes out by actual dependency depth, so the .blend stays editable.
        parents={}
        for link in self.t.links:parents.setdefault(link.to_node,[]).append(link.from_node)
        rows={};levels={}
        def level(n):
            if n not in levels:levels[n]=1+max((level(p) for p in parents.get(n,())),default=-1)
            return levels[n]
        for node in self.t.nodes:
            col=level(node);r=rows.get(col,0);rows[col]=r+1
            node.location=(col*245-1400,-r*235)
            if node.type in ('MATH','VECT_MATH','COMBXYZ','SEPXYZ'):node.hide=True
        return self.t

def _clock(ctx):
    n=_Net('Cladding • year and dusk',[],[('Year',F),('Dusk',F)])
    y=n.node('Value');y.label='Continuous year'
    d=n.node('Value');d.label='Daylight to late blue hour'
    def update(c):
        factor=max(0.,min(1.,(3.-c.alt)/13.))
        y.outputs[0].default_value=c.year
        d.outputs[0].default_value=factor*factor*(3.-2.*factor)
    update(ctx)
    if hasattr(ctx,'on_frame'):ctx.on_frame(update)
    return n.finish(y.outputs[0],d.outputs[0])

def _patina():
    n=_Net('Finish • weathering and rain',
           [('Colour',C),('Roughness',F),('Position',V),('Year',F),('Smooth',F)],
           [('Colour',C),('Roughness',F),('Ripple',V),('Age',F),('Built',F)])
    col,rough,pos,year,glazing=list(n.i.outputs)[:5]
    start=n.attr('start');dated=n.fn('GREATER_THAN',start,1750.)
    old=n.ramp(n.sub(year,start),.0,53.)
    age=n.mad(dated,n.sub(old,.22),.22)
    # Long runs of water are independent of the coarse islands of paint and repair.
    rain,_=n.noise(n.vmath('MULTIPLY',pos,(1.,1.,.076)),.94,2.4)
    weather,ripple=n.noise(pos,.112,2.25)
    streak=n.ramp(rain,.49,.76)
    stain=n.mul(streak,n.mad(age,.48,.085),n.ramp(weather,.24,.61))
    patina=n.mad(age,.26,.027)
    faded=n.mix(col,_color('b7ae98'),n.mul(patina,n.mad(glazing,-.78,1.)))
    albedo=n.vmath('SCALE',faded,n.sub(n.mad(weather,.44,.78),stain))
    rough=n.fn('ADD',rough,n.mad(stain,.22,n.mad(rain,.12,-.056)),clamp=True)
    # Low-frequency angular error on each plate leaves reflections readable.
    vec=n.vmath('SCALE',n.vmath('SUBTRACT',ripple,(.5,.5,.5)),n.mad(glazing,-.046,.074))
    return n.finish(albedo,rough,vec,age,dated)

def _property(n,building):
    leased,hue,sheen=n.seed(building,173.,71.)
    # All elevations in an office block share roughly the same specification.
    # Keep the coolest signs and warmest lamps at opposite ends of the gamut.
    light=n.palette(hue,[(0.,'4778db'),(.15,'699ded'),(.24,'73daea'),(.43,'b3e3ff'),
                         (.53,'e9f4ff'),(.72,'ffedc3'),(.83,'ffdb9a'),(1.,'ff9640')])
    return leased,light,sheen

def _existing_windows():
    # Legacy modelled panes sit just in front of some curtain walls. They must
    # follow the same tower occupancy, without affecting ferry or pier lights.
    n=_Net('Windows • modelled lights',[('Position',V),('Original',C)],
           [('Colour',C),('Gain',F)])
    pos,base=list(n.i.outputs)[:2]
    start=n.attr('start');height=n.attr('wallheight')
    tower=n.mul(n.fn('GREATER_THAN',height,42.),n.fn('GREATER_THAN',start,1890.))
    building=n.add(n.mul(n.fn('ROUND',height),137.),n.fn('ROUND',start))
    leased,col,sheen=_property(n,building)
    z=n.split(pos)[2]
    floor=n.fn('FLOOR',n.mul(n.sub(z,n.attr('wallbase')),.25))
    floor_open=n.seed(building,floor,41.)[0]
    occupied=n.mul(n.mad(n.ramp(leased,.19,.87),.72,.066),n.mad(n.ramp(floor_open,.15,.57),.78,.15))
    return n.finish(n.mix(base,col,tower),n.mad(tower,n.sub(occupied,1.),1.))

def _facade(city,lights):
    """One repeated wall construction per family, not a repeating occupancy tile."""
    n=_Net('Elevations • '+('housing and offices' if city else 'landmark curtain wall'),
           [('Colour',C),('Roughness',F),('Metallic',F),('Position',V),('Age',F),
            ('Dusk',F),('Pitch',F),('Glazed',F),('Office',F),('Bay',F)],
           [('Colour',C),('Roughness',F),('Metallic',F),('Radiance',C),('Glass',F)])
    col,rough,metal,pos,age,dusk,pitch,glass,office,bay=list(n.i.outputs)[:10]
    floor=n.fn
    start=n.attr('start')
    z0=n.attr('wallbase')
    height=n.attr('wallheight')
    x,y,z=n.split(pos)
    nx,ny,nz=n.split(n.node('NewGeometry').outputs['True Normal'])
    az=floor('ABSOLUTE',nz)
    if city:
        roof=n.attr('roofpart')
        along=n.attr('wallcoord')
        building=floor('ROUND',n.attr('parcel'))
        allowed=floor('LESS_THAN',roof,.5)
        # 1940s shophouses have taller ground-to-floor intervals and deeper reveals.
        old=floor('LESS_THAN',start,1958.)
        pitch=n.add(pitch,n.mul(old,.28))
        bay=n.add(bay,n.mul(old,.16))
        archetype,colour_shift,variation=n.seed(building,19.0,7.)
        pitch=n.add(pitch,n.mad(variation,.27,-.13))
        bay=n.add(bay,n.mad(archetype,.38,-.19))
        stories=floor('MAXIMUM',1.,floor('ROUND',floor('DIVIDE',height,pitch)))
        measured=floor('DIVIDE',height,stories)
        fit=n.ramp(height,4.,6.)
        pitch=n.mad(fit,n.sub(measured,pitch),pitch)
        col=n.vmath('SCALE',col,n.mad(colour_shift,.36,.833))
    else:
        # Unit tangent of the actual plane, rather than X+Y projection which
        # collapses bays to enormous widths on a diagonal glazed face.
        along=n.sub(n.mul(nx,y),n.mul(ny,x))
        building=n.add(n.mul(floor('ROUND',height),137.),floor('ROUND',start))
        allowed=n.mul(floor('GREATER_THAN',height,42.),floor('GREATER_THAN',start,1890.))
        old=0.
    leased,bldg_light,sheen=_property(n,building)
    vertical=n.ramp(az,.26,.065)
    above=n.sub(z,z0)
    wall=n.mul(allowed,vertical,floor('GREATER_THAN',above,.24))
    phi=floor('DIVIDE',above,pitch)
    eta=floor('DIVIDE',along,bay)
    row=floor('FLOOR',phi);column=floor('FLOOR',eta)
    # Two granularities of lighting. Neighbouring panes share tenancy, blind
    # coverage and colour temperature vary per light. Integer seeds are static.
    suite=floor('FLOOR',n.mul(eta,.49 if city else .34))
    rent,tone,blind=n.seed(suite,row,building)
    shade,lit,louvre=n.seed(column,n.add(row,17.),n.add(building,191.))
    trade,maintenance,phase=n.seed(building,row,41.)
    dz=floor('FRACT',phi)
    du=floor('ABSOLUTE',n.sub(floor('FRACT',eta),.5))
    transom=n.mad(glass,-.138,.337)
    sill=n.add(transom,n.mul(old,.041)) if city else transom
    head=n.mad(blind,-.118,.919)
    band=n.mul(n.ramp(n.sub(dz,sill),-.024,.024),n.ramp(n.sub(head,dz),-.024,.024))
    width=n.mad(glass,.127,.331)
    opening=n.ramp(n.sub(width,du),-.036,.036)
    pane=n.mul(opening,band,wall)
    # Suppress the finest grid at a distance, retaining an average lit
    # occupancy and tower silhouette instead of amplifying sparkling samples.
    distance=n.node('CameraData').outputs['View Distance']
    comfort=n.ramp(distance,6500.,1350.)
    fine=n.mad(comfort,.71,.29)
    area=n.mad(glass,.28,.335)
    pane=n.mad(fine,n.sub(pane,n.mul(wall,area)),n.mul(wall,area))
    # Separate spandrels, sills, perimeter mullions and broad maintenance joints.
    slab=n.ramp(dz,.081,.035)
    joint=n.ramp(du,.459,.492)
    reveals=n.mul(n.fn('MAXIMUM',slab,joint),wall,fine)
    trim=n.mix(_color('7a7871'),_color('8b9ca1'),glass)
    col=n.mix(col,trim,n.mul(reveals,.73))
    pane_color=n.mix(_color('36474a'),col,n.mad(glass,.57,.135))
    pane_color=n.vmath('SCALE',pane_color,n.mul(n.mad(shade,.42,.7),n.mad(sheen,.75,.61)))
    # Weathering and the roughness of a whole replacement batch matter more
    # than a per-pane random value. Long, irregular reflection bands remain.
    pane_color=n.mix(pane_color,_color('86989b'),n.mul(age,.19))
    # Random patched blocks and worn panels appear only after some years.
    repair=n.mul(floor('GREATER_THAN',maintenance,.875),wall,age,.22)
    col=n.mix(col,_color('c4b39c'),repair)
    col=n.mix(col,pane_color,pane)
    base_rough=n.mad(sheen,.127,n.mad(age,.119,.108))
    rough=n.mad(pane,n.sub(n.mad(louvre,.088,base_rough),rough),rough)
    reflection=n.mad(glass,.21,n.mad(sheen,-.21,.407))
    metal=n.mad(pane,n.sub(n.mad(age,-.121,reflection),metal),metal)
    if city:
        top=floor('GREATER_THAN',roof,.5)
        plant=floor('GREATER_THAN',roof,1.5)
        # 3.5 m roof expansion joints and weather-darkened machinery.
        def seam(axis):
            return n.ramp(floor('FRACT',n.mul(axis,.285714)),.023,.003)
        expansion=floor('MAXIMUM',seam(x),seam(y))
        deck=n.mix(_color('85817b'),_color('645952'),old)
        deck=n.mix(deck,_color('4d5a5e'),n.mad(plant,.69,n.mul(expansion,.3)))
        col=n.mix(col,deck,n.mul(top,.76))
        rough=n.mad(top,n.sub(n.mad(plant,-.25,.78),rough),rough)
        metal=n.mad(top,n.sub(n.mul(plant,.26),metal),metal)
    emission=(0.,0.,0.,1.)
    if lights:
        # Neighbouring towers operate on different schedules. Most residential
        # towers are dimmer. A few tenants leave an entire office floor lit.
        busy=n.ramp(leased,.24 if city else .17,.91)
        sensitivity=n.mad(office,.138,.375)
        threshold=n.sub(.975,n.mul(busy,sensitivity))
        occ=n.ramp(n.sub(rent,threshold),-.057,.063)
        floor_gain=n.mad(n.ramp(trade,.28,.72),.943,.057)
        intensity=n.mad(lit,.79,.234)
        flush=n.ramp(trade,.919,.968)
        # Occasional adjoining premium floors across a single three-level zone.
        deck_id=floor('FLOOR',n.mul(row,.333333))
        suite_floor=n.seed(building,deck_id,693.)[0]
        deck=n.mul(n.ramp(suite_floor,.947,.984),n.mad(office,.68,.32))
        landlord=n.mad(busy,.86,.14)
        block=n.mul(n.fn('MAXIMUM',flush,deck),landlord)
        halfblind=n.mad(n.ramp(dz,.5,.84),.61,.54)
        level=n.mul(occ,intensity,floor_gain,halfblind,landlord)
        layer=n.mul(block,n.mad(phase,1.25,.41),n.mad(lit,.37,.71))
        # Cool, warm and amber office lighting with small localized accents.
        neutral=n.mix(_color('ffd9a4'),_color('c8ecff'),tone)
        light=n.mix(bldg_light,neutral,n.mad(shade,.26,.04))
        pin=n.mul(floor('GREATER_THAN',louvre,.972),floor('GREATER_THAN',tone,.66))
        sign=n.mix(_color('fc5972'),_color('54fade'),floor('GREATER_THAN',shade,.5))
        light=n.mix(light,sign,pin)
        edge=n.mul(n.ramp(dz,.765,.856),block,.81)
        source=n.add(n.add(level,layer),edge)
        mean=n.mad(busy,.087,.003)
        level=n.mad(fine,n.sub(source,mean),mean)
        power=n.mul(pane,level,1.24 if city else 1.56)
        emission=n.vmath('SCALE',light,n.mul(power,dusk))
    return n.finish(col,rough,metal,emission,pane)

def _group(t,tree,values):
    n=t.nodes.new('ShaderNodeGroup');n.node_tree=tree;n.label=tree.name
    n.width=216
    for k,v in values.items():_put(t,n.inputs[k],v)
    return n

def _src(s):
    if s.is_linked:return s.links[0].from_socket
    return tuple(s.default_value) if s.type in {'RGBA','VECTOR'} else s.default_value

def _shared(ctx):
    groups=getattr(ctx,'_hk_finish_groups',None)
    if groups is None:
        groups=ctx._hk_finish_groups={'clock':_clock(ctx),'patina':_patina()}
    return groups

def decorate(ctx,m,key,g,p,pos):
    """Called after basic Principled inputs and before the shared atmosphere."""
    t=m.node_tree
    groups=_shared(ctx)
    token=key.lower() if isinstance(key,str) else ''
    city=token.startswith('city:')
    s=(token[5:] if city else token).lstrip('#')
    lit=token in ('window','light')
    tower=(not city and s in _PANES and ctx.shot in ('peak','lion','tst'))
    glazed=(s in _CITY_GLASS if city else tower or s=='glass')
    dusk_scene=ctx.shot in ('tst','taio','tsing','ngong')
    clock=_group(t,groups['clock'],{});clock.location=(-1220,420)
    dusk=clock.outputs['Dusk']
    base=_src(p.inputs['Base Color'])
    rough=_src(p.inputs['Roughness'])
    metallic=_src(p.inputs['Metallic'])
    if glazed:rough=.253;metallic=.38
    elif s in ('stone','brick','concrete'):rough=.77
    elif s=='metal':rough=.328;metallic=.64
    elif s=='gold':rough=.31;metallic=.82
    patina=_group(t,groups['patina'],{'Colour':base,'Roughness':rough,'Position':pos,
                 'Year':clock.outputs['Year'],'Smooth':float(glazed)})
    patina.location=(-902,160)
    col=patina.outputs['Colour'];rough=patina.outputs['Roughness']
    radiance=None
    if city or tower:
        name='city' if city else 'tower'
        if name not in groups:groups[name]=_facade(city,dusk_scene)
        pitch=(3.85 if glazed else 3.02) if city else _PANES[s]
        office=float(glazed and s not in _RESIDENTIAL)
        pane=_group(t,groups[name],{'Colour':col,'Roughness':rough,'Metallic':metallic,'Position':pos,
                    'Age':patina.outputs['Age'],'Dusk':dusk,'Pitch':pitch,'Glazed':float(glazed),
                    'Office':office,'Bay':1.49 if office else (2.08 if glazed else 2.49)})
        pane.location=(-610,160)
        col,rough,metallic=pane.outputs['Colour'],pane.outputs['Roughness'],pane.outputs['Metallic']
        if dusk_scene:radiance=pane.outputs['Radiance']
    _put(t,p.inputs['Base Color'],col)
    _put(t,p.inputs['Roughness'],rough)
    _put(t,p.inputs['Metallic'],metallic)
    # A continuous roughness variation is kept even on new glass panels.
    b=g.node('Bevel');b.samples=2
    b.inputs['Radius'].default_value=.103 if city else (.041 if tower else .014)
    b.location=(-712,-410)
    ripple=g.node('VectorMath');ripple.operation='ADD'
    g.feed(b.outputs[0],ripple.inputs[0]);g.feed(patina.outputs['Ripple'],ripple.inputs[1])
    normal=g.node('VectorMath');normal.operation='NORMALIZE'
    g.feed(ripple.outputs[0],normal.inputs[0]);g.feed(normal.outputs[0],p.inputs['Normal'])
    ripple.location=(-470,-410);normal.location=(-250,-410)
    if lit:
        # Small lamps and cabin lights retain the actual geometry's colour.
        # Avoid the four-stop jump of a binary day/night material swap.
        glow=g.fn('ADD',.035,g.fn('MULTIPLY',dusk,1.68 if token=='light' else .73))
        if token=='window' and ctx.shot=='tst':
            if 'panes' not in groups:groups['panes']=_existing_windows()
            panes=_group(t,groups['panes'],{'Position':pos,'Original':base})
            panes.location=(-535,476)
            base=panes.outputs['Colour']
            glow=g.fn('MULTIPLY',glow,panes.outputs['Gain'])
        g.feed(base,p.inputs['Emission Color']);g.feed(glow,p.inputs['Emission Strength'])
    elif dusk_scene and ctx.shot in ('tst','taio','tsing'):
        # Low indirect spill from adjacent urban light sources keeps reveal and
        # arcades legible. Dated faces only. Pure glass should not glow uniformly.
        street=g.fn('MULTIPLY',dusk,patina.outputs['Built'])
        bounce=g.mix(_color('0a131e'),col,.024)
        spill=g.mix((0.,0.,0.,1.),bounce,street)
        if radiance is not None:spill=g.mix(spill,radiance,1.,'ADD')
        g.feed(spill,p.inputs['Emission Color']);g.feed(1.,p.inputs['Emission Strength'])
        # Large procedural facades have sparse luminous areas. Avoid sampling
        # millions of dark faces as area lights. Glossy reflections remain.
        m.cycles.emission_sampling='NONE'
