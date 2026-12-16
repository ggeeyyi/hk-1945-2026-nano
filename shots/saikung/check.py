"""Independent two-epoch module check. No scene creation or rendering."""
import model as m
import numpy as np
import hashlib
from time import perf_counter
from collections import defaultdict
class Check:
    shot='saikung'; sea=1.25
    def __init__(self,year):
        self.year=year
        self.faces=defaultdict(int)
        self.verts=defaultdict(list)
    def mesh(self,label,v,f,mat):
        self.faces[label]+=len(f)
        self.verts[label].extend(v)
    def cyl(self,label,a,b,radius,mat,n=0):
        self.faces[label]+=n+2
        self.verts[label].extend((a,b))
    def visible(self,y):return self.year>=y
if __name__=='__main__':
    from scipy.ndimage import label as components
    old,new=Check(1945),Check(2026)
    for c in old,new:
        start=perf_counter()
        m.build(c)
        print(c.year,'seconds',round(perf_counter()-start,3),'faces',sum(c.faces.values()),dict(c.faces))
        for label,v in c.verts.items():
            a=np.asarray(v)
            print(label,len(v),a.min(axis=0),a.max(axis=0),hashlib.sha256(a.tobytes()).hexdigest()[:16])
            assert np.isfinite(a).all()
        assert sum(c.faces.values())<250000
    assert set(old.faces)=={'Rhyolite / joints','Broken foreshore'}
    for key in old.verts:assert old.verts[key]==new.verts[key]
    for year in [1973.999,1974,1977.999,1978]:
        c=Check(year)
        m.build(c)
        assert ('Cofferdam core' in c.faces)==(year>=1974)
        assert ('Main dam rim' in c.faces)==('25t dolos' in c.faces)==(year>=1978)
        print('Visibility',year,list(c.faces))
    for u in np.unique(np.r_[np.linspace(0,1,360),np.linspace(0,1,480)]):
        old.u=new.u=u
        assert m.camera(old)==m.camera(new)
    print('Common trajectory verified including both normalized frame grids')
    x,y=np.meshgrid(np.arange(20700,22300,4),np.arange(7160,8400,4))
    terrain=[m.terrain(c,x,y,np.zeros_like(x)) for c in (old,new)]
    print('eye clearance (horizontal m)')
    for u in np.arange(11)*.1:
        old.u=new.u=u
        assert m.camera(old)==m.camera(new)
        (a,b,z),target,f=m.camera(old)
        pts=np.asarray(old.verts['Rhyolite / joints'])
        dist=np.hypot(a-pts[:,0],b-pts[:,1]).min()
        assert dist>2.
        print(round(float(u),2),a,b,z,round(float(dist),2))
    x=np.array([21860,21730,21620,21570,21480,21400,21300,21100,20900,20650,20200,19700])
    y=np.array([7660,7740,7800,7880,7930,7990,8050,8150,8260,8350,8550,8770])
    print('Drowned channel elevations, offshore to west')
    for c in old,new:
        z=m.terrain(c,x,y,np.zeros_like(x))
        print(c.year,z)
        if c is old:assert z.max()<c.sea
    # Check the full route on the 5 m grid, confined to the channel
    # corridor, so a positive result cannot be caused by circumnavigation.
    x,y=np.meshgrid(np.arange(16000,22251,5),np.arange(7500,9611,5))
    for c in old,new:
        t=m.terrain(c,x,y,np.zeros_like(x))
        connected,_=components(t<c.sea)
        a=connected[(8600-7500)//5,(16200-16000)//5]
        b=connected[(7700-7500)//5,(22100-16000)//5]
        assert a and b and (a==b)==(c is old)
        print('West to east open channel',c.year,a==b)
