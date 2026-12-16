"""Irregular vegetation and ground cover for the two cliff faces."""
import numpy as np
from geometry import direct
from look import rgb

def physical(ctx,x,y,terrain):
    # Fixed 4 m near-field grid of the common landscape.
    i=np.floor((x-22108)/4)*4+22108
    j=np.floor((y-7380)/4)*4+7380
    a=(x-i)/4;b=(y-j)/4
    def z(i,j):return terrain(ctx,i,j,np.zeros_like(i))
    return (1.-a)*((1.-b)*z(i,j)+b*z(i,j+4))+a*((1.-b)*z(i+4,j)+b*z(i+4,j+4))

def fringe(ctx):
    from .film import terrain, coastal, planar, edge
    modern=ctx.visible(1978)
    rng=np.random.default_rng(98896031)
    colours=['#26381e','#324422','#455334','#394722','#414f29'] if modern else ['#756843','#978458','#82764a','#706442','#695931']
    leaves=[]
    for i,tone in enumerate(colours):
        m,g,p=coastal(ctx,'Windward scrub %d'%i)
        xyz=planar(g,g.node('NewGeometry').outputs['Position'],(1.,1.,1.))
        n=g.noise(xyz,1.09,4,.64)
        c=rgb(tone)
        g.feed(g.mix(tuple(a*.43 for a in c[:3])+(1.,),tuple(a*1.23 for a in c[:3])+(1.,),n),p.inputs['Base Color'])
        p.inputs['Roughness'].default_value=.98
        p.inputs['Specular IOR Level'].default_value=.076
        b=g.node('Bump');b.inputs['Distance'].default_value=.31
        g.feed(n,b.inputs['Height']);g.feed(b.outputs[0],p.inputs['Normal'])
        leaves.append(m)
    for close in (True,False):
        # The nearest landscape sample spacing is 4 m. Carry grass and small
        # rock ledges over the otherwise smooth upper lip, not onto the seawall.
        x1,x2,y1,y2,h=(21975,22075,7350,7433,.45) if close else (21610,22180,7920,8290,1.9)
        X,Y=np.meshgrid(np.arange(x1,x2,h),np.arange(y1,y2,h))
        Z=physical(ctx,X,Y,terrain)
        rim=np.minimum.reduce([X-x1,x2-X,Y-y1,y2-Y])/h
        D=edge(X)-Y
        patch=(np.sin(X*.22+.31*Y)+.5*np.cos(.61*X-.89*Y)+.68*np.sin(.7*X+.42*Y))
        Z+=rng.normal(0.,.09 if close else .24,Z.shape)+(.17 if close else .19)*patch
        Z+=.18 if close else .34
        Z-=np.clip(1.-rim*.13,0.,1.)*2.2
        dy,dx=np.gradient(Z,h,h)
        grade=np.hypot(dx,dy)
        if close:
            lo=(D>17)&(D<55)&(Z>12)
        else:
            lo=(Z>18+4*patch)&(Z<184)&(X>21670+patch*9)
        use=lo[:-1,:-1]&lo[1:,1:]
        i,j=use.nonzero();k=i*X.shape[1]+j
        faces=k[:,None]+np.array([0,1,X.shape[1]+1,X.shape[1]])
        soil,g,p=coastal(ctx,'Mosaic of heath and fractured tuff')
        xyz=planar(g,g.node('NewGeometry').outputs['Position'],(1.,1.,1.))
        q=g.noise(xyz,.37 if close else .052,6,.64)
        fine=g.noise(xyz,2.17 if close else .56,4,.67)
        q=g.fn('ADD',g.fn('MULTIPLY',q,.74),g.fn('MULTIPLY',fine,.26))
        if modern:
            cols=[(.24,'1c2c15'),(.36,'243520'),(.50,'425129'),(.59,'566036'),(.65,'887759'),(.74,'afa28c')]
        else:
            cols=[(.24,'544f30'),(.36,'62572f'),(.50,'897744'),(.57,'927e52'),(.67,'a38c70'),(.8,'bdaa87')]
        g.feed(g.ramp(q,cols),p.inputs['Base Color'])
        p.inputs['Roughness'].default_value=.97
        p.inputs['Specular IOR Level'].default_value=.087
        b=g.node('Bump');b.inputs['Distance'].default_value=.32 if close else 1.2
        g.feed(fine,b.inputs['Height']);g.feed(b.outputs[0],p.inputs['Normal'])
        top=direct('Sai Kung | Heath mantle',np.stack((X,Y,Z),-1),faces,4,[soil],smooth=True)
        count=len(top.data.polygons)
        can=lo&(grade<2.35)
        if close:can&=Z>14
        probability=(.43 if close else .26)*(1. if modern else .32)
        cluster=.5+.27*np.sin(.092*X+.21*Y)+.31*np.sin(.44*X-.21*Y)
        can&=rng.random(X.shape)<(probability*cluster)
        i,j=np.where(can)
        # Multi-lobed crowns in overlapping thickets. Warm rock remains
        # visible at the cut slope and dry grass at post-war ridges.
        n=len(i)
        x=X[i,j];y=Y[i,j];z=Z[i,j]
        r=rng.uniform(.62,1.34,n)*(.57 if close else 2.9)*(1. if modern else .66)
        ghost=rng.uniform(0.,6.28,n)
        ao=(np.pi*2./7)*np.arange(7)[None,:]+ghost[:,None]
        rings=[]
        for q,w in [(-1.62,.53),(.05,1.),(.53,.86),(.84,.43)]:
            scale=r[:,None]*w*rng.uniform(.64,1.29,(n,7))
            rings.append(np.stack((x[:,None]+scale*np.cos(ao),y[:,None]+scale*np.sin(ao),
                z[:,None]+r[:,None]*(q+rng.uniform(-.27,.27,(n,7)))),axis=-1))
        verts=np.concatenate(rings,axis=1)
        # Triangulate the seven-point crown with interior height variation.
        cap=np.stack((x,y,z+.94*r),axis=-1)[:,None,:]
        verts=np.concatenate((verts,cap),axis=1)
        tris=[]
        for k in [0,7,14]:
            for a in range(7):
                b=(a+1)%7
                tris.extend([(k+a,k+b,k+b+7),(k+a,k+b+7,k+a+7)])
        tris.extend([(21+a,21+(a+1)%7,28) for a in range(7)])
        ids=np.arange(n)[:,None,None]*29+np.asarray(tris)[None,...]
        idx=rng.integers(0,len(leaves),n)
        slots=np.repeat(idx,len(tris))
        bush=direct('Sai Kung | Wind-sheared thickets',verts,ids,3,leaves,slots,smooth=True)
        count+=len(bush.data.polygons)
        if close:
            # Narrow tapered leaves rooted on the same high-resolution patch.
            roots=(lo&(Z>12.)&(rng.random(X.shape)<(.46 if modern else .28)))
            i,j=roots.nonzero()
            i=np.repeat(i,6);j=np.repeat(j,6)
            h=len(i)
            x=X[i,j]+rng.uniform(-.18,.18,h);y=Y[i,j]+rng.uniform(-.16,.16,h)
            z=Z[i,j]-.14
            u=rng.uniform(-.07,.07,h);v=rng.uniform(-.07,.07,h)
            verts=np.stack((np.c_[x-u,y-v,z],np.c_[x+u,y+v,z],
                np.c_[x+rng.uniform(-.24,.18,h),y+rng.uniform(.02,.34,h),z+rng.uniform(.23,.76,h)]),axis=1)
            blades=direct('Sai Kung | Grass fans',verts,np.arange(h*3),3,leaves,rng.integers(0,len(leaves),h))
            count+=len(blades.data.polygons)
        ctx.stats['saikung_cap' if close else 'saikung_flank']=count
