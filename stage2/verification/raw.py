"""Read the source layers delivered by LandsD/BD directly, not any generated city data."""
import os, io, csv, re, json, zipfile, sqlite3
from pathlib import Path
import pyproj
import shapely as sh
import numpy as np
import osmium

HERE=Path(__file__).resolve().parent
with open("timeline.csv",encoding="utf-8-sig") as f:
    targets=[x for x in csv.DictReader(f) if x["grade"]=="A"]
proj=pyproj.Transformer.from_crs(4326,2326,always_xy=True)
points=sh.points(np.asarray([proj.transform(float(x["lon"]),float(x["lat"])) for x in targets]))
gpkg=next(Path("data/age").glob("*.gpkg"))
conn=sqlite3.connect(f"file:{gpkg}?mode=ro&immutable=1",uri=True)
index=conn.execute("SELECT name FROM sqlite_master WHERE name LIKE 'rtree_Building%'").fetchall()
print(index[:4])
cols="OBJECTID,BuildingID,BuildingNameEN,BuildingBlockType,BaseHeight,TopHeight,geom"
def parse(blob):
    # OGC GeoPackage header and optional envelope, followed by WKB
    offset=8+[0,32,48,48,64][(blob[3]>>1)&7]
    return sh.from_wkb(blob[offset:])

eligible=sh.STRtree(points)
lt={x["id"]:[] for x in targets}
op={x["id"]:[] for x in targets}
with zipfile.ZipFile("data/age/bd.zip") as z:
    for row in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]),encoding="utf-8-sig")):
        try:
            p=sh.Point(proj.transform(float(row["LONGITUDE"]),float(row["LATITUDE"])))
        except (KeyError,ValueError,TypeError):
            continue
        for j in eligible.query(p,predicate="dwithin",distance=105):
            op[targets[j]["id"]].append([round(points[j].distance(p),2),row["NSEARCH3_E"],row["NSEARCH2_E"],row["ADDRESS_E"]])

byid,byobj={},{}
for item in targets:
    b=re.search(r"BuildingID\s*(\d+)",item["notes"])
    if b: byid.setdefault(int(b[1]),[]).append(item["id"])
    o=re.search(r"OBJECTID\s*([\d,]+)",item["notes"])
    if o:
        for num in o[1].split(","): byobj.setdefault(int(num),[]).append(item["id"])

def include(j,rec,feature,g):
    k=targets[j]["id"]
    tagged=k in byid.get(rec[1],[]) or k in byobj.get(rec[0],[])
    if not tagged and sh.distance(g,points[j])>35: return
    h=None if None in rec[4:6] else round(rec[5]-rec[4],2)
    lt[k].append([not tagged,round(points[j].distance(g),2), round(points[j].distance(g.centroid),2),h,*rec[:6]])

for rec in conn.execute(f"SELECT {cols} FROM Building WHERE Status='Active'"):
    if not rec[-1]:continue
    g=parse(rec[-1])
    for j in eligible.query(g,predicate="dwithin",distance=210):
        include(j,rec,None,g)

oc={}
ways={int(n) for x in targets for n in re.findall("openstreetmap.org/way/(\\d+)",x["source"])}
class Ways(osmium.SimpleHandler):
    def way(self,w):
        if w.id in ways:oc[str(w.id)]=dict(w.tags)
Ways().apply_file('data/osm/hk.osm.pbf')
for k in lt:lt[k].sort(key=lambda r:r[:3])
for k in op:op[k].sort()
with (HERE/"survey.json").open("w") as f:
    json.dump({"layers":{"landsd":["not_id_match","distance_m","centroid_distance_m","height","OBJECTID","BuildingID","BuildingNameEN","BuildingBlockType","BaseHeight","TopHeight"],
                         "bd":["distance_m","op_date","op_number","address"]},
               "landsd":lt,"bd":op,"osm":oc},f,ensure_ascii=False)
print("LandsD, BD and OSM candidates",sum(map(bool,lt.values())),sum(map(bool,op.values())),len(oc))
