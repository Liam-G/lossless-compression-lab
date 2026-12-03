"""Added after the held-out run (no new search): the old way with the columns in the order the hints use.

Every hints arm moves a guessed column right after the columns its formula needs; the old way of ../formula-search keeps the order. This
arm separates the two: the cells are replaced by their ranks as in the old way, and the columns are moved as for the hints. Archives are
decoded and compared, with the settings of evaluate.py.

    python3 ordered.py CSVDIR FOUND.jsonl OUT.jsonl WORKERS
"""
import importlib.util
import json
import os
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from tempfile import TemporaryDirectory

for q in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[q] = "1"
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hints as H  # noqa: E402

spec = importlib.util.spec_from_file_location("hints_evaluate", HERE / "evaluate.py")
V = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V)


def run(task):
    where, name, packed = task
    t0 = time.time()
    try:
        data, _ = V.E.prepare((where / (name.replace("/", "__") + ".csv")).read_bytes())
        head = V.head_of(data, packed, False)
        with TemporaryDirectory(dir=where.parent) as td:
            a = H.pack_ranks(data, head, Path(td), moved=True)
            if a is None:
                return {"table": name, "ranks, moved": None, "seconds": round(time.time() - t0)}
            assert H.decode(a, Path(td)) == data
        return {"table": name, "ranks, moved": len(a), "seconds": round(time.time() - t0)}
    except Exception:
        return {"table": name, "error": traceback.format_exc().strip().splitlines()[-1][:200], "seconds": round(time.time() - t0)}


def main():
    where, src, out, workers = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4])
    done = {json.loads(x)["table"] for x in out.open()} if out.exists() else set()
    todo = [(where, r["table"], r["packed"]) for r in map(json.loads, src.open()) if r.get("packed") and r["table"] not in done]
    with ProcessPoolExecutor(workers) as ex, out.open("a") as o:
        for f in as_completed([ex.submit(run, q) for q in todo]):
            row = f.result()
            print(json.dumps(row), file=o, flush=True)
            print(row["table"], row.get("seconds"), row.get("error", ""), flush=True)


if __name__ == "__main__":
    main()
