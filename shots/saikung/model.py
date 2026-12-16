"""High Island. All distances and positions in local HK80 metres.
No frame state. Fa Shan and Po Pin Chau remain common to the two shots.
"""
from pathlib import Path
from functools import lru_cache
from math import sqrt, hypot, sin, cos, tan, pi, tau, radians, floor
from random import Random
import json
import numpy as np

ROOT=Path(__file__).resolve().parent
A=json.loads((ROOT/'axis.json').read_text())
YEAR=1978
CLOSE=1974

def camera(ctx):
    u=ctx.u
    x,y=22121.-29.*u,7369.+23.*u
    az,el=radians(309.),radians(3.)
    return (x,y,5.62),(x+620.*sin(az),y+620.*cos(az),5.62+620.*tan(el)),30.

@lru_cache(2)
def sheet(modern):
    with np.load(ROOT/'terrain.npz') as data:
        return data['present' if modern else 'historic'],int(data['x0']),int(data['y0'])

def sample(a,i,j):
    m=i.astype(np.int32); n=j.astype(np.int32)
    dx=i-m;dy=j-n
    return (1-dy)*((1-dx)*a[n,m]+dx*a[n,m+1])+dy*((1-dx)*a[n+1,m]+dx*a[n+1,m+1])

def terrain(ctx,x,y,z):
    if ctx.shot!='saikung':return z
    a,x0,y0=sheet(ctx.year>=YEAR)
    x,y=np.broadcast_arrays(x,y)
    m=(x>x0)&(y>y0)&(x<22500)&(y<10300)
    if not m.any():return z
    out=z.astype(np.float32,copy=True)
    out[m]=sample(a,(x[m]-x0)/5,(y[m]-y0)/5)
    return out

def mix(a,b,t):
    return a+(b-a)*t

# A slightly wind-sculpted fracture pattern with a persistent pale quartz seam.
TINT=['#b69e83','#c7ad8e','#b49b81','#ad9276','#ad9276','#c4a482',
      '#b1957a','#a78c73','#9a836d','#ccb08b','#b09270','#b99b78']
WET=['#5c5246','#6d5f50','#645848','#756553','#655547']
DARK=['#7f6b56','#967c5e','#947f68','#89715b','#827162']
CAP=['#ceb799','#c2a583','#b99c79','#c9ad8e']
TAU6=tuple((cos(i*tau/6+pi/6),sin(i*tau/6+pi/6)) for i in range(6))
def column(ctx,rng,x,y,z0,z1,r,c1,c2,rich):
    # Three-dimensional joints. Adjacent columns share a broad S-curve.
    ht=z1-z0
    if ht<.3:return
    rx=rng.uniform(.92,1.08)
    turn=rng.uniform(-.14,.14)
    ca,sa=cos(turn),sin(turn)
    hexagon=[]
    for a,b in TAU6:
        k=r*rng.uniform(.88,1.08)
        hexagon.append(((ca*a-sa*b)*k*rx,(sa*a+ca*b)*k/rx))
    slope=rng.uniform(-.24,.24)
    wear=rng.uniform(-.22,.22)
    gradient=rng.uniform(-.62,.33)
    if rich:
        # Oblique shared planes of weakness, with a few missing sections.
        levels=[z0]
        h=2.62+.23*sin(x*.73+y*.41)+rng.uniform(-.13,.12)
        if z0+.7<h<z1-.7:levels.append(h)
        phase=.38*(x-22050)+.21*(y-7400)+.5*sin(.4*x+.21*y)
        for k in range(-10,17):
            h=phase+2.15*k+.31*sin(k*4.54)+rng.uniform(-.32,.32)
            if levels[-1]+.87<h<z1-.79 and rng.random()>.16:levels.append(h)
        levels.append(z1)
    else:
        count=max(1,int(ht/6.7)+1)
        levels=[z0+i*ht/count for i in range(count+1)]
    bend=.93+.38*sin(x*.093+y*.11)
    strain=.58*sin(x*.134+y*.062)
    rings=[]
    # Truncate the shoulder differently for every column.
    for k,h in enumerate(levels):
        t=(h-z0)/ht
        shoulder=(k==len(levels)-1)
        protrusion=sin(h*.34-.75)*bend
        dx=c1*h+protrusion+.23*strain*sin(h*.78)+t*slope
        dy=c2*h+.65*protrusion-.18*strain*sin(h*.42)+t*wear
        tx=x+dx+rng.uniform(-.15,.15)
        ty=y+dy+rng.uniform(-.12,.12)
        scale=(1.04-.10*t)*rng.uniform(.92,1.08)
        if shoulder:scale*=rng.uniform(.63,.995)
        ring=[]
        for a,b in hexagon:
            q=scale*rng.uniform(.86,1.105)
            dz=gradient*a-.41*b if shoulder else .38*a+.21*b
            dz+=rng.uniform(-.17,.17)
            ring.append((tx+q*a,ty+q*b,h+dz))
        rings.append(ring)
    base=rng.choice(TINT)
    if sin(.083*x+.182*y)+.38*sin(x*.25-y*.06)>.85:base=rng.choice(DARK)
    sides=[(i,(i+1)%6,6+(i+1)%6,6+i) for i in range(6)]
    # Real transverse fractures cast shadows at grazing solar angles.
    for k in range(len(rings)-1):
        h0,h1=levels[k:k+2]
        color=base
        if h1<2.95:color=rng.choice(WET)
        elif h1<4.8:color=rng.choice(DARK)
        elif rng.random()<.29:color=rng.choice(TINT)
        v=rings[k]+rings[k+1]
        if k and rich:
            p=sum(a for a,b,c in v[:6])/6
            q=sum(b for a,b,c in v[:6])/6
            recess=rng.uniform(.06,.26)
            v[:6]=[(mix(xp,p,recess),mix(yp,q,recess),zp+.018) for xp,yp,zp in v[:6]]
        extra=[(6,7,8,9,10,11)] if k==len(rings)-2 else []
        if rich:
            extra.append((5,4,3,2,1,0))
            if k!=len(rings)-2:extra.append((6,7,8,9,10,11))
        ctx.mesh('Rhyolite / joints',v,sides+extra,color)

