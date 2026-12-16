from pathlib import Path
from bs4 import BeautifulSoup as soup
import io,requests,sys,zipfile
from PIL import Image,ImageDraw
D=Path('data/saikung')
files={}
url='https://commons.wikimedia.org/wiki/Category:'
cats={'dolosse':'Dolosse_at_East_Dam,_High_Island_Reservoir','popinchau':'Po_Pin_Chau','eastdam':'East_Dam,_High_Island_Reservoir'}
s=requests.Session()
s.headers['User-Agent']='HK local archival research saikung/1.0 (private study)'
for code,cat in cats.items():
    f=D/(code+'.html')
    if not f.exists():
        r=s.get(url+cat,timeout=15)
        r.raise_for_status()
        f.write_bytes(r.content)
    for i,t in enumerate(soup(f.read_bytes(),'html.parser').select('li.gallerybox')):
        k=code[0]+str(i)
        if t.img and t.img.get('src'):
            files[k]=(t.a['href'], t.img['src'].split('?')[0].replace('thumb.wikimedia.org/','upload.wikimedia.org/'))
args=sys.argv[1:]
if not args:
    for k,v in files.items():
        print(k,v[0][11:])
elif args[0]=='info':
    for a in args[1:]:
        f=D/(a+'.html')
        link='https://commons.wikimedia.org'+files[a][0]
        if not f.exists():
            r=s.get(link,timeout=15)
            print(link,r.status_code)
            if not r.ok: continue
            f.write_bytes(r.content)
        print(a,link)
        h=soup(f.read_bytes(),'html.parser')
        for t in h.select('tr'):
            x=' '.join(t.stripped_strings)
            if len(x)<180 and any(i in x.lower() for i in ('author','date','location','lens','focal','model','attribution')):
                print(x)
        print([x.get('href') for x in h.select('a.external') if 'creativecommons.org/' in x.get('href','')][:4])
elif args[0]=='historic':
    import rasterio
    from rasterio.windows import from_bounds
    z=Path('data/coast/Hong-Kong-(1927-&-1957).zip')
    names=zipfile.ZipFile(z).namelist()
    print(names)
    f=next(i for i in names if i.lower().endswith('1957.tif'))
    with rasterio.open('zip://'+str(z)+'!'+f) as src:
        print(src.bounds,src.transform,src.crs)
        c=src.read(window=from_bounds(850000.,822000.,858000.,828000.,src.transform))
        if c.shape[0]==1:
            img=Image.fromarray(c[0]).convert('P')
            pal=src.colormap(1)
            img.putpalette([j for i in range(256) for j in pal[i][:3]])
            img=img.convert('RGB')
        else: img=Image.fromarray(c[:3].transpose((1,2,0)))
        dr=ImageDraw.Draw(img,'RGBA')
        for i in range(16):
            a=i*img.width/16
            dr.line((a,0,a,img.height),fill=(230,0,0,120))
            dr.text((a,0),str(15000+i*500),fill=(255,0,0))
        for i in range(12):
            b=i*img.height/12
            dr.line((0,b,img.width,b),fill=(230,0,0,120))
            dr.text((0,b),str(11000-i*500),fill=(255,0,0))
        img.save(D/'historic.jpg',quality=91)
else:
    sheet=Image.new('RGB',(5*126,116*((len(args)+4)//5)))
    dr=ImageDraw.Draw(sheet)
    for i,a in enumerate(args):
        file,src=files[a]
        f=D/('s'+a+'.jpg')
        try:
            if not f.exists():
                r=s.get(src,timeout=6)
                if r.status_code!=200:
                    print(a,r.status_code)
                    if r.status_code==429: break
                    continue
                f.write_bytes(r.content)
            im=Image.open(f); im.thumbnail((124,98))
            x=i%5*126; y=i//5*116
            sheet.paste(im,(x,y)); dr.text((x,y+98),a,fill='white')
        except Exception as e: print(str(e)[:100])
    sheet.save(D/'sheet.jpg',quality=84)
