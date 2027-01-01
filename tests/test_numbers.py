"""The number model of CM3: probabilities that sum to one, numbers of a known origin, distance from the entropy, round trips on awkward tables."""
import math
import os
import random
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tabhints import mixer as M  # noqa: E402

CHECK = r"""
#include "numbers.hpp"
#include <cstdio>
#include <random>
// The mass of an interval against a sum over its values; the characters of a cell must get exactly the mass of its value.
int main() {
    ErrorLine l;
    std::mt19937_64 r(1);
    for (int i = 0; i < 3000; i++) l.learn((int64_t)(r() % 2001) - 1000);
    auto one = [&](int64_t e) { if (!e) return l.count[l.HALF]; const int b = l.bin(std::abs(e)); return l.count[l.HALF + (e < 0 ? -b : b)] / (double)(l.first(b + 1) - l.first(b)); };
    double worst = 0;
    for (int t = 0; t < 20000; t++) {
        const int64_t a = (int64_t)(r() % 4001) - 2000, b = a + (int64_t)(r() % (1 + r() % 300));
        double s = 0;
        for (int64_t e = a; e <= b; e++) s += one(e);
        worst = std::max(worst, std::fabs(s - l.mass(a, b)) / s);
    }
    if (worst > 1e-9 || std::fabs(l.mass(-l.LAST, l.LAST) / l.before[l.BINS] - 1) > 1e-6) return printf("mass: %g\n", worst), 1;
    // one column with two decimals; at every place in a cell the next characters share the mass of the characters read so far
    NumberModel n(true, false);
    std::normal_distribution<double> g(0, 30);
    double most = 0;
    for (int i = 0; i < 3000; i++) {
        char s[40];
        const int k = snprintf(s, sizeof s, "%.2f\n", g(r));
        n.begin();
        double before = -1;
        for (int j = 0; j < k; j++) {
            n.predict();
            if (n.alive[n.MIXTURE] > 0) {
                if (before > 0 && i > 100) most = std::max(most, std::fabs(n.alive[n.MIXTURE] / before - 1));
                before = 0;
                for (int q = 0; q < n.SYMBOLS; q++) if (n.symbol[q] == (uint8_t)s[j]) before = n.M[n.MIXTURE][q];
            }
            n.observe((uint8_t)s[j]);
        }
    }
    if (most > 1e-6) return printf("chain: %g\n", most), 1;
    return 0;
}
"""


def f32(v):
    return struct.unpack("<f", struct.pack("<f", v))[0]


def table(r, cell, rows=3000):
    return "".join(f"{cell(r)}\n" for _ in range(rows)).encode()


def entropy(p):
    return -sum(q * math.log2(q) for q in p if q)


