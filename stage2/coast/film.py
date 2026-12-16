"""Continuous Victoria Harbour shoreline. The 4 m dates are baked by bake.py."""
from pathlib import Path
import copy
import math
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FILL=0.34
LEVEL=0.38
BED=-0.9


def _berths(ctx,X,Y,arrival,Z):
    # The historical gallery was water-facing. Keep a small water pocket until
    # the pier is removed. The Queen's Pier rear stone apron ends at v=-18.5.
    berths=[(114.1618,22.283058,37.,-13.,1954,2008,50.),
            (114.160609,22.283557,29.,-32.,1957,2006,57.),
            (114.16025,22.28238,16.,-41.,1945,1955,41.),
            (114.159189,22.282437,26.,-38.,1945,1958,54.)]
    a=math.radians(-16.)
    co,si=math.cos(a),math.sin(a)
    for lon,lat,w,lip,year,end,outer in berths:
        x,y=ctx.xy(lon,lat)
        index=np.flatnonzero((abs(X-x)<95)&(abs(Y-y)<100))
        dx,dy=X.flat[index]-x,Y.flat[index]-y
        u=co*dx+si*dy
        v=-si*dx+co*dy
        inside=(abs(u)<w/2+13)&(v>lip-35)&(v<outer)&(arrival.flat[index]<=2026)
        q=index[inside]
        b=v[inside]-lip
        date=arrival.flat[q]
        # Advance from the rear as the ferry approaches open. Later, expose
        # the berth itself only after the old structure has closed.
        after=end+.36+np.clip(b/(outer-lip),0,1)*.58
        before=year-.14+np.minimum(b,0)*.009
        arrival.flat[q]=np.where(b>0,np.maximum(date,after),np.minimum(date,before))
        Z.flat[q]=np.clip(Z.flat[q],3.45,3.5)


def _he08(X,Y,arrival):
    """HE08-1970. Local timing only. Do not change any modern-water cells."""
    k=np.flatnonzero((X>3150)&(X<5420)&(Y>1150)&(Y<3660)&(arrival<=2026))
    x,y=X.flat[k],Y.flat[k]
    c,s=math.cos(math.radians(43.85)),math.sin(math.radians(43.85))
    u=(x-2856)*c-(y-3724)*s
    v=(x-2856)*s+(y-3724)*c
    t=arrival.flat[k]
    # NE seawall is about 143 m from the axis. Leave the west channel
    # between the runway and the old apron until the 1970s enlargement.
    apron=(u>328)&(v>143)&(x<3820)&(y<3640-.31*np.maximum(x-3500,0))
    r=np.clip((x-3180+.62*(3650-y))/855,0,1)
    t[apron]=np.maximum(t[apron],1971.0+4.6*r[apron])
    # 1970 end bund projects 2686 m along the axis. Retain the 2529 m
    # paved length. The second extension still finishes by 1974.
    end=(u>2624)&(u<3580)&(v>=-130)&(v<=144)&(t<1974.01)
    first=1958.-(2686-u)/1618.
    later=1970.9+3.1*(u-2686)/(3580-2686)
    t[end]=np.where(u[end]<=2686,first[end],later[end])
    arrival.flat[k]=t


