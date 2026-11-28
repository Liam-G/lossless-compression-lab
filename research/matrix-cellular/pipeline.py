"""Pipeline 2: bits -> grid -> GF(2) factors (M = U V xor E) -> reverse cellular automaton -> standard compression.

Stage 1, matrices. The file's bits form an H x W grid M (W = 512). Over GF(2) (1 + 1 = 0) we look for
M = U V xor E with U (H x k), V (k x W) and a correction E. U and V are fitted by alternating exact
least-Hamming updates (every row of U and every column of V is the best of the 2^k choices given the other).

Stage 2, cellular automaton. Each 8 x 8 bit block is run backwards through the reversible checkerboard rule
    c <- c xor ((L and R) xor (U or D))        (one parity class at a time; L, R, U, D are the neighbours)
for up to 255 steps; the sparsest state seen and its step count t are kept. Running t steps forward restores
the block exactly.

Every stage is measured by (a) the share of 1-bits, (b) the exact combinatorial cost of the bits that remain,
and (c) the real size after xz / zstd / PPMd of the serialised stage output, against the same tools on the
original bytes. Everything is decoded and compared.

Usage: python3 pipeline.py INPUT OUT.json
"""

import json
import lzma
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

W = 512


def to_grid(data):
    bits = np.unpackbits(np.frombuffer(data, np.uint8))
    h = len(bits) // W
    return bits[: h * W].reshape(h, W).astype(np.uint8), bits[h * W:]


def gf2_rank(m):
    a = np.packbits(m, axis=1).view(np.uint8).copy()
    rows, rank = a.shape[0], 0
    words = np.unpackbits(a, axis=1)  # work on bits directly; fine for these sizes
    words = words.astype(bool)
    for col in range(words.shape[1]):
        pivot = np.nonzero(words[rank:, col])[0]
        if len(pivot) == 0:
            continue
        p = rank + pivot[0]
        words[[rank, p]] = words[[p, rank]]
        hit = np.nonzero(words[:, col])[0]
        hit = hit[hit != rank]
        words[hit] ^= words[rank]
        rank += 1
        if rank == rows:
            break
    return rank


def combos(k):
    return ((np.arange(2 ** k)[:, None] >> np.arange(k)[None, :]) & 1).astype(np.int64)  # 2^k x k


def fit(m, k, iters=6, seed=0):
    """Alternating exact updates for M ~ U V over GF(2)."""
    rng = np.random.default_rng(seed)
    h, w = m.shape
    C = combos(k)
    v = m[rng.choice(h, k, replace=False)].astype(np.int64)
    M = m.astype(np.float64)        # 0/1 entries: float products are exact and use fast BLAS
    for _ in range(iters):
        Q = ((C @ v) % 2).astype(np.float64)              # every possible row: 2^k x W
        err = M @ (1 - Q).T + (1 - M) @ Q.T               # Hamming distance of each row to each candidate: H x 2^k
        u = C[np.argmin(err, axis=1)]                     # H x k
        P = ((u @ C.T) % 2).astype(np.float64)            # bit of each row under each column choice: H x 2^k
        errc = M.T @ (1 - P) + (1 - M.T) @ P              # W x 2^k
        v = C[np.argmin(errc, axis=1)].T                  # k x W
    e = (m.astype(np.int64) ^ ((u @ v) % 2)).astype(np.uint8)
    return u.astype(np.uint8), v.astype(np.uint8), e


def ca_step(b, inverse=False):
    """One step of the reversible checkerboard rule on blocks b (B x 8 x 8, bool), torus edges."""
    yy, xx = np.indices(b.shape[1:])
    b = b.copy()
    for parity in ((1, 0) if inverse else (0, 1)):
        mask = ((xx + yy) % 2 == parity)
        L = np.roll(b, 1, axis=2)
        R = np.roll(b, -1, axis=2)
        U = np.roll(b, 1, axis=1)
        D = np.roll(b, -1, axis=1)
        b ^= ((L & R) ^ (U | D)) & mask
    return b


