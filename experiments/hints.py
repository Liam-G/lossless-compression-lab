"""Predictions as hints against predictions as ranks, on the tables where the search kept a formula (Section 5.3).

    python3 -m experiments.hints CSVDIR FOUND.jsonl OUT.jsonl WORKERS

The formulas are the stored ones: nothing is searched again. Every size is a real archive of CM3 told the columns (2^18 buckets), decoded and
compared with the table, except "wrong rows" (the hints of each column dealt to other rows), which cannot be decoded.

Arms: as it is; moved (the columns in the order the hints need, no hints); formula hint; lookup hint (the last value seen with the same inputs, no
arithmetic); two hints; wrong rows; ranks, moved (cells replaced by ranks, the columns in the same order as for the hints). Plain ranks are the arm
"formula" of experiments.formulas cm3.
"""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from . import common as C
from .formulas import streams
from tabhints import hints as H
from tabhints import mixer as M

ARMS = {"as it is": None, "moved": "", "formula hint": "f", "lookup hint": "l", "two hints": "fl"}


def compare(name, where, packed):
    data, _ = C.read(where, name)
    out = streams(data, C.unpack(packed))["formula"]
    head = out[3:H.read_head(out, 3)[4]]
    h = H.Hinter(head, "fl", False)
    row = {"table": name, "bytes": len(data), "formulas": len(packed), "moved_columns": sum(a != b for a, b in enumerate(h.order))}
    with TemporaryDirectory() as td:
        td = Path(td)
        for arm, kinds in ARMS.items():
            a = H.pack(data, None if kinds is None else head, kinds or "", td, arm=M.TOLD)
            assert H.decode(a, td) == data
            row[arm] = len(a)
        text = H.layout(data, h.delim, h.k, h.order)
        row["wrong rows"] = len(H.pack(data, head, "fl", td, C.wrong_rows(h, text), M.TOLD))
        a = H.pack_ranks(data, head, td, True, M.TOLD)
        assert a is None or H.decode(a, td) == data
        row["ranks, moved"] = a and len(a)
    return row


if __name__ == "__main__":
    where, found, out, workers = sys.argv[1:5]
    C.run(compare, [(r["table"], where, r["packed"]) for r in C.lines(found) if r.get("packed")], out, workers)
