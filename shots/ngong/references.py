"""Save the single verified Commons thumbnail needed for internal shot review."""
from pathlib import Path
from io import BytesIO
from PIL import Image
import requests

URL = 'https://upload.wikimedia.org/wikipedia/commons/thumb/0/07/Ngong_Ping_360_and_Tian_Tan_Buddha.jpg/960px-Ngong_Ping_360_and_Tian_Tan_Buddha.jpg'
out = Path('data/ngong/view.jpg')
out.parent.mkdir(parents=True,exist_ok=True)
if not out.exists():
    r = requests.get(URL,timeout=20,headers={'User-Agent':'NgongPingReference/1.0 (internal cinematography research)'})
    r.raise_for_status()
    im = Image.open(BytesIO(r.content))
    im.thumbnail((720,800))
    im.convert('RGB').save(out,quality=91)

# Independent sculpt references from Commons. These are not additional camera stations.
import hashlib
import time
from urllib.parse import quote
for out_name, file in [('portrait','Big_Buddha_Lantau.JPG'), ('profile','Big_Buddha,_Ngong_Ping,_Lantau_Island,_Hong_Kong.jpg')]:
    out = Path('data/ngong')/(out_name+'.jpg')
    if out.exists(): continue
    hash = hashlib.md5(file.encode()).hexdigest()
    name = quote(file, safe='')
    url='https://thumb.wikimedia.org/wikipedia/commons/thumb/'+hash[0]+'/'+hash[:2]+'/'+name+'/500px-'+name
    time.sleep(1.5)
    r = requests.get(url,timeout=20,headers={'User-Agent':'NgongPingReference/1.0 (internal cinematography research)'})
    r.raise_for_status()
    with Image.open(BytesIO(r.content)) as im: im.verify()
    out.write_bytes(r.content)
