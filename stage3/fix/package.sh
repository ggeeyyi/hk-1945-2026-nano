#!/bin/bash
set -euo pipefail
export TMPDIR="$PWD/.cache/tmp" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8
sha256sum --quiet -c stage3/resources.sha256
blender -b --factory-startup -t 8 --python-exit-code 1 -P render_frames.py -- --package --out stage3/snapshot
blender -b film.blend -t 8 --python-exit-code 1 -P stage3/snapshot/check.py
blender -b film.blend -t 8 --python-exit-code 1 --python-expr 'import bpy,sys,pathlib,json; r=pathlib.Path.cwd(); s=bpy.context.scene; sys.path[:0]=[str(r/"tools/film"),str(r/"tools"),str(r)]; import engine; sha=engine.signature(); assert sha==s["release"]==json.loads((r/"stage3/fix/lookB/0901.json").read_text())["release"]; assert all("deck_course" in ob.data.attributes for ob in s.objects if ob.name.startswith("HK building footprints")); (r/"stage3/release.txt").write_text(sha+"\n");print("release checked",sha)'
