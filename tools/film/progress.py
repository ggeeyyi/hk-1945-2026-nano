from pathlib import Path
import json, time
from collections import defaultdict
import argparse
def report(path,begin,end):
    frames=sorted(x for x in path.glob('[0-9][0-9][0-9][0-9].json') if begin<=int(x.stem)<=end)
    if not frames:return
    no=sorted(int(x.stem) for x in frames)
    missing=[(x+1,y-1) for x,y in zip([begin-1]+no,no+[end+1]) if y-x>1]
    remain=end-begin+1-len(no)
    print(str(path),len(frames),'missing',remain,missing[:10])
    most=sorted(frames,key=lambda x:x.stat().st_mtime)[-200:]
    clock=time.time()
    times=defaultdict(list);fresh={}
    for p in most:
        j=json.loads(p.read_text())
        if j['end']>clock-180:
            times[j['shot']].append(j['render_s'])
            fresh[j['device']]=max(fresh.get(j['device'],0),j['end'])
    for shot,t in times.items():
        print(shot,len(t),'in last 180s or last 200, mean',round(sum(t)/len(t),2))
if __name__=='__main__':
    report(Path('stage2/preview'),1,8160)
    for group,a,b in [('saikung',90,209),('peak',3370,3489),('tst',7660,7779)]:
        report(Path('stage2/clips')/group,a,b)
