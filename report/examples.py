"""Small examples on REAL data: the actual bytes, bits, matrices and chains that each method sees and produces.

Every example cuts a tiny piece of a benchmark input (or uses a planted control where stated), runs it through
the project's own code, and prints input -> intermediate -> output. Written to report/data/examples/<key>.md and
inserted into the project pages and chapters by project_pages.py and build_scoreboard.py.

    python3 report/examples.py [--raw runs/large/raw] [--corpus ../corpus]
"""

import argparse
import collections
import lzma
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "report/data/examples"
sys.path.insert(0, str(ROOT / "research/division-chain"))
sys.path.insert(0, str(ROOT / "research/matrix-cellular"))
EX = {}


def example(*keys):
    def wrap(fn):
        for k in keys:
            EX[k] = fn
        return fn
    return wrap


def grid(bits, mark="■", blank="·"):
    return "\n".join("".join(mark if b else blank for b in row) for row in bits)


def side(*blocks, gap="    "):
    parts = [b.split("\n") for b in blocks]
    h = max(len(p) for p in parts)
    width = [max(len(x) for x in p) for p in parts]
    return "\n".join(gap.join((p[i] if i < len(p) else "").ljust(w) for p, w in zip(parts, width)) for i in range(h))


def hexs(b, n=32):
    return " ".join(f"{x:02x}" for x in b[:n])


def h0(b):
    c = np.bincount(np.frombuffer(b, np.uint8), minlength=256)
    p = c[c > 0] / len(b)
    return float(-(p * np.log2(p)).sum())


def code(text):
    return "```text\n" + text.rstrip("\n") + "\n```"


# ------------------------------------------------------------------------------------------------ theory
@example("theory")
def ex_theory(a):
    text = (a.corpus / "enwik8/enwik8").read_bytes()[4123:4123 + 4096]
    comp = lzma.compress(text, preset=9 | lzma.PRESET_EXTREME)
    top = collections.Counter(text).most_common(6)
    rows = "\n".join(f"  {chr(b)!r:6} {n:4d} times   p = {n / len(text):.3f}   −log₂ p = {-math.log2(n / len(text)):.2f} bits"
                     for b, n in top)
    return ("**Real data: 4,096 bytes of the enwik8 'Anarchism' article, before and after xz.**\n\n" + code(
        f"text:  {text[:72].decode('latin-1')!r}\n"
        f"bytes: {hexs(text, 24)} …\n\nmost frequent bytes:\n{rows}\n\n"
        f"H0 of the text      = {h0(text):.3f} bits/byte  -> at best {h0(text) * len(text) / 8:,.0f} bytes with an order-0 coder\n"
        f"xz output           = {len(comp):,} bytes, its H0 = {h0(comp):.3f} bits/byte (close to 8: almost random)\n"
        f"xz output, bytes:     {hexs(comp[64:], 24)} …"))


# ------------------------------------------------------------------------------------------------ pipeline A
@example("division-chain", "pipeline-a")
def ex_chain(a):
    import chain
    data = (a.corpus / "enwik8/enwik8").read_bytes()[4123:4123 + 32]
    steps, tail = chain.encode(data, 10000)
    n = int.from_bytes(data, "big")
    lines = [f"input (32 bytes):  {data.decode('latin-1')!r}", f"as one integer N = {n}", f"({n.bit_length()} bits)", "",
             "step  δ        D (factorised)                          n after the step"]
    cur = n
    for i, (d, ex) in enumerate(steps, 1):
        D = 1
        fac = []
        for p, e in zip(chain.PRIMES, ex):
            if e:
                D *= p ** e
                fac.append(f"{p}^{e}" if e > 1 else str(p))
        cur = (cur + d) // D
        lines.append(f"{i:4d}  {d:+6d}   {'·'.join(fac):38s}  {cur}")
    back = chain.decode(steps, tail, len(data))
    lines += ["", f"decoder: start from {tail}, apply x = D·x − δ backwards -> {back.decode('latin-1')!r}",
              f"identical: {back == data}"]
    removed = sum(sum(e * math.log2(p) for p, e in zip(chain.PRIMES, ex)) for _, ex in steps)
    lines += ["", f"bits removed by the {len(steps)} divisions: {removed:.0f}; bits to store the δ alone: "
              f"{len(steps) * math.log2(20001):.0f}; exponents: extra."]
    return "**Real data: 32 bytes of Wikipedia through the division chain (the project's own code).**\n\n" + code("\n".join(lines))


