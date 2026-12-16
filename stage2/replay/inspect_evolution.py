"""Second, CPU-only replay of the peak sequence. No bpy, images or rendering.

Run .venv/bin/python -B stage2/replay/inspect_evolution.py stage2/preview [--partial].
Output is separate from the camera checks. See EVOLUTION.md for the audit scope.
"""
from pathlib import Path
from types import SimpleNamespace
import argparse
import ast
import csv
import hashlib
import inspect
import json
import math
import sys
import numpy as np

from inspect_pairs import HERE, ROOT, YEAR, ranges, reference

sys.path.insert(0, str(ROOT))
from tools.film import timing
from stage2.coast import film as coast
from assets.kaitak import model as kt
from shots.tst import model as tst
from assets.central import model as central
from assets.kowloon import model as kowloon
from assets.east import model as east

F = np.arange(721, 5041)
Y = YEAR[F]
SEA = 1.25


def subset(path, names, **inputs):
    """Load only named computational definitions. Never import Blender or a rendering entry point."""
    path = ROOT / path
    tree = ast.parse(path.read_text())
    def keep(node):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            return node.name in names
        return isinstance(node, ast.Assign) and len(node.targets) == 1 and ast.unparse(node.targets[0]) in names
    tree.body = [n for n in tree.body if keep(n)]
    scope = dict(ROOT=ROOT, math=math, np=np, csv=csv, json=json, **inputs)
    exec(compile(tree, str(path), "exec"), scope)
    return SimpleNamespace(**scope)


class Vec(np.ndarray):
    """Cylinder face counting and matching only. Axial rotation may differ from Blender."""
    def __new__(cls, coords):
        return np.asarray(coords, dtype=float).view(cls)

    @property
    def length(self):
        return math.sqrt(self @ self)

    def normalize(self):
        self /= self.length

    def normalized(self):
        return self / self.length

    def orthogonal(self):
        x, y, z = self
        return Vec((-y, x, 0)) if abs(z) < .9 else Vec((0, -z, y))

    def cross(self, other):
        x, y, z = self
        a, b, c = other
        return Vec((y*c-z*b, z*a-x*c, x*b-y*a))


geom = subset("tools/film/geometry.py", {"Context", "BOX"}, Vector=Vec,
              shot=timing.shot, SHOTS=timing.SHOTS, solar=timing.solar, frame_year=timing.frame_year)


def context():
    ctx = geom.Context(721, begin=721, end=5040, preview=True)
    x, y, z, az, pitch, lens = reference("peak", 0)
    ctx.eye, ctx.lens = (x, y, z), lens
    ctx.target = (x+4300*math.sin(math.radians(az)), y+4300*math.cos(math.radians(az)),
                  z+4300*math.tan(math.radians(pitch)))
    return ctx


def smooth(t):
    t = np.clip(t, 0., 1.)
    return t*t*(3.-2.*t)


