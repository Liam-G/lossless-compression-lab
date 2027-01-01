"""Everyday tools on the second population, for scale (second paper, Section 5.1).

    python3 -m experiments.landscape tables DIR OUT.jsonl WORKERS      the first 256 KiB of every *.csv in DIR

The tools and their settings are those of experiments.record. Every size is a real archive, decoded and compared.
"""
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from .numbers import CAP, cut
from .record import size

TOOLS = ["zstd -19 --long=27", "bzip2 -9", "brotli -q 11", "PPMd (7z, order 16)"]


def job(name, data, tool):
    t0 = time.time()
    try:
        row = {"size": size(tool, data)}
    except Exception as e:                                # reported, not hidden
        row = {"error": f"{type(e).__name__}: {e}"[:200]}
    return {"table": name, "arm": tool, "bytes": len(data), **row, "seconds": round(time.time() - t0, 1)}


if __name__ == "__main__":
    a = sys.argv
    if a[1:2] != ["tables"] or len(a) != 5:
        sys.exit(__doc__)
    tables, out = {f.stem: cut(f.read_bytes(), CAP) for f in sorted(Path(a[2]).glob("*.csv"))}, Path(a[3])
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {(r["table"], r["arm"]) for r in map(json.loads, out.open())} if out.exists() else set()
    with ProcessPoolExecutor(int(a[4])) as ex, out.open("a") as o:
        for f in as_completed([ex.submit(job, n, d, t) for n, d in tables.items() for t in TOOLS if (n, t) not in done]):
            print(json.dumps(f.result(), ensure_ascii=False), file=o, flush=True)
