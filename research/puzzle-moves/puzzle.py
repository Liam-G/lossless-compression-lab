"""Puzzle codec: a file as the state of a torus puzzle, reversible moves, real archives.

The file's cells (bits or bytes) are folded into 1 to 4 axes.  Moves change
the state; every move can be undone.  The archive holds the geometry, the
list of moves and the final state packed by an ordinary compressor, so its
size is  L(G) + L(k) + sum L(T_i) + L(final state),  all in real bytes.

Moves
  swap a b        exchange two axes (changes the order in which cells are written)
  rev a           reverse an axis
  delta a         every slab along axis a minus the slab before it (mod 256; XOR for bits)
  xdelta a        the same with XOR, for bytes
  shear a b s     slab i along a rotated by s*i cells along b
  rolls a b v     slab i along a rotated by v[i] cells along b (one number per slab)
  roll1 a i b s   one slab rotated (the Rubik move)
  xor1 a i j      slab i ^= slab j
  refold dims     keep the order of the cells, change the axes
"""
import hashlib
import lzma
import struct
import subprocess
import tempfile
import os
import zlib

import numpy as np
import zstandard

MAGIC = b"PZ1"
KINDS = ["swap", "rev", "delta", "xdelta", "shear", "rolls", "roll1", "xor1", "refold"]


# ---------------------------------------------------------------- numbers --
def put_varint(out, v):
    assert v >= 0
    while v >= 128:
        out.append(v & 127 | 128)
        v >>= 7
    out.append(v)


def get_varint(buf, pos):
    v = shift = 0
    while True:
        b = buf[pos]
        pos += 1
        v |= (b & 127) << shift
        shift += 7
        if b < 128:
            return v, pos


# ------------------------------------------------------------------ moves --
def _rolled(a, axis_a, axis_b, vec, sign):
    """Slab i along axis_a rotated by sign*vec[i] cells along axis_b."""
    m = np.moveaxis(a, (axis_a, axis_b), (0, 1))
    da, db = m.shape[0], m.shape[1]
    vec = np.asarray(vec, dtype=np.int64) % db
    idx = (np.arange(db)[None, :] - sign * vec[:, None]) % db
    out = m[np.arange(da)[:, None], idx]
    return np.ascontiguousarray(np.moveaxis(out, (0, 1), (axis_a, axis_b)))


def apply_move(a, mv, bits):
    k = mv[0]
    if k == "swap":
        return np.ascontiguousarray(np.swapaxes(a, mv[1], mv[2]))
    if k == "rev":
        return np.ascontiguousarray(np.flip(a, mv[1]))
    if k in ("delta", "xdelta"):
        prev = np.roll(a, 1, axis=mv[1])
        first = [slice(None)] * a.ndim
        first[mv[1]] = 0
        prev[tuple(first)] = 0
        return a ^ prev if (bits or k == "xdelta") else a - prev
    if k == "shear":
        return _rolled(a, mv[1], mv[2], mv[3] * np.arange(a.shape[mv[1]]), 1)
    if k == "rolls":
        return _rolled(a, mv[1], mv[2], mv[3], 1)
    if k == "roll1":
        v = np.zeros(a.shape[mv[1]], dtype=np.int64)
        v[mv[2]] = mv[4]
        return _rolled(a, mv[1], mv[3], v, 1)
    if k == "xor1":
        out = a.copy()
        si = [slice(None)] * a.ndim
        sj = list(si)
        si[mv[1]], sj[mv[1]] = mv[2], mv[3]
        out[tuple(si)] ^= a[tuple(sj)]
        return out
    if k == "refold":
        return a.reshape(mv[1])
    raise ValueError(k)


