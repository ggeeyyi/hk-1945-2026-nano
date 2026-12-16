"""Peak daylight facades, estimated from building age, height and colour."""
from functools import partial
from stage2.cladding import film as base
from stage2.cladding.film import F,V,C,_group


def _day(city):
    n=base._Net('Peak • '+('streets' if city else 'landmarks'),
        base._surface+[base._position,('Age',F),('Bevel',V),('Ripple',V),('Pitch',F),('Office',F)],
        [('Base Color',C),('Roughness',F),('Metallic',F),('Coat Weight',F),('Coat Roughness',F),('Normal',V)])
    col,rough,pos,age,bevel,ripple,pitch,tinted=n.inputs
    f,mul,add,sub,mad=n.fn,n.mul,n.add,n.sub,n.mad
    mix,ramp,lerp,seed=n.mix,n.ramp,n.lerp,n.seed
    rnd,lt,div,absolute,floor,fract=(partial(f,k) for k in
        'ROUND LESS_THAN DIVIDE ABSOLUTE FLOOR FRACT'.split())
    scale=partial(n.vmath,'SCALE')

    def palette(x,colors,*stops):
        return n.palette(x,zip((0,*stops,1),colors.split(),strict=True))

    height,start=n.attr('wallheight'),n.attr('start')
    x,y,z=n.split(pos)
    nx,ny,nz=n.split(n.node('NewGeometry').outputs['True Normal'])
    above=sub(z,n.attr('wallbase'))
    detail=ramp(n.node('CameraData').outputs['View Distance'],4000,1100)
    if city:
        block=rnd(n.attr('parcel'))
        along,roof=n.attr('wallcoord'),n.attr('roofpart')
        allowed=mul(lt(roof,.5),ramp(absolute(nz),.82,.33))
    else:
        block=mad(rnd(height),137,rnd(start))
        along=sub(mul(nx,y),mul(ny,x))
        allowed=base._tower(n,height,start)
    wall=mul(allowed,ramp(absolute(nz),.3,.075),ramp(above,.16,.48))
    style,paint,depth=seed(block,rnd(height),rnd(start))
    finish,ratio,facing=seed(block,211,rnd(height))
    office=mul(tinted,ramp(ratio,.32,.88)) if city else tinted
    plain=sub(1,office)
    if city:
        # Fit whole storeys, allowing taller floors in industrial blocks.
        old=mul(plain,lt(start,1958))
        works=mul(sub(plain,old),lt(height,65),lt(start,1993),f('GREATER_THAN',style,.64))
        pitch=sub(pitch,mul(sub(tinted,office),.72))
        pitch=add(add(pitch,mul(old,.46)),mad(works,.93,mad(depth,.28,-.14)))
        count=f('MAXIMUM',1,rnd(div(height,pitch)))
        pitch=lerp(pitch,div(height,count),ramp(height,4,7))
        bay=lerp(lerp(mad(depth,1.12,2.08),1.62,works),mad(style,.58,1.24),office)
        plaster=palette(paint,'90796b cac3a6 8da6a0 ceab90 adb4bd e3daaf',.19,.4,.59,.8)
        col=scale(mix(col,plaster,mul(.44,plain)),mad(depth,.39,.71))
        tile=palette(facing,'85644f b38d75 9f998a 667369 425360',.27,.53,.75)
        col=mix(col,tile,mul(tinted,mad(office,-.45,.84)))

        # Roof seams follow the eaves.
        decks=palette(style,'444544 605c56 818683 6e635a 999382 545d60',.28,.46,.67,.8)
        clay=palette(finish,'453d39 724837 94654e 524f4e 71695c',.3,.57,.8)
        deck=mix(decks,clay,old)
        across=mad(n.attr('deck_course'),lerp(mad(facing,.136,.31),mad(facing,.15,.78),old),finish)
        joints=ramp(absolute(sub(fract(add(across,.5)),.5)),.082,.006)
        wet=mul(ramp(n.noise(pos,.211,3)[0],.46,.73),mad(age,.52,.33))
        loss=add(mul(joints,.13,detail),mul(wet,.31))
        deck=scale(deck,mad(loss,-.94,.918))
        deck=scale(deck,mad(f('GREATER_THAN',roof,1.5),-.21,1))
        col=mix(deck,col,allowed)
        rough=lerp(mad(wet,-.42,.86),lerp(.72,rough,office),allowed)
    else:
        bay=lerp(2.25,1.5,office)
        old=works=0

    ribbon=add(office,works)
    home=sub(1,ribbon)
    u,v=div(along,bay),div(above,pitch)
    i,j=floor(u),floor(v)
    a,b=sub(fract(u),.5),sub(fract(v),.54)
    dx,dy=absolute(a),absolute(b)
    riser,span,_=seed(i,block,51)
    tenant,tint,drop=seed(floor(mul(u,.36)),j,block)
    pane,slope,lean=seed(i,j,add(block,121))
    course=seed(block,j,101)[0]
    width=lerp(mad(span,.116,mad(style,.08,.247)),mad(facing,.068,.418),ribbon)
    half=lerp(mad(old,.079,mad(depth,.078,.222)),mad(office,mad(finish,.112,.061),.265),ribbon)
    width=mad(mul(home,lt(riser,.167)),-.184,width)
    tx=ramp(sub(width,dx),-.026,.034)
    ty=ramp(sub(half,dy),-.022,.028)
    aperture=mul(tx,ty)
    glass=mul(wall,lerp(mul(width,half,3.78),aperture,detail))

    tile=palette(depth,'586765 925d46 476975 ae9265',.32,.61)
    col=mix(col,tile,mul(wall,home,lt(riser,.303),.58))
    shadow=mul(ramp(b,.21,.428),ramp(b,.47,.425))
    run=mul(tx,ramp(b,-.12,-.34),age,mad(riser,.29,.06))
    shade=mul(wall,detail,add(mul(shadow,mad(ribbon,-.17,.53)),run))
    col=scale(col,sub(1,shade))

    stock=palette(style,'355864 7b979b 42617b 425350 886b57',.24,.58,.82)
    stock=mix(stock,col,.34 if city else .62)
    if city:
        bronze=palette(facing,'846e5d 716552 3c4945 476474',.38,.6)
        stock=mix(stock,bronze,mul(tinted,.65))
    cloth=palette(tint,'9d775b e3c795 c5cec9 7292a1',.38,.61)
    blinds=mul(lt(tenant,mad(office,-.135,.27)),ramp(add(b,mad(drop,.68,-.28)),-.04,.02))
    interior=mix(stock,cloth,mul(blinds,mad(pane,.31,.45)))
    lit=mad(tenant,.32,mad(pane,.16,mad(course,.23,.29)))
    gain=mad(lt(tenant,.19),-.19,lit)
    interior=scale(interior,lerp(.68,gain,detail))
    reveal=mul(ramp(sub(half,dy),.079,.014),ramp(b,-.04,.03),detail)
    interior=scale(interior,mad(reveal,-.46,1))
    sill=mul(wall,detail,tx,ramp(absolute(add(b,add(half,.04))),.038,.01))
    col=mix(col,'bcb7a5',mul(sill,mad(tinted,-.43,.54)))
    col=mix(col,interior,glass)

    tilt=add(mad(slope,.026,-.013),mul(a,.018))
    lift=add(mad(lean,.024,-.012),mul(b,.024))
    relief=n.xyz(mul(ny,tilt,-1),mul(nx,tilt),lift)
    offset=n.vmath('ADD',ripple,scale(relief,mul(glass,detail)))
    normal=n.vmath('NORMALIZE',n.vmath('ADD',bevel,offset))
    dust=mad(finish,.096,mad(age,.048,mad(pane,.024,.034)))
    metal=mul(glass,mad(tinted,.41,.25),mad(blinds,-.64,1))
    coat=mul(glass,mad(tinted,.17,.83))
    return n.finish(col,lerp(rough,add(dust,.025),glass),metal,coat,dust,normal)


