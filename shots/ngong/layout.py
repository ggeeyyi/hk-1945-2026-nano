"""Projection QA for the Ngong Ping shot. Uses the shared DTM and no renderer."""
import sys
REV=int(sys.argv[1]) if len(sys.argv)>1 else 2
from survey import xyz, DEM, tr, TransformDirection
import numpy as np
from model import B,A,F,D,L,U,R,rope,camera,CAR
from math import degrees,atan2
from types import SimpleNamespace
def terrain(c):
    return DEM[np.rint((c[...,1]+17000)/5).astype('i'), np.rint((c[...,0]+35000)/5).astype('i')]
def gps(c): return tr.transform(*(c[:2]+[835000,817000]),direction=TransformDirection.INVERSE)
def rays(o,p,lens):
    d=(p-o)/np.linalg.norm(p-o)
    r=np.cross(d,(0,0,1))
    r/=np.linalg.norm(r)
    rot=np.stack((r,-np.cross(r,d),d),axis=1)
    def project(point):
        q=(point-o)@rot
        return np.rint([640,360]+q[...,:2]/q[...,2:]*1280*lens/36).astype('i')
    return project
def clearance(o,p):
    path=o+np.arange(0,.975,.005)[:,None]*(p-o)
    return np.min(path[:,2]-terrain(path))
if __name__=='__main__':
    print('statue - ',gps(B))
    print('hall1 - ',gps(np.array([-26458.27,-4007.06])))
    print('hall2 - ',gps(np.array([-26424.97,-4005.37])))
    print('Tower 7 to Tower 6 span',L)
    for s in np.arange(0,970,40):
        a=rope(s)
        print('%4dm   %d %d   rope=%.1f   ground=%d   D=%.1f   bearing from Buddha=%.1f   86mm Height=%d   eye+10 clearance=%.1f'%(s,a[0],a[1],a[2],terrain(a),np.linalg.norm((a-B)[:2]),degrees(atan2(*(a-B)[:2])),1280*86/36*34/np.linalg.norm((a-B)[:2]),clearance(a+[0,0,10],B)))
def fit(s=285, d=70, lens=165, bh=5, lane=3.7, speed=3.8, walk=3.1, offset=.07):
    cabin=rope(s,lane)-[0.,0.,3.5]
    anchor=B+[0.,0.,bh]
    delta=(cabin-anchor)/np.linalg.norm(cabin-anchor)
    right=np.cross((0,0,1),delta)
    origin=cabin+delta*d-right*offset*d+[0,0,1.4]
    target=anchor+right*(.18*36/lens*np.linalg.norm(origin-anchor))
    print('center',origin,target, lens,'DTM',terrain(origin),'LOS',clearance(origin,B))
    for t in (-4.,0.,4.):
        pos=origin+(rope(s+t*walk)-rope(s))
        pr=rays(pos,target,lens)
        print('t=',t, 'B crown',pr(B+[0,0,34]), 'base',pr(B),'car',pr(rope(s+t*speed,lane)-[0,0,3.5]),'cable',pr(rope(s+t*speed,lane)))
        for l in (lane,-lane):
            pp=np.array([pr(rope(ss,l)) for ss in np.arange(s-70,s+55,.05)])
            pp=pp[pp[:,0].argsort()]
            print('rope',l, np.rint(np.interp([0,410,640,1280],pp[:,0],pp[:,1])))

if __name__=='__main__':
    fit(350,69.5,192,9,3.7,3.8,3.12,.08)
    samples=[]
    # Check every camera position and geometric extent, without generating any frames here.
    bounds=np.array([[x,y,z] for x in [-1.11,1.11] for y in [-1.,1.] for z in [-4.94,.18]])@CAR
    for frame in range(5941,6421):
        u=(frame-5941)/479.
        eye,t,l=camera(SimpleNamespace(u=u,round=REV))
        o=np.array(eye)
        project=rays(o,np.array(t),l)
        car=project(rope(350+30.4*(u-.5),3.7)+bounds)
        box=np.r_[car.min(axis=0),car.max(axis=0)]
        samples.append(np.r_[box,clearance(o,B),np.linalg.norm(B-o)])
        if frame in [5941,6181,6420]:
            print('Master camera',frame,'eye',eye,'target',t,'lens',l,'Buddha',project(B+[0,0,34]),project(B),
                'car bounds',box,'hall',project(np.array([-26458,-4007,461])),'hall2',project(np.array([-26425,-4005,476])))
    data=np.asarray(samples)
    assert np.all(data[:,0]>550) and np.all(data[:,1]>25) and np.all(data[:,2]<1260) and np.all(data[:,3]<690)
    assert np.min(data[:,4])>0
    print('All 480 positions passed, cabin extent, LOS, distance extrema',data.min(axis=0),data.max(axis=0))
    i=int(round((B[0]+35000)/5))
    j=int(round((B[1]+17000)/5))
    window=DEM[j-400:j+400,i:i+400]
    r,c=np.unravel_index(np.argmax(window),window.shape)
    summit=np.array([-35000+(i+c)*5,-17000+(j-400+r)*5,window[r,c]])
    print('Highest 5 m DEM cell in 2 km East by ±2 km North around Buddha',summit,gps(summit))
    e,t,l=camera(SimpleNamespace(u=.5,round=REV))
    projected=rays(np.array(e),np.array(t),l)
    print('selected FOV and horizontal summit offset deg',2*degrees(atan2(18,l)),degrees(atan2(640-projected(summit)[0],l*1280/36)))