def trees():
    """Follow the real CPU scatter and callbacks, intercepting only the mesh/colour sinks."""
    ctx = context()
    eye = np.asarray(ctx.eye)
    d = np.asarray(ctx.target)-eye
    d /= np.linalg.norm(d)
    side = np.cross(d, [0., 0., 1.])
    side /= np.linalg.norm(side)
    basis = np.stack([side, np.cross(side, d), d]).T
    keys, colours, bound = [], [], {}
    checksum = hashlib.sha256()

    def palette(ctx):
        socket = SimpleNamespace(default_value=None)
        colours.append(socket)
        return None, socket

    def bind(grove, mat, roots, ratio, name):
        vertices, faces, index, _, _ = (np.concatenate(a) for a in zip(*grove.chunks))
        origin = roots[index]
        start = origin + (vertices-origin)*ratio[index, None]
        endpoints = []
        for xyz in (start, vertices):
            world = np.ascontiguousarray(xyz, np.float32)
            checksum.update(world.tobytes())
            endpoints.append((world-eye) @ basis)
        a, b = endpoints
        # For (a + t*(b-a)) projected through z, the derivative numerator is constant.
        # Minimum endpoint depth bounds the denominator over the entire segment.
        depth = np.minimum(a[:, 2], b[:, 2])
        assert depth.min() > 0
        numer = b[:, :2]*a[:, 2:3]-a[:, :2]*b[:, 2:3]
        speed = np.linalg.norm(numer, axis=1)*ctx.lens*(960/36)/depth**2
        bound[name] = float(speed.max())
        key = SimpleNamespace(name=name, value=None)
        keys.append(key)
        return key, len(faces)

    defs = {"PERIODS", "UP", "progress", "elevation", "projection", "sites",
            "flat", "split", "Grove", "understorey"}
    tr = subset("stage2/trees/film.py", defs, palette=palette)
    tr.Grove.bind = bind
    park = subset("stage2/trees/park.py", {"planting", "clearance", "build"},
                  **{k: getattr(tr, k) for k in ("Grove", "projection", "elevation", "progress", "flat", "UP")},
                  palette=palette)
    forest = tr.understorey(ctx)
    park.build(ctx)
    periods = [pair for _, pair in forest]+[(1945., 1970.), (1948., 1994.), (1945., 1970.)]
    measurements = []
    for f, year in zip(F, Y):
        ctx.year, ctx.frame = year, int(f)
        for update in ctx.callbacks:
            update(ctx)
        measurements.append([k.value for k in keys]+[c.default_value for c in colours])
    observed = np.array(measurements)
    ideal = np.column_stack([smooth((Y-a)/(b-a)) for a,b in periods])
    ideal[:, -1] = .44+.56*ideal[:, -1]
    differences = np.diff(observed, axis=0)
    max_step = np.max(abs(differences), axis=0)
    limits = [bound[k.name]*s for k,s in zip(keys, max_step)]
    result = dict(stats=ctx.stats, endpoint_vertices_sha256=checksum.hexdigest(),
                  geometry_channels=len(keys), tint_channels=len(colours), frames=len(F),
                  max_formula_error=float(abs(observed-ideal).max()),
                  decreasing_steps=int((differences < 0).sum()),
                  changed_during_holds=int(np.count_nonzero(differences[np.diff(Y)==0])),
                  peak_near_key_step=float(max_step[:len(forest)].max()),
                  max_colour_step=float(max_step[-2:].max()),
                  max_near_vertex_step_bound_px_960=float(max(limits[:-1])),
                  max_near_vertex_step_bound_px_3840=float(4*max(limits[:-1])),
                  max_park_vertex_step_bound_px_960=float(limits[-1]))
    return result


def reclaim():
    """Recompute the terrain inputs and independently evaluate the animated node equations."""
    ctx = context()
    axis = subset("tools/film/landscape.py", {"axis"}).axis
    # A Python scalar retains the float32 terrain axis with both NumPy 1 and 2.
    # In NumPy 2, promoting the grid to float64 moves one point across a grid tie.
    x = axis(float(ctx.eye[0]), -35000, 28750, 6)
    y = axis(float(ctx.eye[1]), -17000, 31000, 6)
    assert x.dtype == y.dtype == np.float32
    X, Yg = np.meshgrid(x, y)
    with np.load(ROOT/"assets/terrain/dem.npz") as dem:
        z = dem["z"]
    land = np.load(ROOT/"assets/city/land.npy", mmap_mode="r")
    u, v = (X+35000)/10, (Yg+17000)/10
    water = land[np.rint(v).astype(int), np.rint(u).astype(int)] == 0
    i, j = np.minimum(u.astype(int), 6374), np.minimum(v.astype(int), 4799)
    p, q = (u-i).astype("f"), (v-j).astype("f")
    base = (1-q)*((1-p)*z[j, i]+p*z[j, i+1])+q*((1-p)*z[j+1, i]+p*z[j+1, i+1])
    ground, bind = coast.prepare(ctx, X, Yg, base, water, [kt, tst])
    state = inspect.getclosurevars(bind).nonlocals
    date, moving, slots = state["arrival"], state["animated"], state["slots"]

    def sample(cx, cy, frames):
        i, j = x.searchsorted(cx)-1, y.searchsorted(cy)-1
        assert ((i>=0)&(j>=0)&(i+1<len(x))&(j+1<len(y))).all()
        u, v = (cx-x[i])/(x[i+1]-x[i]), (cy-y[j])/(y[j+1]-y[j])
        corners = (j*len(x)+i)[:, None]+np.array([0, 1, len(x), len(x)+1])
        t = YEAR[frames, None]
        arrival = date.ravel()[corners].astype(float)
        initial = ground.ravel()[corners].astype(float)
        height = initial.copy()
        for slot in slots:
            e = slot[corners]
            height += e[:, :, 1]*smooth(1+(t-e[:, :, 0])/coast.LEVEL)
        age = t-arrival
        height -= np.maximum(height-6.5, 0)*(arrival>1945)*(1-smooth(age/1.85))
        height = coast.BED+(height-coast.BED)*smooth(1+age/coast.FILL)
        height = np.where(moving.ravel()[corners], height, initial)
        # Each of Blender's two triangulations interpolates three vertex heights.
        a, b, c, d = height.T
        one = np.where(u>v, (1-u)*a+(u-v)*b+v*d, (1-v)*a+(v-u)*c+u*d)
        two = np.where(u+v<1, (1-u-v)*a+u*b+v*c, (1-v)*b+(1-u)*c+(u+v-1)*d)
        return np.minimum(one, two), np.maximum(one, two)

    dynamic = date[moving & (date>1945) & (date<=2026)]
    events = [dict(year=int(y), filled=int((dynamic<=y).sum())) for y in
              (1945, 1955, 1965, 1975, 1985, 1995, 2005, 2015, 2026)]
    result = dict(stats=ctx.stats, fill_duration_frames=coast.FILL*400/9,
                  level_duration_frames=coast.LEVEL*400/9,
                  fill_vertices=len(dynamic), settled_vertices_by_calendar_year=events)
    return result, sample


