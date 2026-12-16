"""Compare native RGB values from existing UHD Cycles renders. No image output."""
import argparse
import csv
import hashlib
import json
import resource
from contextlib import ExitStack
from pathlib import Path

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
BENCH = Path("stage3/bench")
CLIPS = [Path("stage2/clips") / s for s in ("saikung", "peak", "tst")]
LOOK = Path("stage2/look03")
SIZE = (3840, 2160)
N = SIZE[0] * SIZE[1] * 3
GROUPS = {
    "camera": ("eye", "target", "lens"),
    "sun": ("az", "alt"),
    "year": ("year",),
    "samples": ("samples",),
    "gpu": ("gpu",),
    "device": ("device",),
    "settings": ("revision", "mode", "engine", "transform", "oidn_gpu", "composite"),
}
FIELDS = [k for group in GROUPS.values() for k in group]
METRICS = ("same_png", "same_rgb", "mae", "p99", "max_abs", "n_diff", "n_gt1", "n_gt4", "n_gt16")


def read(path, stack):
    meta = json.loads(path.with_suffix(".json").read_text())
    missing = [k for k in FIELDS + ["frame", "shot", "sha256", "width"] if meta.get(k) is None]
    if missing or meta["frame"] != int(path.stem) or meta["width"] != SIZE[0]:
        raise ValueError(f"Missing {missing} or wrong frame/width in {path.with_suffix('.json')}")
    with path.open("rb") as stream:
        if stream.read(26)[24:26] != b"\x08\x02":
            raise ValueError(f"Expected 8-bit truecolour PNG at {path}")
        stream.seek(0)
        if hashlib.file_digest(stream, "sha256").hexdigest() != meta["sha256"]:
            raise ValueError(f"SHA256 mismatch at {path}")
    im = stack.enter_context(Image.open(path, formats=("PNG",)))
    if im.size != SIZE or im.mode != "RGB":
        raise ValueError(f"Unexpected {im.size} {im.mode} at {path}")
    im.load()
    return meta, im


def differences(a, b):
    # Keep two Pillow RGB buffers, then only two strips and a temporary difference.
    bins = [0] * 256
    for y in range(0, SIZE[1], 64):
        box = (0, y, SIZE[0], min(y + 64, SIZE[1]))
        h = ImageChops.difference(a.crop(box), b.crop(box)).histogram()
        for i in range(256):
            bins[i] += h[i] + h[256+i] + h[512+i]
    assert sum(bins) == N
    cumul = 0
    for p99, n in enumerate(bins):
        cumul += n
        if cumul * 100 >= 99 * N:
            break
    return dict(same_rgb=int(bins[0] == N),
                mae=f"{sum(i*n for i,n in enumerate(bins))/N:.10f}",
                p99=p99, max_abs=max(i for i,n in enumerate(bins) if n),
                n_diff=N-bins[0], n_gt1=sum(bins[2:]), n_gt4=sum(bins[5:]), n_gt16=sum(bins[17:]))


def compare(tag, current, reference):
    with ExitStack() as stack:
        a, ai = read(current, stack)
        b, bi = read(reference, stack)
        if a["frame"] != b["frame"] or a["shot"] != b["shot"]:
            raise ValueError("Inconsistent frame number or shot")
        row = dict(test=tag, frame=a["frame"], shot=a["shot"], current=str(current),
                   reference=str(reference), same_png=int(a["sha256"] == b["sha256"]))
        row.update(differences(ai, bi))
        for group, keys in GROUPS.items():
            row["same_"+group] = int(all(a[k] == b[k] for k in keys))
        for side, meta in (("current", a), ("ref", b)):
            for k in FIELDS + ["sha256"]:
                v = meta[k]
                row[side+"_"+k] = json.dumps(v, separators=(",", ":")) if isinstance(v, list) else v
        return row


def frames(folder):
    if not folder.is_dir():
        raise SystemExit(f"Missing input directory {folder}")
    return {p.stem for p in folder.iterdir() if p.suffix in (".json", ".png")
            and len(p.stem) == 4 and p.stem.isdecimal()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--smoke", action="store_true", help="Only use two existing stage-two control pairs")
    mode.add_argument("--expect", type=int, help="Require this many complete bench pairs of PNG and JSON files")
    args = parser.parse_args()
    # Linux address-space cap, including libraries. Do not raise any existing limit.
    soft, hard = resource.getrlimit(resource.RLIMIT_AS)
    cap = 256 * 1024**2
    resource.setrlimit(resource.RLIMIT_AS, (cap if soft < 0 else min(soft, cap), hard))
    if args.smoke:
        p = CLIPS[1] / "3421.png"
        pairs = [("control-same-file", p, p),
                 ("control-rerender", CLIPS[0]/"0181.png", LOOK/"0181.png")]
        dest = HERE/"controls.csv"
    else:
        found = frames(BENCH)
        if args.expect is not None and len(found) != args.expect:
            raise SystemExit(f"Bench has {len(found)} frame IDs, expected {args.expect}")
        for stem in sorted(found):
            for suffix in (".png", ".json"):
                if not (BENCH / (stem+suffix)).is_file():
                    raise SystemExit(f"Incomplete bench frame {stem}")
        refs = {d: frames(d) for d in [Path('stage3/v4/clips/saikung'), Path('stage3/v4/clips/peak'), Path('stage3/screen/look05')]}
        refs[Path("stage3/repair/inputs")] = {"0540"}
        # Only reuse sources from shots untouched by the revision.
        for d in [CLIPS[2], LOOK]:
            refs[d] = {s for s in frames(d) if int(s) >= 5941}
        pairs = [("unchanged-shot" if int(k)>=5941 else "repair" if k=="0540" else "bench", BENCH/(k+".png"), d/(k+".png"))
                 for k in sorted(found) for d in refs if k in refs[d]]
        print(f"Bench IDs {len(found)}, with 4K reference {len({a for _,a,_ in pairs})}, pairs {len(pairs)}")
        dest = HERE/"comparison.csv"
    if not pairs:
        raise SystemExit("No overlapping frame IDs")
    rows = [compare(*p) for p in pairs]
    if args.smoke:
        assert rows[0]["same_png"] and rows[0]["same_rgb"] and not rows[0]["max_abs"]
        assert rows[1]["same_camera"] and rows[1]["same_sun"] and rows[1]["same_year"]
    tmp = dest.with_suffix(".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as stream:
        out = csv.DictWriter(stream, fieldnames=list(rows[0]))
        out.writeheader()
        out.writerows(rows)
    tmp.replace(dest)
    for r in rows:
        diff = [k for k in GROUPS if not r["same_"+k]]
        print(r["test"], r["frame"], r["reference"], *(f"{k}={r[k]}" for k in METRICS),
              "metadata differences", ",".join(diff) or "-")
    print("Identical decoded RGB", sum(r["same_rgb"] for r in rows), "/", len(rows),
          "maximum MAE", max(float(r["mae"]) for r in rows),
          "maximum P99", max(r["p99"] for r in rows),
          "maximum absolute error", max(r["max_abs"] for r in rows))
    print(dest.name, "peak RSS MiB", round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, 1))


if __name__ == "__main__":
    main()
