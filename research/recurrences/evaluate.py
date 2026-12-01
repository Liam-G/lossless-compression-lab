"""Recurrences on the tables of ../formula-search/tables.json, at most MAXBYTES and MAXCOLS, against formulas in the same row.

Arms: original; same row only (the same program without the row above); with the row above; only the row shuffled (whole rows are permuted:
formulas with the row above should vanish, formulas inside the row stay).

    python3 evaluate.py search CSVDIR PART OUT.jsonl WORKERS [NAME ...]
    python3 evaluate.py cm3 CSVDIR OUT.jsonl OUT-CM3.jsonl WORKERS
"""
import hashlib
import importlib.util
import json
import random
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
for d in ("context-mixer", "lattice-prediction", "formula-search", "recurrences"):
    sys.path.insert(0, str(HERE.parent / d))
import recurrences as R  # noqa: E402

spec = importlib.util.spec_from_file_location("formula_evaluate", HERE.parent / "formula-search/evaluate.py")
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)
S = R.S
MAXBYTES, MAXCOLS = 900_000, 30


def shuffled_rows(data):
    got = S.load(data)
    if not got:
        return data
    delim, rows, k = got
    at = [i for i, r in enumerate(rows) if len(r) == k][1:]
    keep = [rows[i] for i in at]
    random.Random(7).shuffle(keep)
    rows = list(rows)
    for i, r in zip(at, keep):
        rows[i] = r
    return S.join(rows, delim)


def run(task):
    where, t = task
    t0 = time.time()
    try:
        raw = (where / (t["table"].replace("/", "__") + ".csv")).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == t["sha256"]
        data, _ = E.prepare(raw)
        row = {"table": t["table"], "part": t["part"], "bytes": len(data)}
        with TemporaryDirectory(dir=where.parent) as td:
            td = Path(td)
            row["original"] = E.sizes(b"\0" + data, td)
            for arm, lag in (("same row", False), ("row above", True)):
                out, info = R.encode(data, lag=lag)
                fs = info.pop("_formulas", [])
                assert R.decode(out) == data
                row[arm] = E.sizes(out, td) if fs else row["original"]
                row[arm + " info"] = info
                row[arm + " packed"] = [f.pack().hex() for f in fs]
            row["seconds"] = round(time.time() - t0)
            d = shuffled_rows(data)
            out, info = R.encode(d)
            info.pop("_formulas", None)
            assert R.decode(out) == d
            row["shuffled"] = {"formulas": [(f["text"], f["lag"]) for f in info["formulas"]]}
        return row
    except Exception:
        return {"table": t["table"], "part": t["part"], "error": traceback.format_exc().strip().splitlines()[-1][:200], "seconds": round(time.time() - t0)}


def cm3_row(task):
    import columns_eval as CE
    where, t, row = task
    data, _ = E.prepare((where / (t["table"].replace("/", "__") + ".csv")).read_bytes())
    delim, rows, k = S.load(data)
    body, plain = S.columns_of(rows, k)
    above = [S.Column([b""] + [r[c] for r in body[:-1]], plain[c].format()) for c in range(k)]
    out = {"table": t["table"], "part": t["part"], "bytes": len(data)}
    with TemporaryDirectory(dir=where.parent) as td:
        td = Path(td)
        arms = {"original": b"\0" + data}
        for arm in ("same row", "row above"):
            fs = [S.unpack(bytes.fromhex(h), 0)[0] for h in row[arm + " packed"]]
            if fs:
                cells = {f.target: S.replace(body, plain + above, f) for f in fs}
                arms[arm] = R.stream(delim, k, fs, plain + above, rows, cells)
                assert R.decode(arms[arm]) == data
            else:
                arms[arm] = arms["original"]
        for name, s in arms.items():
            (td / "s").write_bytes(s)
            out[name] = CE.archive(td / "s", dict(CE.STRONG, CM3_BITS="18", **CE.ARMS["columns"]), td)
    return out


def main():
    what, where = sys.argv[1], Path(sys.argv[2])
    tables = {t["table"]: t for t in json.loads((HERE.parent / "formula-search/tables.json").read_text())["tables"]}
    if what == "search":
        part, out, workers, only = sys.argv[3], Path(sys.argv[4]), int(sys.argv[5]), sys.argv[6:]
        done = {json.loads(x)["table"] for x in out.open()} if out.exists() else set()
        todo = [(where, t) for t in tables.values() if t["part"] == part and t["table"] not in done and t["bytes"] < MAXBYTES
                and t["columns"] <= MAXCOLS and (not only or t["table"] in only)]
        todo.sort(key=lambda q: -q[1]["bytes"] * q[1]["columns"])
        fn = run
    else:
        src, out, workers = Path(sys.argv[3]), Path(sys.argv[4]), int(sys.argv[5])
        done = {json.loads(x)["table"] for x in out.open()} if out.exists() else set()
        todo = [(where, tables[r["table"]], r) for r in map(json.loads, src.open())
                if r["table"] not in done and "error" not in r and any(f["lag"] for f in r["row above info"]["formulas"])]
        fn = cm3_row
    with ProcessPoolExecutor(workers) as ex, out.open("a") as o:
        for f in as_completed([ex.submit(fn, q) for q in todo]):
            row = f.result()
            print(json.dumps(row, ensure_ascii=False), file=o, flush=True)
            print(row["table"], row.get("seconds"), row.get("error", ""), flush=True)


if __name__ == "__main__":
    main()
