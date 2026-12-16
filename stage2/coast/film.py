from copy import copy
from functools import partial
from math import radians,cos,sin
from geometry import ROOT,bpy,np

city=ROOT/'assets/city'
bed=-.9
fill=.34

def axes(x,y,angle):
    c,s=cos(radians(angle)),sin(radians(angle))
    return x*c+y*s,y*c-x*s

def quays(x,y,z,date,sea):
    with np.load(city/'data.npz') as d:
        X,Y,year,land=[d[k].astype(float) for k in ('x','y','start','land')]
    year=year.clip(1945)
    cross,depth=axes(X+1830.42,Y+1521.283,-58.2)
    k=(land<=year)&(abs(cross)<depth*.72)
    year,land=year[k],land[k]

    def cell(grid,p):
        i=grid.searchsorted(p)-1
        return i,(p-grid[i])/(grid[i+1]-grid[i])
    i,u=cell(x,X[k])
    j,v=cell(y,Y[k])
    n=len(x)
    corners=(j*n+i)[:,None]+[0,1,n,n+1]
    # Barycentric weights for both diagonals.
    weights=np.stack([np.column_stack((1-u-v+r,u-r,v-r,r))
                      for r in (np.minimum(u,v),np.maximum(u+v-1,0))],1)
    def height(p,t):
        f=((t-date[p])/fill+1).clip(0,1)
        return bed+(z[p].clip(max=6.5)-bed)*f*f*(3-2*f)
    low=np.flatnonzero((weights@height(corners,year[:,None])[:,:,None]<sea).any(1))
    for q in low[year[low].argsort(kind='stable')]:
        p=corners[q]
        for w in weights[q]:
            for i in (-w).argsort(kind='stable'):
                h=height(p,year[q])
                gap=sea-h@w
                if gap<=-.06:break
                if w[i]<=0 or h[i]>sea:continue
                a=p[i]
                if z[a]<=sea:z[a]=(h[i]+(gap+.24)/max(.001,w[i])).clip(2.05,3.45)
                date[a]=min(date[a],land[q])


def prepare(ctx,X,Y,z,water,mods):
    x,y=X[0],Y[:,0]
    X,Y,z=X.ravel(),Y.ravel(),z.flatten()
    survey=np.load(city/'first.npy').astype('f')+1900
    with np.load(ROOT/'stage2/coast/arrival.npz') as data:
        survey.flat[data['flat']]=data['year']
    k=(X>=-5500)&(X<=10500)&(Y>=-5500)&(Y<=8300)
    def grid(a):return np.rint((a[k]+5500)/4).astype(int)
    t=np.where(water.ravel(),2155,1945).astype('f')
    t[k]=survey[grid(Y),grid(X)]
    dry=t<=2026
    z[k&dry]=z[k&dry].clip(3.45)
    z[~dry]=bed
    tower=(abs(X-512)<27)&(Y>158)&(Y<213)
    hills=(X>6100)&(Y>-650)&(Y<2350)&(z>17)
    t[dry&(tower|hills)]=1945

    # Kai Tak extensions.
    k=np.flatnonzero(dry&(X>3150)&(X<5420)&(Y>1150)&(Y<3660))
    a,b=X[k],Y[k]
    u,v=axes(a-2856,b-3724,-43.85)
    apron=(u>328)&(v>143)&(a<3820)&(b<3640-.31*(a-3500).clip(0))
    r=((a-3180+.62*(3650-b))/855).clip(0,1)
    p=k[apron]
    t[p]=np.maximum(t[p],1971+4.6*r[apron])
    end=(u>2624)&(u<3580)&(v>=-130)&(v<=144)&(t[k]<1974.01)
    d=u[end]-2686
    t[k[end]]=np.where(d<=0,1958+d/1618,1970.9+3.1*d/894)

    quays(x,y,z,t,ctx.sea)
    for cx,cy,end in ((3662,215,1969),(3770,245,1971)):
        k=(abs(X-cx)<=6)&(Y>151)&(Y<cy-3)&(z<=ctx.sea)
        z[k]=1.67
        t[k]=end-(cy-Y[k].astype(float))*.09
    for lon,lat,w,lip,start,end,limit in (
        (114.1618,22.283058,37,-13,1954,2008,50),
        (114.160609,22.283557,29,-32,1957,2006,57),
        (114.16025,22.28238,16,-41,1945,1955,41),
        (114.159189,22.282437,26,-38,1945,1958,54)):
        a,b=ctx.xy(lon,lat)
        u,v=axes(X-a,Y-b,-16)
        k=(abs(u)<w/2+13)&(v>lip-35)&(v<limit)&(t<=2026)
        d=v[k]-lip
        t[k]=np.where(d>0,np.maximum(t[k],end+.36+d/(limit-lip)*.58),
                           np.minimum(t[k],start-.14+d*.009))
        z[k]=z[k].clip(3.45,3.5)

    # Pack each vertex's height changes chronologically.
    proxy=copy(ctx)
    def ground(year):
        proxy.year=year
        h=z.copy()
        for m in mods:h=m.terrain(proxy,X,Y,h)
        return h
    base=prev=ground(1945)
    levels=[]
    count=np.zeros(z.size,int)
    events={a for r in mods[0].CLEAR for a in r[-2:] if a and a>1945}
    for year in sorted(events|{1989}):
        cur=ground(year)
        delta=cur-prev
        for i in np.flatnonzero(abs(delta)>1e-5):
            j=count[i]
            if j==len(levels):levels.append(np.zeros((z.size,3),'f'))
            levels[j][i]=year,delta[i],0
            count[i]+=1
        prev=cur
    active=((t>1945)&(base>ctx.sea))|(count>0)
    return base.reshape(water.shape),lambda ob:attach(ob,t,active,levels)

