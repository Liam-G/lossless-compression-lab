"""Real files, null controls and planted controls through the puzzle codec.

usage: run_real.py NAME   (one job; results/real/NAME.json)
       run_real.py --list
Every archive is decoded and compared with the input (SHA-256).
"""
import json
import lzma
import os
import sys
import time

import numpy as np

import puzzle as Z

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.environ.get("CORPUS") or os.path.join(HERE, "..", "..", "..", "corpus")
MIB = 1 << 20


def head(path, n=MIB):
    return open(os.path.join(C, path), "rb").read(n)


def turned_rows(data, bits, dims, seed):
    """Planted: every row rotated by its own random amount (Rubik layer moves)."""
    rng = np.random.default_rng(seed)
    vec = tuple(int(v) for v in rng.integers(0, dims[1], dims[0]))
    a, tail = Z.fold(data, bits, dims)
    b = Z.apply_move(a, ("rolls", 0, 1, vec), bits)
    cells = np.concatenate([b.reshape(-1), tail])
    return np.packbits(cells).tobytes() if bits else cells.tobytes()


def sheared(data, bits, dims, s):
    a, tail = Z.fold(data, bits, dims)
    b = Z.apply_move(a, ("shear", 0, 1, s), bits)
    cells = np.concatenate([b.reshape(-1), tail])
    return np.packbits(cells).tobytes() if bits else cells.tobytes()


JOBS = {
    # real files, first MiB
    "ptt5": lambda: head("canterbury/ptt5"),
    "kennedy": lambda: head("canterbury/kennedy.xls"),
    "sao": lambda: head("silesia/sao"),
    "mr": lambda: head("silesia/mr"),
    "mr-4m": lambda: head("silesia/mr", 4 * MIB),
    "x-ray": lambda: head("silesia/x-ray"),
    "osdb": lambda: head("silesia/osdb"),
    "nci": lambda: head("silesia/nci"),
    "ooffice": lambda: head("silesia/ooffice"),
    "enwik8": lambda: head("enwik8/enwik8"),
    "dickens": lambda: head("silesia/dickens"),
    # null controls: the search must change nothing
    "null-random": lambda: np.random.default_rng(1).integers(0, 256, MIB, dtype=np.uint8).tobytes(),
    "null-xz": lambda: lzma.compress(head("enwik8/enwik8", 4 * MIB), preset=9)[:MIB],
    # planted controls: a real file with known moves applied
    "planted-mr-rows": lambda: turned_rows(head("silesia/mr"), False, (1024, 1024), 11),
    "planted-xray-rows": lambda: turned_rows(head("silesia/x-ray"), False, (275, 3800), 12),
    "planted-ptt5-rows": lambda: turned_rows(head("canterbury/ptt5"), True, (2376, 1728), 13),
    "planted-ptt5-shear": lambda: sheared(head("canterbury/ptt5"), True, (2376, 1728), 5),
    "planted-kennedy-rows": lambda: turned_rows(head("canterbury/kennedy.xls"), False, (79211, 13), 14),
}
# The same planted files, with the true folding given to the search (as when the picture size is known).
for _k in [k for k in JOBS if k.startswith("planted-") and k.endswith("-rows")]:
    JOBS[_k + "-fold"] = JOBS[_k]
SOURCE = {"planted-mr-rows": "mr", "planted-xray-rows": "x-ray", "planted-ptt5-rows": "ptt5",
          "planted-ptt5-shear": "ptt5", "planted-kennedy-rows": "kennedy"}


# Foldings known from the file formats, tried besides the ones the search proposes.
FORCED = {"mr": [(2, 512, 512, 2)], "mr-4m": [(8, 512, 512, 2)], "x-ray": [(275, 1900, 2)],
          "planted-mr-rows-fold": [(1024, 1024), (1024, 512, 2)], "planted-xray-rows-fold": [(275, 3800), (275, 1900, 2)],
          "planted-ptt5-rows-fold": [("bits", (2376, 1728))], "planted-kennedy-rows-fold": [(79211, 13)]}


def entropy0(b):
    c = np.bincount(np.frombuffer(b, dtype=np.uint8), minlength=256).astype(float)
    p = c[c > 0] / c.sum()
    return float(-(p * np.log2(p)).sum() * len(b) / 8)


