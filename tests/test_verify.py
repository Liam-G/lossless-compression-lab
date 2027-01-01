"""experiments/verify_external.py must fail whenever it cannot show that a download is the one that was measured.

A small download is made up here (no network): four candidates, two of them with the hash of the downloaded file in the record, one
read as a stream (no such hash), one left out by the rules. Every case changes one thing and names the line the check must print.
The first version of the check passed when the manifest of the download was missing, empty or without a hash; those cases are here.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments import verify_external as V  # noqa: E402

RAW = {"rates": b"date,rate\n2026-01-02,1.0341\n2026-01-05,1.0352\n", "stars": b"id,ra,dec\n1,0.000060,1.089009\n",
       "comment": b"# a file that begins with comments\n# and has no table\n"}
TABLE = {"rates": RAW["rates"], "stars": RAW["stars"], "stream": b"a,b\n1,2\n3,4\n"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def download(where):
    """A download as `external.py fetch` leaves it, and the record of it."""
    where = Path(where)
    (where / "raw").mkdir(parents=True)
    (where / "tables").mkdir()
    record = {}
    for name in ("rates", "stars", "stream", "comment"):
        row = {"field": "test", "address": f"https://example.org/{name}", "eligible": name in TABLE}
        if name in RAW:
            (where / "raw" / name).write_bytes(RAW[name])
            row["downloaded sha256"] = digest(RAW[name])
        if name in TABLE:
            (where / "tables" / f"{name}.txt").write_bytes(TABLE[name])
        row["sha256"] = digest(TABLE.get(name, RAW.get(name)))
        record[name] = row
    (where / "manifest.json").write_text(json.dumps(record))
    (where / "record.json").write_text(json.dumps(record))
    return record


def change(where, name, **k):
    """the manifest of the download with one candidate changed (or dropped, with k empty)"""
    rows = json.loads((where / "manifest.json").read_text())
    if k:
        rows[name] = {a: b for a, b in {**rows[name], **k}.items() if b is not None}
    else:
        del rows[name]
    (where / "manifest.json").write_text(json.dumps(rows))


# each case: what is done to a good download, and a piece of the line that must name it
CASES = {
    "the manifest of the download is missing": (lambda w: (w / "manifest.json").unlink(), "the manifest of the download is missing"),
    "the manifest is an empty file": (lambda w: (w / "manifest.json").write_text(""), "the manifest of the download cannot be read"),
    "the manifest is an empty list": (lambda w: (w / "manifest.json").write_text("{}"), "the manifest of the download is empty"),
    "the manifest is not a list by name": (lambda w: (w / "manifest.json").write_text("[1, 2]"), "the manifest of the download is empty"),
    "the manifest is cut off": (lambda w: (w / "manifest.json").write_text('{"rates": {"downloaded sha2'), "the manifest of the download cannot be read"),
    "a candidate is not in the manifest": (lambda w: change(w, "stars"), "stars: not in the manifest of the download"),
    "a candidate has no hash in the manifest": (lambda w: change(w, "rates", **{"downloaded sha256": None}), "rates: the manifest of the download has no SHA-256"),
    "a candidate has an empty hash in the manifest": (lambda w: change(w, "rates", **{"downloaded sha256": ""}), "rates: the file as downloaded is not the one of the record"),
    "a candidate has another hash in the manifest": (lambda w: change(w, "stars", **{"downloaded sha256": digest(b"other")}), "stars: the file as downloaded is not the one of the record"),
    "a candidate that was left out has another hash": (lambda w: change(w, "comment", **{"downloaded sha256": digest(b"other")}), "comment: the file as downloaded is not the one of the record"),
    "a kept file has other bytes and the manifest the old hash": (lambda w: (w / "raw" / "rates").write_bytes(b"other"), "rates: the file kept in"),
    "a table has one more byte": (lambda w: (w / "tables" / "rates.txt").write_bytes(TABLE["rates"] + b"x"), "rates: the table is not the one that was measured"),
    "the table read as a stream has other bytes": (lambda w: (w / "tables" / "stream.txt").write_bytes(b"a,b\n1,2\n3,5\n"), "stream: the table is not the one that was measured"),
    "a table is missing": (lambda w: (w / "tables" / "stars.txt").unlink(), "stars: no table in"),
    "all tables are missing": (lambda w: shutil.rmtree(w / "tables"), "rates: no table in"),
    "a table of a candidate that was left out": (lambda w: (w / "tables" / "comment.txt").write_bytes(RAW["comment"]), "comment: a table is there"),
    "a table the record does not know": (lambda w: (w / "tables" / "more.txt").write_bytes(b"a,b\n"), "more.txt: a table the record does not know"),
    "the record is missing": (lambda w: (w / "record.json").unlink(), "the record is missing"),
    "the record is empty": (lambda w: (w / "record.json").write_text("{}"), "the record is empty"),
    "the record names no eligible table": (lambda w: (w / "record.json").write_text(json.dumps({"comment": {"eligible": False}})), "the record names no eligible table"),
}


def run(where):
    r = subprocess.run([sys.executable, "-I", str(ROOT / "experiments" / "verify_external.py"), str(where), str(where / "record.json")], capture_output=True, text=True)
    return r.returncode, r.stdout


def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        good = tmp / "good"
        record = download(good)
        assert V.differences(good, good / "record.json") == ([], 3)
        assert run(good) == (0, "3 tables of the record, 0 differences\n"), run(good)
        # kept files are optional: without them the manifest alone is compared, and that passes
        shutil.rmtree(good / "raw")
        assert V.differences(good, good / "record.json") == ([], 3)
        assert "downloaded sha256" not in record["stream"]                      # the stream has no such hash, and needs none
        for i, (what, (damage, line)) in enumerate(CASES.items()):
            where = tmp / f"case{i}"
            download(where)
            damage(where)
            bad, _ = V.differences(where, where / "record.json")
            assert any(line in b for b in bad), (what, bad)
            code, text = run(where)
            assert code == 1 and line in text, (what, code, text)
        # a record whose own hash is damaged is not a reference
        where = tmp / "record"
        rows = download(where)
        rows["rates"]["sha256"], rows["stars"]["downloaded sha256"] = None, "abc"
        (where / "record.json").write_text(json.dumps(rows))
        bad, _ = V.differences(where, where / "record.json")
        assert any("rates: the record has no SHA-256" in b for b in bad) and any("stars: the record's SHA-256" in b for b in bad), bad
        assert run(where)[0] == 1
        # the record of the run is one the check accepts as a reference: every candidate with its hashes
        rows, why = V.read(ROOT / "results/external/manifest.json", "the record")
        assert why is None and sum(bool(r.get("eligible")) for r in rows.values()) == 15
        assert all(V.is_hash(r["sha256"]) for r in rows.values() if r.get("eligible")) and sum("downloaded sha256" in r for r in rows.values()) == 14
        # and an empty directory is not a download of it
        (tmp / "nothing").mkdir()
        bad, n = V.differences(tmp / "nothing", ROOT / "results/external/manifest.json")
        assert n == 15 and len(bad) == 16 and run_default(tmp / "nothing") == 1, (n, bad)
    print(f"verify: a made-up download passes, {len(CASES)} ways of damaging it and a damaged record fail by name, an empty directory fails against the record of the run OK")


def run_default(where):
    return subprocess.run([sys.executable, "-I", str(ROOT / "experiments" / "verify_external.py"), str(where)], capture_output=True).returncode


if __name__ == "__main__":
    main()
