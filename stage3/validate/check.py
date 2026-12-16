"""Read-only preview audit. Only sidecars, code and non-image model data are read."""
import argparse
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT/"stage2/preview"
sys.path.insert(0, str(ROOT/"stage2/replay"))
import inspect_pairs as pairs
import inspect_evolution as evolution


class Record:
    def __init__(self, path):
        self.name, self.stem = path.name, path.stem
        self.data = path.read_bytes()

    def read_bytes(self):
        return self.data

    def __lt__(self, other):
        return self.name<other.name


class Snapshot:
    """Freeze the file list and contents once, even while another process renders."""
    def __init__(self, path):
        self.path, self.name = path, "preview"
        self.entries = [Record(p) for p in sorted(path.glob("*.json")) if p.stem.isdigit()]

    def glob(self, pattern):
        return self.entries

    def relative_to(self, root):
        return self.path.relative_to(root)


def definition(path, name):
    for node in ast.parse((ROOT/path).read_text()).body:
        if isinstance(node, ast.FunctionDef) and node.name==name:
            return ast.dump(node)
        if isinstance(node,ast.Assign) and ast.unparse(node.targets[0])==name:
            return ast.dump(node.value)


def source_checks(available):
    """Check the geometry path and the intended paint curve independently of pixels."""
    stable = {}
    for name in ("VIEWS","field","schedule","motion"):
        old = definition("stage2/urban/film.py", name)
        stable[name] = bool(old and old==definition("stage3/urban/film.py", name))
    src = (ROOT/"stage3/landmarks/film.py").read_text()
    tree = ast.parse(src)
    imports = {n.name for statement in tree.body if isinstance(statement,ast.ImportFrom)
               and statement.module=="stage2.landmarks.film" for n in statement.names}
    stable["geometry_imports"] = {"collect","fraction","dates","ROWS","make_mesh"} <= imports
    attrs = {ast.unparse(n.targets[0]):ast.literal_eval(n.value) for n in tree.body
             if isinstance(n,ast.Assign) and ast.unparse(n.targets[0]) in ("REPAINT","DURATION")}
    expected = {"central_mandarin":2006, "kowloon_art":2019}
    compact = re.sub(r"\s+","",ast.unparse(tree))
    checks = {term:term in compact for term in (
        "first=peakframe(year)", "last=first+DURATION", "point.interpolation='BEZIER'",
        "point.handle_left=(x-DURATION/3,y)", "point.handle_right=(x+DURATION/3,y)",
        "curve.extrapolation='CONSTANT'", "finish(ctx,key,year,old,new)")}
    curves = {}
    for key,y in expected.items():
        start = 1081+((y-1945)*400+8)//9
        t = [j/60 for j in range(61)]
        w = [u*u*(3-2*u) for u in t]
        curves[key] = dict(start=start,end=start+60,year=y,
            sample_frames_present=sum(f in available for f in range(start,start+61)),
            max_weight_step=max(b-a for a,b in zip(w,w[1:])),midpoint=w[30])
    return dict(urban_and_landmark_contract=stable,paint_constants=attrs,paint_checks=checks,
                predicted_curves=curves, paint_contract_ok=all(checks.values()) and
                attrs.get("DURATION")==60 and attrs.get("REPAINT")==expected,
                source_hashes={site:sha256(p.read_bytes()).hexdigest()
                    for site in ("urban","streets","cladding","landmarks","saikung","lion")
                    if (p:=ROOT/f"stage3/{site}/film.py").is_file()})


