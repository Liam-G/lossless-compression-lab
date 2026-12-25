"""Planted row rotations on real files: what the true key is worth, and whether matching finds it.

For each planted file: undo the true rotations (written as one move), change
the folding to the one that was best for the untouched file, apply that
file's moves, and pack with xz.  Also: the share of rows whose rotation, as
found by matching each row against the row before, agrees with the true key.
"""
import json
import os

import numpy as np

import puzzle as Z
import run_real as R

HERE = os.path.dirname(os.path.abspath(__file__))
# name: (untouched file, cells are bits, folding of the scramble, seed, folding and moves that follow the undo)
CASES = {
    "planted-mr-rows": ("mr", False, (1024, 1024), 11,
                        [("refold", (1024, 512, 2)), ("swap", 0, 2), ("delta", 1), ("delta", 2), ("rev", 1),
                         ("swap", 1, 2), ("rev", 1), ("rev", 2), ("rev", 0)]),
    "planted-xray-rows": ("x-ray", False, (275, 3800), 12,
                          [("refold", (524288, 2)), ("delta", 0), ("swap", 0, 1)]),
    "planted-ptt5-rows": ("ptt5", True, (2376, 1728), 13, []),
    "planted-kennedy-rows": ("kennedy", False, (79211, 13), 14, [("xdelta", 0)]),
}


def main():
    out = {}
    for name, (src, bits, dims, seed, after) in CASES.items():
        data = R.JOBS[name]()
        key = np.random.default_rng(seed).integers(0, dims[1], dims[0])
        undo = ("rolls", 0, 1, tuple(int((dims[1] - v) % dims[1]) for v in key))
        if after and after[0][0] == "refold" and int(np.prod(after[0][1])) != int(np.prod(dims)):
            # the untouched file's folding covers a few more cells: keep the scramble's cell count
            n = int(np.prod(dims))
            last = after[0][1][-1]
            after = [("refold", (n // last, last))] + after[1:]
        arc, header = Z.pack(data, bits, dims, [undo] + after, "xz")
        assert Z.unpack(arc)[0] == data
        found = Z.align(Z.fold(data, bits, dims)[0], 0, 1)
        t = (np.asarray(found) + key) % dims[1]
        share = float((np.diff(t) % dims[1] == 0).mean())
        out[name] = {"with_true_key": len(arc), "header_bytes": header, "rows_matched_to_key": share}
        print(f"{name}: with the true key {len(arc)} (moves {header} B); rows whose matched rotation agrees "
              f"with the key: {100 * share:.1f}%", flush=True)
    json.dump(out, open(os.path.join(HERE, "results", "oracle.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
