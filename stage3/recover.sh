#!/bin/bash
# Run only on an assigned GPU, in a separate monitoring directory.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
.venv/bin/python -B stage3/repair.py prepare
bash tools/film/final.sh stage3/repair --start 539 --end 540 --out stage3/repair/inputs
.venv/bin/python -B stage3/repair.py repaired
bash tools/film/final.sh stage3/repair --start 539 --end 540 --out stage3/repair/inputs
.venv/bin/python -B stage3/repair.py skipped
.venv/bin/python -B assemble.py stage3/repair/inputs --start 539 --end 540 --out stage3/repair/run.mp4
