"""Geometry of the western granite tor after first-turn comparison."""
import numpy as np
from math import radians


def _sphere(depth):
    # Closed geodesic support. No spherical primitive survives the planes below.
    a=(1.+5**.5)*.5
    vertices=[(-1,a,0),(1,a,0),(-1,-a,0),(1,-a,0),(0,-1,a),(0,1,a),(0,-1,-a),(0,1,-a),(a,0,-1),(a,0,1),(-a,0,-1),(-a,0,1)]
    faces=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    for _ in range(depth):
        memo={}
        nxt=[]
        def half(i,j):
            k=tuple(sorted((i,j)))
            if k not in memo:
                p=np.asarray(vertices[i])+np.asarray(vertices[j])
                p=p/np.linalg.norm(p)*np.sqrt(1+a*a)
                memo[k]=len(vertices)
                vertices.append(p)
            return memo[k]
        for i,j,k in faces:
            u,v,w=half(i,j),half(j,k),half(k,i)
            nxt.extend([(i,u,w),(j,v,u),(k,w,v),(u,v,w)])
        faces=nxt
    return np.asarray(vertices)/np.sqrt(1.+a*a),np.array(faces)

def joints(graph,world,base,bs,roughness):
    # Use one family of oblique joints rather than the stamp of repeated straight edges.
    def shader(name):
        return graph.nodes.new('ShaderNode'+name)
    def link(a,b):
        graph.links.new(a,b)
    def math(op,x,y):
        node=shader('Math');node.operation=op
        link(x,node.inputs[0])
        if isinstance(y,float):node.inputs[1].default_value=y
        else:link(y,node.inputs[1])
        return node.outputs[0]
    def fracture(s,axis,width):
        n=shader('VectorMath'); n.operation='DOT_PRODUCT'
        link(world,n.inputs[0]);n.inputs[1].default_value=axis
        a=math('ADD',math('MULTIPLY',n.outputs[1],s),math('MULTIPLY',warp,.28))
        edge=math('PINGPONG',a,.5)
        blend=shader('MapRange'); blend.interpolation_type='SMOOTHSTEP'
        link(edge,blend.inputs[0]);blend.inputs[1].default_value=.001;blend.inputs[2].default_value=width
        return blend.outputs[0]
    tex=shader('TexNoise');link(world,tex.inputs[0]);tex.inputs['Scale'].default_value=1.06
    tex.inputs['Detail'].default_value=5.
    warp=tex.outputs['Fac']
    a=fracture(.217,(.653,.854,-.344),.018)
    b=fracture(.142,(-.33,.47,.93),.015)
    joint=math('MINIMUM',a,b)
    p=math('MULTIPLY',joint,math('ADD',math('MULTIPLY',warp,.22),.28))
    tone=shader('MixRGB');tone.blend_type='MULTIPLY'
    tone.inputs[0].default_value=1.
    link(base,tone.inputs[1]);link(math('ADD',p,.54),tone.inputs[2])
    link(tone.outputs[0],bs.inputs['Base Color'])
    bump=shader('Bump')
    bump.inputs['Strength'].default_value=.57;bump.inputs['Distance'].default_value=.15
    link(roughness,bump.inputs['Normal']);link(math('ADD',p,math('MULTIPLY',warp,.48)),bump.inputs['Height'])
    link(bump.outputs['Normal'],bs.inputs['Normal'])

def outcrops(ctx,blocks,granite):
    from geometry import direct
    rng=np.random.default_rng(98193)
    large=_sphere(2)
    small=_sphere(1)
    vertices=[];faces=[];offset=0
    for k,(x,y,lo,hi,w,d) in enumerate(blocks):
        big=k<18
        if not big and (rng.random()>.29 or (y>6690 and x<2064)):continue
        unit,ff=large if big else small
        # Subparallel orthogonal and diagonal joint sets cut the main masses.
        tilt,bank=rng.uniform(-.48,.48,2)
        sr,cr=np.sin(tilt),np.cos(tilt)
        sb,cb=np.sin(bank),np.cos(bank)
        dirs=unit@np.array([[cr,-sr,0],[sr*cb,cr*cb,-sb],[sr*sb,cr*sb,cb]])
        dirs=dirs/np.linalg.norm(dirs,ord=3.5,axis=1)[:,None]
        normals=np.array([[1.,.36,-.17],[-1.,-.23,.17],[-.30,.98,.15],[.35,-1.,.08],
                          [.22,.18,1.],[-.38,-.33,-1.],[-.58,.44,.77],[.73,-.25,.66]])
        normals+=rng.normal(0.,.13,normals.shape)
        normals/=np.linalg.norm(normals,axis=1)[:,None]
        nx=dirs@normals.T
        scale=1/np.maximum(1.,np.max(nx/rng.uniform(.73,1.08,len(normals))[None,:],axis=1))
        dirs*=scale[:,None]
        # Shear individual slabs at different heights and erode a few intersecting grooves.
        q=dirs[:,0]+.4*dirs[:,1]-.3*dirs[:,2]+rng.uniform(-.55,.55)
        notch=np.exp(-np.square(q/.09))*np.clip(dirs[:,2]+.33,0.,1.)
        dirs*=1.+rng.normal(0.,.032,(len(dirs),1))-.11*notch[:,None]
        dirs[:,0]+=rng.uniform(-.24,.24)*dirs[:,2]
        dirs[:,1]+=rng.uniform(-.3,.3)*dirs[:,2]
        dz=dirs[:,2]
        elev=lo+(hi-lo)*(dz-dz.min())/np.ptp(dz)
        verts=np.stack((x+w*dirs[:,0],y+d*dirs[:,1],elev),axis=1)
        vertices.append(verts);faces.append(ff+offset);offset+=len(verts)
    ff=np.concatenate(faces)
    ob=direct('Lion Rock · west escarpment',np.concatenate(vertices),ff,3,[granite],smooth=True)
    ob.data.set_sharp_from_angle(angle=radians(36))
    ctx.stats['lion_tor']=len(ff)
