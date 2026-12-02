"""Hints against the same formulas used the old way, on the tables where ../formula-search (or ../recurrences) kept a formula.

The formulas are the stored ones: nothing is searched again. Every size is a real archive of our context mixer told the columns
(2^18 buckets), decoded and compared with the table, except the control with the hints of other rows, which cannot be decoded.

Arms: as it is; moved (the columns in the order the hints need, no hints); formula hint; lookup hint (the last value seen with the
same parent cells, no arithmetic); two hints (both); wrong rows (the two hints of each column dealt to other rows).

    python3 evaluate.py CSVDIR FOUND.jsonl OUT.jsonl WORKERS [above]
"""
import json
import os
import random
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
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location("formula_evaluate", HERE.parent / "formula-search/evaluate.py")
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)
S, R = H.S, H.R


def head_of(data, packed, above):
    """Header of the stream that the stored formulas give on this table."""
    formulas = [S.unpack(bytes.fromhex(h), 0)[0] for h in packed]
    delim, rows, k = S.load(data)
    body, plain = S.columns_of(rows, k)
    columns = plain + ([S.Column([b""] + [r[c] for r in body[:-1]], plain[c].format()) for c in range(k)] if above else [])
    cells = {f.target: S.replace(body, columns, f) for f in formulas}
    out = (R.stream if above else S.stream)(delim, k, formulas, columns, rows, cells)
    assert (R.decode if above else S.decode)(out) == data
    return out[3:H.read_head(out, 3)[4]]


def run(task):
    where, name, packed, above = task
    t0 = time.time()
    try:
        data, _ = E.prepare((where / (name.replace("/", "__") + ".csv")).read_bytes())
        head = head_of(data, packed, above)
        h = H.Hinter(head, "fl")
        row = {"table": name, "bytes": len(data), "formulas": len(packed), "moved_columns": sum(a != b for a, b in enumerate(h.order))}
        with TemporaryDirectory(dir=where.parent) as td:
            td = Path(td)
            for arm, hd, kinds in (("as it is", None, ""), ("moved", head, ""), ("formula hint", head, "f"), ("lookup hint", head, "l"), ("two hints", head, "fl")):
                a = H.pack(data, hd, kinds, td)
                assert H.decode(a, td) == data
                row[arm] = len(a)
            text = H.layout(data, h.delim, h.k, h.order)
            asked = h.asked(text)
            by, rng = {}, random.Random(7)
            for i, hints in asked:
                by.setdefault(i, []).append(hints)
            cells = [c for r in text.split(b"\n") for c in [H.FIELD.split(r)] if len(c) == h.k]
            row["hint_is_cell"] = {str(i): round(sum(x[0] == c[i] for x, c in zip(v, cells)) / max(1, len(cells)), 4) for i, v in by.items()} \
                if all(len(v) == len(cells) for v in by.values()) else None
            for v in by.values():
                rng.shuffle(v)
            at = dict.fromkeys(by, 0)
            wrong = []
            for i, _ in asked:
                wrong += by[i][at[i]]
                at[i] += 1
            row["wrong rows"] = len(H.pack(data, head, "fl", td, b"".join(x + b"\n" for x in wrong)))
        row["seconds"] = round(time.time() - t0)
        return row
    except Exception:
        return {"table": name, "error": traceback.format_exc().strip().splitlines()[-1][:200], "seconds": round(time.time() - t0)}


def main():
    where, src, out, workers = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4])
    above = "above" in sys.argv[5:]
    done = {json.loads(x)["table"] for x in out.open()} if out.exists() else set()
    todo = []
    for r in map(json.loads, src.open()):
        packed = r.get("row above packed") if above else r.get("packed")
        if packed and r["table"] not in done:
            todo.append((where, r["table"], packed, above))
    with ProcessPoolExecutor(workers) as ex, out.open("a") as o:
        for f in as_completed([ex.submit(run, q) for q in todo]):
            row = f.result()
            print(json.dumps(row, ensure_ascii=False), file=o, flush=True)
            print(row["table"], row.get("seconds"), row.get("error", ""), flush=True)


if __name__ == "__main__":
    main()
