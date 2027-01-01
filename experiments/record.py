"""The record holder of the Large Text Compression Benchmark as a target: can anything here make its output or its program smaller?

    python3 -m experiments.record tools DIR OUT.jsonl [WORKERS]     general compressors, CM3, paq8px and the number model on every part
    python3 -m experiments.record search DIR OUT.json [WORKERS]     five searches for a short rule behind every window of the bytes

    python3 -m experiments.record others-tools OUT.jsonl WORKERS DIR...    the same tools on the files of the next entries, whole
    python3 -m experiments.record others-search OUT.json WORKERS DIR...    the same searches on them, and every file as one number

DIR holds the two files of cmix-max-flex 1.2 as published (comp9, archive9; the hashes are checked). Nothing of them is run: they are read as bytes.
Their layout, from the source package of the entry: both begin with a packed program, mostly the same one; comp9 then holds dictionary hints, the order
of the articles and the weights of the network, archive9 the same weights and the arithmetic-coded text.

"tools" writes one line per part and tool, each a real archive that was decoded and compared. A quarter of a MiB of the weights and of the coded
text is also written as a table of decimal numbers, eight bytes to a line, and given to the number model and the formula search of the papers.
paq8px is named by PAQ8PX and PAQ8PX_NUMBERS as in experiments/numbers.py and runs on pieces of 256 KiB, CM3 on at most 8 MiB.

"search" cuts each part into windows of 2048 bits, all of them, and asks for five families of rules how many bits the best rule of the family
saves on its best window. A rule saves something only if it reproduces more bits than it takes to write it down, the number of its window
included:

  seeds      all 2^32 - 1 seeds of the generator xorshift32: 32 bits name a seed. One seed always gives the first 32 bits of a window, so what
             counts is how far its output agrees with the window after them
  roots      the binary digits of sqrt(n) behind the point, for every n below 2^24 that is not a square: 24 bits name n
  recurrence every linear recurrence over GF(2), of any length: Berlekamp-Massey gives the shortest one that makes the whole window, written with
             its length L, L taps and L first values
  fraction   every fraction p/q that is a best approximation of the window read as a number in [0, 1), written with the length of q, p and q
  power      the window read as a whole number n and written as r^k + d for k from 2 to 16, with r, d and their lengths. The program as one
             number of 1.7 million bits is tried in the same way

The same searches run on as many bytes as the coded text has that no such rule made (SHA-256 of a counter), and on one window planted by a member
of each family.

The two "others" commands do the same for the three entries that stood below cmix-max-flex in the table of the benchmark on 31 December 2026
(eternal-sunshine 1.0, cmix-harbor 1.0, cmix-ma77e f3b; one DIR each, with archive9 and, where the entry has one, comp9, hashes checked). We did
not take these files apart: each is read whole, the program at its front included. "others-search" also reads every published file, those of
cmix-max-flex too, as one number of up to 700 million bits and writes it as r^k + d; for roots of that size it needs gmpy2.
"""
import bz2
import hashlib
import json
import lzma
import math
import os
import struct
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from experiments import numbers as N
from tabhints import mixer as M

TABLE = {"CM3, told the columns": "cm3", "CM3 + numbers": "numbers", "CM3 + formulas": "formulas", "CM3 + numbers + formulas": "numbers + formulas"}
DIGESTS = {"comp9": "74c84a2da9ec01de5ed5e18727cdd7b7228fffbc1012980b43e8ca9c1973ed40", "archive9": "e0bd319afbe7ce2203ae4ae88542a4c8bea9cf16bcdb0dbb9660d92aa61cb85f"}
OTHERS = {"cmix-max-flex 1.2": DIGESTS,
          "eternal-sunshine 1.0": {"archive9": "8945a178b1d6c9d575b341b181b90cf08903e62be02d716aa940c412e3f5e064"},
          "cmix-harbor 1.0": {"archive9": "19e83faf5ff51118dd697aa909233e7c4adc4c953cf814a5613e503b0bfa066c",
                              "comp9": "34cfb093fcec451dbe88ab8ff133490be28b8599757bb0eac0f8bd3a7d911462"},
          "cmix-ma77e f3b": {"archive9": "223710a6fa66fc40c1edc85be490b1d6f26bc3fe3341be61d81081f1ed662a0e",
                             "comp9": "883a44b66789ff090983debca57b82b76f05c898ed1355632add31e68b6c7c1f"}}
