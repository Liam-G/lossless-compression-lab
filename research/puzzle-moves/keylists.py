"""What a standard compressor does to the move lists the codec already writes.

The only long lists in the codec are the per-slab rotations ("rolls"): one
number per row.  Here each such list is written in several plain ways and
given to zlib, xz and CM3, next to the size the codec itself wrote and to
the floor for a uniformly random list, n * log2(W) / 8 bytes.

Lists: the true keys of the planted files, the lists found by matching each
row against the row before, and made-up keys with and without structure.
"""
import json
import lzma
import math
import os
import zlib

import numpy as np

import puzzle as Z
import run_real as R
from oracle import CASES

HERE = os.path.dirname(os.path.abspath(__file__))


def fixed(vec, width):
    return np.asarray(vec, dtype="<u2" if width > 256 else "u1").tobytes()


def planar(vec, width):
    a = np.asarray(vec, dtype="<u2")
    return (a & 255).astype("u1").tobytes() + (a >> 8).astype("u1").tobytes() if width > 256 else fixed(vec, width)


def entropy_bytes(vec):
    _, c = np.unique(np.asarray(vec), return_counts=True)
    p = c / c.sum()
    return float(-(c * np.log2(p)).sum() / 8)


def sizes(vec, width):
    vec = [int(v) for v in vec]
    delta = [(b - a) % width for a, b in zip([0] + vec[:-1], vec)]
    raw_codec = Z.encode_moves([("rolls", 0, 1, tuple(vec))])
    out = {
        "numbers": len(vec), "values": width,
        "floor_uniform": len(vec) * math.log2(width) / 8,
        "order0_entropy": entropy_bytes(vec), "order0_entropy_of_steps": entropy_bytes(delta),
        "codec": min(len(raw_codec), len(zlib.compress(raw_codec, 9))),
        "uncompressed": len(fixed(vec, width)),
    }
    forms = {"plain": fixed(vec, width), "plain, byte planes": planar(vec, width),
             "steps": fixed(delta, width), "steps, byte planes": planar(delta, width)}
    for tool in ("zlib", "xz", "cm3"):
        if tool == "cm3" and not Z.CM3:
            continue
        best = None
        for form, b in forms.items():
            n = len(Z.COMPRESSORS[tool][0](b))
            out[f"{tool} | {form}"] = n
            if best is None or n < best[0]:
                best = (n, form)
        out[tool] = best[0]
        out[f"{tool}_form"] = best[1]
    return out


def main():
    res = {"planted": {}, "made_up": {}}
    for name, (src, bits, dims, seed, after) in CASES.items():
        data = R.JOBS[name]()
        key = np.random.default_rng(seed).integers(0, dims[1], dims[0])
        undo = [(dims[1] - int(v)) % dims[1] for v in key]
        found = Z.align(Z.fold(data, bits, dims)[0], 0, 1)
        res["planted"][name] = {"true_key": sizes(undo, dims[1]), "found_by_matching": sizes(found, dims[1])}
        if bits:    # blank rows: a row with no ink matches the row before at rotation 0
            grid = Z.fold(data, bits, dims)[0]
            blank = grid.reshape(dims[0], -1).sum(axis=1) == 0
            step = np.diff(np.asarray(found)) % dims[1]
            res["planted"][name]["blank_rows"] = int(blank.sum())
            res["planted"][name]["steps_of_zero"] = int((step == 0).sum())
            res["planted"][name]["steps_of_zero_beside_a_blank_row"] = int(((step == 0) & (blank[:-1] | blank[1:])).sum())
        t, f = res["planted"][name]["true_key"], res["planted"][name]["found_by_matching"]
        print(f"{name}: {t['numbers']} numbers below {dims[1]}; floor {t['floor_uniform']:.0f} B; "
              f"true key: codec {t['codec']}, xz {t['xz']}, cm3 {t.get('cm3')}; "
              f"found: codec {f['codec']}, xz {f['xz']}, cm3 {f.get('cm3')}", flush=True)

    n, w = 1024, 1024
    rng = np.random.default_rng(5)
    i = np.arange(n)
    keys = {
        "all rows the same rotation": np.full(n, 37),
        "linear (a shear of 5 per row)": (5 * i) % w,
        "period 7": rng.integers(0, w, 7)[i % 7],
        "slow drift (step -1, 0 or +1)": np.cumsum(rng.integers(-1, 2, n)) % w,
        "smooth wave": np.round(200 + 150 * np.sin(i / 40.0)).astype(int) % w,
        "random": rng.integers(0, w, n),
    }
    for label, vec in keys.items():
        res["made_up"][label] = s = sizes(vec, w)
        print(f"{label}: uncompressed {s['uncompressed']}, floor {s['floor_uniform']:.0f}, codec {s['codec']}, "
              f"zlib {s['zlib']}, xz {s['xz']}, cm3 {s.get('cm3')}", flush=True)
    json.dump(res, open(os.path.join(HERE, "results", "keylists.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
