"""All 65,536 reversible checkerboard rules on 8x8 bit blocks.

Rule family: c <- c XOR f(L, R, U, D), applied first to the cells with (x + y) even, then to the odd
ones, on a torus. The four neighbours of a cell always have the other parity, so every f gives a
reversible step (apply the two half-steps in the opposite order to undo it). f is a 4-input Boolean
function, i.e. a 16-entry truth table: 2^16 = 65,536 rules. Pipeline B uses one of them,
f = (L AND R) XOR (U OR D).

For each block we run every rule BACKWARDS up to T steps and keep the sparsest state. Cost model
(bits, everything the decoder needs):
    before = min(64, log2(65) + log2 C(64, m0))                         (m0 ones; never more than 64 literal bits)
    after  = 1 + 16 + log2(T) + log2(65) + log2 C(64, m)                 (flag, rule, steps, sparse state)
A block keeps the transform only if after < before; otherwise it pays the 1-bit flag.

Selection test: the best single rule is picked on half of the blocks (training) and then charged on
the other half (held out), where the 16-bit rule name is paid once per file instead of per block.

Usage: python3 tournament.py <input> <out.json> [--blocks 48] [--steps 128] [--plant]
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np

N_RULES = 1 << 16
YY, XX = np.indices((8, 8))
PARITY = [((XX + YY) % 2 == p).ravel() for p in (0, 1)]
CELLS = [np.flatnonzero(m) for m in PARITY]
IDX = np.arange(64).reshape(8, 8)
NB = {name: np.roll(IDX, shift, axis).ravel() for name, shift, axis in
      (("L", 1, 1), ("R", -1, 1), ("U", 1, 0), ("D", -1, 0))}
# for each parity class: the neighbour indices of its 32 cells
NEIGH = [{k: v[c] for k, v in NB.items()} for c in CELLS]


def rule_number(f):
    """Truth-table number of a Python function f(L, R, U, D) -> 0/1."""
    return sum(f(i & 1, i >> 1 & 1, i >> 2 & 1, i >> 3 & 1) << i for i in range(16))


PIPELINE_B_RULE = rule_number(lambda L, R, U, D: (L & R) ^ (U | D))


def half_step(states, rules, p):
    """states: (n_rules, 64) uint8 in {0,1}; rules: (n_rules, 1) int32. XOR parity class p in place."""
    nb = NEIGH[p]
    idx = (states[:, nb["L"]] | (states[:, nb["R"]] << 1) | (states[:, nb["U"]] << 2)
           | (states[:, nb["D"]] << 3)).astype(np.int32)
    states[:, CELLS[p]] ^= ((rules >> idx) & 1).astype(np.uint8)


def step(states, rules, inverse=False):
    for p in ((1, 0) if inverse else (0, 1)):
        half_step(states, rules, p)


def log2_binom(n, k):
    return (math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)) / math.log(2)


def mask_bits(m):
    return math.log2(65) + log2_binom(64, m)


# ---- fast path: one uint64 per (block, rule), the 8x8 grid as a bitboard (bit y*8+x) --------------
U64 = np.uint64
COL0 = U64(sum(1 << (8 * y) for y in range(8)))
COL7 = U64(int(COL0) << 7)
PARMASK = [U64(sum(1 << i for i in np.flatnonzero(m))) for m in PARITY]
ONES = U64(0xFFFFFFFFFFFFFFFF)


def rule_selectors(rules):
    """For truth-table bit i: all-ones where the rule has bit i set (16 vectors of uint64)."""
    r = rules.ravel().astype(np.int64)
    return [np.where((r >> i) & 1, ONES, U64(0)) for i in range(16)]


def fast_half_step(s, sel, p):
    L = ((s << U64(1)) & ~COL0) | ((s >> U64(7)) & COL0)
    R = ((s >> U64(1)) & ~COL7) | ((s << U64(7)) & COL7)
    U = (s << U64(8)) | (s >> U64(56))
    D = (s >> U64(8)) | (s << U64(56))
    nl, nr, nu, nd = ~L, ~R, ~U, ~D
    lr = [nl & nr, L & nr, nl & R, L & R]          # index bits 0,1 = L, R
    ud = [nu & nd, U & nd, nu & D, U & D]          # index bits 2,3 = U, D
    f = np.zeros_like(s)
    for i in range(16):
        f |= lr[i & 3] & ud[i >> 2] & sel[i]
    s ^= f & PARMASK[p]


def to_board(block):
    return U64(int("".join(str(int(v)) for v in block.ravel()[::-1]), 2))


def search_block(block, rules, steps):
    """Run every rule backwards; return (best ones per rule, step reaching it)."""
    sel = rule_selectors(rules)
    s = np.full(len(rules), to_board(block), dtype=U64)
    best = np.full(len(rules), int(block.sum()), np.int32)
    when = np.zeros(len(rules), np.int32)
    for t in range(1, steps + 1):
        fast_half_step(s, sel, 1)
        fast_half_step(s, sel, 0)
        ones = np.bitwise_count(s).astype(np.int32)
        better = ones < best
        best[better], when[better] = ones[better], t
    return best, when


def round_trip(block, rule, t):
    """Backwards t steps with rule, then forwards t steps: must give the block back."""
    r = np.array([[rule]], np.int32)
    s = block.reshape(1, 64).astype(np.uint8).copy()
    for _ in range(t):
        step(s, r, inverse=True)
    sparse = s.copy()
    for _ in range(t):
        step(s, r)
    assert np.array_equal(s[0], block.ravel()), "round trip failed"
    return sparse[0]


def blocks_of(data, count, seed):
    bits = np.unpackbits(np.frombuffer(data, np.uint8))
    n = len(bits) // 64
    pick = np.random.default_rng(seed).choice(n, size=min(count, n), replace=False)
    return bits[: n * 64].reshape(n, 64)[np.sort(pick)]


def planted_blocks(count, steps, seed):
    """Sparse 8x8 seed (6 ones) run FORWARD by a random rule for a random number of steps."""
    rng = np.random.default_rng(seed)
    out, truth = [], []
    for _ in range(count):
        rule, t = int(rng.integers(N_RULES)), int(rng.integers(1, steps + 1))
        s = np.zeros((1, 64), np.uint8)
        s[0, rng.choice(64, 6, replace=False)] = 1
        r = np.array([[rule]], np.int32)
        for _ in range(t):
            step(s, r)
        out.append(s[0].copy())
        truth.append({"rule": rule, "steps": t, "seed_ones": 6})
    return np.array(out), truth


def study(blocks, searches, steps, truth=None):
    rules = np.arange(N_RULES, dtype=np.int32).reshape(-1, 1)
    step_bits = math.log2(steps)
    per_block = []
    for i, b in enumerate(blocks):
        m0 = int(b.sum())
        best, when = searches[i]
        before = min(64.0, mask_bits(m0))
        cost = np.array([mask_bits(int(m)) for m in range(65)])[best]
        gain_raw = before - cost                       # bits the sparse state saves, before naming the choice
        k = int(np.argmin(best))
        rule, t = int(rules[k, 0]), int(when[k])
        if t:
            sparse = round_trip(b, rule, t)
            assert int(sparse.sum()) == int(best[k])
        after = 1 + 16 + step_bits + cost[k]
        rec = {"ones_before": m0, "ones_after": int(best[k]), "rule": rule, "steps": t,
               "bits_before": round(before, 2), "bits_after": round(min(after, before + 1), 2),
               "raw_gain_bits": round(float(gain_raw[k]), 2), "choice_bits": round(17 + step_bits, 2),
               "pipeline_b_rule_ones": int(best[PIPELINE_B_RULE]),
               "median_rule_ones": float(np.median(best))}
        if truth:
            rec["truth"] = truth[i]
            rec["truth_rule_ones"] = int(best[truth[i]["rule"]])
        per_block.append(rec)
    return per_block


def summary(per_block, steps):
    before = sum(r["bits_before"] for r in per_block)
    after = sum(r["bits_after"] for r in per_block)
    raw = [r["raw_gain_bits"] for r in per_block]
    return {"blocks": len(per_block), "bits_before": round(before, 1), "bits_after": round(after, 1),
            "net_saving_bits": round(before - after, 1),
            "mean_raw_gain_bits": round(float(np.mean(raw)), 2),
            "choice_bits_per_block": per_block[0]["choice_bits"],
            "tries_per_block": N_RULES * steps, "log2_tries": round(math.log2(N_RULES * steps), 2),
            "blocks_that_win": sum(r["bits_after"] < r["bits_before"] for r in per_block)}


def held_out(blocks, searches, steps):
    """Pick one rule on the even blocks, charge it on the odd ones (rule paid once, 16 bits)."""
    train, test = range(0, len(blocks), 2), range(1, len(blocks), 2)
    table = np.array([mask_bits(m) for m in range(65)])
    lit = np.minimum(table, 64.0)          # a block as it is never costs more than its 64 literal bits
    step_bits = math.log2(steps)
    score = np.zeros(N_RULES)
    for i in train:
        score += np.maximum(lit[int(blocks[i].sum())] - table[searches[i][0]] - step_bits - 1, -1)
    rule = int(np.argmax(score))
    before = after = 0.0
    for i in test:
        bb, aa = lit[int(blocks[i].sum())], table[int(searches[i][0][rule])] + 1 + step_bits
        before += bb
        after += min(aa, bb + 1)
    after += 16
    return {"rule": rule, "train_blocks": len(train), "test_blocks": len(test),
            "train_score_bits": round(float(score[rule]), 1),
            "test_bits_before": round(before, 1), "test_bits_after": round(after, 1),
            "test_net_saving_bits": round(before - after, 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("out")
    ap.add_argument("--blocks", type=int, default=48)
    ap.add_argument("--steps", type=int, default=128)
    ap.add_argument("--plant", action="store_true", help="ignore input; use planted blocks")
    a = ap.parse_args()
    truth = None
    if a.plant:
        blocks, truth = planted_blocks(a.blocks, a.steps, seed=11)
    else:
        blocks = blocks_of(Path(a.input).read_bytes(), a.blocks, seed=5)
    rules = np.arange(N_RULES, dtype=np.int32).reshape(-1, 1)
    searches = [search_block(b, rules, a.steps) for b in blocks]
    per_block = study(blocks, searches, a.steps, truth)
    out = {"input": "planted" if a.plant else Path(a.input).name, "steps": a.steps,
           "pipeline_b_rule": PIPELINE_B_RULE, "summary": summary(per_block, a.steps),
           "held_out": held_out(blocks, searches, a.steps), "blocks": per_block}
    Path(a.out).write_text(json.dumps(out, indent=1, default=lambda o: o.item()))
    print(json.dumps(out["summary"], default=lambda o: o.item()), json.dumps(out["held_out"], default=lambda o: o.item()))


if __name__ == "__main__":
    main()
