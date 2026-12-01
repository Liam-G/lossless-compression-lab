"""Does the gain survive on big data? Everything is found on the first 2 MiB and then applied unchanged to longer pieces.

Arms: original; ten (differences and powers of ten); factors; formula; formula then factors (and formula then ten). Each stream is decoded
and compared. Sizes: xz -9e with and without the column layout, PPMd, and CM3 told the columns (2^20 buckets).

    python3 scale.py TABLE OUT.jsonl MIB [MIB ...]
"""
import hashlib
import json
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import evaluate as V
import shared_factors as T

S = V.S


def stage_factors(data, trees):
    delim, rows, k = S.load(data)
    body, columns = S.columns_of(rows, k)
    out = T.stream(delim, k, trees, columns, rows)
    assert out is not None and T.decode(out) == data
    return out


def stage_formulas(data, formulas):
    delim, rows, k = S.load(data)
    body, columns = S.columns_of(rows, k)
    cells = {f.target: S.replace(body, columns, f) for f in formulas}
    out = S.stream(delim, k, formulas, columns, rows, cells)
    assert S.decode(out) == data
    return out


def found(data, kinds):
    """The trees of a piece, as objects."""
    out, info = T.encode(data, kinds)
    if not info["trees"]:
        return {}
    t = out
    k, at = S.read_varint(t, 4)
    n, at = S.read_varint(t, at)
    trees = {}
    for _ in range(n):
        c, at = S.read_varint(t, at)
        _, at = S.read_format(t, at)
        trees[c], at = T.unpack(t, at)
    return trees


def main():
    import columns_eval as CE
    src, out, mibs = Path(sys.argv[1]), Path(sys.argv[2]), [int(x) for x in sys.argv[3:]]
    raw = src.read_bytes()
    piece = raw[:raw.rfind(b"\n", 0, 2 << 20) + 1]
    t0 = time.time()
    stream, info = S.encode(piece)
    formulas = info.pop("_formulas", [])
    print("formulas", [f["text"] for f in info["formulas"]], round(time.time() - t0), flush=True)
    trees = {a: found(piece, a) for a in ("ten", "all")}
    if formulas:
        s = stage_formulas(piece, formulas)
        trees.update({"after " + a: found(s, a) for a in ("ten", "all")})
    print({a: {c: t.show() for c, t in x.items()} for a, x in trees.items()}, flush=True)
    with TemporaryDirectory(dir=out.parent) as td, out.open("a") as o:
        td = Path(td)
        for mib in mibs:
            data = raw[:raw.rfind(b"\n", 0, mib << 20) + 1]
            arms = {"original": b"\0" + data}
            for a, name in (("ten", "ten"), ("all", "factors")):
                if trees[a]:
                    arms[name] = stage_factors(data, trees[a])
            if formulas:
                f = stage_formulas(data, formulas)
                arms["formula"] = f
                for a, name in (("ten", "formula, ten"), ("all", "formula, factors")):
                    if trees["after " + a]:
                        arms[name] = stage_factors(f, trees["after " + a])
            for name, s in arms.items():
                (td / "s").write_bytes(s)
                row = {"table": src.name, "mib": mib, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()[:16], "arm": name}
                row.update(V.E.sizes(s, td))
                row["cm3 columns"] = CE.archive(td / "s", dict(CE.STRONG, CM3_BITS="20", **CE.ARMS["columns"]), td)
                print(json.dumps(row), file=o, flush=True)
                print(mib, name, row["layout, xz -9e"], row["cm3 columns"], flush=True)


if __name__ == "__main__":
    main()
