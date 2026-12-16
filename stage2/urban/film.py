"""Victoria Harbour ordinary buildings. Construct once per task, animate in absolute frames."""
from pathlib import Path
import math
import numpy as np
from geometry import ROOT, direct, BOX
from look import material

HERE=Path(__file__).resolve().parent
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
    origin=(k[owner]*117.7%482)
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
    verts=np.concatenate(positions)
    faces=np.concatenate(face_owners)
    loops=np.concatenate(loops)
    ob=direct('HK building footprints '+('-'.join(map(str,times)) if any(times) else 'fixed'),
              verts,loops,np.concatenate(sizes),mats,np.concatenate(slots))
    def attr(name,dtype,domain,arr):
        at=ob.data.attributes.new(name,dtype,domain)
        at.data.foreach_set('value',np.ascontiguousarray(arr,'f' if dtype=='FLOAT' else 'i'))
    attr('wallcoord','FLOAT','CORNER',np.pad(tc,(0,len(loops)-len(tc))))
    for name,value in [('parcel',idx),('start',d['start'][idx]),('end',d['end'][idx])]:
        attr(name,'INT','FACE',value[faces])
    attr('roofpart','INT','FACE',np.concatenate(surfaces))
    attr('wallheight','FLOAT','FACE',h[faces])
    attr('wallbase','FLOAT','FACE',z[faces])
    if any(times):
        motion(ob,verts,np.concatenate(vertex_owners),low,roof,times)
    return len(faces),len(q),int(pitched.sum())

def build(ctx):
    with np.load(ROOT/'assets/city/data.npz') as archive:
        d=dict(archive)
    d['roof']=np.load(HERE/'roof.npy')
    a=field(d,ctx.shot)
    if getattr(ctx,'mask',None) is not None:a&=ctx.mask
    times=schedule(d)
    # A small shutter margin handles isolated frames and arbitrary split points.
    left,right=ctx.begin-1,ctx.end+1
    a&=(times[:,0]<=right)&(times[:,3]>=left)
    times[times[:,1]<left,:2]=0
    times[times[:,2]>right,2:]=0
    idx=np.flatnonzero(a)
    if not len(idx):return
    groups,labels=np.unique(times[idx],axis=0,return_inverse=True)
    mats=[material(ctx,'city:'+c) for c in PALETTE]
    totals=np.zeros(3,'i')
    for i,t in enumerate(groups):
        totals+=batch(ctx,d,idx[labels==i],t,mats)
    stats=dict(C_tasks=len(groups),C_batch_parcels=len(idx),C_faces=int(totals[0]),
               C_plant=int(totals[1]),C_pitched=int(totals[2]))
    print('URBAN',stats,flush=True)
    def report(c):
        visible=idx[(times[idx,0]<c.frame)&((times[idx,3]>c.frame)|(times[idx,3]==0))]
        c.stats.update(stats,C_visible=len(visible),C_estimates=int(d['estimated'][visible].sum()),
            C_max_start=int(d['start'][visible].max(initial=0)),
            C_min_end=int(d['end'][visible].min(initial=9999)))
    report(ctx)
    ctx.on_frame(report)
