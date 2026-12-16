"""Peak F-12. All individual fixtures, styles and uses are procedural estimates.
The parcel records, date windows, top elevations and shutter motion are unchanged.
The inherited roof rectangles remain in stage2/urban. No per-frame randomness.
"""
import math
import numpy as np
from geometry import ROOT, direct, BOX
from look import material

HERE=ROOT/'stage2/urban'
PALETTE=('c7aa86','978070','dbc099','b8987f','d1c6a6','e1d5c6','b5b7b0','c7ac9a',
         'c3bfb3','c1d0cc','567487','517184','829eaa','3f5f71')
# Fixed anchors, independent of frame, so detail stays identical when cutting up a shot.
VIEWS={'peak':((-1830.42,-1521.283,58.2,25.8),),
       'lion':((2033,6795,166,24.5),(2061,6697,166,24.5)),
       'tst':((489,269,192.25,24),(365,31,205.68,24))}

def field(d,shot):
    x,y=d['x'],d['y']
    keep=np.zeros(len(x),bool)
    for ex,ey,angle,lens in VIEWS[shot]:
        c,s=math.cos(math.radians(angle)),math.sin(math.radians(angle))
        dx=x-ex;dy=y-ey
        along=dx*s+dy*c
        cross=dx*c-dy*s
        keep|=(along>(150 if shot=='tst' else -130))&(abs(cross)<along*20.5/lens+290.)
    ex,ey,_,_=VIEWS[shot][0]
    d['range']=np.hypot(x-ex,y-ey)
    return keep

