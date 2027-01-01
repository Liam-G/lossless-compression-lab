"""cmix on the second population, as the strongest general compressor we could run (second paper, Section 5.3).

    python3 -m experiments.cmix tables DIR OUT.jsonl [BYTES]      every *.csv in DIR, cut at a line end (default 75,000 bytes)

The same bytes as experiments/lstm.py, so each archive stands beside the four of paq8px. CMIX names the program (cmix 21, no dictionary).
If CMIX_NUMBERS is set instead, it names cmix with the number model (cmix/number-line.patch) and the arm is "cmix + numbers".
One archive at a time: cmix took 9 GB of memory and ten minutes for 75 kB on our machine. Every size is a real archive, decoded and compared.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from .lstm import CUT
from .numbers import cut


ARM, PROGRAM = ("cmix + numbers", "CMIX_NUMBERS") if "CMIX_NUMBERS" in os.environ else ("cmix", "CMIX")


def job(name, data):
    t0 = time.time()
    try:
        with TemporaryDirectory() as td:
            binary, a, b, c = Path(os.environ[PROGRAM]).resolve(), Path(td, "stream"), Path(td, "archive"), Path(td, "back")
            a.write_bytes(data)
            subprocess.run([binary, "-c", a, b], cwd=td, check=True, capture_output=True)
            packed = time.time() - t0
            subprocess.run([binary, "-d", b, c], cwd=td, check=True, capture_output=True)
            if c.read_bytes() != data:
                raise ValueError("round trip failed")
            row = {"size": b.stat().st_size, "packing seconds": round(packed, 1)}
    except Exception as e:                                # reported, not hidden
        row = {"error": f"{type(e).__name__}: {e}"[:200]}
    return {"table": name, "arm": ARM, "bytes": len(data), **row, "seconds": round(time.time() - t0, 1)}


def run(tables, out):
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {r["table"] for r in map(json.loads, out.open())} if out.exists() else set()
    with out.open("a") as o:
        for name, data in sorted(tables.items()):
            if name not in done:
                print(json.dumps(job(name, data), ensure_ascii=False), file=o, flush=True)


if __name__ == "__main__":
    a = sys.argv
    if a[1:2] == ["tables"] and len(a) in (4, 5):
        cap = int(a[4]) if len(a) == 5 else CUT
        run({f.stem: cut(f.read_bytes(), cap) for f in sorted(Path(a[2]).glob("*.csv"))}, a[3])
    else:
        sys.exit(__doc__)
