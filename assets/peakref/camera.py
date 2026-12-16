"""Calibrate Lugard Road's image-plane geometry. Coordinates in EPSG:2326, metres.

The 2015 source is 720 by 540 after resizing. Use centre of visible upper edge
for flat tops and tallest visible tip for spires. This fits a rectilinear
approximation only. The lens distortion and principal point are unknown.
"""
import json
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from pyproj import Transformer

out=Path('assets/peakref')
project=Transformer.from_crs(4326,2326,always_xy=True).transform
anchor=project(114.14681,22.27817)
# OSM centroid, approximate roof elevation (architectural height plus base),
# manually read x,y on 2015 non-panoramic photograph.
points=[
    ('ICC',834552.5,818269.9,489.,28,143),
    ('IFC2',834454.6,816267.7,421.,361,150),
    ('IFC1',834215.,816247.2,216.,316,235),
    ('Exchange2',834347.6,816112.2,194.,392,244),
    ('Exchange1',834359.9,816062.4,194.,412,244),
    ('Jardine',834441.8,816013.4,184.,443,245),
    ('CK',834586.4,815628.3,295.,608,208),
    ('BOC',834690.6,815600.,384.,637,164),
]
# Same order as first six entries above. The eastern sites are outside the 2026 view.
measured_2026=np.array([(169,114),(465,122),(418,201),(491,213),(511,213),(544,214)])
test=[
    ('HSBC',834481.2,815712.7,186.0),
    ('CentralPlaza',835935.,815677.,380.0),
    ('TheCenter',833985.7,816192.1,355.),
    ('Hopewell',835724.4,815082.3,252.),
    ('TST_Peninsula_base',*project(114.171779,22.2951748),6.),
    ('KaiTak1945',*project(114.2019570,22.3328086),5.),
    ('KaiTak1958',*project(114.2011380,22.3176282),5.),
    ('KaiTak1974',*project(114.2041508,22.3149344),5.),
    ('LionRock',837330.,823760.,494.),
    ('TaiMoShan',830870.,830100.,957.),
    ('KowloonPeak',841050.,822390.,600.),
    ('CentralShore',834551,816281,6.),
    ('ICCground',834552.5,818269.9,6.),
    ('Admiralty',834831,815716,6.),
    ('MidHarbour',835133,816818,1.25),
]

def image_plane(p,xyz,W,H):
    e,n,z,az,pitch,roll,lens=p
    a,b,r=np.radians([az,pitch,roll])
    right=np.array([np.cos(a),-np.sin(a),0.])
    fwd=np.array([np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),-np.sin(b)])
    down=np.cross(fwd,right)
    d=xyz-np.array([e,n,z])
    sx,sy=np.cos(r)*right-np.sin(r)*down,np.sin(r)*right+np.cos(r)*down
    return np.stack([W/2+W*lens/36*(d@sx)/(d@fwd), H/2+W*lens/36*(d@sy)/(d@fwd)],axis=1)

def calculate():
    xyz=np.array([p[1:4] for p in points])
    measured=np.array([p[4:6] for p in points])
    seed=np.array([*anchor,400,58,11,0,26.])
    def fit(p):
        return (image_plane(p,xyz,720,540)-measured).ravel()
    solved=least_squares(fit,seed,loss='soft_l1',f_scale=4).x
    print('Free',np.round(solved,2))
    print('per control point free', np.round(fit(solved).reshape(-1,2),1))
    approx=seed.copy()
    def fit_fixed(p):
        approx[2:]=p
        return fit(approx)
    approx[2:]=least_squares(fit_fixed,seed[2:],loss='soft_l1',f_scale=4).x
    print('At lookout',np.round(approx,2))
    print('per control point fixed',np.round(fit(approx).reshape(-1,2),1))
    print('Test points',np.round(image_plane(approx,np.array([p[1:4] for p in test]),720,540),1))
    gps=project(114.146811,22.278164)
    def fit_gps(p):
        return (image_plane([*gps,*p],xyz[:6],720,540)-measured_2026).ravel()
    fit26=least_squares(fit_gps,[400.,46.,14.,0.,26.],loss='soft_l1',f_scale=4).x
    print('2026 check at EXIF GPS',np.round(fit26,2),np.round(fit_gps(fit26),1))
    target=[*anchor,610.,60.,12.3,0.,20.4]
    pred=image_plane(target,np.array([p[1:4] for p in points+test]),1280,720)
    ndc={}
    for p,px in zip(points+test,pred):
        ndc[p[0]]=np.round(px,2).tolist()
        print(p[0],ndc[p[0]])
    terrain=Path('assets/terrain/original5.npy')
    supplemental={}
    if terrain.is_file():
        # Sensitivity check using the nearest local DTM grid values, plus
        # the height assumptions from the approved landmark catalogues.
        dtm=np.load(terrain,mmap_mode='r')
        elev=lambda x,y: int(dtm[round((y-800000)/5),round((x-800000)/5)])
        ground=[elev(*p[1:3]) for p in points]
        refined=xyz.copy()
        refined[:,2]=np.array(ground)+np.array([484.,412.,210.,188.,188.,178.5,282.8,367.4])
        def refine(p): return (image_plane([*anchor,*p],refined,720,540)-measured).ravel()
        result=least_squares(refine,seed[2:],loss='soft_l1',f_scale=4).x
        supplemental=dict(anchor_grid=elev(*anchor),ground=ground,
            approx_2015_DTM=[*anchor,*result],DTM_rms_px=np.sqrt(np.mean(refine(result)**2)))
    report=dict(keys=['E','N','z','azimuth','depression','roll','lens36'],
                free=solved.tolist(),at_lookout=approx.tolist(),approx_rms_px=float(np.sqrt(np.mean(fit(approx)**2))),
                at_2026_GPS=[*gps,*fit26],rms_px_2026=float(np.sqrt(np.mean(fit_gps(fit26)**2))),
                free_rms_px=float(np.sqrt(np.mean(fit(solved)**2))),film_proposed=target,
                predicted_xy_1280x720=ndc,DTM_sensitivity=supplemental)
    (out/'camera.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__': calculate()
