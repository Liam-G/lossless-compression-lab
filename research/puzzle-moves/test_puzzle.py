"""Round trips: every move kind, random chains, bits and bytes, with a tail."""
import random
import numpy as np
import puzzle as Z

rng = random.Random(7)
nrng = np.random.default_rng(7)


def random_move(shape):
    nd = len(shape)
    kinds = ["rev", "delta", "xdelta", "xor1"] + (["swap", "shear", "rolls", "roll1"] if nd > 1 else []) + ["refold"]
    k = rng.choice(kinds)
    a = rng.randrange(nd)
    b = rng.choice([x for x in range(nd) if x != a]) if nd > 1 else 0
    if k == "swap":
        return (k, min(a, b), max(a, b))
    if k in ("rev", "delta", "xdelta"):
        return (k, a)
    if k == "shear":
        return (k, a, b, rng.randrange(-5, 6))
    if k == "rolls":
        return (k, a, b, tuple(rng.randrange(shape[b]) for _ in range(shape[a])))
    if k == "roll1":
        return (k, a, rng.randrange(shape[a]), b, rng.randrange(shape[b]))
    if k == "xor1":
        if shape[a] < 2:
            return ("rev", a)
        i, j = rng.sample(range(shape[a]), 2)
        return (k, a, i, j)
    dims = list(shape)
    rng.shuffle(dims)
    return (k, tuple(dims))


def shape_after(shape, mv):
    s = list(shape)
    if mv[0] == "swap":
        s[mv[1]], s[mv[2]] = s[mv[2]], s[mv[1]]
    if mv[0] == "refold":
        s = list(mv[1])
    return tuple(s)


n = 0
for trial in range(300):
    bits = trial % 2 == 1
    dims = tuple(rng.choice([2, 3, 4, 5, 7, 8]) for _ in range(rng.randrange(1, 5)))
    cells = int(np.prod(dims)) + rng.randrange(0, 9)
    size = (cells + 7) // 8 if bits else cells
    data = nrng.integers(0, 256, size, dtype=np.uint8).tobytes()
    if bits and int(np.prod(dims)) > size * 8:
        continue
    moves, shape = [], dims
    for _ in range(rng.randrange(0, 7)):
        mv = random_move(shape)
        if bits and mv[0] == "xdelta":
            continue
        moves.append(mv)
        shape = shape_after(shape, mv)
    arc, _ = Z.pack(data, bits, dims, moves, "zlib")
    back, d2, m2, b2, _ = Z.unpack(arc)
    assert back == data, (trial, dims, moves)
    assert list(d2) == list(dims) and b2 == bits and m2 == moves, (trial, m2, moves)
    n += 1
print("round trips ok:", n)