def attach(ob,t,active,levels):
    tree=bpy.data.node_groups.new('Shoreline','GeometryNodeTree')
    for side in ('INPUT','OUTPUT'):
        tree.interface.new_socket(name='Geometry',in_out=side,socket_type='NodeSocketGeometry')
    def node(kind,*args,**props):
        n=tree.nodes.new(kind)
        for k,v in props.items():setattr(n,k,v)
        for s,v in zip(n.inputs,args):
            if isinstance(v,bpy.types.NodeSocket):tree.links.new(v,s)
            elif v is not None:s.default_value=v
        return n.outputs
    def attr(name,kind,data):
        a=ob.data.attributes.new(name,kind,'POINT')
        a.data.foreach_set('vector' if data.ndim==2 else 'value',data.ravel())
        return node('GeometryNodeInputNamedAttribute',name,data_type=kind)[0]
    def op(kind,a,b):return node('ShaderNodeMath',a,b,operation=kind)[0]
    add,sub,mul=[partial(op,k) for k in ('ADD','SUBTRACT','MULTIPLY')]
    def ease(d,length):
        return node('ShaderNodeMapRange',d,-length,0,interpolation_type='SMOOTHSTEP')[0]

    use=attr('hk_active_ground','BOOLEAN',active)
    frame=node('GeometryNodeInputSceneTime')['Frame']
    elapsed=mul(sub(frame,1081),81/3600)
    year=add(op('MINIMUM',op('MAXIMUM',elapsed,0),81),1945)
    date=attr('hk_land_year','FLOAT',t)
    age=sub(year,date)
    split='ShaderNodeSeparateXYZ'
    base=h=node(split,node('GeometryNodeInputPosition')[0])[2]
    for i,data in enumerate(levels):
        start,dz,_=node(split,attr(f'hk_level_{i}','FLOAT_VECTOR',data))
        h=add(h,mul(ease(sub(year,start),.38),dz))

    # Delay construction above quay height.
    hold=mul(op('GREATER_THAN',date,1945),sub(1,ease(sub(age,1.85),1.85)))
    h=sub(h,mul(op('MAXIMUM',0,sub(h,6.5)),hold))
    h=add(mul(sub(h,bed),ease(age,fill)),bed)
    offset=node('ShaderNodeCombineXYZ',0,0,sub(h,base))[0]
    source=node('NodeGroupInput')[0]
    node('NodeGroupOutput',node('GeometryNodeSetPosition',source,use,None,offset)[0])
    ob.modifiers.new('Shoreline','NODES').node_group=tree
    ob.cycles.use_deform_motion=True
