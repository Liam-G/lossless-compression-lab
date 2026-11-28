#!/usr/bin/env bash
# Sweep radius R x largest prime B x step rule on 2 KiB of each input (inputs made by run.sh).
# Usage: bash research/division-chain/run-sweep.sh runs/division-chain
set -euo pipefail
OUT=${1:-runs/division-chain}; R=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT/sweep"
python3 - "$OUT/inputs/planted-2k" <<'PY'
import random, sys
# same recipe as run.sh, sized for 2 KiB: a number built by the chain's own rule from four smooth products
rng = random.Random(7)
book = [2**3 * 3 * 5 * 7 * 11 * 13, 2 * 3**2 * 17 * 19 * 23, 5**2 * 29 * 31 * 37 * 41, 2**5 * 43 * 47 * 53]
n = rng.getrandbits(64) | 1
while n.bit_length() < 8 * 2048 - 64:
    n *= rng.choice(book)
open(sys.argv[1], "wb").write(n.to_bytes(2048, "big"))
PY
for n in planted-2k random; do              # full grid, radius up to 100,000
  python3 "$R/sweep.py" "$OUT/inputs/$n" "$OUT/sweep/$n.json" > "$OUT/sweep/$n.log"
done
for n in text xz-output record-archive-q; do  # radius up to 10,000 (the 100,000 runs take hours)
  [ -f "$OUT/inputs/$n" ] && python3 "$R/sweep.py" "$OUT/inputs/$n" "$OUT/sweep/$n.json" --radii 1,10,100,1000,10000 \
    > "$OUT/sweep/$n.log"
done
echo ALL DONE