def project_risk(k, ix):
    """Envelope of the unshrunk plan at ground and roof. Scale in from the outer corners."""
    ctx = context()
    direction = np.subtract(ctx.target, ctx.eye)
    direction /= np.linalg.norm(direction)
    right = np.cross(direction, [0,0,1])
    right /= np.linalg.norm(right)
    with np.load(ROOT/"assets/city/data.npz") as d:
        a,b = d["offset"][ix:ix+2]
        corners = d["xy"][a:b]
        roof = d["z"][k]+d["h"][k]
        points = np.vstack([np.column_stack([corners, np.full(len(corners), z)]) for z in (SEA, roof)])
        v = points-ctx.eye
        px = 480+ctx.lens*(960/36)*(v@right)/(v@direction)
        return dict(row=int(k), footprint=int(ix), HK80_m=[835000+float(d["x"][k]),817000+float(d["y"][k])],
                    start=int(d["start"][k]), x_px_960=[float(px.min()),float(px.max())],
                    outside_horizontal_screen=bool(px.min()>960 or px.max()<0))


def counts(values):
    return dict(minimum=int(values.min()), median=float(np.median(values)), maximum=int(values.max()))


def urban(sample):
    with np.load(ROOT/"assets/city/data.npz") as data:
        x, y, start, end, land, ix, kind = (data[k] for k in ("x","y","start","end","land","ix","kind"))
    ex, ey, _, az, _, lens = reference("peak", 0)
    c, s = math.cos(math.radians(az)), math.sin(math.radians(az))
    ahead = (x-round(ex,2))*s+(y-round(ey,3))*c
    cross = abs((x-round(ex,2))*c-(y-round(ey,3))*s)
    field = (ahead > -130) & (cross < ahead*20.5/lens+290)
    protected = (ahead>0) & (cross < .72*ahead)
    cohort = (ix*31+kind*13)%4
    up = np.where(start<=1945, -10000, 1081+np.ceil((start-1945)*400/9).astype(int)+4*cohort)
    down = np.where(end>2026, 400000, 1080+np.floor((end-1945)*400/9).astype(int)-2*cohort)
    room = (down-up)*44//100
    rise = np.minimum(room, 54+4*cohort)
    fall = down-np.maximum(down-np.minimum(room, 63-3*cohort), 1081)
    actual = subset("stage2/urban/film.py", {"schedule"}).schedule(locals())
    check = np.column_stack((up, up+rise, down-fall, down))
    mask = field & (up<5040) & (down>721)
    normal = mask & (start>1945)
    gone = mask & (end<=2026)
    first = np.maximum(721, up)
    # f == up is still submerged. Check one frame before the first positive movement.
    low, high = sample(x, y, first)
    # Deliberately test the preceding calendar year and frame as separate margins.
    previous, _ = sample(x, y, np.maximum(721, first-1))
    prior_year, _ = sample(x, y, np.maximum(721, first-45))
    def report(filter):
        at_risk = filter & (low<SEA)
        return dict(rows=int(filter.sum()), below_on_either_split=int(at_risk.sum()),
                    below_on_both_splits=int((filter & (high<SEA)).sum()),
                    min_mpd=float(low[filter].min()),
                    sample_row_indices=np.flatnonzero(at_risk)[:15].tolist())
    risk_details = [project_risk(k, ix[k]) for k in np.flatnonzero(mask & (low<SEA))[:20]]
    result = dict(all_schedules=len(ix), schedule_disagreements=int((check!=actual).any(axis=1).sum()),
                  late_land_dates=int(((start>1945)&(start<land)).sum()),
                  peak_rising=int(normal.sum()), peak_retracting=int(gone.sum()),
                  rise_frames=counts(rise[normal]), fall_frames=counts(fall[gone]),
                  last_rise_complete=int((up+rise)[normal].max()),
                  protected=report(mask & protected), protected_postwar=report(normal & protected),
                  postwar_protected_just_below_one_extra_frame_earlier=int((normal & protected & (previous<SEA)).sum()),
                  postwar_protected_below_45_frames_earlier=int((normal & protected & (prior_year<SEA)).sum()),
                  outer_culling_margin=report(mask & ~protected), water_risk_details=risk_details)
    return result


