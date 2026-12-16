"""Cross-check the four motion outputs and keep an inventory tied to exact bitstreams."""
from pathlib import Path
from hashlib import file_digest
from fractions import Fraction
import json
import sys

root=Path('stage2')
ranges=[('clips/saikung',90,209,120),('clips/peak',3370,3489,0),('clips/tst',7660,7779,120)]
if '--clips' not in sys.argv:ranges.append(('preview',1,8160,3840))
def verify(name,first,last,labels):
    n=last-first+1
    preview=name=='preview'
    size=[960,540] if preview else [3840,2160]
    filename=(root/name).with_suffix('.mp4')
    summary=json.loads(filename.with_suffix('.check.json').read_text())
    m=summary['mp4']
    with filename.open('rb') as f:sha=file_digest(f,'sha256').hexdigest()
    assert summary['sha256']==sha and summary['size']==size
    assert summary['first']==first and summary['last']==last
    assert summary['unique_frames']==n and not summary['errors']
    assert Fraction(m['fps'])==60 and m['seconds']==n/60 and not m['audio']
    for k in ('decoded','timestamps_checked','durations_checked','bt709_frames','unique_decoded_checksums'):
        assert m[k]==n,(name,k,m[k],n)
    audit=json.loads((root/'audit'/filename.stem/'summary.json').read_text())
    assert audit['decoded']==n and audit['errors']==audit['missing_count']==audit['pending']==0
    assert audit['comparisons']==n-(9 if preview else 1)
    assert audit['year_top_match']==n and audit['label_count']==labels,(name,audit['year_top_match'],audit['label_count'])
    if preview:assert [audit['paired'][s]['samples'] for s in ('saikung','lion')]==[480,420]
    print(filename,n,'frames',audit['comparisons'],'comparisons',audit['review'],'to review',sha,flush=True)
    return dict(path=str(filename),size=size,sha256=sha,bytes=filename.stat().st_size,
                year_top_matches=n,place_labels=labels,review=audit['review'],adjacent=audit['comparisons'],**m)
items=[verify(*s) for s in ranges]
for directory,num in [('look01',6),('look02',6),('look03',6),('test01',31),('test02',30),('test03',24)]:
    folder=root/directory
    files=sorted(folder.glob('[0-9][0-9][0-9][0-9].png'))
    assert len(files)==num,(folder,len(files))
    for path in files:
        meta=json.loads(path.with_suffix('.json').read_text())
        assert path.with_suffix('.jpg').is_file()
        with path.open('rb') as inp:assert file_digest(inp,'sha256').hexdigest()==meta['sha256']
print('103 retained stills verified')
dest=root/('samples.json' if len(items)==3 else 'delivery.json')
dest.write_text(json.dumps(items,ensure_ascii=False,indent=2)+'\n')
