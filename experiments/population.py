"""Population of real tables, fixed by rule before any of them was opened.

Every table of the Rdatasets collection (3,648 CSV files shipped with R packages) with at least 500 rows, 3 numeric columns,
20,000 cells and at most 200 columns, from a pinned commit. Half development, half held out, by a hash of the name. Identical
files keep only the first. Only names, sizes and hashes are published here; the files stay with their owners.

    python3 -m experiments.population CSVDIR OUT.json
"""
import csv
import hashlib
import io
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

COMMIT = "1dcc2bf5f955cc1224a3e1307256e1fe86b68dae"
BASE = f"https://raw.githubusercontent.com/vincentarelbundock/Rdatasets/{COMMIT}/"


def get(path):
    with urllib.request.urlopen(BASE + urllib.parse.quote(path), timeout=120) as r:
        return r.read()


def main():
    where, out = Path(sys.argv[1]), Path(sys.argv[2])
    index = list(csv.DictReader(io.StringIO(get("datasets.csv").decode())))
    rows, seen, missing = [], {}, []
    for d in index:
        r, c = int(d["Rows"]), int(d["Cols"])
        if r < 500 or int(d["n_numeric"]) < 3 or r * c < 20000 or c > 200:
            continue
        path = d["CSV"].split("/Rdatasets/")[1]
        name = path[4:-4]
        f = where / (name.replace("/", "__") + ".csv")
        if not f.exists():
            try:
                f.write_bytes(get(path))
            except Exception as e:
                missing.append([name, str(e)])
                continue
        data = f.read_bytes()
        h = hashlib.sha256(data).hexdigest()
        if h in seen:
            continue
        seen[h] = name
        part = "held-out" if hashlib.sha256(name.encode()).digest()[0] & 1 else "development"
        rows.append({"table": name, "rows": r, "columns": c, "bytes": len(data), "sha256": h, "part": part})
    out.write_text(json.dumps({"source": BASE, "index_tables": len(index), "missing": missing, "tables": rows}, indent=0) + "\n")
    print(len(rows), sum(x["bytes"] for x in rows), {p: sum(x["part"] == p for x in rows) for p in ("development", "held-out")}, missing)


if __name__ == "__main__":
    main()
