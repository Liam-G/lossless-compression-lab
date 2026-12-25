"""Control for blocklists.py: the 3-byte blocks renamed by a fixed random permutation.

Each block value (0 .. 2^24-1) is replaced by another, by one random
one-to-one table used for the whole file.  Equal blocks stay equal and
nothing else is kept.  If the move lists compress like this, the moves keep
no more of the file's structure than an arbitrary renaming of blocks does.
The table is not counted (it is a fixed part of the control, like the puzzle).
"""
import json
import os

import numpy as np

import puzzle as Z
from blocklists import C, FILES, HERE, N, W


def main():
    tools = ["xz", "zstd"] + (["cm3"] if Z.CM3 else [])
    perm = np.random.default_rng(24).permutation(1 << 24).astype(np.uint32)
    back = np.empty_like(perm)
    back[perm] = np.arange(1 << 24, dtype=np.uint32)
    res = {}
    for name, path in FILES.items():
        data = open(os.path.join(C, path) if path else os.path.join(W, "random.bin"), "rb").read(N)
        b = np.frombuffer(data, dtype=np.uint8).reshape(-1, 3).astype(np.uint32)
        x = perm[b[:, 0] | b[:, 1] << 8 | b[:, 2] << 16]
        out = np.stack([x & 255, x >> 8 & 255, x >> 16], axis=1).astype(np.uint8).tobytes()
        y = np.frombuffer(out, dtype=np.uint8).reshape(-1, 3).astype(np.uint32)
        z = back[y[:, 0] | y[:, 1] << 8 | y[:, 2] << 16]
        assert np.stack([z & 255, z >> 8 & 255, z >> 16], axis=1).astype(np.uint8).tobytes() == data
        res[name] = {t: len(Z.COMPRESSORS[t][0](out)) for t in tools}
        print(name, res[name], flush=True)
        json.dump(res, open(os.path.join(HERE, "results", "relabel.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
