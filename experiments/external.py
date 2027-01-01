"""Tables from outside every collection used so far, each from a different publisher (use 19 of PROTOCOL.md).

    python3 -I experiments/external.py fetch DIR                       downloads the candidates below into DIR, writes DIR/manifest.json
    python3 -I experiments/external.py run DIR OUT.jsonl WORKERS STAGE [STAGE ...]

Stages: first (the first 256 KiB of every table), places (the middle and the last 256 KiB, and the lines of the first with their order shuffled),
long (the first 2 MiB, tables of 2 MiB and more), large (the first 16 MiB, CM3 only, tables of 16 MiB and more). Every size is a real archive,
decoded and compared with the input. The list, the rules and what is expected were written before any of these files was opened.

A file is used as it was published: no line is dropped, no header removed, no number reformatted. Only a compressed container is taken
off, and a file longer than 100 MiB is cut to its first 100 MiB in whole lines (of the three largest only that much is downloaded).
"""
import gzip
import hashlib
import json
import os
import random
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments import numbers as N  # noqa: E402

KIB, MIB = 1 << 10, 1 << 20
MOST = 100 * MIB
# name: (field, address, what to take from it). "stream": a zip that is too large to fetch whole; its first member is read while it arrives.
CANDIDATES = {
    "ecb-rates": ("finance", "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip", "zip"),
    "binance-trades": ("finance", "https://data.binance.vision/data/spot/daily/trades/BTCUSDT/BTCUSDT-trades-2024-01-15.zip", "zip"),
    "treasury-yields": ("finance", "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/all/all"
                                   "?type=daily_treasury_yield_curve&field_tdr_date_value=all&page&_format=csv", "plain"),
    "hyg-stars": ("science", "https://raw.githubusercontent.com/astronexus/HYG-Database/main/hyg/CURRENT/hygdata_v41.csv", "plain"),
    "usgs-earthquakes": ("science", "https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&starttime=2024-01-01&endtime=2024-02-01&minmagnitude=1", "plain"),
    "cern-dimuon": ("science", "https://opendata.cern.ch/record/545/files/Dimuon_DoubleMu.csv", "plain"),
    "noaa-co2": ("science", "https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_daily_mlo.csv", "plain"),
    "intel-lab": ("sensors", "http://db.csail.mit.edu/labdata/data.txt.gz", "gzip"),
    "air-quality": ("sensors", "https://archive.ics.uci.edu/static/public/360/air+quality.zip", "zip:AirQualityUCI.csv"),
    "appliances": ("sensors", "https://archive.ics.uci.edu/static/public/374/appliances+energy+prediction.zip", "zip"),
    "census-counties": ("administration", "https://www2.census.gov/programs-surveys/popest/datasets/2020-2023/counties/totals/co-est2023-alldata.csv", "plain"),
    "eurostat-population": ("administration", "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/demo_pjan?format=TSV&compressed=true", "gzip"),
    "owid-covid": ("administration", "https://catalog.ourworldindata.org/garden/covid/latest/compact/compact.csv", "plain"),
    "higgs": ("exports", "https://archive.ics.uci.edu/static/public/280/higgs.zip", "stream:gzip"),
    "year-prediction": ("exports", "https://archive.ics.uci.edu/static/public/203/yearpredictionmsd.zip", "stream"),
    "miniboone": ("exports", "https://archive.ics.uci.edu/static/public/199/miniboone+particle+identification.zip", "zip"),
}


def whole_lines(data, cap):
    return data if len(data) <= cap else data[:data.rfind(b"\n", 0, cap) + 1]


