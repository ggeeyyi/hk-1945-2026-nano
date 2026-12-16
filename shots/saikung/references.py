"""Collect licensed Wikimedia Commons photos for private comparison; originals stay out of model."""
from pathlib import Path
import io,sys,requests
from bs4 import BeautifulSoup
from PIL import Image,ImageOps,ImageDraw
D=Path('data/saikung')
D.mkdir(exist_ok=True,parents=True)
def obtain(key):
    file=D/(key+'.html')
    h=BeautifulSoup(file.read_bytes(),'html.parser')
    link=h.select_one('.fullImageLink a')['href']
    print(key,link,flush=True)
    for l in h.select('.licensetpl'):
        print(' '.join(l.stripped_strings)[-180:],flush=True)
    dst=D/(key+'.jpg')
    if not dst.exists():
        r=requests.get(link.split('?')[0],timeout=16,headers={'User-Agent':'HK-1945-2026/1.0 (research, internal comparison)'})
        print(r.status_code,len(r.content),flush=True)
        if r.status_code==429: return
        if r.status_code!=200:return
        im=ImageOps.exif_transpose(Image.open(io.BytesIO(r.content)))
        im.thumbnail((720,600),Image.Resampling.LANCZOS)
        im.convert('RGB').save(dst,quality=90)
    return dst
if __name__=='__main__':
    args=sys.argv[1:]
    sheet=Image.new('RGB',(2*320,242*((len(args)+1)//2)))
    for i,key in enumerate(args):
        f=obtain(key)
        if not f: continue
        im=Image.open(f)
        im.thumbnail((320,225))
        sheet.paste(im,(320*(i%2),242*(i//2)))
        ImageDraw.Draw(sheet).text((320*(i%2),242*(i//2)+225),key,fill='white')
    sheet.save(D/'sheet.jpg',quality=89)