def schedule(d):
    # First frame wholly inside the permitted year. Finish before the exclusive end.
    a=d['start'];b=d['end']
    cohort=(d['ix']*31+13*d['kind'])%4
    up=np.where(a<=1945,-10000,1081+((a-1945)*400+8)//9+cohort*4)
    down=np.where(b>2026,400000,1080+((b-1945)*400)//9-cohort*2)
    room=(down-up)*44//100
    rise=np.minimum(room,54+cohort*4)
    fall=np.minimum(room,63-cohort*3)
    assert np.all(rise>=8) and np.all((a>=d['land'])|(a<=1945))
    # Hold the opening composition until the time-lapse begins, including
    # the three visible early proxies whose exclusive end year is 1946.
    return np.column_stack((up,up+rise,np.maximum(down-fall,1081),down))

def motion(ob,verts,owner,base,roof,times):
    # Two independent translations. First cross the submerged gap below terrain,
    # then raise the full geometry. No scaling of windows, gables or equipment.
    a,b,c,d=times
    ob.shape_key_add(name='Basis',from_mix=False)
    for name,shift,buried in [('Below grade',roof-base+1,False),
                              ('Submerged',np.maximum(0,base+12),True)]:
        key=ob.shape_key_add(name=name,from_mix=False)
        co=verts.copy()
        co[:,2]-=shift[owner]
        key.data.foreach_set('co',co.ravel())
        pairs=[]
        if a:
            pairs.extend([(a if buried else a+3,1.),(a+3 if buried else b,0.)])
        if d:
            pairs.extend([(d-3 if buried else c,0.),(d if buried else d-3,1.)])
        for f,value in pairs:
            key.value=value
            key.keyframe_insert(data_path='value',frame=int(f))
    for fc in ob.data.shape_keys.animation_data.action.fcurves:
        pts=fc.keyframe_points
        for i,p in enumerate(pts):
            x,y=p.co
            p.interpolation='BEZIER'
            p.handle_left_type=p.handle_right_type='FREE'
            left=pts[i-1].co[0] if i else x-1
            right=pts[i+1].co[0] if i+1<len(pts) else x+1
            p.handle_left=(x-(x-left)/3,y)
            p.handle_right=(x+(right-x)/3,y)
        fc.update()
    ob.cycles.use_deform_motion=True

def neighbours(d):
    # All time windows, including neighbours just outside the crop. This list
    # must not depend on the endpoints of a worker's frame assignment.
    ii=np.flatnonzero(d['range']<2550)
    centre=np.stack((d['x'][ii],d['y'][ii]),axis=1)
    ratio=np.where(d['kind'][ii]>0,.87,1.)[:,None]
    bounds=[centre+(fn.reduceat(d['xy'],d['offset'][:-1],axis=0)[d['ix'][ii]]-centre)*ratio
            for fn in (np.minimum,np.maximum)]
    return ii,*bounds


def clear(d,parcels,mid,u,out,span):
    # Reject the full projecting strip if it can touch another footprint in
    # the same years. Test world axes followed by the normal to the frontage.
    ii,lo,hi=d['bounds']
    keep=np.ones(len(parcels),bool)
    radius=np.abs(u)*(span*.43)[:,None]+np.abs(out)*1.42
    a=mid+out*1.4-radius
    b=mid+out*1.4+radius
    for off in range(0,len(parcels),192):
        r=slice(off,off+192)
        i,j=np.where((a[r,None,0]<hi[None,:,0])&(b[r,None,0]>lo[None,:,0])&
                     (a[r,None,1]<hi[None,:,1])&(b[r,None,1]>lo[None,:,1]))
        i+=off
        p=parcels[i];q=ii[j]
        active=(p!=q)&(d['start'][p]<d['end'][q])&(d['start'][q]<d['end'][p])
        active&=(d['z'][q]+d['h'][q]>d['z'][p]+2)&(d['z'][q]<d['z'][p]+d['h'][p])
        # A rotated party wall can have a large AABB. Recheck against the
        # true adjacent ring projected onto the two strip axes.
        i=i[active];q=q[active]
        if not len(q):continue
        k=d['ix'][q];o=d['offset']
        n=o[k+1]-o[k];start=n.cumsum()-n
        own=np.repeat(np.arange(len(q)),n)
        xy=d['xy'][o[k[own]]+np.arange(len(own))-start[own]]
        c=np.stack((d['x'][q],d['y'][q]),axis=1)[own]
        rel=c+(xy-c)*np.where(d['kind'][q[own]]>0,.87,1.)[:,None]-mid[i[own]]
        x=(u[i[own]]*rel).sum(1);y=(out[i[own]]*rel).sum(1)
        hit=(np.minimum.reduceat(y,start)<2.81)&(np.maximum.reduceat(y,start)>-.03)
        hit&=(np.minimum.reduceat(x,start)<span[i]*.43)&(np.maximum.reduceat(x,start)>-span[i]*.43)
        keep[i[hit]]=False
    return keep


def details(d,idx,owner,v,nxt,lengths,deck,seed,boxes):
    # Choose exposed faces of the ring, prioritising long, visible sides.
    data=d['details']
    yr=d['start'][idx];h=d['h'][idx];z=d['z'][idx]
    dx=d['x'][idx]+1830.42;dy=d['y'][idx]+1521.283
    along=.85*dx+.527*dy
    near=(d['range'][idx]<2100)&(abs(.527*dx-.85*dy)<along*.74+38)&(417-z-h<along*.72+28)
    near&=(d['wall'][idx]<10)&(deck-z>6.6)&((yr>=1958)|(seed%4==0))
    e=np.flatnonzero(near[owner]&(lengths>6.6))
    if not len(e):return
    u=(v[nxt[e]]-v[e])/lengths[e,None]
    front=np.stack((u[:,1],-u[:,0]),axis=1)
    mid=(v[nxt[e]]+v[e])*.5
    cosine=((VIEWS['peak'][0][:2]-mid)*front).sum(1)/np.maximum(1.,d['range'][idx[owner[e]]])
    ok=cosine>.21
    if not ok.any():return
    o=d['offset'];k=d['ix'][idx]
    count=o[k+1]-o[k];starts=count.cumsum()-count
    rows=np.flatnonzero(ok)
    part=owner[e[rows]]
    n=count[part];a=n.cumsum()-n
    own=np.repeat(np.arange(len(rows)),n)
    diff=v[starts[part[own]]+np.arange(len(own))-a[own]]-mid[rows[own]]
    # Test a local rectangular strip instead of the whole half-space, so a
    # distant wing of a cruciform tower need not suppress a balcony stack.
    t=np.arange(len(own))+1;t[a+n-1]=a
    xx=(diff*u[rows[own]]).sum(1);yy=(diff*front[rows[own]]).sum(1)
    half=lengths[e[rows[own]]]*.43
    overlap=(np.maximum(yy,yy[t])>.03)&(np.minimum(yy,yy[t])<2.82)
    overlap&=(np.minimum(xx,xx[t])<half)&(np.maximum(xx,xx[t])>-half)
    ok[rows]=~np.logical_or.reduceat(overlap,a)
    rows=np.flatnonzero(ok)
    ok[rows]=clear(d,idx[owner[e[rows]]],mid[rows],u[rows],front[rows],lengths[e[rows]])
    score=np.where(ok,(cosine+.37)*lengths[e],-1.)
    best=np.full(len(idx),-1.)
    np.maximum.at(best,owner[e],score)
    take=np.flatnonzero(ok&(score==best[owner[e]]))
    if not len(take):return
    take=take[np.unique(owner[e[take]],return_index=True)[1]]
    # A second stack is reserved for broad faces with meaningful projected area.
    alt=(score>=10.)&(score>=.48*best[owner[e]])&(yr[owner[e]]>=1958)
    alt[take]=False
    more=np.flatnonzero(alt)
    if len(more):
        more=more[np.argsort(-score[more],kind='stable')]
        take=np.r_[take,more[np.unique(owner[e[more]],return_index=True)[1]]]
    s=owner[e[take]];face=front[take];axis=u[take];mid=mid[take]
    span=lengths[e[take]]
    key=seed[s]+(e[take]-starts[s])*87361
    side=np.where(key%2==0,1.,-1.)
    old=yr[s]<1958
    factory=(span>=24)&(h[s]<57)&(~old)&(key%3!=0)
    count=np.clip(np.rint((deck[s]-z[s])/np.where(old,3.4,3.02)).astype('i'),2,56)
    pitch=(deck[s]-z[s])/count
    ids=np.arange(len(s))
    data['fronts']+=len(s)
    def put(label,j,x,width,y,depth,base,top,color):
        if not len(j):return
        centre=mid[j]+axis[j]*np.asarray(x)[...,None]+face[j]*np.asarray(y)[...,None]
        boxes(s[j],centre,axis[j],np.broadcast_to(width,len(j)),np.broadcast_to(depth,len(j)),base,top,color)
        data[label]+=len(j)
    # The service chase and condenser stacks keep a separate lateral zone.
    j=ids[(~old)&(key%5!=1)&(span>9)]
    put('risers',j,side[j]*span[j]*.37,np.minimum(.84,.075*span[j]),.245,.59,
        z[s[j]]+.32,deck[s[j]]-.19,np.where(key[j]%3,6,14))
    j=ids[(key%4==0)|factory|old]
    base=z[s[j]]+pitch[j]-.45
    put('awnings',j,-side[j]*span[j]*.113,span[j]*.54,.555,1.24,
        base,base+.15,np.where(old[j],15,14+key[j]%4))
    # Different plan widths and fitted floor heights prevent a common rhythm
    # across street blocks. Skip alternate floors only for broad factory sheds.
    row=np.repeat(ids,count-1)
    level=1+np.arange(len(row))-np.repeat((count-1).cumsum()-count+1,count-1)
    rnd=(key[row]*15731+level*1836311903)%2147483647
    base=z[s[row]]+pitch[row]*level
    w=np.minimum(10.,span*(.29+.21*((key%73)/73)))
    x=-side*span*.123
    bay=(key%7<3)&(yr[s]>=1960)&(~factory)
    mask=((~factory[row])|(level%2==1))&(rnd%17>1)
    # A cantilever with a solid parapet or a projecting glazed bay. Occasional
    # enclosures break up an otherwise identical stack.
    use=np.flatnonzero(mask)
    j=row[use];b=base[use]
    glazed=bay[j]|((~old[j])&(~factory[j])&(rnd[use]%9==0))
    width=np.where(factory[j],span[j]*.54,w[j])
    dep=np.where(glazed,.73,np.where(old[j],.82,1.26))
    put('trays',j,x[j],width+.13,dep*.5-.04,dep+.08,b-.12,b+.13,4+key[j]%5)
    use2=~factory[j]
    b=b[use2];width=width[use2];dep=dep[use2];glazed=glazed[use2];j=j[use2]
    put('parapets',j,x[j],width,dep-.117,.18,b+.11,b+np.where(glazed,.71,.98),
        np.where(old[j],1,np.where(key[j]%3==0,14,4+(key[j]+2)%6)))
    # Return both cheeks into the facade to close the sides of open balconies.
    for sign in (-1.,1.):
        m=~glazed;a=j[m]
        put('returns',a,x[a]+sign*(width[m]*.5-.073),.137,dep[m]*.45-.065,
            dep[m]*.9,b[m]+.117,b[m]+.94,4+(key[a]+1)%5)
    m=glazed;j=j[m];b=b[m]
    put('bays',j,x[j],width[m]-.08,.294,.70,b+.69,b+pitch[j]*.84,18)
    put('lintels',j,x[j],width[m]+.04,.328,.76,b+pitch[j]*.84-.02,b+pitch[j]*.84+.14,8)
    # Late window units only on 1970+ host buildings. No historical retrofits.
    use=np.flatnonzero((yr[s[row]]>=1970)&(rnd%8<4)&(span[row]>9.4))
    j=row[use];b=base[use]+pitch[j]*.183
    put('ac',j,span[j]*.228*side[j],.94,.26,.64,b,b+.59,19)
    put('grilles',j,span[j]*.228*side[j],.74,.59,.044,b+.087,b+.46,14)


def batch(ctx,d,idx,times,mats):
    k=d['ix'][idx]
    o=d['offset']; n=o[k+1]-o[k]
    N=int(n.sum())
    starts=n.cumsum()-n
    base=np.arange(N,dtype='i')
    all_ids=np.arange(len(k),dtype='i')
    owner=np.repeat(all_ids,n)
    v=d['xy'][o[k[owner]]+base-starts[owner]]
    nxt=base+1
    nxt[starts+n-1]=starts
    h=d['h'][idx];z=d['z'][idx];kind=d['kind'][idx]
    centre=np.stack((d['x'][idx],d['y'][idx]),axis=1)
    ratio=np.where(kind>0,.87,1).astype('f')
    v=centre[owner]+(v-centre[owner])*ratio[owner,None]
    wall=d['wall'][idx];distance=d['range'][idx]
    i=np.clip(np.rint((v[:,0]+35000)/5).astype('i'),0,12750)
    j=np.clip(np.rint((v[:,1]+17000)/5).astype('i'),0,9600)
    low=np.minimum(z,np.minimum.reduceat(ctx.dem[j,i],starts))-1.25
    if 'old_low' in d:low=np.minimum(low,d['old_low'][idx])
    roof=z+h
    info=d['roof'][k]
    anchor=centre+(info[:,:2]-centre)*ratio[:,None]
    axis=info[:,2:4]
    side=np.stack((-axis[:,1],axis[:,0]),axis=1)
    W=info[:,4]*ratio;D=info[:,5]*ratio
    seed=(idx.astype('int64')*2654435761+93745)%2147483647
    choice=(seed%65521)/65521
    near=distance<3100
    modern=kind==0
    # Keep details within the recorded roof elevation; reserve the top storey
    # for mechanical services or a tiled gable where the footprint permits.
    pitched=(kind==1)&(D>3)&(W>5)&(choice<.65)&(distance<5400)
    plant=(~pitched)&(W>=6)&(D>=3.5)&(h>7)&(distance<5300)&(choice<.85)
    lift=np.where(pitched,np.clip(D*.19,.85,2.15),
        np.where(plant,np.minimum(h*.15,1.5+choice*2.4),0)).astype('f')
    deck=roof-lift
    coords=np.empty((2*N,3),'f');coords[:N,:2]=coords[N:,:2]=v
    coords[:N,2]=low[owner];coords[N:,2]=deck[owner]
    quad=np.stack((base,nxt,nxt+N,base+N),axis=1)
    lengths=np.linalg.norm(v-v[nxt],axis=1)
    origin=(d['survey_ix'][idx[owner]]*117.7%482)
    tc=np.zeros(5*N,'f')
    tc[:4*N].reshape(-1,4)[:]=np.stack((origin,origin+lengths,origin+lengths,origin),axis=1)
    positions=[coords]; vertex_owners=[np.tile(owner,2)]
    loops=[np.r_[quad.ravel(),base+N]]
    sizes=[np.r_[np.full(N,4,'i'),n]]
    face_owners=[np.r_[owner,all_ids]]
    surfaces=[np.r_[np.zeros(N,'i'),np.ones(len(k),'i')]]
    slots=[np.r_[wall[owner],wall]]
    offset=2*N
    def push(sel,verts,faces,color,part=2):
        nonlocal offset
        nv=verts.shape[1]
        fl=np.array([len(f) for f in faces],'i')
        ii=np.array([a for f in faces for a in f],'i')
        positions.append(verts.reshape(-1,3).astype('f'))
        vertex_owners.append(np.repeat(sel,nv))
        loops.append((offset+np.arange(len(sel),dtype='i')[:,None]*nv+ii).ravel())
        sizes.append(np.tile(fl,len(sel)))
        face_owners.append(np.repeat(sel,len(faces)))
        surfaces.append(np.full(len(sel)*len(faces),part,'i'))
        slots.append(np.repeat(np.broadcast_to(color,(len(sel),)),len(faces)))
        offset+=nv*len(sel)
    def boxes(sel,xy,u,w,dep,zlo,zhi,color):
        if len(sel)==0:return
        xdir=np.array([-.5,.5,.5,-.5])
        ydir=np.array([-.5,-.5,.5,.5])
        t=np.stack((-u[:,1],u[:,0]),axis=1)
        ring=xy[:,None,:]+u[:,None,:]*(w[:,None]*xdir)[:,:,None]+t[:,None,:]*(dep[:,None]*ydir)[:,:,None]
        verts=np.empty((len(sel),8,3),'f')
        verts[:,:4,:2]=verts[:,4:,:2]=ring
        verts[:,:4,2]=zlo[:,None];verts[:,4:,2]=zhi[:,None]
        push(sel,verts,BOX,color)
    q=np.where(pitched)[0]
    if len(q):
        # Two pitches, ridge and lowered eaves. A subset uses twin sawtooth bays.
        for bay in (0,1):
            twin=(D>12)&((seed%5)<3)&near
            s=q if not bay else q[twin[q]]
            if not len(s):continue
            w=W[s]*.496;dep=D[s]*np.where(twin[s],.248,.496)
            mid=anchor[s]+side[s]*(np.where(twin[s],(2*bay-1)*D[s]*.25,0))[:,None]
            xy=mid[:,None,:]+axis[s,None,:]*(w[:,None]*np.array([-1,1,1,-1,-1,1]))[:,:,None]
            xy+=side[s,None,:]*(dep[:,None]*np.array([-1,-1,1,1,0,0]))[:,:,None]
            xyz=np.empty((len(s),6,3),'f')
            xyz[:,:,:2]=xy;xyz[:,:4,2]=deck[s,None]-.025;xyz[:,4:,2]=roof[s,None]
            push(s,xyz,((0,1,5,4),(4,5,2,3),(3,0,4),(1,2,5)),1,2)
    q=np.where(plant)[0]
    if len(q):
        sign=np.where(seed[q]%7<3,-1.,1.)
        xy=anchor[q]+axis[q]*(W[q]*sign*.19)[:,None]
        w=np.clip(W[q]*.34,1.8,16);dep=np.clip(D[q]*.45,1.25,11)
        boxes(q,xy,axis[q],w,dep,deck[q]-.06,roof[q]-.18,6+seed[q]%3)
        boxes(q,xy,axis[q],w+.16,dep+.16,roof[q]-.19,roof[q],5)
        qq=near[q]&(W[q]>=8)&(D[q]>=5)&(kind[q]!=1)
        s=q[qq]
        xy=anchor[s]-axis[s]*(W[s]*sign[qq]*.21)[:,None]
        w=np.minimum(5.,W[s]*.25);dep=np.minimum(2.7,D[s]*.3)
        boxes(s,xy,axis[s],w,dep,deck[s]-.08,deck[s]+lift[s]*.45,1)
        boxes(s,xy+side[s]*dep[:,None]*.24,axis[s],w*.91,dep*.31,deck[s]+lift[s]*.43,deck[s]+lift[s]*.63,7)
        if ctx.shot=='peak':
            # Vent or water tank along the unused edge of the inscribed rectangle.
            r=q[(distance[q]<2100)&(D[q]>6.5)&(seed[q]%5!=0)]
            xy=anchor[r]+side[r]*(D[r]*.357)[:,None]
            w=np.minimum(8.,W[r]*(.19+seed[r]%11*.031))
            dep=np.minimum(1.95,D[r]*.154)
            lid=deck[r]+lift[r]*(.35+seed[r]%17*.031)
            boxes(r,xy,axis[r],w,dep,deck[r]-.05,lid,14+seed[r]%4)
            boxes(r,xy,axis[r],w+.13,dep+.13,lid-.03,lid+.12,19)
            d['details']['tanks']+=len(r)
    # Cast slab bands on near street walls and podium edges, modelled in metres.
    edge=np.flatnonzero((lengths>5.)&(distance[owner]<2350)&(h[owner]>9)&
                        (wall[owner]<10)&(seed[owner]%5!=0))
    if len(edge):
        span=lengths[edge]
        s=owner[edge];u=(v[nxt[edge]]-v[edge])/span[:,None]
        xy=(v[nxt[edge]]+v[edge])*.5
        depth=np.where(kind[s]==1,.52,.37)
        boxes(s,xy,u,span+.04,depth,deck[s]-.36,deck[s]-.06,wall[s])
        levels=np.clip(np.rint((deck[s]-z[s])/3.27).astype('i'),2,45)
        step=np.where(levels>=15,6,np.where(levels>=8,3,1))
        bands=(levels-1)//step
        t=np.repeat(np.arange(len(s)),bands)
        rank=1+np.arange(len(t))-np.repeat(bands.cumsum()-bands,bands)
        top=z[s[t]]+(deck[s[t]]-z[s[t]])*(rank*step[t]/levels[t])
        boxes(s[t],xy[t],u[t],span[t],depth[t],top-.14,top+.08,wall[s[t]])
    if ctx.shot=='peak':
        details(d,idx,owner,v,nxt,lengths,deck,seed,boxes)
    verts=np.concatenate(positions)
    faces=np.concatenate(face_owners)
    loops=np.concatenate(loops)
    ob=direct('HK building footprints '+('-'.join(map(str,times)) if any(times) else 'fixed'),
              verts,loops,np.concatenate(sizes),mats,np.concatenate(slots))
    def attr(name,dtype,domain,arr):
        at=ob.data.attributes.new(name,dtype,domain)
        at.data.foreach_set('value',np.ascontiguousarray(arr,'f' if dtype=='FLOAT' else 'i'))
    attr('wallcoord','FLOAT','CORNER',np.pad(tc,(0,len(loops)-len(tc))))
    # One affine coordinate per parcel. Coplanar triangulation cannot change
    # its value. The eaves, plant housings and clay pitches share the axis.
    owners=np.concatenate(vertex_owners)
    vec=verts[:,:2]-anchor[owners]
    attr('deck_course','FLOAT','POINT',(vec*side[owners]).sum(axis=1))
    for name,value in [('parcel',idx),('start',d['start'][idx]),('end',d['end'][idx])]:
        attr(name,'INT','FACE',value[faces])
    attr('roofpart','INT','FACE',np.concatenate(surfaces))
    attr('wallheight','FLOAT','FACE',h[faces])
    attr('wallbase','FLOAT','FACE',z[faces])
    if any(times):
        motion(ob,verts,owners,low,roof,times)
    return len(faces),len(q),int(pitched.sum())

def terraces(d):
    """F-20: elevations and narrow floor plates for the pre-tower estimates.
    Use private indices after scheduling. Never move a surveyed building.
    """
    d['survey_ix']=d['ix'].copy()
    with np.load(ROOT/'stage3/urban/terraces.npz') as fix:
        table=np.full(len(d['roof']),-1,'i')
        table[fix['keys']]=np.arange(len(fix['keys']))
        ref=table[d['ix']]
        rows=np.flatnonzero((ref>=0)&(d['kind']>0))
        assert np.all(d['estimated'][rows])
        index=ref[rows]
        d['ix'][rows]=len(table)+index
        d['x'][rows],d['y'][rows],d['z'][rows],low=fix['values'][index].T
        d['old_low']=np.full(len(ref),np.inf,'f')
        d['old_low'][rows]=low
        d['roof']=np.vstack((d['roof'],fix['roof']))
        d['offset']=np.r_[d['offset'],len(d['xy'])+fix['offset'][1:]]
        d['xy']=np.vstack((d['xy'],fix['xy']))

def build(ctx):
    with np.load(ROOT/'assets/city/data.npz') as archive:
        d=dict(archive)
    d['roof']=np.load(HERE/'roof.npy')
    a=field(d,ctx.shot)
    if getattr(ctx,'mask',None) is not None:a&=ctx.mask
    times=schedule(d)
    terraces(d)
    # A small shutter margin handles isolated frames and arbitrary split points.
    left,right=ctx.begin-1,ctx.end+1
    a&=(times[:,0]<=right)&(times[:,3]>=left)
    times[times[:,1]<left,:2]=0
    times[times[:,2]>right,2:]=0
    idx=np.flatnonzero(a)
    if not len(idx):return
    groups,labels=np.unique(times[idx],axis=0,return_inverse=True)
    mats=[material(ctx,'city:'+c) for c in PALETTE]
    d['details']=dict.fromkeys(('fronts','risers','awnings','trays','parapets','returns',
                                'bays','lintels','ac','grilles','tanks'),0)
    if ctx.shot=='peak':
        d['bounds']=neighbours(d)
        mats.extend(material(ctx,m) for m in ('#536563','#99563c','#50796d','#aba36e','glass','#e4dac2'))
    totals=np.zeros(3,'i')
    for i,t in enumerate(groups):
        totals+=batch(ctx,d,idx[labels==i],t,mats)
    stats=dict(C_tasks=len(groups),C_batch_parcels=len(idx),C_faces=int(totals[0]),
               C_plant=int(totals[1]),C_pitched=int(totals[2]))
    stats.update({'C_'+name:int(value) for name,value in d['details'].items()})
    print('URBAN',stats,flush=True)
    def report(c):
        visible=idx[(times[idx,0]<c.frame)&((times[idx,3]>c.frame)|(times[idx,3]==0))]
        c.stats.update(stats,C_visible=len(visible),C_estimates=int(d['estimated'][visible].sum()),
            C_max_start=int(d['start'][visible].max(initial=0)),
            C_min_end=int(d['end'][visible].min(initial=9999)))
    report(ctx)
    ctx.on_frame(report)
