"""Are the files of a download the ones that were measured?

    python3 -I experiments/verify_external.py DIR [results/external/manifest.json]

DIR is what `experiments/external.py fetch DIR` wrote; the second argument is the record of the run. The check passes only when all
of this holds, and says which part does not:

- every table the record calls eligible is in DIR/tables with the recorded SHA-256, and no other table is there;
- for every candidate whose file the record has hashed as it was downloaded, DIR/manifest.json is there, can be read, has that
  candidate and gives the same SHA-256; and the file in DIR/raw, if it was kept, has it too.

Nothing that is missing counts as agreement: a download without its manifest, an empty manifest, a candidate without a hash and a
record that names no table all fail. Exit 0 when all agree, 1 otherwise. Several publishers update their files (rates, yields,
earthquakes, daily counts), so a later download can differ without anyone's fault: a run on other bytes is then a new measurement,
not a reproduction.

Not part of the files fixed for use 19 of the protocol; it reads and compares, and runs nothing from DIR.
"""
import hashlib
import json
import sys
from pathlib import Path

HEX = set("0123456789abcdef")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def is_hash(v):
    return isinstance(v, str) and len(v) == 64 and set(v) <= HEX


def read(path, what):
    """(the rows by name, None) or (None, why it cannot be used)"""
    path = Path(path)
    if not path.is_file():
        return None, f"{what} is missing: {path}"
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as e:
        return None, f"{what} cannot be read: {type(e).__name__}"
    if not isinstance(rows, dict) or not rows or not all(isinstance(r, dict) for r in rows.values()):
        return None, f"{what} is empty or is not a list of candidates by name"
    return rows, None


def differences(where, record):
    """(what differs, as lines; the number of tables the record calls eligible)"""
    where = Path(where)
    record, why = read(record, "the record")
    if why:
        return [why], 0
    eligible = [name for name, row in record.items() if row.get("eligible")]
    out = []
    if not eligible:
        out.append("the record names no eligible table")
    for name in eligible:
        if not is_hash(record[name].get("sha256")):
            out.append(f"{name}: the record has no SHA-256 for this table")
    hashed = [name for name, row in record.items() if "downloaded sha256" in row]
    new, why = read(where / "manifest.json", "the manifest of the download")
    if why and hashed:                                     # the record asks for hashes that nothing here can give
        out.append(f"{why} ({len(hashed)} downloaded files cannot be compared)")
    for name, row in record.items():
        table = where / "tables" / f"{name}.txt"
        if row.get("eligible"):
            if not table.is_file():
                out.append(f"{name}: no table in {table.parent}")
            elif sha256(table) != row.get("sha256"):
                out.append(f"{name}: the table is not the one that was measured (SHA-256 differs)")
        elif table.exists():
            out.append(f"{name}: a table is there, and the record left this candidate out")
        if name not in hashed:
            continue
        old = row["downloaded sha256"]
        if not is_hash(old):
            out.append(f"{name}: the record's SHA-256 of the downloaded file is not a SHA-256")
            continue
        if new is not None:
            got = new.get(name, {}).get("downloaded sha256")
            if name not in new:
                out.append(f"{name}: not in the manifest of the download")
            elif got is None:
                out.append(f"{name}: the manifest of the download has no SHA-256 of the downloaded file")
            elif got != old:
                out.append(f"{name}: the file as downloaded is not the one of the record (SHA-256 differs)")
        raw = where / "raw" / name
        if raw.is_file() and sha256(raw) != old:
            out.append(f"{name}: the file kept in {raw.parent} is not the one of the record (SHA-256 differs)")
    tables = where / "tables"
    known = {f"{name}.txt" for name in record}
    out += [f"{p.name}: a table the record does not know" for p in (sorted(tables.glob("*.txt")) if tables.is_dir() else []) if p.name not in known]
    return out, len(eligible)


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    record = sys.argv[2] if len(sys.argv) == 3 else Path(__file__).resolve().parent.parent / "results/external/manifest.json"
    bad, n = differences(sys.argv[1], record)
    for line in bad:
        print(line)
    print(f"{n} tables of the record, {len(bad)} difference{'s' * (len(bad) != 1)}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
