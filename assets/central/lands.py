"""Read-only window into the shared LandsD Building Outline extract."""
import geopandas as gp
from pyproj import Transformer
from shapely.geometry.polygon import orient
import math, sys
to_ll = Transformer.from_crs(2326,4326,always_xy=True).transform
df=gp.read_parquet('assets/age/buildings.parquet').cx[833500:834955,815280:816800].copy()
df.index=df.id
def inspect(i,r):
    g=r.geometry
    p=g if g.geom_type=='Polygon' else max(g.geoms,key=lambda o:o.area)
    rect=p.minimum_rotated_rectangle
    co=list(rect.exterior.coords)
    ang = (math.degrees(math.atan2(co[1][1]-co[0][1],co[1][0]-co[0][0]))+180)%180
    width, depth = math.dist(co[0],co[1]),math.dist(co[1],co[2])
    if 45<=ang<135:
        ang -= 90
        width,depth=depth,width
    elif ang>=135:
        ang-=180
    cx,cy=rect.centroid.coords[0]
    lon,lat=to_ll(cx,cy)
    shape = [[round(x-cx,2),round(y-cy,2)] for x,y in orient(p.simplify(.6)).exterior.coords[:-1]]
    return dict(id=str(i),name=str(r['name']),h=float(r.height),base=float(r.base_mpd),top=float(r.top_mpd),w=round(width,2),d=round(depth,2),ang=round(ang,2),year=str(r.year),lon=round(lon,7),lat=round(lat,7),poly=shape)
if __name__=='__main__':
    for i,r in df.sort_values('height',ascending=False).iterrows():
        if len(sys.argv)>1:
            if str(i) in sys.argv[1:]: print(inspect(i,r))
        elif r.height>148 or any(w in str(r['name']).lower() for w in ['city hall','high block','low block','mandarin','post office','court of final','cathedral','building of the court','hong kong club','central pier','star ferry','bank of china','government house','murray','alexandra','chater','wheelock','prince','exchange','world-wide','worldwide','world wide','finance centre','hong kong station','ifc','wharf','ferry pier']):
            c=inspect(i,r)
            print(i, r['name'], r.year, round(r.height,1), round(r.base_mpd,1), c['lon'], c['lat'],c['w'],c['d'],c['ang'])
