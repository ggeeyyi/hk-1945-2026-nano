"""CPU-only replay of stage-two JSON records. No Blender imports or image access.

.venv/bin/python -B stage2/replay/inspect_pairs.py stage2/test02 --partial
.venv/bin/python -B stage2/replay/inspect_pairs.py stage2/preview

Reference paths and timing are specified independently of the producer. All
angles are degrees, azimuth clockwise from north, elevation positive upward.
"""
import argparse
import ast
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys

import numpy as np
from scipy.interpolate import CubicHermiteSpline, PchipInterpolator, make_interp_spline

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CUTS = [
    ("saikung", 1, 360), ("lion", 361, 720), ("peak", 721, 5040),
    ("lion", 5041, 5460), ("saikung", 5461, 5940), ("ngong", 5941, 6420),
    ("tsing", 6421, 6840), ("taio", 6841, 7260), ("tst", 7261, 8160)]
N = CUTS[-1][2]
FIELDS = ["position_m", "azimuth_deg", "elevation_deg", "lens_mm"]
TOL = dict(zip(FIELDS, (1e-5, 1e-6, 1e-6, 1e-7)))
QUALITY = {"test": (1280, 24), "preview": (960, 4), "final": (3840, 192)}
CLIP = np.repeat(np.arange(len(CUTS)), [b-a+1 for _, a, b in CUTS])
YEAR = np.clip(1945 + (np.arange(N+1)-1081)*9/400, 1945, 2026)


def sun_curve(y):
    # PCHIP interior slopes, one-sided first differences at the film limits.
    t = np.array([0, 12, 46, 78, 107, 114, 121, 136])
    slopes = PchipInterpolator(t, y).derivative()(t)
    slopes[[0, -1]] = (np.diff(y)/np.diff(t))[[0, -1]]
    return CubicHermiteSpline(t, y, slopes)((np.arange(N+1)-1)/60)


AZ = sun_curve([85, 96, 180, 257, 272, 275, 278, 285])
ALT = sun_curve([2, 10, 70, 19, 3, 0, -6, -16])


def smooth(x, a, b):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)


def energy(az, alt):
    west = smooth(az, 150, 220)
    gold = west*(1-smooth(alt, 15, 36))*smooth(alt, -1.8, 6)
    morning = (1-west)*(1-smooth(alt, 13, 35))
    return smooth(alt, -.45, .65)*(1.85+2.55*smooth(alt, -1, 10)+2*gold+.48*morning)


def orientation(eye, target):
    x, y, z = np.subtract(target, eye)
    if math.hypot(x, y) < .001:
        raise ValueError("vertical or degenerate camera axis")
    return math.degrees(math.atan2(x, y)) % 360, math.degrees(math.atan2(z, math.hypot(x, y)))


def reference(shot, u):
    if shot == "saikung":
        return 22121-29*u, 7369+23*u, 5.62, 309, 3, 30
    if shot == "lion":
        q = u*(1.42-.42*u)
        return 2033+28*q, 6795-98*q, 480+27*q, 166, -8-5*q, 24.5
    if shot == "peak":
        return -1830.4199304456615, -1521.283101362091, 417.5, 58.2, -12.1, 25.8
    if shot == "ngong":
        s = 24.96*(u-.5)
        length = math.hypot(415.70, 873.99)
        z = 490.72 + 115*s/length - 148*s/length*(1-(700+s)/length)
        eye = -26795.32+s*415.70/length, -3182.45+s*873.99/length, z
        return *eye, *orientation(eye, (-26801.5, -4178.76, 495.2)), 135
    if shot == "tsing":
        return -8606, 7245, 112+18*u, 218, -4.5, 22.5
    if shot == "taio":
        a = math.radians(35)
        pitch = -math.degrees(math.atan(math.tan(math.radians(2))*math.cos(math.radians(1.5))))
        return (-30986.280614054587-4.2*u*math.sin(a),
                -3987.35610379642+4.2*u*math.cos(a), 6.2, 323.5, pitch, 27.04)
    if shot == "tst":
        q = min(u/.92, 1)
        p = q*q*(3-2*q)
        return (489-124*p, 269-238*p, 25.8+17.2*p**3, 192.25+13.43*p,
                2+1.8*p-5*math.sin(math.pi*p)**2, 24)
    raise KeyError(shot)


