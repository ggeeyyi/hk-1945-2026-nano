"""Freeze the project dependencies of a new release. Do not run during a render."""
import csv,hashlib
from pathlib import Path
files={Path(r['path']) for r in csv.DictReader(Path('stage3/assets/local.tsv').open(),delimiter='\t') if r["group"] not in {"assembly","subtitle-source"}}
files.update([Path('timeline.csv'),Path('render_frames.py'),Path('tools/cuda_setup.py')])
def line(p):
    with p.open('rb') as src:return hashlib.file_digest(src,'sha256').hexdigest()+'  '+str(p)+'\n'
Path('stage3/resources.sha256').write_text(''.join(map(line,sorted(files))))
print('Frozen',len(files),'inputs')
