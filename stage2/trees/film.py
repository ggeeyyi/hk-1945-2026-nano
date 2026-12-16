"""Victoria Peak regrowth. All geometry and palette data are independent of the first frame."""
import numpy as np
import bpy
from geometry import direct, ROOT
from look import G, atmosphere, rgb

# A smooth succession of early shrubs and later broadleaf communities.
# Each shape key is root-relative. Growth windows are in fractional calendar years.
PERIODS=((1946.,1998.),(1952.,2007.),(1957.,2017.),(1961.,2024.),(1968.,2026.))
def progress(year,a,b):
    t=max(0.,min(1.,(year-a)/(b-a)))
    return t*t*(3.-2.*t)

def elevation(X,Y,eye,dem):
    # Use the same 10 m DTM, interpolated onto the scene's 6 m near-ground grid.
    def sample(x,y):
        x=(x+35000)*.1;y=(y+17000)*.1
        i=x.astype('i');j=y.astype('i');x=x-i;y=y-j
        return ((1-x)*dem[j,i]+x*dem[j,i+1])*(1-y)+((1-x)*dem[j+1,i]+x*dem[j+1,i+1])*y
    # Same spacing transition as landscape.axis beyond the near DTM.
    def interval(points,o):
        d=np.arange(1,490,dtype='f')
        positive=np.r_[np.arange(0,1001,6,dtype='f'),1000+6*d+.009*d**2+.00036*d**3]
        grid=o+np.r_[-positive[:0:-1],positive]
        i=grid.searchsorted(points)
        return grid[i-1],grid[i],(points-grid[i-1])/(grid[i]-grid[i-1])
    x,x2,u=interval(X,eye[0]);y,y2,v=interval(Y,eye[1])
    # Piecewise linear, not nearest-vertex ground, to keep grass rooted on the slope.
    return (sample(x,y)*(1-np.maximum(u,v))+sample(x2,y2)*np.minimum(u,v)
            +sample(x2,y)*np.maximum(0,u-v)+sample(x,y2)*np.maximum(0,v-u))

def projection(ctx):
    eye=np.array(ctx.eye)
    d=np.array(ctx.target)-eye;d/=np.linalg.norm(d)
    right=np.cross(d,(0.,0.,1.));right/=np.linalg.norm(right)
    up=np.cross(right,d)
    def coords(p):
        v=p-eye;scale=(ctx.lens*1280/36)/np.sum(v*d,axis=-1)
        return 640+scale*np.sum(v*right,axis=-1),360-scale*np.sum(v*up,axis=-1)
    return coords

def sites(ctx,rng):
    eye=np.asarray(ctx.eye)
    dem=np.load(ROOT/'assets/terrain/dem.npz')['z']
    screen=projection(ctx)
    def field(x,y,lo,hi,name):
        z=elevation(x,y,eye,dem)
        v=np.stack((x,y,z),axis=-1)
        dist=np.linalg.norm(v-eye,axis=-1)
        h=rng.uniform(lo,hi,len(v))*(.91+.115*np.sin(x*.19-y*.23)+.096*np.cos(y*.16+x*.13))
        if name in ('near','mid'):
            # Match the cropped 4:3 photo. Aim below the tower cluster, with an uneven crest.
            px,py=screen(v)
            crest=np.interp(px,[0,460,650,820,1000,1150,1280,1400],
                              [805,735,690,640,595,568,562,565])
            crest+=6*np.sin(x*.31+y*.13)+5*np.cos(x*.19-y*.11)
            _,py1=screen(v+np.array([0.,0.,1.]))
            room=np.maximum(0,(py-crest)/(py-py1))
            h=np.minimum(h,room*rng.uniform(.75,.96,len(v)))
        px,py=screen(v+np.stack((0*z,0*z,h),axis=-1))
        keep=(px>-25)&(px<1340)&(py<751)&(py>315)&(h>.25)
        if name=='far':
            park=(x>-650)&(x<460)&(y<-1440)&(y>-1940)&(z>27)
            keep&=((z>110)|park)&(y<(-1175+(x+1000)*.045))
            keep&=(dist>158)&(x>eye[0]+60)
            # Keep mature development clear. Don't track building counts frame by frame.
            with np.load(ROOT/'assets/city/data.npz') as city:
                xx=city['x'];yy=city['y']
                match=(xx>-1900)&(xx<760)&(yy>-2550)&(yy<-1050)
                occupied=np.zeros((405,720),bool)
                i=((xx[match]+1970)/4).astype(int)
                j=((yy[match]+2600)/4).astype(int)
                for dx in range(-3,4):
                    for dy in range(-3,4):occupied[j+dy,i+dx]=True
            keep&=~occupied[((y+2600)/4).astype(int),((x+1970)/4).astype(int)]
        if name=='grass':keep&=py<727
        return v[keep],h[keep]
    for name,n,low,high,mn,mx in [('near',340,22,57,2.4,6.0),('mid',460,57,132,3.1,7.7),('grass',2800,32,77,.27,.92)]:
        length=rng.uniform(low,high,n)
        side=length*rng.uniform(-.23 if name=='near' else -.05,.86,n)
        angle=np.deg2rad(58.2)
        x=eye[0]+length*np.sin(angle)+side*np.cos(angle)
        y=eye[1]+length*np.cos(angle)-side*np.sin(angle)
        yield name,*field(x,y,mn,mx,name)
    # Broad secondary woods behind the built slopes and the belt around the park.
    yield 'far',*field(rng.uniform(-1710,630,19500),rng.uniform(-2425,-1140,19500),3.5,9.8,'far')

