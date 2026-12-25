#!/bin/sh
# All jobs, four at a time.  Strong compressors only where a folding exists.
cd "$(dirname "$0")"
# PUZZLE_CM3: the cm3 binary of the tables study (branch plain of this repository, `make`).
# PUZZLE_PAQ: a paq8px binary; optional, no job below uses it.
: "${PUZZLE_CM3:?set PUZZLE_CM3 to a cm3 binary}"
export PUZZLE_CM3=$(realpath "$PUZZLE_CM3")
mkdir -p results/real work/tmp
export PUZZLE_TMP=$(realpath work/tmp)
{
  for j in kennedy sao mr x-ray osdb ptt5; do echo "$j zstd cm3"; done
  for j in null-random null-xz planted-mr-rows planted-xray-rows planted-ptt5-rows planted-ptt5-shear \
           planted-kennedy-rows nci ooffice enwik8 dickens mr-4m; do echo "$j zstd"; done
} | xargs -P 4 -L 1 sh -c 'python3 run_real.py "$0" "$@" > results/real/$0.out 2>&1 || echo "FAILED $0"' 
echo all-done