def fetch(where):
    where = Path(where)
    (where / "raw").mkdir(parents=True, exist_ok=True)
    (where / "tables").mkdir(exist_ok=True)
    manifest = {}
    for name, (field, url, how) in CANDIDATES.items():
        raw, out = where / "raw" / name, where / "tables" / f"{name}.txt"
        row = {"field": field, "address": url}
        try:
            if how.startswith("stream"):                   # the first member of the zip, read as it arrives, and only the first 100 MiB of it
                inner = "gunzip -c 2>/dev/null |" if how.endswith("gzip") else ""
                cmd = f"curl -sL -A curl --max-time 1800 '{url}' | funzip 2>/dev/null | {inner} head -c {MOST + MIB} > '{out}.part'"
                for attempt in range(2):
                    subprocess.run(["sh", "-c", cmd])
                    if Path(f"{out}.part").stat().st_size > MIB:
                        break
                data = Path(f"{out}.part").read_bytes()
                Path(f"{out}.part").unlink()
                row["taken"] = "the first member of the zip, its first 100 MiB"
            else:
                for attempt in range(2):
                    if subprocess.run(["curl", "-sfL", "-A", "curl", "--max-time", "900", "-o", raw, url]).returncode == 0:
                        break
                else:
                    raise ValueError("the download failed twice")
                row.update({"downloaded bytes": raw.stat().st_size, "downloaded sha256": hashlib.sha256(raw.read_bytes()).hexdigest()})
                if how.startswith("zip"):
                    with zipfile.ZipFile(raw) as z:
                        members = [i for i in z.infolist() if not i.is_dir()]
                        want = how.partition(":")[2]
                        pick = [i for i in members if Path(i.filename).name == want] if want else [max(members, key=lambda i: i.file_size)]
                        row["taken"] = f"{pick[0].filename}, of {len(members)} files in the zip" + ("" if want else " the largest")
                        with z.open(pick[0]) as f:
                            data = f.read(MOST + MIB)
                elif how == "gzip":
                    with gzip.open(raw) as f:
                        data = f.read(MOST + MIB)
                    row["taken"] = "the gzip stream"
                else:
                    data = raw.read_bytes()
                    row["taken"] = "the file"
            data = whole_lines(data, MOST)
            lines = data.count(b"\n")
            tenth = data.split(b"\n", 11)[10] if lines > 11 else b""
            cells = sum(any(48 <= c <= 57 for c in cell) for cell in tenth.replace(b";", b",").replace(b"\t", b",").replace(b"|", b",").replace(b" ", b",").split(b","))
            row.update({"bytes": len(data), "lines": lines, "sha256": hashlib.sha256(data).hexdigest(), "cells with a digit in line 11": cells})
            # the rules of exclusion, fixed in PROTOCOL.md: text in lines, at least 256 KiB and 500 lines, at least three cells with a digit in its eleventh line
            row["eligible"] = len(data) >= 256 * KIB and lines >= 500 and cells >= 3 and b"\0" not in data[:MIB]
            if row["eligible"]:
                out.write_bytes(data)
        except Exception as e:
            row.update({"eligible": False, "error": f"{type(e).__name__}: {e}"[:200]})
        manifest[name] = row
        print(name, json.dumps(row), flush=True)
    (where / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")


def middle(data, cap):
    at = data.find(b"\n", max(0, len(data) // 2 - cap // 2)) + 1
    return whole_lines(data[at:], cap)


def last(data, cap):
    at = data.find(b"\n", len(data) - cap) + 1
    return data[at:]


def shuffled(data):
    """The same lines, the first one in its place, the others in another order."""
    lines = data.split(b"\n")
    body = lines[1:-1]                                     # what follows the last line end (nothing, as a rule) stays where it is
    random.Random(2027).shuffle(body)
    return b"\n".join([lines[0], *body, lines[-1]])


def tables(where, stage):
    out = {}
    manifest = json.loads((Path(where) / "manifest.json").read_text())
    for name, row in manifest.items():
        if not row["eligible"]:
            continue
        data = (Path(where) / "tables" / f"{name}.txt").read_bytes()
        assert hashlib.sha256(data).hexdigest() == row["sha256"], name
        first = whole_lines(data, 256 * KIB)
        if stage == "first":
            out[f"{name} @ first"] = first
        elif stage == "places":
            out[f"{name} @ shuffled"] = shuffled(first)
            if len(data) >= MIB:                           # below that the three places would overlap
                out[f"{name} @ middle"] = middle(data, 256 * KIB)
                out[f"{name} @ last"] = last(data, 256 * KIB)
        elif stage == "long" and len(data) >= 2 * MIB:
            out[f"{name} @ 2 MiB"] = whole_lines(data, 2 * MIB)
        elif stage == "large" and len(data) >= 16 * MIB:
            out[f"{name} @ 16 MiB"] = whole_lines(data, 16 * MIB)
    return out


ARMS = {"first": ["xz -9e", "cm3", "numbers", "paq8px", "paq8px + numbers"], "places": ["xz -9e", "cm3", "numbers", "paq8px", "paq8px + numbers"],
        "long": ["xz -9e", "cm3", "numbers", "paq8px", "paq8px + numbers"], "large": ["xz -9e", "cm3", "numbers"]}


def main():
    a = sys.argv
    if a[1:2] == ["fetch"] and len(a) == 3:
        fetch(a[2])
    elif a[1:2] == ["run"] and len(a) >= 6 and all(s in ARMS for s in a[5:]):
        for stage in a[5:]:
            N.run(tables(a[2], stage), ARMS[stage], a[3], a[4])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    main()
