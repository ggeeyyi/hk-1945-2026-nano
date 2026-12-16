"""Lion Rock. Coordinates in the shared HK80 frame, heights in mPD."""
from math import sin,cos,tan,radians
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
# The western spur and head, not a second summit over the landscape.
LIMITS=(1840.,2410.,6480.,6900.)
START=(2010.,6776.,524.)
END=(2064.,6697.,502.)
YAW,PITCH,FOCAL=170.,-13.,23.2

def camera(ctx):
    # Gradually decelerate on the approach, while retaining one continuous forward track.
    u=max(0.,min(1.,float(ctx.u)))
    q=u+.42*u*(1.-u)
    if ctx.round>=4:
        # Lift over the head at the western end of the same measured ridge.
        x,y,z=eye=(2033.+28*q,6795.-98*q,480.+27*q)
        yaw=radians(166.); pitch=radians(-8.-5*q)
        return eye,(x+250*sin(yaw),y+250*cos(yaw),z+250*tan(pitch)),24.5
    x,y,z=eye=tuple(a+(b-a)*q for a,b in zip(START,END))
    yaw=radians(YAW); pitch=radians(PITCH)
    return eye,(x+250*sin(yaw),y+250*cos(yaw),z+250*tan(pitch)),FOCAL

def _edge(x,y):
    a,b,c,d=LIMITS
    return np.minimum(np.minimum(x-a,b-x),np.minimum(y-c,d-y))

def terrain(ctx,x,y,z):
    if ctx.shot!='lion': return z
    dist=_edge(x,y)
    # Clear the shared mesh under the high-resolution patch. An overlap at
    # the rim, outside the foreground, accommodates both 4 m and 5 m grids.
    return z-32.*np.clip((dist-3.)/18.,0.,1.)

def _granite(ctx):
    import bpy
    from look import atmosphere,G
    mat=bpy.data.materials.new('Lion Rock · jointed granite')
    mat.use_nodes=True
    graph=mat.node_tree
    bs=graph.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=.89
    world=graph.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    def noise(scale,detail):
        n=graph.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value=scale
        n.inputs['Detail'].default_value=detail
        n.inputs['Roughness'].default_value=.66
        graph.links.new(world,n.inputs[0])
        return n.outputs['Fac']
    med=noise(.32,4.)
    fine=noise(4.2,3.)
    ramp=graph.nodes.new('ShaderNodeValToRGB')
    graph.links.new(med,ramp.inputs[0])
    ramp.color_ramp.elements[0].position=.19
    ramp.color_ramp.elements[0].color=(.086,.067,.055,1.)
    ramp.color_ramp.elements[1].position=.79
    ramp.color_ramp.elements[1].color=(.53,.425,.307,1.)
    mid=ramp.color_ramp.elements.new(.49)
    mid.color=(.277,.218,.168,1.)
    graph.links.new(ramp.outputs[0],bs.inputs['Base Color'])
    bump=graph.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.42
    bump.inputs['Distance'].default_value=.065
    graph.links.new(fine,bump.inputs['Height'])
    graph.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    if ctx.round>=2:
        from shots.lion.weathered import joints
        joints(graph,world,ramp.outputs[0],bs,bump.outputs['Normal'])
    atmosphere(ctx,G(mat),bs)
    return mat

def _surface(ctx,grid,granite):
    from geometry import direct
    from look import material
    x,y,z=grid['x'],grid['y'],grid['z']
    X,Y=np.meshgrid(x,y)
    n=len(x)
    p=(np.arange(X.size,dtype=np.int32).reshape(X.shape)[:-1,:-1]).ravel()
    faces=np.column_stack((p,p+1,p+n+1,p+n))
    stone=grid['rock'].ravel()[faces].mean(axis=1)
    seam=grid['crack'].ravel()[faces].mean(axis=1)
    slots=np.where(stone>.55,1,0)
    # First and second samples used a faceted dark mask. From R03 the
    # recess and the procedural fracture shader alone describe the creases.
    if ctx.round<3:slots[seam>.46]=2
    direct('Lion Rock · crown and W spur',np.stack((X,Y,z),axis=2),faces,4,
           [material(ctx,'terrain'),granite,material(ctx,'#65584b')],slots,smooth=True)
    ctx.stats['lion_patch']=len(faces)