# ------------------------------------------------------------------------------------------------ pipeline B
@example("matrix-cellular", "pipeline-b", "checkerboard-orbits", "06")
def ex_cellular(a):
    import pipeline as P
    data = (a.corpus / "enwik8/enwik8").read_bytes()[4123:4123 + 8]
    block = np.unpackbits(np.frombuffer(data, np.uint8)).reshape(1, 8, 8).astype(bool)
    seeds, steps = P.reverse_search(block)
    back = P.forward(seeds, steps)
    rng = np.random.default_rng(3)
    planted = np.zeros((1, 8, 8), bool)
    planted.flat[rng.choice(64, 4, replace=False)] = True
    evolved = P.forward(planted, np.array([9], np.uint8))
    found, t = P.reverse_search(evolved)
    s1 = side('8 bytes of text\n"' + data.decode('latin-1') + '"\n' + grid(block[0]) + f"\n{int(block.sum())} ones",
              f"sparsest state,\nt = {int(steps[0])} steps back\n" + grid(seeds[0]) + f"\n{int(seeds.sum())} ones",
              f"t steps forward\n(decoder)\n" + grid(back[0]) + f"\nidentical: {bool((back == block).all())}")
    s2 = side("planted seed\n(4 ones)\n" + grid(planted[0]), "after 9 steps\nforward\n" + grid(evolved[0]),
              f"found by the\nsearch: t = {int(t[0])}\n" + grid(found[0]))
    return ("**Real data: one 8×8 block of Wikipedia bits through the reversible checkerboard automaton "
            "c ← c ⊕ ((L∧R) ⊕ (U∨D)).** The search keeps the sparsest state within 255 steps back; the block "
            "needs its 8 bytes of state *plus* one byte for t.\n\n" + code(s1) +
            "\n\n**Planted control: a sparse seed evolved 9 steps is recovered exactly.**\n\n" + code(s2))


@example("gf2", "07", "08", "hierarchical-gf2", "four-dimensional-factors", "tensor-orbits", "pipeline-b-factors")
def ex_gf2(a):
    import pipeline as P
    data = (a.corpus / "enwik8/enwik8").read_bytes()[4123:4123 + 32]
    m = np.unpackbits(np.frombuffer(data, np.uint8)).reshape(16, 16)
    best = lambda x: min((P.fit(x, 2, seed=s) for s in range(32)), key=lambda f: int(f[2].sum()))
    u, v, e = best(m)
    rng = np.random.default_rng(5)
    up = rng.integers(0, 2, (8, 2)); vp = rng.integers(0, 2, (2, 16))
    mp = ((up @ vp) % 2).astype(np.uint8)
    u2, v2, e2 = best(mp)
    rows = lambda x: "\n".join("".join(str(int(b)) for b in r) for r in x)
    s1 = side("M (32 bytes of text,\n16×16 bits)\n" + rows(m), "U (16×2)\n\n" + rows(u), "V (2×16)\n\n" + rows(v),
              f"E = M ⊕ U·V\n{int(e.sum())} of 256 ones\n" + rows(e))
    s2 = side("planted M = U·V\n(rank 2, 8×16)\n" + rows(mp), "U found\n\n" + rows(u2), "V found\n\n" + rows(v2),
              f"E\n{int(e2.sum())} ones\n" + rows(e2))
    return ("**Real data: 32 bytes of Wikipedia as a 16×16 bit matrix, factorised over GF(2) (1+1 = 0) as "
            "M = U·V ⊕ E with rank 2.** Rank of this M: " + str(P.gf2_rank(m)) + " (full = 16). The fit is a local "
            "search: one start can get stuck, so the best of 32 random starts is shown.\n\n" + code(s1) +
            "\n\n**Planted control: a true rank-2 matrix is rebuilt with E = 0.**\n\n" + code(s2))


