"""In-memory envelope tests with the saved revision-3 metadata. No output files."""
import json
from hashlib import sha256
from unittest.mock import patch

import check


def exercise():
    snapshot = check.Snapshot(check.BASE)
    assert len(snapshot.entries)==8160
    for rec in snapshot.entries[:5940]:
        d = json.loads(rec.data)
        d.update(revision=4, height=540, fps=60, shutter=.5, exposure=0.,
                 denoiser="OPENIMAGEDENOISE", look="AgX - Medium High Contrast",
                 depth="8",seed=1945, release="e"*64,label_sha256="a"*64)
        d["record_sha256"] = sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
        rec.data = json.dumps(d).encode()
    with patch.object(check,"Snapshot",return_value=snapshot):
        report = check.audit(check.BASE,False,True)
    assert report["status"]=="PASS", (report["errors"],report["camera"]["anomaly_examples"],
                                          report["v4"]["examples"], report["peak"]["errors"])
    assert report["v4"]["comparison"]["unchanged_sidecars"]==2220
    assert report["camera"]["exposure_records"]==5940
    assert report["peak"]["metadata"]["verified_group_boundaries"]==23
    print("Synthetic revision envelope and original sidecars passed.",report["camera"]["records"],
          report["v4"]["comparison"])
    snapshot.entries=snapshot.entries[5939:5942]
    for idx, key, val in [(0,"seed",777),(1,"revision",4),(2,"sha256","c"*64)]:
        r = snapshot.entries[idx]
        d = json.loads(r.data)
        d[key] = val
        r.data = json.dumps(d).encode()
    faults = check.check_records(snapshot,True)[0]["errors"]
    assert {"revision_or_mode","reuse_digest","reuse_record_changed","record_seal","revision4_settings"}<=set(faults)
    print("Injected errors detected.",faults)


if __name__=="__main__":
    exercise()
