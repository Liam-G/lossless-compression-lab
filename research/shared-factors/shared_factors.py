"""Shared-factor trees: split every number of a column by one factor, then split the parts again.

A number v of a column becomes q and r with v = o + round(m * q) + r. The factor m and the offset o are the same for the whole
column, so their cost is paid once. q and r are columns again and can be split again; a part is stored as it is or as the
difference from the row above. Everything is integer arithmetic.

Nothing is told about the table: factors are guessed from the numbers (peaks of the spectrum of the values, common gaps between
values, a list of small numbers and clock units). A tree is kept only if xz of the whole table, trees included, gets smaller.
kinds="ten" allows only powers of ten as factors (and differences): the control.

    python3 shared_factors.py encode IN OUT | decode IN OUT | show IN
"""
import json
import lzma
import math
import sys
import zlib
from fractions import Fraction
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
for d in ("lattice-prediction", "formula-search"):
    sys.path.insert(0, str(HERE.parent / d))
import auto_table  # noqa: E402
import formula_search as S  # noqa: E402

MAGIC, ESC, MARGIN = b"FT1", b"~", 0.0025
TENS = [10, 100, 1000, 10000]
UNITS = [60, 90, 100, 120, 128, 144, 180, 256, 360, 365, 400, 512, 1000, 1024, 1440, 3600, 10000, 65536, 86400, 604800, 1 << 20, 1 << 24]
FILTER = [{"id": lzma.FILTER_LZMA2, "preset": 6, "lc": 0, "lp": 0, "pb": 0}]
DEPTH, TOP, SAMPLE = 3, 4, 4000


# ---------------------------------------------------------------- splitting and its inverse

def split(v, m, o):
    """q and r (integer arrays or lists) with v = o + round(m q) + r; r >= 0 for a whole m, signed for a fraction."""
    w = v - o
    if m.denominator == 1:
        m = m.numerator
        q = w // m
        return q, w - q * m
    a, b = m.numerator, m.denominator
    q = (2 * w * b + a) // (2 * a)
    return q, w - (2 * q * a + b) // (2 * b)


def unsplit(q, r, m, o):
    a, b = m.numerator, m.denominator
    return o + (2 * q * a + b) // (2 * b) + r


class Leaf:
    def __init__(self, delta):
        self.delta = delta

    def leaves(self, v):
        """Columns of integers in order; a difference column starts from 0."""
        return [np.diff(v, prepend=np.zeros(1, v.dtype)) if self.delta else v]

    def back(self, cols):
        v = cols.pop(0)
        if not self.delta:
            return v
        out, s = [], 0
        for x in v:
            s += x
            out.append(s)
        return out

    def pack(self):
        return bytes([int(self.delta)])

    def show(self):
        return "Δ" if self.delta else "•"

    def count(self):
        return 1


class Node:
    def __init__(self, m, o, q, r):
        self.m, self.o, self.q, self.r = Fraction(m), int(o), q, r

    def leaves(self, v):
        q, r = split(v, self.m, self.o)
        return self.q.leaves(q) + self.r.leaves(r)

    def back(self, cols):
        q = self.q.back(cols)
        r = self.r.back(cols)
        return [unsplit(a, b, self.m, self.o) for a, b in zip(q, r)]

    def pack(self):
        return bytes([2]) + S.coefficient(self.m) + bytes([int(self.o < 0)]) + S.varint(abs(self.o)) + self.q.pack() + self.r.pack()

    def show(self):
        return f"({float(self.m):.8g}" + (f" from {self.o}" if self.o else "") + f": {self.q.show()} , {self.r.show()})"

    def count(self):
        return self.q.count() + self.r.count()


def unpack(t, at):
    if t[at] < 2:
        return Leaf(t[at] == 1), at + 1
    m, at = S.read_coefficient(t, at + 1)
    neg = t[at]
    o, at = S.read_varint(t, at + 1)
    q, at = unpack(t, at)
    r, at = unpack(t, at)
    return Node(m, -o if neg else o, q, r), at


# ---------------------------------------------------------------- search

def text(v):
    return b"\n".join([b"%d" % x if x else b"" for x in v.tolist()])


def cost(v):
    return len(lzma.compress(text(v), format=lzma.FORMAT_RAW, filters=FILTER))


def quick(v):
    v = v[:SAMPLE]
    return min(len(zlib.compress(text(x), 6)) for x in (v, np.diff(v, prepend=v[:1])))


def leaf(v):
    a, b = cost(v), cost(np.diff(v, prepend=np.zeros(1, v.dtype)))
    return (b, Leaf(True)) if b < a else (a, Leaf(False))


