"""input -> puzzle solver -> uncompressed move list -> standard compressor.

The whole file is the state of a torus puzzle: H x W bytes, a move turns one
row or one column.  A solver takes the file all the way to a named start
state, so the archive holds no data except through the moves:

    archive = sizes + histogram + last row + compress(move list)

Start state: the bytes of the file in sorted order (rotations keep the
multiset, so the histogram names it), with the last row left as the solver
found it (stored as it is, W bytes).

Solver: cells are fixed in reading order.  The wanted byte is fetched from a
cell further on by a commutator of one column turn and one row turn (four
moves), which cycles three cells and leaves every other cell where it was.
Two ways to pick the source cell:
    first : the first cell in reading order that holds the wanted byte,
    near  : in the nearest row that holds it, the nearest column.

Lists written for each solver:
    moves    : every move, 5 bytes (axis, index, amount),
    fetches  : one (rows down, columns right) pair per cell, 4 bytes; the
               four moves follow from it,
and, without any puzzle, for comparison:
    gaps     : for each byte value in turn, the distance from one occurrence
               in the file to the next.

Every archive is decoded by a separate function, from the archive bytes
only, and compared with the input.
"""
import hashlib
import json
import os
import struct
import sys
import time

import numpy as np

import puzzle as Z

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.environ.get("CORPUS") or os.path.join(HERE, "..", "..", "..", "corpus")


# ------------------------------------------------------------------ moves --
def commutator(tr, tc, sr, sc, H, W):
    """The four moves that bring the cell (sr, sc) to (tr, tc), and the three cells they cycle.

    A move is (axis, index, amount): (0, c, d) turns column c down by d,
    (1, r, k) turns row r right by k.  Returned cells (a, b, c): content of a
    goes to b, b to c, c to a."""
    if sr != tr and sc != tc:          # corner at (sr, tc)
        r0, c0, r1, c1, forward = sr, tc, tr, sc, True
    elif sr == tr:                     # same row: corner at the target, helper below it
        r0, c0, r1, c1, forward = tr, tc, tr + 1, sc, False
    else:                              # same column: corner at the source, helper beside it
        r0, c0, r1, c1, forward = sr, tc, tr, (tc + 1) % W, False
    K, V, Hc = (r0, c0), (r1, c0), (r0, c1)
    f = [(0, c0, (r0 - r1) % H), (1, r0, (c0 - c1) % W), (0, c0, (r1 - r0) % H), (1, r0, (c1 - c0) % W)]
    if forward:                        # V -> K -> Hc -> V
        return f, (V, K, Hc)
    back = [(a, i, (-s) % (H if a == 0 else W)) for a, i, s in reversed(f)]
    return back, (K, V, Hc)            # K -> V -> Hc -> K


def solve(data, H, W, pick):
    """Fetch list for the first (H-1) rows and the state that is left."""
    g = bytearray(data)
    target = bytes(sorted(data))
    fetches = []
    for pos in range((H - 1) * W):
        v = target[pos]
        if g[pos] == v:
            fetches.append((0, 0))
            continue
        tr, tc = divmod(pos, W)
        j = g.find(v, pos + 1)
        sr, sc = divmod(j, W)
        if pick == "near":
            lo = max(sr * W, pos + 1)
            row = np.frombuffer(g, dtype=np.uint8, count=(sr + 1) * W - lo, offset=lo)
            cols = np.flatnonzero(row == v) + (lo - sr * W)
            d = (cols - tc) % W
            sc = int(cols[np.argmin(np.minimum(d, W - d))])
            del row
        fetches.append((sr - tr, (sc - tc) % W))
        _, (a, b, c) = commutator(tr, tc, sr, sc, H, W)
        ia, ib, ic = a[0] * W + a[1], b[0] * W + b[1], c[0] * W + c[1]
        g[ib], g[ic], g[ia] = g[ia], g[ib], g[ic]
    return fetches, bytes(g)


def expand(fetches, H, W):
    """Fetch list -> every move."""
    moves = []
    for pos, (dr, dc) in enumerate(fetches):
        if dr == 0 and dc == 0:
            continue
        tr, tc = divmod(pos, W)
        moves += commutator(tr, tc, tr + dr, (tc + dc) % W, H, W)[0]
    return moves


