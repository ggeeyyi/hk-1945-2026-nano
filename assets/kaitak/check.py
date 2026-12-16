"""Validate phase-one placement against shared year-specific coastline and timing."""
from pathlib import Path
import math, csv, sys, re
import numpy as np
import shapely as S
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from assets.coast.coast import land
from assets.kaitak import model as m

def ring(x,y,a,w,d):
    return S.Polygon([(x+u*math.cos(a)-v*math.sin(a),y+u*math.sin(a)+v*math.cos(a))
                      for u,v in [(-w,-d),(w,-d),(w,d),(-w,d)]])

class Probe:
    def __init__(self,year,frame):
        self.year,self.frame,self.shot,self.sea,self.round=year,frame,'peak',1.25,2
        self.heights={}
        self.plan={}
        self.vessels=[]
    def z(self,x,y):return 5
    def visible(self,start,end=None):
        return self.year>=start and (not end or self.year<end)
    def collect(self,name,foot,top):
        self.heights[name]=max(self.heights.get(name,-1),top)
        if foot is not None and foot.area>3:
            self.plan.setdefault(name,[]).append(foot)
    def box(self,name,center,size,mat,rot=0):
        x,y,z=center;w,d,h=size
        self.collect(name,ring(x,y,rot,w/2,d/2),z+h/2)
    def mesh(self,name,vs,fs,mat):
        self.collect(name,S.MultiPoint([p[:2] for p in vs]).convex_hull,max(p[2] for p in vs))
    def poly(self,name,pts,z,h,mat):self.collect(name,S.Polygon(pts),h)
    def cyl(self,name,a,b,r,mat,n=12,r2=None):
        self.collect(name,S.LineString([a[:2],b[:2]]).buffer(max(r,r2 or 0)),max(a[2],b[2]))
    def sphere(self,name,p,r,mat,n=12):
        self.collect(name,S.Point(p[:2]).buffer(max(r[:2])),p[2]+r[2])

def frame(year):
    return int((18+60*(year-1945)/81)*60)+1
vessels={'kaitak_sail','kaitak_freight','kaitak_containers','kaitak_liners'}
catalog={r['id']:r for r in csv.DictReader((Path(__file__).parent/'rows.csv').open())}
start=lambda r:int(re.sub('[^0-9]','',r['start']))
end=lambda r:int(re.sub('[^0-9]','',r['end'])) if r['end'] else 2027
hull=m.hull
def collect_hull(f,l,w,h,mat,waterline):
    f.ctx.vessels.append((f.key,ring(f.x,f.y,f.rot,l*.5,w*.5)))
    hull(f,l,w,h,mat,waterline)
m.hull=collect_hull
errors=[]
for yr in (1945,1955,1958,1965,1972,1974,1975,1976,1985,1991,1995,1998.4,1998.6,2005,2015,2026):
    c=Probe(yr,frame(yr))
    m.build(c)
    shore=land(yr)
    S.prepare(shore)
    print(yr,'vessel_count',len(c.vessels),'facesets',len(c.plan))
    for name,ps in c.plan.items():
        if name in catalog:
            row=catalog[name]
            assert yr>=start(row) and (yr<end(row) or name=='kaitak_strip31' and yr<m.CLOSE), (name,yr)
            if row['grade']=='A':
                print('   ',name,'height',round(c.heights[name]-m.BASE,2))
                assert abs(c.heights[name]-m.BASE-float(row['height']))<.01
        merged=S.union_all(ps)
        onshore=name not in vessels
        mismatch=merged.difference(shore) if onshore else merged.intersection(shore)
        if mismatch.area>1:
            errors.append((yr,name,'coast',mismatch.area))
            print('   ',name,'placement mismatch m2',round(mismatch.area),
                 'bounds',np.round(mismatch.bounds).tolist())
    for i,(name,poly) in enumerate(c.vessels):
        for other,q in c.vessels[:i]:
            if poly.intersects(q):
                errors.append((yr,name,other,i))
                print('   ',name,other,'vessel overlap',i,round(poly.intersection(q).area))
assert not errors,errors
print('All 16 dated placement tests passed')
