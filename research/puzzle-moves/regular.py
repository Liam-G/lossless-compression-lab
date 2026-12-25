"""A solver built to keep its move list regular.

The pipeline is the one of movelist.py: file -> solver -> uncompressed move
list -> standard compressor.  Here the solver is chosen for what the
compressor makes of its list, not for the number of moves.

Part A, the same puzzle as movelist.py (H x W bytes, a move turns one row or
one column, the start state is the sorted bytes, a fetch is a commutator of
four moves that cycles three cells).  The solver is free in which of the
equal bytes it fetches and in the order the cells are fixed:

    sorted order, habit : cells fixed in the order of the sorted state (as in
                          movelist.py); among the cells that hold the wanted
                          byte, one at the offset used most often so far.
    file order, first   : the solver starts from the sorted state and fixes
                          the cells in the order of the file, so the list has
                          one entry per byte of the file, in file order.  The
                          first cell in reading order that holds the byte.
    file order, lanes   : the same order.  In the sorted state every byte
                          value fills whole rows; the solver takes the byte
                          from the same row as the last time, in the column
                          of the cell being fixed, for as long as that row
                          still has it there; then from another row it has
                          used, then from a new one, then one or two columns
                          aside.

A fetch is written as (rows down, columns right), or, for the file order,
also as (source row, columns right): the first changes whenever the solver
moves down a row, the second does not.

Part B, puzzles with free cells.  In part A every cell is both stock and
destination, so each fetch leaves a displaced byte in the stock.  Here the
grid has blank cells, as the 15-puzzle has one, and the moves are plain
turns (no commutators).  (0, c, k) turns column c up by k, (1, r, k) turns
row r left by k.

    two rings  : a torus of which only row 0 and column 0 are used.  Row 0
                 holds the sorted bytes, column 0 collects the file.  Two
                 moves per byte: turn the row until the byte is at the
                 corner, turn the column by one.
    warehouse  : H+1 rows.  Row 0 is kept blank (the bus).  The file is built
                 in the first W columns; further right every byte value has
                 columns of its own (lanes) of H cells.  Per byte: lane up by
                 one (the byte enters the bus), bus turned until the byte is
                 over its column, that column up by one.  "hub" splits the
                 bus turn in two (to column 0, then to the column), so that
                 one move depends on the byte only and the other on the
                 place only.
    tall       : one lane per byte value, as tall as the file, and one
                 column for the file.  Three moves per byte, none of which
                 depends on the place.  The lane of byte v is column v, so
                 the list holds the file itself.  (Column 0 is taken by the
                 file: byte 0 uses the column of the rarest byte value, and
                 that value uses column 256.)

Every archive is decoded by a separate function from the archive bytes only
(start state rebuilt from the histogram, moves applied) and compared.
"""
import hashlib
import json
import os
import struct
import sys
import time

import numpy as np

import movelist as M
import puzzle as Z

HERE = os.path.dirname(os.path.abspath(__file__))
NONE = 0xFFFF            # source row of "nothing to fetch" in the (source row, columns right) form


# ================================================================== part A ==
def run_forward(state, moves, H, W):
    g = bytearray(state)
    for axis, i, s in moves:
        if axis == 0:
            col = g[i::W]
            g[i::W] = col[H - s:] + col[:H - s]
        else:
            row = g[i * W:(i + 1) * W]
            g[i * W:(i + 1) * W] = row[W - s:] + row[:W - s]
    return bytes(g)


