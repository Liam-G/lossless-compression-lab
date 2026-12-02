"""Added after the held-out run: how much of the gain is plain differences?

For every table that uses the row above, keep the formulas inside the row and replace each formula with the row above by the plain
difference of its column (target = prev(target)). No new search. xz (best layout) and CM3 told the columns; every stream decoded.

    python3 differences.py CSVDIR RESULTS.jsonl OUT.jsonl WORKERS
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from tempfile import TemporaryDirectory

import importlib.util

spec = importlib.util.spec_from_file_location("recurrence_evaluate", Path(__file__).resolve().parent / "evaluate.py")
V = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V)
R, S, E = V.R, V.S, V.E


def one(task):
    import columns_eval as CE
    where, row = task
    data, _ = E.prepare((where / (row["table"].replace("/", "__") + ".csv")).read_bytes())
    delim, rows, k = S.load(data)
    body, plain = S.columns_of(rows, k)
    above = [S.Column([b""] + [r[c] for r in body[:-1]], plain[c].format()) for c in range(k)]
    columns = plain + above
    fs = [S.unpack(bytes.fromhex(h), 0)[0] for h in row["row above packed"]]
    swap = [f if all(p < k for p in f.parents()) else S.Formula(f.target, 0, [(S.Fraction(1), (("x", f.target + k),))]) for f in fs]
    cells = {f.target: S.replace(body, columns, f) for f in swap}
    s = R.stream(delim, k, swap, columns, rows, cells)
    assert R.decode(s) == data
    out = {"table": row["table"], "differences": sum(f is not g for f, g in zip(fs, swap)),
           "on_row_numbers": [row["row above info"]["formulas"][i]["text"] for i, (f, g) in enumerate(zip(fs, swap))
                              if f is not g and row["row above info"]["formulas"][i]["text"].split(" = ")[0].split(" ")[-1].lower() in ("rownames", "id", "x")]}
    with TemporaryDirectory(dir=where.parent) as td:
        td = Path(td)
        out.update(E.sizes(s, td))
        (td / "s").write_bytes(s)
        out["cm3 columns"] = CE.archive(td / "s", dict(CE.STRONG, CM3_BITS="18", **CE.ARMS["columns"]), td)
    return out


if __name__ == "__main__":
    where, src, dst, workers = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), int(sys.argv[4])
    todo = [(where, r) for r in map(json.loads, open(src)) if "error" not in r and any(f["lag"] for f in r["row above info"]["formulas"])]
    with ProcessPoolExecutor(workers) as ex, dst.open("w") as o:
        for f in as_completed([ex.submit(one, q) for q in todo]):
            print(json.dumps(f.result()), file=o, flush=True)
