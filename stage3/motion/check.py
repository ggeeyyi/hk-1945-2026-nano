"""Compare final-frame metadata with the 960px preview. No Blender or image IO."""
import argparse
import json
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
BENCH = ROOT / "stage3/bench"
PREVIEW = ROOT / "stage2/preview"
N = 64
# Treat repeated locations as separate cuts. Keep this independent of the renderer.
CUTS = (
    ("saikung", 1, 360), ("lion", 361, 720), ("peak", 721, 5040),
    ("lion", 5041, 5460), ("saikung", 5461, 5940), ("ngong", 5941, 6420),
    ("tsing", 6421, 6840), ("taio", 6841, 7260), ("tst", 7261, 8160),
)
COMMON = dict(engine="CYCLES", oidn_gpu=True, composite="GPU", transform="AgX")
EXTRA = dict(shutter=0.5, fps=60, exposure=0, denoiser="OPENIMAGEDENOISE")
LIMITS = dict(eye_m=1e-6, target_m=1e-6, distance_m=1e-6, axis_deg=1e-7,
              lens_mm=1e-8, year=1e-8, az_deg=1e-8, alt_deg=1e-8, u=1e-10)


def sun(t, y):
    """Shape-preserving cubic with the production timeline's secant endpoints."""
    times = (0, 12, 46, 78, 107, 114, 121, 136)
    h = [b-a for a, b in zip(times, times[1:])]
    slopes = [(b-a)/s for a, b, s in zip(y, y[1:], h)]
    tangent = [slopes[0]]
    for j in range(1, len(h)):
        l, r = slopes[j-1:j+1]
        a, b = h[j-1], h[j]
        tangent.append(3*(a+b)*l*r / ((a+2*b)*r + (b+2*a)*l) if l*r > 0 else 0)
    tangent.append(slopes[-1])
    i = next(j for j in range(len(h)) if t <= times[j+1])
    u = (t-times[i])/h[i]
    return (y[i] + (y[i+1]-y[i])*u*u*(3-2*u)
            + h[i]*u*(1-u)*((1-u)*tangent[i] - u*tangent[i+1]))


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def camera(m):
    for k in ("eye", "target"):
        if not isinstance(m[k], list) or len(m[k]) != 3 or not all(map(number, m[k])):
            raise ValueError(f"invalid {k}")
    if not number(m["lens"]) or m["lens"] <= 0:
        raise ValueError("invalid lens")
    x, y, z = ray = tuple(b-a for a, b in zip(m["eye"], m["target"]))
    d = math.hypot(*ray)
    if not math.isfinite(d) or d <= 0:
        raise ValueError("zero or invalid view vector")
    return dict(distance_m=d, axis=[c/d for c in ray], lens_mm=m["lens"],
                bearing_deg=math.degrees(math.atan2(x, y)) % 360,
                pitch_deg=math.degrees(math.atan2(z, math.hypot(x, y))))


