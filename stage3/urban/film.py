import numpy as np
from numpy import arange, clip, flatnonzero, maximum, minimum, repeat, where
from geometry import ROOT, direct, BOX
from look import material
from stage2.urban.film import PALETTE, VIEWS, field, schedule, motion


def expand(n):
    # Map each item to its group and zero-based index within that group.
    start=n.cumsum()-n
    group=repeat(arange(len(n)),n)
    return start,group,arange(len(group))-start[group]


def successors(n,start):
    nxt=arange(n.sum(),dtype='i')+1
    nxt[start+n-1]=start
    return nxt


def rings(d,ids,precision):
    k=d['ix'][ids]
    off=d['offset']
    n=off[k+1]-off[k]
    start,g,j=expand(n)
    xy=d['xy'][off[k[g]]+j]
    c=d['centre'][ids]
    scale=where(d['kind'][ids]>0,.87,1).astype(precision)
    return n,start,g,c[g]+(xy-c[g])*scale[g,None],scale


def normal(u):
    return np.column_stack((-u[:,1],u[:,0]))


def dot(a,b):
    return (a*b).sum(1)


def clear(d,parcels,mid,u,out,half):
    ids,n,start,v,lo,hi=d['bounds']
    radius=abs(u)*half[:,None]+abs(out)*1.42
    a=mid+out*1.4-radius
    b=mid+out*1.4+radius
    keep=np.ones(len(mid),bool)
    year,end,z,h=(d[k] for k in ('start','end','z','h'))
    for off in range(0,len(mid),192):
        r=slice(off,off+192)
        i,j=where((a[r,None,0]<hi[:,0])&(b[r,None,0]>lo[:,0])&
                  (a[r,None,1]<hi[:,1])&(b[r,None,1]>lo[:,1]))
        i+=off
        p,q=parcels[i],ids[j]
        active=(p!=q)&(year[p]<end[q])&(year[q]<end[p])&(z[q]+h[q]>z[p]+2)&(z[q]<z[p]+h[p])
        i,j=i[active],j[active]
        if not len(i):continue
        # Recheck potential neighbours in the frontage's coordinate system.
        at,g,k=expand(n[j])
        edge=i[g]
        rel=v[start[j[g]]+k]-mid[edge]
        x,y=dot(u[edge],rel),dot(out[edge],rel)
        hit=(minimum.reduceat(y,at)<2.81)&(maximum.reduceat(y,at)>-.03)
        hit&=(minimum.reduceat(x,at)<half[i])&(maximum.reduceat(x,at)>-half[i])
        keep[i[hit]]=False
    return keep


def floors(height,pitch,limit):
    return clip(np.rint(height/pitch).astype('i'),2,limit)


