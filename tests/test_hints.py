"""Planted formulas as hints: round trips through the real mixer, the gain, a shuffled control, and odd inputs."""
import math
import random
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tabhints import hints as H  # noqa: E402
from tabhints import mixer as M  # noqa: E402

S, R = H.S, H.R


def trip(data, work, head, kinds, arm=M.NUMBERS):
    a = H.pack(data, head, kinds, work, arm=arm)
    assert H.decode(a, work) == data, (len(data), kinds)
    return len(a)


def planted(work, r):
    # a clean table: total = price * qty exactly, and an estimate with small errors
    rows = ["price,qty,total,about,noise"]
    for i in range(3000):
        p, q = r.randint(100, 99999), r.randint(1, 30)
        rows.append(f"{p / 100:.2f},{q},{p * q / 100:.2f},{p * q // 100 + r.choice((0, 0, 0, 1, -1, 2))},{r.randint(0, 999)}")
    data = ("\n".join(rows) + "\n").encode()
    head = H.formulas_of(data)
    h = H.Hinter(head, "fl")
    assert len(h.targets) >= 2, h.spec
    plain, moved, one, two = trip(data, work, None, ""), trip(data, work, head, ""), trip(data, work, head, "f"), trip(data, work, head, "fl")
    assert abs(moved - plain) < 0.02 * plain
    old, told = trip(data, work, None, "", M.TOLD), [trip(data, work, head, k, M.TOLD) for k in ("f", "l", "fl")]   # without the number model
    assert plain < 0.9 * old and one < told[0] < 0.8 * old and told[1] < old and two < told[2], (plain, one, two, old, told)
    text = H.layout(data, h.delim, h.k, h.order)
    lines = h.lines(text).split(b"\n")[:-1]
    mixed = lines[:]
    r.shuffle(mixed)
    wrong = len(H.pack(data, head, "fl", work, b"".join(x + b"\n" for x in mixed)))
    assert one < 0.8 * plain and two < 0.8 * plain and wrong > 0.97 * plain, (plain, one, two, wrong)
    old, oldm = H.pack_ranks(data, head, work), H.pack_ranks(data, head, work, moved=True)
    assert H.decode(old, work) == data and H.decode(oldm, work) == data and oldm[3] & 15 == 3
    assert len(H.encode(data, work)) == min(two, plain, len(old), len(oldm))
    # the same hints whether a row is answered at once or cell by cell (encoder and decoder paths)
    again = H.Hinter(head, "fl")
    assert again.lines(text) == b"".join(x + b"\n" for x in lines)
    # a column that needs one to its right has to move, and comes back
    swapped = b"\n".join(b",".join(c.split(b",")[i] for i in (2, 4, 0, 1, 3)) for c in data.split(b"\n")[:-1]) + b"\n"
    head2 = H.formulas_of(swapped)
    assert H.Hinter(head2, "f").order != list(range(5))
    assert H.decode(H.pack_ranks(swapped, head2, work, moved=True), work) == swapped
    assert trip(swapped, work, head2, "fl") < 0.8 * trip(swapped, work, None, "")


def odd_rows(work, r):
    # missing values, quoted text with the delimiter inside, a broken line, a 32-bit float column; also \r\n and no last newline
    rows = ["name,when,price,qty,total,log"]
    for i in range(900):
        p, q = r.randint(100, 9999), r.randint(1, 30)
        t = f"{p * q / 100:.2f}" if i % 97 else "NA"
        lg = struct.unpack("<f", struct.pack("<f", math.log(p / 100)))[0]
        rows.append(f'"a, {r.randint(0, 9)}",2020-01-{1 + i % 28:02d},{p / 100:.2f},{q if i % 53 else ""},{t},{lg!r}')
    rows.insert(400, "# a broken line")
    for d in ("\n".join(rows).encode(), "\r\n".join(rows).encode(), "\n".join(rows).encode() + b"\n1,2,", "\n".join(rows).encode() + b'\n"x'):
        hd = H.formulas_of(d)
        assert hd is not None
        for kinds in ("f", "l", "fl"):
            trip(d, work, hd, kinds)


def row_above(work, r):
    # the row above: a running total
    rows, balance = [], 1000.0
    for i in range(700):
        paid = r.randrange(1, 900) / 100
        balance = round(balance + paid, 2)
        rows.append(f"{i},{paid:.2f},{balance:.2f},{r.choice('abc')}")
    data = ("id,paid,balance,s\n" + "\n".join(rows) + "\n").encode()
    head = H.formulas_of(data, above=True)
    assert any(p >= 4 for f in H.read_head(head)[2] for p in f.parents())
    assert trip(data, work, head, "fl") < 0.9 * trip(data, work, None, "")
    old = H.pack_ranks(data, head, work)
    assert old[3] & 15 == 2 and H.decode(old, work) == data
    for d in (b"", b"\n", b"one line", b"a,b\n" * 30, bytes(range(256)) * 20):
        assert H.decode(H.encode(d, work), work) == d


def delimiters(work, r):
    # a delimiter in quotes, |, spaces, \r\n: the fields of the mixer and of hints.py are the same, or the hints would run out
    rows = [f'"x, {r.randint(0, 9)}",{(p := r.randint(100, 99999)) / 100:.2f},{(q := r.randint(1, 30))},{p * q / 100:.2f}' for _ in range(800)]
    for delim, end in ((",", "\n"), ("|", "\n"), (" ", "\n"), (",", "\r\n")):
        d = (end.join(["name,price,qty,total", *rows]) + end)
        d = d.replace("x, ", "x@").replace(",", delim).replace("x@", f"x{delim}").encode()
        plain = trip(d, work, None, "")
        if delim == ",":
            hinted = trip(d, work, H.formulas_of(d), "fl")
            assert end == "\r\n" or hinted < 0.8 * plain, (hinted, plain)


def damage(work, r):
    data = "".join(f"{i},{i * 7 % 13},{r.random():.4f}\n" for i in range(1500)).encode()
    good = H.encode(data, work)
    for at in (0, 3, 4, 6, len(good) // 3, len(good) - 5):
        bad = bytearray(good)
        bad[at] ^= 16
        try:
            H.decode(bytes(bad), work)
        except ValueError:
            continue
        raise AssertionError(f"damage at {at} not seen")


def part(f):
    with TemporaryDirectory() as td:
        f(Path(td), random.Random(3))


def main():
    with ProcessPoolExecutor(4) as ex:
        list(ex.map(part, (planted, odd_rows, row_above, delimiters, damage)))
    print("hints: planted formulas, shuffled control, moved columns, the row above, delimiters, damaged archives, round trips through the mixer OK")


if __name__ == "__main__":
    main()
