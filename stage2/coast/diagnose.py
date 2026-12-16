from pathlib import Path
exec((Path.cwd()/'stage2/coast/test.py').read_text().split('summary=[]')[0])
A=np.empty(X.size,'f')
ob.data.attributes['hk_land_year'].data.foreach_get('value',A)
A=A.reshape(X.shape)
first=(A<2026)&(A>1945)
dirx=math.sin(math.radians(58.2))
diry=math.cos(math.radians(58.2))
direction=((X+1830.42)*dirx+(Y+1521.283)*diry)
across=((X+1830.42)*diry-(Y+1521.283)*dirx)
visible=(abs(across)<direction*.73)
high=(Z>12)&first&visible
print('high stats',int(high.sum()),int((visible&first).sum()),np.percentile(Z[visible&first],[50,95,99,99.9,100]))
p=np.argsort(Z[high])[-16:]
print(np.stack((X[high][p],Y[high][p],Z[high][p],A[high][p]),axis=-1).round(2))
a=state(3230)
b=state(3231)
for m in (first,first&visible):
    p=np.argmax((b-a)*m)
    print('biggest step',X.flat[p],Y.flat[p],Z.flat[p],A.flat[p],b.flat[p]-a.flat[p],visible.flat[p])
import csv
with open('timeline.csv') as f:
    pts=[(r['id'],float(r['start']),*ctx.xy(float(r['lon']),float(r['lat']))) for r in csv.DictReader(f)
        if r['grade']=='A' and r['lon'] and r['lat'] and r['start'].isdigit()]
for k,t,cx,cy in pts:
    if not (-5000<cx<8000 and -1600<cy<5200): continue
    a=np.clip(np.searchsorted(x,cx),0,len(x)-1)
    b=np.clip(np.searchsorted(y,cy),0,len(y)-1)
    loc=A[b-1:b+1,a-1:a+1]
    if max(1945,t)<loc.max():print('early compared to terrain vertices',k,t,round(cx),round(cy),loc)