def main():
    r = random.Random(1)
    with TemporaryDirectory() as td:
        work = Path(td)
        (work / "check.cpp").write_text(CHECK)
        subprocess.run([os.environ.get("CXX", "g++"), "-O2", "-std=c++20", "-ffast-math", f"-I{ROOT / 'cm3'}", work / "check.cpp", "-o", work / "check"], check=True)
        subprocess.run([work / "check"], check=True)
        # equation 1 of the paper for every format (tests/number_values.cpp says what is compared; its second output is for experiments/model_checks.py)
        subprocess.run([os.environ.get("CXX", "g++"), "-O2", "-std=c++20", f"-I{ROOT / 'cm3'}", ROOT / "tests" / "number_values.cpp", "-o", work / "values"], check=True)
        subprocess.run([work / "values"], check=True, stderr=subprocess.DEVNULL)
        jobs = {}
        # origins: the text is long, the information is not; bits per row that the origin needs
        jobs["float32 of 0..1"] = (table(r, lambda r: "%.15g" % f32(r.random())), 25.0)
        jobs["count / 7, 12 or 365"] = (table(r, lambda r: repr(r.randrange(1, 3000) / r.choice((7, 12, 365)))), 11.6 + 1.6 + 3)
        jobs["log of a price"] = (table(r, lambda r: "%.15g" % math.log(r.randrange(100, 10000) / 100)), 13.3)
        jobs["the same as float32"] = (table(r, lambda r: "%.15g" % f32(math.log(r.randrange(100, 10000) / 100))), 13.3)
        jobs["square root"] = (table(r, lambda r: "%.15g" % math.sqrt(r.randrange(1, 5000))), 12.3)
        # a distribution of the values: two decimals, normal
        p = [math.exp(-(i / 3000) ** 2 / 2) for i in range(-20000, 20001)]
        s = sum(p)
        jobs["normal"] = (table(r, lambda r: f"{round(r.gauss(0, 30), 2) + 0.0:.2f}", 8000), entropy(q / s for q in p))
        odd = {
            "negative and long": table(r, lambda r: r.choice((f"{r.uniform(-1e9, 1e9):.6f}", "-0", "-0.0", "0", "-", ".", "1.", ".5", "1e5", "007", "1" * 60, "9" * 18, "0." + "3" * 40))),
            "missing": table(r, lambda r: f"{r.random():.3f},{r.choice(('', 'NA', '?', '12'))},{r.choice(('', '5'))}"),
            "quotes and spaces": table(r, lambda r: f'"a, {r.randrange(9)}", {r.randrange(99)} ,"{r.randrange(99)}", "x"'),
            "bars": table(r, lambda r: f"{r.randrange(999)}|{r.random():.4f}|b c", 800),
            "spaces": table(r, lambda r: f"{r.randrange(999)} {r.random():.4f} b", 800),
            "crlf": table(r, lambda r: f"{r.randrange(999)},{r.random():.4f}\r", 800),
            # spellings the model does not read as numbers: it must say nothing, and the archive must still give them back
            "exponents and signs": table(r, lambda r: r.choice((f"{r.random():.18e}", f"+{r.randrange(999)}", f"{r.uniform(-1, 1):.6E}", "1e400", "-1e-400", "NaN", "inf", "-Infinity", "0x1p-3"))),
            "decimal commas": table(r, lambda r: f"{r.randrange(999)};{r.random():.4f};{r.uniform(0, 99):.2f}".replace(".", ","), 800),
            "thousands": table(r, lambda r: f'"{r.randrange(10 ** 9):,}",{r.randrange(10 ** 6):_}', 800),
            "very large integers": table(r, lambda r: str(r.choice((2 ** 63 - 1, 2 ** 63, 2 ** 64, -2 ** 63, 10 ** 17 - 1, 10 ** 17, 10 ** 18, 10 ** 30)) + r.randrange(-3, 4))),
            "very small and very long": table(r, lambda r: r.choice((f"{r.random() * 1e-15:.30f}", f"{r.random():.25f}", "0." + "0" * 38 + "1", f"{r.randrange(10 ** 16)}.{r.randrange(10 ** 16):016d}"))),
            "a format that changes": b"".join(table(r, f, 500) for f in (lambda r: f"{r.random():.2f}", lambda r: "%g" % r.random(), lambda r: f"{r.randrange(9999)}", lambda r: f"{r.random():.8f}", lambda r: "x")),
            "more columns than any limit": b"".join(b",".join(b"%d" % r.randrange(99) for _ in range(400)) + b"\n" for _ in range(20)),
            "bytes": r.randbytes(20000), "nothing": b"", "one": b"1", "digits": b"1234567890" * 500, "open quote": b'"' + b"1,2\n" * 900,
            # a quotient of two cells, then numerators so large that numerator + 1 is the same double (the search for the numerator must still end)
            "quotients above 2^53": b"".join(b"%d,%.2f\n" % (n, (r.randrange(1, 100000) if i < 3000 else (-1) ** i * (10 ** 16 + r.randrange(10 ** 6))) / n)
                                             for i in range(3100) for n in [r.randrange(3, 600)]),
        }

        def one(job):
            name, data = job
            at = work / name.replace(" ", "-").replace("/", "-")
            at.mkdir()
            return name, len(data), M.archive(data, 12, at, M.NUMBERS), M.archive(data, 12, at, M.TOLD)   # raises when it does not decode to the input
        with ThreadPoolExecutor(4) as ex:
            for name, n, size, old in ex.map(one, [(k, v[0]) for k, v in jobs.items()] + list(odd.items())):
                if name in jobs:
                    data, bits = jobs[name]
                    rows = data.count(b"\n")
                    print(f"  {name:22} {8 * n / rows:6.1f} bits/row of text, {8 * old / rows:6.2f} without the number model, {8 * size / rows:6.2f} with it, {bits:6.2f} needed")
                    assert size < old and 8 * size / rows < bits * 1.15 + 0.6, name
    print("numbers: masses, origins, awkward tables OK")


if __name__ == "__main__":
    main()
