"""Read-only comparison of 500 ms stage3 GPU and compute-app CSV streams.

Input pairs are joined strictly by their run-card filename. Times are compared
on the common host clock. A match establishes accounting consistency only.
"""
import csv
import json
import re
from bisect import bisect_left
from collections import defaultdict
from datetime import datetime
from pathlib import Path

HERE=Path(__file__).resolve().parent
SYNC_MS=300
BURST_MS=25


def records(folder):
    if not folder.exists():return
    for path in sorted(folder.glob('*.csv')):
        match=re.fullmatch(r'[0-9]+-([0-9]+)\.csv',path.name)
        if match:yield int(match.group(1)),path


def read_stream(path,is_app,card,errors):
    # A half-written row must not turn into a plausible small MiB number.
    with path.open(encoding='utf-8',errors='replace') as f:
        for line in f:
            try:
                if not line.endswith('\n'):raise ValueError
                cells=next(csv.reader([line],skipinitialspace=True))
                time=datetime.strptime(cells[0].strip(),'%Y/%m/%d %H:%M:%S.%f')
                if is_app:
                    if len(cells)<5 or not cells[1].strip():raise ValueError
                    raw=cells[-1].strip()
                    mem=int(raw) if raw.isdecimal() else None
                    yield time,cells[1].strip(),dict(pid=int(cells[2]),name=','.join(cells[3:-1]).strip(),mib=mem)
                else:
                    if len(cells)!=5 or int(cells[1])!=card:raise ValueError
                    mem=int(cells[3])
                    if mem<0:raise ValueError
                    yield time,mem
            except (ValueError,IndexError,csv.Error):
                errors['app_rows_skipped' if is_app else 'gpu_rows_skipped']+=1


def stamp(t):
    return t.isoformat(sep=' ',timespec='milliseconds')


def ms(a,b):
    return round((a-b).total_seconds()*1000)


def audit(root=HERE.parent):
    errors={'app_rows_skipped':0,'gpu_rows_skipped':0}
    peaks={};shots=defaultdict(list);uuids=defaultdict(set)
    for card,path in records(root/'gpu'):
        for tick,used in read_stream(path,False,card,errors):
            if card not in peaks or used>peaks[card][0]:
                peaks[card]=(used,[(tick,path.name)])
            elif used==peaks[card][0]:
                peaks[card][1].append((tick,path.name))
    for card,path in records(root/'apps'):
        begin=None
        for tick,uid,proc in read_stream(path,True,card,errors):
            uuids[card].add(uid)
            # Different processes from a single invocation usually have the
            # same timestamp, but serial printing may incur a few milliseconds.
            if begin is None or not 0<=ms(tick,begin)<=BURST_MS or uid!=prev_uid:
                begin=tick;prev_uid=uid
                group={}
                shots[card].append((path.name,tick,uid,group))
            group[proc['pid']]=proc
    cards=[]
    for card,(used,events) in sorted(peaks.items()):
        samples=shots.get(card,[])
        several=[s for s in samples if len(s[3])>1]
        tolerance=max(64,round(.02*used))
        names={n for _,n in events}
        byname=defaultdict(list)
        for shot in samples:
            if shot[0] in names:byname[shot[0]].append(shot)
        # Among equal peaks use the closest simultaneous sample. Never join
        # the previous render just because its file used the same card.
        for values in byname.values():values.sort(key=lambda x:x[1])
        def nearest(t,n):
            values=byname[n]
            index=bisect_left(values,t,key=lambda x:x[1])
            return values[max(index-1,0):index+1]
        matches=((abs(ms(x[1],t)),t,n,x) for t,n in events for x in nearest(t,n))
        best=min(matches,key=lambda a:(a[0],a[1],a[3][1]),default=None)
        t,n=events[0] if best is None else best[1:3]
        r=dict(card=card,file=n,peak_time=stamp(t),peak_mib=used,peak_samples=len(events),
               app_samples=len(samples),sharing_seen=bool(several) if samples else None,
               shared_samples=len(several),max_simultaneous_pids=max((len(x[3]) for x in samples),default=None),
               status='no_app_samples',tolerance_mib=tolerance,offset_ms=None,pids=[],gap_mib=None)
        if several:
            f,tm,uuid,pids=max(several,key=lambda q:len(q[3]))
            r['shared_example']=dict(file=f,time=stamp(tm),uuid=uuid,pids=list(pids.values()))
        if best:
            _,t,n,(_,a,uuid,procs)=best
            pp=sorted(procs.values(),key=lambda p:-(p['mib'] or 0))
            r.update(app_time=stamp(a),uuid=uuid,offset_ms=ms(a,t),pids=pp)
            if len(uuids[card])>1:r['status']='uuid_conflict'
            elif best[0]>SYNC_MS:r['status']='stale'
            elif any(p['mib'] is None for p in pp):r['status']='unknown_process_memory'
            else:
                total=sum(p['mib'] for p in pp)
                gap=used-total
                r.update(app_mib=total,gap_mib=gap,shared_near_peak=len(pp)>1,
                         status='consistent' if abs(gap)<=tolerance else 'unexplained')
        cards.append(r)
    return dict(cards=cards,missing_gpu_cards=sorted(set(range(8))-peaks.keys()),
                app_only_cards=sorted(set(shots)-peaks.keys()),
                shared_cards=sorted(k for k,v in shots.items() if any(len(q[3])>1 for q in v)),
                peak_card=max(cards,key=lambda c:c['peak_mib'])['card'] if cards else None,
                rules={'max_abs_time_ms':SYNC_MS,'group_same_poll_ms':BURST_MS,
                       'offset_ms':'apps minus GPU','gap_mib':'whole card minus sum(process MiB)',
                       'tolerance':'max(64 MiB, 2% of peak), heuristic',
                       'scope':'Only complete observed records. No evidence of sharing is not evidence of exclusivity.'},**errors)


def main():
    data=audit()
    dest=HERE/'report.json'
    tmp=dest.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    tmp.replace(dest)
    print('GPU   peak_MiB  process_MiB  gap_MiB  signed_ms  simultaneous_max  status  nearest_PIDs')
    for r in data['cards']:
        print(r['card'],r['peak_mib'],r.get('app_mib'),r['gap_mib'],r['offset_ms'],
              r['max_simultaneous_pids'],r['status'],[(p['pid'],p['name'],p['mib']) for p in r['pids']])
    print('Peak GPU',data['peak_card'],'shared',data['shared_cards'],'missing',data['missing_gpu_cards'],
          'skipped GPU/apps',data['gpu_rows_skipped'],data['app_rows_skipped'])
    print('stage3/fix/final64/memory/report.json')

if __name__=='__main__':main()
