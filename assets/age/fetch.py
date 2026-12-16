"""Acquire the two public HK data sources once, from the project root."""
import os
from pathlib import Path
import hashlib
import zipfile
import json
import subprocess

RAW = Path("data/age")
HERE = Path("assets/age")
CS = "https://static.csdi.gov.hk/csdi-webpage/"
BD = "0e55c533715b5da3ae0ca6e6024e90b4"
URLS = {
    "metadata.htm": "https://portal.csdi.gov.hk/csdi-webpage/metadata/landsd_rcd_1637211194312_35158/html",
    "bd.zip": CS + f"download/{BD}/csv",
    "building.zip": CS + "download/common/e77ba9a8bbe713f3ed280338c09aea7c142c51c3ba8baeb692535f5ef4d06a03",
    "bd_spec.htm": CS + f"view/{BD}/sds_view",
    "building_spec.htm": CS + "view/common/bb278f600bab3a0d532e8830786ae6fb4ceb575af68c32c077cfbcf334e64204",
}

def download(urls=URLS, manifest_name="sources.json"):
    RAW.mkdir(parents=True,exist_ok=True)
    hashes = {}
    for filename,url in urls.items():
        path = RAW / filename
        if not path.exists():
            print("Downloading",filename,flush=True)
            temp = path.with_suffix(".partial")
            subprocess.run(["curl","-fsSL","--retry","2","--max-time","180",url,"-o",str(temp)],check=True)
            if path.suffix == ".zip" and not zipfile.is_zipfile(temp):
                raise ValueError(f"Expected a ZIP file at {url}")
            os.replace(temp,path)
        with path.open("rb") as fh:
            hashes[filename] = {"url":url,"bytes":path.stat().st_size,
                                "sha256":hashlib.file_digest(fh,"sha256").hexdigest()}
    manifest = HERE / manifest_name
    if manifest.exists():
        prev = json.loads(manifest.read_text())
        if any(hashes[k]["sha256"] != prev[k]["sha256"] for k in urls if k.endswith((".zip",".xml"))):
            raise ValueError(f"Upstream snapshot has changed. Compare dates and schema before updating {manifest}.")
    else:
        manifest.write_text(json.dumps(hashes,indent=2)+"\n")

if __name__=="__main__":
    download()
