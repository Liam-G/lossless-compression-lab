"""Shortest move lists per 3-byte block, uncompressed, then a standard compressor.

For each file (first 1,048,575 bytes) the program work/blocklists writes the
shortest list of every block of the 24-bit puzzle (4 x 6 torus, rotations
and XOR, 80 moves).  The lists are compressed with the same tools as the
file itself.  Every compressed list is decompressed, turned back into
blocks by the same program and compared with the input.
"""
import hashlib
import json
import math
import os
import subprocess

import numpy as np

import puzzle as Z

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.environ.get("CORPUS") or os.path.join(HERE, "..", "..", "..", "corpus")
W = os.path.join(HERE, "work")
N = 1048575
FILES = {"enwik8": "enwik8/enwik8", "dickens": "silesia/dickens", "ptt5": "canterbury/ptt5",
         "kennedy": "canterbury/kennedy.xls", "mr": "silesia/mr", "x-ray": "silesia/x-ray",
         "random": None}


def entropy_bytes(b):
    c = np.bincount(np.frombuffer(b, dtype=np.uint8), minlength=256)
    c = c[c > 0]
    return float(-(c * np.log2(c / c.sum())).sum() / 8)


def gamma_len(v):
    return 2 * (v.bit_length() - 1) + 1


def main():
    tools = ["xz", "zstd"] + (["cm3"] if Z.CM3 else [])
    exe = os.path.join(W, "blocklists")
    p = lambda n: os.path.join(W, n)
    res = {}
    for name, path in FILES.items():
        data = open(os.path.join(C, path) if path else p("random.bin"), "rb").read(N)
        open(p("bl_in"), "wb").write(data)
        info = json.loads(subprocess.run([exe, "c", p("bl_in"), p("bl_var"), p("bl_fixed")],
                                         check=True, capture_output=True, text=True).stdout)
        var, fixed = open(p("bl_var"), "rb").read(), open(p("bl_fixed"), "rb").read()
        width = info["deepest"] + 1
        body = np.frombuffer(fixed[:-1], dtype=np.uint8).reshape(-1, width)
        planes = body.T.tobytes()
        # the census price of the same lists: start + number of moves + moves, uniform
        lens = (body[:, 1:] != 255).sum(axis=1)
        uniform_bits = sum((1 + math.log2(6) + gamma_len(int(k) + 1) + int(k) * math.log2(info["moves_in_puzzle"]))
                           for k in lens.tolist())
        rec = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), **info,
               "moves_per_block": info["moves"] / info["blocks"],
               "list_at_uniform_price": uniform_bits / 8,
               "order0_entropy": {"file": entropy_bytes(data), "list": entropy_bytes(var)},
               "file": {}, "list_var": {}, "list_fixed": {}, "list_planes": {}, "list": {}}
        for tool in tools:
            comp, decomp = Z.COMPRESSORS[tool]
            rec["file"][tool] = len(comp(data))
            for label, b in (("list_var", var), ("list_fixed", fixed), ("list_planes", planes)):
                arc = comp(b)
                back = decomp(arc)
                if label == "list_planes":      # one extra byte says how many slots a block has
                    back = np.frombuffer(back, dtype=np.uint8).reshape(width, -1).T.tobytes() + bytes([width - 1])
                    arc_len = len(arc) + 1
                else:
                    arc_len = len(arc)
                open(p("bl_back"), "wb").write(back)
                subprocess.run([exe, "d" if label == "list_var" else "D", p("bl_back"), p("bl_out")], check=True)
                assert open(p("bl_out"), "rb").read() == data, (name, tool, label)
                rec[label][tool] = arc_len
            rec["list"][tool] = min(rec[k][tool] for k in ("list_var", "list_fixed", "list_planes"))
        res[name] = rec
        print(f"{name}: {rec['moves_per_block']:.2f} moves a block, list {info['var_bytes']} B uncompressed, "
              f"uniform price {rec['list_at_uniform_price']:.0f}; "
              + "; ".join(f"{t}: file {rec['file'][t]}, list {rec['list'][t]}" for t in tools), flush=True)
        json.dump(res, open(os.path.join(HERE, "results", "blocklists.json"), "w"), indent=1)
    for n in ("bl_in", "bl_var", "bl_fixed", "bl_back", "bl_out", "bl_out2"):
        if os.path.exists(p(n)):
            os.remove(p(n))


if __name__ == "__main__":
    main()
