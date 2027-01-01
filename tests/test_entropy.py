"""The entropies printed beside the ten synthetic columns (experiments/numbers.py), derived a second time and without its formulas.

Each column is a source of independent rows (the random walk: of independent steps). The entropy of a row is that of the value drawn, provided the
text of a row names the value and nothing else, which is checked here by counting distinct texts. Where the experiment uses a density at the points of
a grid, this file integrates the density over each cell of the grid; where it writes 25 bits for a 32-bit float, this file counts how many of the 2^53
outcomes of random() round to each float.
"""
import math
import random
import struct
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments import numbers as N  # noqa: E402


def single(v):
    return struct.unpack("<f", struct.pack("<f", v))[0]


def entropy(masses):
    s = math.fsum(masses)
    return -math.fsum(m / s * math.log2(m / s) for m in masses if m > 0)


def normal(a, b, sigma):
    """mass of a normal distribution with mean 0 between a and b"""
    return (math.erf(b / sigma / math.sqrt(2)) - math.erf(a / sigma / math.sqrt(2))) / 2


def rounded_normal(sigma, shift=0.0, reach=12):
    """entropy of round(shift + g), g normal with deviation sigma (in units of the grid)"""
    n = int(reach * sigma)
    return entropy([normal(i - 0.5 - shift, i + 0.5 - shift, sigma) for i in range(-n, n + 1)])


# ---------------------------------------------------------------- k / 2^Q rounded to P significant bits, ties to even


def by_count(P, Q):
    """(how many k, how many values have that many): derived by hand, checked below against a count of every k"""
    out = [(1, 1 << P)]                                   # k below 2^P is a float already: one k each, zero included
    for n in range(P + 1, Q + 1):                         # k with n bits: the floats are u apart
        u = 1 << (n - P)
        out.append((u - 1, 1 << (P - 2)))                 # odd significand: the two ties go to the neighbours
        out.append((u + 1, (1 << (P - 2)) - 1))           # even significand, not a power of two: both ties come here
        out.append((1 + u // 2 + (u // 4 if n - 1 > P else 0), 1))   # a power of two: the floats below it are u/2 apart
    out.append(((1 << (Q - P)) // 2, 1))                  # what rounds up to 1
    return out


def every_k(P, Q):
    c = Counter()
    for k in range(1 << Q):
        n = k.bit_length()
        if n > P:
            sh = n - P
            m, r, half = k >> sh, k & ((1 << sh) - 1), 1 << (sh - 1)
            k = (m + (r > half or (r == half and m & 1))) << sh
        c[k] += 1
    return Counter(c.values())


def float_entropy(P=24, Q=53):
    c = by_count(P, Q)
    assert sum(k * n for k, n in c) == 1 << Q
    return -math.fsum(n * k / 2 ** Q * (math.log2(k) - Q) for k, n in c), sum(n for _, n in c)


def main():
    made = N.columns()
    bits = {name: b for name, (_, b) in made.items()}
    text = {name: t.decode().splitlines() for name, (t, _) in made.items()}
    want = {}

    # the float: the hand count is right on small formats, and rounding in Python is the rounding of the count
    for P, Q in ((3, 8), (4, 10), (4, 12), (5, 12), (6, 14), (7, 16)):
        got, c = Counter(), by_count(P, Q)
        for k, n in c:
            got[k] += n
        assert got == every_k(P, Q), (P, Q)
    r = random.Random(7)
    for _ in range(20000):                                # struct rounds as every_k does: the nearest float, and of two the even one
        k = r.getrandbits(53)
        n = k.bit_length()
        sh = max(n - 24, 0)
        m, rest, half = k >> sh, k & ((1 << sh) - 1), (1 << sh) >> 1
        up = sh and (rest > half or (rest == half and m & 1))
        assert single(k / 2 ** 53) == ((m + up) << sh) / 2 ** 53
    h, values = float_entropy()
    assert abs(h - 25) < 1e-7 and values == 260046849, (h, values)
    want["32-bit float"] = h
    floats = {t: single(float(t)) for t in text["32-bit float"]}
    assert all("%.15g" % f == t for t, f in floats.items()) and len(set(floats.values())) == len(floats)   # a text names one float, and no two the same

    # the uniform column: 10^6 + 1 texts, the two ends with half the mass of the others
    want["uniform, six digits"] = entropy([1] * (10 ** 6 - 1) + [0.5, 0.5])

    # the three normal columns: the density integrated over each cell of the grid
    want["normal, two decimals"] = rounded_normal(1000)
    want["random walk, two decimals"] = rounded_normal(100)
    # y = round(7.3 x + g) / 10: 7.3 x has a fraction that depends on x, so the grid is shifted; the mean over the ten shifts
    shifts = [(7.3 * x) % 1 for x in range(10)]
    want["y = 0.73 x + noise"] = math.log2(10 ** 4) + sum(rounded_normal(50, s) for s in shifts) / 10

    # one value of a finite set, all equally likely: the text must tell the values apart
    prices = [p / 100 for p in range(100, 10000)]
    assert len({"%.15g" % math.log(p) for p in prices}) == len({"%.15g" % single(math.log(p)) for p in prices}) == 9900
    want["logarithm of a price"] = want["the same as a 32-bit float"] = math.log2(9900)
    assert len({"%.15g" % math.sqrt(n) for n in range(1, 5000)}) == 4999
    want["square root"] = math.log2(4999)
    assert len({repr(k / 365) for k in range(1, 3650)}) == 3649
    want["count / 365"] = math.log2(3649)
    assert all(len({repr(k / n) for k in range(1, n)}) == n - 1 for n in range(20, 1000))
    want["n, count / n"] = entropy([1 / 980 / (n - 1) for n in range(20, 1000) for _ in range(n - 1)])

    assert set(want) == set(bits)
    for name, b in bits.items():
        assert abs(want[name] - b) < 2e-3, (name, b, want[name])
    print("OK: the ten entropies, each within 0.002 bits of a second derivation; a float drawn by single(random()) holds "
          f"{want['32-bit float']:.9f} bits and takes one of {values:,} values")


if __name__ == "__main__":
    main()
