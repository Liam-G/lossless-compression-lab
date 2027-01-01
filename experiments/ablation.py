"""The number model with parts left out: which of its predictors carry the gain (second paper, Section 5.4).

    python3 -m experiments.ablation tables DIR OUT.jsonl WORKERS [BYTES]      every *.csv in DIR, cut at a line end (default 256 KiB)

A predictor that is left out gets no weight in the mixture, gives nothing to the mixer of CM3 and keeps no histogram of its errors: the
same path as a predictor that has nothing to say for a cell. The regressions are still fitted, and the nearest row still uses their weights. Every size is a real archive, decoded and compared.
"""
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from tempfile import TemporaryDirectory

from tabhints import mixer as M

ABOVE, TREND, MEAN, FIT, FAST, NEAREST, SAME, GROUP = 1, 2, 4, 8, 32, 64, 128, 256       # the bits of CM3_NUMBERS_WITHOUT (cm3/numbers.hpp)
EVERY = ABOVE | TREND | MEAN | FIT | FAST | NEAREST | SAME | GROUP
WITHOUT = {"all predictors": 0, "without the cell above": ABOVE, "without the trend": TREND, "without the mean": MEAN, "without the slow regression": FIT,
           "without the fast regression": FAST, "without the nearest row": NEAREST, "without the last of the group": SAME,
           "without the mean of the group": GROUP, "without both regressions": FIT | FAST, "without regressions and nearest row": FIT | FAST | NEAREST,
           "without both groups": SAME | GROUP, "only the cell above": EVERY - ABOVE, "only the two regressions": EVERY - FIT - FAST}
ARMS = {"no number model": M.TOLD, "without the origins": {**M.TOLD, "CM3_NUMBERS": "3"},
        **{name: {**M.NUMBERS, "CM3_NUMBERS_WITHOUT": str(bits)} if bits else M.NUMBERS for name, bits in WITHOUT.items()}}


def job(name, data, arm):
    t0 = time.time()
    try:
        with TemporaryDirectory() as td:
            row = {"size": M.archive(data, M.size_class(len(data)), Path(td), ARMS[arm])}
    except Exception as e:                                # reported, not hidden
        row = {"error": f"{type(e).__name__}: {e}"[:200]}
    return {"table": name, "arm": arm, "bytes": len(data), **row, "seconds": round(time.time() - t0, 1)}


def run(tables, out, workers):
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {(r["table"], r["arm"]) for r in map(json.loads, out.open())} if out.exists() else set()
    todo = [(n, d, a) for n, d in tables.items() for a in ARMS if (n, a) not in done]
    with ProcessPoolExecutor(int(workers)) as ex, out.open("a") as o:
        for f in as_completed([ex.submit(job, *j) for j in todo]):
            print(json.dumps(f.result(), ensure_ascii=False), file=o, flush=True)


def cut(data, cap):
    return data if len(data) <= cap else data[:data.rfind(b"\n", 0, cap) + 1]


if __name__ == "__main__":
    a = sys.argv
    if a[1:2] == ["tables"] and len(a) in (5, 6):
        cap = int(a[5]) if len(a) == 6 else 262144
        run({f.stem: cut(f.read_bytes(), cap) for f in sorted(Path(a[2]).glob("*.csv"))}, a[3], a[4])
    else:
        sys.exit(__doc__)
