"""Read HK80 archive georeferences and prepare small field-of-view digitisation sheets."""
from pathlib import Path
from zipfile import ZipFile
import rasterio
from rasterio.enums import Resampling
from rasterio.windows import from_bounds
from PIL import Image, ImageDraw
import argparse
import numpy as np

folder=Path('data/coast')
args=argparse.ArgumentParser()
args.add_argument('match',nargs='?')
args.add_argument('bounds',nargs='*',type=int)
args.add_argument('--step',type=int,default=500)
args.add_argument('--width',type=int,default=1152)
opt=args.parse_args()
for p in sorted(folder.glob('*.zip')):
    with ZipFile(p) as f:
        for name in f.namelist():
            if not name.lower().endswith('.tif'):continue
            ident=Path(name).stem
            if opt.match and opt.match not in ident:continue
            with rasterio.open(f'/vsizip/{p.resolve()}/{name}') as r:
                print(ident,r.count,r.colorinterp,r.shape,r.res,np.round(np.array(r.bounds)-[835000,817000]*2))
                if not opt.match: continue
                coords=opt.bounds or list(map(int,np.array(r.bounds)-[835000,817000]*2))
                x,y,X,Y=coords
                w=opt.width
                h=round((Y-y)*w/(X-x))
                window=from_bounds(*[int(a) for a in np.array(coords)+[835000,817000]*2],r.transform)
                arr=r.read(out_shape=(r.count,h,w),window=window,boundless=True,resampling=Resampling.average)
                if arr.shape[0]>=3: im=Image.fromarray(np.moveaxis(arr[:3],0,-1))
                elif str(r.colorinterp[0].name)=='palette':
                    lut=np.array(list(r.colormap(1).values()),dtype=np.uint8)
                    im=Image.fromarray(lut[arr[0]][:,:,:3])
                else: im=Image.fromarray(arr[0]).convert('RGB')
                import PIL.ImageEnhance
                im=PIL.ImageEnhance.Contrast(im).enhance(2.5)
                d=ImageDraw.Draw(im,'RGBA')
                for i in range(x,X,opt.step):
                    u=round(w*(i-x)/(X-x))
                    d.line([(u,0),(u,h)],(255,0,60,98))
                    d.text((u,1),str(i),fill='red',stroke_width=1,stroke_fill='white')
                    d.text((u,h-14),str(i),fill='red',stroke_width=1,stroke_fill='white')
                for j in range(Y,y,-opt.step):
                    v=round(h*(Y-j)/(Y-y))
                    d.line([(0,v),(w,v)],(255,0,60,98))
                    d.text((1,v),str(j),fill='red',stroke_width=1,stroke_fill='white')
                    d.text((w-33,v),str(j),fill='red',stroke_width=1,stroke_fill='white')
                im.save(Path("data/east")/f'{ident}_{x}_{y}.jpg',quality=84)
