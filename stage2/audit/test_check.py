"""No fabricated or modified input frames. Exercise checker paths on real stage-one images."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from check import audit,year,runs,HERE

def test():
    assert runs([2,3,4,6,9,10])==[[2,4],[6,6],[9,10]]
    assert [year(f) for f in (1,1081,1125,1126,4680,4681,8160)]==[1945,1945,1945,1946,2025,2026,2026]
    assert all(0<=year(f)-year(f-1)<=1 for f in range(2,8161))
    with TemporaryDirectory(dir=HERE) as tmp:
        out=Path(tmp)
        png=Path('stage1/r05/peak_r05_f0901.png')
        end=Path('stage1/r04/tst_r04_f8160.jpg')
        imgs={int(p.stem[-4:]):p for p in Path('stage1/r05').glob('peak*.jpg')}
        imgs.update({int(p.stem[-4:]):p for p in Path('stage1/r02').glob('taio*.jpg')})
        r=audit(imgs,out,721,7260,(1280,720),True,15,0)
        assert (r['decoded'],r['comparisons'],r['errors'],r['review'])==(12,0,0,0)
        data=list(csv.DictReader((out/'frames.csv').open()))
        assert all(row['read_year']==row['year'] for row in data)
        # Deliberately assign the same existing image to multiple indices in memory only.
        r=audit({**{k:png for k in range(901,908)},908:end,911:png},out,901,911,(1280,720),False,15,3)
        assert r['missing_ranges']==[[909,910]]
        assert r['comparisons']==7
        for code in ('missing','repeat','near_freeze','md','pulse'):
            assert r['by_issue'][code]>0,code
        assert r['by_issue']['repeat']==7
        from PIL import Image
        assert all(Image.open(out/e['path']).width<=1280 for e in r['examples'])
        r=audit({720:end,721:png},out,720,721,(1280,720),False,0,0)
        assert r['comparisons']==0 and len(r['cuts'])==1 and not r['errors']
        r=audit({901:png},out,901,901,(960,540),False,0,0)
        assert r['by_issue']['unreadable']==1 and r['errors']
        r=audit({902:png},out,901,904,(1280,720),True,15,0)
        assert not r['errors'] and r['pending']==2 and r['missing_count']==3
        r=audit({901:Path('stage1/r05/peak_r05_f4861.jpg')},out,901,901,(1280,720),False,15,0)
        assert r['review']>=1
    print('PASS 12 original stills, OCR, duplicate indices, near freeze, gaps, cuts, jumps, wrong-size, label mismatch, thumbnails')
if __name__=='__main__':test()
