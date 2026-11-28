#!/usr/bin/env bash
# All 65,536 reversible checkerboard rules, 48 random 8x8 blocks per input, 128 backward steps.
# Usage: bash research/matrix-cellular/run-tournament.sh runs/matrix-cellular  (inputs made by run.sh)
set -euo pipefail
OUT=${1:-runs/matrix-cellular}; R=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT/tournament"
python3 "$R/tournament.py" - "$OUT/tournament/planted.json" --plant
for n in text xz-output random record-archive-q; do
  [ -f "$OUT/inputs/$n" ] && python3 "$R/tournament.py" "$OUT/inputs/$n" "$OUT/tournament/$n.json"
done
echo ALL DONE
