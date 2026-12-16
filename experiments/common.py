"""The population of tables, the controls, and a runner shared by the experiments."""
import hashlib
import json
import lzma
import os
import random
import subprocess
import traceback
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

for q in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[q] = "1"
from tabhints import formulas as S  # noqa: E402
from tabhints import layout as L  # noqa: E402

CAP = 2 << 20                                            # at most the first 2 MiB of a table
TABLES = {t["table"]: t for t in json.loads((Path(__file__).parent / "population.json").read_text())["tables"]}


def prepare(data, cap=CAP):
    """The first 2 MiB in whole lines, without the row numbers that the export added (a first column that is exactly 1, 2, 3, ...)."""
    if len(data) > cap:
        data = data[:data.rfind(b"\n", 0, cap) + 1]
    rows = S.split(data, b",")
    k = len(rows[0])
    body = [r for r in rows[1:] if len(r) == k]
    number = all(r[0].strip(b'"') == b"%d" % (i + 1) for i, r in enumerate(body))
    if number:
        rows = [r[1:] if len(r) == k else r for r in rows]
    return S.join(rows, b","), number


def read(where, name):
    """A table of the population as the experiments see it; (bytes, row numbers dropped)."""
    raw = (Path(where) / (name.replace("/", "__") + ".csv")).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == TABLES[name]["sha256"], name
    return prepare(raw)


def sizes(s, td):
    """Sizes of a stream with xz and PPMd, and with xz after the automatic column layout."""
    def both(data):
        f, a = td / "x", td / "x.7z"
        f.write_bytes(data)
        a.unlink(missing_ok=True)
        subprocess.run(["7z", "a", "-bd", "-bso0", "-t7z", "-m0=PPMd:mem=1g:o=10", a, f], check=True)
        return {"xz -9e": len(lzma.compress(data, preset=9 | lzma.PRESET_EXTREME)), "PPMd o10": a.stat().st_size}
    r = both(s)
    r["layout, xz -9e"] = both(L.encode(s)[0])["xz -9e"]
    return r


# ---------------------------------------------------------------- controls


def shuffled_columns(data):
    """Every column permuted on its own (complete rows only, first row kept): there is nothing left to find."""
    got = S.load(data)
    if not got:
        return data
    delim, rows, k = got
    at = [i for i, r in enumerate(rows) if len(r) == k][1:]
    rng = random.Random(7)
    cols = [[rows[i][c] for i in at] for c in range(k)]
    for c in cols:
        rng.shuffle(c)
    rows = list(rows)
    for j, i in enumerate(at):
        rows[i] = [c[j] for c in cols]
    return S.join(rows, delim)


def shuffled_rows(data):
    """Whole rows permuted: formulas inside a row survive, formulas with the row above must not."""
    got = S.load(data)
    if not got:
        return data
    delim, rows, k = got
    at = [i for i, r in enumerate(rows) if len(r) == k][1:]
    keep = [rows[i] for i in at]
    random.Random(7).shuffle(keep)
    rows = list(rows)
    for i, r in zip(at, keep):
        rows[i] = r
    return S.join(rows, delim)


def lookup_predictions(columns, f, n):
    """Last value of the target seen with the same parents; None where the formula has no prediction."""
    base = f.predictions(columns, n)
    col, last, out = columns[f.target], {}, []
    start = S.constant(columns, f.target).predictions(columns, n)[0]
    keys = zip(*[columns[p].v for p in f.parents()])
    for q, v, key in zip(base, col.v, keys):
        out.append(None if q is None else last.get(key, start))
        if v is not None:
            last[key] = v * 256
    return out


def control(data, formulas, how):
    """The columns that the formulas predict, as ranks around a constant or around a lookup. Not decodable: sizes only."""
    delim, rows, k = S.load(data)
    body, columns = S.columns_of(rows, k)
    cells, fs = {}, []
    for f in formulas:
        g = S.constant(columns, f.target) if how == "constant" else f
        p = lookup_predictions(columns, f, len(body)) if how == "lookup" else None
        cells[f.target] = S.replace(body, columns, g, p)
        fs.append(g)
    return S.stream(delim, k, fs, columns, rows, cells)


def unpack(hexes):
    return [S.unpack(bytes.fromhex(h), 0)[0] for h in hexes]


def wrong_rows(hinter, text):
    """The hints of every column dealt to other rows, as one block of lines."""
    asked, by, rng = hinter.asked(text), {}, random.Random(7)
    for i, hints in asked:
        by.setdefault(i, []).append(hints)
    for v in by.values():
        rng.shuffle(v)
    at, out = dict.fromkeys(by, 0), []
    for i, _ in asked:
        out += by[i][at[i]]
        at[i] += 1
    return b"".join(x + b"\n" for x in out)


# ---------------------------------------------------------------- runner


def _guarded(fn, name, args):
    t0 = time.time()
    try:
        row = fn(name, *args)
    except Exception:
        row = {"table": name, "error": traceback.format_exc().strip().splitlines()[-1][:200]}
    return {**row, "seconds": round(time.time() - t0)}


def run(fn, todo, out, workers):
    """fn(name, *args) for every (name, *args), one JSON line each; tables already in the file are skipped."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(x)["table"] for x in out.open()} if out.exists() else set()
    with ProcessPoolExecutor(int(workers)) as ex, out.open("a") as o:
        for f in as_completed([ex.submit(_guarded, fn, name, args) for name, *args in todo if name not in done]):
            row = f.result()
            print(json.dumps(row, ensure_ascii=False), file=o, flush=True)
            print(row["table"], row["seconds"], row.get("error", ""), flush=True)


def lines(path):
    return [json.loads(x) for x in open(path, encoding="utf-8")]
