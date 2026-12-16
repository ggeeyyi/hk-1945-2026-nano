#!/bin/bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
run_py(){ .venv/bin/python -B "stage3/$1.py" "${@:2}"; }
case "$1" in
  timings) run_py meter/measure; run_py checktime/verify; run_py memory/audit;;
  schedule) run_py motion/check; run_py predict/estimate; run_py storage/estimate --bench;;
  images) .venv/bin/python -B stage3/audit/check.py stage3/bench --metadata --size 3840x2160 --partial --out stage3/audit;;
  matching) run_py proof/compare --expect 64;;
  *) exit 2;;
esac
