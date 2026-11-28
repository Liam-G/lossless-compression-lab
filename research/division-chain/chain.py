"""Pipeline 1: file -> number -> chain of small divisions -> encoding -> standard compression.

The file is read as one big integer N (big-endian). At every step the encoder looks for a small correction
delta in [-R, R] such that N + delta has as many distinct small prime factors (p <= 251) as possible, divides by
them, and records the step:

    n_{i+1} = (n_i + delta_i) / D_i,      D_i = prod p^e  (e <= 12)

until n is smaller than 2^64. The decoder starts from the last n and runs every step backwards,
n_i = D_i * n_{i+1} - delta_i, then writes N with the original byte length. The list of steps is the
"list of small calculations"; it is then written in three encodings and handed to standard compressors.

Usage:
    python3 chain.py encode INPUT OUT.chain [--radius 10000]
    python3 chain.py decode IN.chain OUTPUT
    python3 chain.py study INPUT OUT.json [--radius 10000]     # encode, verify, encodings x compressors
"""

import argparse
import json
import lzma
import math
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

import numpy as np

PRIMES = [p for p in range(2, 252) if all(p % q for q in range(2, int(p ** 0.5) + 1))]  # 54 primes
MAX_EXP = 12


P12 = 1
for _p in PRIMES:
    P12 *= _p ** MAX_EXP


def search_step(residue, radius):
    """Best correction given residue = n mod P12: most distinct primes dividing n+delta, then largest product,
    then smallest |delta|."""
    deltas = np.arange(-radius, radius + 1, dtype=np.int64)
    count = np.zeros(len(deltas), np.int32)
    logprod = np.zeros(len(deltas), np.float64)
    for p in PRIMES:
        start = (-(residue % p) + radius) % p  # index i with (residue + i - radius) % p == 0
        count[start::p] += 1
        logprod[start::p] += math.log2(p)
    order = np.lexsort((np.abs(deltas), -logprod, -count))
    return int(deltas[order[0]])


def exponents(residue_plus):
    """Exponents (<= 12) of each small prime in m, given m mod P12."""
    exps = []
    for p in PRIMES:
        e = 0
        while e < MAX_EXP and residue_plus % p ** (e + 1) == 0:
            e += 1
        exps.append(e)
    return exps


def encode(data, radius):
    n = int.from_bytes(data, "big")
    steps = []
    while n >= 1 << 64:
        r = n % P12
        d = search_step(r, radius)
        exps = exponents((r + d) % P12)
        D = 1
        for p, e in zip(PRIMES, exps):
            D *= p ** e
        steps.append((d, exps))
        n = (n + d) // D
    return steps, n


def decode(steps, tail, length):
    n = tail
    for d, exps in reversed(steps):
        D = 1
        for p, e in zip(PRIMES, exps):
            D *= p ** e
        n = D * n - d
    return n.to_bytes(length, "big")


def serialise(steps, tail, length, radius):
    """Binary chain file: header, then per step delta (int16) and 54 exponents (4 bits each)."""
    out = [struct.pack(">4sIIQ", b"DVC1", length, radius, tail), struct.pack(">I", len(steps))]
    for d, exps in steps:
        out.append(struct.pack(">h", d))
        out.append(bytes((exps[i] << 4) | exps[i + 1] for i in range(0, len(exps), 2)))
    return b"".join(out)


def deserialise(blob):
    _, length, radius, tail = struct.unpack(">4sIIQ", blob[:20])
    (k,) = struct.unpack(">I", blob[20:24])
    pos, steps = 24, []
    for _ in range(k):
        (d,) = struct.unpack(">h", blob[pos:pos + 2])
        packed = blob[pos + 2:pos + 29]
        exps = [x for b in packed for x in (b >> 4, b & 15)]
        steps.append((d, exps))
        pos += 29
    return steps, tail, length


