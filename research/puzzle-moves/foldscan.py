"""Find the folding of a file whose rows were rotated, where repeats no longer show it.

Rotating every row by its own amount removes the repeat at the row width,
so the usual way to find the width fails.  Here every width is tried: fold,
match each row against the row before it under all rotations, and score the
width by the correlation reached at the best rotation.
"""
import json
import os
import sys

import numpy as np

import run_real as R

HERE = os.path.dirname(os.path.abspath(__file__))


def score(cells, w, rows=192):
    """Mean correlation of each row with the row before it at its best rotation.

    Rows are taken from the middle of the file, starting at a multiple of w."""
    total = len(cells) // w
    rows = min(rows, total)
    first = (total - rows) // 2
    m = cells[first * w: (first + rows) * w].reshape(rows, w).astype(np.float64)
    m -= m.mean(axis=1, keepdims=True)
    norm = np.sqrt((m * m).sum(axis=1)) + 1e-9
    f = np.fft.rfft(m, axis=1)
    cross = np.fft.irfft(f[:-1] * np.conj(f[1:]), n=w, axis=1)
    return float((cross.max(axis=1) / (norm[:-1] * norm[1:])).mean())


def main():
    out = {}
    for name, bits, lo, hi, true in (("planted-mr-rows", False, 64, 4096, 1024),
                                     ("planted-xray-rows", False, 64, 4096, 3800),
                                     ("planted-ptt5-rows", True, 64, 4096, 1728)):
        data = np.frombuffer(R.JOBS[name](), dtype=np.uint8)
        cells = np.unpackbits(data) if bits else data
        scores = [(score(cells, w), w) for w in range(lo, hi + 1) if len(cells) // w >= 8]
        scores.sort(reverse=True)
        rank = [w for _, w in scores].index(true) + 1
        out[name] = {"true_width": true, "rank_of_true_width": rank, "widths_tried": len(scores),
                     "best": [[w, round(s, 3)] for s, w in scores[:5]]}
        print(f"{name}: true width {true} ranked {rank} of {len(scores)}; best {out[name]['best']}", flush=True)
    json.dump(out, open(os.path.join(HERE, "results", "foldscan.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
