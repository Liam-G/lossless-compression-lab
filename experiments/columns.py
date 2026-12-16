"""What telling the mixer the columns is worth (Section 4.1): 24 MiB tables, 2^20 buckets.

    python3 -m experiments.columns OUT.jsonl ARM[,ARM] TABLE ...

Arms: base (text contexts only); control (four more text contexts, to separate knowing the columns from having more contexts); columns.
Every size is a real archive, decoded and compared.
"""
import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from tabhints import mixer as M

ARMS = {"base": M.PLAIN, "control": {"CM3_ADD": M.TEXT + ",o10,h20,o3w,st2"}, "columns": M.TOLD}

if __name__ == "__main__":
    arms = sys.argv[2].split(",")
    for path in map(Path, sys.argv[3:]):
        data = path.read_bytes()[:24 << 20]
        with TemporaryDirectory() as td:
            row = {"file": path.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()[:16],
                   **{arm: M.archive(data, 20, Path(td), ARMS[arm]) for arm in arms}}
        with open(sys.argv[1], "a") as o:
            print(json.dumps(row), file=o)
        print(json.dumps(row), flush=True)
