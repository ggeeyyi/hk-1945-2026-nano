#!/bin/bash
# Full preview already exists when this is launched on the compute node.
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
case "${1:?}" in
    audit)
        .venv/bin/python -B stage2/audit/check.py stage2/preview --metadata --out stage2/audit/preview
        .venv/bin/python -B stage2/audit/witness/report.py --full stage2/audit/preview/frames.csv
        ;;
    motion)
        .venv/bin/python -B stage2/replay/inspect_pairs.py stage2/preview
        .venv/bin/python -B stage2/replay/inspect_evolution.py stage2/preview
        ;;
    time)
        .venv/bin/python -B stage2/timing/summary.py
        .venv/bin/python -B stage2/timing/verify.py > stage2/timing/verify.log
        cat stage2/timing/verify.log
        ;;
    video)
        .venv/bin/python -B assemble.py --revision 3 stage2/preview --mode preview --out stage2/preview.mp4
        ;;
    verify) .venv/bin/python -B tools/film/verify_delivery.py ;;
    *) exit 2 ;;
esac
