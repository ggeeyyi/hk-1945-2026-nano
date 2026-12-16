"""Shared Cycles materials. Linear colours, dimensions in metres."""
import bpy
from functools import partial, partialmethod, reduce

_RESIDENTIAL='555757 667c7d 5f7479 68848e 5a727e 446979 637878'.split()
_CITY_GLASS={'567487','517184','829eaa','3f5f71'}
# Storey pitch by landmark glazing.
_PANES = {
    'glass':4.0, '406875':3.94, '436778':3.87, '384954':3.55, '36586d':4.17,
    '395666':3.8, '406b80':3.86, '2d424e':3.64, '577e8d':3.78,
    '203e54':4.03, '466679':3.63, 'b38544':3.43, '536878':3.36,
    '608599':4.21, '556473':3.19, '777768':3.28, '4f7084':3.42,
    '4e7b83':3.7, '797973':4.0, '675f56':3.4, '646d6e':3.72, '97733f':3.65,
    '5c898a':3.32, '496670':4.0, '567982':4.0, '465966':4.1, '705c51':3.2,
    **dict.fromkeys(_RESIDENTIAL,3.26), '555757':3.56,
}

V,C,F='NodeSocketVector','NodeSocketColor','NodeSocketFloat'

def _color(code):
    def linear(x):
        s=x/255
        return s/12.92 if s<=.04045 else ((s+.055)/1.055)**2.4
    return tuple(map(linear,bytes.fromhex(code)))+(1.,)

def _put(t,s,v):
    if isinstance(v,bpy.types.NodeSocket):t.links.new(v,s)
    else:s.default_value=_color(v) if isinstance(v,str) else v

def _node(t,kind,*args,**props):
    n=t.nodes.new('ShaderNode'+kind)
    for k,v in props.items():setattr(n,k,v)
    for i,v in enumerate(args):
        if v is not None:_put(t,n.inputs[i],v)
    return n

