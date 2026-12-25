"""What every digit of a number costs, with and without the number model (figure of the second paper).

    python3 -m experiments.digits OUT.json

Three columns of experiments/numbers.py, whose entropy is known, are coded by a copy of cm3 that also writes the cost of every byte: the source with one line
added, compiled in a temporary folder. The mean is over the second half of the rows, so that it shows what was learnt and not the learning.
"""
import json
import os
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments import numbers as N
from tabhints import mixer as M

CPP = Path(__file__).resolve().parents[1] / "cm3"
LINE = "            bits += cost(p, bit, numeric ? 1.0f / 65536 : 1.0f / 4096);\n"
MORE = """            { static FILE* o = std::fopen((argv[1] + std::string(".cost")).c_str(), "wb"); static double s;
              s = (b == 7 ? 0 : s) + cost(p, bit, numeric ? 1.0f / 65536 : 1.0f / 4096);
              if (!b) { const float all = (float)s; std::fwrite(&all, 4, 1, o); } }
"""
COLUMNS = {"uniform, six digits": 19.932, "32-bit float": 25, "count / 365": 11.833, "logarithm of a price": 13.273}


def main():
    made = N.columns()
    with TemporaryDirectory() as td:
        work = Path(td)
        source = (CPP / "cm3.cpp").read_text()
        assert source.count(LINE) == 1
        (work / "cm3.cpp").write_text(source.replace(LINE, LINE + MORE))
        subprocess.run([os.environ.get("CXX", "g++"), "-O3", "-std=c++20", "-march=native", "-fno-math-errno", "-fno-trapping-math", "-fno-signed-zeros",
                        "-fassociative-math", f"-I{CPP}", work / "cm3.cpp", "-o", work / "cm3"], check=True)

        def one(job):
            name, arm = job
            data = made[name][0]
            f = work / f"{abs(hash(job))}"
            f.write_bytes(data)
            env = {k: v for k, v in os.environ.items() if not k.startswith("CM3_")}
            subprocess.run([work / "cm3", f], env={**env, **N.CM3[arm], "CM3_BITS": "18"}, check=True, capture_output=True)
            cost = struct.unpack(f"<{len(data)}f", Path(f"{f}.cost").read_bytes())
            rows = data.split(b"\n")[:-1]
            at, total = 0, {}
            for i, row in enumerate(rows):
                if i >= len(rows) // 2:
                    for q in range(len(row) + 1):
                        total[q] = total.get(q, 0) + cost[at + q]
                at += len(row) + 1
            n = len(rows) - len(rows) // 2
            return name, arm, [round(total[q] / n, 4) for q in sorted(total)]
        out = {}
        with ThreadPoolExecutor(2) as ex:
            for name, arm, bits in ex.map(one, [(n, a) for n in COLUMNS for a in ("cm3", "values", "numbers")]):
                out.setdefault(name, {"needed": COLUMNS[name], "example": made[name][0].split(b"\n")[5000].decode()})[arm] = bits
                print(name, arm, round(sum(bits), 3), COLUMNS[name])
    Path(sys.argv[1]).write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