def _tors(ctx,granite):
    # Closely jointed remnants along the west face. Base and crown levels follow the survey sections.
    # These volumes extend into the DTM, leaving only ledges and fractured edges exposed.
    blocks=[
        (2065.2,6670.0,448.0,467.0,4.45,4.35), (2065.8,6675.3,459.0,477.7,3.9,4.4),
        (2067.3,6679.7,465.0,481.9,4.75,3.9), (2067.0,6684.0,468.0,478.7,3.3,4.1),
        (2071.5,6683.3,476.0,485.7,3.9,3.6), (2075.5,6682.7,480.0,487.5,4.1,3.35),
        (2072.9,6676.0,479.0,487.1,4.5,5.5), (2074.8,6671.2,474.0,486.6,4.2,3.9),
        (2078.6,6676.8,484.5,491.3,4.1,4.35), (2084.0,6673.0,485.4,490.8,4.9,4.3),
        (2083.3,6679.2,483.4,490.5,4.5,4.1), (2089.,6678.5,487.0,490.7,4.2,4.75),
        (2087.2,6682.0,479.4,486.8,3.8,3.6), (2092.5,6682.5,478.6,486.5,3.9,4.8),
        (2097.3,6683.7,477.6,485.0,4.4,4.85), (2102.7,6684.0,476.6,484.3,4.4,3.9),
        (2061.5,6684.7,453.0,472.5,3.1,3.7), (2064.3,6686.8,463.0,475.0,2.45,3.25)]
    rng=np.random.default_rng(266801)
    # A few broken slabs collect along shallow ledges below the same head.
    for x,y in rng.uniform([2052,6668],[2118,6707],(240,2)):
        i=int((x-2050)//5); j=int((y-6665)//5)
        a=2050+i*5; b=6665+j*5
        u=(x-a)/5; v=(y-b)/5
        z=((1-u)*ctx.z(a,b)+u*ctx.z(a+5,b))*(1-v)+((1-u)*ctx.z(a,b+5)+u*ctx.z(a+5,b+5))*v
        if z<457 or z>=488 or (y>6696 and rng.random()>.18): continue
        r=rng.uniform(.22,1.4)
        blocks.append((x,y,z-1.5*r,z+.5*r,r*.72,r*1.14))
    if ctx.round>=2:
        from shots.lion.weathered import outcrops
        return outcrops(ctx,blocks,granite)
    # First comparison mesh. Retained to reproduce the initial stills.
    contour=np.array([[-1,-.6],[-.76,-1],[.59,-1],[1,-.62],[1,.58],[.46,1],[-.68,1],[-1,.51]])
    for x,y,a,b,width,length in blocks:
        d=b-a
        phi=rng.uniform(-.45,.2)
        c,s=cos(phi),sin(phi)
        vx,vy=rng.uniform(-.28,.28,2)
        hull=contour*rng.uniform(.74,1.07,(8,2))
        verts=[]
        for h,factor in ((0.,.74),(.18,1.),(.73,.97),(.91,.81),(1.,.55)):
            ring=(hull*factor + np.array((vx,vy))*h)*np.array([width,length])
            for (u,v),j in zip(ring,rng.uniform(-.035,.035,8)):
                verts.append((x+c*u-s*v,y+s*u+c*v,a+d*(h+j)))
        faces=[tuple(reversed(range(8))),tuple(range(32,40))]
        for k in range(0,32,8):
            for j in range(8):
                l=k+(j+1)%8
                faces.append((k+j,l,l+8,k+j+8))
        ctx.mesh('Lion Rock · exfoliation blocks',verts,faces,granite)

def _vegetation(ctx,grid):
    from geometry import direct
    from look import material
    # Scarce upland scrub during the occupation. Reforestation from 1947 favours moist, lower slopes.
    growth=min(1.,max(0.,(ctx.year-1947.)/58.))
    x,y,z,r,w,s,seed=grid['shrubs'].T
    rng=np.random.default_rng(19470624)
    # Continuous size and colonisation curves at each fixed point.
    r=r*(.32+.68*growth)*np.clip((.19+.96*growth-seed)/.15,0.,1.)
    r=np.minimum(r,.56+3.*growth)
    if ctx.round>=2:
        r=r*(1.+.28*growth*np.clip((z-422.)/54.,0.,1.))
    valid=(r>.06)
    x,y,z,r,w,s=x[valid],y[valid],z[valid],r[valid],w[valid],s[valid]
    # Two offset lobes on larger crowns, one on low hillside scrub. Densities are estimated.
    parent=np.flatnonzero(r>(1.36 if ctx.round>=2 else 1.16))
    dx=rng.uniform(-.7,.7,len(parent)); dy=rng.uniform(-.7,.7,len(parent))
    x=np.r_[x,x[parent]+r[parent]*dx];y=np.r_[y,y[parent]+r[parent]*dy]
    z=np.r_[z,z[parent]+r[parent]*.21]
    r=np.r_[r,r[parent]*.69];w=np.r_[w,w[parent]]
    if ctx.round>=4:
        # Subdivide nearby crowns into irregular sprays without altering the surveyed ridge.
        cluster=np.repeat(np.flatnonzero((r>.35)&(z>433)&(x<2150)&(y>6610)),24)
        angle=rng.uniform(0,2*np.pi,len(cluster))
        dist=rng.uniform(.24,1.03,len(cluster))
        x=np.r_[x,x[cluster]+np.cos(angle)*dist*r[cluster]]
        y=np.r_[y,y[cluster]+np.sin(angle)*dist*r[cluster]]
        z=np.r_[z,z[cluster]+r[cluster]*(.92-.61*dist**2+rng.normal(0,.12,len(cluster)))]
        w=np.r_[w,w[cluster]]
        r=np.r_[r,r[cluster]*rng.uniform(.14,.39,len(cluster))]
    n=len(r)
    count=5
    a=rng.uniform(0,6.28,(n,1))+np.arange(count)*2*np.pi/count
    h=r*rng.uniform(.59,1.24,n)
    v=np.empty((n,12,3),np.float32)
    v[:,0]=np.c_[x,y,z-r*.78]
    v[:,-1]=np.c_[x+r*.16,y-r*.15,z+h*1.06]
    for k,scale,phi,height in ((1,.99,0,.12),(6,.69,.45,.77)):
        b=a+phi+rng.uniform(-.23,.23,(n,5))
        radius=scale*r[:,None]*rng.uniform(.78,1.21,(n,5))
        v[:,k:k+5,0]=x[:,None]+np.cos(b)*radius
        v[:,k:k+5,1]=y[:,None]+np.sin(b)*radius
        v[:,k:k+5,2]=z[:,None]+h[:,None]*(height+rng.uniform(-.13,.13,(n,5)))
    faces=[]
    for i in range(5):
        j=(i+1)%5
        faces.extend([(0,1+j,1+i),(1+i,1+j,6+i),(6+i,1+j,6+j),(6+i,6+j,11)])
    ff=(np.array(faces,dtype=np.int32)[None,:,:]+np.arange(n,dtype=np.int32)[:,None,None]*12).reshape(-1,3)
    palette=['#2d3b20','#485833','#55652e','#636d39','#777638'] if growth>.45 else ['#504d2f','#5e5736','#6e6941','#827349','#88844d']
    slots=np.repeat(np.clip((3.2-2.7*w+rng.normal(0,.94,n)).astype(int),0,4),20)
    if n:
        direct('Lion Rock · upland scrub',v,ff,3,[material(ctx,m)for m in palette],slots,smooth=True)
    ctx.stats['lion_shrubs']=len(ff)

    X,Y,Z,W=grid['tussocks'].T
    # Wind-bent clumps, open at the crest. Small foreground stems only.
    N=len(X)
    angle=rng.uniform(0,np.pi*2,N)
    h=rng.uniform(.17,.6,N)
    f=np.empty((N,5,3,3),dtype=np.float32)
    for j in range(5):
        a=angle+j*2.4
        r=h*rng.uniform(.09,.39,N)
        xx=X+np.cos(a)*r
        yy=Y+np.sin(a)*r
        f[:,j,0]=np.c_[xx-h*.15*np.sin(a),yy+h*.15*np.cos(a),Z-h*.47]
        f[:,j,1]=np.c_[xx+h*.15*np.sin(a),yy-h*.15*np.cos(a),Z-h*.47]
        f[:,j,2]=np.c_[xx+h*.35*np.cos(a)+h*.32,yy+h*.36*np.sin(a),Z+h*rng.uniform(.61,1.35,N)]
    grass=['#9c915a','#84743f','#97845a','#635d38'] if growth<.5 else ['#808347','#797f43','#647032','#6c6235']
    direct('Lion Rock · grass',f,np.arange(N*15,dtype=np.int32),3,
           [material(ctx,m)for m in grass],np.repeat(np.clip((W*4).astype(int),0,3),5))
    ctx.stats['lion_grass']=N*5

def build(ctx):
    if ctx.shot!='lion':return
    with np.load(HERE/'surface.npz') as grid:
        granite=_granite(ctx)
        _surface(ctx,grid,granite)
        _tors(ctx,granite)
        _vegetation(ctx,grid)
