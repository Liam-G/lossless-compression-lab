"""Shared-factor trees on the tables of ../formula-search/tables.json (same preparation), with controls.

Arms: original; ten (only differences and powers of ten); factors; and the factors search on a smeared copy, where every number
got noise of a tenth of its standard deviation, so that no hidden unit is left.

    python3 evaluate.py search CSVDIR PART OUT.jsonl WORKERS [NAME ...]
    python3 evaluate.py cm3 CSVDIR OUT.jsonl OUT-CM3.jsonl WORKERS          CM3 told the columns where a factor was kept
"""
import hashlib
import importlib.util
import json
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

HERE = Path(__file__).resolve().parent
for d in ("context-mixer", "lattice-prediction", "formula-search", "shared-factors"):
    sys.path.insert(0, str(HERE.parent / d))
import shared_factors as T  # noqa: E402

spec = importlib.util.spec_from_file_location("formula_evaluate", HERE.parent / "formula-search/evaluate.py")
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)
S = T.S


def smeared(data):
    got = S.load(data)
    if not got:
        return data
    delim, rows, k = got
    body, columns = S.columns_of(rows, k)
    rng = np.random.default_rng(5)
    new = {}
    for c, col in enumerate(columns):
        v = T.shrink(col.v) if col.kind == "number" else None
        if v is None:
            continue
        w = max(1, int(v.std() / 10))
        noise = rng.integers(-w, w + 1, len(col.v)).tolist()
        new[c] = [b"" if x is None else col.text(col.spot(x + e)) for x, e in zip(col.v, noise)]
        new[c] = [r[c] if x is None else y for r, x, y in zip(body, col.v, new[c])]
    out, i = [], 0
    for r in rows:
        if len(r) == k:
            r = [new[c][i] if c in new else x for c, x in enumerate(r)]
            i += 1
        out.append(r)
    return S.join(out, delim)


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
            for arm, kinds in (("ten", "ten"), ("factors", "all")):
                out, info = T.encode(data, kinds)
                assert T.decode(out) == data
                row[arm] = E.sizes(out, td) if info["trees"] else row["original"]
                row[arm + " info"] = info
            row["seconds"] = round(time.time() - t0)
            d = smeared(data)
            out, info = T.encode(d)
            assert T.decode(out) == d
            row["smeared"] = {"trees": [q for q in info["trees"] if q["kind"] == "factor"]}
            if row["smeared"]["trees"]:
                row["smeared"].update(original=E.sizes(b"\0" + d, td), ten=E.sizes(T.encode(d, "ten")[0], td), factors=E.sizes(out, td))
        return row
    except Exception:
        return {"table": t["table"], "part": t["part"], "error": traceback.format_exc().strip().splitlines()[-1][:200], "seconds": round(time.time() - t0)}


def cm3_row(task):
    import columns_eval as CE
    where, t = task
    data, _ = E.prepare((where / (t["table"].replace("/", "__") + ".csv")).read_bytes())
    out = {"table": t["table"], "part": t["part"], "bytes": len(data)}
    with TemporaryDirectory(dir=where.parent) as td:
        td = Path(td)
        for name, s in {"original": b"\0" + data, "ten": T.encode(data, "ten")[0], "factors": T.encode(data)[0]}.items():
            (td / "s").write_bytes(s)
            out[name] = CE.archive(td / "s", dict(CE.STRONG, CM3_BITS="18", **CE.ARMS["columns"]), td)
    return out


def main():
    what, where = sys.argv[1], Path(sys.argv[2])
    tables = {t["table"]: t for t in json.loads((HERE.parent / "formula-search/tables.json").read_text())["tables"]}
    if what == "search":
        part, out, workers, only = sys.argv[3], Path(sys.argv[4]), int(sys.argv[5]), sys.argv[6:]
        done = {json.loads(x)["table"] for x in out.open()} if out.exists() else set()
        todo = [(where, t) for t in tables.values() if t["part"] == part and t["table"] not in done and (not only or t["table"] in only)]
        todo.sort(key=lambda q: -min(q[1]["bytes"], E.CAP))
        fn = run
    else:
        src, out, workers = Path(sys.argv[3]), Path(sys.argv[4]), int(sys.argv[5])
        done = {json.loads(x)["table"] for x in out.open()} if out.exists() else set()
        todo = [(where, tables[r["table"]]) for r in map(json.loads, src.open())
                if "error" not in r and any(q["kind"] == "factor" for q in r["factors info"]["trees"]) and r["table"] not in done]
        fn = cm3_row
    with ProcessPoolExecutor(workers) as ex, out.open("a") as o:
        for f in as_completed([ex.submit(fn, q) for q in todo]):
            row = f.result()
            print(json.dumps(row, ensure_ascii=False), file=o, flush=True)
            print(row["table"], row.get("seconds"), row.get("error", ""), flush=True)


if __name__ == "__main__":
    main()
