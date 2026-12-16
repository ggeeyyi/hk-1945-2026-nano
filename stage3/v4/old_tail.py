"""Retain input frames for shots with no modelling or lighting change."""
from pathlib import Path
import os
root=Path('stage3/v4')
out=root/'preview'
out.mkdir(exist_ok=True)
for f in range(5941,8161):
    for ext in ['png','json']:
        name=f'{f:04}.{ext}'
        if (out/name).exists():continue
        target=Path('stage2/preview')/name
        if not target.is_file():raise FileNotFoundError(target)
        (out/name).symlink_to(os.path.relpath(target,out))
print('tail original pairs: 2220')
