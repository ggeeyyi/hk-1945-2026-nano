import sys;sys.path.insert(0,'.')
from shots.saikung.model import *
from types import SimpleNamespace as C
ctx=C(shot='saikung',year=2026)
for ctx.u in [0,.5,1]:
    (a,b,c),pt,l=camera(ctx);d=np.arange(1.,850.,.3)
    V=np.array(pt)-[a,b,c];V/=np.linalg.norm(V);S=np.cross(V,[0.,0.,1.]);S/=np.linalg.norm(S);U=np.cross(S,V)
    for i,j in [(15,15),(50,25),(105,30),(35,110),(150,120),(1140,360),(1050,320),(1220,360)]:
        ray=V+(i-640)*S/1066.67+(360-j)*U/1066.67
        x,y,z=ray[:,None]*d[None,:]+np.array([[a],[b],[c]])
        h=terrain(ctx,x,y,np.zeros_like(x));k=np.where(h>z)[0]
        if len(k):
            k=k[0]
            print(ctx.u,i,j,'xyz =',*(round(float(v[k]),1) for v in [x,y,z]),'depth',round(np.interp(x[k],np.array(A['shore'])[:,0],np.array(A['shore'])[:,1])-y[k],1))
