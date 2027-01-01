"""The held-out tables in which the search kept no formula, coded once by CM3 told the columns (use 18 of PROTOCOL.md).

    python3 -m experiments.whole_population CSVDIR FOUND.jsonl OUT.jsonl WORKERS

Nothing is compared here. With no formula the archive of a table is the archive of the table as it is, so its saving is 0 by construction; these
sizes are the missing part of the denominator when the saving of the formulas is stated over every table of the population and not only over
those with a formula. "original" is the stream of experiments.formulas cm3 (a zero byte and the table), "as it is" the container of
experiments.hints without hints; both are decoded and compared with the table.
"""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from . import common as C
from tabhints import hints as H
from tabhints import mixer as M


def plain(name, where):
    data, _ = C.read(where, name)
    with TemporaryDirectory() as td:
        td = Path(td)
        a = H.pack(data, None, "", td, arm=M.TOLD)
        assert H.decode(a, td) == data
        return {"table": name, "part": C.TABLES[name]["part"], "bytes": len(data), "original": M.archive(b"\0" + data, 18, td), "as it is": len(a)}


if __name__ == "__main__":
    where, found, out, workers = sys.argv[1:5]
    C.run(plain, [(r["table"], where) for r in C.lines(found) if not r.get("packed") and "error" not in r], out, workers)
