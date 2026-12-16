"""Only internal photographic checks, with attribution, never used as textures."""
from pathlib import Path
from urllib.parse import quote
from bs4 import BeautifulSoup
import requests, time, csv, io
from PIL import Image
ROOT=Path("data/tst")
ROOT.mkdir(exist_ok=True,parents=True)
FILES=[
  ("clock","Clocktower_and_the_Kowloon_waterfront_by_night.JPG"),
  ("skyline","Night_view_of_Hong_Kong_from_Tsim_Sha_Tsui.jpg"),
  ("ferry","2019-08-07_A_Star_Ferry_on_Victoria_Harbour_at_night_(1).jpg"),
  ("elev","Clock_Tower.JPG"),
  ("pier","StarFerry-TST.png"),
]
session=requests.Session()
session.headers["User-Agent"]="HK1945BlenderStage1/0.1 (Tsim Sha Tsui photographic research; https://openai.com/) requests"
for key,name in FILES:
    url="https://commons.wikimedia.org/wiki/File:"+quote(name)
    out=ROOT/(key+".jpg")
    metadata=ROOT/(key+".txt")
    if out.exists(): continue
    try:
        r=session.get(url,timeout=20)
        r.raise_for_status()
        page=BeautifulSoup(r.text,"html.parser")
        src=page.select_one("#file img")["src"]
        table=page.select_one("table.fileinfotpl-type-information")
        exif=page.select_one("#mw_metadata")
        licenses=page.select(".licensetpl")
        txt=url+"\n"+src+"\n"+"\n".join(z.get_text(" ",strip=True) for z in [table,*licenses,exif] if z)
        metadata.write_text(txt,encoding="utf8")
        print(key,txt[txt.index("Author"):txt.index("Author")+190] if "Author" in txt else txt[:90],flush=True)
        if not "creativecommons.org/" in txt and "public domain" not in txt.lower():
            print('check license');continue
        time.sleep(2.5)
        data=session.get(src,timeout=30)
        data.raise_for_status()
        im=Image.open(io.BytesIO(data.content)).convert('RGB')
        im.thumbnail((720,800),Image.Resampling.LANCZOS)
        im.save(out,quality=91)
    except Exception as exc: print(repr(exc),flush=True)
    time.sleep(3.5)
