#!/usr/bin/env bash
# From the project root, run via ./gpu run -g or ./gpu bg -g.
set -euo pipefail
out="stage0/${1:-final}"
opts=()
flags=()
if [[ ${2:-} == --diagnostic ]]; then
    opts=(--debug-cycles)
    flags=(--diagnostic)
fi
mkdir "$out"
export TMPDIR="$PWD/$out" PYTHONDONTWRITEBYTECODE=1 OIDN_VERBOSE=2
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8
date -u > "$out/start.log"
nvidia-smi --query-gpu=index,pci.bus_id,uuid,name --format=csv > "$out/inventory.csv"
nvidia-smi --query-gpu=timestamp,index,uuid,utilization.gpu,memory.used,power.draw --format=csv,noheader,nounits -lms 150 > "$out/gpu.csv" &
mon=$!
nvidia-smi --query-compute-apps=timestamp,gpu_uuid,pid,process_name,used_memory --format=csv,noheader,nounits -lms 200 > "$out/apps.csv" &
apps=$!
finish() {
    kill "$mon" "$apps" 2>/dev/null || true
    wait "$mon" "$apps" 2>/dev/null || true
}
trap finish EXIT
start=$(date +%s.%N)
blender -b --factory-startup -t 8 "${opts[@]}" --python-exit-code 1 -P stage0/empty.py -- "$out" "${flags[@]}" > "$out/blender.log" 2>&1 &
proc=$!
echo "$proc" > "$out/pid"
status=0
wait "$proc" || status=$?
end=$(date +%s.%N)
echo "$status" > "$out/exitcode"
echo "$start $end" > "$out/walltime"
tail -n 19 "$out/blender.log"
exit "$status"
