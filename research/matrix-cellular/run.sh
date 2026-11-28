#!/usr/bin/env bash
# Pipeline 2 on 64 KiB samples plus two planted controls. Usage: CORPUS=../corpus bash research/matrix-cellular/run.sh runs/matrix-cellular
set -euo pipefail
OUT=${1:-runs/matrix-cellular}; CORPUS=${CORPUS:-../corpus}; R=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT/inputs"; I=$OUT/inputs
head -c 65536 "$CORPUS/enwik8/enwik8" > "$I/text"
head -c 1048576 "$CORPUS/enwik8/enwik8" > "$I/.e1m" && xz -9e -c "$I/.e1m" > "$I/.e1m.xz" && rm "$I/.e1m"
python3 -c "d=open('$I/.e1m.xz','rb').read(); open('$I/xz-output','wb').write(d[1024:1024+65536])" && rm "$I/.e1m.xz"
python3 -c "import random; open('$I/random','wb').write(random.Random(20261128).randbytes(65536))"
[ -f runs/external/q.bin ] && head -c 65536 runs/external/q.bin > "$I/record-archive-q"
python3 - "$I" "$R" <<'PY'
import sys, numpy as np
sys.path.insert(0, sys.argv[2]); import pipeline as P
rng = np.random.default_rng(11)
# planted 1: a rank-4 bit grid with 0.5% flipped bits
u = rng.integers(0, 2, (1024, 4)); v = rng.integers(0, 2, (4, 512))
m = ((u @ v) % 2).astype(np.uint8) ^ (rng.random((1024, 512)) < 0.005)
open(sys.argv[1] + "/planted-low-rank", "wb").write(np.packbits(m).tobytes())
# planted 2: sparse 8x8 seeds (4 ones each) run forward 1..255 automaton steps
seeds = np.zeros((8192, 8, 8), bool)
for b in seeds:
    b.flat[rng.choice(64, 4, replace=False)] = True
steps = rng.integers(1, 256, 8192).astype(np.uint8)
blocks = P.forward(seeds, steps)
open(sys.argv[1] + "/planted-automaton", "wb").write(np.packbits(P.from_blocks(blocks, 1024, 512)).tobytes())
PY
for f in "$I"/*; do
  n=$(basename "$f"); [ -f "$OUT/$n.json" ] || python3 "$R/pipeline.py" "$f" "$OUT/$n.json"; echo "done $n"
done
