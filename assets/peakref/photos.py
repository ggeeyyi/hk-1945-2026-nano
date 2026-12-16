"""Fetch and cache Commons metadata for internal, project-local photograph comparisons."""
from pathlib import Path
import requests, re, sys, csv, json, time, hashlib, io
from bs4 import BeautifulSoup
from PIL import Image, ImageDraw
DATA=Path('data/peakref')
ASSETS=Path('assets/peakref')
DATA.mkdir(parents=True,exist_ok=True)
CLIENT=requests.Session()
CLIENT.headers['User-Agent']='LugardCalibration/1.0 (offline historical visual research on Hong Kong; python-requests)'

def api(**params):
    params.update(action='query', format='json',formatversion=2)
    target=DATA/('query_'+hashlib.sha256(json.dumps(params,sort_keys=True).encode()).hexdigest()[:14]+'.json')
    if not target.exists():
        res=CLIENT.get('https://commons.wikimedia.org/w/api.php',params=params,timeout=20)
        res.raise_for_status()
        body=res.json()
        if 'error' in body:
            raise ValueError(body['error'])
        target.write_bytes(res.content)
        time.sleep(1.2)
    return json.loads(target.read_bytes())['query']

def search(key):
    matches=api(list='search',srnamespace=6,srsearch=key,srlimit=80,srprop='')['search']
    print(key,len(matches))
    print('\n'.join(f'  {m["title"][5:]}' for m in matches))

def details(names):
    pages=api(prop='imageinfo',titles='|'.join('File:'+x for x in names),iiprop='url|extmetadata|size',iiurlwidth=960)['pages']
    for p in pages:
        if not p.get('imageinfo'):
            print(p['title'],'missing')
            continue
        im=p['imageinfo'][0]
        def field(k):
            return ' '.join(BeautifulSoup(im['extmetadata'].get(k,{}).get('value',''),'html.parser').stripped_strings)
        print(p['title'][5:],field('DateTimeOriginal'),field('LicenseShortName'),field('Artist')[:65],field('ImageDescription')[:160])
        print(' ',field('GPSLongitude'),field('GPSLatitude'),im['thumburl'])
    return pages

def field(im,k):
    value=im['extmetadata'].get(k,{}).get('value','')
    return ' '.join(BeautifulSoup(value,'html.parser').stripped_strings) if '<' in value else value

def cache():
    results={}
    for p in DATA.glob('query_*.json'):
        for page in json.loads(p.read_bytes())['query'].get('pages',[]):
            if page.get('imageinfo') and page['imageinfo'][0].get('thumburl','').startswith('https://thumb.wikimedia.org/'):
                results[page['title'][5:]]=page['imageinfo'][0]
    return results

def thumb(name,im):
    target=DATA/(hashlib.sha256(name.encode()).hexdigest()[:12]+'.jpg')
    lic=field(im,'LicenseShortName')
    if not re.fullmatch(r'CC BY(-SA)? [234]\.0|Public domain|CC0', lic): raise ValueError(lic)
    if not target.exists():
        url=im['thumburl']
        if not url.startswith('https://thumb.wikimedia.org/'): raise ValueError(url)
        res=CLIENT.get(url,timeout=25)
        if res.status_code==429:
            print('429',res.headers.get('Retry-After'))
        res.raise_for_status()
        assert len(res.content)<2_000_000
        pic=Image.open(io.BytesIO(res.content)).convert('RGB')
        pic.thumbnail((720,720),Image.Resampling.LANCZOS)
        pic.save(target,quality=92)
        time.sleep(1.5)
    return target

