"""One formula written by hand, as ranks, against the automatic search (Section 5.4).

    python3 -m experiments.hillshade pieces COVTYPE_DATA OUT.jsonl WORKERS     2 MiB pieces of the whole forest-cover table, 2^18 buckets
    python3 -m experiments.hillshade long COVERTYPE_PREFIX OUT.jsonl           the first 24 MiB, 2^20 buckets
"""
import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from . import common as C
from tabhints import hillshade as F
from tabhints import mixer as M

S = C.S


def by_hand(data, modes):
    out = {"original": data}
    for m in modes:
        out[m], _ = F.encode(data, m)
        assert m == "shuffled" or F.decode(out[m]) == data, m
    return out


def piece(name, data):
    auto, info = S.encode(data)
    info.pop("_formulas", None)
    assert S.decode(auto) == data
    with TemporaryDirectory() as td:
        arms = {**by_hand(data, ("formula", "lookup", "shuffled")), "automatic": auto}
        return {"table": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()[:16], "info": info,
                **{arm: M.archive(s, 18, Path(td)) for arm, s in arms.items()}}


if __name__ == "__main__":
    what, src, out = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
    data = src.read_bytes()
    if what == "pieces":
        C.run(piece, [(f"covtype.data, {m} MiB in", data[m << 20:(m + 2) << 20]) for m in (0, 16, 32, 48, 64)], out, sys.argv[4])
    else:
        with TemporaryDirectory() as td, open(out, "a") as o:
            for arm, s in by_hand(data, ("formula", "lookup")).items():
                print(json.dumps({"file": src.name, "bytes": len(data), "stream": arm, "cm3 columns": M.archive(s, 20, Path(td))}), file=o, flush=True)
