"""Fit a 36 mm film camera to the skyline and focal length of 2022a.jpg."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.optimize import least_squares


# Sky/terrain boundary traced at 720 x 540. Skip buildings and aerials.
RIDGE = np.array([(0,134),(30,140),(67,151),(101,163),(147,175),
                  (175,185),(199,198),(219,204),(243,202),(274,194),
                  (304,194),(333,197),(360,204),(391,209),(437,222),(467,237)])

def fit(cx,cy,z0,cover):
    dtm = np.load('assets/terrain/original5.npy',mmap_mode='r')
    r = np.arange(60,1500,2)
    az = np.arange(-87,8,.1)
    a = np.radians(az[:,None])
    i,j = (cy+r*np.cos(a))/5 + 2600,(cx+r*np.sin(a))/5+800
    h = map_coordinates(dtm,[i,j],order=1,output='float32')
    h = h + cover * (h>10)
    ridge = np.degrees(np.arctan2(h-z0,r)).max(axis=1)
    # 35 mm equivalent EXIF 26 mm applied to diagonal of a 4:3 image.
    f = 26*np.hypot(720,540)/np.hypot(36,24)
    x,y = ((RIDGE-[360,270])/[f,-f]).T
    def loss(params):
        yaw,pitch = params
        p = np.radians(pitch)
        theta = yaw+np.degrees(np.arctan2(x,np.cos(p)-y*np.sin(p)))
        beta = np.degrees(np.arcsin((np.sin(p)+y*np.cos(p))/np.sqrt(1+x*x+y*y)))
        return np.radians(beta-np.interp(theta,az,ridge))*f
    fit = min((least_squares(loss,[start,0]) for start in range(-40,-28)),key=lambda a:a.cost)
    print(f'x={cx:.1f}, y={cy:.1f}, z={z0:.1f}, cover={cover} m, f36={f/20:.2f} mm, '
          f'az={360+fit.x[0]:.2f}, pitch={fit.x[1]:+.2f} deg, RMS={np.sqrt(np.mean(fit.fun**2)):.2f} px')

if __name__=='__main__':
    from model import pt
    for x,y in [(-2.3,-5.3),(7.33,8.17)]:
        for cover in (0,4,6):
            fit(x,y,6.2,cover)
    for step in (0,2.1,4.2):
        x,y,h=pt(7.8,step,6.2)
        fit(x+31000,y+4000,h,0)
