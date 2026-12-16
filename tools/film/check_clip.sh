#!/bin/bash
# Validate the Cycles inputs, the encoded frames, and the screen-space continuity separately.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
id=$1
case "$id" in
    preview) a=1; b=8160; root=stage2/preview; mode=preview; size=960x540 ;;
    peak) a=3370; b=3489; root=stage2/clips/peak; mode=final; size=3840x2160 ;;
    saikung) a=90; b=209; root=stage2/clips/saikung; mode=final; size=3840x2160 ;;
    tst) a=7660; b=7779; root=stage2/clips/tst; mode=final; size=3840x2160 ;;
    *) echo "Unknown review set: $id"; exit 2 ;;
esac
.venv/bin/python -B stage2/audit/check.py "$root" --metadata --size "$size" --start "$a" --end "$b" --out "stage2/audit/$id"
if [[ "$id" = preview ]]; then
    .venv/bin/python -B stage2/replay/inspect_pairs.py "$root"
fi
.venv/bin/python -B assemble.py --revision 3 "$root" --mode "$mode" --start "$a" --end "$b" --out "$root.mp4"
