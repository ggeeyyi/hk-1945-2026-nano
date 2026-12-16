"""Review already rendered Cycles frames. Builds a compact private comparison, never a new scene."""
from pathlib import Path
import json,sys
from math import dist
import model
from types import SimpleNamespace
from PIL import Image
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]

def inspect(r):
    key=f'r{r:02}'
    dst=ROOT/'data/lion'
    dst.mkdir(exist_ok=True,parents=True)
    frames=(361,541,720,5041,5251,5460)
    board=Image.new('RGB',(1152,972))
    records=[]
    for i,f in enumerate(frames):
        src=ROOT/f'stage1/{key}/lion_{key}_f{f:04}'
        row=json.loads(src.with_suffix('.json').read_text())
        assert row['engine']=='CYCLES'and row['gpu'] and row['oidn_gpu'] and row['transform']=='AgX'
        assert row['frame']==f and row['year']==(1945 if i<3 else 2026)
        assert row['stats']['C_max_start']<=row['year']<row['stats']['C_min_end']
        expected=model.camera(SimpleNamespace(u=row['u'],round=r))
        assert dist(row['eye'],expected[0])<1.e-5 and dist(row['target'],expected[1])<1.e-5
        assert row['lens']==expected[2]
        if r>=2:assert row['stats']['lion_tor']>0
        records.append(row)
        with Image.open(src.with_suffix('.jpg')) as im:
            assert im.size==(1280,720)
            board.paste(im.resize((576,324),Image.Resampling.LANCZOS),(576*(i//3),324*(i%3)))
    by_pair=[dict(frames=[a['frame'],b['frame']],u=[a['u'],b['u']],position_delta_m=dist(a['eye'],b['eye']),
                  render_seconds=[a['render_s'],b['render_s']]) for a,b in zip(records,records[3:])]
    assert max(p['position_delta_m'] for p in by_pair)<.03
    board.save(dst/f'review_{key}.jpg',quality=89)
    (HERE/f'measurements_{key}.json').write_text(json.dumps(by_pair,indent=2)+'\n')
    print(by_pair)
if __name__=='__main__':inspect(int(sys.argv[1]))
