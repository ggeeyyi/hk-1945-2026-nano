"""Compare the two short tests with nvidia-smi samples from the same subprocess windows."""
import csv
import json
import re
import statistics
from pathlib import Path

base = Path(__file__).resolve().parents[1]
diag = (base/"render/blender.log").read_text()
assert all(text + " on: NVIDIA H100 80GB HBM3 (CUDA)" in diag for text in ('Path tracing', 'Denoising'))
all_cards = {i: [] for i in range(8)}
for case in ("render", "final"):
    p = base/case
    assert (p/"exitcode").read_text().strip() == "0"
    info = json.loads((p/"render.json").read_text())
    log = (p/"blender.log").read_text()
    assert info["enabled"] == ["CUDA"] and info["engine"] == "CYCLES" and info["compute"] == "GPU"
    assert info["objects"] == ["CAMERA"] and info["samples"] == 64
    assert info["view"] == "AgX" and info["compositor"] == "GPU" and info["denoise_gpu"]
    assert info["denoise"] and info["denoiser"] == "OPENIMAGEDENOISE"
    assert info["nodes"] == ["R_LAYERS","DEFOCUS","GLARE","COMPOSITE"] and info["depth"]
    assert "Compositing" in log and "Sample 64/64" in log and "Saved:" in log
    assert re.search(r'Device\s+: NVIDIA H100 80GB HBM3\s+Type\s+: CUDA', log)
    assert (p/"check.log").read_text().startswith("PASS")
    if case == "final":
        assert not re.search("error|warning|traceback|failed|fallback", log, re.I)
        assert info["device_ids"][0].endswith("0000:19:00")
        board = list(csv.reader((p/"inventory.csv").open(), skipinitialspace=True))[1]
        assert board[:2] == ['0', '00000000:19:00.0']
    start, end = map(float, (p/"walltime").read_text().split())
    samples = list(csv.reader((p/"gpu.csv").open(), skipinitialspace=True))
    apps = list(csv.reader((p/"apps.csv").open(), skipinitialspace=True))
    assert samples and apps
    for row in samples:
        all_cards[int(row[1])].append(int(row[3]))
    busy = [r for r in samples if r[1]=="0"]
    if case == 'final':
        assert all(r[2] == board[2] for r in busy) and all(r[1] == board[2] for r in apps)
    print(f"{case} PASS: render+write {info['render_write_s']:.4f} s, process {end-start:.4f} s")
    print("GPU0 peak util %, memory MiB, power W:", [max(float(r[i]) for r in busy) for i in (3,4,5)])
    print("peak compute app MiB:", max(int(r[4]) for r in apps))
means = [statistics.mean(s) for s in all_cards.values()]
print("Two Blender process windows, per-GPU sample means %:", [round(n,3) for n in means])
print("Eight GPU mean over both windows %:", round(statistics.mean(means),3))
