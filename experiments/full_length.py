"""Hints against ranks on every table of the population that is longer than the 2 MiB used so far (Section 5.4).

    python3 -m experiments.full_length CSVDIR FOUND.jsonl OUT.jsonl short|long WORKERS

Fixed before the first run (see PROTOCOL.md): all tables of FOUND with a formula and a file longer than 2 MiB, the first 24 MiB in whole lines, the
formulas stored in FOUND (searched in the first 2 MiB), no choice of tables or settings afterwards. "short" runs the tables up to 4 MiB (2^18 buckets), "long"
the others (2^20 buckets, 2 GB of memory per worker).

Arms: as it is; moved (the columns in the order the hints need, no hints); ranks; two hints. Real archives, decoded and compared.
"""
import hashlib
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from . import common as C
from tabhints import hints as H
from tabhints import mixer as M

SIZE = 24 << 20


def whole(where, name):
    raw = (Path(where) / (name.replace("/", "__") + ".csv")).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == C.TABLES[name]["sha256"], name
    return C.prepare(raw, SIZE)[0]


def compare(name, where, packed):
    data, (short, _) = whole(where, name), C.read(where, name)
    from .formulas import streams
    out = streams(short, C.unpack(packed))["formula"]
    head = out[3:H.read_head(out, 3)[4]]                 # the header with the number formats of the first 2 MiB
    row = {"table": name, "part": C.TABLES[name]["part"], "bytes": len(data), "bits": M.size_class(len(data)), "formulas": len(packed)}
    with TemporaryDirectory() as td:
        td = Path(td)
        for arm, make in (("as it is", lambda: H.pack(data, None, "", td, arm=M.TOLD)), ("moved", lambda: H.pack(data, head, "", td, arm=M.TOLD)),
                          ("ranks", lambda: H.pack_ranks(data, head, td, arm=M.TOLD)), ("two hints", lambda: H.pack(data, head, "fl", td, arm=M.TOLD))):
            a = make()
            assert a is None or H.decode(a, td) == data, arm
            row[arm] = a and len(a)                      # None: these formulas cannot be stored as ranks for the whole table
    return row


if __name__ == "__main__":
    where, found, out, which, workers = sys.argv[1:6]
    todo = [(r["table"], where, r["packed"]) for r in C.lines(found) if r.get("packed") and C.TABLES[r["table"]]["bytes"] > C.CAP]
    todo = [t for t in todo if (M.size_class(len(whole(where, t[0]))) == 18) == (which == "short")]
    C.run(compare, sorted(todo, key=lambda t: C.TABLES[t[0]]["bytes"]), out, workers)
