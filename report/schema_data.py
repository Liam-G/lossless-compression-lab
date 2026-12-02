"""Real data behind the picture schemas (report/make_schemas.py): writes report/data/schemas.json.

Every snippet is cut from a benchmark input and run through the project's own code or a standard tool. The drawing
script reads only this file and the published result files, so the pictures can be redrawn without the inputs.

    python3 report/schema_data.py [--raw runs/large/raw] [--corpus ../corpus]
"""
import argparse
import collections
import importlib.util
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research/division-chain"))
sys.path.insert(0, str(ROOT / "research/matrix-cellular"))
EXCERPT = 4123                                       # start of the 'Anarchism' article, as in examples.py


def tool(cmd, data):
    return subprocess.run(cmd, input=data, capture_output=True, check=True).stdout


def entropy(b):
    c = np.bincount(np.frombuffer(b, np.uint8), minlength=256)
    p = c[c > 0] / len(b)
    return float(-(p * np.log2(p)).sum())


def bits(m):
    return ["".join(str(int(v)) for v in r) for r in m]


def central(a):
    text = (a.corpus / "silesia/dickens").read_bytes()[:65536]
    gz = tool(["gzip", "-9", "-n"], text)
    assert tool(["gzip", "-d"], gz) == text
    xz = ["xz", "-9e", "-c"]
    direct, better = tool(xz, gz), tool(xz, text)
    n = 3072
    return {"text": len(text), "gzip": len(gz), "xz_of_gzip": len(direct), "xz_of_text": len(better), "recipe": 1,
            "h_gzip": round(entropy(gz), 2), "h_text": round(entropy(text), 2), "h_xz": round(entropy(better), 2),
            "hex_gzip": gz[4096:4096 + n].hex(), "hex_text": text[4096:4096 + n].hex(), "hex_xz": better[4096:4096 + n].hex()}


# a small inflate that returns the tokens, (literal,) or (length, distance)
def tokens(raw):
    LB = [3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258]
    LE = [0] * 8 + [1] * 4 + [2] * 4 + [3] * 4 + [4] * 4 + [5] * 4 + [0]
    DB = [1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097,
          6145, 8193, 12289, 16385, 24577]
    DE = [0, 0, 0, 0] + [k for k in range(1, 14) for _ in (0, 1)]
    at = 0

    def get(n):
        nonlocal at
        v = 0
        for k in range(n):
            v |= (raw[at >> 3] >> (at & 7) & 1) << k
            at += 1
        return v

    def table(lens):
        code, out = 0, {}
        for n in range(1, 16):
            for s, v in enumerate(lens):
                if v == n:
                    out[n, code] = s
                    code += 1
            code <<= 1
        return out

    def sym(t):
        code = n = 0
        while True:
            code = code << 1 | get(1)
            n += 1
            if (n, code) in t:
                return t[n, code]

    blocks = []
    last = 0
    while not last:
        last, kind = get(1), get(2)
        assert kind == 2, "only dynamic blocks here"
        hl, hd, hc = get(5) + 257, get(5) + 1, get(4) + 4
        cl = [0] * 19
        for k in range(hc):
            cl[[16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15][k]] = get(3)
        t, lens = table(cl), []
        while len(lens) < hl + hd:
            s = sym(t)
            if s < 16:
                lens.append(s)
            elif s == 16:
                lens += [lens[-1]] * (3 + get(2))
            else:
                lens += [0] * (3 + get(3) if s == 17 else 11 + get(7))
        tl, td, toks = table(lens[:hl]), table(lens[hl:]), []
        while True:
            s = sym(tl)
            if s == 256:
                break
            if s < 256:
                toks.append([s])
            else:
                n = LB[s - 257] + get(LE[s - 257])
                d = sym(td)
                toks.append([n, DB[d] + get(DE[d])])
        blocks.append(toks)
    return blocks


def deflate(a):
    text = (a.corpus / "silesia/dickens").read_bytes()[:65536]
    raw = tool(["gzip", "-9", "-n"], text)[10:-8]
    blocks = tokens(raw)
    out = bytearray()
    spans = []
    for t in (t for b in blocks for t in b):
        start = len(out)
        if len(t) == 1:
            out.append(t[0])
            spans.append([start, 1, 0])
        else:
            for _ in range(t[0]):
                out.append(out[-t[1]])
            spans.append([start, t[0], t[1]])
    assert bytes(out) == text
    lo = 20000
    while text[lo - 1] != 10:
        lo += 1
    hi = lo
    for _ in range(3):
        hi = text.index(b"\n", hi) + 1
    z = json.loads((ROOT / "research/recompression/results/zipexpand-enwik8zip.json").read_text())
    p = z["passes"][0]
    return {"text": text[lo:hi].decode("latin-1"), "from": lo, "spans": [s for s in spans if s[0] + s[1] > lo and s[0] < hi],
            "tokens": len(spans), "blocks": len(blocks), "stream_bytes": len(raw),
            "enwik8zip": {"zip": z["input_bytes"], "expanded": z["expanded_bytes"], "recipe_xz": z["recipe_bytes_xz"],
                          "corrections": p["corrections"], "blocks": p["dynamic_blocks"],
                          "headers_predicted": p["headers_predicted"], "original": z["original"],
                          "after": z["expanded_plus_recipe"]}}


