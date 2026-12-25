"""A picture scrambled like a Rubik's cube, put back using only compressibility.

The scramble is the permutation stage of the image ciphers "based on the
Rubik's cube principle": every row rotated by its own secret amount, then
every column, and so on for a number of rounds.  (The XOR stage of those
ciphers is not used here.)

The solver sees only the scrambled picture.  It repeats: for rows, then for
columns, find the rotation of each slab that best matches the slab before it,
and keep the move if the real archive (moves + xz of the state) gets smaller.

usage: scramble.py   (writes results/scramble.json and work/scramble-*.png)
"""
import json
import os

import numpy as np
from PIL import Image

import puzzle as Z

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(os.environ.get("CORPUS") or os.path.join(HERE, "..", "..", "..", "corpus"), "silesia")
N = 512


def picture_mr():
    """One 512x512 slice of the Silesia MR scan, scaled from 16 to 8 bits."""
    d = np.fromfile(os.path.join(C, "mr"), dtype=np.uint8)
    body = d[len(d) - 19 * N * N * 2:]                      # 19 slices at the end of the file
    s = body[9 * N * N * 2: 10 * N * N * 2].view("<u2").reshape(N, N).astype(np.float64)
    return np.round(255 * s / s.max()).astype(np.uint8)


def picture_xray():
    """A 512x512 crop of the Silesia X-ray (1900 pixels wide, 16 bits), scaled to 8 bits."""
    d = np.fromfile(os.path.join(C, "x-ray"), dtype=np.uint8)
    rows = len(d) // 3800
    m = d[len(d) - rows * 3800:].view("<u2").reshape(rows, 1900)
    s = m[800:800 + N, 700:700 + N].astype(np.float64)
    s -= s.min()
    return np.round(255 * s / s.max()).astype(np.uint8)


def scramble(img, rounds, seed):
    rng = np.random.default_rng(seed)
    a, keys = img, []
    for r in range(rounds):
        axes = (0, 1) if r % 2 == 0 else (1, 0)           # rows first, then columns, ...
        vec = tuple(int(v) for v in rng.integers(0, N, N))
        a = Z.apply_move(a, ("rolls", *axes, vec), False)
        keys.append(("rolls", *axes, vec))
    return a, keys


def size(data, dims, moves, final=None):
    return len(Z.pack(data, False, dims, moves, "xz", final=final)[0])


def align_wide(a, axis_a, axis_b, window=16):
    """Rotation of each slab that best matches the mean of the `window` slabs before it."""
    m = np.moveaxis(a, (axis_a, axis_b), (0, 1)).astype(np.float64)
    m = m - m.mean()
    fixed = [m[0]]
    vec = [0]
    for i in range(1, len(m)):
        ref = np.mean(fixed[-window:], axis=0)
        cross = np.fft.irfft(np.fft.rfft(ref) * np.conj(np.fft.rfft(m[i])), n=m.shape[1])
        s = int(cross.argmax())
        vec.append(s)
        fixed.append(np.roll(m[i], s))
    return tuple(vec)


def options(a):
    """Moves the solver may try on state a."""
    out = [("delta", 0), ("delta", 1)]
    for axes in ((0, 1), (1, 0)):
        for vec in {Z.align(a, *axes), align_wide(a, *axes)}:
            if any(vec):
                out.append(("rolls", *axes, vec))
    return out


def in_line(solver_vec, key_vec):
    """Share of slabs whose rotation undoes the key the same way as the slab before."""
    # Earlier moves may have turned the whole picture, which renumbers the slabs:
    # take the best match over all renumberings.
    best = 0.0
    for g in range(N):
        t = (np.asarray(solver_vec) + np.roll(key_vec, g)) % N
        best = max(best, float((np.diff(t) % N == 0).mean()))
    return best