def run_back(state, moves, H, W):
    """From the solved state back to the file: the moves undone, last first."""
    g = bytearray(state)
    for axis, i, s in reversed(moves):
        if axis == 0:
            col = g[i::W]
            g[i::W] = col[s:] + col[:s]
        else:
            row = g[i * W:(i + 1) * W]
            g[i * W:(i + 1) * W] = row[s:] + row[:s]
    return bytes(g)


# ---------------------------------------------------------------- formats --
def write_moves(moves):
    a = np.asarray(moves, dtype=np.int64).reshape(-1, 3)
    rec = np.zeros(len(a), dtype=[("axis", "u1"), ("index", "<u2"), ("amount", "<u2")])
    rec["axis"], rec["index"], rec["amount"] = a[:, 0], a[:, 1], a[:, 2]
    return rec.tobytes()


def read_moves(b):
    rec = np.frombuffer(b, dtype=[("axis", "u1"), ("index", "<u2"), ("amount", "<u2")])
    return list(zip(rec["axis"].tolist(), rec["index"].tolist(), rec["amount"].tolist()))


def write_fetches(fetches):
    return np.asarray(fetches, dtype="<u2").tobytes()


def read_fetches(b):
    return [tuple(p) for p in np.frombuffer(b, dtype="<u2").reshape(-1, 2).tolist()]


def planes(b, width):
    """The same records, column by column (all first bytes, all second bytes, ...)."""
    return np.frombuffer(b, dtype=np.uint8).reshape(-1, width).T.tobytes()


def unplanes(b, width):
    return np.frombuffer(b, dtype=np.uint8).reshape(width, -1).T.tobytes()


def histogram(data):
    out = bytearray()
    for c in np.bincount(np.frombuffer(data, dtype=np.uint8), minlength=256).tolist():
        Z.put_varint(out, c)
    return bytes(out)


def pack(kind, layout, lst, data, state, H, W, tool):
    """kind: b'M' moves or b'F' fetches; layout: 0 records, 1 byte planes."""
    width = 5 if kind == b"M" else 4
    body = planes(lst, width) if layout else lst
    return (b"ML1" + kind + bytes([layout]) + struct.pack("<II", H, W) + histogram(data)
            + state[(H - 1) * W:] + Z.COMPRESSORS[tool][0](body))


def unpack(arc, tool):
    assert arc[:3] == b"ML1"
    kind, layout = arc[3:4], arc[4]
    H, W = struct.unpack("<II", arc[5:13])
    pos, counts = 13, []
    for _ in range(256):
        c, pos = Z.get_varint(arc, pos)
        counts.append(c)
    last = arc[pos:pos + W]
    body = Z.COMPRESSORS[tool][1](arc[pos + W:])
    width = 5 if kind == b"M" else 4
    lst = unplanes(body, width) if layout else body
    moves = read_moves(lst) if kind == b"M" else expand(read_fetches(lst), H, W)
    ordered = b"".join(bytes([v]) * c for v, c in enumerate(counts))
    return run_back(ordered[:(H - 1) * W] + last, moves, H, W)


def gaps_list(data):
    """No puzzle: for each byte value in turn, the steps between its occurrences (4 bytes each)."""
    a = np.frombuffer(data, dtype=np.uint8)
    out = []
    for v in range(256):
        p = np.flatnonzero(a == v)
        if len(p):
            out.append(np.diff(p, prepend=0))
    return np.concatenate(out).astype("<u4").tobytes()


def gaps_back(lst, counts):
    g = np.frombuffer(lst, dtype="<u4").astype(np.int64)
    out = np.zeros(int(sum(counts)), dtype=np.uint8)
    at = 0
    for v, c in enumerate(counts):
        if c:
            out[np.cumsum(g[at:at + c])] = v
            at += c
    return out.tobytes()


