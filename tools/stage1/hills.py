"""Secondary growth on the uphill shoulder in the Peak camera. No stochastic frame state."""
from geometry import *
from look import material
def understorey(ctx):
    if ctx.shot!='peak' or ctx.round<2:return
    rng=np.random.default_rng(4811)
    x=rng.uniform(-1900,680,45000);y=rng.uniform(-2540,-1100,len(x))
    # Concentrate small clusters on the much closer forested shoulder.
    x=np.r_[x,rng.uniform(-1850,-1550,3000)]
    y=np.r_[y,rng.uniform(-1700,-1460,3000)]
    z=ctx.dem[((y+17000)/5).round().astype(int),((x+35000)/5).round().astype(int)]
    reserve=((x>-600)&(x<250)&(y>-1900)&(y<-1450)&(z>32))
    ok=((z>130)|(reserve))&(y<(-1200+(x+1000)*.05))
    ok&=(np.hypot(x+1830,y+1521)>22)
    phase=min(1,max(0,(ctx.year-1945)/35))
    if ctx.round>=5:
        # Hold plant locations and all random inputs fixed as the stand develops.
        ok &= (rng.random(len(x))<.94)
    else:ok &= (rng.random(len(x))<.17+.77*phase)
    x,y,z=x[ok],y[ok],z[ok].astype('f')
    n=len(z)
    if n<1:return
    # A ring of irregular radial lobes with a flattened top.
    theta=rng.uniform(0,math.tau,n)
    radius=rng.uniform(.45,1.7,n)*(1.3+phase*3.25)
    h=radius*rng.uniform(.69,1.14,n)
    col=rng.integers(0,5,n)
    if ctx.round>=5:
        distance=np.hypot(x+1830.42,y+1521.28)
        near=distance<115
        scale=.16+.51*phase
        radius[near]*=scale;h[near]*=scale
        # Cover crowns near the camera with overlapping clusters of smaller shoots.
        groups=np.repeat(np.flatnonzero(near),32)
        angle=rng.uniform(0,math.tau,len(groups))
        d=rng.uniform(.14,.97,len(groups));r=radius[groups]
        x=np.r_[x,x[groups]+np.cos(angle)*r*d]
        y=np.r_[y,y[groups]+np.sin(angle)*r*d]
        z=np.r_[z,z[groups]+h[groups]*(1.35-.79*d**2+rng.normal(0,.17,len(d)))]
        twig=r*rng.uniform(.13,.42,len(d))
        radius=np.r_[radius,twig];h=np.r_[h,twig*rng.uniform(.62,1.18,len(d))]
        col=np.r_[col,rng.integers(0,5,len(d))]
        theta=np.r_[theta,angle];n=len(x)
    az=np.arange(6)*math.tau/6
    rings=[(-1.3,.70),(-.1,1.),(.60,.85)]
    pts=[]
    for dz,r in rings:
        a=theta[:,None]+az+rng.normal(0,.13,(n,6))
        w=r*radius[:,None]*rng.uniform(.76,1.2,(n,6))
        pts.append(np.stack((x[:,None]+np.cos(a)*w,y[:,None]+np.sin(a)*w,
                             z[:,None]+h[:,None]*(dz+.55+rng.normal(0,.12,(n,6)))),axis=2))
    pts.append(np.stack((x,y,z+h*1.52),axis=1)[:,None,:])
    faces=[]
    for j in range(6):
        b=(j+1)%6
        for i in (0,6):faces.extend([(i+j,i+b,i+6+b),(i+j,i+6+b,i+6+j)])
        faces.append((12+j,12+b,18))
    geom=np.concatenate(pts,axis=1)
    ind=(np.arange(n,dtype='i')*19)[:,None,None]+np.array(faces,dtype='i')
    forest=['#283a21','#293f25','#405627','#566236','#5b692e'] if phase>.4 else ['#6f6846','#797244','#676240','#92865a','#807647']
    mats=[material(ctx,c) for c in forest]
    if ctx.round>=5:
        from look import G,rgb
        for mat,colour in zip(mats,forest):
            g=G(mat); p=g.t.nodes.get('Principled BSDF')
            noise=g.noise(g.node('NewGeometry').outputs['Position'],5.6,4,.68)
            base=rgb(colour)
            tint=g.mix(tuple(t*.25 for t in base[:3])+(1.,),tuple(t*3.8 for t in base[:3])+(1.,),g.fn('MULTIPLY',g.fn('SUBTRACT',noise,.33),2.8))
            g.feed(tint,p.inputs['Base Color'])
            bump=g.node('Bump');g.feed(noise,bump.inputs['Height'])
            bump.inputs['Strength'].default_value=.82;bump.inputs['Distance'].default_value=.28
            g.feed(bump.outputs[0],p.inputs['Normal'])
    direct('Peak · secondary growth',geom,ind,3,mats,np.repeat(col,len(faces)),True)
    ctx.stats['crowns']=n
