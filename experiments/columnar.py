"""The tables as a columnar file with a codec for numbers: a reference for the number model, which keeps numbers as text.

    python3 -m experiments.columnar tables DIR OUT.jsonl [BYTES]

Each table of DIR (its first BYTES bytes in whole lines, 256 KiB if not given) is written column by column and read back; the size counts only when
the text comes back byte for byte. For each column the file keeps the smallest of five forms:

  text      the cells, one to a line
  whole     the cells as whole numbers: the digits without the point, brought to the largest number of decimals of the column; pcodec at level 8 or 12
  floating  the cells as 64-bit floating-point numbers, written back in the shortest way that gives the same number; pcodec at level 8 or 12

A cell that a numeric form does not give back exactly stays text beside the numbers, with one bit per cell to say where. With the whole numbers go
the decimals of each cell when they differ. All text of a table (text columns, exceptions, bits, decimals, lines with another number of fields) is
one LZMA2 stream at the setting of xz -9e, without the container of xz. One byte per column says the form, four bytes give the length of each stream
of pcodec. The file is made to favour this route: no names, no types, no statistics.

Needs pcodec 1.1.0 (pip install pcodec==1.1.0); nothing else in the repository does.
"""
import json
import lzma
import re
import struct
import sys
from pathlib import Path

import numpy as np

from experiments.numbers import CAP, cut
from tabhints.layout import detect

LZMA = [{"id": lzma.FILTER_LZMA2, "preset": 9 | lzma.PRESET_EXTREME}]
NUMBER = re.compile(rb"(-?)(0|[1-9][0-9]*)(?:\.([0-9]+))?\Z")
LEVELS = (8, 12)
TEXT, WHOLE, FLOATING = 0, 1, 2                           # the form of a column, in the low bits of its byte
LIMIT = 1 << 63


def pack(text):
    return lzma.compress(text, format=lzma.FORMAT_RAW, filters=LZMA)


def unpack(z):
    return lzma.decompress(z, format=lzma.FORMAT_RAW, filters=LZMA)


def pco(values, level):
    from pcodec import ChunkConfig, standalone
    return standalone.simple_compress(values, ChunkConfig(compression_level=level))


def unpco(z):
    from pcodec import standalone
    return standalone.simple_decompress(z)


def lines_of(cells):
    return b"".join(c + b"\n" for c in cells)


