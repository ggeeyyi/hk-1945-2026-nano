"""Rasterize land at grid vertices. Keep the high resolution centre of Victoria Harbour separate."""
from pathlib import Path
import sys, numpy as np
from rasterio.features import rasterize
from affine import Affine
from shapely import box
sys.path.insert(0,str(Path.cwd()))
from assets.coast.coast import land
D=Path('assets/city')
if 'init' in sys.argv:
    a=rasterize([(land(2026),1)],out_shape=(4801,6376),transform=Affine(10,0,-35005,0,10,-17005),dtype='uint8')
    np.save(D/'land.npy',a)
    print('land area sq km',a.sum()/10000,flush=True)
else:
    extent=box(-5500,-5500,10500,8300)
    for year in range(1945,2027):
        shapes=land(year).intersection(extent)
        a=rasterize([(shapes,1)],out_shape=(3451,4001),transform=Affine(4,0,-5502,0,4,-5502),dtype='uint8')
        if year==1945: first=np.full(a.shape,255,np.uint8)
        first[(a>0)&(first==255)]=year-1900
        if year%5==0 or year==2026:print(year,'land sq km',a.sum()*16/1e6,flush=True)
        if year in (1945,1955,1965,1975,1985,1995,2005,2015,2026):
            np.save(D/f'shore-{year}.npy',a)
    np.save(D/'first.npy',first)