def table_rows(a):
    rows = (a.raw / "noaa-1990-prefix").read_bytes()[:4000].decode().split("\n")
    keep = rows[11:17]
    return {"file": "noaa-1990-prefix", "rows": keep}


# a miniature context mixer: five small models, one logistic mixer, bit by bit
def mixer(a):
    text = (a.corpus / "enwik8/enwik8").read_bytes()[EXCERPT:EXCERPT + 200_000]
    names = ["1 byte back", "2 bytes back", "3 bytes back", "4 bytes back", "this word so far"]
    tabs = [collections.defaultdict(lambda: [0.5, 0]) for _ in names]
    w = [0.3] * len(names)
    word = 0
    st = lambda p: math.log(p / (1 - p))
    cost = 0.0
    for i in range(4, len(text)):
        byte, node = text[i], 1
        ctx = [text[i - 1:i], text[i - 2:i], text[i - 3:i], text[i - 4:i], word]
        rec = []
        for b in range(7, -1, -1):
            y = byte >> b & 1
            cells = [tabs[k][ctx[k], node] for k in range(len(names))]
            ps = [min(max(c[0], 1 / 1024), 1 - 1 / 1024) for c in cells]
            s = [st(p) if c[1] else 0.0 for p, c in zip(ps, cells)]
            p = 1 / (1 + math.exp(-sum(u * v for u, v in zip(w, s))))
            p = min(max(p, 1 / 4096), 1 - 1 / 4096)
            rec.append({"bit": y, "seen": [c[1] for c in cells], "p": [round(v, 4) for v in ps], "w": [round(v, 3) for v in w],
                        "mix": round(p, 4), "cost": round(-math.log2(p if y else 1 - p), 4)})
            cost -= math.log2(p if y else 1 - p)
            for k, c in enumerate(cells):
                c[1] += 1
                c[0] += (y - c[0]) / min(c[1] + 1.5, 60)
                w[k] += 0.004 * (y - p) * s[k]
            node = node << 1 | y
        # shown: the first letter of a word after 180,000 bytes where the models disagree strongly on a bit
        if i >= 180_000 and all(chr(c).isalpha() for c in text[i - 3:i + 1]):
            for k, r in enumerate(rec):
                if r["bit"] and min(r["seen"]) >= 3 and max(r["p"]) - min(r["p"]) > 0.6:
                    return {"models": names, "before": text[i - 34:i].decode("latin-1"), "next": chr(byte), "bytes_before": i,
                            "bits": rec, "show": k, "average_bits_per_byte": round(cost / (i - 3), 3)}
        ch = chr(byte).lower()
        word = (word * 271 + ord(ch)) & 0xFFFFFFFF if ch.isalpha() else 0


