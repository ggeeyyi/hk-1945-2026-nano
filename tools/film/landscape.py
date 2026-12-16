from geometry import ROOT,Vector,direct,np
from look import material

def axis(x,minimum,maximum,core):
    b=np.arange(1,490,dtype='f')
    r=np.r_[np.arange(0,1001,core,dtype='f'),1000+core*b+.009*b**2+.00036*b**3]
    p=x+np.r_[-r[:0:-1],r]
    return p[(p>=minimum)&(p<=maximum)]

def make(ctx,site):
    shot=ctx.shot
    eye=np.array(ctx.eye)
    fixed=dict(saikung=(22108,7380),lion=(2120,6680),tst=(490,169),ngong=(-26795,-3160),
               tsing=(-8606,7245),taio=(-30993,-3992))
    x,y=fixed.get(shot,eye[:2])
    step=4 if site else 6
    X,Y=np.meshgrid(axis(x,-35000,28750,step),axis(y,-17000,31000,step))
    city=ROOT/'assets/city'
    dem=np.load(ROOT/'assets/terrain/dem.npz')['z']
    def cell(t,n):
        i=t.astype('i').clip(0,n-2)
        return np.rint(t).astype('i'),i,(t-i).astype('f')
    i,u,dx=cell((X+35000)/10,dem.shape[1])
    j,v,dy=cell((Y+17000)/10,dem.shape[0])
    def row(k):return (1-dx)*dem[k,u]+dx*dem[k,u+1]
    z=(1-dy)*row(v)+dy*row(v+1)
    water=np.load(city/'land.npy',mmap_mode='r')[j,i]==0
    mods=[]
    if shot in ('peak','lion','tst'):
        from assets.kaitak import model as kt
        from shots.tst import model as ts
        mods=[kt] if shot=='tst' else [kt,ts]
    if site:
        if mods:
            k=(X>=-5500)&(X<=10500)&(Y>=-5500)&(Y<=8300)
            def grid(a):return np.rint((a[k]+5500)/4).astype('i')
            shore=np.load(city/f'shore-{int(ctx.year)}.npy',mmap_mode='r')
            water[k]=shore[grid(Y),grid(X)]==0
            z[k&~water]=z[k&~water].clip(3.45)
        z[water]=-.9
        if shot=='tsing':z[~water]=z[~water].clip(3.1)
        for mod in [*mods,site]:z=mod.terrain(ctx,X,Y,z)
    else:
        from stage2.coast.film import prepare
        z,bind=prepare(ctx,X,Y,z,water,mods)

    land=z>ctx.sea-.65
    keep=land[:-1,:-1]|land[1:,:-1]|land[:-1,1:]|land[1:,1:]
    if not site:
        d=(Vector(ctx.target)-Vector(ctx.eye)).normalized()
        depth=(X-eye[0])*d.x+(Y-eye[1])*d.y+(z-eye[2])*d.z
        keep&=depth[:-1,:-1]>-180
    r,c=keep.nonzero()
    n=X.shape[1]
    p=r*n+c
    ob=direct('HK terrain',np.stack((X,Y,z),-1),p[:,None]+[0,1,n+1,n],4,[material(ctx,'terrain')],smooth=True)
    if not site:bind(ob)
    if shot=='saikung':
        from stage2.water.film import ocean
        ocean(ctx)
    else:
        a=85000
        direct('HK water',[(x,y,ctx.sea) for x,y in ((-a,-a),(a,-a),(a,a),(-a,a))],
               range(4),4,[material(ctx,'water')])
