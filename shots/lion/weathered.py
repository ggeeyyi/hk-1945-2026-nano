from math import radians

import numpy as np


def _spheres():
    # Subdivide once for loose slabs and twice for the 18 main blocks.
    a=(1+5**.5)/2
    radius=np.sqrt(1+a*a)
    verts=[np.roll((x,y,0.),k) for k in range(3) for y in (a,-a) for x in (-1,1)]
    faces=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),
           (1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),
           (3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),
           (4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    for _ in range(2):
        mid={}
        def half(i,j):
            key=tuple(sorted((i,j)))
            if key not in mid:
                p=verts[i]+verts[j]
                mid[key]=len(verts)
                verts.append(p/np.linalg.norm(p)*radius)
            return mid[key]

        refined=[]
        for i,j,k in faces:
            u,v,w=half(i,j),half(j,k),half(k,i)
            refined.extend([(i,u,w),(j,v,u),(k,w,v),(u,v,w)])
        faces=refined
        yield np.array(verts)/radius,np.array(faces)


def outcrops(ctx,blocks,granite):
    from geometry import direct

    rng=np.random.default_rng(98193)
    uniform=rng.uniform
    small,large=_spheres()
    vertices,faces=[],[]
    offset=0
    for k,(x,y,lo,hi,w,d) in enumerate(blocks):
        if k>=18 and (rng.random()>.29 or y>6690 and x<2064): continue
        unit,tri=large if k<18 else small
        tilt,bank=uniform(-.48,.48,2)
        sr,cr=np.sin(tilt),np.cos(tilt)
        sb,cb=np.sin(bank),np.cos(bank)
        p=unit@[[cr,-sr,0],[sr*cb,cr*cb,-sb],[sr*sb,cr*sb,cb]]
        p/=np.linalg.norm(p,3.5,axis=1,keepdims=True)

        # Clip against joint planes, erode grooves and shear the slabs.
        normals=np.array([[1,.36,-.17],[-1,-.23,.17],[-.30,.98,.15],[.35,-1,.08],
                          [.22,.18,1],[-.38,-.33,-1],[-.58,.44,.77],[.73,-.25,.66]])
        normals+=rng.normal(0,.13,normals.shape)
        normals/=np.linalg.norm(normals,axis=1,keepdims=True)
        cuts=(p@normals.T)/uniform(.73,1.08,len(normals))
        p*=(1/np.maximum(1,cuts.max(axis=1)))[:,None]
        u,v,z=p.T
        q=u+.4*v-.3*z+uniform(-.55,.55)
        notch=np.exp(-np.square(q/.09))*np.clip(z+.33,0,1)
        p*=(1+rng.normal(0,.032,len(p))-.11*notch)[:,None]
        u+=uniform(-.24,.24)*z
        v+=uniform(-.3,.3)*z
        vertices.append(np.c_[x+w*u,y+d*v,lo+(hi-lo)*(z-z.min())/np.ptp(z)])
        faces.append(tri+offset)
        offset+=len(p)

    indices=np.concatenate(faces)
    ob=direct('Lion Rock · west escarpment',np.concatenate(vertices),indices,3,[granite],smooth=True)
    ob.data.set_sharp_from_angle(angle=radians(36))
    ctx.stats['lion_tor']=len(indices)