def palette(ctx):
    # Per-vertex age-stable tint, measured in the plants' rest frame, not world-space texture noise.
    m=bpy.data.materials.new('Peak · regrowth')
    m.use_nodes=True
    g=G(m);bs=g.t.nodes.get('Principled BSDF')
    v=g.node('Attribute');v.attribute_name='leaf_tint'
    a=v.outputs['Fac']
    dry=g.ramp(a,[(0,'443825'),(.18,'736337'),(.49,'908246'),(.79,'b79e61'),(1,'cfb984')])
    wet=g.ramp(a,[(0,'152920'),(.18,'294521'),(.42,'44622c'),(.63,'617d39'),(.84,'8a9c48'),(1,'afb568')])
    key=g.node('Value');key.label='Postwar canopy recovery'
    leaf=g.mix(dry,wet,key.outputs[0])
    g.feed(leaf,bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=.65
    bs.inputs['Specular IOR Level'].default_value=.24
    bs.inputs['Sheen Weight'].default_value=.085
    # Subtle fill for leaf transmission on the hillside facing away from the sun.
    g.feed(leaf,bs.inputs['Emission Color']);bs.inputs['Emission Strength'].default_value=.072
    atmosphere(ctx,g,bs)
    bark=bpy.data.materials.new('Peak · twigs')
    bark.use_nodes=True
    q=G(bark);wood=q.t.nodes.get('Principled BSDF')
    wood.inputs['Base Color'].default_value=rgb('625037')
    wood.inputs['Roughness'].default_value=.89
    atmosphere(ctx,q,wood)
    return [m,bark],key.outputs[0]

def flat(a):
    return np.stack((np.cos(a),np.sin(a),np.zeros_like(a)),axis=-1)

UP=np.array((0.,0.,1.))
def split(rng,source,axis,h,m,tilt,lateral):
    n=len(source)
    source=np.repeat(source,m,0)
    axis=np.repeat(axis,m)
    h=np.repeat(h,m)
    phi=np.repeat(rng.uniform(0,2*np.pi,n),m)+np.tile(np.arange(m)*2.4,n)+rng.uniform(-.55,.55,n*m)
    d=h*rng.uniform(.35,1.,m*n)
    return source+flat(phi)*(d*lateral)[:,None]+np.outer(h*tilt-d*lateral*.19,UP),axis,h

class Grove:
    def __init__(self):
        self.chunks=[];self.offset=0
    def add(self,p,faces,k,tint,wood=False):
        a,b,_=p.shape
        ix=(np.arange(a,dtype='i')[:,None,None]*b+self.offset+np.array(faces,dtype='i')[None]).reshape(-1,3)
        self.chunks.append((p.reshape(-1,3),ix,np.repeat(k,b),tint.reshape(-1),np.full(len(ix),int(wood),'i')))
        self.offset+=a*b
    def twig(self,p,q,root,r,w=1.):
        # Triangular tapered stems. A second fork leads out to the terminal rosettes.
        axis=q-p;axis/=np.maximum(1e-7,np.linalg.norm(axis,axis=1))[:,None]
        u=np.cross(axis,[0.,1.,0.]);u/=np.maximum(1e-7,np.linalg.norm(u,axis=1))[:,None]
        v=np.cross(axis,u)
        rim=np.stack((u,-.5*u+.866*v,-.5*u-.866*v),axis=1)*r[:,None,None]
        verts=np.concatenate((p[:,None,:]+rim,q[:,None,:]+rim*w),axis=1)
        self.add(verts,[(0,1,4),(0,4,3),(1,2,5),(1,5,4),(2,0,3),(2,3,5)],root,np.zeros((len(p),6)),True)
    def blades(self,rng,o,k,H,count,diam,colour,kind):
        n=len(o);m=n*count
        phi=np.repeat(rng.uniform(0,6.28,n),count)+np.tile(np.arange(count)*2.4,n)+rng.uniform(-.44,.44,m)
        o=np.repeat(o,count,0);k=np.repeat(k,count)
        length=np.repeat(H*diam,count)*rng.uniform(.63,1.19,m)
        d=length[:,None]*flat(phi)
        w=length[:,None]*flat(phi+1.57)*rng.uniform(.13,.26,(m,1))
        ascent=rng.uniform(-.56,.56,(m,1))*length[:,None]*UP
        tip=o+d+ascent
        center=o+.46*(d+ascent)+.11*length[:,None]*UP
        value=np.clip(np.repeat(colour,count)+rng.normal(0,.135,m),.01,.92)
        if kind=='near':
            # Folded, slightly recurved broad leaves with a convex midrib and a light tip.
            p=np.stack([o,center-w,center+.063*length[:,None]*UP,center+w,tip],1)
            self.add(p,[(0,1,2),(0,2,3),(2,1,4),(2,4,3)],k,value[:,None]+[-.14,0,.06,0,.1])
        elif kind=='grass':
            tip=o+.76*d+UP*length[:,None]*rng.uniform(.23,1.19,(m,1))
            bend=o+.40*(tip-o)+UP*length[:,None]*.22
            p=np.stack([o,bend-w*.39,bend+w*.39,tip],1)
            self.add(p,[(0,1,2),(2,1,3)],k,value[:,None]+[-.17,0,0,.16])
        else:
            p=np.stack([o,center-w*1.41,center+w*1.41,tip],1)
            self.add(p,[(0,1,2),(2,1,3)],k,value[:,None]+[-.14,.035,-.023,.16])
    def plants(self,rng,base,h,kind,rootid):
        n=len(base)
        if n==0:return
        phi=rng.uniform(0,2*np.pi,n)
        if kind=='grass':
            self.blades(rng,base,rootid,h,9,1.18,rng.uniform(.35,.82,n),kind)
            return
        trunk=base+np.outer(h*.36,UP)+flat(phi)*h[:,None]*.058
        b,t,m=(7,6,8) if kind=='near' else (6,3,6) if kind=='mid' else (4,1,5)
        main,ki,size=split(rng,trunk,rootid,h,b,.34,.33)
        main[::b]=trunk+np.outer(h*.485,UP)
        tips,kj,size2=split(rng,main,ki,size,t,.12,.134)
        # Use graduated branch starts and tip heights instead of evenly spaced whorls.
        stem_pos=np.repeat(base,b,0)+(np.repeat(trunk-base,b,0)*
                                    (1.-.38*(np.arange(len(main))%b)/(b-1))[:,None])
        along=np.arange(len(main))%b/(b-1)
        descent=np.outer(size*.12*along,UP)
        main-=descent
        tips-=np.repeat(descent,t,0)
        # The coarsest LOD has one leaf rosette on each limb. End the limb there.
        if kind=='far':main=tips
        self.twig(base-(.75 if kind=='far' else .15)*UP,trunk,rootid,h*.014,.66)
        self.twig(stem_pos,main,ki,size*.007,.31)
        if kind!='far':
            self.twig(np.repeat(main,t,0),tips,kj,size2*.0027,.27)
        tint=np.repeat(rng.uniform(.24,.72,n),b*t)+rng.normal(0,.102,n*b*t)
        self.blades(rng,tips,kj,size2,m,{'near':.077,'mid':.14,'far':.31}[kind],tint,kind)
    def bind(self,mat,roots,ratio,name):
        v,f,idx,tint,slots=(np.concatenate(a) for a in zip(*self.chunks))
        ground=roots[idx]
        v0=ground+(v-ground)*ratio[idx,None]
        ob=direct('Peak · '+name,v0,f,3,mat,slots,True)
        mesh=ob.data
        at=mesh.attributes.new('leaf_tint','FLOAT','POINT')
        at.data.foreach_set('value',np.ascontiguousarray(tint,dtype='f'))
        ob.shape_key_add(name='Postwar')
        key=ob.shape_key_add(name='Regrowth')
        key.data.foreach_set('co',np.ascontiguousarray(v,dtype='f').ravel())
        return key,len(f)

def understorey(ctx):
    if ctx.shot!='peak':return
    rng=np.random.default_rng(519475)
    mat,color=palette(ctx)
    groups=list(sites(ctx,rng))
    forest=[];nfaces=0
    counts={name:len(base) for name,base,h in groups}
    for name,base,h in groups:
        if not len(base):continue
        n=len(base)
        if name=='grass':
            bush=Grove()
            bush.plants(rng,base-.075*UP,h,name,np.arange(n))
            key,nf=bush.bind(mat,base-.075*UP,rng.uniform(.69,1.,n),name)
            forest.append((key,(1948.,1982.)));nfaces+=nf
            continue
        # Different trajectories in adjacent patches. No spawning, toggling or rerolling.
        cohort=rng.choice(len(PERIODS),size=n,p=[.14,.23,.27,.22,.14])
        for i,pair in enumerate(PERIODS):
            selected=cohort==i
            loc=base[selected]-.10*UP;scale=h[selected]
            if not len(loc):continue
            bush=Grove()
            bush.plants(rng,loc,scale,name,np.arange(len(loc)))
            start=np.minimum(.83/scale,rng.uniform(.026,.135,len(loc)))
            key,nf=bush.bind(mat,loc,start,name+' '+str(i+1))
            forest.append((key,pair));nfaces+=nf
    def update(c):
        for key,(a,b) in forest:key.value=progress(c.year,a,b)
        color.default_value=progress(c.year,1948.,1994.)
    ctx.on_frame(update)
    ctx.stats['crowns']=sum(n for k,n in counts.items() if k!='grass')
    ctx.stats['understorey']=dict(**counts,faces=nfaces,shape_keys=len(forest))
    return forest
