"""Internal-only still comparisons. Run at the project root.

    .venv/bin/python -B stage2/sheets/sheets.py stage2/test01

Reads numeric JPG previews, never the full-size PNGs. Render frames and external
reference photos are kept at their own aspect ratios and in separate columns.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import argparse
import csv
from functools import lru_cache
import re
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools/film'))
from timing import SHOTS, YEARS, frame_year, shot

OUT = ROOT/'data/internal-comparisons/stage2'
W,H,FOOT=640,360,30
BG='#121b22'
FILES=re.compile(r'^(\d{1,6})\.jpe?g$',re.I)
# The Peak table uses target years, not capture dates. Actual dates and
# approximations below are transcribed from the notes column of refs.csv.
PEAK_DATES={1945:'约1945',1955:'1954',1965:'约1965',1975:'1978',1985:'1985',
            1995:'约1996',2005:'2005',2015:'2015',2026:'2026'}

@dataclass(frozen=True)
class Pair:
    number:int
    key:str
    label:str
    frame:int
    year:int
    image:Path
    ref:Path
    actual:str
    title:str
    url:str
    notes:str

    @property
    def framefile(self):return f'{self.frame:04}.jpg'
    @property
    def sheetfile(self):return f'{self.number:02}-{self.key}.jpg'

@lru_cache(maxsize=None)
def reference_rows(key):
    csvfile=(ROOT/'assets/peakref/refs.csv' if key=='peak' else ROOT/'shots'/key/'refs.csv')
    with csvfile.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    if not rows:raise ValueError(f'No references in {csvfile}')
    return rows

def match(frame,image):
    key,_,label=shot(frame)
    i,(_,a,b,_)=next((i,s) for i,s in enumerate(SHOTS,1) if 60*s[1]<frame<=60*s[2])
    y=frame_year(frame)
    rr=reference_rows(key)
    if key=='peak':
        target=min(YEARS,key=lambda k:abs(k-y))
        row=next(r for r in rr if int(r['year'])==target)
        actual=PEAK_DATES[target]
    elif key=='tst':
        # Match the same three camera anchors as the stage-one comparison.
        # Other rows are daytime positioning aids.
        anchors=(a*60+1,(a+b)*30+1,b*60)
        j=min(range(3),key=lambda n:abs(frame-anchors[n]))
        row=rr[j]
        actual=row['year']
    elif key in ('lion','saikung'):
        # Prefer the principal reference of this visit. Additional Lion Rock
        # photos are for surface detail only.
        row=min(rr,key=lambda r:abs(int(r['year'])-y))
        actual='2016' if key=='saikung' else ('1947' if y==1945 else '2019')
    else:
        # These have a fixed reference throughout the move. Tai O's extras
        # show individual huts from other directions, not the two-bank view.
        row=rr[0]
        actual=row['year']
    ref=ROOT/row['path']
    if not ref.is_file():raise FileNotFoundError(ref)
    return Pair(i,key,label or '太平山顶',frame,int(y),image,ref,actual,
                row['title'],row['url'],row['notes'])

def collect(folder):
    images={}
    for p in folder.iterdir():
        mt=FILES.fullmatch(p.name)
        if not mt or not p.is_file():continue
        f=int(mt[1])
        if f in images: raise ValueError(f'Duplicate previews for frame {f}')
        images[f]=p
    if not images:raise ValueError(f'No numeric JPEG previews in {folder}')
    return [match(f,p) for f,p in sorted(images.items())]

@lru_cache(maxsize=1)
def font():
    return ImageFont.truetype(str(ROOT/'data/fonts/NotoSansCJKsc-Regular.otf'),15)

def fit(title):
    f=font()
    while f.getlength(title)>W-32:title=title[:-1]
    return title

def thumb(path):
    with Image.open(path) as im:
        im.draft('RGB',(W,H))
        im=ImageOps.exif_transpose(im)
        return ImageOps.contain(im.convert('RGB'),(W,H),Image.Resampling.LANCZOS)

@lru_cache(maxsize=3)
def photo(path):return thumb(path)

def compare(pair):
    img=Image.new('RGB',(W*2,H+FOOT),BG)
    draw=ImageDraw.Draw(img)
    for side,im in enumerate((thumb(pair.image),photo(pair.ref))):
        img.paste(im,(W*side+(W-im.width)//2,(H-im.height)//2))
    draw.text((12,H+3),f'渲染   {pair.number:02}   {pair.label}    {pair.year} 年   ·   帧 {pair.frame:04}',
              font=font(),fill='#dcecf3')
    label=f'实景   {pair.actual} 年   ·   {pair.title}'
    short=fit(label)
    draw.text((W+12,H+3),short+('…' if short!=label else ''),font=font(),fill='#f4e5c9')
    return img

def selected(rows):
    """Use distinct first, temporal midpoint and last samples if available."""
    if len(rows)<=3:return rows
    center=(rows[0].frame+rows[-1].frame)/2
    return [rows[0],min(rows[1:-1],key=lambda p:abs(p.frame-center)),rows[-1]]

def emit(pairs,save):
    """Keep at most one shot montage in memory. Do not combine the two visits."""
    index=[]
    for number in range(1,len(SHOTS)+1):
        block=[p for p in pairs if p.number==number]
        if not block:continue
        # If fewer than three samples are given (e.g. a single 4K still),
        # include just those samples without inventing extra frames.
        rows=selected(block)
        montage=Image.new('RGB',(2*W,(H+FOOT)*len(rows)),BG)
        for p in block:
            one=compare(p)
            slot=rows.index(p) if p in rows else None
            if slot is not None:montage.paste(one,(0,(H+FOOT)*slot))
            save(p.framefile,one)
            index.append((p.frame,p.number,p.key,p.year,p.image.name,p.framefile,
                          p.sheetfile if slot is not None else '',p.actual,str(p.ref.relative_to(ROOT)),p.title,p.url,p.notes))
        save(block[0].sheetfile,montage)
    return index

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',type=Path)
    opts=ap.parse_args()
    folder=opts.folder.resolve()
    if not folder.is_relative_to(ROOT) or not folder.is_dir():
        ap.error('Input must be a directory inside this project')
    if folder.is_relative_to(ROOT/'data/internal-comparisons'):
        ap.error('Use the rendered preview directory as input')
    pairs=collect(folder)
    dest=OUT/folder.name
    dest.mkdir(parents=True,exist_ok=True)
    def save(name,img):
        img.save(dest/name,format='JPEG',quality=89,subsampling=0)
    index=emit(pairs,save)
    with (dest/'index.csv').open('w',encoding='utf8',newline='') as f:
        wr=csv.writer(f,lineterminator='\n')
        wr.writerow('frame,number,shot,year,preview,pair,sheet,photo_date,photo,title,url,notes'.split(','))
        wr.writerows(index)
    print(f'{len(index)} frames, {len(set(p.number for p in pairs))} sheets in {dest.relative_to(ROOT)}')

if __name__=='__main__':main()
