"""Hints on a long table: the formulas are searched in its first 2 MiB and used on the first MIB MiB.

Every size is a real archive of our context mixer told the columns (2^20 buckets), decoded and compared, except "wrong rows".

    python3 big.py TABLE MIB OUT.jsonl [ARM ...]       arms: "as it is", "moved", "formula hint", "lookup hint", "two hints", "wrong rows", "ranks", "ranks, moved" (the old way; added later)
"""
import hashlib
import json
import os
import random
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

for q in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[q] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hints as H  # noqa: E402

ARMS = {"as it is": "", "moved": "", "formula hint": "f", "lookup hint": "l", "two hints": "fl", "wrong rows": "fl", "ranks": None, "ranks, moved": None}


def main():
    src, mib, out = Path(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
    arms = sys.argv[4:] or list(ARMS)
    raw = src.read_bytes()
    data = raw[:raw.rfind(b"\n", 0, mib << 20) + 1] if len(raw) > mib << 20 else raw
    cache = out.parent / (src.name + ".formulas")
    if not cache.exists():
        head = H.formulas_of(data)
        cache.write_bytes(head or b"")
    head = cache.read_bytes() or None
    assert head, "no formula in the first 2 MiB"
    with TemporaryDirectory(dir=out.parent) as td:
        td = Path(td)
        for arm in arms:
            t0, kinds = time.time(), ARMS[arm]
            h = H.Hinter(head, kinds or "")
            lines = None
            if arm == "wrong rows":
                asked, by, rng = h.asked(H.layout(data, h.delim, h.k, h.order)), {}, random.Random(7)
                for i, x in asked:
                    by.setdefault(i, []).append(x)
                for v in by.values():
                    rng.shuffle(v)
                at = dict.fromkeys(by, 0)
                lines = []
                for i, _ in asked:
                    lines += by[i][at[i]]
                    at[i] += 1
                lines = b"".join(x + b"\n" for x in lines)
            if kinds is None:
                a = H.pack_ranks(data, head, td, moved=arm == "ranks, moved")
            else:
                a = H.pack(data, None if arm == "as it is" else head, kinds, td, lines)
            packed = round(time.time() - t0)
            if lines is None:
                assert H.decode(a, td) == data
            row = {"table": src.name, "mib": mib, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()[:16], "arm": arm,
                   "archive": len(a), "decoded": lines is None, "order": h.order if arm != "as it is" else None, "hint_fields": h.spec if kinds else "",
                   "seconds": [packed, round(time.time() - t0) - packed]}
            with out.open("a") as o:
                print(json.dumps(row), file=o)
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
