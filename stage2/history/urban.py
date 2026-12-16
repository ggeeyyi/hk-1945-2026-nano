"""Batch the active parcel rings into one Blender mesh without per-building operators."""
from geometry import *
from look import material
def build(ctx):
    d=np.load(ROOT/'assets/city/data.npz')
    x,y=d['x'],d['y'];ix=d['ix']
    a=active_parcels(d['start'],d['end'],ctx.year)
    assert np.all(d['land'][a]<=ctx.year)
    e=np.array(ctx.eye);v=np.array(ctx.target)-e;v=v/np.linalg.norm(v[:2])
    fx,fy=x-e[0],y-e[1]
    along=fx*v[0]+fy*v[1];right=fx*v[1]-fy*v[0]
    a &= (along>-100)&(np.abs(right)<along*(19.8/ctx.lens)+220)
    if ctx.shot=='tst':a &= (along>150)
    if 'mask' in dir(ctx): a &=ctx.mask
    k=ix[a];o=d['offset'];n=o[k+1]-o[k];N=n.sum()
    print('PARCELS',len(k),'vertex pairs',N,flush=True)
    if not len(k):return
    begins=n.cumsum()-n
    base=np.arange(N,dtype='i')
    own=np.repeat(np.arange(len(k),dtype='i'),n)
    ring=base-begins[own]
    v=d['xy'][o[k[own]]+ring]
    nxt=base+1;nxt[begins+n-1]=begins
    h=d['h'][a];z=d['z'][a]
    is_old=d['kind'][a]>0
    if is_old.any():
        centre=np.stack((x[a],y[a]),axis=1)
        ratio=np.where(is_old,.87,1)
        v=centre[own]+(v-centre[own])*ratio[own,None]
    wall=d['wall'][a]
    # Sink to the public base or below the lowest DTM vertex to avoid unsupported uphill wings.
    i=np.clip(np.rint((v[:,0]+35000)/5).astype('i'),0,12750)
    j=np.clip(np.rint((v[:,1]+17000)/5).astype('i'),0,9600)
    low=np.minimum(z,np.minimum.reduceat(ctx.dem[j,i],begins))-1.25
    roof=z+h
    coords=np.empty((2*N,3),'f');coords[:N,:2]=coords[N:,:2]=v
    coords[:N,2]=low[own];coords[N:,2]=roof[own]
    quad=np.stack((base,nxt,nxt+N,base+N),axis=1)
    ids=np.r_[quad.ravel(),base+N]
    counts=np.r_[np.full(N,4,np.int32),n]
    colors=['c7aa86','978070','dbc099','b8987f','d1c6a6','e1d5c6','b5b7b0','c7ac9a','c3bfb3','c1d0cc','567487','517184','829eaa','3f5f71']
    ob=direct('HK building footprints',coords,ids,counts,[material(ctx,'city:'+c) for c in colors],np.r_[wall[own],wall])
    lengths=np.linalg.norm(v-v[nxt],axis=1)
    start=(k[own]*117.7%482)
    t=np.zeros(5*N,'f');t[:4*N].reshape(-1,4)[:]=np.stack((start,start+lengths,start+lengths,start),axis=1)
    at=ob.data.attributes.new('wallcoord','FLOAT','CORNER');at.data.foreach_set('value',t)
    for key,val in [('parcel',np.where(a)[0]),('start',d['start'][a]),('end',d['end'][a])]:
        at=ob.data.attributes.new(key,'INT','FACE');at.data.foreach_set('value',np.r_[val[own],val].astype('i'))
    ctx.stats['C_visible']=len(k)
    ctx.stats['C_estimates']=int(d['estimated'][a].sum())
    ctx.stats['C_max_start']=int(d['start'][a].max())
    ctx.stats['C_min_end']=int(d['end'][a].min())
