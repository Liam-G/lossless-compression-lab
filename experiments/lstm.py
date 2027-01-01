"""paq8px at level 8 with its LSTM, with and without the number model, on the second population (second paper, Section 5.3).

    python3 -m experiments.lstm tables DIR OUT.jsonl WORKERS [BYTES]      every *.csv in DIR, cut at a line end (default 75,000 bytes)

Level 6 is run too, on the same bytes, so that each table has four archives. With the LSTM an archive needs about 1.6 GB and several minutes.
PAQ8PX and PAQ8PX_NUMBERS name the two programs. Every size is a real archive, decoded and compared.
"""
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from tempfile import TemporaryDirectory

from .numbers import PAQ, cut

CUT = 75000
LEVELS = ["-8L", "-6"]
ARMS = ["paq8px", "paq8px + numbers"]


def job(name, data, arm, level):
    t0 = time.time()
    try:
        with TemporaryDirectory() as td:
            binary, a, b, c = Path(os.environ[PAQ[arm]]).resolve(), Path(td, "stream"), Path(td, "archive"), Path(td, "back")
            a.write_bytes(data)
            subprocess.run([binary, level, a, b], cwd=td, check=True, capture_output=True)
            subprocess.run([binary, "-d", b, c], cwd=td, check=True, capture_output=True)
            if c.read_bytes() != data:
                raise ValueError("round trip failed")
            row = {"size": b.stat().st_size}
    except Exception as e:                                # reported, not hidden
        row = {"error": f"{type(e).__name__}: {e}"[:200]}
    return {"table": name, "arm": arm, "level": level, "bytes": len(data), **row, "seconds": round(time.time() - t0, 1)}


def run(tables, out, workers):
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {(r["table"], r["arm"], r["level"]) for r in map(json.loads, out.open())} if out.exists() else set()
    todo = [(n, d, a, v) for v in LEVELS for n, d in sorted(tables.items(), key=lambda t: -len(t[1])) for a in ARMS if (n, a, v) not in done]
    with ProcessPoolExecutor(int(workers)) as ex, out.open("a") as o:
        for f in as_completed([ex.submit(job, *j) for j in todo]):
            print(json.dumps(f.result(), ensure_ascii=False), file=o, flush=True)


if __name__ == "__main__":
    a = sys.argv
    if a[1:2] == ["tables"] and len(a) in (5, 6):
        cap = int(a[5]) if len(a) == 6 else CUT
        run({f.stem: cut(f.read_bytes(), cap) for f in sorted(Path(a[2]).glob("*.csv"))}, a[3], a[4])
    else:
        sys.exit(__doc__)
