"""Virtual, a table format that stores some columns as functions of others, on the second population (second paper, limitations).

    python3 -m experiments.virtual tables DIR OUT.jsonl [BYTES]      every *.csv in DIR, cut at a line end (default 256 KiB)

For each table Virtual (package virtual-parquet 0.2.2) writes two Parquet files through the same steps, one plain and one with the
functions it found, both with snappy; we write both again with zstd at level 19, which is our step and not Virtual's. The table read
back from the file with functions is compared with the plain one, value by value. These files hold typed columns, not the text of the
CSV: "1.50" comes back as 1.5. So the sizes are not archives of the same thing as elsewhere in this repository, and the two files of
Virtual are set beside each other only. Virtual takes the first line for the names of the columns; where the reader it uses (DuckDB)
finds no such line, we put one in front (c1, c2, ...).
"""
import contextlib
import io
import json
import os
import sys
import warnings
from pathlib import Path
from tempfile import TemporaryDirectory

from .numbers import cut

CUT = 1 << 18


def job(name, data):
    import pandas as pd
    import pyarrow.parquet as pq
    import virtual

    def again(path):                                      # the same columns under a stronger general codec
        out = path + ".zst"
        pq.write_table(pq.read_table(path), out, compression="zstd", compression_level=19)
        return os.path.getsize(out)

    row, here = {"table": name, "bytes": len(data)}, os.getcwd()
    with TemporaryDirectory() as td:
        os.chdir(td)
        try:
            Path("in.csv").write_bytes(data)
            source = Path("in.csv")
            import duckdb
            sniffed = duckdb.execute("select HasHeader, len(Columns) from sniff_csv('in.csv')").fetchall()[0]
            if not sniffed[0]:
                source.write_bytes(",".join(f"c{i + 1}" for i in range(sniffed[1])).encode() + b"\n" + data)
                row["named"] = True
            with contextlib.redirect_stdout(io.StringIO()):                              # the steps of virtual.to_format, keeping the plain file too
                schema = virtual.schema_inference.schema_utils.generate_schema(source, None)
                found = virtual.train(source, schema=schema)
                kinds = list(map(virtual.utils.ModelType, virtual.utils.select_models(["sparse-lr", "custom"], found)))
                functions = virtual.v_optimizer.optimize(virtual.v_optimizer.compute_target_sizes(source, found, schema, kinds), kinds)
                plain, changed = virtual.v_compressor.compress(source, schema, functions, optimize_layout=True, enforce_base=True)
                row.update({"virtual columns": os.path.getsize(changed), "virtual columns zstd": again(changed)})    # before the functions and the schema are added
                virtual.utils.add_metadata_pq(changed, functions, "functions")
                virtual.utils.add_metadata_pq(changed, schema, "schema")
                os.rename(plain, "plain.parquet")
                os.rename(changed, "virtual.parquet")
                back = virtual.from_format("virtual.parquet")
            df = pd.read_parquet("plain.parquet")
            row.update({"rows": len(df), "columns": df.shape[1], "plain": os.path.getsize("plain.parquet"), "plain zstd": again("plain.parquet")})
            back.columns = df.columns
            same, worst = back.shape == df.shape, 0.0
            for c in df.columns if same else []:          # the same cells empty, the same numbers, the same dates or text
                a, b = df[c], back[c].reset_index(drop=True)
                gone = a.isna().to_numpy()
                if (gone != b.isna().to_numpy()).any():
                    same = False
                    row.setdefault("difference", f"empty cells of {c}")
                    continue
                a, b = a[~gone], b[~gone]
                if pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b):
                    x, y = a.to_numpy(float), b.to_numpy(float)
                    if (x != y).any():
                        same, worst = False, max(worst, float(abs(x - y).max()))
                        row.setdefault("difference", f"numbers of {c}")
                else:
                    equal = (a.astype(str).to_numpy() == b.astype(str).to_numpy()).all()
                    if not equal:                         # a date may come back as a date and a time
                        try:
                            with warnings.catch_warnings():
                                warnings.simplefilter("ignore")
                                equal = (pd.to_datetime(a).to_numpy() == pd.to_datetime(b).to_numpy()).all()
                        except Exception:
                            pass
                    if not equal:
                        same = False
                        row.setdefault("difference", f"text of {c}")
            if worst:
                row["largest difference"] = worst
            row.update({"virtual": os.path.getsize("virtual.parquet"), "virtual zstd": again("virtual.parquet"), "functions": len(functions["greedy"]["chosen"]), "same values": same})
        except Exception as e:                            # reported, not hidden
            row["error"] = f"{type(e).__name__}: {e}"[:200]
        finally:
            os.chdir(here)
    return row


def run(tables, out):
    out = Path(out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {r["table"] for r in map(json.loads, out.open())} if out.exists() else set()
    with out.open("a") as o:
        for name, data in sorted(tables.items()):
            if name not in done:
                print(json.dumps(job(name, data), ensure_ascii=False), file=o, flush=True)


if __name__ == "__main__":
    a = sys.argv
    if a[1:2] == ["tables"] and len(a) in (4, 5):
        cap = int(a[4]) if len(a) == 5 else CUT
        run({f.stem: cut(f.read_bytes(), cap) for f in sorted(Path(a[2]).glob("*.csv"))}, a[3])
    else:
        sys.exit(__doc__)
