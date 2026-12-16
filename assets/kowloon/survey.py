"""Read our window of LandsD geometry from the shared CSDI snapshot."""
from pathlib import Path
import sys
import pyogrio
from shapely.affinity import translate
from shapely.geometry.polygon import orient
from pyproj import Transformer
import math, json

root = Path("assets/kowloon")
path = next(Path('data/age').glob('Building*.gpkg'),'/vsizip/data/age/building.zip')
to_geo = Transformer.from_crs(2326,4326,always_xy=True).transform
lands = pyogrio.read_dataframe(path,layer='Building',bbox=(833000,816840,838800,820950))
lands = lands.set_index("BuildingID")
def polygon(g):
    if g.geom_type=="MultiPolygon": g=max(g.geoms, key=lambda p:p.area)
    return orient(translate(g,xoff=-835000,yoff=-817000),1)

def report():
    import re
    selected=lands[(lands.TopHeight>185)|(lands.BuildingNameEN.fillna("").str.contains(r"CULTURAL CENTRE|PENINSULA|MUSEUM|OCEAN TERMINAL|WEST KOWLOON|GATEWAY|HARBOUR CITY|REGENT|NEW WORLD|K11|VICTORIA DOCKSIDE|ICC|STAR FERRY|HERITAGE|SIGNAL TOWER|M\+|CLOCK TOWER|ELEMENTS|PALACE|THE ARCH|HARBOURSIDE|SORRENTO|WATERFRONT|CULLINAN|UNION SQUARE|AVENUE OF STARS|ART PARK",case=False))]
    for id,r in selected.sort_values('TopHeight',ascending=False).iterrows():
        if r.geometry is None: continue
        g=polygon(r.geometry)
        p=g.centroid
        print('%8d %-35s %4d %4d %6.1f %5.1f %5s %6d'%(id,r.BuildingNameEN,p.x,p.y,r.TopHeight,r.BaseHeight,r.Storeys,g.area))
def shape(ids):
    for id in ids:
        r=lands.loc[id]
        poly=polygon(r.geometry)
        print(id,r.BuildingNameEN,r.TopHeight,r.BaseHeight,tuple(round(i,7) for i in to_geo(poly.centroid.x+835000,poly.centroid.y+817000)),[(round(x,1),round(y,1)) for x,y in poly.simplify(2).exterior.coords[:-1]])

if __name__=='__main__':
    if len(sys.argv)>1: shape(list(map(int,sys.argv[1:])))
    else: report()
