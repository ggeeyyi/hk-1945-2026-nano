"""F-18. Estimated 1945 street fabric. Only the ground shader changes.

Rebuild the data mask from the project root with .venv/bin/python -B
stage3/streets/film.py on the compute node. © OpenStreetMap contributors,
ODbL, see assets/osm/SOURCES.md. Terrain, land and parcel estimates follow
assets/{terrain,coast,city}/SOURCES.md. Named streets are alignment proxies
within pre-war blocks, not surveyed 1945 kerbs or carriageway dimensions.
"""
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
N=4096
PITCH=1.25
X0,Y0=-2112.,-2080.
SPAN=N*PITCH

def bake():
    import csv,json
    import pyarrow as pa
    import pyarrow.parquet as pq
    import shapely
    from scipy import ndimage as nd
    from PIL import Image,ImageDraw
    pa.set_cpu_count(1)
    pa.set_io_thread_count(1)
    D=ROOT/'assets'
    # Cell centres in south to north order.
    x=X0+(np.arange(N)+.5)*PITCH
    y=Y0+(np.arange(N)+.5)*PITCH
    i=np.rint((x+5500)/4).astype(int)
    j=np.rint((y+5500)/4).astype(int)
    dry=(np.load(D/'city/shore-1945.npy')>0)&(np.load(D/'city/first.npy')<=45)
    inland=nd.minimum_filter(dry,size=3)[np.ix_(j,i)]
    def grid(p):
        return ((p-[X0,Y0])/PITCH).astype(int).ravel().tolist()
    img=Image.new('L',(N,N))
    paint=ImageDraw.Draw(img)
    d=np.load(D/'city/data.npz')
    rows=np.flatnonzero((d['start']<=1945)&(d['end']>1945)&(d['land']<=1945))
    ix=d['ix'][rows]
    off,xy=d['offset'],d['xy']
    alt=np.load(D.parent/'stage3/urban/terraces.npz')
    fixes={k:j for j,k in enumerate(alt['keys'])}
    o2,xy2=alt['offset'],alt['xy']
    xpos,ypos,kinds=d['x'],d['y'],d['kind']
    facades=[]
    for k,r in zip(ix,rows):
        ring=xy[off[k]:off[k+1]]
        if kinds[r]>0:
            centre=np.array([xpos[r],ypos[r]])
            if k in fixes:
                j0=fixes[k]
                centre=alt['values'][j0,:2]
                ring=xy2[o2[j0]:o2[j0+1]]
            ring=centre+(ring-centre)*.87
        facades.append(ring)
        paint.polygon(grid(ring),fill=1)
    def rect(x,y,w,h,a):
        a=np.deg2rad(a)
        u=np.array([np.cos(a),np.sin(a)])*w/2
        v=np.array([-np.sin(a),np.cos(a)])*h/2
        paint.polygon(grid(np.array([u+v,u-v,-u-v,-u+v])+[x,y]),fill=1)
    coeff=np.load(ROOT/'tools/stage1/xy.npy')
    for area in ('central','east','kowloon'):
        with (D/area/'clear.csv').open(encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):
                if float(row['start'] or 0)>1945 or float(row['end'] or 9999)<=1945:continue
                u,v=float(row['lon'])-114.15,float(row['lat'])-22.3
                centre=np.array([u**i*v**j for i in range(5) for j in range(5-i)])@coeff
                rect(*centre,float(row['width']),float(row['depth']),float(row['deg']))
    for q in json.loads((D/'east/historic.json').read_text()).values():
        if q['start']<=1945<(q['end'] or 9999):rect(q['x'],q['y'],q['w'],q['d'],q['a'])
    built=np.asarray(img)>0
    gap=nd.distance_transform_edt(~built).astype('f')*PITCH
    # F-18. The 1947 HD30 street plan identifies these Central alignments.
    # Follow the mapped road axes on the same HK80 grid as the parcels.
    # No distance ridges: those followed setback irregularities and created
    # meanders in open ground. Minor gaps use straight, wall-parallel strips.
    main=set('皇后大道中 皇后大道西 皇后大道東 德輔道中 德輔道西 畢打街 彌敦道 廣東道 佐敦道 軒尼詩道 莊士敦道 干諾道中 干諾道西'.split())
    other=set('荷李活道 堅道 羅便臣道 般咸道 干德道 薄扶林道 柏道 堅尼地道 亞畢諾道 上亞厘畢道 下亞厘畢道 文咸東街 文咸西街 威靈頓街 擺花街 士丹利街 士丹頓街 雲咸街 花園道 雪廠街 德己立街 水坑口街 域多利皇后街 必列者士街 樂古道 西洋菜南街 上海街 廟街 加拿分道 漢口道 梳士巴利道 海防道 窩打老道 柯士甸道 永樂街 文華里 蘇杭街 林士街 租庇利街 摩利臣街 禧利街 卑利街 歌賦街 些利街 伊利近街 砵典乍街 奧卑利街 中和里 利源東街 利源西街 嘉咸街 閣麟街 機利文街 機利文新街 急庇利街 鴨巴甸街 擺花街 結志街 銀行街 遮打道 美利道 些利街 史丹頓街 駱克道 衛城道 西摩道 舊山頂道'.split())
    tags=pq.read_table(D/'osm/roads_tags.parquet',use_threads=False)
    roads=pq.read_table(D/'osm/roads.parquet',use_threads=False)
    names=np.array([s.split(' ')[0] for s in tags['name'].to_pylist()])
    types=roads['highway'].to_numpy()
    ok=np.isin(names,list(main|other))&np.isin(types,['primary','secondary','tertiary','residential','unclassified','living_street','steps','pedestrian','footway'])
    for key,values in [('bridge',['','no']),('tunnel',['','no']),('indoor',['','no']),('layer',['','0']),('location',['','surface'])]:
        ok&=np.isin(tags[key].to_numpy(),values)
    dates=tags['start_date'].to_pylist()
    S=3
    ways=Image.new('L',(N*S,N*S))
    draw=ImageDraw.Draw(ways)
    def line(p,width,intensity):
        a=np.rint((p-[X0,Y0])*S/PITCH).astype(int).ravel().tolist()
        draw.line(a,fill=intensity,width=round(width*S/PITCH),joint='curve')
    paths=[]
    for k in np.flatnonzero(ok):
        if dates[k] and (not dates[k][:4].isdigit() or int(dates[k][:4])>1945):continue
        path=shapely.get_coordinates(shapely.from_wkb(roads['geometry'][int(k)].as_py()))-[835000,817000]
        if np.any((path.max(axis=0)<[X0,Y0])|(path.min(axis=0)>[X0+SPAN,Y0+SPAN])):continue
        width=3.2 if types[k] in ['steps','footway'] else (12.5 if names[k] in main else 7.35)
        paths.append((path,width))
        line(path,width,255)
    count=len(paths)
    def sat(a):return np.clip(a,0,1)
    # Lay each short passage in a straight line in the clear strip parallel
    # to a real frontage. Require buildings on either side of its centre and
    # sufficient length. Limit the test to the close Island blocks.
    primary=np.asarray(ways.resize((N,N),Image.Resampling.BOX))
    near_road=nd.distance_transform_edt(primary==0)*PITCH
    def sample(a,q):
        ij=((q-[X0,Y0])/PITCH).astype(int)
        return a[ij[...,1],ij[...,0]]
    starts=np.concatenate([f for f in facades])
    tails=np.concatenate([np.roll(f,-1,axis=0) for f in facades])
    lengths=np.linalg.norm(tails-starts,axis=1)
    valid=(lengths>=7)&(starts[:,1]<-300)&(starts[:,1]>-1910)&(starts[:,0]>-1930)&(starts[:,0]<640)
    mid=(starts[valid]+tails[valid])/2
    u=(tails[valid]-starts[valid])/lengths[valid,None]
    norm=np.stack((u[:,1],-u[:,0]),axis=1)
    along=np.arange(-28,29,2.)
    chosen=[]
    for setback in [4.65,6.4]:
        axis=mid+norm*setback
        test=axis[:,None,:]+along[None,:,None]*u[:,None,:]
        open_path=sample(gap,test)>=2.2
        other_side=sample(gap,test+norm[:,None,:]*6.0)<=3.8
        origins=np.flatnonzero(open_path[:,14]&(sample(near_road,axis)>5.5))
        for row in origins:
            a=b=14
            while a>0 and open_path[row,a-1]:a-=1
            while b<28 and open_path[row,b+1]:b+=1
            if b-a<12 or np.sum(other_side[row,a:b+1])<6:continue
            chosen.append((b-a,row,test[row,[a,b]],test[row,a:b+1]))
    registered=np.zeros((N,N),'u1')
    lane_count=0
    for length,row,seg,points in sorted(chosen,key=lambda v:-v[0]):
        if np.mean(sample(registered,points))>.17:continue
        line(seg,3.75,172)
        lane_count+=1
        # Do not stack a second parallel band along the opposite front.
        xy=((points-[X0,Y0])/PITCH).astype('i')
        for i0,j0 in xy:registered[j0-5:j0+6,i0-5:i0+6]=1
    for path,width in paths:line(path,width,255)
    lane=np.asarray(ways.resize((N,N),Image.Resampling.LANCZOS),dtype='f')/255.
    lane=nd.gaussian_filter(lane,.37)*sat((110-gap)/32)
    lane[built]=0
    # The G and B channels affect wall contact and continuous district-scale
    # yard coverage only. Neither is used to outline the road edges.
    contact=nd.gaussian_filter(np.exp(-gap*.43),.45)
    influence=nd.gaussian_filter(sat((21-gap)/15),2.4)
    print('wall-aligned lanes',lane_count)
    # Fade the mask at the outer crop, including any crossing corridors.
    fade=sat(np.minimum(np.arange(N),np.arange(N)[::-1])/88).astype('f')
    mask=np.stack([lane,contact,influence],axis=2)
    mask*=((inland*fade[:,None])*fade[None,:])[:,:,None]
    out=np.rint(mask*255).astype('u1')
    assert not np.any(out[~dry[np.ix_(j,i)]])
    assert not np.any(out[:,:,0][built])
    assert not np.any(out[[0,-1],:]) and not np.any(out[:,[0,-1]])
    Image.fromarray(out[::-1]).save(HERE/'blocks.png',compress_level=4)
    print('1945 proxy parcels',len(ix),'named candidate segments',count,'water pixels',np.count_nonzero(out[~inland]))
    for name,a in [('all',out),('Central',out[480:1200,500:1560])]:
        print(name,'road/contact/block pixels > 127',np.sum(a>127,axis=(0,1)))

