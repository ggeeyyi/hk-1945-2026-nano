#!/bin/bash
set -euo pipefail
folder=$1
shift
case "$folder" in stage3|stage3/repair|stage3/extra|logs/production) ;; *) exit 2;; esac
export TMPDIR="$PWD/.cache/tmp" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OIDN_VERBOSE=1
mkdir -p "$TMPDIR" "$folder/gpu" "$folder/apps" "$folder/inventory"
device=${CUDA_VISIBLE_DEVICES:?please run using a single assigned GPU}
id=$(date +%s%N)-$device.csv
nvidia-smi -i "$device" --query-gpu=index,pci.bus_id,uuid,name --format=csv > "$folder/inventory/$id"
nvidia-smi -i "$device" --query-gpu=timestamp,index,utilization.gpu,memory.used,power.draw --format=csv,noheader,nounits -lms 500 > "$folder/gpu/$id" &
monitor=$!
nvidia-smi -i "$device" --query-compute-apps=timestamp,gpu_uuid,pid,process_name,used_memory --format=csv,noheader,nounits -lms 500 > "$folder/apps/$id" &
apps=$!
finish() {
  kill "$monitor" "$apps" 2>/dev/null || true
  wait "$monitor" "$apps" || true
}
trap finish EXIT
blender -b film.blend -t 8 --python-exit-code 1 -P render_frames.py -- "$@"
