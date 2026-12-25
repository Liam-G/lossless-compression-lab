"""cells.hpp and hints.Cells cut the same rows into the same fields, on random lines."""
import os
import random
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tabhints.hints import Cells  # noqa: E402

CODE = r"""
#include "cells.hpp"
#include <cstdio>
// a NUL starts a new table; prints 1 after every byte that ends a cell, else 0
int main() { Cells c; for (int b; (b = getchar()) != EOF;) { if (!b) c = Cells(); else putchar('0' + c.ends((uint8_t)b)); } }
"""

r = random.Random(4)
with TemporaryDirectory() as td:
    (Path(td) / "c.cpp").write_text(CODE)
    subprocess.run([os.environ.get("CXX", "g++"), "-std=c++20", f"-I{ROOT / 'cm3'}", f"{td}/c.cpp", "-o", f"{td}/c"], check=True)
    tables = []
    for _ in range(4000):
        letters = r.choice((b"ab1\"', ", b"ab1\"',;|\t ", b"a|\"' ", b"a '\"", b"1,\""))
        tables.append([bytes(r.choices(letters, k=r.randrange(14))) for _ in range(r.randint(1, 5))])
    text = [b"".join(row + b"\n" for row in t) for t in tables]
    got = subprocess.run([f"{td}/c"], input=b"".join(b"\0" + t for t in text), capture_output=True, check=True).stdout
at = 0
for t, whole in zip(tables, text):
    marks, at = got[at:at + len(whole)], at + len(whole)
    fields, start = [], 0
    for i, m in enumerate(marks):
        if m == ord("1"):
            fields.append(whole[start:i])
            start = i + 1
    c = Cells(True)
    assert fields == [f for row in t for f in c.row(row)], (t, fields)
print("cells: the mixer and hints.py cut the same fields OK")
