"""Columns that a formula regenerates: store the few numbers of the formula and the small errors.

The forest-cover table has three hillshade columns. They were computed from two other columns, aspect a and slope s (whole
degrees), by the illumination formula

    h = scale * ( sin(alt) cos(s) + cos(alt) sin(s) cos(az - a) ) + offset

for three sun positions. The parameters are fitted on the first rows and stored in the stream. The rounding of a and s hides
fractions of a degree: every row starts with 81 equally likely (a, s) fractions, and each hillshade that is known removes the
fractions that do not fit, so the second and third column are predicted better than the first. A value is written as its rank
among the whole numbers sorted by distance to the prediction (0 = nearest), in the same place in the row. Everything is
integer arithmetic (the sines come from an integer Taylor series), so the decoder repeats it exactly on any machine.

    python3 formula_columns.py encode IN OUT | decode IN OUT        [--mode formula|lookup|shuffled]
"""
import argparse
import json
import re
import struct
import sys
from pathlib import Path

import numpy as np

MAGIC = b"FCL1"
ASPECT, SLOPE, SHADE = 1, 2, (6, 7, 8)
K = 9                                                    # fractions of a degree per axis
SUB = 64                                                 # angles in 1/64 degree
BITS = 28                                                # fixed point of the sines
PI = 3373259426                                          # pi * 2^30, for the integer Taylor series
CELL = re.compile(rb"0|[1-9][0-9]{0,2}")
TOP = 255
GAUSS = None


