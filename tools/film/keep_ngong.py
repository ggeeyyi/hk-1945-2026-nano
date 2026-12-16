from pathlib import Path
src=Path('stage2/preview')
dst=Path('stage2/fogcheck/before')
dst.mkdir(exist_ok=True)
for f in range(5941,6421):
    for suf in ('json','png'):
        x=src/f'{f:04}.{suf}';y=dst/x.name
        if y.exists():continue
        assert x.exists() and x.stat().st_size
        x.replace(y)
print('Saved',len(list(dst.glob('*.png'))),'earlier frames')
