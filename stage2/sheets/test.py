"""Test with existing JPGs and in-memory output only. No exported photos."""
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import csv,sys
from PIL import Image
import sheets
root=sheets.ROOT
sys.path.insert(1,str(root/'tools/stage1'))
from selection import select

assert all(sheets.match(i,Path('_')).number in range(1,10) for i in range(1,8161))
assert [sheets.match(f,Path('_')).ref.name for f in [7261,7486,7487,7711,7935,7936,8160]]==[
    'clock.jpg','clock.jpg','ferry.jpg','ferry.jpg','ferry.jpg','skyline.jpg','skyline.jpg']
assert sheets.match(2881,Path('_')).actual=='1985'
assert sheets.match(721,Path('_')).actual=='约1945'
assert sheets.match(5040,Path('_')).actual=='2026'
with TemporaryDirectory(dir=root/'stage2/sheets') as td:
    folder=Path(td)
    for src in select():
        p=root/src.with_suffix('.jpg')
        assert p.is_file(),p
        (folder/(p.stem[-4:]+'.jpg')).symlink_to(p)
    pairs=sheets.collect(folder)
    assert len(pairs)==33
    done={}
    def sink(name,img):
        assert name not in done
        b=io.BytesIO()
        img.save(b,format='JPEG',quality=89,subsampling=0)
        done[name]=img.size,len(b.getvalue())
        assert img.width==1280 and len(b.getvalue())>1000
        assert img.height==(390 if name[0:4].isdigit() else 1170)
    rows=sheets.emit(pairs,sink)
    assert len(rows)==33 and len(done)==42
    assert len({r[8] for r in rows if r[2]=='peak'})==9
    assert len({r[8] for r in rows if r[2]=='tst'})==3
    print('PASS 8160 frame matches, 33 individual JPEGs, 9 shot sheets')
    print('Montages:',[name for name in done if '-' in name])
    assert len(sheets.emit(pairs[:2],lambda name,img:None))==2
    print('PASS sparse inputs, no photos written')