if __name__=='__main__':bake()

def ground(ctx,g,base,pos,h,years):
    """Cold basalt paving against dusty yards, then return to the shared surface."""
    from timing import frame_year
    if ctx.shot!='peak' or frame_year(ctx.begin)>=1985:return base
    import bpy
    from look import rgb
    def blend(x,lo,hi):
        m=g.node('MapRange')
        m.interpolation_type='SMOOTHSTEP'
        m.clamp=True
        g.feed(x,m.inputs[0])
        m.inputs[1].default_value=lo
        m.inputs[2].default_value=hi
        return m.outputs[0]
    def product(x,y):
        return g.fn('MULTIPLY',x,y)
    def inv(x):
        return g.fn('SUBTRACT',1.,x)
    def separate(x):
        t=g.node('SeparateXYZ')
        g.feed(x,t.inputs[0])
        return t.outputs[:3]
    off=g.node('VectorMath')
    off.operation='ADD'
    g.feed(pos,off.inputs[0])
    off.inputs[1].default_value=(-X0,-Y0,0)
    uv=g.node('VectorMath')
    uv.operation='SCALE'
    g.feed(off.outputs[0],uv.inputs[0])
    uv.inputs['Scale'].default_value=1./SPAN
    tex=g.node('TexImage')
    tex.label='1945 · carriageways / contact / courtyards'
    tex.image=bpy.data.images.load(str(HERE/'blocks.png'),check_existing=True)
    tex.image.colorspace_settings.name='Non-Color'
    tex.extension='CLIP'
    tex.interpolation='Linear'
    g.feed(uv.outputs[0],tex.inputs[0])
    lane,contact,urban=separate(tex.outputs[0])
    # Slope and exposure control scrub, bare earth and exposed bedrock.
    _,north,up=separate(g.node('NewGeometry').outputs['Normal'])
    patch=g.noise(pos,.026,4,.59)
    grain=g.noise(pos,.33,2,.64)
    detail=g.fn('ADD',product(.70,patch),product(.30,grain))
    soil=g.ramp(detail,[(.23,'44372f'),(.41,'614937'),(.56,'786045'),(.75,'998263')])
    scrub=g.ramp(detail,[(.23,'1f3321'),(.42,'34452b'),(.53,'495d31'),(.70,'768341')])
    # Low scrub follows drainages, with smaller breaks where bedrock is exposed.
    cover=g.noise(pos,.012,3,.56)
    vein=g.noise(pos,.084,3,.53)
    stonegrain=g.fn('ADD',product(.66,vein),product(.34,grain))
    rock=g.ramp(stonegrain,[(.31,'302d28'),(.46,'51483d'),(.55,'675b4c'),(.68,'8b7962')])
    bank=g.fn('ADD',up,product(g.fn('SUBTRACT',vein,.5),.28))
    exposed=blend(bank,.70,.88)
    sheltered=g.fn('ADD',cover,product(north,.14))
    earth=g.mix(soil,scrub,blend(sheltered,.29,.51))
    natural=g.mix(rock,earth,exposed)
    # A quiet, fairly even masonry apron. Keep the road visible where
    # it crosses sloping blocks, without a pale stripe around the carriageway.
    paving=g.ramp(detail,[(.28,'494741'),(.5,'625d57'),(.78,'796f5e')])
    asphalt=g.ramp(detail,[(.30,'22252a'),(.50,'303337'),(.71,'454647')])
    flat=blend(up,.79,.958)
    yards=g.mix(natural,paving,product(flat,blend(urban,.14,.82)))
    trail=product(blend(up,.61,.82),blend(lane,.18,.79))
    # A narrow drainage channel just inside the paved surface.
    gutter=product(blend(lane,.42,.65),inv(blend(lane,.70,.98)))
    asphalt=g.mix(asphalt,rgb('1a1c20'),product(.58,gutter))
    surface=g.mix(yards,asphalt,trail)
    occlusion=product(inv(blend(years,10.,29.)),blend(contact,.05,.97))
    roads=g.mix(surface,rgb('26201b'),product(.34,occlusion),'MULTIPLY')
    # No animation before 1955. Continuous fade to zero at 1985, independent
    # of chunk boundaries. Preserve existing high mountain and sea treatments.
    relief=product(blend(h,1.65,3.35),inv(blend(h,135.,255.)))
    age=inv(blend(years,10.,40.))
    ctx.stats['street_mask']='1945 inferred'
    return g.mix(base,roads,product(relief,age))
