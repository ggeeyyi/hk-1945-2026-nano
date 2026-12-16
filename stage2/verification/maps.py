"""Sample the source TIFFs in native HK80 using each associated world file."""
from check import HERE,ROOT,write
import numpy as np, io,zipfile,sys
from PIL import Image,ImageDraw
from assets.coast.coast import land
import shapely as sh

Image.MAX_IMAGE_PIXELS=95_000_000
def sheets(align=False):
    a,b,c=('Kowloon-Peninsula-(Batch-1)','Wan-Chai-(1947)','Kowloon-Peninsula-(Batch-2)')
    for code,archive in ((('HD25-1963',a),('HE08-1970',c)) if align else (('HD28-1947',a),('HD30-1947',b),('HE08-1970',c))):
        with zipfile.ZipFile(ROOT/f'data/coast/{archive}.zip') as zf:
            name=next(s for s in zf.namelist() if s.endswith(code+'.tfw'))
            xs,m,n,ys,x0,y0=map(float,zf.read(name).decode().split())
            assert m==n==0
            f=io.BytesIO(zf.read(name.replace('tfw','tif')))
            with Image.open(f) as im:
                im=im.convert('RGB')
                pixels=np.asarray(im)
                def patch(x,y,r=18.):
                    j=round((x+835000-x0)/xs)
                    i=round((y+817000-y0)/ys)
                    k=round(r/xs)
                    if not(k<=i<pixels.shape[0]-k and k<=j<pixels.shape[1]-k): raise ValueError((x,y))
                    return pixels[i-k:i+k+1,j-k:j+k+1].reshape(-1,3).astype(float)
                yield code,patch,im,(xs,ys,x0-835000,y0-817000)
                del patch,pixels

def alignment():
    sheet=Image.new('RGB',(1250,760),'white')
    d=ImageDraw.Draw(sheet)
    for k,(code,patch,im,(dx,dy,X,Y)) in enumerate(sheets(True)):
        x,y=2375,4350
        crop=im.crop((round((x-X)/dx),round((y-Y)/dy),round((x+1800-X)/dx),round((y-2250-Y)/dy)))
        sheet.paste(crop.resize((600,750)),(k*621,0))
        d.text((k*621,0),code,fill='#990000')
        for i in range(2400,4175,150):
            px=round(k*621+(i-x)/3)
            py=round((y-(3724-(i-2856)*np.tan(np.deg2rad(43.85))))/3)
            d.ellipse([px-2,py-2,px+2,py+2],fill='#ff0000')
    sheet.save(HERE/'align.jpg',quality=90)

def overview():
    areas=[(-1000,3000,5000,0),(-3000,0,3000,-3000),(-1000,5000,7000,1000)]
    sheet=Image.new('RGB',(1050,1575),'white')
    dr=ImageDraw.Draw(sheet)
    for k,(code,patch,im,(dx,dy,X,Y)) in enumerate(sheets()):
        x,y,r,b=areas[k]
        crop=im.crop((round((x-X)/dx),round((y-Y)/dy),round((r-X)/dx),round((b-Y)/dy)))
        sheet.paste(crop.resize((1000,500)),(50,525*k))
        for v in range(y,b-1,-500):
            row=525*k+round((y-v)*500/(y-b))
            dr.text((2,row),str(v),fill='black')
            for u in range(x,r,500):
                j=50+round((u-x)*1000/(r-x))
                dr.line([(j-3,row),(j+3,row)],fill='#ff3318',width=2)
                dr.line([(j,row-3),(j,row+3)],fill='#ff3318',width=2)
                if v==b:dr.text((j-5,row+3),str(u),fill='black')
    sheet.save(HERE/'sources.jpg',quality=90)