def apron(ctx,rng,x,y,z,size):
    # Fallen angular fragments, intentionally irregular and half sunk.
    r=size
    a=rng.uniform(0,tau)
    tint=rng.choice(WET if z<2.4 else (TINT if z>5 else DARK))
    ax=rng.uniform(-.49,.53);ay=rng.uniform(-.40,.40)
    width=rng.uniform(.55,1.24); high=rng.uniform(.24,.85)
    v=[]
    for k,(scale,h) in enumerate(((.86,-.91),(1.,.02),(.68,high))):
        for i in range(6):
            ang=a+i*tau/6+rng.uniform(-.13,.13)
            rx=scale*rng.uniform(.8,1.18)*cos(ang)
            ry=scale*rng.uniform(.8,1.18)*sin(ang)*width
            v.append((x+r*(rx+.2*h),y+r*(ry-.15*h),z+r*(h+ax*rx+ay*ry+rng.uniform(-.11,.13))))
    faces=[(i+k,(i+1)%6+k,(i+1)%6+k+6,i+k+6) for k in (0,6) for i in range(6)]
    faces.extend([(12,13,14,15,16,17),(5,4,3,2,1,0)])
    ctx.mesh('Broken foreshore',v,faces,tint)

def columns(ctx):
    rng=Random(52307)
    axis=np.asarray(A['shore'])
    # Sample a regular close-packed hexagonal field in the exposed coastal strip.
    h=np.load(ROOT.parents[1]/'assets/terrain/original5.npy',mmap_mode='r')
    def zrock(a,b):
        i=(a+35000)*.2;j=(b+17000)*.2
        m=floor(i);n=floor(j);u=i-m;v=j-n
        return float((1-v)*((1-u)*float(h[n,m])+u*float(h[n,m+1]))+v*((1-u)*float(h[n+1,m])+u*float(h[n+1,m+1])))
    def shore(x):
        q=(x-axis[0,0])*.2
        j=max(0,min(len(axis)-2,floor(q)))
        return mix(float(axis[j,1]),float(axis[j+1,1]),q-j)
    step=1.33
    for j in range(116):
        y=7356+j*step*sqrt(.75)
        for i in range(144):
            x=21923+step*(i+.5*(j%2))
            dep=shore(x)-y
            if dep<-.35 or dep>25 or not 21925<x<22111:continue
            richness=x>21992
            # Reconstruct stepped erosion ledges inside the measured upper bound.
            ridge=dep+.94*sin(.28*x+.044*y)+.61*cos(.61*x-.2*y)
            terrace=2 if ridge<2.5 else (7 if ridge<7.5 else (15 if ridge<16 else 23))
            top=max(0.,zrock(x,y))
            if top<1.8:continue
            amp=(1.75+.96*sin(x*.21-y*.1))*min(1.,dep*.33+.2)
            cliff=zrock(x,y-(.25+max(0,terrace-dep))*.72)
            h1=max(top+.5,cliff+amp)+rng.uniform(-.8,1.0)
            h1+=.75*sin(.35*x-.064*y)+.32*cos(x*.52+.43*y)
            # Ribbed, jointed escarpment near the mapped NE sea-cliff trace.
            # Separate the exposed toe from the steeper main columnar bank.
            if 21965<x<22105:
                rift=6.7+2.1*sin(x*.21)+1.5*sin(x*.49)
                if ridge>rift and ridge<18:
                    h1+=min(5.4,18.-ridge)*(.72+.28*sin(.21*x))
                elif ridge<rift:
                    h1=min(h1,3.8+.23*ridge+.9*sin(.48*x)+rng.uniform(-.8,.75))
            h1=min(h1,top+11)
            h0=max(-2.,top-8.)
            if dep<8.:h0=-1.8
            elif dep>22:h1=mix(h1,top-.5,(dep-22)/3)
            if h1<1.65:continue
            r=step*.615
            column(ctx,rng,x+rng.uniform(-.12,.12),y+rng.uniform(-.095,.095),h0,h1,r,-.14,-.051,richness)
    for i in range(1780):
        x=rng.uniform(21971,22114)
        y=shore(x)+rng.uniform(-8,2.8)
        scale=rng.uniform(.18,.79)*(1.7 if i%9==0 else 1.)
        z=zrock(x,y)-.08
        if z<1.3:z=1.13
        apron(ctx,rng,x,y,z,scale)
    # Low ledges on the far headland north of the cofferdam.
    for j in range(6):
        for i in range(120):
            x=21888.+i*1.42+.71*(j%2)
            y=7880
            while y<7950 and zrock(x,y)<2.4:y+=1.5
            y+=j*1.3
            top=zrock(x,y)
            column(ctx,rng,x,y,max(-1.,top-7.),top+rng.uniform(.23,2.54),.9,.04,.03,False)

