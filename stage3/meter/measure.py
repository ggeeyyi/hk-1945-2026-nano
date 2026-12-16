"""Read finished frame metadata and 500 ms device telemetry without touching GPUs."""
import argparse
import bisect
import csv
import datetime as dt
import json
import math
import os
from pathlib import Path
import re
import statistics

HERE = Path(__file__).resolve().parent
CARDS = range(8)
FRAME_COUNT = 64
FIELDS = ('frame shot year device total_s build_s render_s other_s cold peak_mib gpu_pct '
          'sample_gpu_pct observations coverage_pct begin end begin_utc end_utc monitor '
          'observed_s gpu_pct_s').split()


def utc(t):
    if t is None:
        return None
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')


def ratio(num, den):
    return round(num / den, 6) if den else None


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Monitor:
    def __init__(self, path, partial):
        match = re.fullmatch(r'(\d+)-([0-7])\.csv', path.name)
        require(match, f'Unexpected monitor name {path.name}')
        self.name = path.name
        self.device = int(match[2])
        start = int(match[1]) / 1e9
        self.t, self.y, self.mem = [], [], []
        self.shift = None
        text = path.read_text(encoding='ascii')
        if partial and not text.endswith('\n'):
            text = text[:text.rfind('\n') + 1]
        for n, row in enumerate(csv.reader(text.splitlines(), skipinitialspace=True), 1):
            loc = f'{path.name} row {n}'
            require(len(row) == 5 and int(row[1]) == self.device, f'Invalid device data at {loc}')
            local = dt.datetime.fromisoformat(row[0].replace('/', '-')).replace(tzinfo=dt.timezone.utc).timestamp()
            if self.shift is None:
                self.shift = round((start - local) / 3600)
                require(-1 < local + self.shift * 3600 - start < 30, f'Unexpected monitor clock at {loc}')
            t = local + self.shift * 3600
            u, mib = float(row[2]), int(row[3])
            require(0 <= u <= 100 and mib >= 0, f'Invalid utilization or memory at {loc}')
            require(not self.t or t > self.t[-1], f'Non-monotonic time at {loc}')
            self.t.append(t)
            self.y.append(u)
            self.mem.append(mib)
        require(partial or len(self.t) >= 2, f'No usable time span for {path.name}')
        # Split each interval at the midpoint. No sample represents more than
        # 0.5 s on either side. Exclude both exterior half cells entirely.
        self.left, self.right = [], []
        for i, t in enumerate(self.t):
            self.left.append(max(t - .5, (t + self.t[i-1]) / 2) if i else t)
            self.right.append(min(t + .5, (t + self.t[i+1]) / 2) if i+1 < len(self.t) else t)

    def integrate(self, start, end):
        a, b = bisect.bisect_right(self.right, start), bisect.bisect_left(self.left, end)
        area = seen = 0.
        for i in range(a, b):
            seconds = min(end, self.right[i]) - max(start, self.left[i])
            seen += seconds
            area += seconds * self.y[i]
        return area, seen


def frame_record(path, monitors, partial):
    j = json.loads(path.read_text())
    f, d = int(j['frame']), int(j['device'])
    require(path.stem == f'{f:04d}' and 1 <= f <= 8160 and d in CARDS, f'Bad frame/device in {path.name}')
    require(j['mode'] == 'final' and j['width'] == 3840 and j['samples'] == 192, f'Not final quality in {path.name}')
    a, b, build, render, total = (float(j[k]) for k in ('begin','end','build_s','render_s','total_s'))
    require(all(map(math.isfinite, (a,b,build,render,total))) and render > 0 and build >= 0
            and total + .002 >= build + render and abs(b-a-render) < .002, f'Bad timing in {path.name}')
    s = monitors.get(d)
    area, observed = s.integrate(a,b) if s else (0., 0.)
    i, k = (bisect.bisect_left(s.t, x) for x in (a,b)) if s else (0,0)
    require(partial or (k > i and observed >= .98 * render), f'Insufficient samples for frame {f} on GPU {d}')
    return dict(frame=f, shot=j['shot'], year=j['year'], device=d, total_s=total, build_s=build,
                render_s=render, other_s=round(total-build-render,6), cold=int(build>0),
                peak_mib=max(s.mem[i:k]) if k>i else None, gpu_pct=ratio(area,observed),
                sample_gpu_pct=ratio(sum(s.y[i:k]),k-i) if k>i else None, observations=k-i,
                coverage_pct=ratio(100*observed,render), begin=a, end=b, begin_utc=utc(a), end_utc=utc(b),
                monitor=s.name if s else '', observed_s=observed, gpu_pct_s=area)


