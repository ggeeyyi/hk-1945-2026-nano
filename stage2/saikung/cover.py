"""Heath, shrubs and grass on the two Sai Kung slopes."""
import numpy as np
from geometry import direct
from look import rgb
from .film import coastal, edge, planar, terrain


def physical(ctx,x,y):
    # Bilinear interpolation on the landscape's 4 m grid.
    i,j=x//4*4,y//4*4
    a,b=(x-i)/4,(y-j)/4
    def column(u):
        z=np.zeros_like(u)
        return (1-b)*terrain(ctx,u,j,z)+b*terrain(ctx,u,j+4,z)
    return (1-a)*column(i)+a*column(i+4)


def fringe(ctx):
    modern=ctx.visible(1978)
    rng=np.random.default_rng(98896031)
    uniform=rng.uniform

    def surface(name,tone=None,close=False):
        m,g,p=coastal(ctx,name)
        xyz=planar(g,g.node('NewGeometry').outputs['Position'],(1,1,1))
        if tone:
            fine=g.noise(xyz,1.09,4,.64)
            c=rgb(tone)
            def shade(k):return tuple(a*k for a in c[:3])+(1,)
            color=g.mix(shade(.43),shade(1.23),fine)
            rough,spec,depth=.98,.076,.31
        else:
            q=g.noise(xyz,.37 if close else .052,6,.64)
            fine=g.noise(xyz,2.17 if close else .56,4,.67)
            q=g.fn('ADD',g.fn('MULTIPLY',q,.74),g.fn('MULTIPLY',fine,.26))
            if modern:
                stops=[(.24,'1c2c15'),(.36,'243520'),(.50,'425129'),(.59,'566036'),(.65,'887759'),(.74,'afa28c')]
            else:
                stops=[(.24,'544f30'),(.36,'62572f'),(.50,'897744'),(.57,'927e52'),(.67,'a38c70'),(.8,'bdaa87')]
            color=g.ramp(q,stops)
            rough,spec,depth=.97,.087,.32 if close else 1.2
        g.feed(color,p.inputs['Base Color'])
        p.inputs['Roughness'].default_value=rough
        p.inputs['Specular IOR Level'].default_value=spec
        bump=g.node('Bump')
        bump.inputs['Distance'].default_value=depth
        g.feed(fine,bump.inputs['Height'])
        g.feed(bump.outputs[0],p.inputs['Normal'])
        return m

    tones=('26381e 324422 455334 394722 414f29' if modern else '756843 978458 82764a 706442 695931')
    leaves=[surface(f'Windward scrub {i}',tone) for i,tone in enumerate(tones.split())]

    # Four seven-sided rings and a cap, shared by all crowns.
    tris=[]
    for k in range(0,21,7):
        for i in range(7):
            a,b=k+i,k+(i+1)%7
            tris.extend([(a,b,b+7),(a,b+7,a+7)])
    tris.extend((21+i,21+(i+1)%7,28) for i in range(7))

    for close,x1,x2,y1,y2,h in [(True,21975,22075,7350,7433,.45),(False,21610,22180,7920,8290,1.9)]:
        X,Y=np.meshgrid(np.arange(x1,x2,h),np.arange(y1,y2,h))
        Z=physical(ctx,X,Y)
        rim=np.minimum.reduce([X-x1,x2-X,Y-y1,y2-Y])/h
        patch=np.sin(X*.22+.31*Y)+.5*np.cos(.61*X-.89*Y)+.68*np.sin(.7*X+.42*Y)
        Z+=rng.normal(0,.09 if close else .24,Z.shape)+(.17 if close else .19)*patch
        Z+=.18 if close else .34
        Z-=np.clip(1-rim*.13,0,1)*2.2
        if close:
            d=edge(X)-Y
            lo=(d>17)&(d<55)&(Z>12)
        else:
            lo=(Z>18+4*patch)&(Z<184)&(X>21670+patch*9)
        points=np.stack((X,Y,Z),-1)
        w=X.shape[1]
        i,j=np.where(lo[:-1,:-1]&lo[1:,1:])
        faces=(i*w+j)[:,None]+[0,1,w+1,w]
        soil=surface('Mosaic of heath and fractured tuff',close=close)
        direct('Sai Kung | Heath mantle',points,faces,4,[soil],smooth=True)

        probability=(.43 if close else .26)*(1 if modern else .32)
        cluster=.5+.27*np.sin(.092*X+.21*Y)+.31*np.sin(.44*X-.21*Y)
        dy,dx=np.gradient(Z,h)
        can=lo&(np.hypot(dx,dy)<2.35)
        if close:can&=Z>14
        can&=rng.random(X.shape)<probability*cluster
        x,y,z=points[can].T[...,None]
        n=len(x)
        r=uniform(.62,1.34,(n,1))*(.57 if close else 2.9)*(1 if modern else .66)
        angle=np.pi*2/7*np.arange(7)+uniform(0,6.28,(n,1))
        rings=[]
        for q,width in [(-1.62,.53),(.05,1),(.53,.86),(.84,.43)]:
            s=r*width*uniform(.64,1.29,angle.shape)
            rings.append(np.stack((x+s*np.cos(angle),y+s*np.sin(angle),
                                   z+r*(q+uniform(-.27,.27,angle.shape))),-1))
        rings.append(np.stack((x,y,z+.94*r),-1))
        ids=np.arange(n)[:,None,None]*29+tris
        slots=np.repeat(rng.integers(0,len(leaves),n),len(tris))
        direct('Sai Kung | Wind-sheared thickets',np.concatenate(rings,1),ids,3,leaves,slots,smooth=True)
        count=len(faces)+len(slots)
        if close:
            roots=lo&(rng.random(X.shape)<(.46 if modern else .28))
            x,y,z=points[roots].repeat(6,axis=0).T
            n=len(x)
            def jitter(a,b):return uniform(a,b,n)
            x+=jitter(-.18,.18)
            y+=jitter(-.16,.16)
            z-=.14
            u,v=jitter(-.07,.07),jitter(-.07,.07)
            verts=np.stack((np.c_[x-u,y-v,z],np.c_[x+u,y+v,z],
                np.c_[x+jitter(-.24,.18),y+jitter(.02,.34),z+jitter(.23,.76)]),1)
            direct('Sai Kung | Grass fans',verts,np.arange(n*3),3,leaves,rng.integers(0,len(leaves),n))
            count+=n
        ctx.stats['saikung_cap' if close else 'saikung_flank']=count
