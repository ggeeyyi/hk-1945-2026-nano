"""Sample the survey at its true positions and add local, seeded relief on the visible spur."""
import os
for name in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[name]='1'
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from pathlib import Path
import model
ROOT=model.HERE.parents[1]
dem=np.load(ROOT/'assets/terrain/original5.npy',mmap_mode='r')

def damp(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)

def ground():
    # Whole 5 m DTM sample positions are present in both axes, with denser samples near rock faces.
    x=np.unique(np.r_[1840:2411:5,2010:2151:1.,2040:2121:.5,2060:2096:.25])
    y=np.unique(np.r_[6480:6901:5,6625:6741:1.,6640:6721:.5,6660:6691:.25])
    X,Y=np.meshgrid(x,y)
    # Cubic interpolation on the source DTM, with a padded edge away from the patch.
    src=dem[4660:4801,7340:7521].astype(float)
    Z=map_coordinates(src,((Y-6300)/5,(X-1700)/5),order=3)
    X0,Y0,Z0=X-2080,Y-6675,Z-470
    ridge=np.exp(-((X0-12.)/67.)**2-((Y0+5.)/19.)**2)
    V,U=np.gradient(Z,y,x)
    slope=np.hypot(U,V)
    outcrop=np.maximum(damp((slope-.85)/.8),damp((ridge-.24)*2.))
    # Granite sheet joints steepen towards the western cliffs. Roughness is an estimate below 5 m.
    a=X0*.925+Y0*.38+Z0*.175
    b=-X0*.38+Y0*.925+Z0*.085
    w=Z0-.09*Y0+.18*X0
    def joint(coord,spacing,tilt):
        phase=coord/spacing+.045*np.sin(coord*.42+tilt*.28)+.06*np.sin(coord*.81-tilt*.11)
        return np.abs(np.mod(phase+.5,1.)-.5)*spacing
    j1=joint(a,5.7,b)
    j2=joint(b,8.4,w)
    j3=joint(w,5.05,a)
    crack=np.maximum.reduce((1.-damp(j1/.47),1.-damp(j2/.42),1.-damp(j3/.31)))*outcrop
    small=(.055*np.sin(a*3.4+w*2.3)*np.cos(Y0*1.8) + .105*np.cos(a*1.76+b*.78) * np.sin(a*.6-b*1.3)
           +.26*np.cos(X0*.8+Z0*.13)*np.sin(b*.76+X0*.28)+.31*np.sin(b*.52+a*.29))
    # Keep the measured crest and grid nodes. Offset only the interpolation between control samples.
    no_node=damp((np.sin(X0*np.pi/5)**2+np.sin(Y0*np.pi/5)**2)*1.85)
    alpha=damp((model._edge(X,Y)-5)/25)
    relief=(small*(.22+.78*outcrop)-.53*crack)*no_node*alpha
    Z+=relief
    # Blend the original DTM into the replacing patch under the common terrain on the perimeter.
    Z-=7*(1.-damp((model._edge(X,Y)-2)/14))
    Z=np.minimum(Z,494.8)
    srcrock=damp((ridge-.19)/.5) * damp((Z-457)/25)
    rock=np.maximum(damp((slope-.72)/.78),srcrock)
    rock=np.clip(rock+small*.28,0.,1.)
    wet=np.clip(.46+.25*np.sin(a*.16+b*.07)+.17*np.cos(X0*.17-Y0*.23)+.09*np.cos(b*.61),.05,1.)
    return x,y,Z,rock,crack,wet,slope

def sample(grid,x,y,xy):
    loc=[np.interp(xy[:,1],y,np.arange(len(y))),np.interp(xy[:,0],x,np.arange(len(x)))]
    return map_coordinates(grid,loc,order=1)

def scatter(x,y,z,rock,wet,slope):
    rng=np.random.default_rng(198006)
    # One fixed set of samples shared between dates. A revegetated crown emerges from a smaller bush.
    # Restrict to visible southern/western face and crest, concentration increasing toward the camera.
    pts=np.concatenate([rng.uniform([1850,6495],[2250,6740],(3000,2)),
                        rng.uniform([1990,6605],[2150,6750],(4600,2)),
                        rng.uniform([2030,6635],[2105,6710],(6500,2))])
    x1=pts[:,0];y1=pts[:,1];h,r,w,s=(sample(g,x,y,pts)for g in (z,rock,wet,slope))
    near=(x1>2030)&(x1<2105)&(y1>6635)&(y1<6710)
    density=damp((485-h)/52.)*.64 + w*.32
    keep=(s<1.15)&(h<488)&(r<.73)&(y1<6733)&(rng.random(len(pts))<(.19+density)*(1.-r))
    # Use a fixed thinning sequence to reduce overlaps, independent of age.
    pts=pts[keep]
    h,r,w,s,near,density=(g[keep] for g in (h,r,w,s,near,density))
    sizes=np.clip((489.-h)*.036,.34,2.75)*rng.uniform(.36,1.32,len(h))*(.64+.78*w)
    sizes*=np.where(near,.65,1.)
    tree=cKDTree(pts)
    accepted=np.ones(len(pts),dtype=bool)
    for i in np.argsort(-sizes):
        if accepted[i]:
            accepted[tree.query_ball_point(pts[i],sizes[i]*.75)]=False
            accepted[i]=True
    chance=rng.random(len(h))
    shrubs=np.c_[pts,h,sizes,w,s,chance][accepted]
    # Short wind-bent grass and dry stalks, in clustered niches among the fractured rock.
    anchor=rng.uniform([2012,6620],[2130,6730],(8200,2))
    h,r,w,s=(sample(g,x,y,anchor)for g in (z,rock,wet,slope))
    keep=(h<490)&(s<1.14)&(r<.79)&(rng.random(len(h))<(.63+.48*w)*(1.-r))
    tussocks=np.c_[anchor[keep],h[keep],w[keep]]
    return shrubs,tussocks

if __name__=='__main__':
    x,y,z,r,c,w,s=ground()
    shrubs,tussocks=scatter(x,y,z,r,w,s)
    # Never move survey control points on the exposed surface.
    X,Y=np.meshgrid(x,y)
    mask=(X%5==0)&(Y%5==0)&(model._edge(X,Y)>20)
    difference=z[mask]-dem[((Y[mask]+17000)/5).astype(int),((X[mask]+35000)/5).astype(int)]
    assert np.max(abs(difference))<.001
    print('DEM shape, elevation range, measured controls, max error',z.shape,z.min(),z.max(),len(difference),np.max(abs(difference)))
    print('crown sites, grass clumps',shrubs.shape,tussocks.shape)
    np.savez(model.HERE/'surface.npz',**{k:g.astype(np.float32)for k,g in
        dict(x=x,y=y,z=z,rock=r,crack=c,wet=w,shrubs=shrubs,tussocks=tussocks).items()})