def details(d,idx,n,start,owner,v,lengths,edge,deck,seed,boxes):
    year,h,z,distance,wall=(d[k][idx] for k in ('start','h','z','range','wall'))
    eye=VIEWS['peak'][0][:2]
    dx,dy=(d['centre'][idx]-np.asarray(eye,'f')).T
    along=.85*dx+.527*dy
    near=(distance<2100)&(abs(.527*dx-.85*dy)<along*.74+38)&(417-z-h<along*.72+28)
    near&=(wall<10)&(deck-z>6.6)&((year>=1958)|(seed%4==0))
    e=flatnonzero(near[owner]&(lengths>6.6))
    if not len(e):return
    s,span,mid,u=edge(e)
    face=-normal(u)
    cosine=dot(eye-mid,face)/maximum(1.,distance[s])
    rows=flatnonzero(cosine>.21)
    if not len(rows):return

    # Exclude strips crossing another edge of their own building.
    count=n[s[rows]]
    at,g,k=expand(count)
    i=rows[g]
    rel=v[start[s[i]]+k]-mid[i]
    x,y=dot(rel,u[i]),dot(rel,face[i])
    t=successors(count,at)
    half=span*.43
    hit=(maximum(y,y[t])>.03)&(minimum(y,y[t])<2.82)
    hit&=(minimum(x,x[t])<half[i])&(maximum(x,x[t])>-half[i])
    r=rows[~np.logical_or.reduceat(hit,at)]
    r=r[clear(d,idx[s[r]],mid[r],u[r],face[r],half[r])]
    if not len(r):return

    score=(cosine+.37)*span
    order=r[np.argsort(-score[r],kind='stable')]
    def first(a):
        return a[np.unique(s[a],return_index=True)[1]]
    take=first(order)
    best=np.zeros(len(idx))
    best[s[take]]=score[take]
    alt=(score>=10)&(score>=.48*best[s])&(year[s]>=1958)
    alt[take]=False
    take=np.r_[take,first(order[alt[order]])]
    s,span,mid,u,face=(a[take] for a in (s,span,mid,u,face))
    key=seed[s]+(e[take]-start[s])*87361
    side=where(key%2,-1.,1.)
    signed=side*span
    old=year[s]<1958
    factory=(span>=24)&(h[s]<57)&~old&(key%3!=0)
    height=deck[s]-z[s]
    count=floors(height,where(old,3.4,3.02),56)
    pitch=height/count
    stats=d['details']
    stats['fronts']+=len(s)

    def put(label,j,x,width,y,depth,base,top,color):
        centre=mid[j]+u[j]*x[:,None]+face[j]*np.asarray(y)[...,None]
        boxes(s[j],centre,u[j],width,depth,base,top,color)
        stats[label]+=len(j)

    j=flatnonzero(~old&(key%5!=1)&(span>9))
    put('risers',j,signed[j]*.37,minimum(.84,.075*span[j]),.245,.59,
        z[s[j]]+.32,deck[s[j]]-.19,where(key[j]%3,6,14))
    j=flatnonzero((key%4==0)|factory|old)
    b=z[s[j]]+pitch[j]-.45
    put('awnings',j,-signed[j]*.113,span[j]*.54,.555,1.24,b,b+.15,where(old[j],15,14+key[j]%4))

    _,row,level=expand(count-1)
    level+=1
    rnd=(key[row]*15731+level*1836311903)%2147483647
    base=z[s[row]]+pitch[row]*level
    use=(~factory[row]|(level%2==1))&(rnd%17>1)
    j,b=row[use],base[use]
    glazed=~factory[j]&(((key[j]%7<3)&(year[s[j]]>=1960))|(~old[j]&(rnd[use]%9==0)))
    width=where(factory[j],span[j]*.54,minimum(10.,span[j]*(.29+.21*((key[j]%73)/73))))
    dep=where(glazed,.73,where(old[j],.82,1.26))
    x=-signed*.123
    put('trays',j,x[j],width+.13,dep*.5-.04,dep+.08,b-.12,b+.13,4+key[j]%5)
    m=~factory[j]
    j,b,width,dep,glazed=(a[m] for a in (j,b,width,dep,glazed))
    put('parapets',j,x[j],width,dep-.117,.18,b+.11,b+where(glazed,.71,.98),
        where(old[j],1,where(key[j]%3==0,14,4+(key[j]+2)%6)))
    m=~glazed
    a=j[m]
    for sign in (-1,1):
        put('returns',a,x[a]+sign*(width[m]*.5-.073),.137,dep[m]*.45-.065,
            dep[m]*.9,b[m]+.117,b[m]+.94,4+(key[a]+1)%5)
    j,b,width=j[glazed],b[glazed],width[glazed]
    top=b+pitch[j]*.84
    put('bays',j,x[j],width-.08,.294,.70,b+.69,top,18)
    put('lintels',j,x[j],width+.04,.328,.76,top-.02,top+.14,8)
    use=(year[s[row]]>=1970)&(rnd%8<4)&(span[row]>9.4)
    j=row[use]
    b=base[use]+pitch[j]*.183
    x=span[j]*.228*side[j]
    put('ac',j,x,.94,.26,.64,b,b+.59,19)
    put('grilles',j,x,.74,.59,.044,b+.087,b+.46,14)


def template(faces,ridge=False):
    x,y=[-1,1,1,-1],[-1,-1,1,1]
    x=x+([-1,1] if ridge else x)
    y=y+([0,0] if ridge else y)
    return np.array(x)*.5,np.array(y)*.5,np.concatenate(faces).astype('i'),list(map(len,faces))


BLOCK=template(BOX)
GABLE=template(((0,1,5,4),(4,5,2,3),(3,0,4),(1,2,5)),True)


