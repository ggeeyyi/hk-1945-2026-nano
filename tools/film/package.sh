#!/bin/bash
set -eu
export TMPDIR="$PWD/.cache/tmp" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8
mkdir -p "$TMPDIR" stage3/snapshot frames film
.venv/bin/python -B tools/film/freeze.py
blender -b --factory-startup -t 8 --python-exit-code 1 -P render_frames.py -- --package --out stage3/snapshot