def dam(ctx):
    # The crest follows a surveyed curve. Its pale parapet sits on a dark road
    # above the broad sloping face of ochre riprap.
    rng=Random(80365)
    raw=np.asarray(A['crest'])
    points=raw[5:-8]
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
    def point(t):
        if t<0:p,q=points[:2]; s=0
        elif t>d[-1]:p,q=points[-2:];s=d[-2]
        else:
            i=max(0,int(np.searchsorted(d,t)-1))
            p,q=points[i:i+2];s=d[i]
        v=q-p;v/=np.linalg.norm(v)
        return p+(t-s)*v
    span=np.linspace(-10.,d[-1]+29.,187)
    pos=np.array([point(t) for t in span])
    track=np.array([point(t+19)-point(t-19) for t in span])
    track/=np.linalg.norm(track,axis=1)[:,None]
    right=track[:,::-1]*[1,-1]
    x,y=pos.T; nx,ny=right.T
    road=[(-7,64.7),(-6.8,66.2),(-5.8,66.2),(-5.8,65.42),(5.8,65.42),
          (5.8,66.15),(6.65,66.15),(6.9,65),(7.,64.75),(122,-1)]
    cols=['#a39a8d','#cbbca6','#978975','#726a5c','#928267','#c2b298','#afa083','#97846f','#89735d']
    for i,((p,z),(q,w)) in enumerate(zip(road,road[1:])):
        verts=[(float(X+v*dx),float(Y+v*dy),Z) for X,Y,dx,dy in zip(x,y,nx,ny) for v,Z in ((p,z),(q,w))]
        faces=[(j,j+1,j+3,j+2) for j in range(0,len(verts)-2,2)]
        ctx.mesh('Main dam rim',verts,faces,cols[i])
    # Mounded rockfill. The low-resolution DTM sits behind this surface.
    palette=['#ad896f','#aa8770','#aa8b76','#a58068','#96735d','#a88267','#957962']
    grid=[]
    for j in range(45):
        row=[]
        for i in range(len(x)):
            t=rng.uniform(-.9,.9)
            u=7.+(j+rng.uniform(-.36,.36))*2.58
            if j==0:u=7.
            h=64.83-(u-7)*.556+rng.uniform(.02,.53)
            if j==0:h=64.88
            row.append((x[i]+nx[i]*u-ny[i]*t,y[i]+ny[i]*u+nx[i]*t,h))
        grid.append(row)
    for a,b in zip(grid,grid[1:]):
        for i in range(len(a)-1):
            verts=[a[i],b[i],b[i+1],a[i+1]]
            ctx.mesh('Rockfill',verts,[(0,1,2),(0,2,3)],rng.choice(palette))
    # Central stairway visible as a short dark line in sea-facing photographs.
    for offset in (-1.24,1.24):
        ctx.cyl('Stair coping',(21402+offset+6,7975-4,66),(21501+offset,7923,3),.34,'#ab9683',n=6)

