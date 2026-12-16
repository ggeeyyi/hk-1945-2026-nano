"""Victoria Peak regrowth, with fixed planting sites and root-relative shape keys."""
import bpy
import numpy as np
from geometry import ROOT, direct
from landscape import axis
from look import G, atmosphere, rgb

UP=np.array([0.,0.,1.])

def progress(year,a,b):
    t=max(0,min(1,(year-a)/(b-a)))
    return t*t*(3-2*t)

def unit(v):
    if v.ndim==1:return v/np.linalg.norm(v)
    return v/np.maximum(1e-7,np.linalg.norm(v,axis=1,keepdims=True))

def plot(ctx):
    eye=np.array(ctx.eye)
    d=unit(ctx.target-eye)
    right=unit(np.cross(d,UP))
    up=np.cross(right,d)
    def screen(p):
        v=p-eye
        scale=(ctx.lens*1280/36)/(v*d).sum(1)
        return 640+scale*(v*right).sum(1),360-scale*(v*up).sum(1)

    dem=np.load(ROOT/'assets/terrain/dem.npz')['z']
    def sample(x,y):
        x=(x+35000)*.1
        y=(y+17000)*.1
        i,j=x.astype('i'),y.astype('i')
        x,y=x-i,y-j
        def row(k):return (1-x)*dem[k,i]+x*dem[k,i+1]
        return row(j)*(1-y)+row(j+1)*y

    def interval(p,o):
        grid=axis(o,-np.inf,np.inf,6)
        i=grid.searchsorted(p)
        a,b=grid[i-1],grid[i]
        return a,b,(p-a)/(b-a)

    def roots(X,Y):
        # Interpolate on the two triangles of each terrain cell.
        x,r,u=interval(X,eye[0])
        y,s,v=interval(Y,eye[1])
        z=(sample(x,y)*(1-np.maximum(u,v))+sample(r,s)*np.minimum(u,v)
           +sample(r,y)*np.maximum(0,u-v)+sample(x,s)*np.maximum(0,v-u))
        return np.c_[X,Y,z]
    return roots,screen

def sites(ctx,U):
    roots,screen=plot(ctx)
    eye=ctx.eye
    angle=np.deg2rad(58.2)
    c,s=np.cos(angle),np.sin(angle)
    for name,n,a,b,lo,hi in [('near',340,22,57,2.4,6),('mid',460,57,132,3.1,7.7),
                             ('grass',2800,32,77,.27,.92),('far',19500,-1710,630,3.5,9.8)]:
        length=U(a,b,n)
        if name=='far':
            x,y=length,U(-2425,-1140,n)
        else:
            side=length*U(-.23 if name=='near' else -.05,.86,n)
            x=eye[0]+length*s+side*c
            y=eye[1]+length*c-side*s
        v=roots(x,y)
        h=U(lo,hi,n)*(.91+.115*np.sin(x*.19-y*.23)+.096*np.cos(y*.16+x*.13))
        if name in ('near','mid'):
            px,py=screen(v)
            crest=np.interp(px,[0,460,650,820,1000,1150,1280,1400],[805,735,690,640,595,568,562,565])
            crest+=6*np.sin(x*.31+y*.13)+5*np.cos(x*.19-y*.11)
            room=np.maximum(0,(py-crest)/(py-screen(v+UP)[1]))
            h=np.minimum(h,room*U(.75,.96,n))
        px,py=screen(v+h[:,None]*UP)
        keep=(px>-25)&(px<1340)&(py<(727 if name=='grass' else 751))&(py>315)&(h>.25)
        if name=='far':
            z=v[:,2]
            park=(x>-650)&(x<460)&(y<-1440)&(y>-1940)&(z>27)
            keep&=((z>110)|park)&(y<-1175+(x+1000)*.045)
            keep&=(np.linalg.norm(v-eye,axis=1)>158)&(x>eye[0]+60)
            with np.load(ROOT/'assets/city/data.npz') as city:
                X,Y=city['x'],city['y']
            mask=(X>-1900)&(X<760)&(Y>-2550)&(Y<-1050)
            free=np.ones((405,720),bool)
            def cells(x,y):return ((y+2600)/4).astype(int),((x+1970)/4).astype(int)
            for j,i in zip(*cells(X[mask],Y[mask])):
                free[j-3:j+4,i-3:i+4]=False
            keep&=free[cells(x,y)]
        yield name,v[keep],h[keep]

