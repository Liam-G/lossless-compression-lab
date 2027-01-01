"""Numbers that the papers quote from the tests of the model, written to a record so that the analysis can read them.

    python3 -m experiments.model_checks OUT.json

Runs tests/number_values.cpp (equation 1 against the code, for every format; how far the weights of the origins are from keeping the mass) and
the count of tests/test_entropy.py (entropy of a 32-bit float drawn by single(random())). Nothing here is an archive.
"""
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import test_entropy  # noqa: E402


def main():
    with TemporaryDirectory() as td:
        binary = Path(td) / "values"
        subprocess.run([os.environ.get("CXX", "g++"), "-O2", "-std=c++20", f"-I{ROOT / 'cm3'}", ROOT / "tests" / "number_values.cpp", "-o", binary], check=True)
        said = subprocess.run([binary], check=True, capture_output=True, text=True).stderr
    out = json.loads("{" + said + "}")
    ratios = [out.pop(f"origins {k}") for k in range(3)]
    out["origins, mass after a character / mass given to it"] = {"least": min(r[0] for r in ratios), "median": sorted(r[1] for r in ratios)[1], "most": max(r[2] for r in ratios),
                                                                "columns": dict(zip(("32-bit float", "count / 365", "logarithm"), ratios))}
    h, values = test_entropy.float_entropy()
    out["32-bit float drawn by single(random())"] = {"entropy, bits": h, "values": values}
    Path(sys.argv[1]).write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
