"""Lion Rock approach and west-face survey in HK80, heights in mPD."""
from math import cos, radians, sin, tan
from pathlib import Path

import numpy as np

HERE=Path(__file__).resolve().parent


def camera(ctx):
    u=max(0.,min(1.,float(ctx.u)))
    q=u+.42*u*(1-u)
    x,y,z=2033+28*q,6795-98*q,480+27*q
    yaw,pitch=radians(166),radians(-8-5*q)
    return (x,y,z),(x+250*sin(yaw),y+250*cos(yaw),z+250*tan(pitch)),24.5


def terrain(ctx,x,y,z):
    if ctx.shot!='lion': return z
    # Sink the shared terrain under the patch, leaving an overlapping rim.
    edge=np.minimum(np.minimum(x-1840,2410-x),np.minimum(y-6480,6900-y))
    return z-32*np.clip((edge-3)/18,0,1)


def _granite(ctx):
    # Stage 2 can use the same base material as the current shot.
    from stage3.lion import film
    return film._granite(ctx)


def _tors(ctx,granite):
    from .weathered import outcrops

    # Easting, northing, base, crown and horizontal radii.
    blocks=[
        (2065.2,6670,448,467,4.45,4.35), (2065.8,6675.3,459,477.7,3.9,4.4),
        (2067.3,6679.7,465,481.9,4.75,3.9), (2067,6684,468,478.7,3.3,4.1),
        (2071.5,6683.3,476,485.7,3.9,3.6), (2075.5,6682.7,480,487.5,4.1,3.35),
        (2072.9,6676,479,487.1,4.5,5.5), (2074.8,6671.2,474,486.6,4.2,3.9),
        (2078.6,6676.8,484.5,491.3,4.1,4.35), (2084,6673,485.4,490.8,4.9,4.3),
        (2083.3,6679.2,483.4,490.5,4.5,4.1), (2089,6678.5,487,490.7,4.2,4.75),
        (2087.2,6682,479.4,486.8,3.8,3.6), (2092.5,6682.5,478.6,486.5,3.9,4.8),
        (2097.3,6683.7,477.6,485,4.4,4.85), (2102.7,6684,476.6,484.3,4.4,3.9),
        (2061.5,6684.7,453,472.5,3.1,3.7), (2064.3,6686.8,463,475,2.45,3.25)]
    # Scatter broken slabs at heights interpolated from the 5 m grid.
    rng=np.random.default_rng(266801)
    for x,y in rng.uniform([2052,6668],[2118,6707],(240,2)):
        a,b=int(x//5)*5,int(y//5)*5
        u,v=(x-a)/5,(y-b)/5
        low,high=((1-u)*ctx.z(a,t)+u*ctx.z(a+5,t) for t in (b,b+5))
        z=low*(1-v)+high*v
        if 457<=z<488 and (y<=6696 or rng.random()<=.18):
            r=rng.uniform(.22,1.4)
            blocks.append((x,y,z-1.5*r,z+.5*r,r*.72,r*1.14))
    outcrops(ctx,blocks,granite)
