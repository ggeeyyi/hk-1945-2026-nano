"""Small georeferenced data masks for the material on the ground."""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image
d=Path('assets/city')
a=np.load(d/'data.npz')
roads=np.load('assets/osm/roads.npy',mmap_mode='r')
for t in (1945,1955,1965,1975,1985,1995,2005,2015,2026):
    m=(a['start']<=t)&(a['end']>t)
    x=((a['x'][m]+5500)/8).round().astype(int)
    y=((a['y'][m]+5500)/8).round().astype(int)
    city=np.zeros((1726,2001),'f')
    np.add.at(city,(y,x),1)
    city=np.minimum(1,gaussian_filter(city,6.)*34.)
    # A general street/yard tone. Only the contemporary frame uses the OSM road mask.
    im=Image.fromarray((city*180).astype('uint8')).resize((4001,3451),Image.Resampling.BILINEAR)
    val=np.array(im)
    if t==2026:
        good=(roads[::2,::2]>0)&(val>25)
        val[good]=255
    Image.fromarray(val[::-1]).save(d/f'surface-{t}.png',compress_level=1)