def spell_whole(v, shift, decimals):
    """The text of the whole number v, which was multiplied by 10^shift, with `decimals` digits behind the point."""
    v = int(v)
    digits = str(abs(v) // 10 ** shift).rjust(decimals + 1, "0")
    return ("-" if v < 0 else "") + (digits[:-decimals] + "." + digits[-decimals:] if decimals else digits)


def spell_float(x, short):
    s = repr(float(x))
    return s[:-2] if short and s.endswith(".0") else s


def indent(cells):
    """The number of spaces before most cells of the column (a comma followed by a space is common)."""
    counts = {}
    for c in cells:
        k = len(c) - len(c.lstrip(b" "))
        counts[k] = counts.get(k, 0) + 1
    return min(max(counts, key=counts.get), 15)


def as_whole(cells, k):
    """The column as whole numbers: (parameters, numbers, text streams) or None."""
    found = [NUMBER.match(c[k:]) if c[:k] == b" " * k else None for c in cells]
    most = max((len(m[3] or b"") for m in found if m), default=0)
    if most > 18:
        return None
    values, decimals, bits, others = [], [], bytearray(), []
    for c, m in zip(cells, found):
        if m:
            d = len(m[3] or b"")
            v = int(m[1] + m[2] + (m[3] or b"")) * 10 ** (most - d)
            if -LIMIT <= v < LIMIT and spell_whole(v, most - d, d).encode() == c[k:]:
                values.append(v)
                decimals.append(d)
                bits.append(0)
                continue
        bits.append(1)
        others.append(c)
    if not values:
        return None
    varying = len(set(decimals)) > 1
    flags = (any(bits) << 2) | (varying << 3)
    text = (np.packbits(bits).tobytes() + lines_of(others) if any(bits) else b"") + (bytes(decimals) if varying else b"")
    return bytes([flags, k << 4 | 0, most if not varying else most]), np.array(values, np.int64), text


def as_floating(cells, k):
    """The column as floating-point numbers, in the spelling (with or without a final .0) that gives back more cells."""
    best = None
    for short in (0, 1):
        values, bits, others = [], bytearray(), []
        for c in cells:
            try:
                x = float(c[k:]) if c[:k] == b" " * k and not c[k:k + 1].isspace() else None
            except ValueError:
                x = None
            if x is not None and spell_float(x, short).encode() == c[k:]:
                values.append(x)
                bits.append(0)
            else:
                bits.append(1)
                others.append(c)
        if values and (best is None or len(others) < len(best[2])):
            best = (short, values, others, bits)
    if best is None:
        return None
    short, values, others, bits = best
    flags = (any(bits) << 2) | (short << 3)
    text = np.packbits(bits).tobytes() + lines_of(others) if any(bits) else b""
    return bytes([flags, k << 4, 0]), np.array(values, np.float64), text


def column(cells):
    """The smallest form of a column: (bytes of the header, stream of pcodec or None, text)."""
    text = lines_of(cells)
    best = (len(pack(text)), bytes([TEXT]), None, text)
    k = indent(cells)
    for form, made in ((WHOLE, as_whole(cells, k)), (FLOATING, as_floating(cells, k))):
        if made is None:
            continue
        (flags, a, b), values, side = made
        for i, level in enumerate(LEVELS):
            z = pco(values, level)
            cost = len(z) + 4 + 2 + (len(pack(side)) if side else 0)
            if cost < best[0]:
                best = (cost, bytes([form | flags | i << 6, a, b]), z, side)
    return best[1:]


def encode(data):
    choice = detect(data[:1 << 20])
    if not choice:
        return b"\0" + pack(data)
    delim, fields = choice[0]
    lines = data.split(b"\n")
    ended = lines[-1] == b""
    if ended:
        lines.pop()
    regular = [ln.count(delim) == fields - 1 for ln in lines]
    rows = [ln.split(bytes([delim])) for ln, r in zip(lines, regular) if r]
    odd = [ln for ln, r in zip(lines, regular) if not r]
    head = bytes([1 + ended, delim]) + struct.pack("<HI", fields, len(lines))
    text = np.packbits(np.logical_not(regular)).tobytes() + lines_of(odd) if odd else b""
    head += bytes([bool(odd)])
    streams = b""
    for f in range(fields):
        h, z, t = column([r[f] for r in rows])
        head += h
        text += t
        if z is not None:
            streams += struct.pack("<I", len(z)) + z
    return head + struct.pack("<I", len(streams)) + streams + pack(text)


class Reader:
    def __init__(self, data):
        self.data, self.at = data, 0

    def take(self, n):
        self.at += n
        return self.data[self.at - n:self.at]

    def lines(self, n):
        out = []
        for _ in range(n):
            end = self.data.index(b"\n", self.at)
            out.append(self.data[self.at:end])
            self.at = end + 1
        return out

    def bits(self, n):
        return np.unpackbits(np.frombuffer(self.take((n + 7) // 8), np.uint8))[:n].astype(bool).tolist()


def decode(t):
    if t[0] == 0:
        return unpack(t[1:])
    ended, delim = t[0] == 2, t[1]
    fields, count = struct.unpack("<HI", t[2:8])
    head = Reader(t)
    head.at = 8
    has_odd = head.take(1)[0]
    kinds = []
    for _ in range(fields):
        b = head.take(1)[0]
        kinds.append((b, *head.take(2)) if b & 3 else (b, 0, 0))
    size, = struct.unpack("<I", head.take(4))
    streams = Reader(head.take(size))
    text = Reader(unpack(t[head.at:]))
    regular = [True] * count
    odd = []
    if has_odd:
        regular = [not b for b in text.bits(count)]
        odd = text.lines(regular.count(False))
    n = sum(regular)
    columns = []
    for b, a, most in kinds:
        form, k = b & 3, a >> 4
        if form == TEXT:
            columns.append(text.lines(n))
            continue
        values = unpco(streams.take(struct.unpack("<I", streams.take(4))[0])).tolist()
        bits = text.bits(n) if b & 4 else [False] * n
        others = text.lines(sum(bits)) if b & 4 else []
        if form == WHOLE:
            decimals = list(text.take(len(values))) if b & 8 else [most] * len(values)
            made = [spell_whole(v, most - d, d) for v, d in zip(values, decimals)]
        else:
            made = [spell_float(v, b >> 3 & 1) for v in values]
        made, others = iter(made), iter(others)
        columns.append([next(others) if x else b" " * k + next(made).encode() for x in bits])
    rows, odd = iter(zip(*columns)) if columns else iter(()), iter(odd)
    out = [bytes([delim]).join(next(rows)) if r else next(odd) for r in regular]
    return b"\n".join(out) + (b"\n" if ended and out else b"")


def measure(name, data):
    try:
        z = encode(data)
        if decode(z) != data:
            raise ValueError("round trip failed")
        row = {"size": len(z)}
        if z[0]:
            fields, = struct.unpack("<H", z[2:4])
            forms, at = [], 9
            for _ in range(fields):
                forms.append(z[at] & 3)
                at += 3 if z[at] & 3 else 1
            numbers, = struct.unpack("<I", z[at:at + 4])
            row.update({"columns": fields, "whole": forms.count(WHOLE), "floating": forms.count(FLOATING), "bytes of pcodec": numbers})
    except Exception as e:                                # reported, not hidden
        row = {"error": f"{type(e).__name__}: {e}"[:200]}
    return {"table": name, "arm": "columnar", "bytes": len(data), **row}


def main():
    a = sys.argv
    if a[1:2] != ["tables"] or len(a) not in (4, 5):
        sys.exit(__doc__)
    cap = int(a[4]) if len(a) == 5 else CAP
    out = Path(a[3])
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w") as o:
        for f in sorted(Path(a[2]).glob("*.csv")):
            print(json.dumps(measure(f.stem, cut(f.read_bytes(), cap)), ensure_ascii=False), file=o, flush=True)


if __name__ == "__main__":
    main()
