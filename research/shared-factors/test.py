"""Exact inverse of every split, planted hidden units, round trips of awkward tables."""
import random
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_factors as T  # noqa: E402

rng = random.Random(1)
for _ in range(2000):
    m = Fraction(rng.randrange(2, 2000), rng.choice((1, 1, 50, 100, 3)))
    if m <= 1:
        continue
    o, v = rng.randrange(-500, 500), rng.randrange(-10 ** 9, 10 ** 9)
    q, r = T.split(np.array([v], np.int64), m, o)
    assert T.unsplit(int(q[0]), int(r[0]), m, o) == v
    assert m.denominator > 1 or 0 <= int(r[0]) < m
tree = T.Node(86400, -7, T.Leaf(True), T.Node(Fraction(127, 50), 0, T.Leaf(False), T.Leaf(False)))
back, at = T.unpack(tree.pack(), 0)
assert at == len(tree.pack()) and back.show() == tree.show()
v = np.array([rng.randrange(-10 ** 8, 10 ** 8) for _ in range(500)], np.int64)
assert tree.back([c.tolist() for c in tree.leaves(v)]) == v.tolist()

days = sorted(rng.randrange(400) for _ in range(3000))
rows = [f"{1600000000 + d * 86400 + rng.randrange(8, 18) * 3600 + rng.randrange(4) * 900},{round(rng.randrange(400, 5000) * 2.54)},{rng.random():.4f},{rng.choice('abc')}"
        for d in days]
plain = ("t,cm,x,s\n" + "\n".join(rows) + "\n").encode()
out, info = T.encode(plain)
assert T.decode(out) == plain
kinds = {t["column"]: t for t in info["trees"]}
assert kinds["t"]["kind"] == "factor" and kinds["cm"]["kind"] == "factor" and "2.54" in kinds["cm"]["tree"], info
odd = plain.replace(b"a\n", b"a,7\n", 3).replace(b"1600", b"x1600", 5) + b"1,2\n\n"
for data in (b"", b"a,b\n", odd, bytes(range(256)) * 20, plain.replace(b",", b"\t")):
    out, _ = T.encode(data)
    assert T.decode(out) == data
r = random.Random(1)                                     # found in review: a quote left open in the last cell
off = [r.randrange(3) for _ in range(400)]
base = b"".join(b"x,%d\n" % (1600000000 + 3600 * i + 900 * off[i]) for i in range(400))
for tail in (b'x,"', b'x,5"', b'x,"\n'):
    out, _ = T.encode(base + tail)
    assert T.decode(out) == base + tail
print("shared factors: splits, trees, planted units, round trips OK")