def landmarks(sample):
    lm = subset("stage2/landmarks/film.py", {"ZONES","ROWS","dates","fraction","Collector","CHANGES",
                "ENTRIES","REVISIONS","regroup","components","collect"}, Context=geom.Context,
                frame_year=timing.frame_year, peakframe=timing.peakframe,
                central=central, kowloon=kowloon, east=east)
    for zone in lm.ZONES:
        with (ROOT/f"assets/{zone}/rows.csv").open(encoding="utf-8") as source:
            for row in csv.DictReader(source):
                lm.ROWS[row["id"]] = row
    ctx = context()
    batches = {a: 0 for a in range(721, 5041, 180)}
    changes, active, revisions = {}, set(), []
    bad, plans = [], {}
    coating = set()
    for key, start, end, base, groups in lm.collect(ctx):
        active.add(key)
        nfaces = sum(len(f) for _, f in groups.values())
        for a in batches:
            if start <= YEAR[a+179] and end > YEAR[a]:
                batches[a] += nfaces
        born, removed = lm.dates(lm.ROWS[key])
        if start<born or end>removed or start>=end:
            bad.append([key, start, end, "outside registry dates"])
        if (start, end) not in plans:
            z = np.array([lm.fraction(int(f), start, end) for f in F])
            first = np.searchsorted(Y, start)+721 if start>1945 else -100000
            last = np.searchsorted(Y, end)+721 if end<=2026 else 100000
            expected = smooth(np.minimum(F-first, last-F)/60)
            if np.max(abs(z-expected)) > 1e-8:
                bad.append([key, start, end, "rise or retraction disagrees with calendar"])
            plans[(start, end)] = dict(max_step=float(abs(np.diff(z)).max()),
                                       peak=float(z.max()), rising=bool(start>1945),
                                       falling=bool(end<=2026))
        if key in lm.REVISIONS:
            treatments = sorted(set(mat[2] for mat in groups if isinstance(mat, tuple)))
            coating.update((key, year) for year in treatments)
            changes.setdefault(key, []).append(dict(start=start, end=end, pivot=base, faces=nfaces,
                                                      coating_switch_years=treatments))
            if start!=born or end!=removed:
                revisions.append((key, start, end))
    registry = sorted(active)
    points = [ctx.xy(float(lm.ROWS[k]["lon"]), float(lm.ROWS[k]["lat"])) for k in registry]
    start = np.array([lm.dates(lm.ROWS[k])[0] for k in registry])
    frames = np.searchsorted(Y, start)+721
    low, high = sample(*np.asarray(points).T, frames)
    risks = [dict(id=k, grade=lm.ROWS[k]["grade"], name=lm.ROWS[k]["name"],
                  year=float(start[i]), frame=int(frames[i]), min_mpd=float(low[i]), max_mpd=float(high[i]))
             for i,k in enumerate(registry) if low[i]<SEA]
    result = dict(active_ids=len(active), rows_not_collected=sorted(lm.ROWS.keys()-active),
                  revised_ids=len(changes), differently_timed_components=len(revisions),
                  distinct_intervals=len(plans), intervals_rising=sum(p["rising"] for p in plans.values()),
                  intervals_retracting=sum(p["falling"] for p in plans.values()),
                  max_step=max(p["max_step"] for p in plans.values()), bad_schedules=bad,
                  changes=changes, coating_switches=sorted(coating), registry_point_water_risks=risks)
    return result, batches


