#!/bin/bash
set -eu
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 TMPDIR="$PWD/.cache/tmp"
export OIDN_VERBOSE=1
mkdir -p stage3/revision_gpu
nvidia-smi -i "$CUDA_VISIBLE_DEVICES" --query-gpu=timestamp,index,utilization.gpu,memory.used,power.draw --format=csv,noheader,nounits -lms 500 > "stage3/revision_gpu/$(date +%s%N)-$CUDA_VISIBLE_DEVICES.csv" &
mon=$!
trap 'kill "$mon" 2>/dev/null || true; wait "$mon" || true' EXIT
blender -b --factory-startup -t 8 --python-exit-code 1 -P render_frames.py -- "$@"