def palette(ctx):
    def material(name):
        m=bpy.data.materials.new('Peak · '+name)
        m.use_nodes=True
        g=G(m)
        return m,g,g.t.nodes['Principled BSDF']
    m,g,bs=material('regrowth')
    v=g.node('Attribute')
    v.attribute_name='leaf_tint'
    a=v.outputs['Fac']
    def ramp(stops,colors):return g.ramp(a,zip(stops,colors.split()))
    dry=ramp([0,.18,.49,.79,1],'443825 736337 908246 b79e61 cfb984')
    wet=ramp([0,.18,.42,.63,.84,1],'152920 294521 44622c 617d39 8a9c48 afb568')
    key=g.node('Value')
    key.label='Postwar canopy recovery'
    color=key.outputs[0]
    leaf=g.mix(dry,wet,color)
    for k,x in [('Base Color',leaf),('Roughness',.65),('Specular IOR Level',.24),
                ('Sheen Weight',.085),('Emission Color',leaf),('Emission Strength',.072)]:
        g.feed(x,bs.inputs[k])
    atmosphere(ctx,g,bs)
    bark,g,bs=material('twigs')
    g.feed(rgb('625037'),bs.inputs['Base Color'])
    g.feed(.89,bs.inputs['Roughness'])
    atmosphere(ctx,g,bs)
    return [m,bark],color

def flat(a):
    return np.stack((np.cos(a),np.sin(a),np.zeros_like(a)),-1)

