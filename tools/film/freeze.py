"""Freeze the project dependencies of a new release. Do not run during a render."""
import csv,hashlib
from pathlib import Path
files={Path(r['path']) for r in csv.DictReader(Path('stage3/assets/local.tsv').open(),delimiter='\t') if r["group"] not in {"assembly","subtitle-source"}}
files.update([Path('timeline.csv'),Path('render_frames.py'),Path('tools/cuda_setup.py')])
# Only render-time inputs belong to this manifest.
for name in ('urban','cladding','saikung','lion','streets','landmarks'):
    folder=Path('stage3')/name
    files.add(folder/'film.py')
    files.update(p for p in folder.iterdir() if not p.stem.startswith('v4a') and p.suffix in ('.npy','.npz','.exr','.png','.tif'))
def line(p):
    with p.open('rb') as src:return hashlib.file_digest(src,'sha256').hexdigest()+'  '+str(p)+'\n'
Path('stage3/resources.sha256').write_text(''.join(map(line,sorted(files))))
print('Frozen',len(files),'inputs')
