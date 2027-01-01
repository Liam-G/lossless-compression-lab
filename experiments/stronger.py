"""The formulas under a stronger mixer: paq8px on the tables where the search kept a formula (Section 5.4).

    python3 -m experiments.stronger CSVDIR FOUND.jsonl OUT.jsonl WORKERS [ARM ...]

The formulas are the stored ones: nothing is searched again. Of each table the first 256 KiB are taken, in whole lines, in two forms: as they
are, and as the stream of experiments.formulas (a header with the formulas, then the table with the predicted cells replaced by ranks). Both
go to CM3 told the columns, to paq8px at level 6, and to paq8px with the number model of the second paper. PAQ8PX and PAQ8PX_NUMBERS name the
two programs. Every size is a real archive, decoded and compared.
"""
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from tempfile import TemporaryDirectory

from . import common as C
from .formulas import streams
from .numbers import CAP, cut, paq8px
from tabhints import mixer as M

PROGRAMS = {"CM3": None, "paq8px": "PAQ8PX", "paq8px + numbers": "PAQ8PX_NUMBERS"}
ARMS = [p + view for p in PROGRAMS for view in ("", ", formulas")]


def job(name, where, packed, arm):
    t0 = time.time()
    try:
        data = cut(C.read(where, name)[0], CAP)
        program, _, view = arm.partition(",")
        s = streams(data, C.unpack(packed))["formula" if view else "original"]
        with TemporaryDirectory() as td:
            if PROGRAMS[program] is None:
                size = M.archive(s, 18, Path(td))         # the table "as it is" carries one byte that says so, as in experiments.formulas
            else:
                size = paq8px(Path(os.environ[PROGRAMS[program]]).resolve(), s if view else data, Path(td))
        row = {"bytes": len(data), "size": size}
    except Exception as e:                                # reported, not hidden
        row = {"error": f"{type(e).__name__}: {e}"[:200]}
    return {"table": name, "arm": arm, **row, "seconds": round(time.time() - t0, 1)}


if __name__ == "__main__":
    where, found, out, workers = sys.argv[1:5]
    arms, out = sys.argv[5:] or ARMS, Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {(r["table"], r["arm"]) for r in map(json.loads, out.open())} if out.exists() else set()
    todo = sorted((r for r in C.lines(found) if r.get("packed")), key=lambda r: -r["bytes"])
    with ProcessPoolExecutor(int(workers)) as ex, out.open("a") as o:
        for f in as_completed([ex.submit(job, r["table"], where, r["packed"], a) for a in arms for r in todo if (r["table"], a) not in done]):
            print(json.dumps(f.result(), ensure_ascii=False), file=o, flush=True)
