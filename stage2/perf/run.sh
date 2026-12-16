#!/bin/bash
set -eu
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=8
folder="stage2/perf/$1"
export HK_PERF_METHOD="${2:-$1}"
mkdir -p "$folder"
export TMPDIR="$PWD/$folder"
nvidia-smi -i "$CUDA_VISIBLE_DEVICES" --query-gpu=timestamp,index,utilization.gpu,memory.used,power.draw --format=csv,noheader,nounits -lms 250 > "$folder/device.csv" &
monitor=$!
trap 'kill "$monitor" 2>/dev/null || true; wait "$monitor" || true' EXIT
blender -b --factory-startup -t 8 --python-exit-code 1 -P stage2/perf/benchmark.py -- --mode preview --revision 3 --start 5941 --end 5943 --out "$folder"
