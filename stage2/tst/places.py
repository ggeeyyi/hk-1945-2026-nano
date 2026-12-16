"""Check the generated evening crowd on both promenades. No scene render."""
import sys
from pathlib import Path
from math import sin,cos,hypot
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path('tools/film').resolve()),str(Path().resolve())]
from stage2.tst import film
from geometry import Context

def inside(point,outline):
    x,y=point
    return sum((a>y)!=(b>y) and x<i+(j-i)*(y-a)/(b-a)
               for (i,a),(j,b) in zip(outline,outline[1:]+outline[:1]))%2

def distance(point,p,q):
    x,y=point
    a,b=p
    u,v=q[0]-a,q[1]-b
    r=min(1.,max(0.,((x-a)*u+(y-b)*v)/(u*u+v*v)))
    return hypot(x-a-r*u,y-b-r*v)

def polygon(a,b,w):
    x,y=b[0]-a[0],b[1]-a[1]
    h=w/hypot(x,y)
    return [(p[0]-d*y*h,p[1]+d*x*h) for p,d in [(a,-1),(a,1),(b,1),(b,-1)]]

# Surveyed terrace edges and supported deck segments from shots/tst/model.py.
area=[(394,249),(456,174),(464,169),(474,181),(493,175),(509,116),(515,111),
      (648,122),(648,185),(585,180),(510,250),(509,272),(405,269)]
platform=[polygon((501,172),(516,122),4.0),polygon((516,122),(643,129),4.0)]
points=[]
routes=[]
stand=film.standing
def record(ctx,r,x,y,z,angle,pose):
    points.append(((x,y),z))
    stand(ctx,r,x,y,z,angle,pose)

def route(ctx,k,x,y,z,a,v):
    routes.append(((x,y),(x+v*15*cos(a),y+v*15*sin(a)),z))

film.standing=record
film.walking=route
film.emit=lambda *args:None
film.visitors(Context(7261))
for i,(p,z) in enumerate(points):
    assert any(inside(p,panel) for panel in (platform if z>10 else [area])),(p,z)
    for q,h in points[i+1:]:
        if abs(z-h)<1.:assert hypot(p[0]-q[0],p[1]-q[1])>.43,(p,q)
    for a,b,h in routes:
        if abs(z-h)<1.:assert distance(p,a,b)>.41,(p,a,b)
print('PASS',len(points),'standing,',len(routes),'walking')
