"""Check every expected subtitle layer, including the independent year schedule."""
from pathlib import Path
import json,sys
from PIL import Image
from title import cards,ROOT,OUT
from check import year,shot,titles
sys.path.insert(0,str(ROOT/'tools/film'))
import timing

def test():
    cards_set=set(cards())
    expected=set()
    for f in range(1,8161):
        name,_,place=timing.shot(f)
        entry=name,int(timing.frame_year(f)),place
        assert entry==(shot(f)[0].split('-')[0],year(f),shot(f)[1]),(f,entry)
        expected.add(entry)
    assert cards_set==expected
    print('8160 labels and integer years agree with independent schedule,',len(expected),'distinct masks')
    results={}
    for w in (1280,960,3840):
        measured=[]
        for name,yr,label in sorted(expected):
            path=OUT/str(w)/f'{name}-{yr}.png'
            with Image.open(path) as im:
                assert im.mode=='RGBA' and im.size==(w,w*9//16)
                im.verify()
            with Image.open(path) as im:
                alpha=im.getchannel('A')
                assert alpha.getextrema()[0]==0 and alpha.getextrema()[1]>=208
                box=alpha.getbbox()
                assert 40<=box[0]*1280/w<=54 and box[2]*1280/w<216
                assert 620<=box[1]*1280/w and box[3]*1280/w<705
                r=dict(year=yr,label=label)
                titles(im,r,18)
                assert r['year']==r['read_year'] and r['text_corr']>.52,(path,r)
                if label:assert r['label_corr']>.39,(path,r)
                measured.append(r)
        results[w]=dict(covers=len(measured),min_year_score=min(d['text_corr'] for d in measured),min_label_score=min(d.get('label_corr',1.) for d in measured))
        print(w,results[w],flush=True)
    print('PASS expected coverage, RGBA, dimensions, CRC, glyph bounds and template correlation on masks')

if __name__=='__main__':test()