def isin_table():
    """sin of every 1/64 degree of a full turn, integers scaled by 2^28."""
    n = 360 * SUB
    out = np.zeros(n + 1, np.int64)
    for k in range(n // 4 + 1):
        x = (PI * k * 2 // n) << 30                      # angle in radians * 2^60
        x >>= 0
        term = total = x
        for j in range(1, 14):
            term = -(term * x >> 60) * x // ((2 * j) * (2 * j + 1)) >> 60
            total += term
        out[k] = (total + (1 << 31)) >> 32
    q = n // 4
    for k in range(q + 1, n + 1):
        out[k] = out[2 * q - k] if k <= 2 * q else -out[k - 2 * q]
    return out


SIN = isin_table()


def sin(i):
    return SIN[np.mod(i, 360 * SUB)]


def cos(i):
    return SIN[np.mod(i + 90 * SUB, 360 * SUB)]


def offsets():
    f = (np.arange(K) * 2 + 1 - K) * SUB // (2 * K)
    return np.repeat(f, K), np.tile(f, K)


def shade(par, a, s):
    """Illumination in 1/256 units for every (a, s) fraction; par = [azimuth, altitude, da, ds in 1/64 degree, scale, offset in 1/256]."""
    az, alt, da, ds, scale, off = (int(v) for v in par)
    fa, fs = offsets()
    A = (a[:, None] * SUB + da + fa)
    S = (s[:, None] * SUB + ds + fs)
    part = (sin(np.array(alt)) * cos(S) >> BITS) + (cos(np.array(alt)) * (sin(S) * cos(az - A) >> BITS) >> BITS)
    h = (part * scale >> BITS) + off
    return np.clip(h, 0, TOP * 256)


def weight_table():
    """Integer weight of a fraction by its distance to the known value (in 1/16): a fixed bell curve by integer recurrence."""
    w = [1 << 16]
    for k in range(1, 40):
        w.append(max(1, w[-1] * (1000 - 40 * k) // 1000) if 40 * k < 1000 else 1)
    return np.array(w, np.int64)


W = weight_table()


def rank_of(v, m):
    """Rank of the whole number v among 0..TOP sorted by distance to m (1/256 units), ties to the smaller."""
    v = v.astype(np.int64)
    d = np.abs(v * 256 - m)
    # numbers strictly nearer, plus the equally near smaller one
    lo = -((d - m) // 256) if False else None
    below = np.floor_divide(m, 256)                      # candidates below or at m: below, below-1, ...
    r = np.where(v <= below, 2 * (below - v), 0)
    first_low = (m - below * 256) <= ((below + 1) * 256 - m)
    r_low = 2 * (below - v) + np.where(first_low, 0, 1)
    r_high = 2 * (v - below - 1) + np.where(first_low, 1, 0)
    # near an end of 0..TOP one side runs out: plain counting
    nl, nh = below + 1, TOP - below
    r_low = np.where(below - v >= nh + np.where(first_low, 0, 0), np.minimum(r_low, (below - v) + nh), r_low)
    r_high = np.where(v - below - 1 >= nl, (v - below - 1) + nl, r_high)
    return np.where(v <= below, np.minimum(r_low, below - v + nh), np.minimum(r_high, v - below - 1 + nl))


def value_of(r, m):
    r = r.astype(np.int64)
    below = np.floor_divide(m, 256)
    first_low = (m - below * 256) <= ((below + 1) * 256 - m)
    nl, nh = below + 1, TOP - below
    both = np.minimum(nl, nh)
    low_side = np.where(first_low, r % 2 == 0, r % 2 == 1)
    inside = r < 2 * both
    v_in = np.where(low_side, below - r // 2, below + 1 + r // 2)
    v_out = np.where(nl > nh, below - (r - nh), below + 1 + (r - nl))
    return np.where(inside, v_in, v_out)


def predictions(a, s, params, known):
    """For each shade column: the prediction in 1/256, given the columns before it. known(k, m) returns the true values."""
    n = len(a)
    for start in range(0, n, 20000):
        cut = slice(start, min(n, start + 20000))
        w = np.full((cut.stop - start, K * K), 1 << 16, np.int64)
        for k in range(3):
            h = shade(params[k], a[cut], s[cut])
            m = (w * h).sum(1) // w.sum(1)
            v = known(k, cut, m)
            d = np.minimum(np.abs(v[:, None] * 256 - h) >> 4, len(W) - 1)
            w = np.maximum(1, w * W[d] >> 16)


def lookup(key, values, known):
    """Control: no formula. Predict the value seen last with the same aspect and slope."""
    last = {}
    out = np.zeros(len(key), np.int64)
    for i, q in enumerate(key):
        m = last.get(q, 128)
        out[i] = m * 256
        last[q] = known(i, m)
    return out


def fit(a, s, Y):
    """Parameters by least squares on a sample (encoder only; the result is rounded and stored)."""
    from scipy.optimize import least_squares
    params = []
    t = slice(0, len(a), max(1, len(a) // 10000))
    for k, (az, alt) in enumerate(((114, 59), (180, 60), (250, 40))):
        def f(q):
            A, S = np.radians(a[t] + q[4]), np.radians(s[t] + q[5])
            return np.clip(q[2] * (np.sin(q[1]) * np.cos(S) + np.cos(q[1]) * np.sin(S) * np.cos(q[0] - A)) + q[3], 0, 254) - Y[t, k]
        q = least_squares(f, [np.radians(az), np.radians(alt), 254, 0, 0.0, 0.0], loss="soft_l1",
                          bounds=([0, 0, 200, -10, -3, -3], [2 * np.pi, np.pi / 2, 300, 10, 3, 3])).x
        params.append([round(np.degrees(q[0]) * SUB), round(np.degrees(q[1]) * SUB), round(q[4] * SUB), round(q[5] * SUB),
                       round(q[2] * 256), round(q[3] * 256)])
    return params


def parse(data):
    """Rows as field lists; the rows whose five fields are canonical numbers in range."""
    rows = data.split(b"\n")
    good = []
    for i, r in enumerate(rows):
        f = r.split(b",", SHADE[-1] + 1)
        if len(f) == SHADE[-1] + 2 and all(CELL.fullmatch(f[c]) and int(f[c]) <= 360 for c in (ASPECT, SLOPE, *SHADE)):
            if all(int(f[c]) <= TOP for c in SHADE):
                good.append((i, f))
    return rows, good


def encode(data, mode):
    rows, good = parse(data)
    a = np.array([int(f[ASPECT]) for _, f in good], np.int64)
    s = np.array([int(f[SLOPE]) for _, f in good], np.int64)
    Y = np.array([[int(f[c]) for c in SHADE] for _, f in good], np.int64)
    pa, ps = a, s
    if mode == "shuffled":                               # control: the formula gets the aspect and slope of another row
        o = np.random.default_rng(1).permutation(len(a))
        pa, ps = a[o], s[o]
    ranks = np.zeros_like(Y)
    if mode == "lookup":
        params = [[0] * 6] * 3
        for k in range(3):
            m = lookup(list(zip(a.tolist(), s.tolist())), None, lambda i, _: int(Y[i, k]))
            ranks[:, k] = rank_of(Y[:, k], m)
    else:
        params = fit(a, s, Y)

        def known(k, cut, m):
            ranks[cut, k] = rank_of(Y[cut, k], m)
            return Y[cut, k]
        predictions(pa, ps, params, known)
    for (i, f), r in zip(good, ranks.tolist()):
        for c, v in zip(SHADE, r):
            f[c] = b"%d" % v
        rows[i] = b",".join(f)
    ok = {i for i, _ in good}
    raw = [i for i in range(len(rows)) if i not in ok]
    head = MAGIC + bytes([("formula", "lookup", "shuffled").index(mode)]) + b"".join(struct.pack("<6i", *p) for p in params)
    head += struct.pack("<I", len(raw)) + b"".join(struct.pack("<I", i) for i in raw)
    return head + b"\n".join(rows), {"rows": len(good), "rows_left_alone": len(raw), "header_bytes": len(head), "params": params,
                                     "rank0_share": [round(float((ranks[:, k] == 0).mean()), 4) for k in range(3)]}


def decode(t):
    assert t[:4] == MAGIC
    mode = t[4]
    assert mode != 2, "the shuffled control is not decodable without the shuffle"
    params = [struct.unpack_from("<6i", t, 5 + 24 * k) for k in range(3)]
    at = 5 + 72
    n = struct.unpack_from("<I", t, at)[0]
    raw = set(struct.unpack_from("<%dI" % n, t, at + 4))
    rows = t[at + 4 + 4 * n:].split(b"\n")
    good = [(i, r.split(b",", SHADE[-1] + 1)) for i, r in enumerate(rows) if i not in raw]
    a = np.array([int(f[ASPECT]) for _, f in good], np.int64)
    s = np.array([int(f[SLOPE]) for _, f in good], np.int64)
    ranks = np.array([[int(f[c]) for c in SHADE] for _, f in good], np.int64)
    Y = np.zeros_like(ranks)
    if mode == 1:
        for k in range(3):
            def known(i, m):
                Y[i, k] = int(value_of(ranks[i:i + 1, k], np.array([m * 256]))[0])
                return int(Y[i, k])
            lookup(list(zip(a.tolist(), s.tolist())), None, known)
    else:
        def known(k, cut, m):
            Y[cut, k] = value_of(ranks[cut, k], m)
            return Y[cut, k]
        predictions(a, s, params, known)
    for (i, f), v in zip(good, Y.tolist()):
        for c, x in zip(SHADE, v):
            f[c] = b"%d" % x
        rows[i] = b",".join(f)
    return b"\n".join(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("encode", "decode"))
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--mode", choices=("formula", "lookup", "shuffled"), default="formula")
    a = p.parse_args()
    if a.action == "encode":
        out, info = encode(a.input.read_bytes(), a.mode)
        print(json.dumps(info))
    else:
        out = decode(a.input.read_bytes())
    a.output.write_bytes(out)


if __name__ == "__main__":
    sys.exit(main())
