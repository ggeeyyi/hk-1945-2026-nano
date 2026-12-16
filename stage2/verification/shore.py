"""External map samples and internal survey cross-checks. Run from the project root."""
from check import ROOT,HERE,getrows,write,year
import inspect,json,sys,io,zipfile
from pathlib import Path
from types import SimpleNamespace
import pyproj
import numpy as np
import shapely as sh
from scipy import ndimage
from PIL import Image
from assets.coast.coast import land,zones
from stage2.coast.film import prepare,_he08,_berths

proj=pyproj.Transformer.from_crs(4326,2326,always_xy=True)
def xy(lon,lat):
    x,y=proj.transform(float(lon),float(lat))
    return x-835000,y-817000
def grid(x,y,dem):
    X,Y=np.meshgrid(x,y)
    i=np.clip(np.rint((X-dem["x0"])/dem["step"]).astype(int),0,dem['z'].shape[1]-1)
    j=np.clip(np.rint((Y-dem["y0"])/dem["step"]).astype(int),0,dem['z'].shape[0]-1)
    ctx=SimpleNamespace(sea=1.25,xy=xy,stats={})
    z,bind=prepare(ctx,X,Y,dem['z'][j,i],np.zeros_like(X,dtype=bool),[])
    dates=inspect.getclosurevars(bind).nonlocals['arrival']
    def levels(t):
        s=np.clip(((t+.34)-dates)/.34,0,1)
        return -.9+(np.minimum(z,6.5)+.9)*s**2*(3-2*s)
    return X,Y,dates,levels,ctx.stats

def compare(dem):
    X,Y,a,z,stats=grid(np.arange(-5487.5,10500,25.),np.arange(-5487.5,8300,25.),dem)
    result=[]
    prev=np.zeros_like(X,dtype=bool)
    for t in (1945,1947,1955,1963,1965,1970,1975,1985,1995,2005,2015,2026):
        L=land(t)
        sh.prepare(L)
        p=sh.contains_xy(L,X,Y)
        q=z(t)>1.25
        beyond=ndimage.distance_transform_edt(p)+ndimage.distance_transform_edt(~p)
        result.append([t,int(p.sum()),int(q.sum()),int((q&~p).sum()),int((p&~q).sum()),
                       round(np.count_nonzero(q^p)*25**2/1e6,5),int(((p^q)&(beyond>2)).sum()),
                       int((prev&~q).sum())])
        prev=q
    write("area.csv","year polygon_dry film_dry film_only polygon_only xor_km2 beyond_50m regress",result)
    footprints={p['key']:p['footprint'].area/1e4 for p in zones()}
    # CEDD publishes project land areas, including stages, not precision polygons.
    reference={'cri':20,'crii':5.3,'wci':7}
    write("hectares.csv","phase CEDD_ha footprint_ha difference_ha",[
        [k,v,round(footprints[k],3),round(footprints[k]-v,3)] for k,v in reference.items()])
    return dict(samples=X.size,stats=stats,regressions=sum(r[-1] for r in result),
                max_difference_km2=max(r[-3] for r in result))

def berth(dem):
    x,y=xy(114.1618,22.283058)
    X,Y,a,z,_=grid(x+np.arange(-62,62.01,1.),y+np.arange(-81,81.01,1.),dem)
    rot=np.deg2rad(16.)
    lines=[]
    for t in (1954,1955,1965,1985,2007.9,2008.5,2011):
        for u in (-15.,0.,15.):
            v=np.arange(-38,46.1,.5)
            dx=u*np.cos(rot)+v*np.sin(rot)
            dy=-u*np.sin(rot)+v*np.cos(rot)
            base=sh.contains_xy(land(t),x+dx,y+dy)
            patch=ndimage.map_coordinates(z(t),[dy+81,dx+62],order=1)>1.25
            def extent(m):
                return v[m].max() if np.any(m) else ''
            lines.append([t,u,extent(base),extent(patch),int(np.all(patch[v<-18.5])),int(np.all(~patch[v>0]))])
    write("queen.csv","year lateral_m last_stage1_dry_v last_film_dry_v rear_dry front_wet",lines)

def points():
    t=getrows('timeline.csv')
    d=np.load(ROOT/'assets/city/first.npy').astype(float)+1900
    d1=d.copy()
    with np.load(ROOT/"stage2/coast/arrival.npz") as a:
        d.flat[a['flat']]=a['year']
    rec=[]
    for r in t:
        if r['grade']!='A' and not r['id'].startswith(('coast_','east_old')): continue
        x,y=xy(r['lon'],r['lat'])
        i,j=round((x+5500)/4),round((y+5500)/4)
        if min(i,j)<0 or i>=d.shape[1] or j>=d.shape[0]: continue
        start=max(1945,year(r['start'],1945))
        xx,yy=np.array([x]),np.array([y])
        date=np.array([d[j,i]])
        _he08(xx,yy,date)
        _berths(SimpleNamespace(xy=xy),xx,yy,date,np.array([4.]))
        rec.append([r['id'],r['grade'],round(x,3),round(y,3),start,int(d1[j,i]),round(float(date[0]),3),int(date[0]>start)])
    write("sites.csv","id grade x y first_or_done st1_date st2_date st2_after",rec)
    # G036. Check only for duplicate and near-duplicate centre points among
    # contemporary A and former dockyard C structures. This is not a wall test.
    ends={r['id']:year(r['end'],9999) for r in t}
    old=[]
    for p in rec:
        if p[1]!='C':continue
        def near(q):
            return p[0]!=q[0] and q[1]!='B' and max(p[4],q[4]) < min(ends[p[0]],ends[q[0]])
        gap,other=min((np.hypot(p[2]-q[2],p[3]-q[3]),q[0]) for q in rec if near(q))
        old.append([p[0],other,round(float(gap),2)])
    write("barracks.csv","id other nearest_contemporary_m",old)
    with np.load(ROOT/'assets/city/data.npz') as ar:
        xx,yy=ar['x'],ar['y']
        i=np.rint((xx+5500)/4).astype('i')
        j=np.rint((yy+5500)/4).astype('i')
        ok=(i>=0)&(j>=0)&(i<d.shape[1])&(j<d.shape[0])
        sample=d[j[ok],i[ok]]
        _he08(xx[ok],yy[ok],sample)
        _berths(SimpleNamespace(xy=xy),xx[ok],yy[ok],sample,np.full(len(sample),4.))
        starts=np.maximum(1945,ar['start'][ok])
        late=np.flatnonzero(sample>starts)
        names=[r['id'] for r in t if r['id'].startswith('age_')]
        write('late_parcels.csv','id x y start land_date',[
            [names[i],xx[i],yy[i],starts[k],round(sample[k],4)] for k,i in zip(late,np.flatnonzero(ok)[late])])
        print('C centres checked',len(sample),'later than start',len(late))
    return {k:[sum(r[1]==k for r in rec),sum(r[1]==k and r[-1] for r in rec)] for k in 'ABC'}

if __name__=='__main__':
    with np.load(ROOT/'assets/terrain/dem.npz') as f:dem=dict(f)
    s=compare(dem)
    berth(dem)
    s['sites_in_area_and_late']=points()
    (HERE/'shore.json').write_text(json.dumps(s,indent=2)+'\n')
    print(s)
