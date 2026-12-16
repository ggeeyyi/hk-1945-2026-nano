"""Run on the compute node in Blender 4.5. Mesh submission audit, no render."""
import csv, datetime as dt, json, sys, hashlib, math
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"tools/stage1"))
from geometry import Context,module
from timing import frame_year,peakframe
from look import sky

K=module(ROOT/'assets/kaitak/model.py')
T=module(ROOT/'shots/tst/model.py')
with (ROOT/'timeline.csv').open(encoding='utf-8-sig') as src:
    subset=[r for r in csv.DictReader(src) if r["id"].startswith(("kaitak_","tst_"))]
rows={r["id"]:r for r in subset}
assert len(rows)==len(subset)==31
close=1998+(dt.date(1998,7,6)-dt.date(1998,1,1)).days/365
assert abs(K.CLOSE-close)<1e-10
dates=lambda v: float(v.replace("估计","")) if v else 9999.
intervals={k:[dates(r["start"]),dates(r["end"])] for k,r in rows.items()}
# The timeline is in calendar years. Its strip31 note gives the exact boundary.
assert intervals["kaitak_strip31"][1]==intervals["kaitak_disused"][0]==1998
assert "1998年7月6日" in rows["kaitak_strip31"]["notes"]
intervals["kaitak_strip31"][1]=intervals["kaitak_disused"][0]=close
extra={"kaitak_parked":[1958,close],"kaitak_oldfield":[1945,1958],"kaitak_northapron":[1958,2010]}
intervals.update(extra)

class Recorder(Context):
    def __init__(self,frame,rev,year=None):
        super().__init__(frame,rev,year)
        self.count=Counter()
        self.pavement=[]
    def mesh(self,name,verts,faces,mat):
        if len(verts)>=3 and len(faces):
            self.count[name]+=1
    def box(self,name,center_xyz,size_xyz,mat,rot=0):
        # Corridor and jet bridges share the terminal mesh key in the model.
        if name=='kaitak_terminal' and size_xyz in ((21,140,7),(6,63,4),(9,10,6)):
            self.count['kaitak_apron']+=1
        if name in ('kaitak_strip13','kaitak_strip31','kaitak_disused') and size_xyz[1:]==(61,.10):
            self.pavement.append(size_xyz[0])
        super().box(name,center_xyz,size_xyz,mat,rot)

results=[]
errors=[]
warnings=[]
def inspect(frame,rev,mode,y=None):
    c=Recorder(frame,rev,y)
    if c.shot=="tst":sky(c)
    K.build(c)
    near=c.shot=='tst'
    (T.build if near else T.build_harbour)(c)
    expected={k for k,(a,z) in intervals.items() if a<=c.year<z}
    if near:
        # Reverse shot deliberately excludes the airport and its landside assets.
        expected={n for n in expected if n.startswith("tst_") or n in (
            "kaitak_north","kaitak_south","kaitak_canopy","kaitak_sail","kaitak_freight","kaitak_containers")}
    else:
        expected.discard("tst_deck")
    observed=set(c.count)
    report=dict(shot=c.shot,frame=frame,revision=rev,year=c.year,mode=mode,
        pavement_m=c.pavement,calls=dict(sorted(c.count.items())))
    results.append(report)
    def fail(reason):
        errors.append([mode,frame,c.year,reason])
    for k in sorted(observed-expected):
        fail("unexpected or outside date window "+k)
    for k in sorted(expected-observed):
        if k=="kaitak_sail":
            warnings.append([mode,frame,c.year,"seeded wooden fleet dwindled to zero before upper bound"])
        else:
            fail("missing "+k)
    length=[] if near or c.year<1958 or c.year>=2010 else [2529 if c.year<1974 else 3390]
    if c.pavement!=length: fail("pavement length "+str(c.pavement))
    if c.count["kaitak_apron"] not in (0,9):fail("partial jet bridge set")

for y in range(1945,2027):
    inspect(peakframe(y),5,"year",y)
for y in sorted({v for pair in intervals.values() for v in pair if 1945<v<=2026}):
    if y==close:continue
    inspect(peakframe(y)-1,2,"frame_before")
    inspect(peakframe(y),5,"frame_on")
for y in [math.nextafter(close,-math.inf),close,math.nextafter(close,math.inf)]:
    inspect(peakframe(close),2,"close",y)
for f in [peakframe(close)-1,peakframe(close)]:
    inspect(f,2,"close_frame")
for f in (361,541,720,5041,5251,5460,7261,7711,8160):
    inspect(f,4,"shot_sample")
for y in (2005.999999,2006.):
    inspect(7261,3,"deck_boundary",y)
years=[r for r in results if r["mode"]=="year"]
summary={}
for k in intervals:
    yy=[r["year"] for r in years if k in r["calls"]]
    summary[k]=[min(yy),max(yy),len(yy)] if yy else []
closure=[{**{k:r[k] for k in ("mode","frame","year","pavement_m")},
          "operating":"kaitak_strip31" in r["calls"],"parked_mesh_calls":r["calls"].get("kaitak_parked",0),
          "disused":"kaitak_disused" in r["calls"]} for r in results if r["mode"].startswith("close")]
evidence={"checked":len(results),"timeline_rows":len(rows),"yearly":len(years),
          "sources":{f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in (
             "tools/stage1/geometry.py","tools/stage1/timing.py","assets/kaitak/model.py","shots/tst/model.py")},
          "timeline":subset,"intervals":intervals,"year_min_max_count":summary,"closure":closure,
          "errors":errors,"warnings":warnings,"cases":results}
(HERE/"results.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+"\n")
print("cases",len(results),"annual",len(years),"rows",len(rows))
for k,v in summary.items():print(k,v if v else "near view only")
print("closure",closure)
print("warnings",warnings)
print("errors",errors)
assert not errors
print("PASS")