def _protect_parcels(X,Y,z,dates,ctx):
    """Restore narrow quays missed by the horizon mesh, never a blanket buffer.

    Only use centres that already have land in the validated 4m survey. Pick
    the minimum number of vertices, in order of contribution at that centre.
    The much coarser geometry near the horizon can exceed 60m between points.
    """
    x,y=X[0],Y[:,0]
    with np.load(ROOT/'assets/city/data.npz') as d:
        cx,cy=d['x'].astype('d'),d['y'].astype('d')
        year=np.maximum(1945,d['start']).astype('d')
        land=d['land']
    keep=(cx>x[0])&(cx<x[-1])&(cy>y[0])&(cy<y[-1])&(land<=year)&(land<=2026)
    # Match the locked peak frustum. Do not broaden the land behind the camera.
    s,c=math.sin(math.radians(58.2)),math.cos(math.radians(58.2))
    forward=(cx+1830.42)*s+(cy+1521.283)*c
    cross=(cx+1830.42)*c-(cy+1521.283)*s
    k=keep&(forward>0)&(abs(cross)<forward*.72)
    cx,cy,year,land=cx[k],cy[k],year[k],land[k]
    i=x.searchsorted(cx)-1
    j=y.searchsorted(cy)-1
    u=(cx-x[i])/(x[i+1]-x[i])
    v=(cy-y[j])/(y[j+1]-y[j])
    idx=(j*len(x)+i)[:,None]+np.array([0,1,len(x),len(x)+1])
    w=np.column_stack(((1-u)*(1-v),u*(1-v),(1-u)*v,u*v))
    # A mesh quad is split into two triangles at render time. Satisfy both
    # diagonal choices to avoid changing the result as a sloped quad settles.
    w0=np.column_stack((1-np.maximum(u,v),np.maximum(u-v,0),np.maximum(v-u,0),np.minimum(u,v)))
    w1=np.column_stack((np.maximum(1-u-v,0),np.minimum(u,1-v),np.minimum(v,1-u),np.maximum(u+v-1,0)))
    a=dates.ravel()
    h=z.ravel()
    def dry(ii,t):
        f=np.clip((t-a[ii])/FILL+1,0,1)
        return BED+(np.minimum(6.5,h[ii])-BED)*f*f*(3-2*f)
    lev=dry(idx,year[:,None])
    sample=(w*lev).sum(axis=1)
    errors=np.flatnonzero(np.minimum((w0*lev).sum(axis=1),(w1*lev).sum(axis=1))<ctx.sea)
    changes={}
    for q in errors[np.argsort(year[errors],kind='stable')]:
        corners=idx[q]
        for weights in (w0[q],w1[q]):
            for col in np.argsort(-weights,kind='stable'):
                lev=dry(corners,year[q])
                if lev@weights>=ctx.sea+.06:break
                p=corners[col]
                if weights[col]<=0 or lev[col]>ctx.sea:continue
                # Only the vertex that would improve this interpolation is touched.
                # Keep a low lip even for a steep original shoreline.
                if p not in changes:changes[p]=(float(h[p]),float(a[p]))
                if h[p]<=ctx.sea:
                    needed=lev[col]+(ctx.sea+.24-lev@weights)/max(.001,weights[col])
                    h[p]=np.clip(needed,2.05,3.45)
                a[p]=min(a[p],float(land[q]))
    # The two narrow North Point piers fall entirely between the columns of
    # the terrain mesh. A low ridge keeps each head attached to its own quay.
    for cx,cy,end in ((3662.,215.,1969.),(3770.,245.,1971.)):
        col=int(abs(x-cx).argmin())
        if abs(x[col]-cx)>6:continue
        for row in np.flatnonzero((y>151.)&(y<cy-3)):
            p=row*len(x)+col
            if h[p]>ctx.sea:continue
            changes[p]=(float(h[p]),float(a[p]))
            h[p]=1.67
            a[p]=end-(cy-y[row])*.09
    if hasattr(ctx,'stats'):
        ctx.stats['coast_parcels_recovered']=int((sample<ctx.sea).sum())
        ctx.stats['coast_triangle_risk']=int(len(errors))
        ctx.stats['coast_parcel_vertices']=int(len(changes))
        ctx.stats['coast_quay_vertices']=int(sum(v[0]<ctx.sea for v in changes.values()))


def _ground(ctx,X,Y,z,mods):
    """Sample only actual module state transitions, storing sparse per-point deltas."""
    terrain=[m for m in mods if hasattr(m,'terrain')]
    if not terrain:return z,[]
    proxy=copy.copy(ctx)
    proxy.year=1945.
    raw=z.copy()
    for mod in terrain:
        z=mod.terrain(proxy,X,Y,z)
    # In peak, only the two contracted hooks have year-varying footprints.
    region=((X>=320)&(X<660)&(Y>80)&(Y<285))|((X>2460)&(X<5600)&(Y>1160)&(Y<5350))
    idx=np.flatnonzero(region)
    x,y=X.flat[idx],Y.flat[idx]
    events={1989.}
    for m in terrain:
        for entry in getattr(m,'CLEAR',()):
            for a in entry[-2:]:
                if a and float(a)>1945:events.add(float(a))
    initial=z.flat[idx]
    slots=[]
    count=np.zeros(len(idx),dtype='i')
    for a in sorted(events):
        proxy.year=a
        cur=raw.flat[idx]
        for mod in terrain:
            cur=mod.terrain(proxy,x,y,cur)
        delta=cur-initial
        active=abs(delta)>1.e-5
        if active.any():
            for i in range(1+int(count[active].max())):
                ii=active&(count==i)
                if not ii.any():continue
                if i==len(slots):slots.append(np.zeros((X.size,3),dtype='f'))
                q=idx[ii]
                slots[i][q,0]=a
                slots[i][q,1]=delta[ii]
            count[active]+=1
        initial=cur
    return z,slots