def undo_move(a, mv, bits, shape_before):
    k = mv[0]
    if k in ("swap", "rev", "xor1"):
        return apply_move(a, mv, bits)
    if k in ("delta", "xdelta"):
        if bits or k == "xdelta":
            return np.bitwise_xor.accumulate(a, axis=mv[1])
        return np.cumsum(a, axis=mv[1], dtype=np.uint8)
    if k == "shear":
        return _rolled(a, mv[1], mv[2], mv[3] * np.arange(a.shape[mv[1]]), -1)
    if k == "rolls":
        return _rolled(a, mv[1], mv[2], mv[3], -1)
    if k == "roll1":
        v = np.zeros(a.shape[mv[1]], dtype=np.int64)
        v[mv[2]] = mv[4]
        return _rolled(a, mv[1], mv[3], v, -1)
    if k == "refold":
        return a.reshape(shape_before)
    raise ValueError(k)


def encode_moves(moves):
    out = bytearray()
    put_varint(out, len(moves))
    for mv in moves:
        out.append(KINDS.index(mv[0]))
        k = mv[0]
        if k == "rolls":
            put_varint(out, mv[1])
            put_varint(out, mv[2])
            # one number per slab, written as the change from the slab before
            put_varint(out, len(mv[3]))
            prev = 0
            for v in mv[3]:
                d = int(v) - prev
                put_varint(out, 2 * d if d >= 0 else -2 * d - 1)
                prev = int(v)
        elif k == "refold":
            put_varint(out, len(mv[1]))
            for d in mv[1]:
                put_varint(out, d)
        elif k == "shear":
            put_varint(out, mv[1])
            put_varint(out, mv[2])
            put_varint(out, 2 * mv[3] if mv[3] >= 0 else -2 * mv[3] - 1)
        else:
            for v in mv[1:]:
                put_varint(out, v)
    return bytes(out)


def decode_moves(buf, pos):
    n, pos = get_varint(buf, pos)
    moves = []
    unzig = lambda z: z // 2 if z % 2 == 0 else -(z + 1) // 2
    for _ in range(n):
        k = KINDS[buf[pos]]
        pos += 1
        if k == "rolls":
            a, pos = get_varint(buf, pos)
            b, pos = get_varint(buf, pos)
            m, pos = get_varint(buf, pos)
            vec, prev = [], 0
            for _ in range(m):
                z, pos = get_varint(buf, pos)
                prev += unzig(z)
                vec.append(prev)
            moves.append((k, a, b, tuple(vec)))
        elif k == "refold":
            m, pos = get_varint(buf, pos)
            dims = []
            for _ in range(m):
                d, pos = get_varint(buf, pos)
                dims.append(d)
            moves.append((k, tuple(dims)))
        elif k == "shear":
            a, pos = get_varint(buf, pos)
            b, pos = get_varint(buf, pos)
            z, pos = get_varint(buf, pos)
            moves.append((k, a, b, unzig(z)))
        else:
            argc = {"swap": 2, "rev": 1, "delta": 1, "xdelta": 1, "roll1": 4, "xor1": 3}[k]
            args = []
            for _ in range(argc):
                v, pos = get_varint(buf, pos)
                args.append(v)
            moves.append((k, *args))
    return moves, pos


# ------------------------------------------------------------ compressors --
CM3 = os.environ.get("PUZZLE_CM3", "")
PAQ = os.environ.get("PUZZLE_PAQ", "")


def _tool(cmd_c, cmd_d, data, decode):
    with tempfile.TemporaryDirectory(dir=os.environ.get("PUZZLE_TMP")) as t:
        a, b = os.path.join(t, "in"), os.path.join(t, "out")
        open(a, "wb").write(data)
        cmd = [c.replace("{in}", a).replace("{out}", b) for c in (cmd_d if decode else cmd_c)]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return open(b, "rb").read()