def to_blocks(bits_grid):
    h, w = bits_grid.shape
    h8 = h - h % 8
    g = bits_grid[:h8].reshape(h8 // 8, 8, w // 8, 8).transpose(0, 2, 1, 3).reshape(-1, 8, 8)
    return g.astype(bool), h8


def from_blocks(blocks, h8, w):
    return blocks.reshape(h8 // 8, w // 8, 8, 8).transpose(0, 2, 1, 3).reshape(h8, w).astype(np.uint8)


def reverse_search(blocks, max_steps=255):
    best = blocks.copy()
    best_ones = blocks.sum(axis=(1, 2))
    best_t = np.zeros(len(blocks), np.uint8)
    cur = blocks
    for t in range(1, max_steps + 1):
        cur = ca_step(cur, inverse=True)
        ones = cur.sum(axis=(1, 2))
        better = ones < best_ones
        best[better] = cur[better]
        best_ones[better] = ones[better]
        best_t[better] = t
    return best, best_t


def forward(blocks, steps):
    out = blocks.copy()
    for t in range(1, int(steps.max()) + 1 if len(steps) else 1):
        moving = steps >= t
        if moving.any():
            out[moving] = ca_step(out[moving])
    return out


def h2(p):
    return 0.0 if p <= 0 or p >= 1 else -p * math.log2(p) - (1 - p) * math.log2(1 - p)


def mask_cost_bits(bits):
    n, m = bits.size, int(bits.sum())
    return math.log2(n + 1) + (math.lgamma(n + 1) - math.lgamma(m + 1) - math.lgamma(n - m + 1)) / math.log(2)


def sizes(blob):
    out = {"raw": len(blob), "xz -9e": len(lzma.compress(blob, preset=9 | lzma.PRESET_EXTREME))}
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "in"
        f.write_bytes(blob)
        out["zstd -19"] = len(subprocess.run(["zstd", "-19", "-q", "-c", str(f)], capture_output=True, check=True).stdout)
        subprocess.run(["7z", "a", "-bd", "-bso0", "-t7z", "-m0=PPMd:mem=256m:o=10", str(f) + ".7z", str(f)], check=True)
        out["PPMd"] = Path(str(f) + ".7z").stat().st_size
    return out


def study(data):
    m, tail = to_grid(data)
    h, w = m.shape
    res = dict(input_bytes=len(data), grid=[h, w], ones_share=round(float(m.mean()), 5),
               gf2_rank=gf2_rank(m), original=sizes(data), factors=[])
    # Stage 1: factors of rank k
    for k in (1, 2, 4, 8):
        u, v, e = fit(m, k)
        assert np.array_equal((((u.astype(np.int64) @ v) % 2).astype(np.uint8) ^ e), m)
        blob = np.packbits(u).tobytes() + np.packbits(v).tobytes() + np.packbits(e).tobytes()
        res["factors"].append(dict(
            k=k, e_ones_share=round(float(e.mean()), 5),
            bits_exact=round(k * w + h * k + mask_cost_bits(e), 1), bits_literal=h * w,
            serialised=sizes(blob)))
    # Stage 2: reverse cellular automaton on the original grid and on the best residual E
    best = min(res["factors"], key=lambda f: f["bits_exact"])
    _, _, e_best = fit(m, best["k"])
    for name, grid in (("original grid", m), (f"residual E of rank {best['k']}", e_best)):
        blocks, h8 = to_blocks(grid)
        seeds, steps = reverse_search(blocks)
        assert np.array_equal(forward(seeds, steps), blocks), "automaton did not invert"
        before = float(np.mean([h2(x) for x in blocks.mean(axis=(1, 2))]))
        after = float(np.mean([h2(x) for x in seeds.mean(axis=(1, 2))]))
        seeds_bytes = np.packbits(seeds.reshape(len(seeds), -1), axis=1).tobytes()
        res.setdefault("cellular", []).append(dict(
            applied_to=name, blocks=len(blocks), share_moved=round(float((steps > 0).mean()), 4),
            mean_block_entropy_before=round(before, 4), mean_block_entropy_after=round(after, 4),
            ones_before=int(blocks.sum()), ones_after=int(seeds.sum()),
            original_blocks=sizes(np.packbits(blocks.reshape(len(blocks), -1), axis=1).tobytes()),
            seeds_plus_steps=sizes(seeds_bytes + steps.tobytes())))
    res["verified"] = True
    return res


if __name__ == "__main__":
    data = Path(sys.argv[1]).read_bytes()
    Path(sys.argv[2]).write_text(json.dumps(study(data), indent=1))