def compare(f, cut, p, b):
    shot, start, end = cut
    t = (f-1)/60
    expected = dict(year=1945 + 81*min(1, max(0, (t-18)/60)),
                    az=sun(t, (85, 96, 180, 257, 272, 275, 278, 285)),
                    alt=sun(t, (2, 10, 70, 19, 3, 0, -6, -16)), u=(f-start)/(end-start))
    errors = []
    views = {}
    for label, m, mode, width in (("preview", p, "preview", 960), ("bench", b, "final", 3840)):
        if not isinstance(m, dict):
            raise ValueError(f"{label} invalid metadata object")
        checks = dict(COMMON, frame=f, shot=shot, mode=mode, width=width)
        # Older preview records do not contain these four settings.
        checks.update({k: v for k, v in EXTRA.items() if label == "bench" or k in m})
        for k, want in checks.items():
            v = m.get(k)
            if v != want or isinstance(v, bool) != isinstance(want, bool):
                errors.append(f"{label}.{k} expected {want!r}, got {v!r}")
        gpu = m.get("gpu")
        if not (isinstance(gpu, list) and len(gpu) == 1 and
                isinstance(gpu[0], str) and "H100" in gpu[0]):
            errors.append(f"{label}.gpu expected one H100, got {gpu!r}")
        for k, want in expected.items():
            v = m.get(k)
            if not number(v):
                raise ValueError(f"invalid or missing {label}.{k}")
            if abs(v-want) > (1e-10 if k == "u" else 1e-8):
                errors.append(f"{label}.{k} expected {want!r}, got {v!r}")
        try:
            views[label] = camera(m)
        except (KeyError, ValueError) as exc:
            raise ValueError(f"{label} camera {exc}") from exc
    pc, bc = views["preview"], views["bench"]
    # Half-angle form avoids loss of precision for nearly identical axes.
    chord = math.dist(pc["axis"], bc["axis"])
    delta = dict(eye_m=math.dist(p["eye"], b["eye"]), target_m=math.dist(p["target"], b["target"]),
                 distance_m=abs(pc["distance_m"] - bc["distance_m"]),
                 axis_deg=math.degrees(2*math.asin(min(1, chord/2))), lens_mm=abs(p["lens"]-b["lens"]),
                 year=abs(p["year"]-b["year"]), az_deg=abs(p["az"]-b["az"]),
                 alt_deg=abs(p["alt"]-b["alt"]), u=abs(p["u"]-b["u"]))
    for k, v in delta.items():
        if not math.isfinite(v):
            raise ValueError(f"non-finite difference in {k}")
        if v > LIMITS[k]:
            errors.append(f"{k} difference {v:g} exceeds {LIMITS[k]:g}")
    return dict(views=views, delta=delta, errors=errors)


def audit(partial):
    paths = sorted(p for p in BENCH.glob("*.json") if not p.name.startswith("."))
    coverage = {f"{i:02d}_{name}_{a:04d}-{b:04d}": 0
                for i, (name, a, b) in enumerate(CUTS, 1)}
    errors, rows = [], []
    for path in paths:
        if not (len(path.stem) == 4 and path.stem.isascii() and path.stem.isdigit()
                and 1 <= int(path.stem) <= 8160):
            errors.append(f"Unexpected filename {path.name}")
            continue
        f = int(path.stem)
        cut_id, cut = next((key, cut) for key, cut in zip(coverage, CUTS) if cut[1] <= f <= cut[2])
        row = dict(frame=f, cut=cut_id)
        try:
            preview = json.loads((PREVIEW/path.name).read_text())
            bench = json.loads(path.read_text())
            row.update(compare(f, cut, preview, bench))
        except (OSError, ValueError, KeyError, OverflowError) as exc:
            row["errors"] = [str(exc)]
        if row["errors"]:
            errors.extend(f"{f:04d} {msg}" for msg in row["errors"])
        else:
            coverage[cut_id] += 1
        rows.append(row)
    if len(paths) > N or (not partial and len(paths) != N):
        errors.append(f"Expected {N} bench files, found {len(paths)}")
    if not partial or len(paths) >= N:
        errors.extend(f"No valid pairs for {key}" for key, n in coverage.items() if not n)
    maximum = {k: max((r["delta"][k] for r in rows if "delta" in r), default=None) for k in LIMITS}
    return dict(status="FAIL" if errors else "PARTIAL" if partial else "PASS",
                files=len(paths), expected=N, valid=sum(coverage.values()), coverage=coverage,
                max_delta=maximum, limits=LIMITS, required_bench={**COMMON, **EXTRA},
                scope="JSON only. Direction and distance derive from target minus eye. "
                      "No camera roll, subframes, measured GPU load or image data.",
                errors=errors, rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--partial", action="store_true", help="check available pairs without requiring all cuts")
    args = parser.parse_args()
    report = audit(args.partial)
    if not args.partial:
        tmp = OUT / ".report.tmp"
        tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+"\n")
        tmp.replace(OUT / "report.json")
    print(json.dumps({k: v for k, v in report.items() if k != "rows"}, ensure_ascii=False, indent=2))
    return int(bool(report["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
