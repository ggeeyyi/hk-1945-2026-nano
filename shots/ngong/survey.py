"""Read only the shared PBF and DTM. Report survey controls for the hand-built model."""
import numpy as np
import pyproj
from pyproj.enums import TransformDirection
DEM=np.load('assets/terrain/original5.npy',mmap_mode='r')
tr=pyproj.Transformer.from_crs(4326,2326,always_xy=True)
def xyz(lon,lat):
    xe,yn=tr.transform(lon,lat)
    x,y=xe-835000,yn-817000
    return round(x,2),round(y,2),int(DEM[round((y+17000)/5),round((x+35000)/5)])
if __name__=='__main__':
    import osmium
    nodes=[2335541040,1234252768,2335541110]
    ways=[45659816,396857659,224759250,1445426652,46486825,486775882,26351045]
    seen=set()
    for o in osmium.FileProcessor('data/osm/hk.osm.pbf').with_locations().with_filter(osmium.filter.IdFilter(nodes+ways)):
        if o.is_node() and o.id in nodes:
            seen.add(o.id)
            x,y=o.location.lon,o.location.lat
            print('node',o.id,x,y,xyz(x,y),dict(o.tags))
        if o.is_way() and o.id in ways:
            seen.add(o.id)
            pts=np.array([xyz(n.lon,n.lat) for n in o.nodes])
            print('way',o.id,dict(o.tags))
            if o.id==26351045:print(pts[:4])
            elif o.id in [396857659,45659816]:
                points=pts[:-1,:2]
                p=points.mean(axis=0)
                a=points-p
                sol=np.linalg.lstsq(np.column_stack((a*2,np.ones(len(a)))),np.sum(a*a,axis=1),rcond=None)[0]
                print('Circle centre',sol[:2]+p,'radius',np.sqrt(sol[2]+np.dot(sol[:2],sol[:2])))
            elif o.id in [224759250,1445426652]:
                print(pts,'Bearing from top',np.degrees(np.arctan2(*(pts[0,:2]-pts[-1,:2]))))
            else:
                print(pts)
                print('Bounding centre',(pts[:,:2].min(axis=0)+pts[:,:2].max(axis=0))*.5)
    assert seen==set(nodes+ways)
