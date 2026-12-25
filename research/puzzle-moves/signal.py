"""Where does the signal of a partial coincidence disappear?

For a picture scrambled with 1 to 4 rounds, look at the last round only and
ask: among the 512 possible rotations of a slab against its neighbour, where
does the true one rank by correlation?  Rank 1 means the scrambled picture
alone shows how to undo that slab.  Two matchers: slab against the slab
before it, and slab against the mean of the 16 slabs before it (already put
back with the true key, so this is the best case for a solver).
"""
import json
import os

import numpy as np

import puzzle as Z
import scramble as S

N = S.N


def ranks(sc, key, window):
    """Rank of the true rotation of each slab, matched against the `window` slabs before it."""
    _, axis_a, axis_b, vec = key
    m = np.moveaxis(sc, (axis_a, axis_b), (0, 1)).astype(np.float64)
    m = m - m.mean()
    undo = (-np.asarray(vec)) % N
    # slabs put back with the true key
    fixed = np.stack([np.roll(m[i], undo[i]) for i in range(N)])
    out = []
    for i in range(1, N):
        ref = fixed[max(0, i - window):i].mean(axis=0)
        cross = np.fft.irfft(np.fft.rfft(ref) * np.conj(np.fft.rfft(m[i])), n=N)   # peak at the turn that matches
        order = np.argsort(-cross)
        out.append(int(np.where(order == undo[i])[0][0]) + 1)
    return np.array(out)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out = []
    for name, img in (("mr slice", S.picture_mr()), ("x-ray crop", S.picture_xray())):
        for rounds in (1, 2, 3, 4):
            sc, keys = S.scramble(img, rounds, 100 + rounds)
            rec = {"picture": name, "rounds": rounds}
            for window in (1, 16):
                r = ranks(sc, keys[-1], window)
                rec[f"window_{window}"] = {"first": float((r == 1).mean()), "median_rank": float(np.median(r))}
            out.append(rec)
            print(f"{name}, {rounds} round(s): true rotation ranked first for "
                  f"{100 * rec['window_1']['first']:.1f}% of slabs against the slab before (median rank "
                  f"{rec['window_1']['median_rank']:.0f}), {100 * rec['window_16']['first']:.1f}% against "
                  f"16 slabs (median rank {rec['window_16']['median_rank']:.0f}); chance is 0.2%, rank 256")
    json.dump(out, open(os.path.join(here, "results", "signal.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
