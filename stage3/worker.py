"""Translate the measured block plan to commands. Print only, no submission or rendering."""
import argparse, csv, shlex
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('worker',type=int,choices=range(32),metavar='0..31')
p.add_argument('--csv',type=Path,default=Path('stage3/predict/blocks.csv'))
a=p.parse_args()
with a.csv.open() as f:blocks=list(csv.DictReader(f))
assert sorted(i for b in blocks for i in range(int(b['start']),int(b['end'])+1))==list(range(1,8161))
assert {int(b['worker']) for b in blocks}==set(range(32))
selected=sorted([b for b in blocks if int(b['worker'])==a.worker],key=lambda x:int(x['order']))
for block in selected:
    print(shlex.join(['blender','-b','film.blend','-t','8','--python-exit-code','1','-P','render_frames.py','--',
                      '--start',str(int(block['start'])),'--end',str(int(block['end'])),'--out','frames']))