def main(name):
    if name.startswith("planted-kennedy"):
        Z.MAX_ROLL_SLABS = 1 << 20          # 79,211 records: above the usual limit
    data = JOBS[name]()
    t0 = time.time()
    lines = []
    log = lambda s: (lines.append(s), print(s, flush=True))
    log(f"{name}: {len(data)} bytes")
    raw = {"xz": len(Z.COMPRESSORS["xz"][0](data))}
    log(f"  raw xz: {raw['xz']}")
    results = Z.search(data, "xz", log=log, forced=FORCED.get(name, ()))
    size, bits, dims, moves = results[0]
    arc, header = Z.pack(data, bits, dims, moves, "xz")
    assert len(arc) == size
    back, *_ = Z.unpack(arc)
    assert Z.sha(back) == Z.sha(data), "decode differs"
    final = Z.run_moves(Z.fold(data, bits, dims)[0], moves, bits)
    rec = {
        "name": name, "bytes": len(data), "sha256": Z.sha(data), "cells": "bit" if bits else "byte",
        "dims": list(dims), "moves": [list(m[:3]) + [f"{len(m[3])} numbers"] if m[0] == "rolls" else list(m)
                                       for m in moves],
        "header_and_moves_bytes": header, "raw": raw, "puzzle": {"xz": size}, "decoded": {"xz": True},
        "state_as_corrections_bytes": entropy0(Z.state_bytes(final, bits)),
        "raw_as_corrections_bytes": entropy0(data),
        "foldings_tried": [{"cells": "bit" if b else "byte", "dims": list(d), "xz": s, "moves": len(m)}
                           for s, b, d, m in results],
    }
    out = os.path.join(HERE, "results", "real", name + ".json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    save = lambda: (json.dump(rec, open(out, "w"), indent=1),
                    open(out[:-5] + ".log", "w").write("\n".join(lines) + "\n"))
    log(f"  best: {'bits' if bits else 'bytes'} {dims} moves {[Z.show(m) for m in moves]} "
        f"header {header} B, xz {raw['xz']} -> {size} ({100 * (size / raw['xz'] - 1):+.2f}%), decoded ok")
    save()
    # the same moves in front of other compressors
    for tool in sys.argv[2:]:
        r = len(Z.COMPRESSORS[tool][0](data))
        a, _ = Z.pack(data, bits, dims, moves, tool, final=final)
        b, *_ = Z.unpack(a)
        rec["raw"][tool], rec["puzzle"][tool], rec["decoded"][tool] = r, len(a), Z.sha(b) == Z.sha(data)
        log(f"  {tool}: raw {r}, after the moves {len(a)}, decoded {rec['decoded'][tool]}")
        save()
    if "cm3" in sys.argv[2:]:
        # The moves were chosen for xz.  Ask CM3 itself: on the same folding, does any
        # single move, or any prefix of the chosen list, make its archive smaller?
        a0, _ = Z.fold(data, bits, dims)
        tries = [moves[:k] for k in range(1, len(moves))]
        tries += [[m] for m in Z.candidates(a0, bits, ((0, 0),) * 99) if m[0] != "shear" and [m] not in tries]
        best = (rec["raw"]["cm3"], None)
        for mvs in tries:
            n = len(Z.pack(data, bits, dims, mvs, "cm3")[0])
            log(f"    cm3 after [{'; '.join(Z.show(m) for m in mvs)}]: {n}")
            if n < best[0]:
                best = (n, mvs)
        if rec["puzzle"]["cm3"] < best[0]:
            best = (rec["puzzle"]["cm3"], moves)
        if best[1] is not None:
            arc, _ = Z.pack(data, bits, dims, best[1], "cm3")
            assert Z.sha(Z.unpack(arc)[0]) == Z.sha(data)
        rec["cm3_own_choice"] = {"bytes": best[0], "moves": [list(m) for m in best[1]] if best[1] else [],
                                 "tried": len(tries)}
        log(f"  cm3, its own choice among {len(tries)} lists: {best[0]} with "
            f"{[Z.show(m) for m in best[1]] if best[1] else 'no move'}")
    rec["seconds"] = round(time.time() - t0, 1)
    save()


if __name__ == "__main__":
    if sys.argv[1] == "--list":
        print(" ".join(JOBS))
    else:
        main(sys.argv[1])
