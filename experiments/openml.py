"""A second population, chosen by others: the tables of two benchmark suites of OpenML, CC18 (classification) and CTR23 (regression).

    python3 -m experiments.openml DIR experiments/openml.json

The rule for the first population applies unchanged: at least 500 rows, 3 numeric columns and 20,000 cells, at most 200 columns, identical
files once. The text after the @data line of each ARFF file is kept byte for byte (sparse files are left out). Only names, sizes and
hashes are published; the files stay with their owners.
"""
import hashlib
import json
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

API = "https://www.openml.org/api/v1/json/"
SUITES = {"CC18": 99, "CTR23": 353}


def get(url, tries=4):
    if not url.startswith(("https://", "http://")):       # the address of a table comes from the server
        raise ValueError("not a web address")
    for t in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "table-compression-study"}), timeout=180) as r:
                return r.read()
        except Exception:
            if t == tries - 1:
                raise
            time.sleep(3 * (t + 1))


def ids(suite):
    return [int(q) for q in json.loads(get(f"{API}study/{suite}"))["study"]["data"]["data_id"]]


def body(raw):
    """What follows the @data line, without its blank and comment lines at the start; None for sparse files."""
    low = raw.lower()
    at = low.find(b"\n@data")
    if at < 0:
        return None
    data = raw[raw.find(b"\n", at + 1) + 1:]
    while data[:1] in (b"\n", b"\r", b"%"):
        data = data[data.find(b"\n") + 1:]
    return None if data[:1] == b"{" else data


def main():
    where, out = Path(sys.argv[1]), Path(sys.argv[2])
    where.mkdir(parents=True, exist_ok=True)
    todo = sorted({(d, s) for s, k in SUITES.items() for d in ids(k)})

    def one(job):
        d, suite = job
        info = json.loads(get(f"{API}data/{d}"))["data_set_description"]
        quality = {q["name"]: q.get("value") for q in json.loads(get(f"{API}data/qualities/{d}"))["data_qualities"]["quality"]}
        n, k, m = (int(float(quality.get(q) or 0)) for q in ("NumberOfInstances", "NumberOfFeatures", "NumberOfNumericFeatures"))
        name = re.sub(r"[^A-Za-z0-9._-]", "_", str(info["name"]))      # the name comes from the server and becomes a file name
        row = {"table": f"{name}-{d}", "suite": suite, "id": d, "rows": n, "columns": k, "numeric": m}
        if n < 500 or m < 3 or n * k < 20000 or k > 200:
            return {**row, "left out": "size rule"}
        f = where / f"{row['table']}.csv"
        if f.resolve().parent != where.resolve():
            return {**row, "left out": "name"}
        if not f.exists():
            data = body(get(info["url"]))
            if data is None:
                return {**row, "left out": "sparse or not ARFF"}
            f.write_bytes(data)
        data = f.read_bytes()
        return {**row, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "url": info["url"]}
    with ThreadPoolExecutor(4) as ex:
        rows = list(ex.map(one, todo))
    seen, tables, left = set(), [], []
    for r in rows:
        if "left out" in r or r["sha256"] in seen:
            left.append({"table": r["table"], "suite": r["suite"], "why": r.get("left out", "same file")})
        else:
            seen.add(r["sha256"])
            tables.append(r)
    out.write_text(json.dumps({"suites": SUITES, "left out": left, "tables": tables}, indent=0) + "\n")
    print(len(tables), "tables,", len(left), "left out,", sum(t["bytes"] for t in tables), "bytes")


if __name__ == "__main__":
    main()