# Manual readings from sources.jpg, in px. Meridian and parallel are
# vertically and horizontally oriented indices of the independent reading.
# 'W' has open water to the west, 'E' to the east, and so forth.
stations=[
    (0,'Yau Ma Tei','W',[(257,83),(271,167),(245,250),(230,300),(245,333)]),
    (0,'TST West','W',[(267,367),(274,400),(280,433)]),
    (0,'TST East','E',[(414,442),(416,417),(433,367),(442,317),(458,267)]),
    (0,'TST South','S',[(307,463),(343,460),(383,456)]),
    (0,'Hung Hom','S',[(495,239),(533,237),(567,246),(600,267),(650,298),(683,311)]),
    (1,'Western','N',[(100,597),(150,583),(217,588),(267,593)]),
    (1,'Central','N',[(300,601),(350,618),(383,636),(417,656),(450,701),(483,707)]),
    (1,'Wan Chai','N',[(633,756),(667,759),(717,756),(767,746),(800,739),(850,721)]),
    (2,'Kai Tak SW','S',[(600,1295),(650,1343),(700,1391),(750,1439)]),
    (2,'Kai Tak NE','N',[(600,1250),(650,1298),(700,1346),(750,1394)]),
    (2,'Kai Tak tip','E',[(792,1424),(782,1434),(772,1444)]),
    (2,'Kwun Tong','W',[(861,1393),(888,1433),(910,1467)])]
def score():
    from shore import grid
    with np.load(ROOT/'assets/terrain/dem.npz') as f:dem=dict(f)
    from scipy.ndimage import map_coordinates
    result=[]
    for k in range(3):
        t=(1947,1947,1970)[k]
        dx=(6,6,8)[k]
        y0=(500,525,1675)[k]
        x0=(216+2/3,550,175)[k]
        points=[(group,side,i,j,round((i-x0)*dx),round((y0-j)*dx))
                for h,group,side,readings in stations if h==k for i,j in readings]
        gx=np.arange(min(p[4] for p in points)-404,max(p[4] for p in points)+408,4.)
        gy=np.arange(min(p[5] for p in points)-404,max(p[5] for p in points)+408,4.)
        X,Y,a,z,_=grid(gx,gy,dem)
        field=z(t)
        for group,side,i,j,x,y in points:
            u,v={'W':(-1,0),'E':(1,0),'N':(0,1),'S':(0,-1)}[side]
            r=np.arange(-400,400.1,1.)
            px,py=x+u*r,y+v*r
            def crossing(dry):
                q=(r[:-1]+.5)[dry[:-1]&~dry[1:]]
                return q[np.argmin(abs(q))] if len(q) else ''
            e1=crossing(sh.contains_xy(land(t),px,py))
            e2=crossing(map_coordinates(field,[(py-gy[0])/4,(px-gx[0])/4],order=1)>1.25)
            result.append([('HD28','HD30','HE08')[k],t,group,side,i,j,x,y,e1,e2])
        del X,Y,z,field,a
    write('stations.csv','map year region wet_side pixel_u pixel_v local_x local_y stage1_seaward_m film_seaward_m',result)
    # HE08 has several near-parallel road and planning lines. Verify the
    # selected seawalls by integrating darkness along the 43.85-degree axis.
    if (HERE/'sources.jpg').is_file():
        im=255.-np.asarray(Image.open(HERE/'sources.jpg').convert('L'))
        x=np.arange(629,754)
        ys=np.arange(1333,1400)
        vals=im[np.rint((x-700)*np.tan(np.deg2rad(43.85))+ys[:,None]).astype(int),x].mean(1)
        write('HE08_profile.csv','pixel_y_at_700 mean_ink',list(zip(ys,vals.round(3))))
    for idx in (-2,-1):
        delta=abs(np.array([row[idx] for row in result if row[idx]!='']))
        print(('stage 1','stage 2')[idx],len(delta),'of',len(result),'median/p90/max',np.quantile(delta,[.5,.9,1]),'within 50m',sum(delta<=50.))
        print([r for r in result if r[idx]=='' or abs(r[idx])>50])

if __name__=='__main__':
    if '--align' in sys.argv:alignment()
    if '--sheet' in sys.argv:overview()
    score()
