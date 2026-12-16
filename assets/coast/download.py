"""Fetch official geo-referenced historic sheets for internal measurement."""
from pathlib import Path
import requests
import zipfile
import hashlib

base = "https://www.landsd.gov.hk/landsd_psi_data/SMO/data/"
folder = Path("data/coast")
folder.mkdir(parents=True, exist_ok=True)
datasets = ["Kowloon-Peninsula-(Batch-1)", "Central-(1938)", "Wan-Chai-(1947)",
            "Kowloon-Peninsula-(Batch-2)", "Hong-Kong-(1927-&-1957)"]
for name in datasets:
    path = folder / (name + ".zip")
    url = base + path.name
    print(url, flush=True)
    if not path.exists():
        try:
            with requests.get(url, stream=True, timeout=70) as r:
                r.raise_for_status()
                with path.with_suffix(".part").open("wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
                assert zipfile.is_zipfile(path.with_suffix(".part"))
                path.with_suffix(".part").replace(path)
        except Exception as exc:
            print(exc)
            continue
    with path.open("rb") as f:
        print(hashlib.file_digest(f, "sha256").hexdigest(),path.stat().st_size)
    with zipfile.ZipFile(path) as z:
        print(z.namelist())