class _Net:
    def __init__(self,label,ins,outs):
        t=self.t=bpy.data.node_groups.new('HK | '+label,'ShaderNodeTree')
        for side,sockets in [('INPUT',ins),('OUTPUT',outs)]:
            for name,kind in sockets:
                t.interface.new_socket(name=name,in_out=side,socket_type=kind)
        self.i=t.nodes.new('NodeGroupInput')
        self.o=t.nodes.new('NodeGroupOutput')
        self.inputs=self.i.outputs[:len(ins)]
        self.node=partial(_node,t)

    def fn(self,op,*args,clamp=False):
        return self.node('Math',*args,operation=op,use_clamp=clamp).outputs[0]
    add=partialmethod(fn,'ADD')
    sub=partialmethod(fn,'SUBTRACT')
    mad=partialmethod(fn,'MULTIPLY_ADD')
    def mul(self,*v):return reduce(partial(self.fn,'MULTIPLY'),v)
    def ramp(self,x,a,b):
        return self.mad(x,1/(b-a),-a/(b-a),clamp=True)
    def lerp(self,a,b,f):return self.mad(f,self.sub(b,a),a)
    def vmath(self,op,a,b=None):
        args=(a,None,None,b) if op=='SCALE' else (a,b)
        return self.node('VectorMath',*args,operation=op).outputs[0]
    def mix(self,a,b,f,mode='MIX'):
        return self.node('MixRGB',f,a,b,blend_type=mode).outputs[0]
    def split(self,p):return self.node('SeparateXYZ',p).outputs[:]
    def xyz(self,*v):return self.node('CombineXYZ',*v).outputs[0]
    def attr(self,k):return self.node('Attribute',attribute_name=k,label=k).outputs['Fac']
    def noise(self,p,scale,detail=2):
        return self.node('TexNoise',p,None,scale,detail,.56,noise_dimensions='3D').outputs[:2]
    def seed(self,*v):
        n=self.node('TexWhiteNoise',noise_dimensions='3D')
        _put(self.t,n.inputs[0],self.xyz(*v))
        return self.split(n.outputs['Color'])
    def palette(self,source,entries):
        n=self.node('ValToRGB',source)
        n.color_ramp.interpolation='EASE'
        stops=n.color_ramp.elements
        stops.remove(stops[1])
        for i,(x,c) in enumerate(entries):
            e=stops.new(x) if i else stops[0]
            e.position=x
            e.color=_color(c)
        return n.outputs[0]
    def finish(self,*values):
        for s,v in zip(self.o.inputs,values):_put(self.t,s,v)
        for i,n in enumerate(self.t.nodes):
            n.location=(240*(i//8),-360*(i%8))
        return self.t

def _shared(ctx):
    if getattr(ctx,'_hk_finish_groups',None) is None:
        n=_Net('Cladding • year and dusk',[],[('Year',F),('Dusk',F)])
        year,dusk=(n.node('Value').outputs[0] for _ in range(2))
        def update(c):
            t=max(0,min(1,(3-c.alt)/13))
            year.default_value=c.year
            dusk.default_value=t*t*(3-2*t)
        update(ctx)
        if hasattr(ctx,'on_frame'):ctx.on_frame(update)
        ctx._hk_finish_groups=dict(clock=n.finish(year,dusk),patina=_patina())
    return ctx._hk_finish_groups

_surface=[('Colour',C),('Roughness',F)]
_position=('Position',V)

def _patina():
    n=_Net('Finish • weathering and rain',_surface+[_position,('Year',F),('Smooth',F)],
           _surface+[('Ripple',V),('Age',F),('Built',F)])
    col,rough,pos,year,glass=n.inputs
    mul,mad,ramp=n.mul,n.mad,n.ramp
    start=n.attr('start')
    dated=n.fn('GREATER_THAN',start,1750)
    age=n.lerp(.22,ramp(n.sub(year,start),0.,53),dated)
    rain,_=n.noise(n.vmath('MULTIPLY',pos,(1,1,.076)),.94,2.4)
    weather,ripple=n.noise(pos,.112,2.25)
    stain=mul(ramp(rain,.49,.76),mad(age,.48,.085),ramp(weather,.24,.61))
    faded=n.mix(col,'b7ae98',mul(mad(age,.26,.027),mad(glass,-.78,1)))
    col=n.vmath('SCALE',faded,n.sub(mad(weather,.44,.78),stain))
    rough=n.fn('ADD',rough,mad(stain,.22,mad(rain,.12,-.056)),clamp=True)
    ripple=n.vmath('SCALE',n.vmath('SUBTRACT',ripple,(.5,)*3),mad(glass,-.046,.074))
    return n.finish(col,rough,ripple,age,dated)

def _tower(n,height,start):
    return n.mul(n.fn('GREATER_THAN',height,42),n.fn('GREATER_THAN',start,1890))

def _building(n,height,start):
    return n.add(n.mul(n.fn('ROUND',height),137),n.fn('ROUND',start))

def _property(n,building):
    leased,hue,sheen=n.seed(building,173,71)
    light=n.palette(hue,[(0.,'4778db'),(.15,'699ded'),(.24,'73daea'),(.43,'b3e3ff'),
                         (.53,'e9f4ff'),(.72,'ffedc3'),(.83,'ffdb9a'),(1.,'ff9640')])
    return leased,light,sheen

def _existing_windows():
    n=_Net('Windows • modelled lights',[_position,('Original',C)],[('Colour',C),('Gain',F)])
    pos,base=n.inputs
    start,height=n.attr('start'),n.attr('wallheight')
    tower=_tower(n,height,start)
    building=_building(n,height,start)
    leased,col,_=_property(n,building)
    floor=n.fn('FLOOR',n.mul(n.sub(n.split(pos)[2],n.attr('wallbase')),.25))
    opened=n.seed(building,floor,41)[0]
    gain=n.mul(n.mad(n.ramp(leased,.19,.87),.72,.066),n.mad(n.ramp(opened,.15,.57),.78,.15))
    return n.finish(n.mix(base,col,tower),n.lerp(1,gain,tower))

def _facade(city,lights):
    surface=_surface+[('Metallic',F)]
    n=_Net('Elevations • '+('housing and offices' if city else 'landmark curtain wall'),
           surface+[_position]+[(k,F) for k in 'Age Dusk Pitch Glazed Office Bay'.split()],
           surface+[('Radiance',C),('Glass',F)])
    col,rough,metal,pos,age,dusk,pitch,glass,office,bay=n.inputs
    f,mul,mad,add,sub=n.fn,n.mul,n.mad,n.add,n.sub
    ramp,mix,seed,lerp=n.ramp,n.mix,n.seed,n.lerp
    gt=partial(f,'GREATER_THAN')
    cell=partial(f,'FLOOR')
    div=partial(f,'DIVIDE')
    start,z0,height=map(n.attr,('start','wallbase','wallheight'))
    x,y,z=n.split(pos)
    nx,ny,nz=n.split(n.node('NewGeometry').outputs['True Normal'])
    az=f('ABSOLUTE',nz)
    if city:
        roof=n.attr('roofpart')
        along=n.attr('wallcoord')
        building=f('ROUND',n.attr('parcel'))
        allowed=f('LESS_THAN',roof,.5)
        old=f('LESS_THAN',start,1958)
        pitch=add(pitch,mul(old,.28))
        bay=add(bay,mul(old,.16))
        archetype,paint,variation=seed(building,19,7)
        pitch=add(pitch,mad(variation,.27,-.13))
        bay=add(bay,mad(archetype,.38,-.19))
        stories=f('MAXIMUM',1,f('ROUND',div(height,pitch)))
        pitch=lerp(pitch,div(height,stories),ramp(height,4,6))
        col=n.vmath('SCALE',col,mad(paint,.36,.833))
    else:
        along=sub(mul(nx,y),mul(ny,x))
        building=_building(n,height,start)
        allowed=_tower(n,height,start)
    leased,bldg_light,sheen=_property(n,building)
    vertical=ramp(az,.26,.065)
    above=sub(z,z0)
    wall=mul(allowed,vertical,gt(above,.24))
    phi,eta=div(above,pitch),div(along,bay)
    row,column=cell(phi),cell(eta)

    # Seeds stay fixed per suite, pane and floor.
    suite=cell(mul(eta,.49 if city else .34))
    rent,tone,blind=seed(suite,row,building)
    shade,lit,louvre=seed(column,add(row,17),add(building,191))
    trade,maintenance,phase=seed(building,row,41)
    dz=f('FRACT',phi)
    du=f('ABSOLUTE',sub(f('FRACT',eta),.5))
    sill=mad(glass,-.138,.337)
    if city:sill=add(sill,mul(old,.041))
    head=mad(blind,-.118,.919)
    band=mul(ramp(sub(dz,sill),-.024,.024),ramp(sub(head,dz),-.024,.024))
    opening=ramp(sub(mad(glass,.127,.331),du),-.036,.036)
    pane=mul(opening,band,wall)

    # Blend toward mean coverage at long range.
    distance=n.node('CameraData').outputs['View Distance']
    fine=mad(ramp(distance,6500,1350),.71,.29)
    area=mad(glass,.28,.335)
    pane=mad(fine,sub(pane,mul(wall,area)),mul(wall,area))
    joint=f('MAXIMUM',ramp(dz,.081,.035),ramp(du,.459,.492))
    reveals=mul(joint,wall,fine)
    trim=mix('7a7871','8b9ca1',glass)
    col=mix(col,trim,mul(reveals,.73))
    tint=mix('36474a',col,mad(glass,.57,.135))
    tint=n.vmath('SCALE',tint,mul(mad(shade,.42,.7),mad(sheen,.75,.61)))
    tint=mix(tint,'86989b',mul(age,.19))
    repair=mul(gt(maintenance,.875),wall,age,.22)
    col=mix(mix(col,'c4b39c',repair),tint,pane)
    rough=lerp(rough,mad(louvre,.088,mad(sheen,.127,mad(age,.119,.108))),pane)
    metal=lerp(metal,mad(age,-.121,mad(glass,.21,mad(sheen,-.21,.407))),pane)
    if city:
        top=gt(roof,.5)
        plant=gt(roof,1.5)
        def seam(axis):
            return ramp(f('FRACT',mul(axis,.285714)),.023,.003)
        expansion=f('MAXIMUM',seam(x),seam(y))
        deck=mix('85817b','645952',old)
        deck=mix(deck,'4d5a5e',mad(plant,.69,mul(expansion,.3)))
        col=mix(col,deck,mul(top,.76))
        rough=lerp(rough,mad(plant,-.25,.78),top)
        metal=lerp(metal,mul(plant,.26),top)
    emission=(0,0,0,1)
    if lights:
        busy=ramp(leased,.24 if city else .17,.91)
        threshold=sub(.975,mul(busy,mad(office,.138,.375)))
        occ=ramp(sub(rent,threshold),-.057,.063)
        floor_gain=mad(ramp(trade,.28,.72),.943,.057)
        intensity=mad(lit,.79,.234)
        flush=ramp(trade,.919,.968)
        zone=seed(building,cell(mul(row,.333333)),693)[0]
        deck=mul(ramp(zone,.947,.984),mad(office,.68,.32))
        landlord=mad(busy,.86,.14)
        block=mul(f('MAXIMUM',flush,deck),landlord)
        halfblind=mad(ramp(dz,.5,.84),.61,.54)
        level=mul(occ,intensity,floor_gain,halfblind,landlord)
        layer=mul(block,mad(phase,1.25,.41),mad(lit,.37,.71))
        neutral=mix('ffd9a4','c8ecff',tone)
        light=mix(bldg_light,neutral,mad(shade,.26,.04))
        pin=mul(gt(louvre,.972),gt(tone,.66))
        sign=mix('fc5972','54fade',gt(shade,.5))
        light=mix(light,sign,pin)
        edge=mul(ramp(dz,.765,.856),block,.81)
        source=add(add(level,layer),edge)
        level=lerp(mad(busy,.087,.003),source,fine)
        emission=n.vmath('SCALE',light,mul(pane,level,1.24 if city else 1.56,dusk))
    return n.finish(col,rough,metal,emission,pane)

def _group(t,tree,values):
    n=_node(t,'Group',node_tree=tree,label=tree.name,width=216)
    for k,v in (values.items() if isinstance(values,dict) else enumerate(values)):
        _put(t,n.inputs[k],v)
    return n

def _src(s):
    if s.is_linked:return s.links[0].from_socket
    return tuple(s.default_value) if s.type in {'RGBA','VECTOR'} else s.default_value

def decorate(ctx,m,key,g,p,pos):
    t,inputs,shot=m.node_tree,p.inputs,ctx.shot
    groups=_shared(ctx)
    def group(name,x,y,*args):
        n=_group(t,groups[name],args)
        n.location=(x,y)
        return n.outputs

    token=key.lower() if isinstance(key,str) else ''
    city=token.startswith('city:')
    s=token.removeprefix('city:').lstrip('#')
    tower=not city and s in _PANES and shot in ('peak','lion','tst')
    glass=s in _CITY_GLASS if city else tower or s=='glass'
    spill=shot in ('tst','taio','tsing')
    year,dusk=group('clock',-1220,420)
    keys='Base Color','Roughness','Metallic'
    base,rough,metal=(_src(inputs[k]) for k in keys)
    if glass:rough,metal=.253,.38
    elif s in ('stone','brick','concrete'):rough=.77
    elif s=='metal':rough,metal=.328,.64
    elif s=='gold':rough,metal=.31,.82
    col,rough,ripple,age,built=group('patina',-902,160,base,rough,pos,year,float(glass))
    radiance=None
    if city or tower:
        name='city' if city else 'tower'
        if name not in groups:groups[name]=_facade(city,spill or shot=='ngong')
        pitch=(3.85 if glass else 3.02) if city else _PANES[s]
        office=float(glass and s not in _RESIDENTIAL)
        bay=1.49 if office else 2.08 if glass else 2.49
        col,rough,metal,radiance,_=group(name,-610,160,col,rough,metal,pos,age,dusk,
                                        pitch,float(glass),office,bay)
    for k,v in zip(keys,(col,rough,metal)):g.feed(v,inputs[k])

    radius=.103 if city else .041 if tower else .014
    b=_node(t,'Bevel',radius,samples=2,location=(-712,-410))
    v=_node(t,'VectorMath',b.outputs[0],ripple,operation='ADD',location=(-470,-410))
    normal=_node(t,'VectorMath',v.outputs[0],operation='NORMALIZE',location=(-250,-410))
    g.feed(normal.outputs[0],inputs['Normal'])

    if token in ('window','light'):
        glow=g.fn('ADD',.035,g.fn('MULTIPLY',dusk,1.68 if token=='light' else .73))
        if token=='window' and shot=='tst':
            if 'panes' not in groups:groups['panes']=_existing_windows()
            base,gain=group('panes',-535,476,pos,base)
            glow=g.fn('MULTIPLY',glow,gain)
    elif spill:
        street=g.fn('MULTIPLY',dusk,built)
        base=g.mix((0,0,0,1),g.mix(_color('0a131e'),col,.024),street)
        if radiance is not None:base=g.mix(base,radiance,1,'ADD')
        glow=1
        m.cycles.emission_sampling='NONE'
    else:return
    g.feed(base,inputs['Emission Color'])
    g.feed(glow,inputs['Emission Strength'])