def prepare(ctx,X,Y,z,modern_water,mods):
    """Return full potential terrain plus a function attaching the time field to ob."""
    X,Y=np.broadcast_arrays(X,Y)
    z=np.array(z,dtype='f',order='C',copy=True)
    water=np.array(modern_water,dtype=bool,copy=True)
    first=np.load(ROOT/'assets/city/first.npy',mmap_mode='r')
    dates=first.astype('f')+1900.
    with np.load(HERE/'arrival.npz') as a:
        dates.flat[a['flat']]=a['year']
    region=(X>=-5500)&(X<=10500)&(Y>=-5500)&(Y<=8300)
    u=np.rint((X[region]+5500)*.25).astype('i')
    v=np.rint((Y[region]+5500)*.25).astype('i')
    arrival=np.full(z.shape,1945.,dtype='f')
    arrival[region]=dates[v,u]
    water[region]=arrival[region]>2026.
    arrival[water]=2155.
    z[region&~water]=np.maximum(z[region&~water],3.45)
    z[water]=BED
    # HD28-1947 shows the old rail platform. The coarse south edge of the
    # 1979 fill otherwise cuts across two basis vertices under the 1915 tower.
    arrival[(abs(X-512)<27)&(Y>158)&(Y<213)&~water]=1945.
    # HA26-1957 is schematic at Yau Tong. Retain the existing steep rock
    # above the industrial strip instead of animating an 84 m hill as fill.
    high=(X>6100)&(Y>-650)&(Y<2350)&(z>17)&(arrival>1945)&(arrival<=2026)
    arrival[high]=1945.
    _he08(X,Y,arrival)
    _protect_parcels(X,Y,z,arrival,ctx)
    _berths(ctx,X,Y,arrival,z)
    z,slots=_ground(ctx,X,Y,z,mods)
    animated=(arrival>1945)&(arrival<=2026)&(z>ctx.sea)
    for slot in slots:
        animated|=slot[:,1].reshape(z.shape)!=0
    if hasattr(ctx,'stats'):
        ctx.stats['coast_animated']=int(animated.sum())
        ctx.stats['coast_levels']=len(slots)
        ctx.stats['coast_hills']=int(high.sum())
    def bind(ob):
        _attach(ctx,ob,arrival,animated,slots)
    return z,bind