# ------------------------------------------------------------------- runs --
def measure(name, data, H, W, tools, log):
    t0 = time.time()
    rec = {"name": name, "bytes": len(data), "rows": H, "columns": W,
           "sha256": hashlib.sha256(data).hexdigest(), "raw": {}, "solvers": {}, "gaps": {}}
    for tool in tools:
        rec["raw"][tool] = len(Z.COMPRESSORS[tool][0](data))
    side = len(histogram(data)) + W + 13
    rec["side_bytes"] = side
    for pick in ("first", "near"):
        fetches, state = solve(data, H, W, pick)
        moves = expand(fetches, H, W)
        assert run_back(state, moves, H, W) == data
        s = rec["solvers"][pick] = {
            "cells_fetched": sum(1 for f in fetches if f != (0, 0)), "moves": len(moves),
            "moves_uncompressed": 5 * len(moves), "fetches_uncompressed": 4 * len(fetches)}
        for kind, lst, label in ((b"M", write_moves(moves), "moves"), (b"F", write_fetches(fetches), "fetches")):
            for tool in tools:
                best = None
                for layout in (0, 1):
                    arc = pack(kind, layout, lst, data, state, H, W, tool)
                    assert unpack(arc, tool) == data, (name, pick, label, tool)
                    s[f"{label} | {tool} | {'planes' if layout else 'records'}"] = len(arc)
                    best = len(arc) if best is None else min(best, len(arc))
                s[f"{label} | {tool}"] = best
        log(f"{name} {pick}: {s['moves']} moves; "
            + "; ".join(f"{t}: file {rec['raw'][t]}, moves {s[f'moves | {t}']}, fetches {s[f'fetches | {t}']}"
                        for t in tools) + f" ({time.time() - t0:.0f} s)")
    lst = gaps_list(data)
    counts = np.bincount(np.frombuffer(data, dtype=np.uint8), minlength=256).tolist()
    assert gaps_back(lst, counts) == data
    for tool in tools:
        rec["gaps"][tool] = len(histogram(data)) + min(len(Z.COMPRESSORS[tool][0](lst)),
                                                      len(Z.COMPRESSORS[tool][0](planes(lst, 4))))
    log(f"{name} gaps, no puzzle: " + ", ".join(f"{t} {rec['gaps'][t]}" for t in tools))
    rec["seconds"] = round(time.time() - t0, 1)
    return rec


def planted(data, H, W, k, seed):
    """The start state of `data` with k random row and column turns applied."""
    rng = np.random.default_rng(seed)
    a = np.frombuffer(bytes(sorted(data)), dtype=np.uint8).reshape(H, W).copy()
    for _ in range(k):
        if rng.integers(2):
            c = int(rng.integers(W))
            a[:, c] = np.roll(a[:, c], int(rng.integers(1, H)))
        else:
            r = int(rng.integers(H))
            a[r] = np.roll(a[r], int(rng.integers(1, W)))
    return a.tobytes()


def files(n):
    head = lambda p: open(os.path.join(C, p), "rb").read(n)
    return {
        "enwik8": head("enwik8/enwik8"), "dickens": head("silesia/dickens"),
        "ptt5": head("canterbury/ptt5"), "kennedy": head("canterbury/kennedy.xls"),
        "mr": head("silesia/mr"), "x-ray": head("silesia/x-ray"),
        "random": open(os.path.join(HERE, "work", "random.bin"), "rb").read(n),
    }


def main():
    H = W = int(sys.argv[1]) if len(sys.argv) > 1 else 512
    tools = sys.argv[2].split(",") if len(sys.argv) > 2 else ["xz", "zstd"] + (["cm3"] if Z.CM3 else [])
    out_path = os.path.join(HERE, "results", f"movelist-{H}.json")
    logf = open(os.path.join(HERE, "results", f"movelist-{H}.log"), "w")

    def log(s):
        print(s, flush=True)
        logf.write(s + "\n")
        logf.flush()

    res = {"rows": H, "columns": W, "tools": tools, "files": {}, "planted": {}}
    src = files(H * W)
    for name, data in src.items():
        res["files"][name] = measure(name, data, H, W, tools, log)
        json.dump(res, open(out_path, "w"), indent=1)
    # planted: a state that is k moves from the start state; the short list is known
    for k in (1, 4, 16, 64, 256):
        data = planted(src["enwik8"], H, W, k, 100 + k)
        rec = measure(f"enwik8 sorted + {k} turns", data, H, W, tools, log)
        rec["planted_moves"] = k
        rec["planted_list_bytes"] = 5 * k
        res["planted"][str(k)] = rec
        json.dump(res, open(out_path, "w"), indent=1)


if __name__ == "__main__":
    main()
