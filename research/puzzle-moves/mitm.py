"""Bidirectional search on an 8x8 board of bits (64-bit states).

Moves (224): rotate one row by 1..7, rotate one column by 1..7,
row i ^= row j, column i ^= column j.  The set is closed under inverses.

Planted test: a simple start state, k random moves, then find a list of
moves from the scrambled state back to a start state by growing a ball of
radius d around the scrambled state and one around the start states and
looking for a common state.

Also: how many 8-byte blocks of real files lie within 5 moves of a start
state, exactly.
"""
import json
import math
import os
import sys
import time

import numpy as np

U = np.uint64
ROW = [U(0xFF) << U(8 * i) for i in range(8)]
STARTS = [0x0, 0xFFFFFFFFFFFFFFFF, 0xFF, 0x0101010101010101, 0x55AA55AA55AA55AA,
          0x00000000FFFFFFFF, 0x1, 0x8040201008040201, 0x243F6A8885A308D3]
START_NAMES = ["empty", "full", "one row", "one column", "checkerboard", "half", "one cell", "diagonal",
               "first 64 binary digits of the fraction of pi"]


def transpose(x):
    t = (x ^ (x >> U(7))) & U(0x00AA00AA00AA00AA)
    x = x ^ t ^ (t << U(7))
    t = (x ^ (x >> U(14))) & U(0x0000CCCC0000CCCC)
    x = x ^ t ^ (t << U(14))
    t = (x ^ (x >> U(28))) & U(0x00000000F0F0F0F0)
    return x ^ t ^ (t << U(28))


def row_shift(x, i, s):
    b = (x >> U(8 * i)) & U(0xFF)
    b = ((b << U(s)) | (b >> U(8 - s))) & U(0xFF)
    return (x & ~ROW[i]) | (b << U(8 * i))


def row_xor(x, i, j):
    return x ^ (((x >> U(8 * j)) & U(0xFF)) << U(8 * i))


MOVES = []      # (name, function, index of the inverse)
for i in range(8):
    for s in range(1, 8):
        MOVES.append((f"row {i} turn {s}", lambda x, i=i, s=s: row_shift(x, i, s)))
for i in range(8):
    for s in range(1, 8):
        MOVES.append((f"column {i} turn {s}", lambda x, i=i, s=s: transpose(row_shift(transpose(x), i, s))))
for i in range(8):
    for j in range(8):
        if i != j:
            MOVES.append((f"row {i} ^= row {j}", lambda x, i=i, j=j: row_xor(x, i, j)))
for i in range(8):
    for j in range(8):
        if i != j:
            MOVES.append((f"column {i} ^= column {j}", lambda x, i=i, j=j: transpose(row_xor(transpose(x), i, j))))
M = len(MOVES)
INVERSE = []
for m, (name, _) in enumerate(MOVES):
    if "turn" in name:
        base = m - (m % 7)
        INVERSE.append(base + 6 - (m % 7))
    else:
        INVERSE.append(m)


