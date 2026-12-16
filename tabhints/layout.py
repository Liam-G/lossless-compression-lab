"""Automatic table schema: find the delimiter and the number of fields, try a few layouts, keep the best or none.

Detection looks only at a 1 MiB sample: for every delimiter in , tab ; | space it counts the delimiters per line; a
delimiter qualifies when at least 80% of the lines agree on the same count >= 1. The layouts (one lane per field; one
lane per field and position, 16 or 64 positions) have no field cap. Each is applied to the sample and xz -6 decides,
against leaving the sample alone (0.5% margin). The choice costs one 8-byte header plus 4 bytes per lane, included.

    python3 -m tabhints.layout encode IN OUT | decode IN OUT
"""
import lzma
import subprocess
import sys
from collections import Counter
from pathlib import Path

DELIMS = b",\t;| "
MAX_FIELDS = 1024


def detect(sample):
    lines = sample.split(b"\n")[:-1]
    if len(lines) < 20:
        return []
    out = []
    for d in DELIMS:
        c = Counter(ln.count(d) for ln in lines)
        n, hits = c.most_common(1)[0]
        if 1 <= n < MAX_FIELDS and hits >= 0.8 * len(lines):
            out.append((d, n + 1))
    return out


def lanes_of(data, delim, fields, cap):
    """Lane index of every byte, from the bytes before it."""
    f = c = 0
    last = fields - 1
    for b in data:
        yield f * cap + c if cap else f
        if b == 10:
            f = c = 0
        elif b == delim:
            if f < last:
                f += 1
            c = 0
        elif cap and c < cap - 1:
            c += 1


def route(data, delim, fields, cap):
    lanes = [bytearray() for _ in range(fields * (cap or 1))]
    for b, q in zip(data, lanes_of(data, delim, fields, cap)):
        lanes[q].append(b)
    head = bytes([1, delim, cap]) + fields.to_bytes(2, "little") + b"\0\0\0"
    return head + b"".join(len(x).to_bytes(4, "little") for x in lanes) + b"".join(lanes)


def encode(data):
    sample = data[:1 << 20]
    best, choice = 0.995 * len(lzma.compress(sample, preset=6)), None
    for delim, fields in detect(sample):
        for cap in (0, 16, 64):
            n = len(lzma.compress(route(sample, delim, fields, cap), preset=6))
            if n < best:
                best, choice = n, (delim, fields, cap)
    return (route(data, *choice), choice) if choice else (bytes(8) + data, None)


def decode(t):
    if t[0] == 0:
        return t[8:]
    delim, cap, fields = t[1], t[2], int.from_bytes(t[3:5], "little")
    k = fields * (cap or 1)
    pos, at = [], 8 + 4 * k
    for i in range(k):
        pos.append(at)
        at += int.from_bytes(t[8 + 4 * i:12 + 4 * i], "little")
    out, f, c, last = bytearray(), 0, 0, fields - 1
    for _ in range(len(t) - 8 - 4 * k):
        q = f * cap + c if cap else f
        b = t[pos[q]]
        pos[q] += 1
        out.append(b)
        if b == 10:
            f = c = 0
        elif b == delim:
            if f < last:
                f += 1
            c = 0
        elif cap and c < cap - 1:
            c += 1
    return bytes(out)


def sizes(data, td):
    f = td / "x"
    f.write_bytes(data)
    r = {"xz -9e": len(lzma.compress(data, preset=9 | lzma.PRESET_EXTREME))}
    a = td / "x.7z"
    a.unlink(missing_ok=True)
    subprocess.run(["7z", "a", "-bd", "-bso0", "-t7z", "-m0=PPMd:mem=1g:o=10", a, f], check=True)
    r["PPMd o10"] = a.stat().st_size
    return r


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "encode":
        Path(a[3]).write_bytes(encode(Path(a[2]).read_bytes())[0])
    else:
        Path(a[3]).write_bytes(decode(Path(a[2]).read_bytes()))
