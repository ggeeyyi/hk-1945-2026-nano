"""Terrain grid arrival versus parcel centres. Conservative check at start-of-year."""
from pathlib import Path
exec((Path.cwd()/'stage2/coast/test.py').read_text().split('summary=[]')[0])
A=np.empty(X.size,'f')
ob.data.attributes['hk_land_year'].data.foreach_get('value',A)
A=A.reshape(X.shape)
d=np.load(root/'assets/city/data.npz')
cx=d['x'].astype('d')
cy=d['y'].astype('d')
t=np.maximum(1945,d['start'].astype('d'))
h=d['h']
ix=x.searchsorted(cx)-1
iy=y.searchsorted(cy)-1
u=(cx-x[ix])/(x[ix+1]-x[ix])
v=(cy-y[iy])/(y[iy+1]-y[iy])
bearing=math.radians(58.2)
along=(cx+1830.42)*math.sin(bearing)+(cy+1521.283)*math.cos(bearing)
across=(cx+1830.42)*math.cos(bearing)-(cy+1521.283)*math.sin(bearing)
vis=(along>0)&(abs(across)<.72*along)
def sample(year):
    height=np.zeros_like(cx)
    for J,a in ((iy,1-v),(iy+1,v)):
        for I,b in ((ix,1-u),(ix+1,u)):
            f=np.clip((year-A[J,I])/.34+1,0,1)
            height+=a*b*(-.9+(np.minimum(6.5,Z[J,I])+.9)*f*f*(3-2*f))
    return height
at=sample(t)
modern_z=sample(2026.)
invalid=vis&(at<1.25)
out=dict(test_centres=int(vis.sum()),below_at_start=int(invalid.sum()),permanently_below=int((invalid&(modern_z<1.25)).sum()),
    below_3mo_after=int((vis&(sample(t+.25)<1.25)).sum()),below_after_rise=int((vis&(sample(t+1.35)<1.25)).sum()))
print(out)
order=np.argsort(-h[invalid])[:16]
print(np.stack((cx[invalid],cy[invalid],t[invalid],h[invalid],at[invalid],modern_z[invalid]),axis=-1)[order].round(2))
(root/'stage2/coast/sites.json').write_text(json.dumps(out,indent=2))
