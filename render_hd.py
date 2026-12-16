"""Render the film at 1920 x 1080 on the GPUs of one node, then assemble it.

    python -B render_hd.py film         frames 1 to 8160         -> film/hk-1945-2026-1080p.mp4
    python -B render_hd.py range A B    frames A to B            -> film/hk-1945-2026-1080p-AAAA-BBBB.mp4
    python -B render_hd.py probe        every 61st frame (134)   -> film/hk-1945-2026-1080p-probe.mp4

Run it from the repository's top with `blender` (4.5 LTS) and the external Python on PATH. The picture is the
film's own at half the width: mode `hd` of the renderer, 192 samples, the same scenes and compositor as the
delivered 3840 x 2160 version. The encoder is the film's with the quantizer at zero, so a decoded sample is
the rendered one (after the film's conversion to yuv420p) and two renders can be compared sample by sample.
One Blender process a GPU at a time, as the renderer requires; the blocks of stage3/predict/blocks.csv are
handed to whichever GPU is free. A GPU whose frames come out black (the GPU compositor fault described in
the README) is left out and its frames go to the others. Blender's compositor draws with OpenGL on the first
GPU the process can open, whichever GPU renders: with `bwrap` on PATH each process is shown its own GPU's
device node alone, so a faulty GPU costs its own frames and not the node's. Where HD_CUDA_SEED names a directory, it is copied
once to the tree's own CUDA kernel cache (.cache/nv), which saves the five minutes a first start compiles.
"""
import csv, os, shutil, subprocess, sys, threading
from pathlib import Path
from types import SimpleNamespace
from PIL import Image, ImageStat

ROOT = Path(__file__).resolve().parent
STEP = 61  # the probe's stride: it is no divisor of 60 or 180, so the samples fall anywhere in a second and a rebuild
WORK = ROOT / 'work/hd'


def devices():
    """The GPUs this process may use, each as (index, uuid, device node)."""
    rows = subprocess.run(['nvidia-smi', '--query-gpu=index,uuid', '--format=csv,noheader'],
                          capture_output=True, text=True, check=True).stdout.splitlines()
    found = [tuple(x.strip() for x in row.split(',')) for row in rows if row.strip()]
    listed = [g for g in os.environ.get('CUDA_VISIBLE_DEVICES', '').split(',') if g]
    if listed: found = [g for g in found if g[0] in listed or g[1] in listed]
    if not found: raise SystemExit('no GPU on this node')
    minor = {}  # the driver's own record of each GPU: its UUID and the number of its device node
    for record in Path('/proc/driver/nvidia/gpus').glob('*/information'):
        fields = dict(line.split(':', 1) for line in record.read_text().splitlines() if ':' in line)
        minor[fields.get('GPU UUID', '').strip()] = fields.get('Device Minor', '').strip()
    return [(index, uuid, f"/dev/nvidia{minor.get(uuid, 'x')}") for index, uuid in found]


def alone(node):
    """The prefix that shows a process one GPU's device node: its OpenGL context is then on the GPU it renders with."""
    if os.environ.get('HD_SHARED_GL') or not shutil.which('bwrap') or not Path(node).exists(): return []
    kept = [d for d in ('/dev/nvidiactl', '/dev/nvidia-uvm', '/dev/nvidia-uvm-tools', '/dev/nvidia-caps', '/dev/shm', node) if Path(d).exists()]
    return ['bwrap', '--dev-bind', '/', '/', '--dev', '/dev', *(x for d in kept for x in ('--dev-bind', d, d)), '--']


def render(gpu, frames, out, threads, log):
    gpu, uuid, node = gpu
    env = dict(os.environ, CUDA_VISIBLE_DEVICES=uuid, TMPDIR=str(ROOT / '.cache/tmp'), PYTHONDONTWRITEBYTECODE='1',
               OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1', OMP_NUM_THREADS=str(threads),
               CUDA_CACHE_PATH=os.environ.get('CUDA_CACHE_PATH') or str(ROOT / '.cache/nv'), __GL_SHADER_DISK_CACHE_PATH=str(ROOT / f'.cache/gl/{gpu}-{os.getpid()}'))
    Path(env['__GL_SHADER_DISK_CACHE_PATH']).mkdir(parents=True, exist_ok=True)
    command = [*alone(node), 'blender', '-b', '--factory-startup', '-t', str(threads), '--python-exit-code', '1', '-P', 'render_frames.py',
               '--', '--mode', 'hd', '--frames', *map(str, frames), '--out', str(out)]
    with log.open('a') as f:
        subprocess.run(command, cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, check=True)


def black(out, frames):
    dark = []
    for f in frames:
        with Image.open(out / f'{f:04}.png') as im:
            if ImageStat.Stat(im.convert('L')).mean[0] < 2.5: dark.append(f)
    return dark