def ball(sources, radius):
    """Levels of states around the sources: for each level (states sorted, parent index, move)."""
    cur = np.unique(np.array(sources, dtype=U))
    seen = cur.copy()
    levels = [(cur, None, None)]
    made = len(cur)
    for _ in range(radius):
        nxt = np.empty(len(cur) * M, dtype=U)
        for m, (_, f) in enumerate(MOVES):
            nxt[m * len(cur):(m + 1) * len(cur)] = f(cur)
        made += len(nxt)
        states, first = np.unique(nxt, return_index=True)
        new = ~np.isin(states, seen, assume_unique=True)
        states, first = states[new], first[new]
        levels.append((states, first % len(cur), first // len(cur)))
        seen = np.union1d(seen, states)
        cur = states
    return levels, made


def trace(levels, depth, index):
    """Moves from a source to the state at (depth, index), in order."""
    moves = []
    while depth > 0:
        states, parent, move = levels[depth]
        moves.append(int(move[index]))
        index = int(parent[index])
        depth -= 1
    return moves[::-1], int(levels[0][0][index])


def solve(target, back_levels, radius):
    """Shortest meeting of the ball around `target` with the ball around the starts."""
    fwd, made = ball([target], radius)
    best = None
    for total in range(2 * radius + 1):          # shortest first
        for df in range(max(0, total - radius), min(total, radius) + 1):
            db = total - df
            fs, bs = fwd[df][0], back_levels[db][0]
            small, big = (fs, bs) if len(fs) <= len(bs) else (bs, fs)
            idx = np.searchsorted(big, small)
            idx[idx == len(big)] = 0
            hit = big[idx] == small
            if hit.any():
                best = (total, df, db, small[hit][0])
                break
        if best:
            break
    if not best:
        return None, made
    total, df, db, state = best
    to_meet, _ = trace(fwd, df, int(np.searchsorted(fwd[df][0], state)))             # target -> meeting state
    from_start, start = trace(back_levels, db, int(np.searchsorted(back_levels[db][0], state)))  # start -> meeting
    # start -> meeting -> target: undo the moves that led from the target to the meeting state
    moves = from_start + [INVERSE[m] for m in reversed(to_meet)]
    return (start, moves), made


def replay(start, moves):
    x = np.array([start], dtype=U)
    for m in moves:
        x = MOVES[m][1](x)
    return int(x[0])


def gamma_len(v):
    return 2 * int(math.log2(v)) + 1


def price(k):
    """Bits of a description: flag, start state, number of moves, the moves."""
    return 1 + math.log2(len(STARTS)) + gamma_len(k + 1) + k * math.log2(M)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    radius = 3
    rng = np.random.default_rng(5)
    t0 = time.time()
    back, made_back = ball(STARTS, radius)
    sizes = [len(l[0]) for l in back]
    print(f"moves: {M} ({math.log2(M):.2f} bits each); start states: {len(STARTS)}")
    print(f"ball around the start states, radius {radius}: {sizes} new states per level, "
          f"{made_back} generated, {time.time() - t0:.1f} s")
    out = {"moves": M, "move_bits": math.log2(M), "start_states": len(STARTS), "radius": radius,
           "back_ball_new_states": sizes, "back_ball_generated": made_back, "planted": [], "files": {}}

    # Symmetric start states swallow moves (turning a full row changes nothing),
    # so the planted test is run twice: from the symmetric states and from the
    # irregular one (the digits of pi), where six moves stay six moves.
    for kind, pool in (("symmetric", STARTS[2:8]), ("irregular", STARTS[8:])):
        for k in (2, 4, 6):
            ok = shorter = 0
            lengths, work = [], []
            trials = 10
            for _ in range(trials):
                s = pool[int(rng.integers(0, len(pool)))]
                planted = [int(m) for m in rng.integers(0, M, k)]
                target = replay(s, planted)
                found, made = solve(target, back, radius)
                work.append(made + made_back)
                if found and replay(*found) == target:
                    ok += 1
                    lengths.append(len(found[1]))
                    shorter += price(len(found[1])) < 64
            rec = {"start": kind, "planted_moves": k, "trials": trials, "recovered": ok,
                   "mean_found_length": float(np.mean(lengths)) if lengths else None,
                   "bits_for_k_moves": price(k), "shorter_than_64_bits": shorter,
                   "states_generated": float(np.mean(work)), "blind_search_states": float(M) ** k}
            out["planted"].append(rec)
            print(f"{kind} start, planted {k} moves: recovered {ok}/{trials}, mean length found "
                  f"{rec['mean_found_length']}, description of {k} moves {price(k):.1f} bits vs 64 raw, "
                  f"generated {np.mean(work):.3g} states against {float(M) ** k:.3g} one-sided", flush=True)
    print("price in bits by number of moves:", {k: round(price(k), 1) for k in range(0, 9)})
    out["price_bits"] = {k: price(k) for k in range(0, 9)}

    # Real 8-byte blocks: exact distance to the start states up to 5 moves.
    near = np.concatenate([l[0] for l in back])          # within 3 moves of a start
    near_depth = np.concatenate([np.full(len(l[0]), d) for d, l in enumerate(back)])
    order = np.argsort(near)
    near, near_depth = near[order], near_depth[order]

    def depth_of(blocks):
        """Least number of moves (0..5) from a start state to each block, 99 if more."""
        best = np.full(len(blocks), 99)
        f1 = np.stack([f(blocks) for _, f in MOVES])            # 1 move away
        for extra, states in ((0, blocks[None, :]), (1, f1)):
            idx = np.searchsorted(near, states)
            idx[idx == len(near)] = 0
            hit = near[idx] == states
            d = np.where(hit, near_depth[idx] + extra, 99).min(axis=0)
            best = np.minimum(best, d)
        # 2 moves away from the block, in chunks
        for m in range(M):
            states = np.stack([f(f1[m]) for _, f in MOVES])
            idx = np.searchsorted(near, states)
            idx[idx == len(near)] = 0
            hit = near[idx] == states
            d = np.where(hit, near_depth[idx] + 2, 99).min(axis=0)
            best = np.minimum(best, d)
        return best

    for path in sys.argv[1:]:
        data = np.frombuffer(open(path, "rb").read(1 << 20), dtype=np.uint8)
        blocks = data[: len(data) // 8 * 8].view(U)
        pick = np.random.default_rng(9).choice(len(blocks), size=min(2000, len(blocks)), replace=False)
        d = depth_of(np.ascontiguousarray(blocks[pick]))
        hist = {int(k): int((d == k).sum()) for k in np.unique(d)}
        bits = float(np.mean([min(65.0, price(int(k))) if k < 99 else 65.0 for k in d]))
        name = os.path.basename(path)
        out["files"][name] = {"blocks": len(pick), "depth_histogram": hist, "mean_bits_per_block": bits}
        print(f"{name}: {len(pick)} blocks, moves needed {hist} (99 = more than 5), "
              f"mean {bits:.2f} bits per 64-bit block")
    out["seconds"] = round(time.time() - t0, 1)
    json.dump(out, open(os.path.join(here, "results", "mitm.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
