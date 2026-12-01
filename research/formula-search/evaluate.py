"""Formula search on the fixed population of real tables (tables.json), with controls.

Every table: the first 2 MiB in whole lines, without the row-number column that the export added (if it is exactly 1, 2, 3, ...).
Arms: original; formula (decoded and compared); the same predicted columns around a constant; the same columns predicted by the
last value seen with the same values in the formula's columns (no formula, no decoder: sizes only); and the whole search on the
table with every column shuffled on its own, where nothing should be found.

    python3 evaluate.py search CSVDIR PART OUT.jsonl WORKERS [NAME ...]      xz gate, all tables of a part
    python3 evaluate.py cm3 CSVDIR OUT.jsonl OUT-CM3.jsonl WORKERS           CM3 told the columns where something was found
"""
import hashlib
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
for d in ("lattice-prediction", "context-mixer", "formula-search"):
    sys.path.insert(0, str(HERE.parent / d))
import auto_table  # noqa: E402
import formula_search as S  # noqa: E402

CAP = 2 << 20


def prepare(data):
    if len(data) > CAP:
        data = data[:data.rfind(b"\n", 0, CAP) + 1]
    rows = S.split(data, b",")
    k = len(rows[0])
    body = [r for r in rows[1:] if len(r) == k]
    number = all(r[0].strip(b'"') == b"%d" % (i + 1) for i, r in enumerate(body))
    if number:
        rows = [r[1:] if len(r) == k else r for r in rows]
    return S.join(rows, b","), number


def shuffled(data):
    """Every column permuted on its own (complete rows only, first row kept)."""
    got = S.load(data)
    if not got:
        return data
    delim, rows, k = got
    at = [i for i, r in enumerate(rows) if len(r) == k][1:]
    rng = random.Random(7)
    cols = [[rows[i][c] for i in at] for c in range(k)]
    for c in cols:
        rng.shuffle(c)
    rows = list(rows)
    for j, i in enumerate(at):
        rows[i] = [c[j] for c in cols]
    return S.join(rows, delim)


def lookup_predictions(columns, f, n):
    """Last value of the target seen with the same parents; None where the formula has no prediction."""
    base = f.predictions(columns, n)
    col, last, out = columns[f.target], {}, []
    start = S.constant(columns, f.target).predictions(columns, n)[0]
    keys = zip(*[columns[p].v for p in f.parents()])
    for q, v, key in zip(base, col.v, keys):
        out.append(None if q is None else last.get(key, start))
        if v is not None:
            last[key] = v * 256
    return out


def control(data, formulas, how):
    delim, rows, k = S.load(data)
    body, columns = S.columns_of(rows, k)
    cells, fs = {}, []
    for f in formulas:
        g = S.constant(columns, f.target) if how == "constant" else f
        p = lookup_predictions(columns, f, len(body)) if how == "lookup" else None
        cells[f.target] = S.replace(body, columns, g, p)
        fs.append(g)
    return S.stream(delim, k, fs, columns, rows, cells)


def sizes(s, td):
    r = auto_table.sizes(s, td)
    t, _ = auto_table.encode(s)
    r["layout, xz -9e"] = auto_table.sizes(t, td)["xz -9e"]
    return r


def run(task):
    where, t, with_shuffle = task
    t0 = time.time()
    try:
        raw = (where / (t["table"].replace("/", "__") + ".csv")).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == t["sha256"]
        data, dropped = prepare(raw)
        out, info = S.encode(data)
        formulas = info.pop("_formulas", [])
        row = {"table": t["table"], "part": t["part"], "bytes": len(data), "row_numbers_dropped": dropped, "info": info,
               "packed": [f.pack().hex() for f in formulas]}
        row["seconds"] = round(time.time() - t0)
        with TemporaryDirectory(dir=where.parent) as td:
            td = Path(td)
            row["original"] = sizes(b"\0" + data, td)
            if formulas:
                assert S.decode(out) == data
                row["formula"] = sizes(out, td)
                for how in ("constant", "lookup"):
                    row[how] = sizes(control(data, formulas, how), td)
            if with_shuffle:
                d = shuffled(data)
                o2, i2 = S.encode(d)
                i2.pop("_formulas", None)
                row["shuffled"] = {"formulas": [q["text"] for q in i2["formulas"]], "original": sizes(b"\0" + d, td), "formula": sizes(o2, td)}
        return row
    except Exception:
        return {"table": t["table"], "part": t["part"], "error": traceback.format_exc().strip().splitlines()[-1][:200], "seconds": round(time.time() - t0)}


def cm3_row(task):
    import columns_eval as CE
    where, t, row = task
    raw = (where / (t["table"].replace("/", "__") + ".csv")).read_bytes()
    data, _ = prepare(raw)
    formulas = [S.unpack(bytes.fromhex(h), 0)[0] for h in row["packed"]]
    delim, rows, k = S.load(data)
    body, columns = S.columns_of(rows, k)
    cells = {f.target: S.replace(body, columns, f) for f in formulas}
    streams = {"original": b"\0" + data, "formula": S.stream(delim, k, formulas, columns, rows, cells),
               "constant": control(data, formulas, "constant"), "lookup": control(data, formulas, "lookup")}
    assert S.decode(streams["formula"]) == data
    out = {"table": t["table"], "part": t["part"], "bytes": len(data)}
    with TemporaryDirectory(dir=where.parent) as td:
        td = Path(td)
        for name, s in streams.items():
            (td / "s").write_bytes(s)
            out[name] = CE.archive(td / "s", dict(CE.STRONG, CM3_BITS="18", **CE.ARMS["columns"]), td)
    return out


def main():
    what, where = sys.argv[1], Path(sys.argv[2])
    tables = {t["table"]: t for t in json.loads((HERE / "tables.json").read_text())["tables"]}
    if what == "search":
        part, out, workers, only = sys.argv[3], Path(sys.argv[4]), int(sys.argv[5]), sys.argv[6:]
        done = {json.loads(x)["table"] for x in out.open()} if out.exists() else set()
        todo = [(where, t, "noshuffle" not in only) for t in tables.values() if t["part"] == part and t["table"] not in done
                and (not [o for o in only if o != "noshuffle"] or t["table"] in only)]
        todo.sort(key=lambda q: -min(q[1]["bytes"], CAP) * q[1]["columns"])
        fn = run
    else:
        src, out, workers = Path(sys.argv[3]), Path(sys.argv[4]), int(sys.argv[5])
        done = {json.loads(x)["table"] for x in out.open()} if out.exists() else set()
        todo = [(where, tables[r["table"]], r) for r in map(json.loads, src.open()) if r.get("packed") and r["table"] not in done]
        fn = cm3_row
    with ProcessPoolExecutor(workers) as ex, out.open("a") as o:
        for f in as_completed([ex.submit(fn, q) for q in todo]):
            row = f.result()
            print(json.dumps(row, ensure_ascii=False), file=o, flush=True)
            print(row["table"], row.get("seconds"), row.get("error", "")[-200:], flush=True)


if __name__ == "__main__":
    main()