def solve(scrambled, lookahead, max_moves=12):
    """Greedy on the real archive size.  With lookahead 2 a pair of moves is
    also tried, because undoing one round of a scramble may show no gain
    until the round before it is undone too."""
    data = scrambled.tobytes()
    a, moves = scrambled, []
    best = size(data, (N, N), moves, a)
    trace = [best]
    while len(moves) < max_moves:
        step = None
        for m1 in options(a):
            b = Z.apply_move(a, m1, False)
            s = size(data, (N, N), moves + [m1], b)
            if s < best:
                best, step = s, ([m1], b)
            if lookahead < 2 or m1[0] == "delta":
                continue
            for m2 in options(b):
                c = Z.apply_move(b, m2, False)
                s = size(data, (N, N), moves + [m1, m2], c)
                if s < best:
                    best, step = s, ([m1, m2], c)
        if step is None:
            break
        moves += step[0]
        a = step[1]
        trace.append(best)
    arc, header = Z.pack(data, False, (N, N), moves, "xz", final=a)
    assert Z.unpack(arc)[0] == data
    return a, moves, trace, header


def best_plain(img):
    """xz of a picture as it is, or after 'each row minus the row above' / 'each column minus the one before'."""
    data = img.tobytes()
    return min(size(data, (N, N), mv) for mv in ([], [("delta", 0)], [("delta", 1)]))


def same_up_to_turn(a, b):
    """True if a is b rotated as a whole (the scramble cannot fix a global turn)."""
    fa, fb = np.fft.fft2(a.astype(np.float64)), np.fft.fft2(b.astype(np.float64))
    corr = np.fft.ifft2(fa * np.conj(fb)).real
    dy, dx = np.unravel_index(corr.argmax(), corr.shape)
    return bool((np.roll(b, (dy, dx), axis=(0, 1)) == a).all())


def main():
    out = []
    os.makedirs(os.path.join(HERE, "work"), exist_ok=True)
    for name, img in (("mr slice", picture_mr()), ("x-ray crop", picture_xray())):
        plain = size(img.tobytes(), (N, N), [])
        plain_best = best_plain(img)
        tag = name.split()[0]
        Image.fromarray(img).save(os.path.join(HERE, "work", f"scramble-{tag}-original.png"))
        for rounds in (1, 2, 3, 4):
            sc, keys = scramble(img, rounds, 100 + rounds)
            data = sc.tobytes()
            raw = size(data, (N, N), [])
            raw_best = best_plain(sc)
            # the true key written as moves: the best any solver can hope for
            undo = [("rolls", k[1], k[2], tuple((N - v) % N for v in k[3])) for k in reversed(keys)]
            oracle = min(size(data, (N, N), undo + tail) for tail in ([], [("delta", 0)], [("delta", 1)]))
            rec = {"picture": name, "rounds": rounds, "original_xz": plain, "original_best": plain_best,
                   "scrambled_xz": raw, "scrambled_best": raw_best, "with_true_key": oracle}
            for look in (1, 2):
                solved, moves, trace, header = solve(sc, look)
                # the picture is back if undoing the solver's delta moves gives the original, up to a turn
                state = solved
                for mv in reversed(moves):
                    if mv[0] != "delta":
                        break
                    state = Z.undo_move(state, mv, False, state.shape)
                turns = [m for m in moves if m[0] == "rolls"]
                shares = [in_line(m[3], k[3]) for m, k in zip(turns, reversed(keys)) if m[1:3] == k[1:3]]
                rec[f"lookahead_{look}"] = {
                    "total": trace[-1], "moves": [m[0] + " " + " ".join(str(x) for x in m[1:3]) for m in moves],
                    "header_bytes": header, "trace": trace, "slabs_in_line": shares,
                    "rounds_undone": sum(sh > 0.9 for sh in shares),
                    "picture_recovered": same_up_to_turn(state, img)}
                Image.fromarray(state).save(os.path.join(HERE, "work", f"scramble-{tag}-{rounds}-solved{look}.png"))
            out.append(rec)
            l1, l2 = rec["lookahead_1"], rec["lookahead_2"]
            print(f"{name}, {rounds} round(s): original {plain} (best plain {plain_best}), scrambled {raw} "
                  f"(best plain {raw_best}), true key {oracle}, greedy {l1['total']} {l1['moves']} "
                  f"in line {[round(x, 3) for x in l1['slabs_in_line']]}, lookahead 2: {l2['total']} {l2['moves']} "
                  f"in line {[round(x, 3) for x in l2['slabs_in_line']]}", flush=True)
            Image.fromarray(sc).save(os.path.join(HERE, "work", f"scramble-{tag}-{rounds}.png"))
    json.dump(out, open(os.path.join(HERE, "results", "scramble.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
