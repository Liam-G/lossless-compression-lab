"""The automatic search on the 2 MiB forest-cover pieces where the hand-written hillshade formula was measured
(../formula-columns/results.jsonl, kind "heldout"), with the same CM3 settings. Piece 0 was used while developing the search.

    python3 covertype.py COVTYPE_GZ WORK OUT.jsonl WORKERS
"""
import gzip
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from tempfile import TemporaryDirectory

import evaluate as E
import formula_search as S


def piece(task):
    import columns_eval as CE
    data, mib, work = task
    out, info = S.encode(data)
    formulas = info.pop("_formulas", [])
    assert S.decode(out) == data
    row = {"file": f"covtype.data, {mib} MiB in", "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()[:16], "info": info,
           "packed": [f.pack().hex() for f in formulas]}
    with TemporaryDirectory(dir=work) as td:
        td = Path(td)
        for name, s in {"original": b"\0" + data, "formula": out, "constant": E.control(data, formulas, "constant"),
                        "lookup": E.control(data, formulas, "lookup")}.items():
            (td / "s").write_bytes(s)
            row[name] = E.sizes(s, td)
            row[name]["cm3 columns"] = CE.archive(td / "s", dict(CE.STRONG, CM3_BITS="18", **CE.ARMS["columns"]), td)
    return row


if __name__ == "__main__":
    whole = gzip.open(sys.argv[1]).read()
    work, out, workers = Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4])
    with ProcessPoolExecutor(workers) as ex, out.open("a") as o:
        for f in as_completed([ex.submit(piece, (whole[m << 20:(m + 2) << 20], m, work)) for m in (0, 16, 32, 48, 64)]):
            print(json.dumps(f.result(), ensure_ascii=False), file=o, flush=True)