def encodings(steps, tail, length, radius):
    """Three encodings of the same chain (all lossless, all include the tail and length)."""
    head = struct.pack(">IQ", length, tail)
    text = "".join(f"x={'*'.join(f'{p}^{e}' if e > 1 else str(p) for p, e in zip(PRIMES, ex) if e) or '1'}*x"
                   f"{-d:+d}\n" for d, ex in reversed(steps)).encode()
    binary = serialise(steps, tail, length, radius)
    cols = [np.array([d for d, _ in steps], ">i2").tobytes()]
    exps = np.array([ex for _, ex in steps], np.uint8).reshape(len(steps), len(PRIMES))
    cols += [exps[:, j].tobytes() for j in range(len(PRIMES))]
    columns = head + b"".join(cols)
    return {"text (one line per step)": head + text, "binary (16-bit delta + 4-bit exponents)": binary,
            "columns (all deltas, then each prime's exponents)": columns}


def tool_sizes(blob):
    sizes = {"raw": len(blob), "gzip -9": len(zlib.compress(blob, 9)),
             "xz -9e": len(lzma.compress(blob, preset=9 | lzma.PRESET_EXTREME))}
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "in"
        f.write_bytes(blob)
        for name, cmd in (("bzip2 -9", ["bzip2", "-9", "-c"]), ("zstd -19", ["zstd", "-19", "-q", "-c"])):
            sizes[name] = len(subprocess.run(cmd + [str(f)], capture_output=True, check=True).stdout)
        subprocess.run(["7z", "a", "-bd", "-bso0", "-t7z", "-m0=PPMd:mem=256m:o=10", str(f) + ".7z", str(f)],
                       check=True)
        sizes["PPMd"] = (Path(str(f) + ".7z")).stat().st_size
    return sizes


def entropy(values):
    _, c = np.unique(values, return_counts=True, axis=0)
    p = c / c.sum()
    return float(-(p * np.log2(p)).sum())


def study(data, radius):
    steps, tail = encode(data, radius)
    back = decode(steps, tail, len(data))
    assert back == data, "chain does not reproduce the input"
    bits_in = 8 * len(data)
    removed = sum(sum(e * math.log2(p) for p, e in zip(PRIMES, ex)) for _, ex in steps)
    exps = np.array([ex for _, ex in steps], np.int64)
    deltas = np.array([d for d, _ in steps], np.int64)
    # Bits a decoder needs per step: the correction (uniform over 2R+1 values, as observed) plus the exponent of
    # each prime (empirical entropy of each prime's exponent column; optimistic, the model itself is free).
    need_delta = math.log2(2 * radius + 1)
    need_exps = sum(entropy(exps[:, j]) for j in range(len(PRIMES)))
    result = dict(
        input_bytes=len(data), steps=len(steps), radius=radius,
        distinct_primes_per_step=round(float((exps > 0).sum(axis=1).mean()), 3),
        bits_removed_per_step=round(removed / len(steps), 3),
        bits_needed_per_step=round(need_delta + need_exps, 3),
        bits_needed_delta=round(need_delta, 3),
        bits_needed_exponents=round(need_exps, 3),
        bits_removed_total=round(removed, 1),
        bits_needed_total=round((need_delta + need_exps) * len(steps), 1),
        exact_steps=int((deltas == 0).sum()),
        original=tool_sizes(data),
        encodings={k: tool_sizes(v) for k, v in encodings(steps, tail, len(data), radius).items()},
        sample=[f"x = {'*'.join(f'{p}^{e}' if e > 1 else str(p) for p, e in zip(PRIMES, ex) if e)} * x {-d:+d}"
                for d, ex in list(reversed(steps))[:8]],
        verified=True)
    result["literal_bits"] = bits_in
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=("encode", "decode", "study"))
    p.add_argument("src", type=Path)
    p.add_argument("dst", type=Path)
    p.add_argument("--radius", type=int, default=10000)
    a = p.parse_args()
    if a.mode == "encode":
        data = a.src.read_bytes()
        steps, tail = encode(data, a.radius)
        a.dst.write_bytes(serialise(steps, tail, len(data), a.radius))
    elif a.mode == "decode":
        steps, tail, length = deserialise(a.src.read_bytes())
        a.dst.write_bytes(decode(steps, tail, length))
    else:
        a.dst.write_text(json.dumps(study(a.src.read_bytes(), a.radius), indent=1))


if __name__ == "__main__":
    sys.set_int_max_str_digits(0)
    main()
