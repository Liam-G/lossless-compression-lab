"""Hints on two long tables: the formulas are searched in the first 2 MiB and used on the first 24 MiB (Section 5.4).

    python3 -m experiments.long_tables fetch DIR                              forest cover and household electricity (UCI), checked by SHA-256
    python3 -m experiments.long_tables run TABLE OUT.jsonl [ARM ...]          2^20 buckets: about 2 GB of memory, 5 to 15 minutes per arm

Every size is a real archive, decoded and compared, except "wrong rows". The arms with "numbers" add the number model (second paper). The arms
"paq8px" and "paq8px + numbers" run the programs named by PAQ8PX and PAQ8PX_NUMBERS at level 6, about an hour each.
"""
import gzip
import hashlib
import io
import json
import os
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

from . import common as C
from tabhints import hints as H
from tabhints import mixer as M

SIZE = 24 << 20
ARMS = {"as it is": None, "moved": "", "formula hint": "f", "lookup hint": "l", "two hints": "fl", "wrong rows": "fl", "ranks": None, "ranks, moved": None,
        "numbers": None, "numbers, two hints": "fl", "paq8px": None, "paq8px + numbers": None}
PAQ = {"paq8px": "PAQ8PX", "paq8px + numbers": "PAQ8PX_NUMBERS"}
UCI = "https://archive.ics.uci.edu/static/public/"
SOURCES = {"covertype-prefix": (UCI + "31/covertype.zip", "covtype.data.gz", "bf1f664919a72ae6f44ea81268e7085b9b6d09ce3f6c8743207df8723f06ee98"),
           "household_power_consumption.txt": (UCI + "235/individual+household+electric+power+consumption.zip", "household_power_consumption.txt", None)}


def fetch(where):
    where.mkdir(parents=True, exist_ok=True)
    for name, (url, member, digest) in SOURCES.items():
        if (where / name).exists():
            continue
        with urllib.request.urlopen(url, timeout=600) as r:
            data = zipfile.ZipFile(io.BytesIO(r.read())).read(member)
        if member.endswith(".gz"):
            data = gzip.decompress(data)
            (where / "covtype.data").write_bytes(data)   # the whole table, for experiments.hillshade
            data = data[:SIZE]
        if digest and hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"{name}: the source has changed")
        (where / name).write_bytes(data)
        print(name, len(data), flush=True)


def run(src, out, arms):
    raw = src.read_bytes()
    data = raw[:raw.rfind(b"\n", 0, SIZE) + 1] if len(raw) > SIZE else raw
    head = H.formulas_of(data)
    assert head, "no formula in the first 2 MiB"
    for arm in arms:
        t0, kinds, settings = time.time(), ARMS[arm], M.NUMBERS if arm.startswith("numbers") else M.TOLD
        with TemporaryDirectory(dir=out.parent) as td:
            td = Path(td)
            if arm in PAQ:
                binary = Path(os.environ[PAQ[arm]]).resolve()
                (td / "stream").write_bytes(data)
                subprocess.run([binary, "-6", td / "stream", td / "archive"], cwd=td, check=True, capture_output=True)
                a, packed = (td / "archive").read_bytes(), round(time.time() - t0)
                subprocess.run([binary, "-d", td / "archive", td / "back"], cwd=td, check=True, capture_output=True)
                assert (td / "back").read_bytes() == data
            elif arm.startswith("ranks"):
                a = H.pack_ranks(data, head, td, arm.endswith("moved"), settings)
            else:
                h = H.Hinter(head, kinds or "", False)
                lines = C.wrong_rows(h, H.layout(data, h.delim, h.k, h.order)) if arm == "wrong rows" else None
                a = H.pack(data, None if kinds is None else head, kinds or "", td, lines, settings)
            if arm not in PAQ:
                packed = round(time.time() - t0)
            if arm != "wrong rows" and arm not in PAQ:
                assert H.decode(a, td) == data
        row = {"table": src.name, "mib": 24, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()[:16], "arm": arm, "archive": len(a),
               "decoded": arm != "wrong rows", "seconds": [packed, round(time.time() - t0) - packed]}
        with out.open("a") as o:
            print(json.dumps(row), file=o)
        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch(Path(sys.argv[2]))
    else:
        run(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4:] or list(ARMS))
