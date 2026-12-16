"""Compact internal thumbnails of already rendered files, without re-rendering."""
import sys,json
from PIL import Image
from pathlib import Path
r=int(sys.argv[1])
sheet=Image.new('RGB',(768,1296))
for i,f in enumerate((7261,7711,8160)):
    path=Path(f'stage1/r{r:02d}/tst_r{r:02d}_f{f:04d}')
    record=json.loads(path.with_suffix('.json').read_text())
    assert record['engine']=='CYCLES' and record['oidn_gpu'] and len(record['gpu'])==1
    im=Image.open(path.with_suffix('.jpg'))
    assert im.size==(1280,720)
    print(f,record['stats']['tst'],record['lens'],record['eye'])
    im.thumbnail((768,432));sheet.paste(im,(0,i*432))
sheet.save(f'data/tst/inspection-r{r:02d}.jpg',quality=92)
