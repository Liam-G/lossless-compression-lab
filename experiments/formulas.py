"""Formula search on the population of tables, with controls (Section 5.1).

    python3 -m experiments.formulas search CSVDIR development|held-out OUT.jsonl WORKERS
    python3 -m experiments.formulas cm3 CSVDIR FOUND.jsonl OUT.jsonl WORKERS         only tables where a formula was kept

Arms: the original; the formulas (decoded and compared); the same columns as ranks around a constant; the same columns predicted by the last value
seen with the same inputs (no formula); and the whole search on the table with every column shuffled, where nothing should be found.
"""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from . import common as C
from tabhints import mixer as M

S = C.S


def search(name, where):
    data, dropped = C.read(where, name)
    out, info = S.encode(data)
    formulas = info.pop("_formulas", [])
    row = {"table": name, "part": C.TABLES[name]["part"], "bytes": len(data), "row_numbers_dropped": dropped, "info": info,
           "packed": [f.pack().hex() for f in formulas]}
    with TemporaryDirectory() as td:
        td = Path(td)
        row["original"] = C.sizes(b"\0" + data, td)
        if formulas:
            assert S.decode(out) == data
            row["formula"] = C.sizes(out, td)
            for how in ("constant", "lookup"):
                row[how] = C.sizes(C.control(data, formulas, how), td)
        d = C.shuffled_columns(data)
        o2, i2 = S.encode(d)
        row["shuffled"] = {"formulas": [q["text"] for q in i2["formulas"]], "original": C.sizes(b"\0" + d, td), "formula": C.sizes(o2, td)}
    return row


def streams(data, formulas):
    delim, rows, k = S.load(data)
    body, columns = S.columns_of(rows, k)
    cells = {f.target: S.replace(body, columns, f) for f in formulas}
    out = {"original": b"\0" + data, "formula": S.stream(delim, k, formulas, columns, rows, cells),
           "constant": C.control(data, formulas, "constant"), "lookup": C.control(data, formulas, "lookup")}
    assert S.decode(out["formula"]) == data
    return out


def cm3(name, where, packed):
    data, _ = C.read(where, name)
    with TemporaryDirectory() as td:
        return {"table": name, "part": C.TABLES[name]["part"], "bytes": len(data),
                **{arm: M.archive(s, 18, Path(td)) for arm, s in streams(data, C.unpack(packed)).items()}}


if __name__ == "__main__":
    what, where, third, out, workers = sys.argv[1:6]
    if what == "search":
        todo = sorted((t for t in C.TABLES.values() if t["part"] == third), key=lambda t: -min(t["bytes"], C.CAP) * t["columns"])
        C.run(search, [(t["table"], where) for t in todo], out, workers)
    else:
        C.run(cm3, [(r["table"], where, r["packed"]) for r in C.lines(third) if r.get("packed")], out, workers)