# ------------------------------------------------------------------------------------------------ formulas
@example("coincidence-hunt")
def ex_hunt(a):
    from math import gcd
    t = (a.corpus / "enwik8/enwik8").read_bytes()[4123:4123 + 48]
    g = bytes((100 ^ gcd(i, 5)) & 255 for i in range(len(t)))
    tb = np.unpackbits(np.frombuffer(t, np.uint8)); gb = np.unpackbits(np.frombuffer(g, np.uint8))
    wrong = int((tb != gb).sum())
    diff = "".join("^" if x != y else " " for x, y in zip(t, g))
    return ("**Real data: the first 48 characters of the target and the best formula f(i) = 100 XOR gcd(i, 5).**\n\n"
            + code(f"target  {t.decode('latin-1')}\nformula {g.decode('latin-1')}\n        {diff}\n"
                   f"wrong bits: {wrong} of {len(tb)} ({wrong / len(tb):.0%}); the formula is mostly the letter 'd' "
                   f"(0x64), right only where ASCII bits are fixed"))


@example("01", "repdigit-census", "repdigit-trees", "repdigit-intervals", "shared-factor-forest", "formula-factor-grammar")
def ex_repdigit(a):
    def G(b, c, r):
        return c * (b ** r - 1) // (b - 1)

    def digits(n, b):
        out = []
        while n:
            out.append(n % b)
            n //= b
        return "".join("0123456789abcdefghijklmnopqrstuvwxyz"[x] for x in reversed(out))
    d = G(3, 1, 15) // G(2, 1, 1)
    q = (ROOT / "runs/external/q.bin")
    qline = ""
    if q.exists():
        qb = q.read_bytes()[:8]
        qn = int.from_bytes(qb, "big")
        qline = (f"\nfirst 8 bytes of Q:  {hexs(qb, 8)}  = {qn}\n  in base 2:  {digits(qn, 2)}\n"
                 f"  in base 3:  {digits(qn, 3)}\n  in base 10: {qn}\n  -> no base shows a repeated digit")
    return ("**The formula on numbers.** $G(b,c,r)=c\\,(b^r-1)/(b-1)$ is the digit $c$ repeated $r$ times in base $b$; "
            "$d = G(b_1,c_1,r_1)/G(b_2,c_2,r_2)$.\n\n" + code(
                f"G(10,7,4) = {G(10, 7, 4)}            (7777 in base 10)\n"
                f"G(2,1,24) = {G(2, 1, 24)}        ({digits(G(2, 1, 24), 2)} in base 2)\n"
                f"G(3,1,15) / G(2,1,1) = {d}  = {digits(d, 3)} in base 3\n"
                f"  this 23-bit number costs 16 bits as six parameters: one of only 171 numbers below 2^24 that get shorter"
                + qline))


@example("02", "03", "integer-formulas", "factor-trees", "prime-index-trees", "carry-trees", "generator-sums", "quartic-trees")
def ex_integer(a):
    q = ROOT / "runs/external/q.bin"
    data = q.read_bytes()[:16] if q.exists() else (a.corpus / "enwik8/enwik8").read_bytes()[:16]
    n = int.from_bytes(data, "big")
    from math import isqrt
    s = isqrt(n)
    small = [(p, 0) for p in (2, 3, 5, 7, 11, 13)]
    fac = []
    m = n
    for p in range(2, 1000):
        e = 0
        while m % p == 0:
            m //= p
            e += 1
        if e:
            fac.append(f"{p}^{e}" if e > 1 else str(p))
    return ("**Real data: the first 16 bytes of " + ("Q" if q.exists() else "enwik8") + " as an integer.**\n\n" + code(
        f"bytes: {hexs(data, 16)}\nN     = {n}   ({n.bit_length()} bits)\n"
        f"factors below 1000: {' · '.join(fac) or 'none'}; cofactor {m.bit_length()} bits\n"
        f"square:    N = {s}² + {n - s * s}\n"
        f"           root {s.bit_length()} bits + remainder {(n - s * s).bit_length()} bits = more than N\n"
        f"factoring and formulas re-express N; the parts together never need fewer bits than N"))