def errors(delta):
    return dict(zip(FIELDS, map(float, (
        np.linalg.norm(delta[..., :3], axis=-1).max(),
        np.abs((delta[..., 3]+180) % 360-180).max(),
        np.abs(delta[..., 4]).max(), np.abs(delta[..., 5]).max()))))


def exceed(err):
    return any(err[k] > TOL[k] for k in FIELDS)


def pair(left, right):
    """Compare both sampled tracks on their common support without extrapolation."""
    result = {"counts": [len(left), len(right)], "comparable": False}
    if not left or not right:
        return result
    a, b = [np.array([r["u"] for r in rows]) for rows in (left, right)]
    lo, hi = max(a[0], b[0]), min(a[-1], b[-1])
    if hi < lo:
        return result
    grid = np.union1d(a, b)
    grid = grid[(grid >= lo) & (grid <= hi)]
    result.update(u_interval=[float(lo), float(hi)], common_samples=len(np.intersect1d(a, b)),
                  union_samples=len(grid))
    if min(len(a), len(b)) < 3:
        grid = np.intersect1d(a, b)
        if not len(grid):
            return result
        diff = np.array([left[i]["pose"] for i in np.searchsorted(a, grid)]) - np.array(
            [right[i]["pose"] for i in np.searchsorted(b, grid)])
        method = "shared samples only"
    else:
        # Both approved tracks are polynomials of degree <= 2 in u.
        grid = np.union1d(grid, np.linspace(lo, hi, 1001))
        def align(t, samples):
            return make_interp_spline(t, [r["pose"] for r in samples], k=2)(grid)
        diff = align(a, left)-align(b, right)
        method = "quadratic B-spline at both sample grids plus 1001 evenly spaced u, overlap only"
    err = errors(diff)
    result.update(comparable=True, evaluated_u=len(grid), method=method, max_error=err,
                  passed=not exceed(err),
                  full_interval=bool(grid[0] == 0 and grid[-1] == 1))
    return result


def parcels():
    """Reconstruct active inventories via start/end event sweeps, without batch state."""
    with np.load(ROOT/"assets/city/data.npz") as store:
        x, y, ix, kind, start, end, land, est = (
            store[k] for k in ("x", "y", "ix", "kind", "start", "end", "land", "estimated"))
    group = (31*ix.astype(np.int64)+13*kind) % 4
    # First and last integer frame strictly within the animated visibility interval.
    first = np.where(start <= 1945, 1, 1082+np.ceil((start-1945)*400/9).astype(int)+4*group)
    last = np.where(end > 2026, N, 1079+np.floor((end-1945)*400/9).astype(int)-2*group)
    valid = (last >= 1) & (first <= N) & (first <= last)
    early = valid & ((YEAR[first.clip(1, N)] < start) | ((start > 1945) & (start < land)))
    late = valid & (YEAR[last.clip(1, N)] >= end)
    info = dict(rows=len(ix), early_or_before_land=int(early.sum()), late=int(late.sum()),
                suspect_rows=np.flatnonzero(early | late)[:20].tolist())
    counts = {}
    for shot in ("peak", "lion", "tst"):
        keep = np.zeros(len(ix), dtype=bool)
        for u in (0, 1):
            ex, ey, _, heading, _, lens = reference(shot, u)
            if shot == "peak":
                ex, ey = round(ex, 2), round(ey, 3)
            angle = math.radians(heading)
            c, s = math.cos(angle), math.sin(angle)
            along = (x-ex)*s+(y-ey)*c
            across = (x-ex)*c-(y-ey)*s
            keep |= (along > (150 if shot == "tst" else -130)) & (abs(across) < along*20.5/lens+290)
        def sweep(mask):
            ix = keep & valid & mask
            return np.cumsum(np.bincount(first[ix], minlength=N+2)
                             - np.bincount(last[ix]+1, minlength=N+2))
        counts[shot] = {"C_visible": sweep(True), "C_estimates": sweep(est.astype(bool))}
        for k, values, initial, combine in (("C_max_start", start, 0, np.maximum),
                                            ("C_min_end", end, 9999, np.minimum)):
            row = np.full(N+2, initial)
            for val in np.unique(values[keep]):
                mask = sweep(values == val) > 0
                row[mask] = combine(row[mask], val)
            counts[shot][k] = row
    return info, counts


