import numpy as np, math
d=np.load('assets/terrain/dem.npz')['z']
eye=np.array([-1830.42,-1521.283,417.5])
ang,tilt=np.deg2rad([58.2,-12.1])
a,b=np.sin(ang),np.cos(ang)
U=np.array([b,-a,0]);V=np.array([a*np.cos(tilt),b*np.cos(tilt),np.sin(tilt)])
W=np.cross(U,V)
def screen(x,y,z):
    p=np.stack((x,y,z),axis=-1)-eye
    return np.stack([640+(p@U)*917.33/(p@V),360-(p@W)*917.33/(p@V)],axis=-1)
def terrain(x,y):
    x=(x+35000)/10;y=(y+17000)/10
    i=x.astype('i');j=y.astype('i');x-=i;y-=j
    return (d[j,i]*(1-x)+d[j,i+1]*x)*(1-y)+(d[j+1,i]*(1-x)+d[j+1,i+1]*x)*y
print('columns projected screen px')
L,T=np.meshgrid(np.linspace(13,300,115),np.linspace(-.45,.85,200))
X=eye[0]+L*(a+b*T)
Y=eye[1]+L*(b-a*T)
H=terrain(X,Y)
print('distance',L[0,:4])
for a,b in [(13,21),(21,31),(31,45),(45,70),(70,120),(120,240),(240,300)]:
    I=(L>=a)&(L<b)
    print(a,b)
    for h in [0,1,2,4,8]:
        p=screen(X,Y,H+h)
        print(h,*[int(np.min(p[...,1][I&(abs(p[...,0]-s)<40)])) for s in range(400,1310,80)])
