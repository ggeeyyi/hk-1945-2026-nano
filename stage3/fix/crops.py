"""Native pixel copies, no resize. Review only."""
from PIL import Image
import sys
from pathlib import Path
root=Path('stage3/fix')
src=Path(sys.argv[1])
out=root/sys.argv[2]
out.mkdir(exist_ok=True,parents=True)
boxes=dict(left=(0,1490,1160,2110),mid=(1130,1420,2280,2040),right=(2275,1540,3500,2160),deep=(2600,1375,3790,1895),roof=(920,1335,2170,1940))
for arg in sys.argv[3:]:
    fr,*keys=arg.split('/')
    with Image.open(src/(fr+'.png')) as im:
        assert im.size==(3840,2160)
        for key in keys:
            box=boxes[key] if key in boxes else tuple(map(int,key.split(',')))
            assert box[2]-box[0]<=1280
            im.crop(box).save(out/(fr+'-'+key+'.jpg'),quality=97,subsampling=0)
