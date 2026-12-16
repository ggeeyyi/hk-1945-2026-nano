#!/bin/bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
id=$1
root=stage3/v4
opts=(--mode final --review --revision 4)
case "$id" in
    preview) a=1; b=8160; src=$root/preview; opts=(--mode preview --review --revision 4 --reuse-tail); size=960x540 ;;
    peak) a=3370; b=3489; src=$root/clips/peak; size=3840x2160 ;;
    saikung) a=90; b=209; src=$root/clips/saikung; size=3840x2160 ;;
    *) exit 2 ;;
esac
case "$2" in
 audit)
 .venv/bin/python -B stage3/audit/check.py "$src" --metadata --size "$size" --start "$a" --end "$b" --out "$root/audit/$id"
 if [[ "$id" = preview ]]; then
   .venv/bin/python -B stage3/validate/check.py "$src" --reuse
 fi;;
 video)
 .venv/bin/python -B assemble.py "$src" "${opts[@]}" --start "$a" --end "$b" --out "$src.mp4";;
 *) exit 2;;
esac
