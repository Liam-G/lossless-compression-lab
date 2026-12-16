import math
import random
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tabhints import formulas as S  # noqa: E402


def check(data, some=True):
    out, info = S.encode(data)
    assert S.decode(out) == data
    assert bool(info["formulas"]) == some, info
    return out, info


def single(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


def main():
    r = random.Random(3)
    # number lines: every printed value comes back
    f32 = [single(r.lognormvariate(0, 3) * r.choice((1, -1))) for _ in range(400)]
    for cells in ([repr(x) for x in f32], ["%.17g" % x for x in f32], ["%.15g" % x for x in f32], [repr(r.random()) for _ in range(400)],
                  ["%.7g" % r.lognormvariate(3, 1) for _ in range(400)], ["%.3f" % r.gauss(0, 9) for _ in range(400)],
                  [str(r.randint(-99, 99)) for _ in range(400)]):
        cells = [c.encode() for c in cells]
        col = S.Column(cells)
        assert sum(v is not None for v in col.v) > 0.8 * len(cells), (cells[:3], col.format())
        for c, v in zip(cells, col.v):
            if v is not None:
                q = col.spot(v)
                assert col.text(q) == c
                for p in (q * 256 + 5, (q + 3) * 256 - 129, (q - 7) * 256 + 128):
                    assert S.unrank(S.rank(q, p), p) == q
    for a in range(-720, 721, 7):                         # exact sine
        assert abs(S.isin(a, 2) / S.ONE - math.sin(math.radians(a / 2))) < 1e-14
    # planted formulas, with missing values, quoted text and a broken line
    rows = ["name,when,price,qty,total,log"]
    for i in range(900):
        p, q = r.randint(100, 9999), r.randint(1, 30)
        t = f"{p * q / 100:.2f}" if i % 97 else "NA"
        rows.append(f'"a, {r.randint(0, 9)}",2020-01-{1 + i % 28:02d},{p / 100:.2f},{q if i % 53 else ""},{t},{single(math.log(p / 100))!r}')
    rows.insert(400, "# a broken line")
    _, info = check("\n".join(rows).encode())
    got = {f["text"] for f in info["formulas"]}
    assert "total = price·qty" in got and "log = log(price)" in got, got
    check("\r\n".join(rows).encode())
    text = "\n".join(rows).encode()
    for cap in (0, 16, 64):
        assert S.route(text, 44, 6, cap) == S.L.route(text, 44, 6, cap)
    # nothing to find
    check("\n".join(["a,b,c"] + [",".join(str(r.randint(0, 999)) for _ in range(3)) for _ in range(900)]).encode(), False)
    for d in (b"", b"\n", b"one line", b"a,b\n" * 30, bytes(range(256)) * 20):
        check(d, False)
    # found in review: a column with one date, and a time of 24:00 on the last possible day
    check(b"".join(b"2020-01-01,%d\n" % (i * 37 % 101) for i in range(100)), False)
    check(b"".join(b"2020-01-01,%d,%d\n" % (v, 2 * v) for v in (i * 37 % 101 for i in range(200))))
    check(b"2020-01-01,1\n" * 99 + b"9999-12-31 24:00:00,1\n", False)
    print("formula search: number lines, exact sine, planted formulas, round trips OK")


if __name__ == "__main__":
    main()