def statistics_row(device, frames, monitors, first, last):
    window = (last-first) if first is not None else 0.
    assigned = [r for r in frames if r['device'] == device or device == 'all']
    sources = [s for d,s in monitors.items() if (device == 'all' or d == device) and s.t]
    n = len(CARDS) if device == 'all' else 1
    integrals = [s.integrate(first,last) for s in sources]
    area = sum(x for x,_ in integrals)
    observed = sum(x for _,x in integrals)
    monitored_span = sum(s.t[-1]-s.t[0] for s in sources)
    render_area = sum(r['gpu_pct_s'] for r in assigned)
    render_observed = sum(r['observed_s'] for r in assigned)
    render = sum(r['render_s'] for r in assigned)
    total = sum(r['total_s'] for r in assigned)
    build = sum(r['build_s'] for r in assigned)
    return dict(device=device, frames=len(assigned), window_gpu_pct=ratio(area,n*window),
                render_gpu_pct=ratio(render_area,render_observed), peak_mib=max((max(s.mem) for s in sources),default=None),
                render_peak_mib=max((r['peak_mib'] for r in assigned if r['peak_mib'] is not None),default=None),
                first_utc=utc(first), last_utc=utc(last), window_s=round(window,6),
                observed_card_s=round(observed,6), idle_outside_card_s=round(n*window-monitored_span,6),
                missing_inside_card_s=round(monitored_span-observed,6), window_gpu_pct_s=area,
                render_coverage_pct=ratio(100*render_observed,render), observations=sum(len(s.t) for s in sources),
                cold_frames=sum(r['cold'] for r in assigned), total_s=round(total,6), build_s=round(build,6),
                render_s=round(render,6), total_mean_s=ratio(total,len(assigned)),render_mean_s=ratio(render,len(assigned)),
                total_median_s=round(statistics.median(r['total_s'] for r in assigned),6) if assigned else None,
                device_first_utc=utc(min((s.t[0] for s in sources),default=None)),
                device_last_utc=utc(max((s.t[-1] for s in sources),default=None)),
                utc_shift_h=' '.join(map(str,sorted({s.shift for s in sources}))))


def measure(paths, logs, partial=False):
    paths = list(paths)
    monitors = {}
    for p in logs:
        s = Monitor(p, partial)
        require(s.device not in monitors, f'Repeated monitor for GPU {s.device}')
        monitors[s.device] = s
    first = min((s.t[0] for s in monitors.values() if s.t), default=None)
    last = max((s.t[-1] for s in monitors.values() if s.t), default=None)
    frames = sorted((frame_record(p,monitors,partial) for p in paths),key=lambda r:r['frame'])
    require(len(frames) <= FRAME_COUNT and len({r['frame'] for r in frames}) == len(frames), 'Duplicate or surplus frames')
    if not partial:
        require(len(frames) == FRAME_COUNT, f'Expected 64 frames, received {len(frames)}')
        require({r['device'] for r in frames} == set(monitors) == set(CARDS), 'Expected eight GPUs with frames and telemetry')
    ordered = sorted(frames,key=lambda r:(r['device'],r['begin']))
    for x,y in zip(ordered,ordered[1:]):
        require(x['device'] != y['device'] or x['end'] <= y['begin'], f'GPU overlap at {x["frame"]} and {y["frame"]}')
    rows = [statistics_row(d,frames,monitors,first,last) for d in (*CARDS,'all')]
    if not partial:
        require(abs(statistics.mean(r['window_gpu_pct'] for r in rows[:-1])-rows[-1]['window_gpu_pct']) < 2e-6,
                'Combined GPU average inconsistent with devices')
    return frames, rows, dict(partial=partial, monitors=len(monitors), overall=rows[-1], devices=rows[:-1])


def write(name, data, fields=None):
    tmp = HERE/f'.{name}.{os.getpid()}'
    with tmp.open('w',encoding='utf8',newline='') as out:
        if name.endswith('.json'):
            json.dump(data,out,allow_nan=False,indent=2,ensure_ascii=False)
            out.write('\n')
        else:
            writer = csv.DictWriter(out, fields or list(data[0]),lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
    tmp.replace(HERE/name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--partial', action='store_true', help='allow unfinished jobs')
    args = parser.parse_args()
    paths = (HERE.parent/'bench').glob('[0-9][0-9][0-9][0-9].json')
    logs = (HERE.parent/'gpu').glob('*.csv')
    frames, rows, summary = measure(paths,logs,args.partial)
    write('frames.csv',frames,FIELDS)
    write('devices.csv',rows)
    write('summary.json',summary)
    print('PARTIAL' if args.partial else 'PASS',len(frames),'frames',summary['monitors'],'monitors')
    print(json.dumps(summary['overall'],ensure_ascii=False))


if __name__ == '__main__':
    main()
