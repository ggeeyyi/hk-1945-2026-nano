"""Reuse only shots outside the updated peak. Keep the earlier preview unmodified."""
from pathlib import Path
import os
here=Path(__file__).resolve().parent
folder=here/'preview'
folder.mkdir(exist_ok=True)
count=0
for i in [*range(1,721),*range(5041,8161)]:
    for ext in ('png','json'):
        name=f'{i:04}.{ext}'
        src=here.parent/'v4/preview'/name
        assert src.is_file(),src
        dest=folder/name
        if not dest.is_symlink():
            dest.symlink_to(os.path.relpath(src,folder))
        assert dest.resolve()==src.resolve(),dest
    count+=1
print('Reused',count,'unchanged frames with matching records')
