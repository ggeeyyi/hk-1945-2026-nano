"""Extract OSM linework for the dam, breakwater and Po Pin Chau. © OSM contributors, ODbL 1.0."""
from pathlib import Path
import json, pyproj, numpy as np
trans = pyproj.Transformer.from_crs(4326,2326,always_xy=True)
def xy(x,y):
    a,b=trans.transform(x,y)
    return round(a-835000,1),round(b-817000,1)
def ll(x,y):
    a,b=trans.transform(x+835000,y+817000,direction='INVERSE')
    return round(a,7),round(b,7)
if __name__=='__main__':
    import pyogrio
    ways={'85848325','103001305','103988443','548349798','548349800','967753401'}
    p=Path('shots/saikung/outline.json')
    data=pyogrio.read_dataframe('data/osm/hk.osm.pbf',layer='lines',bbox=(114.369,22.356,114.383,22.367),columns=['osm_id'])
    out=[]
    for _,r in data.iterrows():
        if r.osm_id not in ways:continue
        coords=[xy(x,y) for x,y in r.geometry.coords]
        pts=[(x,y) for x,y in coords if 21100<x<22275 and 7180<y<8250]
        if not pts:continue
        out.append([r.osm_id,pts])
    assert {row[0] for row in out}==ways
    p.write_text(json.dumps(out,separators=(',',':'),allow_nan=False))
    for way,pts in out:
        print(way,len(pts),pts[:3],pts[-1])
    print('Photo reference positions',xy(114.378630,22.359115),xy(114.377216,22.358175))
    print('Main dam, cofferdam, stack',ll(21402,7976),ll(21755,7742),ll(22015,7370))