def _paq(data, decode):
    with tempfile.TemporaryDirectory(dir=os.environ.get("PUZZLE_TMP")) as t:
        open(os.path.join(t, "a" if decode else "s"), "wb").write(data)
        cmd = [PAQ, "-d", "a", "s"] if decode else [PAQ, "-6", "s", "a"]
        subprocess.run(cmd, cwd=t, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return open(os.path.join(t, "s" if decode else "a"), "rb").read()


COMPRESSORS = {
    "xz": (lambda d: lzma.compress(d, preset=9 | lzma.PRESET_EXTREME), lzma.decompress),
    "zstd": (lambda d: zstandard.ZstdCompressor(level=19).compress(d),
             lambda d: zstandard.ZstdDecompressor().decompress(d)),
    "zlib": (lambda d: zlib.compress(d, 9), zlib.decompress),
    "cm3": (lambda d: _tool([CM3, "c", "{in}", "{out}"], None, d, False),
            lambda d: _tool(None, [CM3, "d", "{in}", "{out}"], d, True)),
    "paq8px": (lambda d: _paq(d, False), lambda d: _paq(d, True)),
}
NAMES = list(COMPRESSORS)


# ---------------------------------------------------------------- archive --
def fold(data, bits, dims):
    """Cells of `data` folded into dims; the cells that do not fit are the tail."""
    cells = np.unpackbits(np.frombuffer(data, dtype=np.uint8)) if bits else np.frombuffer(data, dtype=np.uint8)
    n = int(np.prod(dims))
    assert n <= len(cells)
    return cells[:n].reshape(dims).copy(), cells[n:].copy()


def state_bytes(a, bits):
    return np.packbits(a.reshape(-1)).tobytes() if bits else a.tobytes()


def run_moves(a, moves, bits):
    for mv in moves:
        a = apply_move(a, mv, bits)
    return a


def pack(data, bits, dims, moves, tool, final=None):
    """Whole archive as bytes.  `final` may carry the state after the moves."""
    a, tail = fold(data, bits, dims)
    if final is None:
        final = run_moves(a, moves, bits)
    head = bytearray(MAGIC)
    head.append(NAMES.index(tool))
    head.append(1 if bits else 0)
    put_varint(head, len(data))
    put_varint(head, len(dims))
    for d in dims:
        put_varint(head, d)
    mv = encode_moves(moves)
    packed = zlib.compress(mv, 9)
    if len(packed) < len(mv):
        head.append(1)
        put_varint(head, len(packed))
        head += packed
    else:
        head.append(0)
        head += mv
    body = state_bytes(final, bits) + (np.packbits(tail).tobytes() if bits else tail.tobytes())
    return bytes(head) + COMPRESSORS[tool][0](body), len(head)


def unpack(arc):
    assert arc[:3] == MAGIC
    tool = NAMES[arc[3]]
    bits = bool(arc[4])
    pos = 5
    size, pos = get_varint(arc, pos)
    nd, pos = get_varint(arc, pos)
    dims = []
    for _ in range(nd):
        d, pos = get_varint(arc, pos)
        dims.append(d)
    flag = arc[pos]
    pos += 1
    if flag:
        m, pos = get_varint(arc, pos)
        moves, _ = decode_moves(zlib.decompress(arc[pos:pos + m]), 0)
        pos += m
    else:
        moves, pos = decode_moves(arc, pos)
    body = COMPRESSORS[tool][1](arc[pos:])
    total = size * 8 if bits else size
    n = int(np.prod(dims))
    # shapes on the way forward, to walk back
    shapes = [tuple(dims)]
    for mv in moves:
        s = list(shapes[-1])
        if mv[0] == "swap":
            s[mv[1]], s[mv[2]] = s[mv[2]], s[mv[1]]
        elif mv[0] == "refold":
            s = list(mv[1])
        shapes.append(tuple(s))
    if bits:
        nb = (n + 7) // 8
        a = np.unpackbits(np.frombuffer(body[:nb], dtype=np.uint8))[:n].reshape(shapes[-1])
        tail = np.unpackbits(np.frombuffer(body[nb:], dtype=np.uint8))[:total - n]
    else:
        a = np.frombuffer(body[:n], dtype=np.uint8).reshape(shapes[-1])
        tail = np.frombuffer(body[n:], dtype=np.uint8)
    for i in range(len(moves) - 1, -1, -1):
        a = undo_move(a, moves[i], bits, shapes[i])
    cells = np.concatenate([a.reshape(-1), tail])
    return (np.packbits(cells).tobytes() if bits else cells.tobytes()), dims, moves, bits, tool


def sha(b):
    return hashlib.sha256(b).hexdigest()


# ----------------------------------------------------------------- search --
_Z3 = zstandard.ZstdCompressor(level=3)


def proxy(a, bits):
    """Quick stand-in for the real compressor, used only to rank candidates."""
    return len(_Z3.compress(state_bytes(a, bits)))


def autocorrelation(cells, limit=1 << 21):
    """Similarity of the cells with themselves at every lag (mean product, centred)."""
    x = cells[:limit].astype(np.float32)
    x -= x.mean()
    n = len(x)
    f = np.fft.rfft(x, 2 * n)
    ac = np.fft.irfft(f * np.conj(f))[:n]
    return ac / np.maximum(n - np.arange(n), 1) / max(float(x.var()), 1e-9)


def peaks(ac, base, lo, hi, top, floor=0.02):
    """Multiples of `base` where the cells repeat better than one step of `base` away."""
    ks = np.arange(max(2, -(-lo // base)), min(hi, len(ac) - base - 1) // base)
    if len(ks) == 0:
        return []
    prom = ac[ks * base] - (ac[(ks - 1) * base] + ac[(ks + 1) * base]) / 2
    return [int(ks[i]) * base for i in np.argsort(-prom)[:top] if prom[i] > floor]


def geometries(data, forced=(), max_geoms=12):
    """Foldings worth trying for this file: (bits, dims).

    Cell size first (lags 2 to 64 that stand out), then row widths that are
    multiples of it, then numbers of rows after which rows repeat."""
    by = np.frombuffer(data, dtype=np.uint8)
    n = len(by)
    # a forced folding is dims, or ("bits", dims)
    out = [(False, (n,))] + [(True, tuple(f[1])) if f[0] == "bits" else (False, tuple(f)) for f in forced]
    ac = autocorrelation(by)
    cells = [1] + peaks(ac, 1, 2, 64, 2)
    widths = []                       # (row width, cell size)
    for c in cells:
        if c > 1:
            widths.append((c, 1))
        for w in peaks(ac, c, max(2 * c, 3), 8192, 3):
            widths.append((w, c))
    widths.sort(key=lambda t: -ac[t[0]])
    for w, c in widths:
        rows = n // w
        if rows < 4:
            continue
        out.append((False, (rows, w)))
        for cc in cells:
            if cc > 1 and w > cc and w % cc == 0:
                out.append((False, (rows, w // cc, cc)))
        for pw in peaks(ac, w, 2 * w, n // 2, 1):
            p = pw // w
            out.append((False, (rows // p, p, w)))
            if c > 1 and w > c:
                out.append((False, (rows // p, p, w // c, c)))
    bi = np.unpackbits(by[: 1 << 19])
    acb = autocorrelation(bi, 1 << 22)
    for w in peaks(acb, 1, 9, 8192, 2):
        out.append((True, (n * 8 // w, w)))
    seen, uniq = set(), []
    for g in out:
        if g not in seen:
            seen.add(g)
            uniq.append(g)
    return uniq[:max_geoms]


def align(a, axis_a, axis_b):
    """Rotation of each slab along axis_b that best matches the slab before it."""
    m = np.moveaxis(a, (axis_a, axis_b), (0, 1)).astype(np.float32)
    m = m.reshape(m.shape[0], m.shape[1], -1)
    m -= m.mean()
    f = np.fft.rfft(m, axis=1)
    cross = np.fft.irfft(f[:-1] * np.conj(f[1:]), n=m.shape[1], axis=1).sum(axis=2)
    step = cross.argmax(axis=1)            # slab i+1 must turn by step[i] to match slab i
    vec = np.concatenate([[0], np.cumsum(step)]) % m.shape[1]
    return tuple(int(v) for v in vec)


MAX_ROLL_SLABS = 1 << 16      # per-slab rotations are proposed only up to this many slabs


def candidates(a, bits, tried_rolls):
    nd = a.ndim
    out = []
    for i in range(nd):
        if a.shape[i] > 1:
            out.append(("delta", i))
            if not bits:
                out.append(("xdelta", i))
            out.append(("rev", i))
        for j in range(nd):
            if j > i:
                out.append(("swap", i, j))
            if i != j and a.shape[i] > 2 and a.shape[j] > 2:
                out.append(("shear", i, j, 1))
                out.append(("shear", i, j, -1))
                if len(tried_rolls) < 99 and a.shape[i] <= MAX_ROLL_SLABS and a.size <= 1 << 24:
                    vec = align(a, i, j)
                    if any(vec):
                        out.append(("rolls", i, j, vec))
    return out


_X1 = lambda d: len(lzma.compress(d, preset=1))
STRUCTURAL = ("swap", "delta", "xdelta", "rolls", "refold")


def descend(data, bits, dims, tool, max_moves=8, log=None, real=None):
    """Greedy on the real archive size, looking one or two moves ahead.

    Two moves ahead because a move may pay only together with the next one
    (columns first, then differences along the new order).  Candidates are
    ranked by quick stand-ins (zstd -3, then xz -1); only the real archive
    decides whether a step is taken."""
    a, _ = fold(data, bits, dims)
    moves = []
    size_of = real or (lambda mvs, state: len(pack(data, bits, dims, mvs, tool, final=state)[0]))
    best = size_of(moves, a)
    while len(moves) < max_moves:
        scored = []
        for m1 in candidates(a, bits, ()):
            b = apply_move(a, m1, bits)
            scored.append((proxy(b, bits), [m1]))
            if m1[0] in STRUCTURAL:
                for m2 in candidates(b, bits, ((0, 0),) * 99 if m1[0] == "rolls" else ()):
                    if m2[0] == "rolls":
                        continue          # second-step alignments are tried on the next round
                    scored.append((proxy(apply_move(b, m2, bits), bits), [m1, m2]))
        scored.sort(key=lambda t: t[0])
        # the best single moves and the best pairs go on separately, so that
        # the many pairs cannot crowd out a good single move
        short = [t for t in scored if len(t[1]) == 1][:5] + [t for t in scored if len(t[1]) == 2][:5]
        second = []
        for _, mvs in short:
            state = run_moves(a, mvs, bits)
            second.append((_X1(state_bytes(state, bits)), mvs, state))
        second.sort(key=lambda t: t[0])
        step = None
        for _, mvs, state in second[:3]:
            size = size_of(moves + mvs, state)
            if size < best:
                best, step = size, (mvs, state)
        if step is None:
            break
        moves += step[0]
        a = step[1]
        if log:
            log(f"    + {'; '.join(show(m) for m in step[0])} -> {best}")
    return best, moves


def show(mv):
    if mv[0] == "rolls":
        v = mv[3]
        return f"rolls {mv[1]} {mv[2]} [{len(v)} numbers, {len(set(v))} distinct]"
    return " ".join(str(x) for x in mv)


def search(data, tool="xz", log=None, forced=()):
    """Best (size, bits, dims, moves) over the proposed foldings."""
    results = []
    for bits, dims in geometries(data, forced):
        size, moves = descend(data, bits, dims, tool, log=None)
        if log:
            log(f"  {'bits' if bits else 'bytes'} {dims}: {size}  [{'; '.join(show(m) for m in moves)}]")
        results.append((size, bits, dims, moves))
    results.sort(key=lambda r: r[0])
    return results