def pixels(a):
    raw = (a.raw / "manual-graphs").read_bytes()[:216 * 2237]
    row = 216
    page = np.unpackbits(np.frombuffer(raw, np.uint8)).reshape(2237, 1728)
    y0 = next(y for y in range(200, 2000) if page[y:y + 12].any(axis=1).sum() == 12)
    xs = np.flatnonzero(page[y0:y0 + 40].any(axis=0))
    x0 = int(xs[0] // 8 * 8)
    # the same bytes cut into rows of the right and of a wrong width
    part = raw[row * (y0 - 20): row * (y0 + 80)]
    wrong = 215
    m = len(part) // wrong
    bad = np.unpackbits(np.frombuffer(part[:m * wrong], np.uint8)).reshape(m, wrong * 8)
    src = (ROOT / "research/context-mixer/pixel_state.hpp").read_text()
    ctx = []
    for k in range(11):
        line = re.search(r"k\[%d\] = (.*);" % k, src).group(1)
        cells = [[0, -j] for j in range(1, int((re.search(r"L\((\d+)\)", line) or [0, 0])[1]) + 1)]
        if k == 1:                                       # k[1] is the variable small16, spelled out above it
            line = re.search(r"small16 = \(uint32_t\)\((.*)\);", src).group(1)
            cells = [[0, -j] for j in range(1, int(re.search(r"L\((\d+)\)", line).group(1)) + 1)]
        for r, left, right in re.findall(r"win\((\d), b, (\d+), (\d+)\)", line):
            cells += [[-int(r), j] for j in range(-int(left), int(right) + 1)]
        ctx.append(cells)
    return {"row_bytes": row, "wrong": wrong, "right": bits(page[y0 - 20:y0 + 80, x0:x0 + 480]),
            "sheared": bits(bad[:100, x0:x0 + 480]), "zoom": bits(page[y0 - 6:y0 + 34, x0 + 96:x0 + 176]), "contexts": ctx}


def glyphs(a):
    from scipy import ndimage
    raw = (a.raw / "manual-library").read_bytes()
    first, rows = 44000, 2200                             # about one page of body text
    page = np.unpackbits(np.frombuffer(raw[216 * first:216 * (first + rows)], np.uint8)).reshape(rows, 1728)
    lab, n = ndimage.label(page, structure=np.ones((3, 3)))
    seen = collections.OrderedDict()
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        g = lab[sl] == i
        seen.setdefault((g.shape, g.tobytes()), []).append((int(sl[0].start), int(sl[1].start)))
    top = []
    for (shape, data), at in sorted(seen.items(), key=lambda kv: -len(kv[1])):
        if shape[0] >= 14 and shape[1] >= 8 and len(top) < 6:
            top.append({"bitmap": bits(np.frombuffer(data, bool).reshape(shape)), "count": len(at), "at": at})
    H, W = 130, 620
    y0, x0 = max(((y, x) for y in range(0, rows - H, 10) for x in range(0, 1728 - W, 40)),
                 key=lambda p: sum(p[0] <= y and y + 30 < p[0] + H and p[1] <= x and x + 30 < p[1] + W
                                   for t in top for y, x in t["at"]))
    return {"components": n, "distinct": len(seen), "rows": rows, "crop": bits(page[y0:y0 + H, x0:x0 + W]),
            "y0": y0, "x0": x0, "dictionary": top}


def chain_steps(a):
    import chain
    data = (a.corpus / "enwik8/enwik8").read_bytes()[EXCERPT:EXCERPT + 32]
    steps, tail = chain.encode(data, 10000)
    assert chain.decode(steps, tail, len(data)) == data
    n = int.from_bytes(data, "big")
    rows = [{"bits": n.bit_length()}]
    for d, ex in steps:
        D = math.prod(p ** e for p, e in zip(chain.PRIMES, ex))
        n = (n + d) // D
        # price of the note: which shift (one of 20,001) and which primes (the smallest code that names a set of that size)
        k = sum(1 for e in ex if e)
        rows.append({"bits": n.bit_length(), "delta": d, "removed": round(math.log2(D), 1), "note_delta": round(math.log2(20001), 1),
                     "note_primes": round(math.log2(math.comb(len(chain.PRIMES), k)) , 1), "primes": k,
                     "D": "·".join(f"{p}" + (f"^{e}" if e > 1 else "") for p, e in zip(chain.PRIMES, ex) if e)})
    return {"input": data.decode("latin-1"), "steps": rows, "table_primes": len(chain.PRIMES)}


def gf2(a):
    import pipeline as P
    data = (a.corpus / "enwik8/enwik8").read_bytes()[EXCERPT:EXCERPT + 32]
    m = np.unpackbits(np.frombuffer(data, np.uint8)).reshape(16, 16)
    rng = np.random.default_rng(5)
    planted = ((rng.integers(0, 2, (16, 2)) @ rng.integers(0, 2, (2, 16))) % 2).astype(np.uint8)
    out = {}
    for name, x in (("text", m), ("planted", planted)):
        fits = [P.fit(x, 2, seed=s) for s in range(32)]
        u, v, e = min(fits, key=lambda f: int(f[2].sum()))
        assert (((u.astype(int) @ v) % 2 ^ e) == x).all()
        out[name] = {"M": bits(x), "U": bits(u), "V": bits(v), "E": bits(e), "ones": int(e.sum()), "rank": P.gf2_rank(x)}
    return out


def tiles(a):
    raw = (a.raw / "manual-graphs").read_bytes()[:216 * 2237]
    page = np.unpackbits(np.frombuffer(raw, np.uint8)).reshape(2237, 1728)
    best = max(((y, x) for y in range(200, 2000, 8) for x in range(64, 1600, 8)),
               key=lambda p: -abs(float(page[p[0]:p[0] + 24, p[1]:p[1] + 48].mean()) - 0.28))
    y, x = best
    return {"crop": bits(page[y:y + 24, x:x + 48])}


def automaton(a):
    import pipeline as P
    rng = np.random.default_rng(3)
    seed = np.zeros((1, 8, 8), bool)
    seed.flat[rng.choice(64, 4, replace=False)] = True
    frames = [seed]
    for _ in range(9):
        frames.append(P.ca_step(frames[-1]))
    found, t = P.reverse_search(frames[-1])
    assert int(t[0]) == 9 and (found == seed).all()
    data = (a.corpus / "enwik8/enwik8").read_bytes()[EXCERPT:EXCERPT + 8]
    block = np.unpackbits(np.frombuffer(data, np.uint8)).reshape(1, 8, 8).astype(bool)
    best, back = P.reverse_search(block)
    assert (P.forward(best, back) == block).all()
    return {"planted": [bits(f[0].astype(int)) for f in frames], "text": data.decode("latin-1"), "block": bits(block[0].astype(int)),
            "sparsest": bits(best[0].astype(int)), "steps_back": int(back[0])}


def landmarks(a):
    n = json.loads((a.raw / "distances.json").read_text())["place-distances"]["vertices"]
    tri = np.fromfile(a.raw / "place-distances", "<u2").astype(float)
    full = np.zeros((n, n))
    full[np.tril_indices(n, -1)] = tri                   # rows of the triangle: d(1,0); d(2,0) d(2,1); ...
    full += full.T
    spec = importlib.util.spec_from_file_location("distance_codec", ROOT / "research/distance-geometry/codec.py")
    C = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(C)
    words = np.fromfile(a.raw / "place-distances", "<u2")
    anchors, cols = C.landmarks(words, n, 3)             # the codec's own landmarks and exact integer prediction
    radii, dots, weights = C.coordinates(anchors, cols)

    def predict(i, j):
        paired = ((dots[j] * weights[i]).sum(-1) + (1 << (C.PRECISION - 1))) >> C.PRECISION
        return C.exact_root(radii[j] + radii[i] - paired).astype(int)

    # positions for the picture, from the four distances only
    D = full[np.ix_(anchors, anchors)] ** 2
    J = np.eye(4) - 0.25
    val, vec = np.linalg.eigh(-0.5 * J @ D @ J)
    A = vec[:, -3:] * np.sqrt(val[-3:])
    d2 = full[:, anchors] ** 2
    rhs = d2[:, :1] - d2[:, 1:] - (A[0] @ A[0]) + (A[1:] ** 2).sum(1)
    X = np.linalg.solve(2 * (A[1:] - A[0]), rhs.T).T
    rng = np.random.default_rng(1)
    i, j = rng.integers(0, n, (2, 20000))
    keep = i != j
    i, j = i[keep], j[keep]
    err = predict(np.maximum(i, j), np.minimum(i, j)) - full[i, j].astype(int)
    centre = np.linalg.lstsq(np.c_[2 * X, np.ones(n)], (X ** 2).sum(1), rcond=None)[0][:3]     # the sphere through the places
    P = (X - centre) / 32767.5
    v = P.mean(0) + 0.9 * P[anchors[0]]                  # the side of the globe the picture shows
    v /= np.linalg.norm(v)
    up = np.array([0.0, 0.0, 1.0]) - v[2] * v
    up /= np.linalg.norm(up)
    right = np.cross(up, v)
    view = np.c_[P @ right, P @ up, P @ v]
    near = [q for q in range(n) if view[q, 2] > 0.45]
    k = min(near, key=lambda q: np.hypot(view[q, 0] + 0.45, view[q, 1] + 0.35))
    l = min(near, key=lambda q: np.hypot(view[q, 0] - 0.45, view[q, 1] - 0.35))
    p = int(predict(np.array([max(k, l)]), np.array([min(k, l)]))[0])
    return {"n": n, "entries": len(tri), "anchors": [int(v) for v in anchors], "view": np.round(view, 3).tolist(), "pair": [k, l],
            "true": int(full[k, l]), "predicted": p, "within_1": round(float((np.abs(err) <= 1).mean()), 4),
            "median_abs_error": float(np.median(np.abs(err)))}


def hillshade(a):
    sys.path.insert(0, str(ROOT / "research/formula-columns"))
    import formula_columns as F
    data = (a.raw / "covertype-prefix").read_bytes()[:2 << 20]
    _, good = F.parse(data)
    A, S = (np.array([int(f[c]) for _, f in good], np.int64) for c in (F.ASPECT, F.SLOPE))
    Y = np.array([[int(f[c]) for c in F.SHADE] for _, f in good], np.int64)
    params = F.fit(A, S, Y)
    M, r = np.zeros_like(Y), np.zeros_like(Y)

    def known(k, cut, m):
        M[cut, k] = m
        r[cut, k] = F.rank_of(Y[cut, k], m)
        return Y[cut, k]
    F.predictions(A, S, params, known)
    return {"params": params, "rows": [{"aspect": int(A[i]), "slope": int(S[i]), "real": Y[i].tolist(),
                                        "predicted": [round(v / 256, 1) for v in M[i].tolist()], "rank": r[i].tolist()} for i in range(2, 8)],
            "rank0": round(float((r == 0).mean()), 3), "rank01": round(float((r <= 1).mean()), 3)}


def formula_search(a):
    for d in ("context-mixer", "lattice-prediction", "formula-search"):
        sys.path.insert(0, str(ROOT / "research" / d))
    import evaluate as E
    import formula_search as S
    row = next(r for r in map(json.loads, (ROOT / "research/formula-search/results/development.jsonl").open()) if r["table"] == "modeldata/leaf_id_flavia")
    data, _ = E.prepare((a.tables / "modeldata__leaf_id_flavia.csv").read_bytes())
    _, rows, k = S.load(data)
    body, columns = S.columns_of(rows, k)
    names = [c.decode() for c in body[0]]
    show = {}
    for h in row["packed"]:
        f = S.unpack(bytes.fromhex(h), 0)[0]
        n = names[f.target]
        if n in ("equivalent_diameter", "compactness", "circularity"):
            p = f.predictions(columns, len(body))
            q = S.replace(body, columns, f)
            show[n] = {"formula": f.show(names), "rows": [[body[i][f.target].decode(), round(p[i] / 256 / 10 ** columns[f.target].d, 10), q[i].decode()] for i in range(1, 7)],
                       "rank0": S.rank0(q)}
    at = {n: names.index(n) for n in ("area", "perimeter")}
    return {"inputs": [{n: body[i][c].decode() for n, c in at.items()} for i in range(1, 7)], "columns": show,
            "sizes": {a: min(row[a]["xz -9e"], row[a]["layout, xz -9e"]) for a in ("original", "formula", "constant")}, "rows": len(body) - 1}


def shared_factors(a):
    sys.path.insert(0, str(ROOT / "research/shared-factors"))
    import shared_factors as T
    data = (a.tables / "Stat2Data__NCbirths.csv").read_bytes()
    _, rows, k = T.S.load(data)
    body, columns = T.S.columns_of(rows, k)
    c = [x.decode() for x in body[0]].index("BirthWeightGm")
    v = np.array([x for x in columns[c].v if x is not None], np.int64)
    u = np.unique(v)
    span = int(u[-1] - u[0])
    h = np.zeros(span + 1)
    h[u - u[0]] = 1
    n = 1 << int(math.ceil(math.log2(span + 1))) + 1
    f = np.abs(np.fft.rfft(h - h.mean(), n))
    period = n / np.maximum(np.arange(len(f)), 1) / 100        # in grams
    keep = (period >= 4) & (period <= 60)
    q, r = T.split(v, T.Fraction(2835), 0)
    return {"rows": [[body[i][c].decode(), int(q[i - 1]), int(r[i - 1])] for i in range(1, 7)], "n": len(v), "distinct": len(u),
            "exact": float((r == 0).mean()), "spectrum": [[round(float(x), 3), round(float(y), 2)] for x, y in zip(period[keep][::-1], f[keep][::-1])]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw", type=Path, default=ROOT / "runs/large/raw")
    p.add_argument("--corpus", type=Path, default=ROOT.parent / "corpus")
    p.add_argument("--tables", type=Path, default=ROOT.parent / "formula-search/csv")
    p.add_argument("--only", help="replace only this part of the published data")
    a = p.parse_args()
    parts = dict(central=central, deflate=deflate, table=table_rows, mixer=mixer, pixels=pixels, glyphs=glyphs,
                 chain=chain_steps, gf2=gf2, tiles=tiles, automaton=automaton, landmarks=landmarks, hillshade=hillshade,
                 formula_search=formula_search, shared_factors=shared_factors)
    out = json.loads((ROOT / "report/data/schemas.json").read_text()) if a.only else {}
    out.update({k: f(a) for k, f in parts.items() if a.only in (None, k)})
    (ROOT / "report/data/schemas.json").write_text(json.dumps(out, indent=0) + "\n")


if __name__ == "__main__":
    main()