def source_settings():
    path = ROOT/"tools/film/engine.py"
    source = path.read_bytes()
    settings = {}
    for stmt in ast.walk(ast.parse(source)):
        if isinstance(stmt, ast.Assign):
            for target in stmt.targets:
                name = ast.unparse(target)
                if (name.startswith("sc.view_settings.") or name in
                        ("r.fps", "r.fps_base", "r.use_motion_blur", "r.motion_blur_shutter")):
                    settings.setdefault(name.rsplit(".", 1)[1], []).append(ast.literal_eval(stmt.value))
    return dict(file=str(path.relative_to(ROOT)), sha256=sha256(source).hexdigest(), values=settings)


def ranges(values):
    output = []
    for f in values:
        if output and f == output[-1][1]+1:
            output[-1][1] = f
        else:
            output.append([f, f])
    return output


def inspect(directory, partial):
    counts, samples = Counter(), {}
    def anomaly(key, f, detail=None):
        counts[key] += 1
        if counts[key] <= 12:
            samples.setdefault(key, []).append(dict(frame=f, detail=detail))

    inventory, expected = parcels()
    if inventory["early_or_before_land"] or inventory["late"]:
        anomaly("parcel_schedule", None, inventory)
    settings = source_settings()
    intended = dict(exposure=0., gamma=1., look="AgX - Medium High Contrast", view_transform="AgX",
                    fps=60, fps_base=1., use_motion_blur=True, motion_blur_shutter=.5)
    for key, value in intended.items():
        if settings["values"].get(key) != [value]:
            anomaly("source_"+key, None, settings["values"].get(key))
    records = {}
    clips = [[] for _ in CUTS]
    mode, revision = Counter(), Counter()
    city_checks, exposure_count, lamp_count = 0, 0, 0
    digest = sha256()
    for path in sorted(directory.glob("*.json")):
        if not path.stem.isdigit():
            continue
        f = int(path.stem)
        if not 1 <= f <= N or path.name != f"{f:04d}.json":
            anomaly("filename", f, path.name)
            continue
        try:
            raw = path.read_bytes()
            digest.update(path.name.encode()+b"\0"+raw)
            data = json.loads(raw)
            clip = CLIP[f-1]
            shot, a, b = CUTS[clip]
            u = (f-a)/(b-a)
            if (data["frame"], data["shot"]) != (f, shot):
                anomaly("identity", f, [data["frame"], data["shot"]])
            eye, target = (np.array(data[k], dtype=float) for k in ("eye", "target"))
            if eye.shape != (3,) or target.shape != (3,):
                raise ValueError("camera vectors must be XYZ")
            if not np.isfinite([*eye, *target, data["lens"], data["year"], data["u"],
                                data["az"], data["alt"]]).all():
                raise ValueError("non-finite metadata")
            pose = np.array([*eye, *orientation(eye, target), data["lens"]])
            residual = pose-reference(shot, u)
            err = errors(residual)
            if exceed(err):
                anomaly("camera", f, err)
            delta = np.array([data["u"]-u, data["year"]-YEAR[f], data["az"]-AZ[f], data["alt"]-ALT[f]])
            for key, v in zip(["u", "year", "az", "alt"], delta):
                if abs(v) > 1e-8:
                    anomaly(key, f, float(v))
            if int(data["year"]) != int(YEAR[f]):
                anomaly("title_year", f, int(data["year"]))
            if not re.fullmatch("[0-9a-f]{64}", data["sha256"]):
                anomaly("digest_format", f)
            mode[data["mode"]] += 1
            revision[data["revision"]] += 1
            if (data["width"], data["samples"]) != QUALITY.get(data["mode"]) or (
                    data["engine"], data["transform"], data["composite"], data["oidn_gpu"]
                    ) != ("CYCLES", "AgX", "GPU", True) or len(data["gpu"]) != 1 or "H100" not in data["gpu"][0]:
                anomaly("render_settings", f)
            if "exposure" in data:
                exposure_count += 1
                if data["exposure"] != 0.:
                    anomaly("exposure", f)
            if "sun_energy" in data:
                lamp_count += 1
                if not math.isclose(data["sun_energy"], energy(AZ[f], ALT[f]), abs_tol=1e-6):
                    anomaly("lamp_energy", f)
            stats = data["stats"]
            if shot in expected:
                for key, curve in expected[shot].items():
                    if stats.get(key) != int(curve[f]):
                        anomaly(key, f, [stats.get(key), int(curve[f])])
                if stats["C_max_start"] > data["year"]:
                    anomaly("building_early", f, stats["C_max_start"])
                if stats["C_min_end"] <= data["year"]:
                    anomaly("building_expired", f, stats["C_min_end"])
                city_checks += 1
            if clip < 2 and (stats.get("saikung_dolosse", 0) or stats.get("foothill_roadside", 0)):
                anomaly("modern_detail_in_1945", f)
            row = dict(f=f, u=u, pose=pose, residual=residual, target=target, delta=delta,
                       actual=[data["year"], data["az"], data["alt"]])
            records[f] = row
            clips[clip].append(row)
        except (ValueError, TypeError, KeyError, OSError, OverflowError, IndexError) as exc:
            anomaly("malformed", f, str(exc))
    missing = sorted(set(range(1, N+1))-records.keys())
    if not records or (not partial and missing):
        anomaly("coverage", None, len(missing))
    if len(mode) > 1 or len(revision) > 1:
        anomaly("mixed_sources", None)
    if directory.name in QUALITY and set(mode) != {directory.name}:
        anomaly("wrong_mode", None)
    pair_stats = {name: pair(clips[i], clips[j]) for name, i, j in
                  (("saikung", 0, 4), ("lion", 1, 3))}
    for name, result in pair_stats.items():
        if result.get("passed") is False:
            anomaly("pair_"+name, None, result)
    peak = dict(count=len(clips[2]), complete=len(clips[2]) == 4320)
    if clips[2]:
        pos = np.array([x["pose"] for x in clips[2]])
        targets = np.array([x["target"] for x in clips[2]])
        drift = errors(pos-pos[0])
        target_drift = float(np.linalg.norm(targets-targets[0], axis=1).max())
        peak.update(drift=drift, target_drift_m=target_drift)
        if exceed(drift) or target_drift > TOL["position_m"]:
            anomaly("peak_lock", None, peak)
    segment_stats = []
    for (shot, a, b), rows in zip(CUTS, clips):
        item = dict(name=shot, frames=[a,b], count=len(rows))
        segment_stats.append(item)
        if not rows:
            continue
        residuals = np.array([r["residual"] for r in rows])
        adjacent = np.diff([r["f"] for r in rows]) == 1
        item.update(max_error=errors(residuals), adjacent_steps=int(adjacent.sum()))
        if np.any(adjacent):
            item["max_step"] = errors(np.diff([r["pose"] for r in rows], axis=0)[adjacent])
            item["max_step_error"] = errors(np.diff(residuals, axis=0)[adjacent])
            if exceed(item["max_step_error"]):
                anomaly("camera_step", a, item["max_step_error"])
    timeline = {}
    if records:
        fs = np.array(sorted(records))
        actual = np.array([records[f]["actual"] for f in fs])
        diffs = np.array([records[f]["delta"] for f in fs])
        result = dict(zip(["u", "year", "az_deg", "alt_deg"], abs(diffs).max(axis=0).tolist()))
        adj = np.diff(fs) == 1
        cuts = [a for _, a, _ in CUTS[1:] if a in records and a-1 in records]
        lamp = energy(actual[:, 1], actual[:, 2])
        if np.any((actual[:, 2] > .65) & (lamp <= 0)) or np.min(lamp) < 0:
            anomaly("predicted_daylight", None)
        timeline.update(max_error=result, adjacent_steps=int(adj.sum()), cut_steps_ending_at=cuts,
                        title_years=len(set(actual[:, 0].astype(int))),
                        predicted_sun_energy_range=[float(lamp.min()), float(lamp.max())])
        if adj.any():
            steps = np.diff(actual, axis=0)[adj]
            jump = np.diff(diffs[:, 1:], axis=0)[adj]
            indices = fs[1:][adj]
            for i, name in enumerate(["year", "az_deg", "alt_deg"]):
                k = abs(steps[:, i]).argmax()
                timeline[name] = dict(max_step=float(abs(steps[k, i])), ending_at=int(indices[k]),
                                      max_step_error=float(abs(jump[:, i]).max()))
            timeline["predicted_sun_energy_max_step"] = float(abs(np.diff(lamp)[adj]).max())
            # Angular distance on the sky avoids exaggerating azimuth near zenith.
            az, alt = np.radians(actual[:, 1:]).T
            vectors = np.column_stack([np.sin(az)*np.cos(alt), np.cos(az)*np.cos(alt), np.sin(alt)])
            chord = np.linalg.norm(np.diff(vectors, axis=0)[adj], axis=1)
            timeline["solar_arc_max_deg"] = float(np.degrees(2*np.arcsin(np.clip(chord.max()/2, 0, 1))))
            for f in indices[np.max(abs(jump), axis=1) > 1e-8]:
                anomaly("solar_or_year_step", int(f))
    inventory.update(checked_frames=city_checks, early_frames=counts["building_early"],
                     expired_frames=counts["building_expired"])
    return dict(status="FAIL" if counts else ("PARTIAL" if missing else "PASS"),
                directory=str(directory.relative_to(ROOT)), records_sha256=digest.hexdigest(),
                records=len(records), expected=N, missing=len(missing), missing_ranges=ranges(missing),
                mode=mode, revision=revision, tolerances=TOL, timing_tolerance=1e-8,
                segments=segment_stats, normalized_pairs=pair_stats, peak_lock=peak,
                timeline=timeline, city=inventory, source_settings=settings,
                exposure_records=exposure_count, sun_energy_records=lamp_count,
                evidence_limits=[
                    "Only JSON records, current engine source and parcel metadata checked. No image reads or PNG digest verification.",
                    "Eye, target and lens are recorded camera parameters, not evaluated Blender transforms.",
                    "Exposure and gamma assignments are source-only unless separately recorded. Solar energy is predicted from recorded angles.",
                    "City checks cover ordinary parcels in peak, lion and tst. Aggregate counts cannot prove individual landmark visibility, occlusion or pixels.",
                    "Missing frames do not contribute to step or pair metrics. PARTIAL is not full film clearance."],
                anomaly_counts=counts, anomaly_examples=samples)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--partial", action="store_true", help="Allow gaps in the render sequence")
    args = parser.parse_args()
    directory = args.directory.resolve()
    if not directory.is_relative_to(ROOT) or not directory.is_dir():
        parser.error("expected an existing project directory")
    result = inspect(directory, args.partial)
    output = json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False)+"\n"
    target = HERE/"summary.json"
    temporary = target.with_suffix(".tmp")
    temporary.write_text(output)
    temporary.replace(target)
    print(json.dumps({k: result[k] for k in ("status", "directory", "records", "missing",
          "normalized_pairs", "peak_lock", "timeline", "city", "anomaly_counts")}, ensure_ascii=False))
    return int(result["status"] == "FAIL")


if __name__ == "__main__":
    sys.exit(main())
