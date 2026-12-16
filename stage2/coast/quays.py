"""Test the modified low shore against navigation and against the uncorrected mesh."""
from pathlib import Path
exec((Path.cwd()/'stage2/coast/test.py').read_text().split('summary=[]')[0])
from stage2.coast import film
from stage2.fleet.film import routes
from stage2.tst.distant import sailing
sea=ctx.sea
old_protect=film._protect_parcels
before={}
def record(*args):
    before['z']=args[2].copy()
    before['t']=args[3].copy()
    old_protect(*args)
    before['after']=args[3].copy()
    before['new']=args[2].copy()
film._protect_parcels=record
prepare(ctx,X,Y,z,modern[j,i]==0,[airport,tst])
changes=(before['t']!=before['after'])|(before['z']!=before['new'])
r,c=changes.nonzero()
B=before['z']
D=before['t']
A=before['after']
H=before['new']
print('x,y,old_z,new_z,old_t,new_t,cardinal_dry,diagonal_dry')
isolated=0
for R,C in zip(r,c):
    test=(H[R-1:R+2,C-1:C+2]>sea)&(A[R-1:R+2,C-1:C+2]<=A[R,C])
    test[1,1]=False
    count=int(test[1,0])+int(test[1,2])+int(test[0,1])+int(test[2,1])
    print([round(float(q),2) for q in (x[C],y[R],B[R,C],H[R,C],D[R,C],A[R,C])],count,int(test.sum())-count)
    if not count:isolated+=1
print('isolated',isolated)
def distance(xp,yp):
    # The whole area affected by changing a vertex lies inside these boxes.
    return np.hypot(np.maximum(np.maximum(x[c-1]-xp,xp-x[c+1]),0),np.maximum(np.maximum(y[r-1]-yp,yp-y[r+1]),0))
f=np.arange(721,5041)
t=np.array([frame_year(q) for q in f])
d,near=1e9,-1
for k,item in enumerate(routes()):
    kind,x0,y0,a,l,st,end,tint,v=item
    elapsed=(f[(t>=st)&(t<end)]-1)/60
    if not len(elapsed):continue
    # Circumscribed circle includes broadest reported beam.
    margin=distance(x0+v*math.cos(math.radians(a))*elapsed[:,None],y0+v*math.sin(math.radians(a))*elapsed[:,None]).min()-.52*l
    if margin<d:d,near=margin,k
print('fleet minimum conservative clearance (m)',round(d,1),'route',near)
tx,ty=np.array([sailing(q) for q in f]).T
m1=distance(tx[:,None],ty[:,None]).min()-30.
m2=distance(373.1,184.9).min()-32.
print('TST moving and berthed conservative clearance (m)',round(m1,1),round(m2,1))
print('max z of newly dry vertices',float(H[changes&(B<=sea)].max()))
assert d>0 and m1>0 and m2>0
assert isolated==0
