"""Keep going with formulas: N = F1 + R1, R1 = F2 + R2, ...  Does chaining formulas save space?

The file is one integer N. At every stage the residual R (start: R = N) is approximated by the formula
from a fixed family that agrees with it on the most leading bits:

    F(a, x) = a^x scaled to the bit length L of R      (2 <= a < 2^14, 1 <= x < 2^14: G = 2^28 formulas)

and the new residual is R' = |R - F| (plus a sign bit). The formulas are concatenated; the decoder reads
the last residual and adds the formulas back, last to first.

What one stage costs the decoder:   log2 G (which a, x)  +  1 (sign)  +  the new length L' (Elias gamma of L - L')
What one stage saves:               L - L'   (the leading bits the formula got right, plus the borrow)

Usage: python3 recursive.py INPUT OUT.json [--bytes 1024] [--stages 40]
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np

A_BITS = X_BITS = 14
G_BITS = A_BITS + X_BITS


def scaled_power(a, x, length):
    v = a ** x
    e = v.bit_length()
    return v >> (e - length) if e >= length else v << (length - e)


def best_formula(r):
    """Best (a, x) for residual r: float search on the mantissa, exact check of the top candidates."""
    length = r.bit_length()
    top = r >> max(0, length - 60)
    target = math.log2(top) - math.floor(math.log2(top))       # fractional log2 of r's mantissa
    xs = np.arange(1, 1 << X_BITS, dtype=np.float64)
    cands = []
    for a0 in range(2, 1 << A_BITS, 512):
        a = np.arange(a0, min(a0 + 512, 1 << A_BITS), dtype=np.float64)
        f = np.outer(np.log2(a), xs) % 1.0
        d = np.abs(f - target)
        d = np.minimum(d, 1 - d)
        idx = np.argpartition(d.ravel(), 8)[:8]
        for i in idx:
            cands.append((d.ravel()[i], int(a[i // len(xs)]), int(xs[i % len(xs)])))
    cands.sort()
    best = None
    for _, a, x in cands[:48]:
        f = scaled_power(a, x, length)
        rest = abs(r - f)
        if best is None or rest.bit_length() < best[2].bit_length():
            best = (a, x, rest, int(r < f))
    return best


def elias_gamma_bits(n):
    return 2 * int(math.log2(n)) + 1 if n > 0 else 1


def run(data, stages):
    r = int.from_bytes(data, "big")
    n0 = r.bit_length()
    chain, rows = [], []
    for s in range(stages):
        length = r.bit_length()
        if length < 64:
            break
        a, x, rest, neg = best_formula(r)
        saved = length - rest.bit_length()
        cost = G_BITS + 1 + elias_gamma_bits(max(saved, 1))
        bare = G_BITS                                   # even if the sign and the new length were free
        chain.append((a, x, neg, length))
        rows.append({"stage": s + 1, "formula": f"{a}^{x}", "bits_before": length, "bits_after": rest.bit_length(),
                     "explained_bits": saved, "cost_bits": cost, "net_bits": saved - cost,
                     "net_if_only_formula_paid": saved - bare})
        r = rest
    # decode: add the formulas back, last to first
    v = r
    for a, x, neg, length in reversed(chain):
        f = scaled_power(a, x, length)
        v = f - v if neg else f + v
    assert v == int.from_bytes(data, "big"), "chain does not reproduce the input"
    total_explained = sum(x["explained_bits"] for x in rows)
    total_cost = sum(x["cost_bits"] for x in rows)
    return {"input_bits": n0, "stages": len(rows), "formulas_tried_per_stage": 2 ** G_BITS,
            "explained_bits": total_explained, "cost_bits": total_cost, "net_bits": total_explained - total_cost,
            "net_if_only_formula_paid": total_explained - G_BITS * len(rows),
            "verified": True, "rows": rows}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("out")
    ap.add_argument("--bytes", type=int, default=1024)
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--stages", type=int, default=40)
    a = ap.parse_args()
    data = Path(a.input).read_bytes()[a.offset:a.offset + a.bytes]
    res = run(data, a.stages)
    res["input"] = Path(a.input).name
    Path(a.out).write_text(json.dumps(res, indent=1))
    for row in res["rows"]:
        print(row, flush=True)
    print({k: v for k, v in res.items() if k != "rows"})


if __name__ == "__main__":
    main()
