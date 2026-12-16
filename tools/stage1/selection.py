from timing import *
from pathlib import Path
from collections import OrderedDict
import json
rounds={'peak':5,'lion':4,'tst':4,'saikung':2,'taio':2,'tsing':3,'ngong':3}
def select():
    for k,a,b,label in SHOTS:
        for f in ([peakframe(y) for y in YEARS] if k=='peak' else [a*60+1,(a+b)*30+1,b*60]):
            r=rounds[k]
            yield Path(f'stage1/r{r:02}/{k}_r{r:02}_f{f:04}.json')