def inspect_preview(directory, partial):
    forest = trees()
    shore, sample = reclaim()
    inventory = urban(sample)
    monuments, batches = landmarks(sample)
    errors = []
    if (forest["max_formula_error"]>1e-8 or forest["decreasing_steps"] or forest["changed_during_holds"]):
        errors.append("tree timing")
    if (inventory["schedule_disagreements"] or inventory["late_land_dates"]
            or inventory["protected"]["below_on_either_split"]):
        errors.append("parcel dates or protected centre")
    if monuments["bad_schedules"] or monuments["rows_not_collected"]:
        errors.append("landmark timing")
    if any(r["grade"]=="A" for r in monuments["registry_point_water_risks"]):
        errors.append("A-grade registry point below sea")
    by_group = {a: dict(faces=faces, checked=0) for a,faces in batches.items()}
    names = {**forest["stats"], **shore["stats"]}
    bad_frames = {}
    years = {}
    hash_input = hashlib.sha256()
    revisions = set()
    for path in sorted(directory.glob("[0-9][0-9][0-9][0-9].json")):
        f = int(path.stem)
        if not 721<=f<=5040:
            continue
        batch = 721+180*((f-721)//180)
        try:
            raw = path.read_bytes()
            hash_input.update(path.name.encode()+b"\0"+raw)
            d = json.loads(raw)
            stats = d["stats"]
            year = float(d["year"])
            expected = dict(names, Landmarks=batches[batch])
            bad = [k for k,v in expected.items() if stats.get(k)!=v]
            if d["shot"]!="peak" or d["frame"]!=f or not abs(year-YEAR[f])<=1e-8:
                bad.append("identity/year")
            if directory.name=="preview" and (d["mode"]!="preview" or d["width"]!=960):
                bad.append("mode/width")
            revisions.add(d["revision"])
            if bad:
                bad_frames[f] = bad
            else:
                years[f] = year
                by_group[batch]["checked"] += 1
        except (TypeError, KeyError, OSError, ValueError) as exc:
            bad_frames[f] = [str(exc)]
    missing = sorted(set(F.tolist())-years.keys()-bad_frames.keys())
    if not years or (not partial and missing):
        errors.append("coverage")
    if len(revisions)>1:
        errors.append("mixed revisions")
    if bad_frames:
        errors.append("metadata disagrees with replay")
    fs = np.array(sorted(years), dtype=int)
    metadata = dict(directory=str(directory.relative_to(ROOT)), revisions=sorted(revisions),
                    peak_records_sha256=hash_input.hexdigest(), matched=len(years), missing=len(missing),
                    expected=len(F), missing_ranges=ranges(missing), mismatches=len(bad_frames),
                    mismatch_examples=dict(list(bad_frames.items())[:12]),
                    adjacent_pairs=int((np.diff(fs)==1).sum()),
                    verified_group_boundaries=sum(a in years and a-1 in years for a in batches),
                    batches_with_data=sum(v["checked"]>0 for v in by_group.values()),
                    batches_by_first_frame=by_group)
    files = ["tools/film/"+name+".py" for name in ("engine","geometry","landscape","timing")]
    files += ["stage2/"+name+"/film.py" for name in ("coast","landmarks","trees","urban")]
    files += ["stage2/trees/park.py", "assets/kaitak/model.py","shots/tst/model.py",
              "stage2/coast/arrival.npz","assets/city/data.npz"]
    files += [f"assets/{name}/{item}" for name in ("central","east","kowloon") for item in ("rows.csv","model.py")]
    digests = {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in files}
    return dict(status="FAIL" if errors else ("PARTIAL" if missing else "CONSISTENT"),
                errors=errors, metadata=metadata, forest=forest, coast=shore, urban=inventory,
                landmarks=monuments, selected_source_sha256=digests,
                limitations=[
                    "JSON records verify year, tree, coast and batch face counts only.",
                    "Model callbacks and analytical interpolation are replayed on CPU, without evaluating Blender or reading rendered images.",
                    "Ground checks sample parcel centres or registered points, not all corners, occlusions, shadows or wave heights.",
                    "Outer culling margin risks, working piers and instantaneous coating changes are reported separately."])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--partial",action="store_true")
    args = parser.parse_args()
    directory = args.directory.resolve()
    if not directory.is_relative_to(ROOT) or not directory.is_dir():
        parser.error("expected an existing project directory")
    result = inspect_preview(directory,args.partial)
    temp = HERE/"evolution.tmp"
    temp.write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+"\n")
    temp.replace(HERE/"evolution.json")
    print(result["status"],result["errors"],result["metadata"])
    print("trees",result["forest"])
    print("urban",result["urban"])
    print("landmarks", {k:v for k,v in result["landmarks"].items() if k!="changes"})
    return int(bool(result["errors"]))


if __name__=="__main__":
    sys.exit(main())