def batch(ctx,d,idx,times,mats):
    n,start,owner,v,scale=rings(d,idx,'f')
    centre,h,z,kind,wall,distance=(d[k][idx] for k in ('centre','h','z','kind','wall','range'))
    i,j=clip(np.rint((v+np.array([35000,17000],'f'))/5).astype('i'),0,[12750,9600]).T
    low=minimum(z,minimum.reduceat(ctx.dem[j,i],start))-1.25
    low=minimum(low,d['old_low'][idx])
    roof=z+h
    info=d['roof'][d['ix'][idx]]
    anchor=centre+(info[:,:2]-centre)*scale[:,None]
    axis=info[:,2:4]
    side=normal(axis)
    W,D=info[:,4:6].T*scale
    seed=(idx*2654435761+93745)%2147483647
    choice=seed%65521/65521
    near=distance<3100
    pitched=(kind==1)&(D>3)&(W>5)&(choice<.65)&(distance<5400)
    plant=~pitched&(W>=6)&(D>=3.5)&(h>7)&(distance<5300)&(choice<.85)
    lift=where(pitched,clip(D*.19,.85,2.15),where(plant,minimum(h*.15,1.5+choice*2.4),0)).astype('f')
    deck=roof-lift

    N=len(v)
    base=arange(N,dtype='i')
    nxt=successors(n,start)
    lengths=np.linalg.norm(v-v[nxt],axis=1)
    coords=np.column_stack((np.tile(v,(2,1)),np.r_[low[owner],deck[owner]]))
    quad=np.column_stack((base,nxt,nxt+N,base+N))
    faces=np.r_[owner,arange(len(idx))]
    parts=[(coords,np.tile(owner,2),np.r_[quad.ravel(),base+N],np.r_[repeat(4,N),n],
            faces,wall[faces])]
    offset=2*N

    def boxes(sel,xy,u,w,dep,b,t,color,shape=BLOCK):
        nonlocal offset
        m=len(sel)
        if not m:return
        x,y,indices,counts=shape
        size=len(x)
        def delta(vec,span,sign):
            return vec[:,None,:]*(np.asarray(span).reshape(-1,1)*sign)[:,:,None]
        verts=np.empty((m,size,3),'f')
        verts[:,:,:2]=xy[:,None,:]+delta(u,w,x)+delta(normal(u),dep,y)
        verts[:,:4,2]=b[:,None]
        verts[:,4:,2]=t[:,None]
        loops=offset+arange(m,dtype='i')[:,None]*size+indices
        parts.append((verts.reshape(-1,3),repeat(sel,size),loops.ravel(),np.tile(counts,m),
                      repeat(sel,len(counts)),repeat(np.broadcast_to(color,m),len(counts))))
        offset+=m*size

    twin=(D>12)&(seed%5<3)&near
    for sign,mask in ((-1,pitched),(1,pitched&twin)):
        s=flatnonzero(mask)
        mid=anchor[s]+side[s]*where(twin[s],sign*D[s]*.25,0)[:,None]
        boxes(s,mid,axis[s],W[s]*.992,D[s]*where(twin[s],.496,.992),deck[s]-.025,roof[s],1,GABLE)

    q=flatnonzero(plant)
    if len(q):
        shift=W*where(seed%7<3,-1.,1.)
        xy=anchor[q]+axis[q]*(shift[q]*.19)[:,None]
        w=clip(W[q]*.34,1.8,16)
        dep=clip(D[q]*.45,1.25,11)
        boxes(q,xy,axis[q],w,dep,deck[q]-.06,roof[q]-.18,6+seed[q]%3)
        boxes(q,xy,axis[q],w+.16,dep+.16,roof[q]-.19,roof[q],5)
        s=flatnonzero(plant&near&(W>=8)&(D>=5)&(kind!=1))
        xy=anchor[s]-axis[s]*(shift[s]*.21)[:,None]
        w=minimum(5.,W[s]*.25)
        dep=minimum(2.7,D[s]*.3)
        boxes(s,xy,axis[s],w,dep,deck[s]-.08,deck[s]+lift[s]*.45,1)
        boxes(s,xy+side[s]*dep[:,None]*.24,axis[s],w*.91,dep*.31,deck[s]+lift[s]*.43,deck[s]+lift[s]*.63,7)
        if ctx.shot=='peak':
            r=flatnonzero(plant&(distance<2100)&(D>6.5)&(seed%5!=0))
            xy=anchor[r]+side[r]*(D[r]*.357)[:,None]
            w=minimum(8.,W[r]*(.19+seed[r]%11*.031))
            dep=minimum(1.95,D[r]*.154)
            lid=deck[r]+lift[r]*(.35+seed[r]%17*.031)
            boxes(r,xy,axis[r],w,dep,deck[r]-.05,lid,14+seed[r]%4)
            boxes(r,xy,axis[r],w+.13,dep+.13,lid-.03,lid+.12,19)
            d['details']['tanks']+=len(r)

    def edge(e):
        a,b=v[e],v[nxt[e]]
        return owner[e],lengths[e],(b+a)*.5,(b-a)/lengths[e,None]

    bands=(distance<2350)&(h>9)&(wall<10)&(seed%5!=0)
    e=flatnonzero((lengths>5)&bands[owner])
    if len(e):
        s,span,xy,u=edge(e)
        depth=where(kind[s]==1,.52,.37)
        boxes(s,xy,u,span+.04,depth,deck[s]-.36,deck[s]-.06,wall[s])
        height=deck[s]-z[s]
        levels=floors(height,3.27,45)
        step=where(levels>=15,6,where(levels>=8,3,1))
        _,t,rank=expand((levels-1)//step)
        top=z[s[t]]+height[t]*((rank+1)*step[t]/levels[t])
        boxes(s[t],xy[t],u[t],span[t],depth[t],top-.14,top+.08,wall[s[t]])
    if ctx.shot=='peak':
        details(d,idx,n,start,owner,v,lengths,edge,deck,seed,boxes)

    verts,owners,loops,sizes,faces,slots=map(np.concatenate,zip(*parts))
    label='-'.join(map(str,times)) if any(times) else 'fixed'
    ob=direct('HK building footprints '+label,verts,loops,sizes,mats,slots)
    def attr(name,values,domain='FACE',dtype='INT'):
        at=ob.data.attributes.new(name,dtype,domain)
        at.data.foreach_set('value',np.ascontiguousarray(values,'f' if dtype=='FLOAT' else 'i'))

    origin=d['survey_ix'][idx[owner]]*117.7%482
    end=origin+lengths
    tc=np.zeros(len(loops),'f')
    tc[:4*N]=np.column_stack((origin,end,end,origin)).ravel()
    attr('wallcoord',tc,'CORNER','FLOAT')
    attr('deck_course',dot(verts[:,:2]-anchor[owners],side[owners]),'POINT','FLOAT')
    parcel=idx[faces]
    attr('parcel',parcel)
    for name in ('start','end'):
        attr(name,d[name][parcel])
    surfaces=np.full(len(faces),2,'i')
    surfaces[:N]=0
    surfaces[N:N+len(idx)]=1
    attr('roofpart',surfaces)
    attr('wallheight',h[faces],dtype='FLOAT')
    attr('wallbase',z[faces],dtype='FLOAT')
    if any(times):
        motion(ob,verts,owners,low,roof,times)
    return len(faces),len(q),pitched.sum()


def terraces(d):
    # Keep the survey index for wall coordinates when substituting older footprints.
    d['survey_ix']=d['ix'].copy()
    d['centre']=np.column_stack((d['x'],d['y']))
    roof=np.load(ROOT/'stage2/urban/roof.npy')
    with np.load(ROOT/'stage3/urban/terraces.npz') as fix:
        keys=fix['keys']
        table=np.full(len(roof),-1,'i')
        table[keys]=arange(len(keys))
        ref=table[d['ix']]
        rows=flatnonzero((ref>=0)&(d['kind']>0))
        assert d['estimated'][rows].all()
        index=ref[rows]
        d['ix'][rows]=len(roof)+index
        values=fix['values'][index]
        d['centre'][rows]=values[:,:2]
        d['old_low']=np.full(len(ref),np.inf,'f')
        d['z'][rows],d['old_low'][rows]=values[:,2:].T
        d['roof']=np.vstack((roof,fix['roof']))
        d['offset']=np.r_[d['offset'],len(d['xy'])+fix['offset'][1:]]
        d['xy']=np.vstack((d['xy'],fix['xy']))


def build(ctx):
    with np.load(ROOT/'assets/city/data.npz') as archive:
        d=dict(archive)
    keep=field(d,ctx.shot)
    if getattr(ctx,'mask',None) is not None:keep&=ctx.mask
    times=schedule(d)
    left,right=ctx.begin-1,ctx.end+1
    idx=flatnonzero(keep&(times[:,0]<=right)&(times[:,3]>=left))
    if not len(idx):return
    times=times[idx]
    times[times[:,1]<left,:2]=0
    times[times[:,2]>right,2:]=0
    groups,labels=np.unique(times,axis=0,return_inverse=True)
    terraces(d)
    mats=[material(ctx,'city:'+c) for c in PALETTE]
    d['details']=dict.fromkeys('fronts risers awnings trays parapets returns bays lintels ac grilles tanks'.split(),0)
    if ctx.shot=='peak':
        # Collision checks include neighbours outside the shot and time range.
        ids=flatnonzero(d['range']<2550)
        n,start,_,v,_=rings(d,ids,'d')
        d['bounds']=ids,n,start,v,minimum.reduceat(v,start),maximum.reduceat(v,start)
        mats.extend(material(ctx,m) for m in '#536563 #99563c #50796d #aba36e glass #e4dac2'.split())
    totals=[batch(ctx,d,idx[labels==i],t,mats) for i,t in enumerate(groups)]
    faces,plant,pitched=map(int,np.sum(totals,axis=0))
    stats=dict(C_tasks=len(groups),C_batch_parcels=len(idx),C_faces=faces,C_plant=plant,C_pitched=pitched)
    stats.update({'C_'+k:v for k,v in d['details'].items()})
    print('URBAN',stats,flush=True)
    def report(c):
        visible=idx[(times[:,0]<c.frame)&((times[:,3]>c.frame)|(times[:,3]==0))]
        c.stats.update(stats,C_visible=len(visible),C_estimates=int(d['estimated'][visible].sum()),
            C_max_start=int(d['start'][visible].max(initial=0)),
            C_min_end=int(d['end'][visible].min(initial=9999)))
    report(ctx)
    ctx.on_frame(report)
