"""Build project-local photo references. Run on the compute node only."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
from io import BytesIO
import csv,json,time,requests,sys,hashlib
from bs4 import BeautifulSoup
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
DATA=ROOT/'data'/'lion'
DATA.mkdir(exist_ok=True,parents=True)
client=requests.Session()
client.headers['User-Agent']='LionRockResearch/1.0 (Hong Kong visual history and terrain project; python-requests)'
def cached(name,url,params=None):
    dst = DATA / name
    if not dst.exists():
        r=client.get(url,params=params,timeout=20)
        r.raise_for_status()
        dst.write_bytes(r.content)
        time.sleep(1.5)
    return dst.read_bytes()
def imageinfo(names):
    present={}
    for fp in DATA.glob('commons_*.json'):
        for p in json.loads(fp.read_bytes())['query']['pages']:
            if p.get('imageinfo'):present[p['title'][5:]]=p
    if all(n in present for n in names): return [present[n] for n in names]
    args=dict(action='query',format='json',formatversion=2,prop='imageinfo',titles='|'.join('File:'+s for s in names),iiprop='url|extmetadata|size|metadata',iiurlwidth=960)
    key=hashlib.sha256(str(args).encode()).hexdigest()[:10]
    return json.loads(cached('commons_'+key+'.json','https://commons.wikimedia.org/w/api.php',args))['query']['pages']
def field(m,k):
    return ' '.join(BeautifulSoup(m['extmetadata'].get(k,{}).get('value',''),'html.parser').stripped_strings)
def commons(names):
    out=[]
    for p in imageinfo(names):
        if not p.get('imageinfo'): print(p['title'],"not found"); continue
        info=p['imageinfo'][0]
        name=p['title'][5:]
        target=DATA / (name.replace(' ','_')+'.jpg')
        license=field(info,'LicenseShortName')
        print(name,license,field(info,'Artist')[:100],field(info,'DateTimeOriginal'),info['thumburl'],flush=True)
        if license not in ('CC BY-SA 4.0','CC BY-SA 3.0','CC BY 4.0','CC0','Public domain'): continue
        if not target.exists():
            if "thumb.wikimedia.org" not in info["thumburl"]: continue
            r=client.get(info['thumburl'],timeout=18)
            if not r.ok:
                print(r.status_code,r.text[:160],flush=True)
                if r.status_code==429: break
                continue
            im=Image.open(BytesIO(r.content)).convert('RGB')
            im.thumbnail((720,720),Image.Resampling.LANCZOS)
            im.save(target,quality=93)
            time.sleep(1.5)
        out.append((name,target))
    return out
def sheet(items):
    canvas=Image.new('RGB',(900,195*((len(items)+2)//3)))
    df=ImageDraw.Draw(canvas)
    for i,(name,path) in enumerate(items):
        pic=Image.open(path)
        pic.thumbnail((298,173),Image.Resampling.LANCZOS)
        x,y=(i%3)*300,(i//3)*195
        canvas.paste(pic,(x,y))
        df.text((x,y+173),name[:46])
    canvas.save(DATA/'photo_choices.jpg',quality=87)
if __name__=='__main__':
    if len(sys.argv)>1:
        names=sys.argv[1:]
    else:
        # Only the low-resolution, public preview is used for private historical comparison.
        cached('gwulo_28218_1947.jpg','https://gwulo.com/sites/default/files/styles/extra_large_640x640_/public/flickr-thumbnails/29281103126_73dd09c4be_o.jpg?itok=zFcfGxPb')
        names=['Kowloon Peninsula from Lion Rock Summit.jpg','Site of Kai Tak Airport from Lion Rock.JPG',
               'Lion Rock from west.JPG','Lion Rock Cliff.jpg']
    items=commons(names)
    if items: sheet(items)
    if len(sys.argv)==1:
        with open(HERE/'refs.csv',encoding='utf-8') as src:
            for row in csv.DictReader(src):
                with Image.open(ROOT/row['path']) as photo: photo.verify()
