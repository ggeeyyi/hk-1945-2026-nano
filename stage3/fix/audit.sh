#!/bin/bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 TMPDIR="$PWD/.cache/tmp"
.venv/bin/python -B stage3/audit/check.py stage3/fix/preview --metadata --size 960x540 --start 1 --end 8160 --out stage3/fix/audit
.venv/bin/python -B -c "from pathlib import Path; from stage2.audit.witness.report import analyze; root=Path('stage3/fix'); analyze([root/'audit/frames.csv'],root/'witness',True)"
