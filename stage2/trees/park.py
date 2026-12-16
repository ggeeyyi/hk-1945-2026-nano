"""Peak midground. Approximate vegetation locations, not a tree survey.

Estimated planting envelopes in local metres follow the Zoological and Botanical
Gardens, Government House grounds, slopes beside St John's, and the former
Victoria Barracks / present Hong Kong Park. No modern circulation is copied
back into earlier years. Regrowth 1945–70 is an artistic estimate.
"""
import csv
import json
import numpy as np
from geometry import ROOT
from stage2.trees.film import elevation, projection, progress, Grove, palette, UP, flat

def clearance(ctx):
    # Reserve the union of footprints in all periods so trees never pop out.
    mask=np.zeros((1150,1950),bool)
    def box(x,y,w,d,angle):
        x+=1500
        y+=2100
        w=w*.5+4.8
        d=d*.5+4.8
        a=np.radians(angle)
        c,s=np.cos(a),np.sin(a)
        r=abs(c)*w+abs(s)*d
        t=abs(s)*w+abs(c)*d
        l,h=max(0,int(x-r)),min(mask.shape[1],int(x+r)+2)
        b,e=max(0,int(y-t)),min(mask.shape[0],int(y+t)+2)
        if l>=h or b>=e:return
        if angle==0:
            mask[b:e,l:h]=True
        else:
            i=np.arange(l,h)-x
            j=np.arange(b,e)[:,None]-y
            mask[b:e,l:h]|=(abs(i*c+j*s)<=w)&(abs(j*c-i*s)<=d)
    with np.load(ROOT/'assets/city/data.npz') as city:
        x,y=city['x'],city['y']
        ix=np.unique(city['ix'][(x>-1580)&(x<570)&(y>-2210)&(y<-840)])
        v,p=city['xy'],city['offset']
        lo=np.minimum.reduceat(v,p[:-1])[ix]
        hi=np.maximum.reduceat(v,p[:-1])[ix]
        for (x,y),(w,d) in zip((hi+lo)*.5,hi-lo):
            box(x,y,w,d,0)
    for name in ('central','east'):
        with (ROOT/'assets'/name/'clear.csv').open(encoding='utf-8-sig') as f:
            for a in csv.DictReader(f):
                x,y=ctx.xy(float(a['lon']),float(a['lat']))
                box(x,y,float(a['width']),float(a['depth']),float(a['deg']))
    for a in json.loads((ROOT/'assets/east/historic.json').read_text()).values():
        box(a['x'],a['y'],a['w'],a['d'],a['a'])
    return mask

def planting(ctx,rng):
    # Local X,Y centre, approximate semi-axes, clump count.
    groups=[(-1048,-1568,190,133,305),(-982,-1438,150,90,120),
            (-794,-1476,178,125,236),(-648,-1527,132,103,135),
            (-557,-1415,111,60,72),(-421,-1620,173,116,181),
            (-268,-1618,154,105,142),(-158,-1534,135,82,76)]
    pts=[]
    for x,y,w,d,n in groups:
        a=rng.uniform(0,6.2832,n)
        r=np.sqrt(rng.random(n))
        seeds=np.stack((x+w*r*np.cos(a),y+d*r*np.sin(a)),1)
        pts.append(np.repeat(seeds,12,axis=0)+rng.normal(0,10,(n*12,2)))
    x,y=np.concatenate(pts).T
    free=~clearance(ctx)[np.rint(y+2100).astype(int),np.rint(x+1500).astype(int)]
    x,y=x[free],y[free]
    dem=np.load(ROOT/'assets/terrain/dem.npz')['z']
    z=elevation(x,y,ctx.eye,dem)
    base=np.stack((x,y,z),1)
    px,py=projection(ctx)(base)
    ok=(z>13)&(z<155)&(px>840)&(px<1300)&(py>395)&(py<665)
    base=base[ok]
    # One stem per 4 m cell. Keep the crown radius under the reserved margin.
    _,indices=np.unique(np.floor(base[:,:2]/4),axis=0,return_index=True)
    return base[indices]

def build(ctx):
    if ctx.shot!='peak':return
    rng=np.random.default_rng(213523)
    base=planting(ctx,rng)
    n=len(base)
    if not n:return
    idx=np.arange(n)
    maturity=np.clip(1-(base[:,0]+1070)/2850,.68,1)
    h=rng.uniform(3.9,7.6,n)*maturity
    h[rng.random(n)<.31]*=.52
    grove=Grove()
    grove.twig(base-.9*UP,base+np.outer(h*.67,UP),idx,h*.021,.45)
    # Overlapping, irregular lobes subtend only a few pixels at 1280 wide.
    k=idx.repeat(3)
    phi=np.repeat(rng.uniform(0,6.28,n),3)+np.tile([0.,1.9,4.7],n)
    mid=base[k]+np.outer(h[k]*np.tile([.69,.50,.56],n),UP)
    mid+=flat(phi)*(h[k]*np.tile([.04,.22,.21],n))[:,None]
    radius=h[k]*rng.uniform(.24,.34,len(k))
    ring=flat(phi[:,None]+np.arange(5)*1.25664)*rng.uniform(.81,1.17,(len(k),5,1))
    ring[:,:,2]=rng.uniform(-.2,.2,(len(k),5))
    rim=mid[:,None]+ring*radius[:,None,None]
    verts=np.concatenate([rim,(mid+np.outer(radius,UP))[:,None],(mid-np.outer(radius*.93,UP))[:,None]],1)
    faces=[(i,(i+1)%5,5) for i in range(5)]+[((i+1)%5,i,6) for i in range(5)]
    tint=rng.uniform(.19,.57,n)[k,None]+rng.normal(0,.059,(len(k),7))
    tint[:,5]+=.165
    tint[:,6]-=.18
    grove.add(verts,faces,k,np.clip(tint,.01,.92))
    mats,color=palette(ctx)
    # A minority of wartime survivors, the remaining saplings begin below ground.
    ratios=np.where(rng.random(n)<.15,rng.uniform(.28,.64,n),.021)
    key,nf=grove.bind(mats,base-.23*UP,ratios,'park slopes')
    def update(c):
        t=progress(c.year,1945.,1970.)
        key.value=t
        color.default_value=.44+.56*t
    update(ctx)
    ctx.on_frame(update)
    ctx.stats['park']=dict(estimated_trees=n,faces=nf)
    return key