def check_records(snapshot, reuse):
    failures = Counter()
    examples = {}
    releases, titles, versions = Counter(), {}, Counter()
    comparisons = Counter()
    changes = {}
    counters = {}
    coverage = set()
    def fail(name, f):
        failures[name]+=1
        if failures[name]<=10:
            examples.setdefault(name,[]).append(f)
    for rec in snapshot.entries:
        f = int(rec.stem)
        if not 1<=f<=8160:
            fail("out_of_range",f)
            continue
        try:
            d = json.loads(rec.data)
            old = json.loads((BASE/rec.name).read_bytes())
            if old["revision"]!=3 or old["frame"]!=f or old["mode"]!="preview":
                fail("baseline",f)
            reused = reuse and f>=5941
            if d["revision"]!=(3 if reused else 4) or d["mode"]!="preview":
                fail("revision_or_mode",f)
            versions[str(d["revision"])]+=1
            if reused:
                if d["sha256"]!=old["sha256"]:
                    fail("reuse_digest",f)
                else:
                    comparisons["matching_reuse_digests"]+=1
                if d!=old:
                    fail("reuse_record_changed",f)
                else:
                    comparisons["unchanged_sidecars"]+=1
            else:
                expected = dict(height=540,fps=60,shutter=.5,exposure=0,
                    denoiser="OPENIMAGEDENOISE",look="AgX - Medium High Contrast",depth="8",seed=1945)
                if any(d.get(k)!=v for k,v in expected.items()):
                    fail("revision4_settings",f)
                raw = {k:v for k,v in d.items() if k!="record_sha256"}
                tag = sha256(json.dumps(raw,sort_keys=True,allow_nan=False).encode()).hexdigest()
                if tag!=d.get("record_sha256"):
                    fail("record_seal",f)
                for k in ("release","label_sha256"):
                    if not re.fullmatch("[a-f0-9]{64}",str(d.get(k,""))):
                        fail(k,f)
                releases[d.get("release","missing")]+=1
                title = d["shot"], int(d["year"])
                if titles.setdefault(title,d.get("label_sha256"))!=d.get("label_sha256"):
                    fail("title_drift",f)
                comparisons["new_records"]+=1
                if d["sha256"]==old["sha256"]:
                    comparisons["same_digest_new_frames"]+=1
            for k in ("shot","frame","year","az","alt","eye","target","lens","u"):
                if d[k]!=old[k]:
                    fail("changed_"+k,f)
            stats, previous = d["stats"],old["stats"]
            for k in ("C_visible","C_estimates","C_max_start","C_min_end","C_batch_parcels",
                      "Landmarks","coast_animated","understorey","park","crowns"):
                if stats.get(k)!=previous.get(k):
                    fail("changed_"+k,f)
            if not reused:
                shot, start, _ = pairs.CUTS[pairs.CLIP[f-1]]
                name = f"{start:04}_{shot}"
                group = changes.setdefault(name,dict(frames=0,changed_fields=Counter(), added_fields=Counter()))
                group["frames"]+=1
                group["changed_fields"].update(k for k in stats.keys() & previous.keys() if stats[k]!=previous[k])
                group["added_fields"].update(stats.keys()-previous.keys())
                evidence = counters.setdefault(name, {})
                for key in ("C_fronts","C_risers","C_awnings","C_trays","C_parapets","C_bays",
                            "C_ac","C_grilles","C_tanks","C_faces","lion_tor","lion_blocks",
                            "lion_benches","saikung_shafts","saikung_scree","saikung_dolosse"):
                    if key in stats:
                        value = stats[key]
                        item = evidence.setdefault(key,dict(frames=0,min=value,max=value))
                        item.update(frames=item["frames"]+1,min=min(item["min"],value),max=max(item["max"],value))
                if shot=="peak":
                    if stats.get("street_mask"):
                        comparisons["peak_street_mask_registered"]+=1
                        if d["year"]==1945:
                            comparisons["peak_1945_street_mask_registered"]+=1
                    if stats.get("C_fronts",0)>0:
                        comparisons["peak_with_facade_geometry"]+=1
                    if stats.get("C_faces",0)>previous.get("C_faces",0):
                        comparisons["peak_more_faces"]+=1
                if shot=="saikung" and f>=5461 and not stats.get("saikung_dolosse",0):
                    fail("missing_modern_dolosse",f)
            coverage.add(f)
        except (OSError, KeyError, ValueError, TypeError, OverflowError) as exc:
            fail("record_or_baseline_"+type(exc).__name__,f)
    if len(releases)>1:
        fail("mixed_revision4_release",None)
    return dict(errors=failures, examples=examples, revisions=versions, releases=releases,
                title_groups=len(titles), comparison=comparisons, changed_stats=changes,
                geometry_counts=counters),coverage


