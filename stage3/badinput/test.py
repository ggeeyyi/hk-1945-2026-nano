"""Direct CLI-path validation of assemble.py --check-only on disposable 4K copies.

Only the pool's work dispatch changes. SerialPool.map uses built-in map and the
same ordered results. No renderer, decoder executable, encoder or GPU is used.
"""
from __future__ import annotations
import contextlib, hashlib, io, json, os, runpy, shutil, struct, sys, tempfile, zlib
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CHECK = ROOT / "assemble.py"
READER = ROOT / "stage2/audit/check.py"
ORIGINAL = ROOT / "stage2/clips/saikung"
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True


class SerialPool(contextlib.AbstractContextManager):
    def __init__(self, *args, **kwargs):
        pass

    def __exit__(self, *args):
        pass

    map = staticmethod(map)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def chunk(name, data):
    return (struct.pack(">I", len(data)) + name + data
            + struct.pack(">I", zlib.crc32(name + data)))


def constant_png(w, h, rgb):
    header = struct.pack(">2I5B", w, h, 8, 2, 0, 0, 0)
    pixels = (b"\0" + bytes(rgb) * w) * h
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(pixels, 1)) + chunk(b"IEND", b""))


def add_note(png):
    # Different file hash, same decoded pixel array. No source image decoding.
    assert png[-12:] == chunk(b"IEND", b"")
    return png[:-12] + chunk(b"tEXt", b"Fixture\0duplicate") + png[-12:]


def corrupt_checksum(png):
    pos = 8
    while pos < len(png):
        n, kind = struct.unpack_from(">I4s", png, pos)
        crc = pos + n + 8
        if kind == b"IDAT":
            return png[:crc] + bytes([png[crc] ^ 1]) + png[crc+1:]
        pos = crc + 4
    raise ValueError("IDAT missing")


def invoke(directory, case):
    out = directory / (case + ".mp4")
    args = [str(CHECK), str(directory.relative_to(ROOT)), "--mode", "final",
            "--revision", "3", "--start", "90", "--end", "91",
            "--check-only", "--out", str(out.relative_to(ROOT))]
    captured = io.StringIO()
    with patch.object(sys, "argv", args), patch("concurrent.futures.ThreadPoolExecutor", SerialPool):
        with contextlib.redirect_stdout(captured), contextlib.redirect_stderr(captured):
            try:
                runpy.run_path(str(CHECK), run_name="__main__")
            except SystemExit as stop:
                status = 0 if stop.code is None else stop.code
            else:
                status = 0
    if out.exists() or out.with_suffix(".check.json").exists():
        raise RuntimeError("check-only wrote an unexpected media or video report")
    report = out.with_suffix(".inputs.json")
    content = json.loads(report.read_text())
    raw = report.read_text().replace(str(directory.relative_to(ROOT)), "FIXTURE")
    (HERE / "reports" / report.name).write_text(raw)
    return status, content


CASES = {
    "control": "",
    "missing_frame": "No such file or directory",
    "crc": "bad CRC b'IDAT'",
    "truncated": "truncated b'IDAT'",
    "black": "black or white image, mean 0.00",
    "size": "size 1920x1080",
    "year": "year",
    "duplicate_pixels": "exact pixel duplicate of 90",
    "revision": "mixed release",
    "mode": "mixed quality",
    "sha256": "sha256",
    "missing_sidecar": "No such file or directory",
}


def run(directory, name, diagnostic):
    png = directory / "0091.png"
    sidecar = png.with_suffix(".json")
    for dest in (png, sidecar):
        shutil.copyfile(ORIGINAL / dest.name, dest)
    meta = json.loads(sidecar.read_text())
    if name == "missing_frame":
        png.unlink()
    elif name == "missing_sidecar":
        sidecar.unlink()
    elif name == "crc":
        png.write_bytes(corrupt_checksum(png.read_bytes()))
    elif name == "truncated":
        raw = png.read_bytes()
        pos = raw.index(b"IDAT")
        png.write_bytes(raw[:pos+8])
    elif name == "black":
        png.write_bytes(constant_png(3840, 2160, [0, 0, 0]))
    elif name == "size":
        png.write_bytes(constant_png(1920, 1080, [128, 128, 128]))
    elif name == "duplicate_pixels":
        first = directory / "0090.png"
        png.write_bytes(add_note(first.read_bytes()))
        assert sha(png) != sha(first)
    elif name == "year":
        meta["year"] = 1946.0
    elif name == "revision":
        meta["revision"] = 2
    elif name == "mode":
        meta["mode"] = "preview"
    elif name == "sha256":
        meta["sha256"] = "0" * 64
    if png.exists() and sidecar.exists() and name != "control":
        if name != "sha256":
            meta["sha256"] = sha(png)
        sidecar.write_text(json.dumps(meta) + "\n")
    digest = sha(png) if png.exists() else None
    matches = (digest == json.loads(sidecar.read_text())["sha256"]
               if digest and sidecar.exists() else None)
    status, report = invoke(directory, name)
    assert (report["first"], report["last"], report["size"]) == (90, 91, [3840, 2160])
    errors = report["errors"]
    if diagnostic:
        ok = (status == 1 and report["unique_frames"] == 1 and list(errors) == ["91"]
              and diagnostic in errors["91"] and matches == {
                  "missing_frame": None, "missing_sidecar": None, "sha256": False}.get(name, True))
        if name.startswith("missing_"):
            ok &= (("0091.png" if name == "missing_frame" else "0091.json") in errors["91"])
    else:
        ok = status == 0 and report["unique_frames"] == 2 and not errors and matches is True
    result = dict(case=name, exit=status, digest_matches=matches, digest=digest,
                  expected=diagnostic or "accepted", unique=report["unique_frames"],
                  error=errors.get("91","").replace(str(directory.relative_to(ROOT)), "FIXTURE"),
                  passed=ok)
    print(name, "PASS" if ok else "FAIL", "exit", status, result["error"], flush=True)
    return result


def main():
    os.chdir(ROOT)
    (HERE / "reports").mkdir(exist_ok=True)
    protected = [CHECK, READER] + [ORIGINAL / f"{i:04d}.{ext}"
                                  for i in (90, 91) for ext in ("png", "json")]
    sources = {str(p.relative_to(ROOT)): sha(p) for p in protected}
    with tempfile.TemporaryDirectory(prefix="inputs-", dir=HERE) as fixture:
        folder = Path(fixture)
        for ext in ("png", "json"):
            shutil.copyfile(ORIGINAL / ("0090." + ext), folder / ("0090." + ext))
        results = [run(folder, k, v) for k,v in CASES.items()]
    unchanged = all(sha(ROOT / p) == digest for p,digest in sources.items())
    good = sum(r["passed"] for r in results)
    result = dict(cli="assemble.py FIXTURE --mode final --revision 3 --start 90 --end 91 --check-only --out FIXTURE/<case>.mp4",
                  serial_map=True, sources_unchanged=unchanged, source_sha256=sources,
                  count=len(results), passed=good, cases=results)
    (HERE / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    print("passed", good, "/", len(results), "sources unchanged", unchanged)
    return int(not (unchanged and len(results) == good))


if __name__ == "__main__":
    sys.exit(main())
