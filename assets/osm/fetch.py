"""Retrieve or verify the project snapshot from Geofabrik. Run from project root."""
from hashlib import file_digest
from pathlib import Path
import subprocess

URL = "https://download.geofabrik.de/asia/china/hong-kong/hong-kong-261213.osm.pbf"
MD5 = "104e996ea3ffee70882cb24a360ac342"
SHA256 = "c9344c23f89b9095ac8319c8b990854ea310a0c5982b0d2de9d36288d2360630"
FILE = Path("data/osm/hk.osm.pbf")
PARTIAL = FILE.with_suffix(".pbf.part")


def check(path):
    if path.stat().st_size != 38074117:
        raise ValueError(f"{path} has wrong length")
    for alg, digest in (("md5", MD5), ("sha256", SHA256)):
        with path.open("rb") as f:
            value = file_digest(f, alg).hexdigest()
        if value != digest:
            raise ValueError(f"{path} {alg} mismatch: {value}")
        print(f"{alg} {value}")


if __name__ == "__main__":
    FILE.parent.mkdir(parents=True, exist_ok=True)
    if not FILE.exists():
        subprocess.run([
            "curl", "-q", "-fsSL", "--proto", "=https", "--continue-at", "-",
            "--max-time", "300", "--output", str(PARTIAL), URL
        ], check=True)
        check(PARTIAL)
        PARTIAL.replace(FILE)
    else:
        check(FILE)