def sheet(pics, filename):
    columns=3
    width,height=340,210
    canvas=Image.new('RGB',(width*columns,height*((len(pics)+columns-1)//columns)),(24,24,24))
    draw=ImageDraw.Draw(canvas)
    for i,(label,target) in enumerate(pics):
        pic=Image.open(target)
        pic.thumbnail((width-3,height-19),Image.Resampling.LANCZOS)
        x=i%columns*width
        y=i//columns*height
        canvas.paste(pic,(x+(width-pic.width)//2,y+(height-18-pic.height)//2))
        draw.text((x+4,y+height-17),label,fill='white')
    canvas.save(DATA/filename,quality=86)

def gwulo_page_thumb(number):
    """Cache only the standard display preview. No originals, zoom tiles or distribution."""
    url='https://gwulo.com/media/'+number
    page=DATA/('gwulo_'+number+'.json')
    target=DATA/('gwulo_'+number+'.jpg')
    if not page.exists():
        res=CLIENT.get(url,timeout=20)
        res.raise_for_status()
        dom=BeautifulSoup(res.content,'html.parser')
        img=dom.select_one('img[src*="/styles/extra_large_640x640_/"]')
        if img is None: raise ValueError(f'No normal preview on {url}')
        src=img['src']
        if not src.startswith('/sites/default/files/styles/extra_large_640x640_/'): raise ValueError(src)
        page.write_text(json.dumps(dict(page=url,name=dom.title.get_text(strip=True),
            preview='https://gwulo.com'+src,usage='https://gwulo.com/node/9959'),indent=2))
        time.sleep(1.5)
    if not target.exists():
        res=CLIENT.get(json.loads(page.read_text())['preview'],timeout=20)
        res.raise_for_status()
        pic=Image.open(io.BytesIO(res.content))
        assert max(pic.size)<=640 and pic.format=='JPEG'
        pic.verify()
        target.write_bytes(res.content)
        time.sleep(1.5)
    return target

def write_refs():
    # Year column is the requested comparison frame. The notes give the actual date.
    choices=[
        (1945,'The British Reoccupation of Hong Kong SE6470.jpg','约1945，IWM SE 6470，说明记为太平山，归入复港组，具体日期未定。近岸低楼、尖沙咀轮廓和港面为主，山顶前景不同。'),
        (1955,'14494','1954，早一年，Alison. 藏图。卢吉道偏东，旧汇丰、旧中银与东侧海岸可对照。仅供内部查阅网站预览。'),
        (1965,'19408','约1965，David 按太子大厦将竣工、星光行未开工程度估年。山顶偏向中环和金钟，核对文华、港池及尖沙咀。仅供内部查阅网站预览。'),
        (1975,'View from the Peak 1978 2.jpg','1978-11-12，晚三年，太平山面向中环、湾仔和九龙。可对照康乐大厦、湾仔填海与尖沙咀，铁路总站已拆，不能据此判定1975年有无总站。'),
        (1985,'HK 1985.jpg','1985-08-04，太平山北向，视野偏西，主体是兴建中的信德中心、西九龙填海前的油麻地和避风塘。中环东部在画外。'),
        (1995,'1996 -264-32 Hong Kong Victoria Peak (5069137770).jpg','约1996，晚一年，据 Dan Lundberg 原始标题和图中旧天际线。2010 是 HP Scanjet G4010 扫描日期，非摄影日期。山顶东望，西九龙部分裁去。'),
        (2005,'Viewfromvictoriapeak-feb7-2005.jpg','2005-02-07，山顶偏东，左边只露国金二期上部，长江中心和中银大厦在中央，远景有雾。'),
        (2015,'Overlook Hong Kong Island north coast, Victoria Harbour and Kowloon from middle section of Lugard Road at daytime.jpg','2015-08-19，卢吉道中段日景，8 个屋顶作镜头拟合。以观景点平面坐标为条件，估计方位58.21°、水平36毫米等效26.08毫米。'),
        (2026,'HK Tai Ping Shan 太平山 山頂 Peak Victoria 盧吉道 Lugard Road view October 2026 N13P 509.jpg','2026-10-04，卢吉道观景点照片 GPS 为114.146811°E、22.278164°N。偏向西九龙，构图比拟用机位略偏左。原图有日期及手机字样，只供对照。')
    ]
    index=cache()
    for width in (960,500):
        names=[key for year,key,_ in choices if not key.isdigit() and key not in index
               and (500 if year==1975 else 960)==width]
        if names:
            api(prop='imageinfo',titles='|'.join('File:'+key for key in names),
                iiprop='url|extmetadata|size',iiurlwidth=width)
            index=cache()
    rows=[]
    rights=[]
    pictures=[]
    for year,key,note in choices:
        if key.isdigit():
            path=gwulo_page_thumb(key)
            page=json.loads((DATA/f'gwulo_{key}.json').read_text())
            name=page['name'].split(' | ')[0]
            url=page['page']
            owner={'14494':'Alison. (contributor)','19408':'David (contributor)'}[key]
            licence='Public web preview only. All rights retained. No distribution.'
            rules=page['usage']
            src=page['preview']
        else:
            im=index[key]
            name=key
            path=thumb(name,im)
            url=im['descriptionurl']
            owner=field(im,'Artist')
            licence=field(im,'LicenseShortName')
            rules=field(im,'LicenseUrl') or url
            src=im['thumburl'].split('?')[0]
        with Image.open(path) as picture:
            assert picture.format=='JPEG' and picture.width<=720
            picture.load()
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        rows.append([year,name,url,path,note])
        rights.append([year,owner,licence,rules,url,src,digest])
        pictures.append((f'{year} | {name[:43]}',path))
    assert len(set(row[-1] for row in rights))==9
    if (ASSETS/'rights.csv').exists():
        with (ASSETS/'rights.csv').open(encoding='utf-8') as f:
            stored={row['year']:row['sha256'] for row in csv.DictReader(f)}
        for year,*_,digest in rights:
            if stored.get(str(year))!=digest:
                raise ValueError(f'Preview for {year} differs from the reviewed copy. Inspect its source before updating the record.')
    for file,header,data in [
        ('refs','year,title,url,path,notes',rows),
        ('rights','year,credit,license,terms,source,preview,sha256',rights),
        ('rows','id,name,start,end,height,grade,source,lon,lat,notes',[])]:
        with (ASSETS/(file+'.csv')).open('w',encoding='utf-8',newline='') as f:
            writer=csv.writer(f,lineterminator='\n')
            writer.writerow(header.split(','))
            writer.writerows(data)
    sheet(pictures,'contact.jpg')
    print(f'{len(rows)} distinct photo previews verified')

if __name__=='__main__':
    if len(sys.argv)==1 or sys.argv[1]=='build':
        write_refs()
        sys.exit()
    if sys.argv[1]=='gwulo':
        pics=[]
        for n in sys.argv[2:]:
            try:
                pic=gwulo_page_thumb(n)
                pics.append((n,pic))
            except ValueError as e: print(e)
        if pics: sheet(pics,'private.jpg')
    if sys.argv[1]=='cats':
        for cat in sys.argv[2:]:
            members=api(list='categorymembers',cmtitle='Category:'+cat,cmlimit=500)['categorymembers']
            print(cat,len(members))
            for row in members:
                print(row['title'])
    if sys.argv[1]=='search':
        for term in sys.argv[2:]: search(term)
    if sys.argv[1]=='details': details(sys.argv[2:])
    if sys.argv[1]=='preview':
        index=cache()
        pics=[]
        for key in sys.argv[2:]:
            found=[x for x in index if x.startswith(key)]
            if len(found)!=1: print(key,'missing or ambiguous',found); continue
            name=found[0]
            try:
                pic=thumb(name,index[name])
                pics.append((name[:53],pic))
                print(name,pic,flush=True)
            except requests.exceptions.HTTPError as exc:
                print(exc)
                if exc.response.status_code==429: break
        if pics: sheet(pics,'preview.jpg')
