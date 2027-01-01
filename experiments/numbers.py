"""Numbers predicted as numbers: CM3 and paq8px with and without the number model (second paper).

    python3 -m experiments.numbers tables DIR OUT.jsonl WORKERS [ARM ...]
    python3 -m experiments.numbers long DIR OUT.jsonl WORKERS MIB [ARM ...]
    python3 -m experiments.numbers columns OUT.jsonl WORKERS

"tables" takes the first 256 KiB, in whole lines, of every .csv file of DIR. "long" (added after the run of December 24, see PROTOCOL.md) takes the
first MIB MiB of the files that are longer than that. "columns" makes single columns whose entropy is known. Every size is a real archive, decoded and
compared with the input (xz: a real stream of the lzma module). Results are appended; a table and arm already in OUT is skipped.

Arms: xz -9e; cm3 (told the columns, the settings of the paper); cells (the same, and a delimiter in quotes does not end a cell); values (numbers as
numbers, without the origins); numbers (with the origins); formulas (the arm cm3 and two hints per formula, or the arm cm3 where the search keeps none);
numbers + formulas; paq8px (v217, -6); paq8px + numbers (../paq8px/number-line.patch). The binaries of paq8px are named by PAQ8PX and PAQ8PX_NUMBERS.
One more arm runs only if it is named: paq8px + values, the patch with "new NumberModel(true, false)" in NumberLineModel.hpp, that is without the
origins (binary: PAQ8PX_VALUES).
"""
import json
import lzma
import math
import os
import random
import struct
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from tempfile import TemporaryDirectory

from tabhints import hints as H
from tabhints import mixer as M

CAP = 256 << 10
CM3 = {"cm3": M.TOLD, "cells": {**M.TOLD, "CM3_QUOTES": "1"}, "values": {**M.TOLD, "CM3_NUMBERS": "3"}, "numbers": M.NUMBERS}
PAQ = {"paq8px": "PAQ8PX", "paq8px + numbers": "PAQ8PX_NUMBERS", "paq8px + values": "PAQ8PX_VALUES"}
ARMS = ["xz -9e", *CM3, "formulas", "numbers + formulas", "paq8px", "paq8px + numbers"]


def paq8px(binary, data, work):
    a, b, c = work / "stream", work / "archive", work / "back"
    a.write_bytes(data)
    subprocess.run([binary, "-6", a, b], cwd=work, check=True, capture_output=True)
    subprocess.run([binary, "-d", b, c], cwd=work, check=True, capture_output=True)
    if c.read_bytes() != data:
        raise ValueError("round trip failed")
    return b.stat().st_size


def size(arm, data):
    with TemporaryDirectory() as td:
        work, bits = Path(td), M.size_class(len(data))
        if arm == "xz -9e":
            return len(lzma.compress(data, preset=9 | lzma.PRESET_EXTREME))
        if arm in PAQ:
            return paq8px(Path(os.environ[PAQ[arm]]).resolve(), data, work)
        if arm in CM3:
            return M.archive(data, bits, work, CM3[arm])
        settings = M.NUMBERS if arm.startswith("numbers") else M.TOLD
        head = H.formulas_of(data)
        if head is None:
            return M.archive(data, bits, work, settings)
        a = H.pack(data, head, "fl", work, arm=settings)
        if H.decode(a, work) != data:
            raise ValueError("round trip failed")
        return len(a)


def job(name, data, arm):
    t0 = time.time()
    try:
        row = {"size": size(arm, data)}
    except Exception as e:                                # reported, not hidden: the summary counts the failures
        row = {"error": f"{type(e).__name__}: {e}"[:200]}
    return {"table": name, "arm": arm, "bytes": len(data), **row, "seconds": round(time.time() - t0, 1)}


def run(tables, arms, out, workers):
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {(r["table"], r["arm"]) for r in map(json.loads, out.open())} if out.exists() else set()
    todo = sorted(((n, d, a) for n, d in tables.items() for a in arms if (n, a) not in done), key=lambda j: (j[2] in PAQ, len(j[1])), reverse=True)
    with ProcessPoolExecutor(int(workers)) as ex, out.open("a") as o:
        for f in as_completed([ex.submit(job, *j) for j in todo]):
            print(json.dumps(f.result(), ensure_ascii=False), file=o, flush=True)


# ---------------------------------------------------------------- columns with a known entropy


def entropy(p):
    s = sum(p)
    return -sum(q / s * math.log2(q / s) for q in p if q)


def single(v):
    return struct.unpack("<f", struct.pack("<f", v))[0]


def columns(rows=8000):
    """name: (text, bits per row that the source needs)"""
    r = random.Random(2026)
    bell = [math.exp(-(i / 1000) ** 2 / 2) for i in range(-8000, 8001)]
    out = {}

    def add(name, cells, bits):
        out[name] = ("".join(f"{c}\n" for c in cells).encode(), round(bits, 3))
    add("uniform, six digits", (f"{r.random():.6f}" for _ in range(rows)), math.log2(1e6))
    add("normal, two decimals", (f"{round(r.gauss(0, 10), 2) + 0.0:.2f}" for _ in range(rows)), entropy(bell))
    walk, at = [], 100000
    for _ in range(rows):
        at += round(r.gauss(0, 100))
        walk.append(f"{at / 100:.2f}")
    add("random walk, two decimals", walk, entropy([math.exp(-(i / 100) ** 2 / 2) for i in range(-900, 901)]))
    pairs = [(x := r.randrange(10000), round(7.3 * x + r.gauss(0, 50)) / 10) for _ in range(rows)]
    add("y = 0.73 x + noise", (f"{x},{y:.1f}" for x, y in pairs), math.log2(1e4) + entropy([math.exp(-(i / 50) ** 2 / 2) for i in range(-450, 451)]))
    add("32-bit float", ("%.15g" % single(r.random()) for _ in range(rows)), 25)
    add("logarithm of a price", ("%.15g" % math.log(r.randrange(100, 10000) / 100) for _ in range(rows)), math.log2(9900))
    add("the same as a 32-bit float", ("%.15g" % single(math.log(r.randrange(100, 10000) / 100)) for _ in range(rows)), math.log2(9900))
    add("square root", ("%.15g" % math.sqrt(r.randrange(1, 5000)) for _ in range(rows)), math.log2(4999))
    add("count / 365", (repr(r.randrange(1, 3650) / 365) for _ in range(rows)), math.log2(3649))
    counts = [(n := r.randrange(20, 1000), r.randrange(1, n)) for _ in range(rows)]
    add("n, count / n", (f"{n},{k / n!r}" for n, k in counts), math.log2(980) + sum(math.log2(n - 1) for n in range(20, 1000)) / 980)
    return out


def cut(data, cap):
    return data if len(data) <= cap else data[:data.rfind(b"\n", 0, cap) + 1]


def main():
    a = sys.argv
    if a[1:2] == ["tables"] and len(a) >= 5:
        run({f.stem: cut(f.read_bytes(), CAP) for f in sorted(Path(a[2]).glob("*.csv"))}, a[5:] or ARMS, a[3], a[4])
    elif a[1:2] == ["long"] and len(a) >= 6:
        cap = int(a[5]) << 20
        run({f.stem: cut(f.read_bytes(), cap) for f in sorted(Path(a[2]).glob("*.csv")) if f.stat().st_size > cap}, a[6:] or ARMS, a[3], a[4])
    elif a[1:2] == ["columns"] and len(a) == 4:
        made = columns()
        run({f"{n} [{b}]": d for n, (d, b) in made.items()}, ["xz -9e", "cm3", "numbers", "paq8px", "paq8px + numbers"], a[2], a[3])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
