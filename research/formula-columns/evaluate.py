"""Whole-table effect of the formula columns. Every stream is decoded and compared; every size is a real archive.

  standard RAWFILE WORK OUT.jsonl       24 MiB table: xz, PPMd, automatic layout + both; original, formula, lookup, shuffled
  heldout  COVTYPE_GZ WORK OUT.jsonl    2 MiB pieces, CM3 with column contexts (2^18 buckets), also parts of the table that
                                        were never used for anything here (beyond the first 24 MiB)
  large    RAWFILE WORK OUT.jsonl       24 MiB table, CM3 with column contexts, 2^20 buckets
"""
import gzip
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
for d in ("lattice-prediction", "context-mixer"):
    sys.path.insert(0, str(HERE.parent / d))
import auto_table  # noqa: E402
import columns_eval as CE  # noqa: E402
import formula_columns as F  # noqa: E402

MODES = ("formula", "lookup", "shuffled")


def streams(data):
    out = {"original": (data, None)}
    for m in MODES:
        t, info = F.encode(data, m)
        if m != "shuffled":
            assert F.decode(t) == data, m
        out[m] = (t, info)
    return out


def emit(out, row):
    with out.open("a") as f:
        print(json.dumps(row), file=f, flush=True)
    print(json.dumps(row), flush=True)


def main():
    what, src, work, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
    with TemporaryDirectory(dir=work) as td:
        td = Path(td)
        if what == "standard":
            data = src.read_bytes()
            for name, (s, info) in streams(data).items():
                row = {"kind": what, "file": src.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()[:16], "stream": name,
                       "info": info, "plain": auto_table.sizes(s, td)}
                t, _ = auto_table.encode(s)
                assert auto_table.decode(t) == s
                row["automatic layout"] = auto_table.sizes(t, td)
                emit(out, row)
        elif what == "heldout":
            whole = gzip.open(src).read()
            for mib in (0, 16, 32, 48, 64):
                data = whole[mib << 20:(mib + 2) << 20]
                for name, (s, info) in streams(data).items():
                    f = td / "s"
                    f.write_bytes(s)
                    emit(out, {"kind": what, "file": f"covtype.data, {mib} MiB in", "bytes": len(data),
                               "sha256": hashlib.sha256(data).hexdigest()[:16], "stream": name, "info": info,
                               "plain": auto_table.sizes(s, td),
                               "cm3": CE.archive(f, dict(CE.STRONG, CM3_BITS="18", **CE.ARMS["base"]), td),
                               "cm3 columns": CE.archive(f, dict(CE.STRONG, CM3_BITS="18", **CE.ARMS["columns"]), td)})
        else:
            data = src.read_bytes()
            for name, (s, info) in streams(data).items():
                if name == "shuffled":
                    continue
                f = td / "s"
                f.write_bytes(s)
                emit(out, {"kind": what, "file": src.name, "bytes": len(data), "stream": name, "info": info,
                           "cm3 columns": CE.archive(f, dict(CE.STRONG, CM3_BITS="20", **CE.ARMS["columns"]), td)})


if __name__ == "__main__":
    main()
