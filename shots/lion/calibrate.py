"""Fit the 25 July 2019 reference from the Lands Department DTM without rendering."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.optimize import least_squares
from pyproj import Transformer
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[2]
summits=[[2080,6675,492],[2135,6675,493],[2325,6760,496]]
dem=np.load(ROOT/'assets/terrain/original5.npy',mmap_mode='r')
tr=Transformer.from_crs(4326,2326,always_xy=True)
# Manually read from the 720x405 Nhk9 landscape, points on the HK Island ridge, not buildings.
px=np.array([0,9,23,40,58,86,115,139,155,184,218,242,263,292,320,346,364,390,416,443,468,491,515,537,563,580,614,628])
py=np.array([137,138,132,134,133,138,134,133,136,146,137,140,146,138,143,149,147,146,138,138,145,139,135,144,141,150,163,165])
def fit(src):
    az=np.linspace(130,249.98,6000)
    radius=np.arange(6000,16200,10)[:,None]
    x,y,z=src
    slopes=[]
    for part in np.array_split(az,40):
        c=np.deg2rad(part)[None,:]
        row=(y+17000+np.cos(c)*radius)/5
        col=(x+35000+np.sin(c)*radius)/5
        a=map_coordinates(dem,(row,col),output=np.float32,order=1)
        slopes.extend(np.amax((a-z)/radius,axis=0))
    ix,iy=tr.transform(114.1602234,22.3033781)
    ix-=835000+x
    iy-=817000+y
    icc_brg=np.rad2deg(np.arctan2(ix,iy))%360
    def residual(dat):
        heading,lens,pitch,roll=dat
        a=px-360
        p=np.deg2rad(pitch)
        r=np.deg2rad(roll)
        k=lens*20
        h=np.arctan(a/k /np.cos(p))
        terrain=np.interp(heading+np.rad2deg(h),az,slopes)
        proj=202.5 + a*np.tan(r) - k*np.tan(np.arctan(terrain/np.cos(h))-p)
        icc_px=360+k*np.tan(np.deg2rad(icc_brg-heading))/np.cos(p)
        return np.r_[proj-py,(icc_px-517)*.6,roll/2,(lens-31)/3]
    fit=min((least_squares(residual,[brg,lf,-5,0],bounds=([165,22,-14,-4],[211,40,2,4]),diff_step=1e-5,loss='soft_l1') for lf in (26,30,34) for brg in (180,183,186,189,192,195,198,201)),key=lambda a:a.cost)
    return dict(eye=src,icc_az=float(icc_brg),heading=float(fit.x[0]),focal_mm=float(fit.x[1]),pitch=float(fit.x[2]),roll=float(fit.x[3]),skyline_rms_px=float(np.sqrt(np.mean(fit.fun[:-3]**2))),icc_residual_px=float(fit.fun[-3]/.6))
if __name__=='__main__':
    results=[fit(e)for e in summits]
    print(json.dumps(results,indent=2))
    (ROOT/'shots/lion/fit.json').write_text(json.dumps(results,indent=2)+'\n')
