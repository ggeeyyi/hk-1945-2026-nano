"""Photographic constraints from Underwaterbuffalo / East Dam 49, downsampled 720x432."""
import numpy as np
from scipy.optimize import least_squares
from survey import ll
def project(P, param):
    x,y,z,az,el,f=param
    az=np.deg2rad(az);el=np.deg2rad(el)
    delta=P-[x,y,z]
    X,Y,Z=delta.T
    W=X*np.cos(az)-Y*np.sin(az)
    D=X*np.sin(az)+Y*np.cos(az)
    H=Z*np.cos(el)-D*np.sin(el)
    L=Z*np.sin(el)+D*np.cos(el)
    return 360+f*20*W/np.maximum(0.1,L),216-f*20*H/np.maximum(0.1,L),L
Z=np.load('assets/terrain/original5.npy',mmap_mode='r')
def region(x0,y0,x1,y1):
    z=Z[(y0+17000)//5:(y1+17000)//5,(x0+35000)//5:(x1+35000)//5]
    y,x=np.indices(z.shape)
    return np.c_[x.ravel()*5+x0,y.ravel()*5+y0,z.ravel()]
R=region(21910,7275,22150,7500)
R=R[R[:,2]>1.4]
B=region(21300,7490,21905,7820)
B=B[B[:,2]>30]
C=region(21520,7900,22200,8300)
C=C[C[:,2]>25]
U=np.array([[21884,7938,1.25],[21402,7975,66],[21725,7760,18.2],[21750,7740,1.25],[21402,7975,66]])
T=np.array([[673,244],[390,200],[440,225],[442,244],[392,200]])
def fit(param,log=False):
    out=[]
    x,y,d=project(U,param)
    out.extend([(x[0]-673)/8,(y[0]-244)/3,(x[1]-390)/20,(y[1]-200)/2,(y[2]-225)/2,(y[3]-244)/2])
    for cloud,axis,measured in [(R,[30,75,105,145,180,210,242,283,300],[92,106,95,98,111,140,180,215,238]),(B,[245,265,285,303],[176,190,208,227]),(C,[500,530,555,590,625,660,690,715],[194,193,180,179,165,161,148,145])]:
        x,y,d=project(cloud,param)
        if cloud is R:
            xx=np.where(d>10,x,-9999); i=xx.argmax()
            out.extend([(x[i]-310)/9,(y[i]-250)/9])
            if log:print('Point',cloud[i],x[i],y[i])
        estimate=[]
        for u,v in zip(axis,measured):
            m=(d>10)&(abs(x-u)<90)
            e=(y[m]+.024*(x[m]-u)**2).min(initial=280)
            out.append(max(0,e-v)/10 if cloud is B else (e-v)/9)
            estimate.append(round(float(e)))
        if log:print(axis,measured,estimate)
    if log:
        print('control x, y, d',np.rint(np.array(project(U,param))).astype(int))
        print('position',ll(param[0],param[1]))
    return out
if __name__=='__main__':
    results=[]
    for f in [24,30,34]:
        for x,y in [(22170,7390),(22120,7375),(22250,7380),(22270,7330)]:
            R1=least_squares(fit,[x,y,5,303,2,f],bounds=([22040,7250,2,280,-3,18],[22600,7550,20,325,10,60]),loss='soft_l1',max_nfev=100)
            results.append((R1.cost,R1.x))
    for cost,param in sorted(results,key=lambda e:e[0])[:1]:
        print(cost,param);fit(param,True)
