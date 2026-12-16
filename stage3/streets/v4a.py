"""F-13. Estimated 1945 street fabric. Only the ground shader changes.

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
    ix=np.unique(d['ix'][(d['start']<=1945)&(d['end']>1945)&(d['land']<=1945)])
    off,xy=d['offset'],d['xy']
    for k in ix:paint.polygon(grid(xy[off[k]:off[k+1]]),fill=1)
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
    # The centre of a passage has opposing wall normals. A smooth field keeps
    # narrow alleys continuous, while isolated exterior corners drop out.
    field=nd.gaussian_filter(np.minimum(gap,22),1.2)
    dy,dx=np.gradient(field)
    ridge=(dx*dx+dy*dy<.54)&(gap>=2.5)&(gap<14)
    width=nd.maximum_filter(ridge,size=3)
    alley=nd.gaussian_filter(width.astype('f'),.7)
    del field,dy,dx,ridge,width
    # Only named historical corridors. Modern highway classes, ramps, elevated
    # links, subways and all uncorroborated routes are excluded.
    main=set('皇后大道中 皇后大道西 皇后大道東 德輔道中 德輔道西 畢打街 彌敦道 廣東道 佐敦道 軒尼詩道 莊士敦道'.split())
    other=set('荷李活道 堅道 羅便臣道 般咸道 干德道 薄扶林道 柏道 堅尼地道 亞畢諾道 上亞厘畢道 下亞厘畢道 文咸東街 文咸西街 威靈頓街 擺花街 士丹利街 士丹頓街 雲咸街 花園道 雪廠街 德己立街 水坑口街 域多利皇后街 必列者士街 樂古道 西洋菜南街 上海街 廟街 加拿分道 漢口道 梳士巴利道 海防道 窩打老道 柯士甸道'.split())
    tags=pq.read_table(D/'osm/roads_tags.parquet',use_threads=False)
    roads=pq.read_table(D/'osm/roads.parquet',use_threads=False)
    names=np.array([s.split(' ')[0] for s in tags['name'].to_pylist()])
    ok=np.isin(names,list(main|other))&np.isin(roads['highway'].to_numpy(),['primary','secondary','tertiary','residential','unclassified','living_street'])
    for key,values in [('bridge',['','no']),('tunnel',['','no']),('indoor',['','no']),('layer',['','0']),('location',['','surface'])]:
        ok&=np.isin(tags[key].to_numpy(),values)
    dates=tags['start_date'].to_pylist()
    ways=Image.new('L',(N,N))
    draw=ImageDraw.Draw(ways)
    count=0
    for k in np.flatnonzero(ok):
        if dates[k] and (not dates[k][:4].isdigit() or int(dates[k][:4])>1945):continue
        path=shapely.get_coordinates(shapely.from_wkb(roads['geometry'][int(k)].as_py()))-[835000,817000]
        if np.any((path.max(axis=0)<[X0,Y0])|(path.min(axis=0)>[X0+SPAN,Y0+SPAN])):continue
        draw.line(grid(path),fill=1,width=8 if names[k] in main else 5,joint='curve')
        count+=1
    def sat(a):return np.clip(a,0,1)
    corridor=nd.gaussian_filter(np.asarray(ways,dtype='f'),.52)*sat((61-gap)/20)
    clear=sat((gap-.5)/1.45)
    lane=np.maximum(corridor,alley*.74)*clear
    # Court aprons, stone pavements along walls, slightly brighter kerbs.
    edge=nd.maximum_filter(lane,size=5)-lane
    apron=np.maximum(edge,sat((4.7-gap)/2.8))
    influence=nd.gaussian_filter(sat((53-gap)/47),6.5)
    # Fade the mask at the outer crop, including any crossing corridors.
    fade=sat(np.minimum(np.arange(N),np.arange(N)[::-1])/88).astype('f')
    mask=np.stack([lane,apron,influence],axis=2)
    mask*=((inland*fade[:,None])*fade[None,:])[:,:,None]
    out=np.rint(mask*255).astype('u1')
    assert not np.any(out[~dry[np.ix_(j,i)]])
    assert not np.any(out[:,:,0][built])
    assert not np.any(out[[0,-1],:]) and not np.any(out[:,[0,-1]])
    Image.fromarray(out[::-1]).save(HERE/'blocks.png',compress_level=4)
    print('1945 proxy parcels',len(ix),'named candidate segments',count,'water pixels',np.count_nonzero(out[~inland]))
    for name,a in [('all',out),('Central',out[480:1200,500:1560])]:
        print(name,'road/edge/block pixels > 127',np.sum(a>127,axis=(0,1)))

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
    tex.label='1945 · carriageways / kerbs / block density'
    tex.image=bpy.data.images.load(str(HERE/'blocks.png'),check_existing=True)
    tex.image.colorspace_settings.name='Non-Color'
    tex.extension='CLIP'
    tex.interpolation='Linear'
    g.feed(uv.outputs[0],tex.inputs[0])
    lane,apron,urban=separate(tex.outputs[0])
    # Slope and exposure control scrub, bare earth and exposed bedrock.
    _,north,up=separate(g.node('NewGeometry').outputs['Normal'])
    patch=g.noise(pos,.026,4,.59)
    grain=g.noise(pos,.33,2,.64)
    detail=g.fn('ADD',product(.70,patch),product(.30,grain))
    soil=g.ramp(detail,[(.23,'625042'),(.41,'826a52'),(.56,'95805f'),(.75,'bcac86')])
    scrub=g.ramp(detail,[(.23,'263d27'),(.42,'425330'),(.53,'676d37'),(.70,'909351')])
    rock=g.mix(rgb('413c36'),rgb('8b8274'),grain)
    exposed=blend(up,.64,.86)
    sheltered=g.fn('ADD',patch,product(north,.19))
    earth=g.mix(soil,scrub,blend(sheltered,.34,.59))
    natural=g.mix(rock,earth,exposed)
    # Mottled mortar courtyards, stone edging and a darker road bed. Preserve
    # a visible path across neighbouring parcels without painting rock faces.
    paving=g.ramp(detail,[(.30,'625d55'),(.47,'86827a'),(.62,'a19887'),(.77,'b6a387')])
    stone=g.mix(rgb('786e60'),rgb('c4bdad'),grain)
    asphalt=g.ramp(detail,[(.30,'282928'),(.50,'3d4141'),(.71,'595952')])
    flat=blend(up,.825,.976)
    yards=g.mix(natural,paving,product(flat,blend(urban,.08,.72)))
    verges=g.mix(yards,stone,product(flat,apron))
    roads=g.mix(verges,asphalt,product(flat,blend(lane,.08,.80)))
    # No animation before 1955. Continuous fade to zero at 1985, independent
    # of chunk boundaries. Preserve existing high mountain and sea treatments.
    relief=product(blend(h,1.65,3.35),inv(blend(h,135.,255.)))
    age=inv(blend(years,10.,40.))
    ctx.stats['street_mask']='1945 inferred'
    return g.mix(base,roads,product(relief,age))
