from geometry import *
from look import material
def axis(x,minimum,maximum,core):
    # Constant spacing at the subject, smoothly decreasing density toward the horizon.
    a=np.arange(0,1001,core,dtype=np.float32)
    b=np.arange(1,490,dtype=np.float32)
    b=1000+core*b+.009*b**2+.00036*b**3
    u=np.r_[a,b]
    pts=x+np.r_[-u[:0:-1],u]
    return pts[(pts>=minimum)&(pts<=maximum)]
def make(ctx,mods):
    modern=np.load(ROOT/'assets/city/land.npy',mmap_mode='r')
    coarse=np.load(ROOT/'assets/terrain/dem.npz')['z']
    core=6 if ctx.shot=='peak' else 4
    eye=np.array(ctx.eye)
    fixed={'saikung':(22108,7380),'lion':(2120,6680),'tst':(490,169),'ngong':(-26795,-3160),'tsing':(-8606,7245),'taio':(-30993,-3992)}
    cx,cy=fixed.get(ctx.shot,eye[:2])
    x=axis(cx,-35000,28750,core)
    y=axis(cy,-17000,31000,core)
    X,Y=np.meshgrid(x,y); count=X.shape[1]
    i=np.clip(np.rint((X+35000)/10).astype('i'),0,6375)
    j=np.clip(np.rint((Y+17000)/10).astype('i'),0,4800)
    xx=(X+35000)/10;yy=(Y+17000)/10
    u=np.clip(xx.astype('i'),0,6374);v=np.clip(yy.astype('i'),0,4799)
    dx=(xx-u).astype('f');dy=(yy-v).astype('f')
    z=(1-dy)*((1-dx)*coarse[v,u]+dx*coarse[v,u+1])+dy*((1-dx)*coarse[v+1,u]+dx*coarse[v+1,u+1])
    water=modern[j,i]==0
    bind=None
    if ctx.shot=='peak':
        from stage2.coast.film import prepare
        z,bind=prepare(ctx,X,Y,z,water,mods)
    else:
        if ctx.shot in ('peak','lion','tst'):
            p=ROOT/f'assets/city/shore-{int(ctx.year)}.npy'
            region=(X>=-5500)&(X<=10500)&(Y>=-5500)&(Y<=8300)
            if p.exists() or (p.parent/'first.npy').exists():
                u=np.rint((X[region]+5500)/4).astype('i');v=np.rint((Y[region]+5500)/4).astype('i')
                if p.exists():water[region]=np.load(p,mmap_mode='r')[v,u]==0
                else:water[region]=np.load(p.parent/'first.npy',mmap_mode='r')[v,u]>(ctx.year-1900)
            z[region&~water]=np.maximum(3.45,z[region&~water])
        # OSM harbour boundary replaces DTM bridges, pier roofs and postwar fills.
        z[water]=-.9
        if ctx.shot=='tsing':z[~water]=np.maximum(z[~water],3.1)
        for mod in mods:
            if hasattr(mod,'terrain'): z=mod.terrain(ctx,X,Y,z)
    vertices=np.stack((X,Y,z),axis=-1)
    valid=np.maximum.reduce([z[:-1,:-1],z[1:,:-1],z[:-1,1:],z[1:,1:]])>ctx.sea-.65
    d=Vector(ctx.target)-Vector(ctx.eye);d.normalize()
    forward=(X-eye[0])*d.x+(Y-eye[1])*d.y+(z-eye[2])*d.z
    if ctx.shot=='peak': valid &= (forward[:-1,:-1]>-180)
    rows,cols=valid.nonzero()
    p=(rows*count+cols).astype('i')
    indices=np.stack((p,p+1,p+count+1,p+count),axis=1)
    ob=direct('HK terrain',vertices,indices,4,[material(ctx,'terrain')],smooth=True)
    if bind:bind(ob)
    ctx.stats['terrain']=len(p)
    # Physical sea level in mPD.
    if ctx.shot=='saikung':
        from stage2.water.film import ocean
        ocean(ctx)
    else: direct('HK water',np.array([(-85000,-85000,ctx.sea),(85000,-85000,ctx.sea),(85000,85000,ctx.sea),(-85000,85000,ctx.sea)]),
           [0,1,2,3],4,[material(ctx,'water')])
    print('GROUND',len(p),'at',tuple(round(i,1) for i in eye),'near Z',ctx.z(*eye[:2]),flush=True)
