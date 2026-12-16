"""Clip the 2019 Lands Department 5 m DTM and remove Kwun Mun construction
for the pre-reservoir view. Local HK80 metres, south-first grids.
"""
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
import json
from PIL import Image, ImageDraw
D=Path('shots/saikung')
x0,y0,x1,y1=15600,7000,22500,10300
src=np.load('assets/terrain/original5.npy',mmap_mode='r')
z=src[(y0+17000)//5:(y1+17000)//5+1,(x0+35000)//5:(x1+35000)//5+1].astype(float)
y,x=np.indices(z.shape)*5; x+=x0; y+=y0
r={row[0]:np.array(row[-1]) for row in json.loads((D/'outline.json').read_text())}
road=r['85848325']
# Include the crest's short southern return to tie into its abutment.
road=np.concatenate([r['103001305'][-4:-1],road])
s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(road,axis=0),axis=1))]
print('Road',s[0],s[-1],road[:4],road[-4:])
def chain(pts):
    return [[round(float(x),2),round(float(y),2)] for x,y in pts]
def mask(points):
    im=Image.new('L',z.shape[::-1])
    ImageDraw.Draw(im).polygon([((a-x0)/5,(b-y0)/5) for a,b in points],fill=1)
    return np.array(im,dtype=bool)
# 1957 Lands Department HIST-HA26-1957, manually traced on the 500 m grid,
# endpoints tied to the still exposed rock headlands to reduce map distortion.
nw=[(16650,8940),(17240,9050),(17440,9220),(17740,9160),(18000,9240),
    (18180,9420),(18500,9460),(19070,9380),(19350,9340),(19710,9110),
    (19890,9070),(20120,9060),(20400,8960),(20560,8740),(20900,8500),
    (21020,8410),(21160,8460),(21240,8410),(21270,8270),(21470,8090),
    (21600,8050),(21840,8000),(21885,7930),(21980,7900)]
se=[(21890,7450),(21800,7500),(21720,7525),(21620,7490),(21510,7630),
    (21380,7760),(21260,7890),(21040,7990),(20960,7990),(20890,8180),
    (20680,8220),(20500,8180),(20320,8110),(20150,8130),(19950,8220),
    (19780,8380),(19660,8390),(19570,8560),(19330,8570),(19230,8640),
    (19170,8450),(19090,8330),(18900,8560),(18780,8700),(18620,8760),
    (18440,8760),(18290,8750),(17930,8800),(17860,8880),(17730,8910),
    (17660,8870),(17570,9000),(17460,8940),(17220,8830),(16930,8640),
    (16650,8400)]
channel=mask(nw+se)
# Inclined shore in the drowned valley, preserving the surviving hills above it.
basin=(z==45)&(x>16500)&(x<21600)&(y>7300)
basin=ndi.binary_closing(basin,iterations=3)
l,n=ndi.label(basin); basin=l==l[(8250-y0)//5,(20500-x0)//5]
if not (20000<basin.sum()<400000): raise ValueError(basin.sum())
inside=ndi.distance_transform_edt(basin)*5
d=ndi.distance_transform_edt(~channel)*5
rim=45*(d/(d+inside+1))**.85
old=np.where(basin,rim,z)
# Interpolate both excavated abutments to zero inside the historic opening.
# Drop engineered surfaces in the inundation corridor, taper to surrounding relief.
east=mask([(21000,8140),(21310,7750),(21450,7580),(21635,7480),(21920,7510),
           (21890,7940),(21600,8180),(21400,8230)])
west=mask([(16590,9320),(17410,9070),(17610,8910),(17030,8420),(16730,8250),(16480,8380)])
dist=ndi.distance_transform_edt(~(east|west))*5
influence=np.clip(1.-dist/85.,0.,1.)
shore=ndi.gaussian_filter(np.minimum(.49*d,old),1)
old=old*(1-influence)+shore*influence
old=np.where(channel,-2.,old)
# The DEM contains paths incised into the northern abutment. Fill the narrow
# ledges surviving immediately adjacent to the channel with local slopes.
m=(x>21450)&(x<21900)&(y>7870)&(y<8200)&~channel
old[m]=ndi.gaussian_filter(old,3.4)[m]
# Modern engineered surfaces will be added as separate geometry. Trim land
# underneath to prevent bleed-through with the shared lower-resolution terrain.
m1=(x>21200)&(x<21690)&(y>7650)&(y<8210)
def road_slope(x,y):
    from scipy.spatial import cKDTree
    pts=np.stack([np.interp(np.arange(0,s[-1],1),s,road[:,j]) for j in [0,1]],axis=1)
    t=np.gradient(pts,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]
    p=np.stack((x,y),axis=-1)
    d,i=cKDTree(pts).query(p,workers=1)
    d=((p-pts[i])*t[i][:,::-1]*[1,-1]).sum(axis=1)
    return d,i
d1,i1=road_slope(x[m1],y[m1])
cut=(d1>-6)&(d1<116)&(i1>4)&(i1<s[-1]-7)
main=z.copy()
main[m1]=np.where(cut,np.minimum(z[m1],63-np.maximum(0,d1-3)*.55),z[m1])
# Cofferdam shoreline from OSM way 967753401, inward normals point NW.
endpoints=r['967753401'][1:3]
delta=endpoints[1]-endpoints[0]
length=np.linalg.norm(delta)
u,v=delta/length
xp=x-endpoints[0,0]; yp=y-endpoints[0,1]
dc=u*yp-v*xp; sc=u*xp+v*yp
cut=(sc>0)&(sc<length)&(dc>-6)&(dc<40)
main[cut]=np.minimum(main[cut],np.minimum(15,dc[cut]*.49-1.4))
# Isolate Po Pin Chau from Fa Shan, partially bridged in the 5 m grid.
slot=mask([(21898,7460),(21901,7441),(21976,7354),(21993,7357),(21956,7400),(21916,7449)])
# Map the foot of the cliff from the first dry southern grid cells.
xc=np.arange(21915,22146,5)
yc=np.array([y[(x==a)&(y<7500)&(z>=2)].max() for a in xc])
# Local cliff detail displaces the low-resolution outer wedge of the stack.
relief=np.interp(x,xc,yc)-y
taper=np.clip(np.minimum((x-21920)/14,(22138-x)/10),0,1)
for mat in [old,main]:
    mat[slot]=-2.
    # Slightly recessed common backing surface behind the rhyolitic columns.
    mat-=np.where((relief>-6)&(relief<30),np.clip((30-relief)/16,0,1)*4.5*taper,0)
print('Cells',basin.sum(),channel.sum(),'Common local terrain',xc,yc)
print('Breakwater',endpoints,length)
# Downsample the road to a compact reusable spline.
(D/'axis.json').write_text(json.dumps({'crest':chain(road),'breakwater':chain(endpoints),'shore':chain(zip(xc,yc))},separators=(',',':')))
np.savez_compressed(D/'terrain.npz',historic=old.astype('f4'),present=main.astype('f4'),x0=x0,y0=y0)
