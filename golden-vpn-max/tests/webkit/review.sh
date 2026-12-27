#!/bin/bash
# Linux lab only. Store new captures beside, never in, the verified bundle.
set -euo pipefail
cd "$(dirname "$0")/../.."
out=$(realpath -m "${1:?Use a new evidence directory outside this tree}")
[[ "$out/" != "$PWD/"* && ! -e "$out" ]] || exit 2
mkdir -p "$out/shots"
export WEBKIT_DISABLE_DMABUF_RENDERER=1 LP_NUM_THREADS=2 PYTHONDONTWRITEBYTECODE=1
browser=(bash tests/webkit/run_r4_webkit.sh "$PWD/max" "$out/shots")
GOLDEN_COLD_TRIALS=3 "${browser[@]}" | tee "$out/cold.log"
slow=0
python3 -B tests/check_cold.py "$out/cold.log" || slow=1
"${browser[@]}" | tee "$out/dock.log"
for extra in nav_extended supplement device_counters risk_ui states_live; do
    GOLDEN_EXTRA=$extra "${browser[@]}" | tee "$out/$extra.log"
done
for task in STARTUP RESOURCE CONTROLS STATES; do
    env "GOLDEN_${task}_ONLY=1" "${browser[@]}" | tee "$out/$task.log"
done
exit "$slow"
