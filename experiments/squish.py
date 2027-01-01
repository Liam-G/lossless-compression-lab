"""Squish, a compressor for tables built on a Bayesian network, on forest cover without loss (second paper, limitations).

    python3 -m experiments.squish TABLE CONFIG OUT.jsonl [BYTES]      TABLE cut at a line end (default 24 MiB)

SQUISH names the program `sample` that comes with Squish (db_compress, examples/sample.cpp), and CONFIG the description of the columns
that comes with it for this table (examples/covtype.config). Three arms, all with every tolerance set to 0:

    shipped          the columns as CONFIG gives them (INTEGER, ENUM) and its line SORT BY ATTRIBUTE
    shipped, unsorted   the same without that line
    whole numbers    every column INTEGER, no SORT line

Squish does not keep the order of the rows, and with ENUM we saw it return a wrong value in a few rows of a development table. So the
output is compared with the input as a bag of rows: "rows missing" counts the rows of the input that the output does not hold, and
"order bits" is what it would cost to name the order of the file among all orders of these rows, log2(n! / product of m!), m being how
often each distinct row occurs. That is the most the order can cost; a file whose order has some rule in it could tell it in less.
"""
import json
import math
import os
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from .numbers import cut

CUT = 24 << 20


def arms(config):
    lines = [l.split(" ") for l in config.splitlines() if l.strip()]
    kinds = [l for l in lines if l[0] != "SORT"]
    sort = [" ".join(l) for l in lines if l[0] == "SORT"]
    zero = [" ".join(l[:-1] + ["0"]) for l in kinds]
    if any(l[0] not in ("INTEGER", "ENUM") for l in kinds):
        raise ValueError("a column that is neither INTEGER nor ENUM")
    return {"shipped": sort + zero, "shipped, unsorted": zero, "whole numbers": ["INTEGER 0"] * len(kinds)}


def order_bits(rows):
    bits = math.lgamma(len(rows) + 1) - sum(math.lgamma(m + 1) for m in Counter(rows).values())
    return round(bits / math.log(2))


def job(name, data, arm, config):
    t0 = time.time()
    rows = data.split(b"\n")[:-1]
    row = {"table": name, "arm": arm, "bytes": len(data), "rows": len(rows), "order bits": order_bits(rows)}
    try:
        with TemporaryDirectory() as td:
            binary = Path(os.environ["SQUISH"]).resolve()
            Path(td, "in").write_bytes(data)
            Path(td, "config").write_text("\n".join(config) + "\n")
            subprocess.run([binary, "-c", "in", "archive", "config"], cwd=td, check=True, capture_output=True)
            packed = time.time() - t0
            subprocess.run([binary, "-d", "archive", "back", "config"], cwd=td, check=True, capture_output=True)
            back = Path(td, "back").read_bytes()
            missing = Counter(rows) - Counter(back.split(b"\n")[:-1])
            row.update({"size": Path(td, "archive").stat().st_size, "rows back": back.count(b"\n"),
                        "rows missing": sum(missing.values()), "same order": back == data, "packing seconds": round(packed, 1)})
    except Exception as e:                                # reported, not hidden
        row["error"] = f"{type(e).__name__}: {e}"[:200]
    return {**row, "seconds": round(time.time() - t0, 1)}


def run(name, data, config, out):
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {r["arm"] for r in map(json.loads, out.open())} if out.exists() else set()
    with out.open("a") as o:
        for arm, lines in arms(config).items():
            if arm not in done:
                print(json.dumps(job(name, data, arm, lines), ensure_ascii=False), file=o, flush=True)


if __name__ == "__main__":
    a = sys.argv
    if len(a) in (4, 5):
        data = cut(Path(a[1]).read_bytes(), int(a[4]) if len(a) == 5 else CUT)
        run(Path(a[1]).name, data, Path(a[2]).read_text(), a[3])
    else:
        sys.exit(__doc__)