def cycle(g, tr, tc, j, H, W):
    """Fetch cell j into (tr, tc) with the commutator of movelist.py."""
    _, (a, b, c) = M.commutator(tr, tc, j // W, j % W, H, W)
    ia, ib, ic = a[0] * W + a[1], b[0] * W + b[1], c[0] * W + c[1]
    g[ib], g[ic], g[ia] = g[ia], g[ib], g[ic]


def solve_sorted(data, H, W, K=32):
    """movelist.solve with the source at the offset used most often so far, if the byte is there."""
    g = bytearray(data)
    target = bytes(sorted(data))
    fetches, counts, top, hits = [], {}, [], 0
    for pos in range((H - 1) * W):
        v = target[pos]
        if g[pos] == v:
            fetches.append((0, 0))
            continue
        tr, tc = divmod(pos, W)
        j = -1
        for dr, dc in top:
            if tr + dr < H:
                q = (tr + dr) * W + (tc + dc) % W
                if q > pos and g[q] == v:
                    j, hits = q, hits + 1
                    break
        if j < 0:
            j = g.find(v, pos + 1)
        rec = (j // W - tr, (j % W - tc) % W)
        fetches.append(rec)
        n = counts[rec] = counts.get(rec, 0) + 1
        if rec in top or len(top) < K or n > counts[top[-1]]:
            if rec not in top:
                top = top[:K - 1] + [rec]
            top.sort(key=counts.get, reverse=True)
        cycle(g, tr, tc, j, H, W)
    return fetches, bytes(g), {"fetched at a habitual offset": hits}


def solve_file(data, H, W, rule, K=16, mru=True, reach=2):
    """From the sorted state to the file, cells fixed in the order of the file."""
    g = bytearray(sorted(data))
    a = np.frombuffer(g, dtype=np.uint8).reshape(H, W)
    fetches, lanes = [], [[] for _ in range(256)]
    stats = {"already in place": 0, "from the lane in use": 0, "from another known lane": 0,
             "from a known lane, columns aside": 0, "from a new lane": 0, "from elsewhere": 0}
    for pos in range((H - 1) * W):
        v = data[pos]
        if g[pos] == v:
            fetches.append((0, 0))
            stats["already in place"] += 1
            continue
        tr, tc = divmod(pos, W)
        j = -1
        if rule == "lanes":
            L = lanes[v]
            for i, R in enumerate(L):
                if R > tr and g[R * W + tc] == v:
                    j = R * W + tc
                    if i and mru:
                        L.insert(0, L.pop(i))
                    stats["from another known lane" if i else "from the lane in use"] += 1
                    break
            if j < 0:
                rows = np.flatnonzero(a[tr + 1:, tc] == v) + tr + 1
                if len(rows):                      # the row that holds the byte in most columns
                    R = int(rows[np.argmax((a[rows] == v).sum(1))])
                    j = R * W + tc
                    L.insert(0, R) if mru else L.append(R)
                    del L[K:]
                    stats["from a new lane"] += 1
            for d in range(1, reach + 1):
                if j >= 0:
                    break
                for dc in (d, -d):
                    c = (tc + dc) % W
                    R = next((R for R in L if R > tr and g[R * W + c] == v), -1)
                    if R >= 0:
                        j = R * W + c
                        stats["from a known lane, columns aside"] += 1
                        break
        if j < 0:
            j = g.find(v, pos + 1)
            stats["from elsewhere"] += 1
        fetches.append((j // W - tr, (j % W - tc) % W))
        cycle(g, tr, tc, j, H, W)
    del a
    return fetches, bytes(g), stats


def absolute(fetches, W):
    """(rows down, columns right) -> (source row, columns right)."""
    return [(NONE, 0) if f == (0, 0) else (pos // W + f[0], f[1]) for pos, f in enumerate(fetches)]


def relative(recs, W):
    return [(0, 0) if r[0] == NONE else (r[0] - pos // W, r[1]) for pos, r in enumerate(recs)]


def pack_file(kind, layout, lst, data, H, W, tool):
    """kind: b'f' fetches (rows down), b'a' fetches (source row), b'm' moves; the file's last row is stored."""
    width = 5 if kind == b"m" else 4
    body = M.planes(lst, width) if layout else lst
    return (b"RA1" + kind + bytes([layout]) + struct.pack("<II", H, W) + M.histogram(data)
            + data[(H - 1) * W:] + Z.COMPRESSORS[tool][0](body))


def unpack_file(arc, tool):
    assert arc[:3] == b"RA1"
    kind, layout = arc[3:4], arc[4]
    H, W = struct.unpack("<II", arc[5:13])
    pos, counts = 13, []
    for _ in range(256):
        c, pos = Z.get_varint(arc, pos)
        counts.append(c)
    last = arc[pos:pos + W]
    body = Z.COMPRESSORS[tool][1](arc[pos + W:])
    width = 5 if kind == b"m" else 4
    lst = M.unplanes(body, width) if layout else body
    if kind == b"m":
        moves = M.read_moves(lst)
    else:
        f = M.read_fetches(lst)
        moves = M.expand(relative(f, W) if kind == b"a" else f, H, W)
    ordered = b"".join(bytes([v]) * c for v, c in enumerate(counts))
    return run_forward(ordered, moves, H, W)[:(H - 1) * W] + last


# ================================================================== part B ==
BLANK = -1
REC = [("axis", "u1"), ("index", "<u2"), ("amount", "<u4")]      # 7 bytes a move


class Torus:
    """Any torus; a column turn is a change of offset, a row turn touches one cell per column."""

    def __init__(self, rows, cols):
        self.rows, self.cols = rows, cols
        self.g = np.full((cols, rows), BLANK, dtype=np.int16)
        self.off = np.zeros(cols, dtype=np.int64)
        self.ar = np.arange(cols)

    def fill(self, c, first_row, values):
        self.g[c, first_row:first_row + len(values)] = values

    def move(self, axis, i, k):
        if axis == 0:
            self.off[i] = (self.off[i] + k) % self.rows
        else:
            idx = (i + self.off) % self.rows
            self.g[self.ar, idx] = np.roll(self.g[self.ar, idx], -k)

    def column(self, c):
        return np.roll(self.g[c], -int(self.off[c]))

    def filled(self):
        return int((self.g != BLANK).sum())


class Cross:
    """Row 0 and column 0 of a torus whose other cells no move touches."""

    def __init__(self, rows, cols):
        self.row = np.full(cols, BLANK, dtype=np.int16)
        self.col = np.full(rows, BLANK, dtype=np.int16)
        self.ro = self.co = 0

    def move(self, axis, i, k):
        assert i == 0
        if axis == 0:
            self.co = (self.co + k) % len(self.col)
            self.row[self.ro] = self.col[self.co]
        else:
            self.ro = (self.ro + k) % len(self.row)
            self.col[self.co] = self.row[self.ro]

    def column(self, c):
        assert c == 0
        return np.roll(self.col, -self.co)

    def filled(self):
        return int((self.row != BLANK).sum() + (self.col != BLANK).sum() - (self.row[self.ro] != BLANK))


def lanes_of(counts, H, W):
    """Warehouse: for every byte value its lane columns, each with the number of bytes it holds."""
    out, c = [], W
    for n in counts:
        mine = []
        while n > 0:
            mine.append((c, min(n, H)))
            n -= H
            c += 1
        out.append(mine)
    return out, c


def tall_lanes(counts):
    """Tall: byte v has column v.  Column 0 is where the file is built, so byte 0 takes the column of the
    rarest byte value and that one takes column 256."""
    rare = min(range(256), key=lambda v: (counts[v], v))
    lane = list(range(256))
    lane[0], lane[rare] = rare, 256
    if rare == 0:
        lane[0] = 256
    return lane


def start(kind, counts, H, W):
    """The start state, from the histogram alone."""
    N = sum(counts)
    if kind == "two rings":
        p = Cross(N + 1, N + 1)
        p.row[1:] = np.repeat(np.arange(256), counts)
    elif kind == "tall":
        p = Torus(N + 1, 257)
        for v, c in enumerate(tall_lanes(counts)):
            p.fill(c, 1, np.full(counts[v], v))
    else:
        lanes, cols = lanes_of(counts, H, W)
        p = Torus(H + 1, cols)
        for v, mine in enumerate(lanes):
            for c, n in mine:
                p.fill(c, 1, np.full(n, v))
    return p


def emit(kind, data, H, W):
    """The move list that builds the file, as an (n, 3) array."""
    a = np.frombuffer(data, dtype=np.uint8).astype(np.int64)
    N = len(a)
    counts = np.bincount(a, minlength=256)
    i = np.arange(N)
    seen = np.zeros(N, dtype=np.int64)            # how many times the byte came before
    for v in np.flatnonzero(counts):
        w = np.flatnonzero(a == v)
        seen[w] = np.arange(len(w))
    one, zero = np.ones(N, dtype=np.int64), np.zeros(N, dtype=np.int64)
    if kind == "two rings":
        addr = 1 + (np.cumsum(counts) - counts)[a] + seen
        turn = np.diff(addr, prepend=0) % (N + 1)
        steps = [(one, zero, turn), (zero, zero, one)]
    elif kind == "tall":
        lane = np.asarray(tall_lanes(counts.tolist()))[a]
        steps = [(zero, lane, one), (one, zero, lane), (zero, zero, one)]
    else:
        first, cols = [], W
        for n in counts.tolist():
            first.append(cols)
            cols += -(-n // H)
        lane = np.asarray(first)[a] + seen // H
        o = i % W
        if kind == "warehouse":
            steps = [(zero, lane, one), (one, zero, (lane - o) % cols), (zero, o, one)]
        else:
            steps = [(zero, lane, one), (one, zero, lane), (one, zero, (cols - o) % cols), (zero, o, one)]
    return np.stack([np.stack(s, axis=1) for s in steps], axis=1).reshape(-1, 3)


def read_out(kind, p, N, H, W):
    """The file, read from the solved puzzle; every other cell must be blank."""
    if kind in ("two rings", "tall"):
        out = p.column(0)[1:]
    else:
        out = np.stack([p.column(c)[1:] for c in range(W)], axis=1).reshape(-1)
    assert p.filled() == N and (out != BLANK).all()
    return out.astype(np.uint8).tobytes()


KINDS = {"two rings": b"2", "warehouse": b"d", "warehouse, hub": b"h", "tall": b"t"}
GROUP = {"two rings": 2, "warehouse": 3, "warehouse, hub": 4, "tall": 3}      # moves made for one byte
LAYOUTS = ("records", "planes", "steps")


def write_b(moves):
    rec = np.zeros(len(moves), dtype=REC)
    rec["axis"], rec["index"], rec["amount"] = moves[:, 0], moves[:, 1], moves[:, 2]
    return rec.tobytes()


def pack_b(kind, layout, lst, data, H, W, tool):
    """layout: 0 the records as they are, 1 byte planes of the record, 2 byte planes of the moves of one byte."""
    body = M.planes(lst, 7 * (GROUP[kind] if layout == 2 else 1)) if layout else lst
    return (b"RB1" + KINDS[kind] + bytes([layout]) + struct.pack("<II", H, W) + M.histogram(data)
            + Z.COMPRESSORS[tool][0](body))


def unpack_b(arc, tool):
    assert arc[:3] == b"RB1"
    kind = {v: k for k, v in KINDS.items()}[arc[3:4]]
    layout = arc[4]
    H, W = struct.unpack("<II", arc[5:13])
    pos, counts = 13, []
    for _ in range(256):
        c, pos = Z.get_varint(arc, pos)
        counts.append(c)
    body = Z.COMPRESSORS[tool][1](arc[pos:])
    rec = np.frombuffer(M.unplanes(body, 7 * (GROUP[kind] if layout == 2 else 1)) if layout else body, dtype=REC)
    p = start(kind, counts, H, W)
    for axis, i, k in zip(rec["axis"].tolist(), rec["index"].tolist(), rec["amount"].tolist()):
        p.move(axis, i, k)
    return read_out(kind, p, sum(counts), H, W)


# ==================================================================== runs ==
def order0(data):
    c = np.bincount(np.frombuffer(data, dtype=np.uint8), minlength=256)
    c = c[c > 0].astype(float)
    return int(np.ceil(-(c * np.log2(c / c.sum())).sum() / 8))


def measure(name, data, H, W, tools, log):
    t0 = time.time()
    light = [t for t in tools if t != "cm3"]
    rec = {"name": name, "bytes": len(data), "rows": H, "columns": W, "sha256": hashlib.sha256(data).hexdigest(),
           "order0": order0(data), "raw": {t: len(Z.COMPRESSORS[t][0](data)) for t in tools},
           "torus": {}, "free": {}}

    def sizes(out, label, tools_, make, back, layouts=2):
        for tool in tools_:
            best = None
            for layout in range(layouts):
                arc = make(layout, tool)
                assert back(arc, tool) == data, (name, label, tool, layout)
                out[f"{label} | {tool} | {LAYOUTS[layout]}"] = len(arc)
                best = len(arc) if best is None else min(best, len(arc))
            out[f"{label} | {tool}"] = best

    # ---- part A
    fetches, state, st = solve_sorted(data, H, W)
    moves = M.expand(fetches, H, W)
    s = rec["torus"]["sorted order, habit"] = {"moves": len(moves), **st,
                                               "cells_fetched": sum(1 for f in fetches if f != (0, 0))}
    lf, lm = M.write_fetches(fetches), M.write_moves(moves)
    sizes(s, "fetches", tools, lambda lay, t: M.pack(b"F", lay, lf, data, state, H, W, t), M.unpack)
    sizes(s, "moves", light, lambda lay, t: M.pack(b"M", lay, lm, data, state, H, W, t), M.unpack)
    log(f"{name} sorted order, habit: " + ", ".join(f"{t} {s[f'fetches | {t}']}" for t in tools))
    for rule in ("first", "lanes"):
        fetches, state, st = solve_file(data, H, W, rule)
        moves = M.expand(fetches, H, W)
        assert state[:(H - 1) * W] == data[:(H - 1) * W]
        s = rec["torus"][f"file order, {rule}"] = {"moves": len(moves), **st}
        lf, la, lm = M.write_fetches(fetches), M.write_fetches(absolute(fetches, W)), M.write_moves(moves)
        sizes(s, "fetches", tools, lambda lay, t: pack_file(b"f", lay, lf, data, H, W, t), unpack_file)
        sizes(s, "fetches by row", tools, lambda lay, t: pack_file(b"a", lay, la, data, H, W, t), unpack_file)
        sizes(s, "moves", light, lambda lay, t: pack_file(b"m", lay, lm, data, H, W, t), unpack_file)
        log(f"{name} file order, {rule}: {st}; "
            + ", ".join(f"{t} {s[f'fetches | {t}']} / by row {s[f'fetches by row | {t}']}" for t in tools))
    # ---- part B
    for kind in KINDS:
        mv = emit(kind, data, H, W)
        lst = write_b(mv)
        s = rec["free"][kind] = {"moves": len(mv), "uncompressed": len(lst)}
        sizes(s, "moves", tools, lambda lay, t: pack_b(kind, lay, lst, data, H, W, t), unpack_b, 3)
        log(f"{name} {kind}: {len(mv)} moves; "
            + ", ".join(f"{t} " + " / ".join(f"{s[f'moves | {t} | {l}']} {l}" for l in LAYOUTS) for t in tools))
    log(f"{name}: file " + ", ".join(f"{t} {rec['raw'][t]}" for t in tools) + f" ({time.time() - t0:.0f} s)")
    rec["seconds"] = round(time.time() - t0, 1)
    return rec


def selftest():
    """Round trips on small and odd grids, every solver and every puzzle, with zlib."""
    rng = np.random.default_rng(5)
    n = 0
    for trial in range(400):
        H, W = int(rng.integers(2, 9)), int(rng.integers(2, 9))
        alphabet = int(rng.choice([1, 2, 3, 6, 256]))
        data = rng.integers(0, alphabet, H * W, dtype=np.uint8).tobytes()
        f, state, _ = solve_sorted(data, H, W, K=4)
        assert M.run_back(state, M.expand(f, H, W), H, W) == data
        assert M.unpack(M.pack(b"F", trial % 2, M.write_fetches(f), data, state, H, W, "zlib"), "zlib") == data
        for rule in ("first", "lanes"):
            f, state, _ = solve_file(data, H, W, rule, K=2, mru=bool(trial & 2), reach=trial % 4)
            mv = M.expand(f, H, W)
            assert run_forward(bytes(sorted(data)), mv, H, W) == state and state[:(H - 1) * W] == data[:(H - 1) * W]
            for kind, lst in ((b"f", M.write_fetches(f)), (b"a", M.write_fetches(absolute(f, W))),
                              (b"m", M.write_moves(mv))):
                assert unpack_file(pack_file(kind, trial % 2, lst, data, H, W, "zlib"), "zlib") == data
        for kind in KINDS:
            arc = pack_b(kind, trial % 3, write_b(emit(kind, data, H, W)), data, H, W, "zlib")
            assert unpack_b(arc, "zlib") == data, kind
        n += 1
    # the Torus class against plain numpy rolls
    for trial in range(200):
        R, Cn = int(rng.integers(2, 7)), int(rng.integers(2, 7))
        ref = rng.integers(0, 50, (R, Cn)).astype(np.int16)
        p = Torus(R, Cn)
        for c in range(Cn):
            p.fill(c, 0, ref[:, c])
        for _ in range(30):
            axis, k = int(rng.integers(2)), int(rng.integers(0, 9))
            i = int(rng.integers(Cn if axis == 0 else R))
            p.move(axis, i, k)
            if axis == 0:
                ref[:, i] = np.roll(ref[:, i], -k)
            else:
                ref[i] = np.roll(ref[i], -k)
        assert all((p.column(c) == ref[:, c]).all() for c in range(Cn))
    print(f"regular.py: {n} grids, every solver and puzzle round trips; Torus matches numpy rolls")


def sweep():
    """The settings tried, with xz on three 64 KiB slices (best of records and planes)."""
    xz = Z.COMPRESSORS["xz"][0]
    size = lambda lst: min(len(xz(lst)), len(xz(M.planes(lst, 4))))
    src, out = M.files(65536), {}
    for name in ("enwik8", "mr", "random"):
        d = src[name]
        o = out[name] = {"file": len(xz(d)), "first": size(M.write_fetches(M.solve(d, 256, 256, "first")[0])),
                         "habit": {}, "lanes": {}}
        for K in (1, 4, 32, 256):
            o["habit"][str(K)] = size(M.write_fetches(solve_sorted(d, 256, 256, K)[0]))
        for K in (4, 16, 64):
            for mru in (True, False):
                for reach in (0, 2, 8):
                    f = solve_file(d, 256, 256, "lanes", K, mru, reach)[0]
                    o["lanes"][f"{K} lanes, {'last used first' if mru else 'oldest first'}, reach {reach}"] = {
                        "rows down": size(M.write_fetches(f)), "source row": size(M.write_fetches(absolute(f, 256)))}
        print(name, o, flush=True)
        json.dump(out, open(os.path.join(HERE, "results", "regular-sweep.json"), "w"), indent=1)


def excess():
    """What the tall list costs beyond the file, with xz; and zstd on the file with as many zero bytes in front,
    which is how the file plane sits in the list."""
    xz = Z.COMPRESSORS["xz"][0]
    out = {}
    for side in (256, 512):
        o = out[str(side)] = {}
        for name, d in M.files(side * side).items():
            lst = write_b(emit("tall", d, side, side))
            pl = np.frombuffer(M.planes(lst, 21), dtype=np.uint8).reshape(21, -1)
            lane = pl[1].tobytes()                       # low byte of the lane number, one per byte of the file
            assert pl[1].tobytes() == pl[10].tobytes()   # the same number again, as the amount of the second move
            o[name] = {"xz file": len(xz(d)), "xz lane plane once": len(xz(lane)), "xz lane plane twice": len(xz(lane + lane)),
                       "xz whole list": len(xz(pl.tobytes())), "header": len(M.histogram(d)) + 13,
                       "zstd file": len(Z.COMPRESSORS["zstd"][0](d)),
                       "zstd zeros then file": len(Z.COMPRESSORS["zstd"][0](bytes(len(d)) + d)),
                       "zstd whole list": len(Z.COMPRESSORS["zstd"][0](pl.tobytes()))}
            print(side, name, o[name], flush=True)
    json.dump(out, open(os.path.join(HERE, "results", "regular-excess.json"), "w"), indent=1)


def main():
    if sys.argv[1:2] == ["test"]:
        return selftest()
    if sys.argv[1:2] == ["excess"]:
        return excess()
    if sys.argv[1:2] == ["sweep"]:
        return sweep()
    if sys.argv[1:2] == ["merge"]:
        return merge(int(sys.argv[2]))
    H = W = int(sys.argv[1]) if len(sys.argv) > 1 else 256
    tools = sys.argv[2].split(",") if len(sys.argv) > 2 else ["xz", "zstd"] + (["cm3"] if Z.CM3 else [])
    only = sys.argv[3].split(",") if len(sys.argv) > 3 else None       # some of the files, for a parallel run
    stem = f"regular-{H}" + (f".part-{only[0]}" if only else "")
    out_path = os.path.join(HERE, "results", stem + ".json")
    logf = open(os.path.join(HERE, "results", stem + ".log"), "w")

    def log(s):
        print(s, flush=True)
        logf.write(s + "\n")
        logf.flush()

    res = {"rows": H, "columns": W, "tools": tools, "files": {}, "planted": {}}
    src = M.files(H * W)
    for name, data in src.items():
        if only is None or name in only:
            res["files"][name] = measure(name, data, H, W, tools, log)
            json.dump(res, open(out_path, "w"), indent=1)
    if H == 256 and (only is None or "planted" in only):
        for k in (1, 4, 16, 64, 256):             # the same states as in movelist.py
            data = M.planted(src["enwik8"], H, W, k, 100 + k)
            rec = measure(f"enwik8 sorted + {k} turns", data, H, W, [t for t in tools if t != "cm3"], log)
            rec["planted_moves"] = k
            rec["planted_list_bytes"] = 5 * k
            res["planted"][str(k)] = rec
            json.dump(res, open(out_path, "w"), indent=1)


def merge(H):
    """Join the parts of a parallel run into one result file, files in the usual order."""
    import glob
    parts = [json.load(open(p)) for p in sorted(glob.glob(os.path.join(HERE, "results", f"regular-{H}.part-*.json")))]
    res = {"rows": H, "columns": H, "tools": parts[0]["tools"], "files": {}, "planted": {}}
    for name in M.files(1):
        res["files"][name] = next(p["files"][name] for p in parts if name in p["files"])
    for p in parts:
        res["planted"].update(p["planted"])
    json.dump(res, open(os.path.join(HERE, "results", f"regular-{H}.json"), "w"), indent=1)
    with open(os.path.join(HERE, "results", f"regular-{H}.log"), "w") as out:
        for p in sorted(glob.glob(os.path.join(HERE, "results", f"regular-{H}.part-*.log"))):
            out.write(open(p).read())
    for p in glob.glob(os.path.join(HERE, "results", f"regular-{H}.part-*")):
        os.remove(p)
    print("merged", list(res["files"]), "planted", list(res["planted"]))

if __name__ == "__main__":
    main()
