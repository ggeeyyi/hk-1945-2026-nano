"""Estimated planting around the Botanical Gardens and former Victoria Barracks."""
import csv, json
import numpy as np
from geometry import ROOT
from .film import plot, Grove, palette, progress, flat, UP

def planting(ctx,rng):
    pts=[]
    for x,y,w,d,n in [(-1048,-1568,190,133,305),(-982,-1438,150,90,120),
                      (-794,-1476,178,125,236),(-648,-1527,132,103,135),
                      (-557,-1415,111,60,72),(-421,-1620,173,116,181),
                      (-268,-1618,154,105,142),(-158,-1534,135,82,76)]:
        a=rng.uniform(0,6.2832,n)
        r=np.sqrt(rng.random(n))
        seeds=np.c_[x+w*r*np.cos(a),y+d*r*np.sin(a)]
        pts.append(seeds.repeat(12,0)+rng.normal(0,10,(n*12,2)))
    roots,screen=plot(ctx)
    p=roots(*np.concatenate(pts).T)
    x,y=screen(p)
    z=p[:,2]
    p=p[(z>13)&(z<155)&(x>840)&(x<1300)&(y>395)&(y<665)]

    # Reserve footprints from all years at the rounded planting positions.
    i,j=np.rint(p[:,:2]+[1500,2100]).astype(int).T
    free=np.ones(len(i),bool)
    def box(x,y,w,d,angle=0):
        x+=1500
        y+=2100
        w=w*.5+4.8
        d=d*.5+4.8
        if angle:
            a=np.radians(angle)
            c,s=np.cos(a),np.sin(a)
            u,v=i-x,j-y
            free[(abs(u*c+v*s)<=w)&(abs(v*c-u*s)<=d)]=False
        else:
            free[(i>=int(x-w))&(i<int(x+w)+2)&(j>=int(y-d))&(j<int(y+d)+2)]=False

    with np.load(ROOT/'assets/city/data.npz') as city:
        x,y=city['x'],city['y']
        ix=np.unique(city['ix'][(x>-1580)&(x<570)&(y>-2210)&(y<-840)])
        v,o=city['xy'],city['offset'][:-1]
        lo,hi=[f.reduceat(v,o)[ix] for f in (np.minimum,np.maximum)]
        for center,size in zip((hi+lo)*.5,hi-lo):box(*center,*size)
    for name in ('central','east'):
        with (ROOT/'assets'/name/'clear.csv').open(encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):
                lon,lat,w,d,a=(float(row[k]) for k in ('lon','lat','width','depth','deg'))
                box(*ctx.xy(lon,lat),w,d,a)
    for a in json.loads((ROOT/'assets/east/historic.json').read_text()).values():
        box(a['x'],a['y'],a['w'],a['d'],a['a'])
    p=p[free]
    return p[np.unique(np.floor(p[:,:2]/4),axis=0,return_index=True)[1]]

def build(ctx):
    if ctx.shot!='peak':return
    rng=np.random.default_rng(213523)
    U=rng.uniform
    base=planting(ctx,rng)
    n=len(base)
    if not n:return
    idx=np.arange(n)
    h=U(3.9,7.6,n)*np.clip(1-(base[:,0]+1070)/2850,.68,1)
    h[rng.random(n)<.31]*=.52
    g=Grove()
    g.twig(base-.9*UP,base+np.outer(h*.67,UP),idx,h*.021,.45)

    # Three irregular lobes per crown.
    k=idx.repeat(3)
    phi=(U(0,6.28,n)[:,None]+[0,1.9,4.7]).ravel()
    def scale(a):return (h[:,None]*a).reshape(-1,1)
    mid=base[k]+scale([.69,.50,.56])*UP+flat(phi)*scale([.04,.22,.21])
    radius=h[k]*U(.24,.34,3*n)
    ring=np.zeros((3*n,7,3))
    ring[:,:5]=flat(phi[:,None]+np.arange(5)*1.25664)*U(.81,1.17,(3*n,5,1))
    ring[:,:5,2]=U(-.2,.2,(3*n,5))
    ring[:,5:,2]=[1,-.93]
    lobes=mid[:,None]+ring*radius[:,None,None]
    faces=[(i,(i+1)%5,5) for i in range(5)]+[((i+1)%5,i,6) for i in range(5)]
    tint=U(.19,.57,n)[k,None]+rng.normal(0,.059,(3*n,7))
    g.add(lobes,faces,k,np.clip(tint+[0,0,0,0,0,.165,-.18],.01,.92))
    mats,color=palette(ctx)
    ratios=np.where(rng.random(n)<.15,U(.28,.64,n),.021)
    key,nf=g.bind(mats,base-.23*UP,ratios,'park slopes')
    @ctx.on_frame
    def update(c):
        key.value=t=progress(c.year,1945,1970)
        color.default_value=.44+.56*t
    update(ctx)
    ctx.stats['park']=dict(estimated_trees=n,faces=nf)
    return key