class Grove:
    def __init__(self):
        self.chunks=[]
        self.offset=0

    def add(self,p,faces,k,tint=None):
        n,b,_=p.shape
        wood=tint is None
        if wood:tint=np.zeros(n*b)
        f=self.offset+b*np.arange(n,dtype='i')[:,None,None]+np.asarray(faces,'i')
        self.offset+=n*b
        self.chunks.append((p.reshape(-1,3),f.reshape(-1,3),k.repeat(b),
                            tint.ravel(),np.full(n*len(faces),wood,'i')))

    def twig(self,p,q,k,r,w):
        axis=unit(q-p)
        u=unit(np.cross(axis,[0.,1.,0.]))
        v=np.cross(axis,u)*.866
        rim=np.stack([u,-.5*u+v,-.5*u-v],1)*r[:,None,None]
        self.add(np.concatenate([p[:,None]+rim,q[:,None]+rim*w],1),
                 [(0,1,4),(0,4,3),(1,2,5),(1,5,4),(2,0,3),(2,3,5)],k)

    def plants(self,rng,base,h,kind):
        U=rng.uniform
        def fan(n,m,turn=2*np.pi,jitter=.55):
            j,i=np.divmod(np.arange(n*m),m)
            return j,U(0,turn,n)[j]+i*2.4+U(-jitter,jitter,n*m)

        def split(p,k,m,tilt,spread):
            j,phi=fan(len(p),m)
            k=k[j]
            r=h[k]*U(.35,1,len(k))*spread
            return p[j]+flat(phi)*r[:,None]+np.outer(h[k]*tilt-r*.19,UP),k

        n=len(h)
        idx=np.arange(n)
        phi=U(0,2*np.pi,n)
        grass=kind=='grass'
        far=kind=='far'
        if grass:
            tips,roots,tint,m,diam=base,idx,U(.35,.82,n),9,1.18
        else:
            b,t,m,diam={'near':(7,6,8,.077),'mid':(6,3,6,.14),'far':(4,1,5,.31)}[kind]
            trunk=base+np.outer(h*.36,UP)+flat(phi)*h[:,None]*.058
            main,k=split(trunk,idx,b,.34,.33)
            main[::b]=trunk+np.outer(h*.485,UP)
            tips,roots=split(main,k,t,.12,.134)
            i=np.arange(n*b)%b
            start=base[k]+(trunk-base)[k]*(1-.38*i/(b-1))[:,None]
            drop=np.outer(h[k]*.12*(i/(b-1)),UP)
            tips-=drop.repeat(t,0)
            main=tips if far else main-drop
            self.twig(base-(.75 if far else .15)*UP,trunk,idx,h*.014,.66)
            self.twig(start,main,k,h[k]*.007,.31)
            if not far:self.twig(main.repeat(t,0),tips,roots,h[roots]*.0027,.27)
            tint=U(.24,.72,n)[roots]+rng.normal(0,.102,len(roots))

        j,phi=fan(len(tips),m,6.28,.44)
        o,k=tips[j],roots[j]
        n=len(k)
        length=(h[k]*diam*U(.63,1.19,n))[:,None]
        d=length*flat(phi)
        w=length*flat(phi+1.57)*U(.13,.26,(n,1))
        # Grass shares the leaf draws before its own bend is sampled.
        rise=U(-.56,.56,(n,1))*length*UP
        value=np.clip(tint[j]+rng.normal(0,.135,n),.01,.92)[:,None]
        if grass:
            tip=o+.76*d+UP*length*U(.23,1.19,(n,1))
            center=o+.40*(tip-o)+UP*length*.22
            w*=.39
            colors=[-.17,0,0,.16]
        else:
            tip=o+d+rise
            center=o+.46*(d+rise)+.11*length*UP
            if kind=='near':
                p=np.stack([o,center-w,center+.063*length*UP,center+w,tip],1)
                return self.add(p,[(0,1,2),(0,2,3),(2,1,4),(2,4,3)],k,value+[-.14,0,.06,0,.1])
            w*=1.41
            colors=[-.14,.035,-.023,.16]
        self.add(np.stack([o,center-w,center+w,tip],1),[(0,1,2),(2,1,3)],k,value+colors)

    def bind(self,mat,roots,ratio,name):
        v,f,k,tint,slots=map(np.concatenate,zip(*self.chunks))
        p=roots[k]
        ob=direct('Peak · '+name,p+(v-p)*ratio[k,None],f,3,mat,slots,True)
        at=ob.data.attributes.new('leaf_tint','FLOAT','POINT')
        at.data.foreach_set('value',tint.astype('f'))
        ob.shape_key_add(name='Postwar')
        key=ob.shape_key_add(name='Regrowth')
        key.data.foreach_set('co',v.astype('f').ravel())
        return key,len(f)

def understorey(ctx):
    if ctx.shot!='peak':return
    rng=np.random.default_rng(519475)
    mat,color=palette(ctx)
    forest=[]
    counts={}
    faces=0
    periods=[(1946,1998),(1952,2007),(1957,2017),(1961,2024),(1968,2026)]
    # Sample all sites before drawing the first cohort.
    for kind,base,h in list(sites(ctx,rng.uniform)):
        counts[kind]=len(h)
        grass=kind=='grass'
        cohort=np.zeros(len(h)) if grass else rng.choice(5,len(h),p=[.14,.23,.27,.22,.14])
        for i,pair in enumerate([(1948,1982)] if grass else periods):
            loc=base[cohort==i]-(.075 if grass else .1)*UP
            scale=h[cohort==i]
            n=len(scale)
            if not n:continue
            g=Grove()
            g.plants(rng,loc,scale,kind)
            start=rng.uniform(.69,1,n) if grass else np.minimum(.83/scale,rng.uniform(.026,.135,n))
            key,nf=g.bind(mat,loc,start,kind if grass else f'{kind} {i+1}')
            forest.append((key,pair))
            faces+=nf
    @ctx.on_frame
    def update(c):
        for key,pair in forest:key.value=progress(c.year,*pair)
        color.default_value=progress(c.year,1948,1994)
    ctx.stats['crowns']=sum(counts.values())-counts['grass']
    ctx.stats['understorey']=dict(counts,faces=faces,shape_keys=len(forest))
    return forest