GREY=['#827d72','#716b60','#716e66','#79756e','#625f59','#938e81','#8b867e']
DAMP=['#645e54','#554f47','#4d4c4b','#66635b','#68645b']
def breakwater(ctx):
    a,b=np.array(A['breakwater'])
    dist=hypot(*(b-a))
    dx,dy=(b-a)/dist
    def p(s,n,z):
        return (a[0]+dx*s-dy*n,a[1]+dy*s+dx*n,z)
    # Section anchored to +17 mPD isohypses. The lower surface is a backing
    # under the interlocked units, rather than a separate water plane.
    profile=[(-4,-2),(28,14.75),(30,16.95),(32.25,16.95),(33,17.92),(34.8,17.92),
             (35,17.45),(41.6,17.45),(42,17.81),(43,17.81),(43,16.7),(84,1)]
    for (n,z),(q,w),mat in zip(profile,profile[1:],['#554c42','#756f60','#938979','#a9a298','#b9aea0',
                                                        '#786f65','#9f9683','#746f64','#b6ad9d','#847969','#8c8274']):
        ctx.mesh('Cofferdam core',[p(s,t,h) for s in (-8,dist+8.) for t,h in ((n,z),(q,w))],[(0,2,3,1)],mat)
    if not ctx.visible(YEAR):return
    rng=Random(5144306)
    # A 25 t dolos is approximately 10.4 m³ concrete. Build a chamfered shank
    # joining two mutually perpendicular hammerheads. Submerged rows are culled.
    octagon=((1,.72),(.72,1),(-.72,1),(-1,.72),(-1,-.72),(-.72,-1),(.72,-1),(1,-.72))
    shape=[]; faces=[]
    for axis,offset,length,width in ((2,0.,2.96,.55),(0,-1.48,3.39,.55),(1,1.48,3.39,.55)):
        start=len(shape)
        for u in (-length*.5,length*.5):
            for j,k in octagon:
                v=[0.,0.,offset];v[axis]=u
                v[(axis+1)%3]+=width*j;v[(axis+2)%3]+=width*k
                shape.append(v)
        faces.append(tuple(range(start+7,start-1,-1)))
        faces.append(tuple(range(start+8,start+16)))
        for k in range(8):
            i=start+k;j=start+(k+1)%8
            faces.append((i,j,j+8,i+8))
    raw=np.array(shape)
    for row in range(13):
        for i in range(184):
            s=2.55*i+(row%2)*1.3+rng.uniform(-.46,.46)
            n=.32+row*2.36+rng.uniform(-.38,.38)
            z=.85+.523*n+rng.uniform(-.37,.46)
            center=p(s,n,z)
            a1=rng.uniform(-.96,.96)+.32*sin(s*.24)
            a2=rng.uniform(-.74,.67)+(pi*.5 if rng.random()<.43 else 0)
            a3=rng.uniform(-pi,pi)
            v=np.array([[cos(a1),-sin(a1),0.],[sin(a1),cos(a1),0.],[0,0,1.]])
            b2=np.array([[cos(a2),0.,sin(a2)],[0,1,0],[-sin(a2),0.,cos(a2)]])
            b3=np.array([[1.,0.,0.],[0.,cos(a3),-sin(a3)],[0.,sin(a3),cos(a3)]])
            verts=raw@(v@b2@b3).T+center
            ctx.mesh('25t dolos',verts.tolist(),faces,rng.choice(DAMP if z<3.6 else GREY))

def joint_relief(ctx):
    # Keep the shared material's atmospheric branch, using a shallow texture
    # relief on the natural rocks only. Coordinates are fixed in world metres.
    if not hasattr(ctx,'mats'):return
    from look import G,material,rgb
    for key in sorted(set(TINT+WET+DARK)):
        if key not in ctx.parts:continue
        mat=material(ctx,key)
        if mat.get('saikung'):continue
        mat['saikung']=True
        g=G(mat)
        bs=g.t.nodes.get('Principled BSDF')
        pos=g.node('NewGeometry').outputs['Position']
        v=g.node('VectorMath');v.operation='MULTIPLY'
        g.feed(pos,v.inputs[0]);v.inputs[1].default_value=(1.2,1.,1.74)
        n=g.noise(v.outputs[0],1.9,5,.65)
        col=rgb(key)
        amount=g.fn('MULTIPLY',g.fn('SUBTRACT',n,.27),2.0)
        low=tuple(c*.39 for c in col[:3])+(1.,)
        high=tuple(c*1.27 for c in col[:3])+(1.,)
        color=g.mix(low,high,amount)
        g.feed(color,bs.inputs['Base Color'])
        bump=g.node('Bump')
        bump.inputs['Strength'].default_value=.89
        bump.inputs['Distance'].default_value=.105
        g.feed(n,bump.inputs['Height'])
        g.feed(bump.outputs['Normal'],bs.inputs['Normal'])
        bs.inputs['Roughness'].default_value=.5 if key in WET else .82

def build(ctx):
    if ctx.shot!='saikung':return
    columns(ctx)
    joint_relief(ctx)
    if ctx.visible(YEAR):
        dam(ctx)
    if ctx.visible(CLOSE):
        breakwater(ctx)
