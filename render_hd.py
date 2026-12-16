import csv, os, shutil, subprocess as sp, sys
from concurrent.futures import ThreadPoolExecutor
from itertools import batched
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from PIL import Image, ImageStat

ROOT=Path(__file__).resolve().parent


def folder(name):
    path=ROOT/name
    path.mkdir(parents=True, exist_ok=True)
    return path


def isolate(uuid):
    # Pin OpenGL to the CUDA device using its driver minor number.
    if os.getenv('HD_SHARED_GL') or not shutil.which('bwrap'): return []
    for p in Path('/proc/driver/nvidia/gpus').glob('*/information'):
        info=p.read_text()
        if uuid not in info or 'Device Minor:' not in info: continue
        node='/dev/nvidia'+info.split('Device Minor:')[1].split()[0]
        if not os.path.exists(node): break
        cmd='bwrap --dev-bind / / --dev /dev'.split()
        for d in ['/dev/nvidiactl','/dev/nvidia-uvm','/dev/nvidia-uvm-tools','/dev/nvidia-caps','/dev/shm',node]:
            if os.path.exists(d): cmd+=['--dev-bind',d,d]
        return cmd+['--']
    return []


def main():
    match sys.argv[1:]:
        case ['film' | 'probe' as name]:
            start,end=1,8160
        case ['range',a,b] if a.isdigit() and b.isdigit() and 1<=int(a)<=int(b)<=8160:
            start,end=int(a),int(b)
            name=f'{start:04}-{end:04}'
        case _: sys.exit('Usage: render_hd.py film | probe | range START END')

    out=folder('work/hd/'+name)
    dest='film/hk-1945-2026-1080p'+('' if name=='film' else '-'+name)+'.mp4'
    tmp=folder('.cache/tmp')
    nv=ROOT/'.cache/nv'
    seed=os.getenv('HD_CUDA_SEED')
    if seed and not os.getenv('CUDA_CACHE_PATH') and not nv.exists():
        shutil.copytree(seed,nv)

    probe=name=='probe'
    wanted=range(start,end+1,61 if probe else 1)
    if probe:
        blocks=list(batched(wanted,6))
    else:
        with (ROOT/'stage3/predict/blocks.csv').open() as f:
            blocks=[r for b in csv.DictReader(f)
                    if (r:=range(max(start,int(b['start'])),min(end,int(b['end']))+1))]
    assert sorted(i for block in blocks for i in block)==list(wanted)

    visible=set(os.getenv('CUDA_VISIBLE_DEVICES','').split(','))-{''}
    query='nvidia-smi --query-gpu=index,uuid --format=csv,noheader'
    rows=sp.check_output(query.split(),text=True).splitlines()
    gpus=[g for g in csv.reader(rows,skipinitialspace=True) if g and (not visible or visible.intersection(g))]
    if not gpus: sys.exit('no GPU on this node')
    threads=str(max(1,min(8,len(os.sched_getaffinity(0))//len(gpus))))
    print('RENDER',name,len(wanted),'frames',len(gpus),'GPUs',threads,'threads each',flush=True)
    lock=Lock()
    failed=False

    def black(i):
        with Image.open(out/f'{i:04}.png') as im:
            return ImageStat.Stat(im.convert('L')).mean[0]<2.5

    def worker(gpu):
        nonlocal failed
        index,uuid=gpu
        env=dict(os.environ, CUDA_VISIBLE_DEVICES=uuid, TMPDIR=tmp, PYTHONDONTWRITEBYTECODE='1',
                 OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1', OMP_NUM_THREADS=threads,
                 CUDA_CACHE_PATH=os.getenv('CUDA_CACHE_PATH') or nv,
                 __GL_SHADER_DISK_CACHE_PATH=folder(f'.cache/gl/{index}-{os.getpid()}'))
        cmd=isolate(uuid)+f'blender -b --factory-startup -t {threads} --python-exit-code 1 -P render_frames.py -- --mode hd --frames'.split()
        frames=None
        with (out/f'gpu-{index}.log').open('a') as log:
            while not failed:
                with lock:
                    if not blocks: return
                    if frames is None and len(blocks[0])>1:
                        frames,blocks[0]=blocks[0][:1],blocks[0][1:]
                    else:
                        frames=blocks.pop(0)
                try:
                    sp.run([*cmd,*map(str,frames),'--out',out],cwd=ROOT,env=env,check=True,
                           stdin=sp.DEVNULL,stdout=log,stderr=sp.STDOUT)
                    dark=list(filter(black,frames))
                except Exception:
                    failed=True
                    raise
                if dark:
                    print('GPU',index,'renders black frames',dark,flush=True)
                    for i in dark:
                        for ext in ('png','jpg','json'):
                            (out/f'{i:04}.{ext}').unlink(missing_ok=True)
                    with lock: blocks.insert(0,dark)
                    return

    with ThreadPoolExecutor(len(gpus)) as pool:
        list(pool.map(worker,gpus))
    if blocks: sys.exit('render failed: every GPU renders black frames')

    with TemporaryDirectory(dir=out) as row:
        if probe:
            for n,i in enumerate(wanted,1):
                (Path(row)/f'{n:04}.png').symlink_to(out/f'{i:04}.png')
            out,end=row,len(wanted)
        args=f'--mode hd --review --start {start} --end {end} --out {dest}'
        sp.run([sys.executable,'-B','assemble.py',out,*args.split()],cwd=ROOT,check=True)
    print('COMPLETE',name,flush=True)


if __name__=='__main__': main()
