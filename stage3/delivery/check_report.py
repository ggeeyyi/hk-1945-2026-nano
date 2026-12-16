"""Archive assemble.py --check-only results before the next check overwrites them.
Run only after the matching gpu job exits. Does not read, move or render frames.
"""
from pathlib import Path
import argparse,csv,json,hashlib,itertools,shutil
from collections import Counter
root=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("job")
parser.add_argument("exit",type=int)
args=parser.parse_args()
assert args.job.replace('-','').isalnum()
dest=Path(__file__).resolve().parent/args.job
source=root/'film/hk-1945-2026.inputs.json'
data=json.loads(source.read_bytes())
assert data['first']==1 and data['last']==8160 and data['size']==[3840,2160]
fail={int(n):v for n,v in data['errors'].items()}
assert len(fail)+data['unique_frames']==8160
assert bool(fail)==bool(args.exit)
def classify(s):
    if s.startswith('black or white image, mean '):
        mean=float(s.split()[-1])
        return '亮度均值过低' if mean<2.5 else '亮度均值过高'
    if 'No such file or directory' in s:
        return '读取时缺少 '+s.split('.')[-1].strip("'").upper()+' 文件'
    if s.startswith('exact pixel duplicate'):return '像素完全相同'
    return s
def runs(numbers):
    for _,group in itertools.groupby(enumerate(sorted(numbers)),lambda t:t[1]-t[0]):
        span=[v for _,v in group]
        yield f'{span[0]:04}' if len(span)==1 else f'{span[0]:04}–{span[-1]:04}'
categories=Counter(classify(s) for s in fail.values())
dest.mkdir(exist_ok=False)
for path in [source,root/'logs'/(args.job+'.log')]:
    shutil.copyfile(path,dest/path.name)
    assert path.read_bytes()==(dest/path.name).read_bytes()
with (dest/'errors.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['frame','reason','message'])
    for n,msg in sorted(fail.items()):w.writerow([f'{n:04}',classify(msg),msg])
(dest/'frames.txt').write_text(''.join(f'{n:04}\n' for n in sorted(fail)))
summary=dict(job=args.job,exit_code=args.exit,sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
             frames=8160,unique_valid=data['unique_frames'],seconds=data['elapsed'],errors=len(fail),
             types=categories,ranges=list(runs(fail)),by_type={key:list(runs(n for n,msg in fail.items() if classify(msg)==key)) for key in categories})
(dest/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(args.job,'exit',args.exit, 'valid',data['unique_frames'],'errors',len(fail),'seconds',round(data['elapsed'],2))
for key,count in categories.items():
    print(key,count,'、'.join(summary['by_type'][key]))
print('mean = 0.00',sum(x=='black or white image, mean 0.00' for x in fail.values()))
if args.job=='film-check':
    # This first pass overlapped Fable's removal of the black frames' sidecars.
    # Compare file names only. The PNGs and the isolated records are untouched.
    directory=root/'quarantine/20261214-black'
    isolated={int(p.stem) for p in directory.glob('[0-9][0-9][0-9][0-9].json')}
    result=dict(quarantined=len(isolated),flagged=len(fail),matching=len(isolated & fail.keys()),
                only_quarantine=sorted(isolated-fail.keys()),only_check=sorted(fail.keys()-isolated))
    (dest/'quarantine-match.json').write_text(json.dumps(result,indent=2)+'\n')
    print('against quarantined records',result)
    print('all errors','、'.join(summary['ranges']))
