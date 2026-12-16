"""Collect small, attributed, internal references only. Run from project root."""
import io,json,re,sys,time
from pathlib import Path
from urllib.parse import quote
from PIL import Image,ImageOps
import requests,bs4
data=Path('data/tsing')
data.mkdir(exist_ok=True,parents=True)
session=requests.Session()
session.headers.update({'User-Agent':'HK-Skylines/0.2 (Hong Kong landscape reference comparison) requests'})
choices=[
    'Sunset with Tsing Ma Bridge 17-03-2026(1).jpg','Tsing Ma Bridge 2008.jpg',
    'Tsing Ma Bridge night view.jpg','Tsing Ma Panorama (198029845).jpeg',
    'Tsing Yi West 2010.JPG', 'Tsing Ma Bridge, Hong Kong.jpg',
    'Tsing Ma Bridge.JPG','Tsing Ma Bridge.jpg','Tsing ma bridge.jpg',
    'Tsing Ma Bridge 2026 01 part1.jpg', 'Tsing Ma Bridge 3.jpg',
    'Tsing Ma Bridge 2008 (cropped).jpg','Lantau Link Visitors Center 7.JPG',
    'Bridge Tower of Tsing Ma Bridge (Hong Kong).jpg','HK Lantau Bridges.jpg',
    'Tsing Ma Bridge 20160308.JPG','Tsing Ma Bridge 25-04-2026(4).jpg',
    'Lantau Link - panoramio.jpg','Tsingmabridge.jpg', 'Tsing Ma Bridge 1.jpg',
    'Tsing Ma Bridge (1).jpg','Tsing Ma Bridge 2.jpg', 'Lantau Link Visitors Center 4.JPG',
    'Tsing Ma Bridge-2.JPG','Tsing Yi 1.jpg','Tsing Ma Bridge 02-06-2026(2).jpg',
    'Tsing Ma Bridge 25-04-2026(1).jpg','Tsing Ma Bridge 25-04-2026(2).jpg',
    'Tsing Ma Bridge 05-10-2014(1).jpg','1999年 青马大桥 青屿干线 Lantau Link - panoramio.jpg',
]
def get(i):
    f,meta=data/f'c{i}.jpg',data/f'c{i}.json'
    if f.exists() and meta.exists(): return
    title=choices[i]
    url='https://commons.wikimedia.org/wiki/File:'+quote(title.replace(' ','_'),safe='(),')
    r=session.get(url,timeout=15)
    r.raise_for_status()
    h=bs4.BeautifulSoup(r.content,'html.parser')
    lic=[a['href'] for a in h.select('#mw-content-text a[href*=creativecommons]') if re.search('licenses/by|publicdomain/zero|publicdomain/mark',a['href'])]
    if not lic:
        print(i,'no CC found');return
    info=h.select_one('table.fileinfotpl-type-information')
    info=info.get_text(' ',strip=True)[:900] if info else ''
    exif=[n.get_text(' ',strip=True) for n in h.select('#mw_metadata tr') if n.find('th') and re.search('camera model|focal|lens|date and time of data generation',n.find('th').get_text().lower())]
    a=h.select_one('.fullImageLink img')
    src=a['src'].split('?')[0]
    raw=h.select_one('.fullImageLink a')['href'].split('?')[0]
    print(i,lic[0],info[:150],exif,flush=True)
    meta.write_text(json.dumps(dict(title=title,url=url,lic=lic,info=info,exif=exif,src=src,raw=raw),indent=2,ensure_ascii=False))
    for img_url in dict.fromkeys([src,src.replace('thumb.wikimedia.org','upload.wikimedia.org'),raw]):
        try:
            r=session.get(img_url,timeout=15)
            if r.status_code==429:
                print('Image request was rate limited. Stop here.')
                raise SystemExit(1)
            r.raise_for_status()
            im=ImageOps.exif_transpose(Image.open(io.BytesIO(r.content))).convert('RGB')
            im.thumbnail((720,540),Image.Resampling.LANCZOS)
            im.save(f,quality=90)
            break
        except Exception as e: print(i,str(e)[:130],flush=True)
if __name__=='__main__':
    which=list(map(int,sys.argv[1:]))
    for i in which:
        try: get(i)
        except Exception as e: print(i,str(e)[:130],flush=True)
        time.sleep(0.4)
    if len(which)>1:
        grid=Image.new('RGB',(640,120*((len(which)+3)//4)))
        for j,i in enumerate(which):
            file=data/f'c{i}.jpg'
            if file.exists():
                im=Image.open(file)
                im.thumbnail((158,118))
                grid.paste(im,(160*(j%4),120*(j//4)))
        grid.save(data/'compare.jpg')
