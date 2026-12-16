"""Fit a local projection surrogate for Blender's bundled Python and check on a denser grid."""
import numpy as np
from pyproj import Transformer
from pathlib import Path
tr=Transformer.from_crs(4326,2326,always_xy=True)
def values(n):
    x,y=np.meshgrid(np.linspace(-.45,.45,n),np.linspace(-.23,.34,n))
    a=np.array([(x**i*y**j).ravel() for i in range(5) for j in range(5-i)]).T
    b=np.column_stack(tr.transform((114.15+x).ravel(),(22.3+y).ravel()))-[835000,817000]
    return a,b
c=np.linalg.lstsq(*values(19),rcond=None)[0]
m,t=values(45)
err=np.linalg.norm(m@c-t,axis=1)
print('Max residual over 2025 control points, m:',max(err))
assert max(err)<.01
np.save(Path(__file__).with_name('xy.npy'),c)
