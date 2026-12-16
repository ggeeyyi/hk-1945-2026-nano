"""Exercise full-length and failure paths with in-memory metadata only."""
from pathlib import Path
import json
import math
import sys
from unittest.mock import patch

import inspect_pairs as audit

sys.path.insert(0, str(audit.ROOT))
from tools.film import timing  # Use producer only as test input, never as oracle.


def exercise():
    folder = audit.HERE / "mock" / "preview"
    parcels = audit.parcels()
    inputs = {}
    sample = json.loads((audit.ROOT / "stage2/test02/0001.json").read_text())
    sample.update(mode="preview", width=960, samples=4, revision=3, exposure=0.)
    for f in range(1, audit.N+1):
        shot, u, _ = timing.shot(f)
        az, alt = timing.solar(f)
        x,y,z,beta,pitch,lens = audit.reference(shot,u)
        target = [x+100*math.sin(math.radians(beta)), y+100*math.cos(math.radians(beta)),
                  z+100*math.tan(math.radians(pitch))]
        stats = {k: int(series[f]) for k, series in parcels[1].get(shot, {}).items()}
        inputs[folder/f"{f:04}.json"] = dict(sample, frame=f, shot=shot, u=u, year=timing.frame_year(f),
                                             az=az, alt=alt, eye=[x,y,z], target=target, lens=lens, stats=stats)
    original = Path.read_bytes
    def read(path):
        if path.parent == folder:
            return json.dumps(inputs[path]).encode()
        return original(path)
    with patch.object(Path, "glob", return_value=inputs.keys()), patch.object(
            Path, "read_bytes", read), patch.object(audit, "parcels", return_value=parcels):
        result = audit.inspect(folder, False)
        assert result["status"] == "PASS", result["anomaly_examples"]
        assert result["timeline"]["adjacent_steps"] == 8159
        assert result["timeline"]["title_years"] == 82
        assert result["peak_lock"]["complete"]
        assert all(p["passed"] for p in result["normalized_pairs"].values())
        print("Synthetic full-length metadata passed. No image data used.")
        del inputs[folder/"6841.json"]
        assert audit.inspect(folder, False)["status"] == "FAIL"
        assert audit.inspect(folder, True)["status"] == "PARTIAL"
        inputs[folder/"5465.json"]["eye"][2] += .1
        inputs[folder/"0541.json"]["lens"] += .1
        inputs[folder/"2881.json"]["target"][0] += 1
        inputs[folder/"2882.json"]["az"] -= 1
        inputs[folder/"2883.json"]["year"] += 1
        inputs[folder/"2884.json"]["stats"]["C_max_start"] = 2026
        inputs[folder/"2885.json"]["exposure"] = 2.
        bad = audit.inspect(folder, True)
        assert bad["status"] == "FAIL"
        assert {"pair_saikung", "pair_lion", "peak_lock", "az", "year", "exposure",
                "building_early", "solar_or_year_step", "camera_step"} <= set(bad["anomaly_counts"])
        print("Gap handling and injected violations detected.", bad["anomaly_counts"])


if __name__ == "__main__":
    exercise()
