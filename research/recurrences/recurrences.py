"""Formulas between columns that may also use the row above: recurrences.

Same search, formulas and cells as ../formula-search; a parent c >= k means column c - k of the previous complete row. Any column may
use any column of the row above (also itself); only parents in the same row have to be computed first. The decoder goes
row by row.

    python3 recurrences.py encode IN OUT | decode IN OUT | show IN
"""
import json
import math
import sys
from decimal import ROUND_FLOOR, Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
for d in ("lattice-prediction", "formula-search"):
    sys.path.insert(0, str(HERE.parent / d))
import auto_table  # noqa: E402
import formula_search as S  # noqa: E402

MAGIC = b"FR1"


class Row:
    """Exact prediction of one formula for one row, the same numbers as Formula.predictions."""

    def __init__(self, f, columns):
        self.how, self.scale = S.TARGETS[f.how], 256 * 10 ** columns[f.target].d
        self.terms = [(math.floor(c * (1 << S.CF)), [(S.EXACT[n], columns[p].d, p, {}) for n, p in fs]) for c, fs in f.terms]

    def __call__(self, get):
        acc = 0
        for c, fs in self.terms:
            if not fs:
                acc += c * S.ONE
                continue
            vals = []
            for fn, d, p, cache in fs:
                v = get(p)
                if v is None:
                    return None
                if v not in cache:
                    cache[v] = fn(v, d)
                if cache[v] is None:
                    return None
                vals.append(cache[v])
            acc += c * (vals[0] if len(vals) == 1 else vals[0] * vals[1] >> S.F)
        if self.how == "y":
            return acc * self.scale >> S.F + S.CF
        a = acc >> S.CF
        if self.how == "log y":
            if abs(a) > 45 * S.ONE:
                return None
            e = S.CTX.exp(S.CTX.divide(Decimal(a), Decimal(S.ONE)))
            return int(S.CTX.multiply(e, Decimal(self.scale)).to_integral_value(ROUND_FLOOR))
        if self.how == "y^2":
            return math.isqrt(a * self.scale * self.scale >> S.F) if a >= 0 else None
        m = (a + S.ONE // 2) // S.ONE
        return (m // 60 * 100 + m % 60) * 256 if m >= 0 else None


def stream(delim, k, formulas, columns, rows, cells):
    s = S.stream(delim, k, formulas, columns, rows, cells)
    return MAGIC + s[len(S.MAGIC):]


def order(formulas, k):
    """Targets so that every same-row parent comes first; None if there is a circle."""
    left, done, out = {f.target: f for f in formulas}, set(), []
    while left:
        ready = [t for t, f in left.items() if not any(p in left for p in f.parents() if p < k)]
        if not ready:
            return None
        out += [left.pop(t) for t in sorted(ready)]
    return out


def decode(t):
    if t[:1] == b"\0":
        return t[1:]
    assert t[:3] == MAGIC
    delim = t[3:4]
    k, at = S.read_varint(t, 4)
    n, at = S.read_varint(t, at)
    formulas, formats = [], {}
    for _ in range(n):
        f, at = S.unpack(t, at)
        formats[f.target], at = S.read_format(t, at)
        formulas.append(f)
    m, at = S.read_varint(t, at)
    for _ in range(m):
        p, at = S.read_varint(t, at)
        formats[p], at = S.read_format(t, at)
    rows = S.split(t[at:], delim)
    body = [r for r in rows if len(r) == k]
    targets = {f.target for f in formulas}
    col = {c: S.Column([], formats[c]) for c in formats}
    for c in list(formats):                              # formats of the plain previous columns come with a parent number >= k
        if c >= k and c - k not in col:
            col[c - k] = S.Column([], formats[c])
    every = {p: S.Column([], col[p - k].format()) if p >= k and p not in col else col[p] for f in formulas for p in f.parents()}
    every.update({t: col[t] for t in targets})
    todo = [(f, Row(f, every)) for f in order(formulas, k)]
    values = {p % k if p >= k else p for f in formulas for p in f.parents()} | targets
    read = {c: {"number": col[c].value, "date": S.iso}[col[c].kind] for c in values}
    last = dict.fromkeys(values)
    for r in body:
        now = {c: read[c](r[c]) for c in values if c not in targets}
        for f, predict in todo:
            q = predict(lambda p: last[p - k] if p >= k else now[p])
            c, cl = r[f.target], col[f.target]
            c = c if q is None else c[1:] if c[:1] == S.ESC else cl.text(S.unrank(int(c), cl.place(q)))
            r[f.target] = c
            now[f.target] = read[f.target](c)
        last = now
    return S.join(rows, delim)


def encode(data, log=None, lag=True):
    none = {"formulas": [], "columns": 0, "rows": 0}
    got = S.load(data)
    if not got:
        return b"\0" + data, none
    delim, rows, k = got
    body, plain = S.columns_of(rows, k)
    n = len(body)
    if n < 100:
        return b"\0" + data, none
    names = [c.decode("utf-8", "replace").strip().strip('"') for c in body[0]]
    if any(S.NUM.fullmatch(c) for c in body[0]):
        names = [f"column{i}" for i in range(k)]
    names += [f"prev({x})" for x in names]
    above = [S.Column([b""] + [r[c] for r in body[:-1]], plain[c].format()) for c in range(k)] if lag else []
    columns = plain + above
    _, layout = auto_table.encode(data)

    def size(s):
        return min(S.lz(s), S.lz(S.route(s, *layout))) if layout else S.lz(s)
    s = S.Search(columns, n)
    numeric = [c for c in s.x if c < k]
    lagged = [c for c in s.x if c >= k]
    best = start = size(b"\0" + data)
    formulas, cells, plain_cost, pending, blocked = [], {}, {}, [], {}

    def descends(a, b):
        by = {f.target: [p for p in f.parents() if p < k] for f in formulas}
        stack, seen = [a], set()
        while stack:
            q = stack.pop()
            if q == b:
                return True
            if q not in seen:
                seen.add(q)
                stack += by.get(q, [])
        return False

    def propose(t, allowed):
        seen, top = set(), None
        if t not in plain_cost:
            plain_cost[t] = S.cell_cost([r[t] for r in body])
        for _, how, nm, co in s.candidates(t, allowed):
            f = s.shorten(t, how, nm, co)
            if f is None or f.key() in seen:
                continue
            seen.add(f.key())
            q = S.replace(body, columns, f)
            gain = plain_cost[t] - S.cell_cost(q) - len(f.pack())
            if top is None or gain > top[0]:
                top = (gain, f, q)
        return top
    tried = 0
    for use in ([], lagged) if lag else ([],):            # first the same row, then the row above for the other columns
        pending, blocked = [], {}
        for t in [c for c in numeric if c not in {f.target for f in formulas}]:
            p = propose(t, numeric + use)
            if use and t + k in s.x and columns[t].kind == "number" and not (p and p[0] > 0):
                f = S.Formula(t, 0, [(S.Fraction(1), (("x", t + k),))])
                q = S.replace(body, columns, f)
                p = (plain_cost.setdefault(t, S.cell_cost([r[t] for r in body])) - S.cell_cost(q), f, q)
            if p and p[0] > 0:
                pending.append(p)
        while pending:
            pending.sort(key=lambda q: -q[0])
            gain, f, q = pending.pop(0)
            if any(descends(p, f.target) for p in f.parents() if p < k):
                if blocked.get(f.target, 0) >= 2:
                    continue
                blocked[f.target] = blocked.get(f.target, 0) + 1
                p = propose(f.target, [c for c in numeric if not descends(c, f.target)] + use)
                if p and p[0] > 0:
                    pending.append(p)
                continue
            tried += 1
            margin = max(16, S.MARGIN * best)

            def total(g, new):
                return size(stream(delim, k, formulas + [g], columns, rows, {**cells, f.target: new}))
            b, bar = total(f, q), best
            diff = S.Formula(f.target, 0, [(S.Fraction(1), (("x", f.target + k),))])
            options = [(b, f, q)]
            if use and f.target + k in s.x and f.key() != diff.key():  # the plain difference from the row above
                qd = S.replace(body, columns, diff)
                options.append((total(diff, qd), diff, qd))
            g = S.constant(columns, f.target)
            fake = total(g, S.replace(body, columns, g))
            if len(options) == 2 and not b < min(best, fake, options[1][0]) - margin:
                b, f, q = options[1]                         # the searched formula is not worth more than the difference
            if b < best - margin:
                bar = min(bar, fake)
                if len(options) == 2 and f is options[0][1]:
                    bar = min(bar, options[1][0])
                if b < bar - margin:
                    bar = min(bar, total(f, S.replace(body, columns, f, S.mixed(f.predictions(columns, n)))))
                if b < bar - margin and any(p >= k for p in f.parents()) and len(options) == 2 and f is options[0][1]:
                    same = propose(f.target, [c for c in numeric if not descends(c, f.target)])
                    if same:                                 # the row above must add something to the best formula without it
                        bar = min(bar, total(same[1], same[2]))
            if log:
                log(f"{best} -> {b} (bar {bar})  {f.show(names)}")
            if b < bar - margin:
                best, cells, formulas = b, {**cells, f.target: q}, formulas + [f]
    info = {"columns": k, "rows": n, "tried": tried, "gate_before": start, "gate_after": best,
            "formulas": [{"text": f.show(names), "target": f.target, "lag": sorted(p - k for p in f.parents() if p >= k), "parents": f.parents(),
                          "rank0": S.rank0(cells[f.target])} for f in formulas]}
    if not formulas:
        return b"\0" + data, info
    out = stream(delim, k, formulas, columns, rows, cells)
    assert decode(out) == data
    info["_formulas"] = formulas
    return out, info


def main():
    a = sys.argv
    if a[1] == "decode":
        Path(a[3]).write_bytes(decode(Path(a[2]).read_bytes()))
        return
    out, info = encode(Path(a[2]).read_bytes(), log=lambda m: print(m, flush=True))
    info.pop("_formulas", None)
    print(json.dumps(info, indent=1, ensure_ascii=False))
    if a[1] == "encode":
        Path(a[3]).write_bytes(out)


if __name__ == "__main__":
    main()
