"""Single-process file-size projection. Reads stat and JSON only, never decodes an image."""
from argparse import ArgumentParser
from pathlib import Path
import json
import math

BASE = Path("stage2/clips")
BENCH = Path("stage3/bench")
OUT = Path("stage3/storage")
SHOTS = ((360,"saikung"), (720,"lion"), (5040,"peak"), (5460,"lion"),
         (5940,"saikung"), (6420,"ngong"), (6840,"tsing"), (7260,"taio"), (8160,"tst"))
N = SHOTS[-1][0]
TYPES = ("png","jpg","json")


def read_set(directory, numbers):
    rows = {}
    for f in numbers:
        files = [directory / f"{f:04d}.{ext}" for ext in TYPES]
        meta = json.loads(files[-1].read_text())
        name = next(shot for hi,shot in SHOTS if hi >= f)
        if not (1 <= f <= N and meta["frame"] == f and meta["shot"] == name
                and meta["mode"] == "final" and meta["width"] == 3840):
            raise ValueError(f"Unexpected render settings in {files[-1]}")
        row = tuple(path.stat().st_size for path in files)
        if min(row) <= 0:
            raise ValueError(f"Empty artifact in frame {f}")
        rows[f] = row
    return rows


def sums(rows):
    return [sum(row[i] for row in rows.values()) for i in range(3)]


def project(rows,n):
    return [round(k*n/len(rows)) for k in sums(rows)]


def main():
    parser = ArgumentParser()
    parser.add_argument("--bench", action="store_true", help="require 64 complete final frame sets")
    opts = parser.parse_args()
    clips, mp4, actual = {}, {}, {}
    for key in ("saikung","peak","tst"):
        check = json.loads((BASE / f"{key}.check.json").read_text())
        if not (check["size"] == [3840,2160] and not check["errors"]
                and check["unique_frames"] == check["mp4"]["decoded"] == 120
                and float(check["mp4"]["fps"]) == 60 and check["mp4"]["seconds"] == 2):
            raise ValueError(f"Invalid source clip report for {key}")
        rows = read_set(BASE / key,range(check["first"],check["last"]+1))
        if len(rows) != 120 or clips.keys() & rows.keys():
            raise ValueError(f"Frame range conflict in {key}")
        clips.update(rows)
        mp4[key] = (BASE / f"{key}.mp4").stat().st_size
        if mp4[key] == 0:
            raise ValueError(f"Empty MP4 for {key}")
        actual[key] = dict(first=min(rows),last=max(rows),frame_sets=len(rows),
                           **dict(zip(TYPES,sums(rows))),mp4=mp4[key])
    bench = {}
    if opts.bench:
        ids = sorted(int(p.stem) for p in BENCH.glob("[0-9][0-9][0-9][0-9].json"))
        if len(ids)!=64:
            parser.error(f"Found {len(ids)}/64 benchmark metadata files. Omit --bench for clip-only estimate.")
        bench = read_set(BENCH,ids)
        actual["bench"] = dict(frame_sets=len(bench),**dict(zip(TYPES,sums(bench))))
    # Represent all nine shots by their own frame counts. Avoid over-weighting three
    # contiguous two-second extracts compared with representative benchmark frames.
    start, totals, movie, breakdown = 1, [0,0,0], 0, []
    for end, name in SHOTS:
        length = end-start+1
        rows, origin = {}, ""
        for origin, pool in (("benchmark",bench),("clip",clips)):
            rows = {f:r for f,r in pool.items() if start<=f<=end}
            if rows:
                break
        if not rows:
            rows, origin = clips, "all_clips_proxy"
        parts = project(rows,length)
        totals = [a+b for a,b in zip(totals,parts)]
        rate = mp4.get(name,sum(mp4.values())/3)
        enc = round(rate*length/120)
        movie += enc
        breakdown.append(dict(shot=name,first=start,last=end,sample=len(rows),source=origin,
                              **dict(zip(TYPES,parts)),mp4=enc))
        start = end+1
    samples = [*clips.values(),*bench.values()]
    largest = max(map(sum,samples))
    largest_movie = round(max(mp4.values())*N/120)
    temporary = 32*largest
    high = N*largest+temporary+2*largest_movie
    totals_by_type = dict(zip(TYPES, totals))
    result = dict(units="bytes", measured=actual,model=breakdown,
                  projected=dict(frames=N,frame_files=3*N,**totals_by_type,
                                 frame_folder=sum(totals),mp4=movie,retained=sum(totals)+movie),
                  scenarios=dict(per_frame_min=min(map(sum,samples)),per_frame_max=largest,
                                 mp4_min=round(min(mp4.values())*N/120),mp4_max=largest_movie,
                                 temporary_32_workers=temporary,extra_space_for_second_mp4=largest_movie,
                                 high_water=high,
                                 recommended_free_bytes=math.ceil(high*1.15/10**10)*10**10))
    output = OUT / ("with-bench.json" if opts.bench else "clips.json")
    output.write_text(json.dumps(result, indent=2)+"\n")
    print(output)
    for key in ("measured","projected","scenarios"):
        print(key,json.dumps(result[key]))
    for k in ("frame_folder","mp4","retained","temporary_32_workers","high_water","recommended_free_bytes"):
        value = (result["projected"]|result["scenarios"])[k]
        print(f"{k:26s} {value/1e9:9.3f} GB {value/2**30:9.3f} GiB")


if __name__ == "__main__":
    main()