def peaks(u):
    """Factors that show as peaks of the spectrum of a set of integers."""
    span = int(u[-1] - u[0])
    if not 8 <= span <= 1 << 21 or len(u) < 24:
        return set()
    h = np.zeros(span + 1)
    h[u - u[0]] = 1
    n = 1 << int(math.ceil(math.log2(span + 1))) + 1
    f = np.abs(np.fft.rfft(h - h.mean(), n))
    f[:max(4, n // max(2, span // 2))] = 0
    out = set()
    for i in np.argsort(-f)[:10].tolist():
        if i < 4:
            continue
        c = n / i
        out.add(Fraction(round(c)))
        w = c * c / n / 2
        for d in range(1, 6):                            # shortest decimal inside the resolution of the spectrum
            x = round(c, d)
            if abs(x - c) <= w:
                out.add(Fraction(round(x * 10 ** d), 10 ** d))
                break
    return out


def guesses(v, kinds):
    u = np.unique(v)
    span = int(u[-1] - u[0])
    if kinds == "ten":
        return [Fraction(m) for m in TENS if m <= span]
    out = {Fraction(m) for m in [*range(2, 51), *UNITS]} | peaks(u)
    d, k = np.unique(np.diff(u), return_counts=True)
    out |= {Fraction(int(x)) for x in d[np.argsort(-k)[:6]]}
    if len(d) > 24:
        out |= peaks(d)
    g = int(np.gcd.reduce(u - u[0]))
    out.add(Fraction(g))
    big = int(np.abs(v).max())
    return [m for m in out if 1 < m <= max(2, span) and not (m.denominator > 1 and big * m.denominator * 4 > 1 << 50)]


def grow(v, kinds, depth=0):
    """((cost, tree), (cost, tree) or None): the best tree for a column of integers, and the best one with an exact factor.

    Exact means that the remainder is 0 in at least 95% of the rows: a hidden unit, not a nicer way to write the digits."""
    best, exact = leaf(v), None
    if depth >= DEPTH or len(np.unique(v[:50000])) < 12:
        return best, exact
    here, top = best[0], []
    for m in guesses(v, kinds):
        for o in sorted({0, int(v.min())}):
            q, r = split(v, m, o)
            a, b = quick(q), quick(r)
            top.append((a + b - (1 << 30 if sure(r) else 0), float(m), o, m))
    top.sort()
    half = TOP // 2
    top = top[:half] + sorted(top[half:], key=lambda q: q[0] % (1 << 30))[:TOP - half]  # some exact ones, and the cheapest
    for _, _, o, m in top:
        q, r = split(v, m, o)
        if len(np.unique(q[:50000])) < 2:
            continue
        a, b = leaf(q), leaf(r)
        qs, rs = (a, None), (b, None)
        if a[0] + b[0] < 1.02 * here:
            qs, rs = grow(q, kinds, depth + 1), grow(r, kinds, depth + 1)
        pairs = [(qs[0], rs[0], sure(r))] + [(x, y, True) for x, y in ((qs[1], rs[0]), (qs[0], rs[1])) if x and y]
        for x, y, e in pairs:
            n = Node(m, o, x[1], y[1])
            c = x[0] + y[0] + len(n.pack()) - len(x[1].pack()) - len(y[1].pack())
            if c < best[0]:
                best = c, n
            if e and (exact is None or c < exact[0]):
                exact = c, n
    return best, exact


def sure(r):
    return np.count_nonzero(r == 0) >= 0.95 * len(r)


# ---------------------------------------------------------------- tables

def stream(delim, k, trees, columns, rows):
    """Cells of the treated columns become the cells of their leaves, in place."""
    head = MAGIC + delim + S.varint(k) + S.varint(len(trees))
    for t in sorted(trees):
        head += S.varint(t) + S.packed(columns[t]) + trees[t].pack()
    body = [r for r in rows if len(r) == k]
    new = {}
    for t, tree in trees.items():
        good = [i for i, x in enumerate(columns[t].v) if x is not None]
        n = tree.count()
        cells = [[ESC + r[t]] + [b""] * (n - 1) for r in body]
        parts = tree.leaves(np.array([columns[t].v[i] for i in good], np.int64))
        for j, p in enumerate(parts):
            for i, x in zip(good, p.tolist()):
                cells[i][j] = b"%d" % x if x else b""
        new[t] = cells
    wide = k + sum(t.count() - 1 for t in trees.values())
    if any(len(r) == wide != k for r in rows):
        return None
    out, i = [], 0
    for r in rows:
        if len(r) == k:
            q = []
            for c, x in enumerate(r):
                q += new[c][i] if c in new else [x]
            r = q
            i += 1
        out.append(r)
    return head + S.join(out, delim)


def decode(t):
    if t[:1] == b"\0":
        return t[1:]
    assert t[:3] == MAGIC
    delim = t[3:4]
    k, at = S.read_varint(t, 4)
    n, at = S.read_varint(t, at)
    trees, formats = {}, {}
    for _ in range(n):
        c, at = S.read_varint(t, at)
        formats[c], at = S.read_format(t, at)
        trees[c], at = unpack(t, at)
    rows = S.split(t[at:], delim)
    wide = k + sum(x.count() - 1 for x in trees.values())
    body = [r for r in rows if len(r) == wide]
    back, at = {}, 0
    for c in range(k):
        if c not in trees:
            back[c] = [r[at] for r in body]
            at += 1
            continue
        m = trees[c].count()
        cells = [r[at:at + m] for r in body]
        at += m
        good = [i for i, q in enumerate(cells) if q[0][:1] != ESC]
        values = trees[c].back([[int(cells[i][j] or 0) for i in good] for j in range(m)])
        col = S.Column([], formats[c])
        out = [q[0][1:] for q in cells]
        for i, v in zip(good, values):
            out[i] = col.text(col.spot(v))
        back[c] = out
    i, out = 0, []
    for r in rows:
        if len(r) == wide:
            r = [back[c][i] for c in range(k)]
            i += 1
        out.append(r)
    return S.join(out, delim)


def shrink(v):
    """Columns with at least 300 numbers, 24 different, that fit 52 bits."""
    g = [x for x in v if x is not None]
    if len(g) < 300 or max(map(abs, g)) >= 1 << 52:
        return None
    a = np.array(g, np.int64)
    return a if len(np.unique(a)) >= 24 else None


def encode(data, kinds="all", log=None):
    got = S.load(data)
    none = {"trees": []}
    if not got:
        return b"\0" + data, none
    delim, rows, k = got
    body, columns = S.columns_of(rows, k)
    names = [c.decode("utf-8", "replace").strip().strip('"') for c in body[0]]
    _, layout = auto_table.encode(data)

    def size(s, extra=0):
        if s is None:
            return math.inf
        f = layout and (layout[0], layout[1] + extra, layout[2])
        return min(S.lz(s), S.lz(S.route(s, *f))) if f else S.lz(s)
    best = start = size(b"\0" + data)
    todo = []
    for t, c in enumerate(columns):
        v = shrink(c.v) if c.kind == "number" else None
        if v is None:
            continue
        ten, tree10 = grow(v, "ten")[0]
        price, tree = (grow(v, kinds)[1] or (math.inf, None)) if kinds != "ten" else (ten, tree10)
        raw = cost(v)
        options = []
        if ten < raw:
            options.append((raw - ten, "ten", tree10))
        if kinds != "ten" and price < min(raw, ten):
            options.append((raw - price, "factor", tree))
        if options:
            todo.append((max(o[0] for o in options), t, options))
    todo.sort(key=lambda q: -q[0])
    trees, used = {}, {}
    for _, t, options in todo:
        margin = max(16, MARGIN * best)
        wide = sum(q.count() - 1 for q in trees.values())
        sizes = [(size(stream(delim, k, {**trees, t: tree}, columns, rows), wide + tree.count() - 1), kind, tree) for _, kind, tree in options]
        if not sizes:
            continue
        plain = min([best] + [q[0] for q in sizes if q[1] == "ten"])
        win = min(sizes, key=lambda q: q[0])
        if win[1] == "factor" and win[0] >= plain - margin:  # a factor must beat differences and powers of ten clearly
            rest = [q for q in sizes if q[1] == "ten"]
            win = min(rest, key=lambda q: q[0]) if rest else None
        if win and win[0] < best - margin:
            best, trees[t], used[t] = win[0], win[2], win[1]
            if log:
                log(f"{best}  {names[t]}: {win[1]} {win[2].show()}")
    info = {"columns": k, "rows": len(body), "gate_before": start, "gate_after": best,
            "trees": [{"column": names[t], "kind": used[t], "tree": trees[t].show(), "decimals": columns[t].d, "bytes": len(trees[t].pack()),
                       "leaves": trees[t].count()} for t in sorted(trees)]}
    if not trees:
        return b"\0" + data, info
    out = stream(delim, k, trees, columns, rows)
    if decode(out) != data:                              # a quote left open swallows the new cells of its row: keep the table as it is
        return b"\0" + data, dict(info, trees=[], dropped="a quote left open")
    return out, info


def main():
    a = sys.argv
    if a[1] == "decode":
        Path(a[3]).write_bytes(decode(Path(a[2]).read_bytes()))
        return
    out, info = encode(Path(a[2]).read_bytes(), log=lambda m: print(m, flush=True))
    print(json.dumps(info, indent=1, ensure_ascii=False))
    if a[1] == "encode":
        Path(a[3]).write_bytes(out)


if __name__ == "__main__":
    main()