def audit(directory, partial, reuse):
    snap = Snapshot(directory)
    comparison, fs = check_records(snap,reuse)
    if not fs:
        raise ValueError("没有可与 stage2/preview 比对的有效预览记录")
    primary = pairs.inspect(snap,partial)
    if reuse and set(primary["revision"])=={3,4} and not comparison["errors"]["revision_or_mode"]:
        # Only this explicitly authorized split is admissible. Every record was checked above.
        primary["anomaly_counts"].pop("mixed_sources",None)
        primary["anomaly_examples"].pop("mixed_sources",None)
        if not primary["anomaly_counts"]:
            primary["status"]="PARTIAL" if primary["missing"] else "PASS"
    peak = evolution.inspect_preview(snap,partial) if any(721<=f<=5040 for f in fs) else None
    if peak:
        # The earlier audit names the two repaint years 'coating_switches'. Here they
        # are the start dates of new curves. Other geometry still uses the same collector.
        details = peak["landmarks"]
        details["repaint_start_years"] = details.pop("coating_switches")
        for components in details["changes"].values():
            for item in components:
                item["repaint_start_years"] = item.pop("coating_switch_years")
        peak["limitations"][-1]="Outer margin parcels and pier centres are listed separately. Paint is checked by source only."
    src = source_checks(fs)
    errors = []
    if not all(src["urban_and_landmark_contract"].values()):
        errors.append("model contract changed, recheck inherited scheduling assumptions")
    if not src["paint_contract_ok"]:
        errors.append("paint source contract")
    if primary["status"]=="FAIL":
        errors.append("camera, year, sun or inventory")
    if comparison["errors"]:
        errors.append("metadata revision or baseline mismatch")
    if peak and peak["status"]=="FAIL":
        errors.append("peak evolution")
    status = "FAIL" if errors else "PARTIAL" if primary["missing"] else "PASS"
    return dict(status=status,errors=errors,reuse= reuse,camera=primary,peak=peak,
                v4=comparison,source=src,limitations=[
                    "JSON records and non-image model data only. No image bytes, pixel tests or GPU readings.",
                    "Revision 3 hashes are compared with the original sidecars. Revision 4 seals are recomputed.",
                    "Paint curves are inferred from source and frame dates. No Blender curve or pixel evaluation.",
                    "Additional detail counts do not establish visual fixes for F-12 through F-15. F-17 needs benchmark telemetry."])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",nargs="?",default="stage3/v4/preview",type=Path)
    p.add_argument("--reuse",action="store_true",help="Require original revision 3 sidecars for frames 5941–8160")
    p.add_argument("--partial",action="store_true",help="Permit missing frames only")
    a = p.parse_args()
    path = a.directory.resolve()
    if not path.is_relative_to(ROOT) or not path.is_dir():
        p.error("请提供已有的预览目录")
    try:
        report = audit(path,a.partial,a.reuse)
    except (OSError,ValueError) as exc:
        p.error(str(exc))
    tmp = HERE/"summary.tmp"
    tmp.write_text(json.dumps(report,ensure_ascii=False,allow_nan=False,indent=2)+"\n")
    tmp.replace(HERE/"summary.json")
    print(report["status"], report["errors"], report["camera"]["records"],"frames",
          report["camera"]["anomaly_counts"],report["v4"]["errors"],report["v4"]["comparison"])
    return int(bool(report["errors"]))


if __name__=="__main__":
    sys.exit(main())