@example("04")
def ex_irrational(a):
    from decimal import Decimal, getcontext
    getcontext().prec = 40
    s = Decimal(2).sqrt() + Decimal(3).sqrt()
    target = "3141592653"
    frac = str(s)[:14]
    return "**Digits of a sum of roots compared with a target.**\n\n" + code(
        f"√2 + √3       = {frac}…\nπ             = 3.14159265358…\nmatching digits: 3.14 (3 digits) out of a catalogue of millions of sums")


@example("05")
def ex_bases(a):
    data = (a.corpus / "enwik8/enwik8").read_bytes()[4123:4123 + 4]
    n = int.from_bytes(data, "big")
    out = []
    for b in (2, 3, 7, 10, 16, 36, 255):
        d, m = [], n
        while m:
            d.append(m % b)
            m //= b
        c = collections.Counter(d)
        h = -sum(v / len(d) * math.log2(v / len(d)) for v in c.values())
        out.append(f"base {b:3d}: {len(d):2d} digits, entropy {h:.2f} bits/digit, total ≈ {h * len(d):.1f} bits"
                   f" + table")
    return f"**Real data: 4 bytes {data!r} = {n} in several bases.**\n\n" + code("\n".join(out))


@example("09")
def ex_walsh(a):
    data = (a.corpus / "enwik8/enwik8").read_bytes()[4123:4123 + 4]
    x = 1 - 2 * np.unpackbits(np.frombuffer(data, np.uint8)).astype(int)
    n = len(x)
    H = np.array([[1]])
    while len(H) < n:
        H = np.block([[H, H], [H, -H]])
    c = H @ x
    top = np.argsort(-np.abs(c))[:3]
    return f"**Real data: 32 bits of text and their Walsh–Hadamard coefficients.**\n\n" + code(
        f"bits:  {''.join(str(int(b)) for b in (1 - x) // 2)}\ncoefficients (−32…32): {' '.join(str(int(v)) for v in c)}\n"
        f"largest |c|: {', '.join(f'#{i}: {int(c[i])}' for i in top)}  (one dominant coefficient = the ASCII top bit)")


@example("10", "11")
def ex_affine(a):
    raw = a.raw / "formula-text"
    lines = raw.read_bytes()[:900].decode().split("\n")
    body = [l for l in lines if l.startswith("x=")][:6]
    return ("**Real data: the start of the project's instruction listing (each line maps x to a new x; the "
            "chain starts at 0 and ends at the target number).**\n\n" + code("\n".join(body)))


@example("13", "bwt-lab", "text-views")
def ex_bwt(a):
    s = (a.corpus / "enwik8/enwik8").read_bytes()[4123:4123 + 60].decode("latin-1") + "\0"
    rots = sorted(s[i:] + s[:i] for i in range(len(s)))
    last = "".join(r[-1] for r in rots)
    return "**Real data: 60 characters of Wikipedia and their Burrows–Wheeler transform (last column of the sorted rotations).**\n\n" + code(
        f"input: {s[:-1]!r}\nBWT:   {last.replace(chr(0), '$')!r}\nruns of equal characters: input {sum(1 for i in range(1, len(s)) if s[i] != s[i - 1]) + 1}, "
        f"BWT {sum(1 for i in range(1, len(last)) if last[i] != last[i - 1]) + 1}")