MIB = 1 << 20
WINDOW = 256                                              # bytes


def parts(folder):
    comp, arch = ((Path(folder) / n).read_bytes() for n in DIGESTS)
    for name, data in zip(DIGESTS, (comp, arch)):
        if hashlib.sha256(data).hexdigest() != DIGESTS[name]:
            sys.exit(f"{name} is not the published file")
    hints, order, weights = struct.unpack("<3I", comp[-12:])
    coded, again = struct.unpack("<2I", arch[-8:])
    stub = len(arch) - coded - again - 8
    w = arch[stub:stub + again]
    if not (0 < stub and 0 < weights == again and comp[-12 - weights:-12] == w):
        sys.exit("the layout is not the expected one, or the two copies of the weights differ")
    start = len(comp) - 12 - weights - order - hints
    return {"program": arch[:stub], "program of the compressor": comp[:start], "hints and order": comp[start:start + hints + order], "weights": w,
            "coded text": arch[stub + again:-8], "comp9 + archive9": comp + arch}


def other(folder):
    """The published files of one entry, whole, and which entry it is."""
    files = {n: (Path(folder) / n).read_bytes() for n in ("archive9", "comp9") if (Path(folder) / n).exists()}
    digests = {n: hashlib.sha256(d).hexdigest() for n, d in files.items()}
    for entry, known in OTHERS.items():
        if digests == known:
            return entry, files
    sys.exit(f"{folder} does not hold the published files of an entry we know")


def random_bytes(n, seed="control"):
    """Bytes that no family below can have made: SHA-256 of a counter."""
    out = bytearray()
    i = 0
    while len(out) < n:
        out += hashlib.sha256(f"{seed} {i}".encode()).digest()
        i += 1
    return bytes(out[:n])


# ---------------------------------------------------------------- compressors

def external(command, data, work, unpack):
    a, b, c = work / "in", work / "out", work / "back"
    a.write_bytes(data)
    subprocess.run([x.format(a=a, b=b) for x in command], check=True, capture_output=True, cwd=work)
    subprocess.run([x.format(b=b, c=c) for x in unpack], check=True, capture_output=True, cwd=work)
    if c.read_bytes() != data:
        raise ValueError("round trip failed")
    return b.stat().st_size