def worker(gpu, blocks, lock, out, threads, failed, retired):
    """Take blocks until none is left. A GPU whose frames come out black is not used again: the frames go
    back for the other GPUs. The first frame a GPU renders is checked alone, so a faulty one costs a frame."""
    log = out / f'gpu-{gpu[0]}.log'
    first = True
    while not failed:
        with lock:
            if not blocks: return
            frames = blocks.pop(0)
            if first and len(frames) > 1: blocks.insert(0, frames[1:]); frames = frames[:1]
        first = False
        try:
            render(gpu, frames, out, threads, log)
            dark = black(out, frames)
        except Exception as e:
            failed.append(f'GPU {gpu[0]}: {e}'); print('FAILED', e, flush=True); return
        if dark:
            for f in dark:
                for suffix in ('.png', '.json', '.jpg'): (out / f'{f:04}{suffix}').unlink(missing_ok=True)
            with lock: blocks.insert(0, dark); retired.append(gpu[0])
            print('GPU', gpu[0], 'renders black frames', dark, 'and is left out', flush=True)
            return


def main():
    kind, *bounds = sys.argv[1:] or ['']
    if kind == 'range' and len(bounds) == 2 and all(b.isdigit() for b in bounds) and 1 <= int(bounds[0]) <= int(bounds[1]) <= 8160:
        first, last = map(int, bounds)
    elif (kind, bounds) in (('film', []), ('probe', [])): first, last = 1, 8160
    else: raise SystemExit(__doc__)
    name = 'hk-1945-2026-1080p' + {'film': '', 'probe': '-probe'}.get(kind, f'-{first:04}-{last:04}')
    out = WORK / (kind if kind != 'range' else f'{first:04}-{last:04}')
    out.mkdir(parents=True, exist_ok=True); (ROOT / '.cache/tmp').mkdir(parents=True, exist_ok=True)
    seed, cache = os.environ.get('HD_CUDA_SEED'), ROOT / '.cache/nv'
    if seed and not os.environ.get('CUDA_CACHE_PATH') and not cache.exists(): shutil.copytree(seed, cache)
    if kind != 'probe':
        with (ROOT / 'stage3/predict/blocks.csv').open() as f:
            blocks = [list(range(max(first, int(b['start'])), min(last, int(b['end'])) + 1)) for b in csv.DictReader(f)]
        blocks = [b for b in blocks if b]
        wanted = list(range(first, last + 1))
    else:
        wanted = list(range(1, 8161, STEP))
        blocks = [wanted[i:i + 6] for i in range(0, len(wanted), 6)]
    assert sorted(f for b in blocks for f in b) == wanted
    gpus = devices()
    threads = max(1, min(8, (os.cpu_count() if not hasattr(os, 'sched_getaffinity') else len(os.sched_getaffinity(0))) // len(gpus)))
    print('RENDER', kind, len(wanted), 'frames', len(blocks), 'blocks', len(gpus), 'GPUs', threads, 'threads each,',
          'OpenGL on each GPU' if alone(gpus[0][2]) else 'OpenGL on the first GPU', flush=True)
    lock = threading.Lock(); failed = []; retired = []
    crew = [threading.Thread(target=worker, args=(g, blocks, lock, out, threads, failed, retired)) for g in gpus]
    for t in crew: t.start()
    for t in crew: t.join()
    if failed: raise SystemExit('render failed: ' + '; '.join(failed))
    if blocks: raise SystemExit(f'render failed: every GPU of this node renders black frames ({len(retired)} of {len(gpus)} left out)')
    print('RENDERED', len(wanted), 'frames;', len(retired), 'of', len(gpus), 'GPUs left out for black frames', retired, flush=True)
    (ROOT / 'film').mkdir(exist_ok=True)
    if kind != 'probe':
        subprocess.run([sys.executable, '-B', 'assemble.py', str(out), '--mode', 'hd', '--review', '--start', str(first),
                        '--end', str(last), '--out', f'film/{name}.mp4'], cwd=ROOT, check=True)
    else:  # the sampled frames in a row, through the film's own encoder settings
        import imageio_ffmpeg, assemble
        row = WORK / 'probe-row'; row.mkdir(exist_ok=True)
        for n, f in enumerate(wanted, 1):
            link = row / f'{n:04}.png'; link.unlink(missing_ok=True); link.symlink_to(out / f'{f:04}.png')
        dest = ROOT / f'film/{name}.mp4'
        assemble.encode(imageio_ffmpeg.get_ffmpeg_exe(), SimpleNamespace(start=1, end=len(wanted), directory=row, mode='hd'), dest)
    print('COMPLETE', kind, flush=True)


if __name__ == '__main__': main()