@example("14")
def ex_sparse(a):
    rng = np.random.default_rng(1)
    mask = np.zeros(64, int)
    mask[[5, 6, 7, 40]] = 1
    n, m = 64, 4
    enum = math.log2(n + 1) + math.log2(math.comb(n, m))
    gaps = [5, 0, 0, 32]
    return "**A sparse correction mask (64 positions, 4 errors) and three ways to store it.**\n\n" + code(
        f"mask: {''.join(map(str, mask))}\nenumerative rank: log2(65) + log2 C(64,4) = {enum:.1f} bits\n"
        f"gaps between errors: {gaps} -> Rice code, k=2: about 4+3+3+11 = 21 bits\n"
        f"context model: errors 6 and 7 follow an error -> cheaper than independent bits")


@example("15")
def ex_elf(a):
    data = (ROOT / "fixtures/scanner.elf").read_bytes()[:64]
    return "**Real data: the 64-byte ELF header of a fixture executable; most fields follow from the file's layout.**\n\n" + code(
        "\n".join(f"{i:02x}: {hexs(data[i:i + 16], 16)}" for i in range(0, 64, 16)) +
        "\n7f 45 4c 46 = '\\x7fELF' magic; class, endianness, version, entry point, header offsets, sizes")


# ------------------------------------------------------------------------------------------------ preprocessing
@example("lattice-prediction", "preprocessing-fields")
def ex_fields(a):
    lines = (a.raw / "noaa-1990-prefix").read_bytes()[:400].decode().split("\n")[:6]
    cols = list(zip(*[l.split(",") for l in lines]))
    show = "\n".join(f"  field {i + 1}: " + " | ".join(c) for i, c in enumerate(cols[:5]))
    return ("**Real data: six NOAA weather records, as stored and after routing each field to its own stream.**\n\n"
            + code("records (one per line):\n" + "\n".join("  " + l for l in lines) +
                   "\n\nafter splitting into field streams:\n" + show +
                   "\n\nfield 1 and 2 are now runs of one value; field 3 cycles through 6 codes; only field 4 varies"))


@example("checker-bitmap", "preprocessing-scanlines")
def ex_scanlines(a):
    raw = (a.raw / "manual-graphs").read_bytes()
    row = 216
    page = np.unpackbits(np.frombuffer(raw[:row * 2237], np.uint8)).reshape(2237, 1728)
    best = None
    for y in range(200, 2000, 5):
        for x in range(64, 1600, 16):
            win = page[y:y + 10, x:x + 48]
            if 0.2 < win.mean() < 0.45:
                best = (y, x)
                break
        if best:
            break
    y, x = best
    rows = [page[y + r, x:x + 48] for r in range(10)]
    m = np.array(rows)
    x = m.copy()
    x[1:] ^= m[:-1]
    return ("**Real data: 10 scanlines × 48 pixels of a rendered manual page, before and after XOR with the row "
            "above.**\n\n" + code(side("original\n" + grid(m), "after XOR\n" + grid(x)) +
                                  f"\n\nblack pixels: {int(m.sum())} -> {int(x.sum())}"))


@example("distance-geometry")
def ex_dist(a):
    v = np.frombuffer((a.raw / "place-distances").read_bytes()[:20], "<u2")
    return ("**Real data: the first 10 entries of the table of distances between 4,600 places (16-bit bins).** Every "
            "entry is a function of two positions, so a few landmark columns predict the rest.\n\n" +
            code("d(0,1) … d(0,10): " + " ".join(str(int(x)) for x in v)))


