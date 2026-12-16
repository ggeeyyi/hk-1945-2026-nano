"""Plan inspection of HK Lands Dept DTM. No scene imagery."""
import numpy as np, pyproj, sys
from PIL import Image, ImageDraw
trans=pyproj.Transformer.from_crs(4326,2326, always_xy=True)
def xy(lon,lat):
    a,b=trans.transform(lon,lat)
    return round(a-835000,1),round(b-817000,1)
print(xy(114.372691,22.363587))
x0,y0,x1,y1,s,grid=map(int,sys.argv[1:] or [20600,7300,22000,8550,3,100])
Z=np.load('assets/terrain/original5.npy',mmap_mode='r')
z=Z[(17000+y0)//5:(17000+y1)//5,(35000+x0)//5:(35000+x1)//5][::-1]
print(z.shape,z.min(),z.max(), np.bincount(np.clip(z.ravel(),0,None))[:80])
dy,dx=np.gradient(z.astype(float),5,5)
sh=(np.clip((-.7*dx+.2*dy+.45)/np.sqrt(dx*dx+dy*dy+1),-.5,1)+.7)*.63
color=np.minimum(np.maximum(np.stack([z*1.6+48,110+z,40+z],axis=-1)*sh[...,None],0),255).astype('uint8')
color[z==0]=(16,45,72)
color[(z>0)&(z<=2)]=(51,90,114)
im=Image.fromarray(color).resize((s*z.shape[1],s*z.shape[0]),Image.Resampling.NEAREST)
dr=ImageDraw.Draw(im,'RGBA')
for x in range(x0,x1,grid):
    a=s*(x-x0)/5
    dr.line((a,0,a,im.height),fill=(255,255,255,70))
    dr.text((a,1),str(x),fill='white')
    dr.text((a,im.height-15),str(x),fill='white')
for y in range(y0,y1,grid):
    b=im.height-s*(y-y0)/5
    dr.line((0,b,im.width,b),fill=(255,255,255,70))
    dr.text((0,b-12),str(y),fill='white')
    dr.text((im.width-32,b-12),str(y),fill='white')
im.save('shots/saikung/plan.png')
