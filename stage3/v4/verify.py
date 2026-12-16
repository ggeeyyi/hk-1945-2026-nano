from pathlib import Path
import json, os, hashlib
from stage2.audit.witness.report import analyze
import csv
here=Path('stage3/v4')
clips=[(here/'clips/saikung',90,209),(here/'clips/peak',3370,3489),(Path('stage2/clips/tst'),7660,7779),(here/'preview',1,8160)]
items=[]
for stem,first,last in clips:
    video=stem.with_suffix('.mp4')
    audit=(here if stem.name!='tst' else Path('stage2'))/'audit'/stem.name
    obj=json.loads(stem.with_suffix('.check.json').read_text())
    qa=json.loads((audit/'summary.json').read_text())
    preview=stem.name=='preview'
    exp=last-first+1
    assert obj["first"]==first and obj["last"]==last and not obj["errors"]
    with video.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    assert digest==obj['sha256']
    assert qa['errors']==qa['missing_count']==qa['pending']==0 and qa['decoded']==qa['year_top_match']==exp
    assert qa['label_count']==(3840 if preview else 0 if stem.name=='peak' else 120)
    assert qa['comparisons']==exp-(9 if preview else 1)
    movie=obj['mp4']
    assert movie['fps']=='60' and movie['seconds']==exp/60 and not movie['audio']
    assert exp==obj['unique_frames']==movie['decoded']==movie['timestamps_checked']==movie['durations_checked']==movie['unique_decoded_checksums']==movie['bt709_frames']
    if preview:
        analyze([audit/'frames.csv'],here/'witness',True)
    item=dict(path=str(video),size=obj['size'],sha256=digest,bytes=video.stat().st_size,year_top_matches=exp,
              place_labels=qa['label_count'],adjacent=qa['comparisons'],review=qa['review'],**movie)
    items.append(item)
    print(stem,exp,qa['review'],'review',digest)
(here/'delivery.json').write_text(json.dumps(items,indent=2)+'\n')