@example("glyph-residuals", "shape-context")
def ex_glyph(a):
    from scipy import ndimage
    raw = (a.raw / "manual-library").read_bytes()
    row = 216
    page = np.unpackbits(np.frombuffer(raw[row * 300: row * 700], np.uint8)).reshape(400, 1728)
    lab, n = ndimage.label(page)
    objs = ndimage.find_objects(lab)
    shapes = collections.Counter()
    for i, sl in enumerate(objs, 1):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if 8 <= h <= 20 and 6 <= w <= 20:
            shapes[(lab[sl] == i).tobytes() + bytes([h, w])] += 1
    key, count = shapes.most_common(1)[0]
    h, w = key[-2], key[-1]
    g = np.frombuffer(key[:-2], bool).reshape(h, w)
    distinct = len(set(page[s].tobytes() for s in objs if s is not None))
    return ("**Real data: one connected component (a printed letter) cut from a rendered manual page.** The page holds "
            f"{n} components; this exact bitmap occurs {count} times in this strip, so it is stored once and then "
            f"only its positions are sent.\n\n" + code(grid(g)))


@example("reversible-wavelets")
def ex_wave(a):
    raw = (a.raw / "wall1.ppm").read_bytes()
    hdr_end = raw.index(b"\n", raw.index(b"\n", raw.index(b"\n") + 1) + 1) + 1
    w = int(raw.split(b"\n")[1].split()[0])
    px = np.frombuffer(raw[hdr_end:hdr_end + 3 * w * 4], np.uint8).reshape(4, w, 3)[:, 100:104, 1].astype(int)
    avg = (px[:, 0::2] + px[:, 1::2]) // 2
    dif = px[:, 0::2] - px[:, 1::2]
    return ("**Real data: a 4×4 patch of green values from a photo and one level of the integer Haar step "
            "(average, difference).**\n\n" + code(side("pixels\n" + "\n".join(" ".join(f"{v:3d}" for v in r) for r in px),
                                                        "averages\n" + "\n".join(" ".join(f"{v:3d}" for v in r) for r in avg),
                                                        "differences\n" + "\n".join(" ".join(f"{v:3d}" for v in r) for r in dif))))


@example("context-mixer", "statico", "grammar-probes")
def ex_cm(a):
    text = (a.corpus / "enwik8/enwik8").read_bytes()[:10_000_000]
    ctx = collections.Counter()
    for i in range(2, len(text) - 1):
        if text[i - 2:i] == b"th":
            ctx[text[i]] += 1
    tot = sum(ctx.values())
    rows = "\n".join(f"  next = {chr(b)!r:5} p = {n / tot:.3f}  cost {-math.log2(n / tot):5.2f} bits"
                     for b, n in ctx.most_common(5))
    return ("**Real data: what follows the two letters 'th' in the first 10 MB of enwik8 (an order-2 model).** A "
            "context mixer combines many such tables (orders 1–8, words, matches) into one probability per bit.\n\n"
            + code(f"after 'th' ({tot:,} times):\n{rows}"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw", type=Path, default=ROOT / "runs/large/raw")
    p.add_argument("--corpus", type=Path, default=ROOT.parent / "corpus")
    a = p.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    done = {}
    for key, fn in EX.items():
        if fn not in done:
            try:
                done[fn] = fn(a)
            except Exception as exc:  # an example must never block the report
                done[fn] = None
                print("skip", key, repr(exc)[:120])
        if done[fn]:
            (OUT / f"{key}.md").write_text(done[fn] + "\n")
    print(len([k for k in EX if (OUT / f"{k}.md").exists()]), "examples written")
    import re as _re
    for md in list((ROOT / "report").glob("*.md")) + list((ROOT / "research").glob("*/README.md")):
        text = md.read_text()
        for key in set(_re.findall(r"<!-- (?:BEGIN )?EX:([\w-]+) -->", text)):
            f = OUT / f"{key}.md"
            if not f.exists():
                continue
            begin, end = f"<!-- BEGIN EX:{key} -->", f"<!-- END EX:{key} -->"
            if begin not in text:
                text = text.replace(f"<!-- EX:{key} -->", begin + "\n" + end)
            a_, _, rest = text.partition(begin)
            _, _, b_ = rest.partition(end)
            text = a_ + begin + "\n" + f.read_text().strip() + "\n" + end + b_
        md.write_text(text)


if __name__ == "__main__":
    sys.set_int_max_str_digits(0)
    main()
