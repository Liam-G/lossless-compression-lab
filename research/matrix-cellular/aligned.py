"""Pipeline B at its best: the bit grid's width set to the data's own record length.

Pipeline B lays a file's bits in rows of 512 bits, whatever the file. On a file made of fixed-length records
(a star catalogue, a spreadsheet, a fax page) a row of 8 x P bits, P = the record length, puts the same field
of every record in the same columns. If the records share structure, M = U V xor E should then find it.

For each input: rank-k GF(2) factors (k = 1, 2, 4, 8) on a grid of width 8P (aligned) and of width 512
(pipeline B as it was), with the order-0 cost of E plus U, V, and the real size of U, V, E through xz and
PPMd, against the same tools on the original bytes. Every factorisation is checked to rebuild the input.

Usage: python3 aligned.py OUT.json FILE:PERIOD [FILE:PERIOD ...] [--bytes 1048576]
"""
import argparse
import json
from pathlib import Path

import numpy as np

from pipeline import fit, mask_cost_bits, sizes


def grid(data, width_bits):
    bits = np.unpackbits(np.frombuffer(data, np.uint8))
    h = len(bits) // width_bits
    return bits[: h * width_bits].reshape(h, width_bits).astype(np.uint8)


def study(data, width_bits):
    m = grid(data, width_bits)
    h, w = m.shape
    used = h * w // 8
    base = sizes(data[:used])
    rows = [{"k": 0, "e_ones": int(m.sum()), "order0_bytes": round(mask_cost_bits(m) / 8),
             "xz": base["xz -9e"], "PPMd": base["PPMd"]}]
    for k in (1, 2, 4, 8):
        u, v, e = fit(m, k)
        assert np.array_equal(((u.astype(np.int64) @ v) % 2).astype(np.uint8) ^ e, m)
        blob = np.packbits(u).tobytes() + np.packbits(v).tobytes() + np.packbits(e).tobytes()
        s = sizes(blob)
        rows.append({"k": k, "e_ones": int(e.sum()),
                     "order0_bytes": round((mask_cost_bits(e) + k * (h + w)) / 8),
                     "xz": s["xz -9e"], "PPMd": s["PPMd"]})
    return {"width_bits": w, "rows_in_grid": h, "bytes": used, "results": rows}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--bytes", type=int, default=1 << 20)
    a = ap.parse_args()
    out = []
    for spec in a.inputs:
        path, period = spec.rsplit(":", 1)
        data = Path(path).read_bytes()[: a.bytes]
        for label, width in (("aligned", 8 * int(period)), ("width 512", 512)):
            r = study(data, width) | {"input": Path(path).name, "period_bytes": int(period), "grid": label}
            out.append(r)
            print(json.dumps(r), flush=True)
            Path(a.out).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