def as_table(data, columns=8):
    """The bytes as decimal numbers, `columns` to a line: what the number model reads."""
    v = np.frombuffer(data[:len(data) // columns * columns], np.uint8).reshape(-1, columns)
    return "".join(",".join(map(str, r)) + "\n" for r in v.tolist()).encode()


def size(tool, data):
    import brotli
    import zstandard
    with TemporaryDirectory() as td:
        work = Path(td)
        if tool == "xz -9e":
            z = lzma.compress(data, preset=9 | lzma.PRESET_EXTREME)
            ok = lzma.decompress(z) == data
        elif tool == "zstd -19 --long=27":
            p = zstandard.ZstdCompressionParameters.from_level(19, window_log=27, enable_ldm=True)
            z = zstandard.ZstdCompressor(compression_params=p).compress(data)
            ok = zstandard.ZstdDecompressor(max_window_size=1 << 27).decompress(z, max_output_size=len(data)) == data
        elif tool == "bzip2 -9":
            z = bz2.compress(data, 9)
            ok = bz2.decompress(z) == data
        elif tool == "brotli -q 11":
            z = brotli.compress(data, quality=11, lgwin=24)
            ok = brotli.decompress(z) == data
        elif tool == "PPMd (7z, order 16)":
            return external(["7z", "a", "-t7z", "-m0=PPMd:o=16:mem=256m", "-mx=9", "{b}.7z", "{a}"], data, work,
                            ["sh", "-c", "7z e -so {b}.7z > {c} && mv {b}.7z {b}"])
        elif tool == "CM3":
            return M.archive(data, M.size_class(len(data)), work, M.PLAIN)
        elif tool in ("paq8px -6", "paq8px + numbers"):
            binary = Path(os.environ["PAQ8PX" if tool == "paq8px -6" else "PAQ8PX_NUMBERS"]).resolve()
            return external([str(binary), "-6", "{a}", "{b}"], data, work, [str(binary), "-d", "{b}", "{c}"])
        elif tool in TABLE:                               # the arms of experiments/numbers.py, for bytes written as a table
            return N.size(TABLE[tool], data)
        else:
            raise ValueError(tool)
        if not ok:
            raise ValueError("round trip failed")
        return len(z)


def job(part, tool, data, note):
    try:
        row = {"size": size(tool, data)}
    except Exception as e:
        row = {"error": f"{type(e).__name__}: {e}"[:200]}
    return {"part": part, "tool": tool, "bytes": len(data), **row, **note}


AS_TABLE = ("xz -9e", "CM3", *TABLE)
PAQ_TABLE = ("paq8px -6", "paq8px + numbers")             # on the table made from the coded text only


def tools(folder, out, workers=3):
    p = parts(folder)
    general = ["xz -9e", "zstd -19 --long=27", "bzip2 -9", "brotli -q 11", "PPMd (7z, order 16)", "CM3"]
    jobs = [(name, t, p[name], {}) for name in ("program", "program of the compressor", "hints and order", "weights", "coded text") for t in general[:-1]]
    jobs += [(name, "CM3", p[name], {}) for name in ("program", "program of the compressor", "hints and order", "weights")]
    jobs.append(("coded text", "CM3", p["coded text"][:8 * MIB], {"piece": "first 8 MiB"}))
    jobs += [("comp9 + archive9", t, p["comp9 + archive9"], {}) for t in ("xz -9e", "zstd -19 --long=27")]
    control = random_bytes(MIB)
    quarter = MIB // 4                                    # paq8px needs an hour of processor time for a MiB of such bytes
    for name, d in (("program", p["program"]), ("program of the compressor", p["program of the compressor"]), ("hints and order", p["hints and order"]), ("weights", p["weights"]), ("coded text", p["coded text"]),
                    ("random bytes", control)):
        for label, at in (("first", 0), ("middle", (len(d) - quarter) // 2), ("last", len(d) - quarter))[:3 if name == "coded text" else 1]:
            jobs.append((name, "paq8px -6", d[max(at, 0):max(at, 0) + quarter], {"piece": label}))
    # the bytes written as decimal numbers in a table of eight columns, for the number model and the formula search of the papers: the file gets
    # larger first, and the question is whether it then gets smaller than the bytes it was made from
    for name, d in (("weights", p["weights"]), ("coded text", p["coded text"]), ("random bytes", control)):
        t = as_table(d[:quarter])
        jobs += [(name, tool, t, {"as": "table of numbers", "of bytes": quarter}) for tool in AS_TABLE + PAQ_TABLE * (name == "coded text")]
    jobs += [("random bytes", t, control, {}) for t in general]
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    key = lambda r: (r["part"], r["tool"], r.get("piece"), r.get("as"))  # noqa: E731
    done = {key(r) for r in map(json.loads, out.open())} if out.exists() else set()
    jobs = [j for j in jobs if (j[0], j[1], j[3].get("piece"), j[3].get("as")) not in done]
    with ProcessPoolExecutor(int(workers)) as ex, out.open("a") as o:
        for f in as_completed([ex.submit(job, *j) for j in sorted(jobs, key=lambda j: -len(j[2]))]):
            print(json.dumps(f.result()), file=o, flush=True)


def others_tools(out, workers, folders):
    """The tools of `tools` on the whole files of other entries: nothing is known here about where their parts begin."""
    general = ["xz -9e", "zstd -19 --long=27", "bzip2 -9", "brotli -q 11", "PPMd (7z, order 16)"]
    quarter, jobs = MIB // 4, []
    for entry, f in map(other, folders):
        if entry == "cmix-max-flex 1.2":
            continue                                      # done part by part
        e, arch = {"entry": entry}, f["archive9"]
        middle = (len(arch) - 8 * MIB) // 2
        jobs += [("archive9", t, arch, e) for t in general]
        jobs.append(("archive9", "CM3", arch[middle:middle + 8 * MIB], {**e, "piece": "middle 8 MiB"}))
        for label, at in (("first", 0), ("middle", (len(arch) - quarter) // 2), ("last", len(arch) - quarter)):
            jobs.append(("archive9", "paq8px -6", arch[at:at + quarter], {**e, "piece": label}))
        at = (len(arch) - quarter) // 2                   # the same quarter of a MiB from the middle, written as a table of numbers
        jobs += [("archive9", tool, as_table(arch[at:at + quarter]), {**e, "as": "table of numbers", "of bytes": quarter}) for tool in AS_TABLE + PAQ_TABLE]
        if "comp9" in f:
            jobs += [("comp9", t, f["comp9"], e) for t in general + ["CM3"]]
            jobs.append(("comp9", "paq8px -6", f["comp9"][:quarter], {**e, "piece": "first"}))
            jobs += [("comp9 + archive9", t, f["comp9"] + arch, e) for t in ("xz -9e", "zstd -19 --long=27")]
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    key = lambda r: (r["entry"], r["part"], r["tool"], r.get("piece"), r.get("as"))  # noqa: E731
    done = {key(r) for r in map(json.loads, out.open())} if out.exists() else set()
    jobs = [j for j in jobs if key({"part": j[0], "tool": j[1], **j[3]}) not in done]
    with ProcessPoolExecutor(int(workers)) as ex, out.open("a") as o:
        for f in as_completed([ex.submit(job, *j) for j in sorted(jobs, key=lambda j: -len(j[2]))]):
            print(json.dumps(f.result()), file=o, flush=True)


# ---------------------------------------------------------------- searches

BITS = WINDOW * 8
LENGTH = math.log2(BITS)                                  # bits to write a length up to the window


def windows(data, k=None):
    """k windows at even distances, or all the windows that tile the data."""
    step = (len(data) - WINDOW) // (k - 1) if k else WINDOW
    return [data[i:i + WINDOW] for i in range(0, len(data) - WINDOW + 1, step)][:k]


def common_bits(a, b):
    """Length in bits of the common beginning of two byte strings."""
    n = 0
    for x, y in zip(a, b):
        if x != y:
            return n + 8 - (x ^ y).bit_length()
        n += 8
    return n


def xorshift(x):
    x ^= (x << np.uint32(13))
    x ^= (x >> np.uint32(17))
    x ^= (x << np.uint32(5))
    return x


def stream_of_seed(seed, n=WINDOW):
    x, out = np.array([seed], np.uint32), bytearray()
    while len(out) < n:
        x = xorshift(x)
        out += x.astype("<u4").tobytes()
    return bytes(out[:n])


def seed_of(first):
    """The seed whose first output is `first`: each of the three steps of the generator can be undone."""
    def undo(y, shift, left):
        x = y
        for _ in range(32 // shift + 1):
            x = y ^ ((x << shift) & 0xFFFFFFFF if left else x >> shift)
        return x
    return undo(undo(undo(first, 5, True), 17, False), 13, True)


def search_seeds(wins):
    """Bits of each window that its best seed reproduces. The generator maps seeds to first outputs one to one, so exactly one seed gives the first
    32 bits of a window, and any other seed gives fewer bits than it costs: the search over all seeds reduces to that one seed for each window."""
    out = []
    for w in wins:
        first = int.from_bytes(w[:4], "little")
        out.append(common_bits(w, stream_of_seed(seed_of(first))) if first else 0)
    return out


def root_bits(n, bits=BITS):
    """The first binary digits of sqrt(n) behind the point."""
    return (math.isqrt(n << (2 * bits)) & ((1 << bits) - 1)).to_bytes(bits // 8, "big")


def search_roots(wins, limit=1 << 24):
    """Bits of each window that the digits of the best square root reproduce; a root is looked at closely when its first 24 bits fit."""
    table = {}
    for i, w in enumerate(wins):
        table.setdefault(w[:3], []).append(i)
    best = [0] * len(wins)
    mask = (1 << 64) - 1
    for n in range(2, limit):
        r = math.isqrt(n << 128)
        head = (r & mask).to_bytes(8, "big")
        if head[:3] in table and r * r != n << 128:       # a square has no digits
            for i in table[head[:3]]:
                best[i] = max(best[i], common_bits(wins[i], head if wins[i][:8] != head else root_bits(n)))
    return best


def linear_complexity(w):
    """Berlekamp-Massey over GF(2) on the bits of w. Polynomials and the bits seen so far (newest lowest) are integers."""
    x, n_bits = int.from_bytes(w, "big"), len(w) * 8
    c, b, length, m, seen = 1, 1, 0, -1, 0
    for n in range(n_bits):
        seen = seen << 1 | (x >> (n_bits - 1 - n) & 1)
        if (c & seen).bit_count() & 1:
            old = c
            c ^= b << (n - m)
            if 2 * length <= n:
                length, m, b = n + 1 - length, n, old
    return length


def search_recurrence(wins):
    """Bits saved by the shortest linear recurrence that makes the whole window: it is written with its length, L taps and L first values."""
    return [BITS - 2 * linear_complexity(w) - LENGTH for w in wins]


def search_fraction(wins):
    """Bits saved by the best fraction p/q: the binary digits of p/q reproduce the beginning of the window, and p and q are written with the
    length of q and twice that many bits. Every best approximation is tried, through the continued fraction of the window read as a number.
    A fraction that agrees with x in m bits is within 2^-m of x, and a convergent is farther than 1 / (2 q q') from x, where q' is the next
    denominator; so m is below the bits of q and q' together plus one, and the digits are computed only where that bound allows a new best."""
    out = []
    for w in wins:
        x, best = int.from_bytes(w, "big"), -BITS
        p0, q0, p1, q1, num, den = 0, 1, 1, 0, x, 1 << BITS
        while den and q1.bit_length() <= BITS // 2:
            a = num // den
            num, den = den, num - a * den
            p0, q0, p1, q1 = p1, q1, a * p1 + p0, a * q1 + q0       # p0 / q0 is the convergent to judge, q1 the next denominator
            cost = 2 * q0.bit_length() + LENGTH
            if 0 < p0 < q0 and q1.bit_length() + q0.bit_length() + 1 - cost > best:
                best = max(best, BITS - (((p0 << BITS) // q0) ^ x).bit_length() - cost)
        out.append(best)
    return out


def kth_root(n, k):
    """The largest r with r^k <= n."""
    if n < 2:
        return n
    r = 1 << -(-n.bit_length() // k)
    while True:
        s = ((k - 1) * r + n // r ** (k - 1)) // k
        if s >= r:
            return r
        r = s


def power_saving(n, bits, most=16):
    """Bits saved by writing n, a number of `bits` bits, as r^k + d with the best k: r and d are written with their lengths, k with 4 bits."""
    best = -bits
    for k in range(2, most + 1):
        r = kth_root(n, k)
        d = n - r ** k
        best = max(best, bits - r.bit_length() - d.bit_length() - 2 * math.log2(bits) - 4)
    return best


def search_power(wins):
    return [power_saving(int.from_bytes(w, "big") | 1 << BITS, BITS) for w in wins]   # a leading one keeps the zeros at the front


def planted():
    """One window made by a member of each family."""
    bits = [1, 0, 1, 1, 0, 0, 1, 0] * 8
    for _ in range(BITS - 64):
        bits.append(bits[-64] ^ bits[-63] ^ bits[-61] ^ bits[-60])
    p, q = 0x1234567890ABCDEF, 0xFEDCBA9876543211
    r = int.from_bytes(random_bytes(WINDOW // 4, "root"), "big") >> 3 | 1 << (BITS // 4)   # r^4 has BITS + 1 bits: the leading one and a window
    return {"seeds": stream_of_seed(0x5EED1234), "roots": root_bits(7654321), "recurrence": int("".join(map(str, bits)), 2).to_bytes(WINDOW, "big"),
            "fraction": ((p << BITS) // q).to_bytes(WINDOW, "big"), "power": ((r ** 4 + 12345) & ((1 << BITS) - 1)).to_bytes(WINDOW, "big")}


def statistics(data):
    """Plain statistics of the bytes; z is the distance from what uniform bytes give, in standard deviations."""
    v = np.frombuffer(data, np.uint8)
    n = len(v)
    c = np.bincount(v, minlength=256).astype(float)
    h0 = float(-(c[c > 0] / n * np.log2(c[c > 0] / n)).sum())
    chi = float(((c - n / 256) ** 2 / (n / 256)).sum())
    pair = np.bincount(v[:-1].astype(np.int32) * 256 + v[1:], minlength=65536).astype(float)
    chi2 = float(((pair - (n - 1) / 65536) ** 2 / ((n - 1) / 65536)).sum())
    ones = int(np.unpackbits(v).sum())
    return {"bytes": n, "entropy of a byte": round(h0, 7), "expected": round(8 - 255 / (2 * n * math.log(2)), 7),
            "chi-square of bytes, z": round((chi - 255) / math.sqrt(2 * 255), 2), "chi-square of pairs, z": round((chi2 - 65535) / math.sqrt(2 * 65535), 2),
            "share of one bits, z": round((2 * ones - 8 * n) / math.sqrt(8 * n), 2)}


FAMILIES = {"seeds": (search_seeds, 32.0), "roots": (search_roots, 24.0), "recurrence": (search_recurrence, None), "fraction": (search_fraction, None),
            "power": (search_power, None)}


def search(folder, out, workers=4):
    p = parts(folder)
    targets = {name: windows(p[name]) for name in ("coded text", "weights", "program")}
    targets["random bytes"] = windows(random_bytes(len(p["coded text"]), "search"))
    wins = [w for v in targets.values() for w in v]
    owner = [name for name, v in targets.items() for _ in v]
    plant = planted()
    result = {"window bits": BITS, "windows": {n: len(v) for n, v in targets.items()},
              "statistics": {n: statistics(p[n] if n in p else b"".join(v)) for n, v in targets.items()}, "families": {}}
    whole = int.from_bytes(p["program"], "big") | 1 << (8 * len(p["program"]))
    result["whole program as a number"] = {"bits": 8 * len(p["program"]), "saving as r^k + d, k up to 5": round(power_saving(whole, 8 * len(p["program"]), 5), 1)}
    with ProcessPoolExecutor(int(workers)) as ex:
        for family, (find, cost) in FAMILIES.items():
            if family == "roots":                         # one pass over the roots for all windows
                got = find(wins + [plant[family]])
            else:
                pieces = [wins[i:i + 2000] for i in range(0, len(wins), 2000)] + [[plant[family]]]
                got = [g for piece in ex.map(find, pieces) for g in piece]
            row = {}
            for name, v in targets.items():
                mine = [g for g, o in zip(got, owner) if o == name]
                index = math.log2(len(v))                 # which window it is
                if cost is not None:                      # the search returns the bits reproduced; the rule costs `cost` bits
                    row[name] = {"reproduced": max(mine), "to name": round(cost + index, 1), "saving": round(max(mine) - cost - index, 1)}
                else:                                     # the search returns the saving before the index of the window
                    row[name] = {"best": round(max(mine), 1), "to name": round(index, 1), "saving": round(max(mine) - index, 1),
                                 "mean": round(sum(mine) / len(mine), 2)}
                counts = {}
                for g in mine:
                    counts[round(g)] = counts.get(round(g), 0) + 1
                row[name]["windows by value"] = dict(sorted(counts.items()))
            row["planted"] = {"reproduced": got[-1], "to name": cost, "saving": got[-1] - cost} if cost is not None else {"saving": round(got[-1], 1)}
            result["families"][family] = row
            Path(out).parent.mkdir(parents=True, exist_ok=True)
            Path(out).write_text(json.dumps(result, indent=1) + "\n")
            print(family, json.dumps({k: {a: b for a, b in v.items() if a != "windows by value"} for k, v in row.items()}), flush=True)


def number_saving(data, most=5):
    """Bits saved by writing a whole file, read as one number behind a leading one, as r^k + d with the best k up to `most`. With gmpy2 where
    it is installed: Python alone would need days for a root of 700 million bits. Both ways give the same whole numbers."""
    bits = 8 * len(data)
    n = int.from_bytes(data, "big") | 1 << bits
    try:
        from gmpy2 import iroot, mpz
    except ImportError:
        return power_saving(n, bits, most)
    n, best = mpz(n), -bits
    for k in range(2, most + 1):
        r = iroot(n, k)[0]
        d = n - r ** k
        best = max(best, bits - int(r.bit_length()) - int(d.bit_length()) - 2 * math.log2(bits) - 4)
    return best


def planted_number(size):
    """As many bytes as `size` that are a fourth power plus a small number, behind the leading one."""
    from gmpy2 import mpz
    bits = 8 * size
    r = mpz(int.from_bytes(random_bytes(size // 4, "root of the whole"), "big") >> 3 | 1 << (bits // 4))
    return int((r ** 4 + 12345) & ((mpz(1) << bits) - 1)).to_bytes(size, "big")


def others_search(out, workers, folders):
    """The searches of `search` on every window of the archives of other entries, and every published file as one number."""
    files = dict(map(other, folders))
    result = {"window bits": BITS, "whole files as numbers": {}, "windows": {}, "statistics": {}, "families": {}}
    for entry, f in files.items():
        for name, data in f.items():
            result["whole files as numbers"][f"{entry}, {name}"] = {"bits": 8 * len(data), "saving as r^k + d, k up to 5": round(number_saving(data), 1)}
    size = max(len(f["archive9"]) for f in files.values())
    for label, data in (("random bytes", random_bytes(size, "number")), ("planted", planted_number(size))):
        result["whole files as numbers"][label] = {"bits": 8 * size, "saving as r^k + d, k up to 5": round(number_saving(data), 1)}
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result["whole files as numbers"]), flush=True)
    targets = {entry: windows(f["archive9"]) for entry, f in files.items() if entry != "cmix-max-flex 1.2"}   # that one was searched part by part
    wins = [w for v in targets.values() for w in v]
    owner = [name for name, v in targets.items() for _ in v]
    plant = planted()
    result["windows"] = {n: len(v) for n, v in targets.items()}
    result["statistics"] = {n: statistics(files[n]["archive9"]) for n in targets}
    with ProcessPoolExecutor(int(workers)) as ex:
        for family, (find, cost) in FAMILIES.items():
            if family == "roots":                         # one pass over the roots for all windows
                got = find(wins + [plant[family]])
            else:
                pieces = [wins[i:i + 2000] for i in range(0, len(wins), 2000)] + [[plant[family]]]
                got = [g for piece in ex.map(find, pieces) for g in piece]
            row = {}
            for name, v in targets.items():
                mine = [g for g, o in zip(got, owner) if o == name]
                index = math.log2(len(v))                 # which window it is
                if cost is not None:
                    row[name] = {"reproduced": max(mine), "to name": round(cost + index, 1), "saving": round(max(mine) - cost - index, 1)}
                else:
                    row[name] = {"best": round(max(mine), 1), "to name": round(index, 1), "saving": round(max(mine) - index, 1),
                                 "mean": round(sum(mine) / len(mine), 2)}
                at = mine.index(max(mine))                # where the best window begins, and what the best of all other windows saves
                rest = max(mine[:at] + mine[at + 1:]) - (cost or 0) - index
                row[name].update({"at byte": at * WINDOW, "saving of the next best": round(rest, 1)})
            row["planted"] = {"reproduced": got[-1], "to name": cost, "saving": got[-1] - cost} if cost is not None else {"saving": round(got[-1], 1)}
            result["families"][family] = row
            Path(out).write_text(json.dumps(result, indent=1) + "\n")
            print(family, json.dumps(row), flush=True)


if __name__ == "__main__":
    a = sys.argv
    if a[1:2] == ["tools"] and len(a) in (4, 5):
        tools(a[2], a[3], *a[4:])
    elif a[1:2] == ["search"] and len(a) in (4, 5):
        search(a[2], a[3], *a[4:])
    elif a[1:2] == ["others-tools"] and len(a) > 4:
        others_tools(a[2], a[3], a[4:])
    elif a[1:2] == ["others-search"] and len(a) > 4:
        others_search(a[2], a[3], a[4:])
    else:
        sys.exit(__doc__)
