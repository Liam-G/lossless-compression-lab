"""Formulas that may also use the row above, on the tables of the population under 900 kB and 30 columns (Section 5.2).

    python3 -m experiments.recurrences search CSVDIR development|held-out OUT.jsonl WORKERS
    python3 -m experiments.recurrences cm3 CSVDIR FOUND.jsonl OUT.jsonl WORKERS           tables that use the row above
    python3 -m experiments.recurrences differences CSVDIR FOUND.jsonl OUT.jsonl WORKERS   ... with plain differences instead of recurrences

"differences" was added after the held-out run: every formula with the row above is replaced by target = prev(target); nothing is searched.
"""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from . import common as C
from tabhints import mixer as M
from tabhints import recurrences as R

S = C.S
MAXBYTES, MAXCOLS = 900_000, 30


def search(name, where):
    data, _ = C.read(where, name)
    row = {"table": name, "part": C.TABLES[name]["part"], "bytes": len(data)}
    with TemporaryDirectory() as td:
        td = Path(td)
        row["original"] = C.sizes(b"\0" + data, td)
        for arm, lag in (("same row", False), ("row above", True)):
            out, info = R.encode(data, lag=lag)
            fs = info.pop("_formulas", [])
            assert R.decode(out) == data
            row[arm] = C.sizes(out, td) if fs else row["original"]
            row[arm + " info"] = info
            row[arm + " packed"] = [f.pack().hex() for f in fs]
        d = C.shuffled_rows(data)
        out, info = R.encode(d)
        assert R.decode(out) == d
        row["shuffled"] = {"formulas": [(f["text"], f["lag"]) for f in info["formulas"]]}
    return row


def stream(data, formulas):
    delim, rows, k = S.load(data)
    body, plain = S.columns_of(rows, k)
    columns = plain + [S.Column([b""] + [r[c] for r in body[:-1]], plain[c].format()) for c in range(k)]
    cells = {f.target: S.replace(body, columns, f) for f in formulas}
    out = R.stream(delim, k, formulas, columns, rows, cells)
    assert R.decode(out) == data
    return out


def cm3(name, where, found):
    data, _ = C.read(where, name)
    row = {"table": name, "part": C.TABLES[name]["part"], "bytes": len(data)}
    with TemporaryDirectory() as td:
        row["original"] = M.archive(b"\0" + data, 18, Path(td))
        for arm in ("same row", "row above"):
            row[arm] = M.archive(stream(data, C.unpack(found[arm + " packed"])), 18, Path(td)) if found[arm + " packed"] else row["original"]
    return row


def differences(name, where, found):
    data, _ = C.read(where, name)
    k = S.load(data)[2]
    fs = C.unpack(found["row above packed"])
    swap = [f if all(p < k for p in f.parents()) else S.Formula(f.target, 0, [(S.Fraction(1), (("x", f.target + k),))]) for f in fs]
    s = stream(data, swap)
    texts = [f["text"].split(" = ")[0].split(" ")[-1].lower() for f in found["row above info"]["formulas"]]
    with TemporaryDirectory() as td:
        return {"table": name, "differences": sum(f is not g for f, g in zip(fs, swap)),
                "on_row_numbers": [t for t, f, g in zip(texts, fs, swap) if f is not g and t in ("rownames", "id", "x")],
                **C.sizes(s, Path(td)), "cm3 columns": M.archive(s, 18, Path(td))}


if __name__ == "__main__":
    what, where, third, out, workers = sys.argv[1:6]
    if what == "search":
        todo = [t for t in C.TABLES.values() if t["part"] == third and t["bytes"] < MAXBYTES and t["columns"] <= MAXCOLS]
        C.run(search, [(t["table"], where) for t in sorted(todo, key=lambda t: -t["bytes"] * t["columns"])], out, workers)
    else:
        todo = [(r["table"], where, r) for r in C.lines(third) if "error" not in r and any(f["lag"] for f in r["row above info"]["formulas"])]
        C.run({"cm3": cm3, "differences": differences}[what], todo, out, workers)