def _attach(ctx,ob,arrival,animated,slots):
    import bpy
    mesh=ob.data
    if len(mesh.vertices)!=arrival.size: raise ValueError('Coast requires full row-major terrain vertices')
    tree=bpy.data.node_groups.new('Harbour reclamation / continuous year','GeometryNodeTree')
    tree.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    def node(kind,x,y):
        n=tree.nodes.new(kind)
        n.location=(x,y)
        return n
    def plug(value,input_):
        if isinstance(value,(int,float)):input_.default_value=value
        else:tree.links.new(value,input_)
    def mathnode(op,a,b,x,y):
        n=node('ShaderNodeMath',x,y)
        n.operation=op
        plug(a,n.inputs[0])
        plug(b,n.inputs[1])
        return n.outputs[0]
    def attr(k,ty,data,x,y):
        m=mesh.attributes.new(k,ty,'POINT')
        m.data.foreach_set('vector' if ty=='FLOAT_VECTOR' else 'value',np.ascontiguousarray(data).ravel())
        n=node('GeometryNodeInputNamedAttribute',x,y)
        n.data_type=ty
        n.inputs['Name'].default_value=k
        return n.outputs['Attribute']
    def curve(delta,length,x,y):
        n=node('ShaderNodeMapRange',x,y)
        n.interpolation_type='SMOOTHSTEP'
        plug(delta,n.inputs['Value'])
        plug(-length,n.inputs['From Min'])
        plug(0.,n.inputs['From Max'])
        plug(0.,n.inputs['To Min'])
        plug(1.,n.inputs['To Max'])
        return n.outputs['Result']
    src=node('NodeGroupInput',80,850)
    out=node('NodeGroupOutput',1920,850)
    pos=node('GeometryNodeSetPosition',1660,850)
    plug(src.outputs['Geometry'],pos.inputs['Geometry'])
    plug(pos.outputs['Geometry'],out.inputs['Geometry'])
    selection=attr('hk_active_ground','BOOLEAN',animated,1350,1080)
    plug(selection,pos.inputs['Selection'])
    frame=node('GeometryNodeInputSceneTime',-1520,300).outputs['Frame']
    delta=mathnode('SUBTRACT',frame,1081.,-1290,300)
    years=mathnode('MULTIPLY',delta,81./3600.,-1090,300)
    anchor=node('ShaderNodeValue',-1080,110)
    anchor.label='Epoch at frame 1081'
    anchor.outputs[0].default_value=1945.
    # The film holds the same terrain throughout both daylight-only intervals.
    bounded=mathnode('MINIMUM',mathnode('MAXIMUM',years,0.,-1100,560),81.,-890,560)
    year=mathnode('ADD',bounded,anchor.outputs[0],-870,320)
    date=attr('hk_land_year','FLOAT',arrival,-860,70)
    age=mathnode('SUBTRACT',year,date,-610,320)
    mix=curve(age,FILL,-405,320)
    split=node('ShaderNodeSeparateXYZ',-380,640)
    plug(node('GeometryNodeInputPosition',-575,640).outputs[0],split.inputs[0])
    original=height=split.outputs['Z']
    for j,slot in enumerate(slots):
        y=-250-j*365
        ar=attr('hk_level_'+str(j),'FLOAT_VECTOR',slot,-1130,y)
        sn=node('ShaderNodeSeparateXYZ',-940,y)
        plug(ar,sn.inputs[0])
        a=mathnode('SUBTRACT',year,sn.outputs[0],-515,y)
        k=curve(a,LEVEL,-310,y)
        dz=mathnode('MULTIPLY',k,sn.outputs[1],-80,y)
        height=mathnode('ADD',height,dz,140+165*j,500-170*j)
    # Survey heights include later transport decks and podiums. First move
    # the shore at normal quay grade, then ease in the excess height.
    extra=mathnode('MAXIMUM',0.,mathnode('SUBTRACT',height,6.5,255,-910),445,-910)
    elapsed=mathnode('SUBTRACT',age,1.85,0,-1130)
    full=curve(elapsed,1.85,220,-1120)
    active=mathnode('GREATER_THAN',date,1945.,160,-1450)
    hold=mathnode('MULTIPLY',active,mathnode('SUBTRACT',1.,full,450,-1140),640,-1060)
    pending=mathnode('MULTIPLY',extra,hold,840,-990)
    settled=mathnode('SUBTRACT',height,pending,875,-430)
    dry=mathnode('SUBTRACT',settled,BED,895,330)
    z=mathnode('MULTIPLY',dry,mix,1080,330)
    z=mathnode('ADD',z,BED,1250,330)
    dz=mathnode('SUBTRACT',z,original,1410,460)
    combine=node('ShaderNodeCombineXYZ',1460,670)
    plug(dz,combine.inputs['Z'])
    plug(combine.outputs[0],pos.inputs['Offset'])
    mod=ob.modifiers.new('Annual survey · subframe shoreline','NODES')
    mod.node_group=tree
    if hasattr(ob,'cycles'): ob.cycles.use_deform_motion=True
    def update(c):
        # Scene Time handles Cycles shutter samples. Normally this anchor remains
        # exactly 1945. Support explicit years on still tests as well.
        expected=max(1945.,min(2026.,1945.+(c.frame-1081)*81./3600.))
        offset=float(c.year)-expected
        aim=1945.+offset
        if abs(anchor.outputs[0].default_value-aim)>.00008:anchor.outputs[0].default_value=aim
    update(ctx)
    ctx.on_frame(update)