def decorate(ctx,m,key,g,p,pos):
    token=key.lower() if isinstance(key,str) else ''
    city=token.startswith('city:')
    s=token.removeprefix('city:').lstrip('#')
    if ctx.shot!='peak' or not (city or s in base._PANES):
        return base.decorate(ctx,m,key,g,p,pos)
    groups=base._shared(ctx)
    name='peak_streets' if city else 'peak_landmarks'
    if name not in groups:
        groups[name]=_day(city)
    office=float(s in base._CITY_GLASS if city else s not in base._RESIDENTIAL)
    pitch=(3.84 if office else 3.04) if city else base._PANES[s]
    t,inputs=m.node_tree,p.inputs

    def group(k,x,y,args=()):
        node=_group(t,groups[k],args)
        node.location=(x,y)
        return node.outputs

    year,_=group('clock',-1200,310)
    col,rough,ripple,age,_=group('patina',-920,220,
        (base._src(inputs['Base Color']),.245 if office else .75,pos,year,office))
    bevel=base._node(t,'Bevel',.103 if city else .041,samples=2,location=(-815,-276))
    facade=group(name,-490,265,dict(Colour=col,Age=age,Roughness=rough,Ripple=ripple,
        Position=pos,Bevel=bevel.outputs[0],Pitch=pitch,Office=office))
    for out in facade:
        g.feed(out,inputs[out.name])
    g.feed(facade['Normal'],inputs['Coat Normal'])
    g.feed(1.78,inputs['Coat IOR'])
