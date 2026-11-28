#!/usr/bin/env bash
# Pipeline 1 on 64 KiB samples: text, compressed output, random bytes, the record archive (if present) and a
# planted number built from a few recurring factors. Usage: CORPUS=../corpus bash research/division-chain/run.sh runs/division-chain
set -euo pipefail
OUT=${1:-runs/division-chain}; CORPUS=${CORPUS:-../corpus}; R=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT/inputs"
I=$OUT/inputs
head -c 65536 "$CORPUS/enwik8/enwik8" > "$I/text"
head -c 1048576 "$CORPUS/enwik8/enwik8" > "$I/.e1m" && xz -9e -c "$I/.e1m" > "$I/.e1m.xz" && rm "$I/.e1m"
python3 -c "d=open('$I/.e1m.xz','rb').read(); open('$I/xz-output','wb').write(d[1024:1024+65536])" && rm "$I/.e1m.xz"
python3 -c "import random; open('$I/random','wb').write(random.Random(20261128).randbytes(65536))"
[ -f runs/external/q.bin ] && head -c 65536 runs/external/q.bin > "$I/record-archive-q"
python3 - "$I/planted" <<'EOF'
import random, sys
# n = D_k ... D_2 D_1 * seed, each D_i chosen from four fixed smooth products: a number made by the pipeline's own rule
rng = random.Random(7)
book = [2**3 * 3 * 5 * 7 * 11 * 13, 2 * 3**2 * 17 * 19 * 23, 5**2 * 29 * 31 * 37 * 41, 2**5 * 43 * 47 * 53]
n = rng.getrandbits(64) | 1
while n.bit_length() < 8 * 65536 - 64:
    n *= rng.choice(book)
open(sys.argv[1], "wb").write(n.to_bytes(65536, "big"))
EOF
for f in "$I"/*; do
  n=$(basename "$f")
  [ -f "$OUT/$n.json" ] || python3 "$R/chain.py" study "$f" "$OUT/$n.json"
  echo "done $n"
done
