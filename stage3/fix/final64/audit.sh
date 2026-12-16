#!/bin/bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
D=stage3/fix/final64
py=.venv/bin/python
"$py" -B "$D/meter/measure.py"
"$py" -B "$D/checktime/verify.py"
"$py" -B "$D/memory/audit.py"
"$py" -B stage3/audit/check.py "$D/bench" --metadata --size 3840x2160 --partial --out "$D/audit"
"$py" -B "$D/check.py"
"$py" -B stage3/predict/estimate.py --self-test
"$py" -B stage3/predict/estimate.py
