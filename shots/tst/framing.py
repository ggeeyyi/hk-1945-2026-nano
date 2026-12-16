"""Project the successive camera and ferry tracks, without rendering."""
import numpy as np
from types import SimpleNamespace
from model import camera,ship_position
from math import degrees,atan2,sin,cos,atan,hypot
for rnd in (1,2,3,4):
    eye,_,_=camera(SimpleNamespace(round=rnd,u=1.))
    print("ROUND",rnd,"END",eye)
    for xy in [(557.,117.),eye[:2]]:
        x,y=xy
        bear=[(degrees(atan2(x+545,y+732))+180.-degrees(atan(208/480))),
              (degrees(atan2(x+309,y+1399))+180.-degrees(atan(4/480)))]
        print("Calibrated orientations via IFC and BOC",xy,bear,"mean",np.mean(bear))
    metrics=[]
    for f in range(7261,8161):
        ctx=SimpleNamespace(round=rnd,u=(f-7261)/899)
        eye,tar,lens=camera(ctx)
        eye=np.array(eye)
        fw=np.array(tar)-eye; fw=fw/np.linalg.norm(fw)
        right=np.cross(fw,[0,0,1]);right/=np.linalg.norm(right)
        up=np.cross(right,fw)
        def project(point):
            d=np.array(point)-eye
            return np.array([(d@right)/max(1.,d@fw)*1280*lens/36+640,360-(d@up)/max(1.,d@fw)*1280*lens/36])
        fx,fy,b=ship_position(ctx)
        pts=np.array([project([fx+u*cos(b)-v*sin(b),fy+u*sin(b)+v*cos(b),h]) for u in [-16.,16.] for v in [-3.6,3.6] for h in [1.3,7.3]])
        if f in (7261,7490,7711,8160):
            print(f,'eye',eye,'IFC',project([-545,-732,416]),'BOC',project([-309,-1399,367]))
            if f!=8160:
                print('ship',project([fx,fy,5.7]),'envelope',pts.min(axis=0),pts.max(axis=0),'size',np.ptp(pts,axis=0),'range',np.linalg.norm([fx-eye[0],fy-eye[1],5.7-eye[2]]))
                assert np.all(pts.min(axis=0)>0) and np.all(pts.max(axis=0)<[1280.,720.])
        metrics.append([*project([-545,-732,416]),*project([-309,-1399,367])])
    print('Envelope IFC/BOC all 900 frames',np.min(metrics,axis=0),np.max(metrics,axis=0))
    assert np.all(np.min(metrics,axis=0)>0)
    assert np.all(np.max(metrics,axis=0)<[1280.,720.,1280.,720.])
    assert camera(SimpleNamespace(round=rnd,u=.95))==camera(SimpleNamespace(round=rnd,u=1.))
print('PASS')
