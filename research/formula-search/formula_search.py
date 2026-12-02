"""Find formulas between the columns of any delimited table, store them, and replace the columns they predict by small errors.

Nothing is told about the table. The encoder

 1. finds the delimiter and reads every cell as an exact decimal number, if re-printing the number gives the same bytes;
 2. for every numeric column, searches for a formula over the other columns: sums of at most eight terms, each a product of at
    most two simple functions of a column (x, x^2, 1/x, root, log, sine and cosine of degrees, parts of HHMM times and of
    ISO dates), or a long plain sum; the column itself may be taken as it is, as a logarithm, as a square or as an HHMM time;
 3. shortens the coefficients, and keeps a formula only if the xz archive of the whole table, formula included, gets smaller.

A cell of a predicted column becomes its rank among the possible values sorted by distance to the prediction (0 = nearest).
The search uses floating point; the formulas in the decoder use only exact integer and correctly rounded decimal arithmetic. Columns
printed as 32- or 64-bit floats are read and re-printed through Python's IEEE-754 floats (struct, repr), which is the same on every
machine where Python's floats are IEEE-754 doubles.

    python3 formula_search.py encode IN OUT | decode IN OUT | show IN
"""
import json
import lzma
import math
import random
import re
import struct
import sys
from datetime import date
from decimal import ROUND_FLOOR, Context, Decimal
from fractions import Fraction
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lattice-prediction"))
import auto_table  # noqa: E402

MAGIC = b"FS1"
F = 96                                                   # fixed point of every intermediate value
ONE = 1 << F
CF = 80                                                  # fixed point of the coefficients
CTX = Context(prec=45)
NUM = re.compile(rb"-?(?:0|[1-9][0-9]{0,15})(?:\.([0-9]{1,25}))?")
ISO = re.compile(rb'"?([0-9]{4})-([0-9]{2})-([0-9]{2})(?:[ T]([0-9]{2}):([0-9]{2}):([0-9]{2})(?:\.0+)?Z?)?"?')
ESC = b"~"
MAX_TERMS, LONG = 8, 64
MARGIN = 0.0025                                          # share of the archive that a formula must save (at least 16 bytes)

# ---------------------------------------------------------------- cells


def split(data, delim):
    """Rows of cells; delimiters and newlines inside double quotes do not count. join(rows) gives back the bytes."""
    if b'"' not in data:
        return [r.split(delim) for r in data.split(b"\n")]
    rows, row, at, i, n, quoted = [], [], 0, 0, len(data), False
    for m in re.finditer(b'["\n' + re.escape(delim) + b"]", data):
        c = m.group()
        if c == b'"':
            quoted = not quoted
        elif not quoted:
            row.append(data[at:m.start()])
            at = m.end()
            if c == b"\n":
                rows.append(row)
                row = []
    row.append(data[at:])
    rows.append(row)
    return rows


def join(rows, delim):
    return b"\n".join(delim.join(r) for r in rows)


class Column:
    """Exact integers v (the number times 10^d), or None where the cell is not such a number.

    A column also has a number line, the values it can print: decimals (fixed or trimmed), a fixed count of significant digits,
    or 32- and 64-bit floating point. spot(v) is the index of a value on that line, text(spot) its bytes.
    """

    def __init__(self, cells, fmt=None):
        if fmt is None:
            self.kind, self.d, self.style, self.extra = "text", 0, 0, 0
            good = [(c, m) for c, m in ((c, NUM.fullmatch(c)) for c in cells) if m]
            if good and len(good) >= 0.2 * len(cells):
                self.kind = "number"
                self.detect([c for c, _ in good], [len(m.group(1) or b"") for _, m in good])
            elif cells and sum(1 for c in cells if ISO.fullmatch(c)) >= 0.2 * len(cells):
                self.kind = "date"
        else:
            self.kind, self.d, self.style, self.extra = fmt
        self.read(cells)

    def format(self):
        return self.kind, self.d, self.style, self.extra

    def detect(self, cells, deci):
        widest, small = max(deci), min(deci)
        self.d = sorted(deci)[min(len(deci) - 1, len(deci) * 97 // 100)]  # a few odd cells do not decide
        self.style = FIXED if small == self.d > 0 else TRIM
        if self.d < 5:
            return
        some = [(c, k) for c, k in zip(cells, deci) if k][:2000]
        digits = sorted(len(c.lstrip(b"-0.").replace(b".", b"")) for c, _ in some)
        bulk, usual = self.d, digits[len(digits) * 4 // 10]  # at least 60% have this many digits

        def fits(style, extra, d):
            self.style, self.extra, self.d = style, extra, d
            return sum(self.exact(c) is not None and self.text(self.spot(self.exact(c))) == c for c, _ in some) >= 0.97 * len(some)
        for style, need in ((F32, 11), (F64, 14)):
            for extra in range(len(PRINT)):
                if usual >= need and (style, extra) != (F64, 1) and fits(style, extra, widest):
                    return
        g = digits[min(len(digits) - 1, len(digits) * 97 // 100)]
        if 5 <= g <= 17 and usual == g and len({k for c, k in some if len(c.lstrip(b"-0.").replace(b".", b"")) == g}) > 1 and fits(SIG, g, widest):
            return
        self.style, self.extra, self.d = TRIM, 0, bulk

    def read(self, cells):
        f = {"number": self.value, "date": iso}.get(self.kind)
        cache = {}
        self.v = [cache[c] if c in cache else cache.setdefault(c, f(c)) for c in cells] if f else [None] * len(cells)

    def exact(self, c):
        m = NUM.fullmatch(c)
        k = len(m.group(1) or b"") if m else 99
        return int(c.replace(b".", b"")) * 10 ** (self.d - k) if k <= self.d else None

    def value(self, c):
        v = self.exact(c)
        return v if v is not None and self.text(self.spot(v)) == c else None

    def spot(self, v):
        if self.style in (TRIM, FIXED):
            return v
        if v == 0:
            return 0
        a = abs(v)
        if self.style == SIG:
            g = self.extra
            n = len(str(a))
            m = a * 10 ** (g - n) if n <= g else (a + 10 ** (n - g) // 2) // 10 ** (n - g)
            q = n * 9 * 10 ** (g - 1) + m - 10 ** (g - 1) + 1  # rounding up to 10^g lands on the next power
        else:
            try:
                x = a / 10 ** self.d
                q = struct.unpack("<I", struct.pack("<f", x))[0] if self.style == F32 else struct.unpack("<Q", struct.pack("<d", x))[0]
            except OverflowError:
                return 0
        return q if v > 0 else -q

    def text(self, q):
        if self.style == SIG and q:
            n, m = divmod(abs(q) - 1, 9 * 10 ** (self.extra - 1))
            m += 10 ** (self.extra - 1)
            n -= self.extra
            if n < 0 and m % 10 ** -n:
                return b"?"
            v = m * 10 ** n if n >= 0 else m // 10 ** -n
            q = v if q > 0 else -v
        elif self.style in (F32, F64):
            try:
                x = struct.unpack("<f", struct.pack("<I", abs(q)))[0] if self.style == F32 else struct.unpack("<d", struct.pack("<Q", abs(q)))[0]
            except struct.error:
                return b"?"
            t = PRINT[self.extra](x)
            if "e" in t or "n" in t:
                return b"?"
            return (("-" if q < 0 else "") + (t[:-2] if t.endswith(".0") else t)).encode()
        if not self.d:
            return b"%d" % q
        a, b = divmod(abs(q), 10 ** self.d)
        t = b"%d.%0*d" % (a, self.d, b)
        if self.style != FIXED:
            t = t.rstrip(b"0").rstrip(b".")
        return b"-" + t if q < 0 else t

    def place(self, p):
        """Where a prediction (1/256 of the last decimal) lies on the number line, in 1/256 of a step."""
        return p if self.style in (TRIM, FIXED) else self.spot((p + 128) // 256) * 256


TRIM, FIXED, SIG, F32, F64 = range(5)
PRINT = (repr, "%.15g".__mod__, "%.17g".__mod__)


def iso(c):
    """Seconds since year 1 of a date or date and time, or None."""
    m = ISO.fullmatch(c)
    if not m:
        return None
    try:
        day = date(int(m[1]), int(m[2]), int(m[3])).toordinal()
    except ValueError:
        return None
    return day * 86400 + (int(m[4]) * 3600 + int(m[5]) * 60 + int(m[6]) if m[4] else 0)


# ---------------------------------------------------------------- functions of one column, exact and in floating point

def fix(x):
    return int(CTX.multiply(x, Decimal(ONE)).to_integral_value(ROUND_FLOOR))


PI = int(Decimal("3.14159265358979323846264338327950288419716939937510") * 10 ** 50)


def isin(num, den):
    """sin of num/den degrees, scaled by 2^F, from an integer Taylor series."""
    num %= 360 * den
    sign = 1
    if num >= 180 * den:
        num, sign = num - 180 * den, -1
    if num > 90 * den:
        num = 180 * den - num
    g = 1 << (F + 24)
    x = num * PI * g // (den * 180 * 10 ** 50)
    term = total = x
    for j in range(1, 24):
        term = -(term * x // g) * x // g // ((2 * j) * (2 * j + 1))
        total += term
    return sign * (total >> 24)


def part(days, k):
    """Year, month, day, day of the year or weekday, times 2^F; None past 9999-12-31 (a time of 24:00 or more on the last day)."""
    if days > MAXDAY:
        return None
    d = date.fromordinal(days)
    return (d.year, d.month, d.day, d.timetuple().tm_yday, d.weekday())[k] * ONE


MAXDAY = date.max.toordinal()


def hhmm(v):
    return v // 100 * 60 + v % 100


def whole(v, d):                                          # floor of a decimal
    return v // 10 ** d


EXACT = {                                                # (integer v, decimals d) -> integer scaled by 2^F, or None
    "x": lambda v, d: v * ONE // 10 ** d,
    "x^2": lambda v, d: v * v * ONE // 10 ** (2 * d),
    "1/x": lambda v, d: ONE * 10 ** d // v if v else None,
    "sqrt": lambda v, d: math.isqrt(v * ONE * ONE // 10 ** d) if v >= 0 else None,
    "log": lambda v, d: fix(CTX.ln(CTX.divide(Decimal(v), Decimal(10 ** d)))) if v > 0 else None,
    "sin": lambda v, d: isin(v, 10 ** d),
    "cos": lambda v, d: isin(v + 90 * 10 ** d, 10 ** d),
    "hhmm": lambda v, d: hhmm(whole(v, d)) * ONE,
    "div100": lambda v, d: whole(v, d) // 100 * ONE,
    "mod100": lambda v, d: whole(v, d) % 100 * ONE,
    "days": lambda v, d: v // 86400 * ONE,
    "seconds": lambda v, d: v * ONE,
    "year": lambda v, d: part(v // 86400, 0),
    "month": lambda v, d: part(v // 86400, 1),
    "day": lambda v, d: part(v // 86400, 2),
    "yearday": lambda v, d: part(v // 86400, 3),
    "weekday": lambda v, d: part(v // 86400, 4),
    "hour": lambda v, d: v % 86400 // 3600 * ONE,
    "minute": lambda v, d: v % 3600 // 60 * ONE,
}
NAMES = list(EXACT)
DATES = NAMES[NAMES.index("days"):]
TARGETS = ("y", "log y", "y^2", "hhmm y")


def functions(col, x):
    """Which functions make sense for a column; x holds its values as floats (nan = missing)."""
    if col.kind == "date":
        return DATES
    ok = x[np.isfinite(x)]
    u = np.unique(ok)
    if len(u) < 2:
        return []
    if len(u) == 2:
        return ["x"]
    out = ["x", "x^2"]
    if (ok != 0).mean() > 0.9:
        out.append("1/x")
    if ok.min() >= 0:
        out.append("sqrt")
    if (ok > 0).mean() > 0.9:
        out.append("log")
    if ok.min() >= -360 and ok.max() <= 360 and ok.max() - ok.min() > 20:
        out += ["sin", "cos"]
    if col.d == 0 and ok.min() >= 0 and ok.max() >= 100:
        if ok.max() <= 2400 and (ok % 100 < 60).all():
            out.append("hhmm")
        out += ["div100", "mod100"]
    return out


def approx(name, v, d):
    """Float column of a function, through the exact one (distinct values only)."""
    f, cache = EXACT[name], {None: math.nan}
    out = np.empty(len(v))
    for i, q in enumerate(v):
        if q not in cache:
            e = f(q, d)
            cache[q] = math.nan if e is None else e / ONE
        out[i] = cache[q]
    return out


# ---------------------------------------------------------------- formulas

class Formula:
    """target, kind of target, terms [(coefficient, ((function, column), ...))]; a constant has no factors."""

    def __init__(self, target, how, terms):
        self.target, self.how, self.terms = target, how, terms

    def parents(self):
        return sorted({c for _, fs in self.terms for _, c in fs})

    def key(self):
        return self.target, self.how, tuple(self.terms)

    def pack(self):
        b = varint(self.target) + bytes([self.how]) + varint(len(self.terms))
        for c, fs in self.terms:
            b += coefficient(c) + bytes([len(fs)])
            for name, col in fs:
                b += bytes([NAMES.index(name)]) + varint(col)
        return b

    def show(self, names):
        def one(c, fs):
            f = [names[i] if n == "x" else f"{names[i]}²" if n == "x^2" else f"1/{names[i]}" if n == "1/x" else f"{n}({names[i]})" for n, i in fs]
            s = str(c.numerator) if c.denominator == 1 else f"{float(c):.7g}"
            return "·".join(([s] if c != 1 or not f else []) + f)
        t = names[self.target]
        left = {"y": t, "log y": f"log {t}", "y^2": f"{t}²", "hhmm y": f"hhmm({t})"}[TARGETS[self.how]]
        return f"{left} = " + " + ".join(one(*q) for q in self.terms).replace("+ -", "− ")

    def predictions(self, columns, n):
        """Prediction of the integer value times 256, or None, for every row. Exact arithmetic only."""
        acc = [0] * n
        for c, fs in self.terms:
            c = math.floor(c * (1 << CF))
            if not fs:
                acc = [None if a is None else a + c * ONE for a in acc]
                continue
            lists = []
            for name, col in fs:
                f, d, cache = EXACT[name], columns[col].d, {None: None}
                lists.append([cache[v] if v in cache else cache.setdefault(v, f(v, d)) for v in columns[col].v])
            if len(lists) == 1:
                acc = [None if a is None or p is None else a + c * p for a, p in zip(acc, lists[0])]
            else:
                acc = [None if a is None or p is None or q is None else a + c * (p * q >> F) for a, p, q in zip(acc, *lists)]
        scale = 256 * 10 ** columns[self.target].d
        how = TARGETS[self.how]
        if how == "y":
            return [None if a is None else a * scale >> F + CF for a in acc]
        out = []
        for a in acc:
            if a is None:
                out.append(None)
                continue
            a >>= CF
            if how == "log y":
                if abs(a) > 45 * ONE:
                    out.append(None)
                else:
                    e = CTX.exp(CTX.divide(Decimal(a), Decimal(ONE)))
                    out.append(int(CTX.multiply(e, Decimal(scale)).to_integral_value(ROUND_FLOOR)))
            elif how == "y^2":
                out.append(math.isqrt(a * scale * scale >> F) if a >= 0 else None)
            else:
                m = (a + ONE // 2) // ONE
                out.append((m // 60 * 100 + m % 60) * 256 if m >= 0 else None)
        return out


def rank(v, p):
    """Rank of v among all integers sorted by distance to p/256, ties to the smaller."""
    low = p >> 8
    first_low = (p - (low << 8)) <= 128
    if v <= low:
        return 2 * (low - v) + (0 if first_low else 1)
    return 2 * (v - low - 1) + (1 if first_low else 0)


def unrank(r, p):
    low = p >> 8
    first_low = (p - (low << 8)) <= 128
    return low - r // 2 if (r % 2 == 0) == first_low else low + 1 + r // 2


def varint(n):
    b = bytearray()
    while n > 127:
        b.append(n & 127 | 128)
        n >>= 7
    return bytes(b) + bytes([n])


def read_varint(t, at):
    n = s = 0
    while True:
        b = t[at]
        n |= (b & 127) << s
        s, at = s + 7, at + 1
        if b < 128:
            return n, at


def coefficient(c):
    """Fraction p/q, or decimal m * 10^-e if q is a power of ten: sign+form byte, then one or two varints."""
    p, q, sign = abs(c.numerator), c.denominator, int(c < 0)
    e = 0
    while 10 ** e % q and e < 30:
        e += 1
    if 10 ** e % q == 0:
        return bytes([sign | e + 1 << 1]) + varint(p * (10 ** e // q))
    return bytes([sign]) + varint(p) + varint(q)


def read_coefficient(t, at):
    sign, e = t[at] & 1, t[at] >> 1
    p, at = read_varint(t, at + 1)
    if e:
        c = Fraction(p, 10 ** (e - 1))
    else:
        q, at = read_varint(t, at)
        c = Fraction(p, q)
    return (-c if sign else c), at


def unpack(t, at):
    target, at = read_varint(t, at)
    how, at = t[at], at + 1
    n, at = read_varint(t, at)
    terms = []
    for _ in range(n):
        c, at = read_coefficient(t, at)
        k, at = t[at], at + 1
        fs = []
        for _ in range(k):
            name, at = NAMES[t[at]], at + 1
            col, at = read_varint(t, at)
            fs.append((name, col))
        terms.append((c, tuple(fs)))
    return Formula(target, how, terms), at


# ---------------------------------------------------------------- search (floating point, encoder only)

def price(r):
    """Estimated bits per cell of integer errors r: two-part code whose width is the mean size."""
    a = np.abs(np.where(np.isfinite(r), r, 1e12))
    return float(np.log2(1 + 2 * np.rint(np.minimum(a, 1e12))).mean() * 1.15)


def robust(A, y, rounds=6):
    """Least squares, then a few rounds that give far points less weight."""
    s = np.abs(A).max(0)
    s[s == 0] = 1
    A = A / s
    w = np.ones(len(y))
    c = None
    for _ in range(rounds):
        c = np.linalg.lstsq(A * w[:, None], y * w, rcond=None)[0]
        r = np.abs(y - A @ c)
        m = max(np.median(r), 1e-9 * np.abs(y).max(), 1e-300)
        w = 1 / np.sqrt(1 + (r / (2 * m)) ** 2)
    return c / s


class Search:
    def __init__(self, columns, n, seed=1):
        self.columns, self.n = columns, n
        rng = np.random.default_rng(seed)
        body = np.arange(n)
        self.rows = np.sort(rng.choice(body, min(n, 4000), replace=False))
        self.half = rng.permutation(len(self.rows)) < len(self.rows) // 2
        self.x, self.f, self.atoms = {}, {}, {}
        for i, c in enumerate(columns):
            if c.kind == "text":
                continue
            v = [c.v[r] for r in self.rows]
            x = np.array([math.nan if q is None else q / 10 ** c.d for q in v])
            self.x[i] = x
            self.f[i] = [] if np.isfinite(x).mean() < 0.3 else functions(c, x)
            for name in self.f[i]:
                a = approx(name, v, c.d)
                if np.nanstd(a) > 0 and not (name != "x" and np.nanmax(np.abs(a)) > 1e15):
                    self.atoms[name, i] = a

    def error(self, t, how, p, at):
        """Error of the transformed prediction p for the rows at, in steps of the column's number line."""
        col, x = self.columns[t], self.x[t][at]
        with np.errstate(all="ignore"):
            if how == 1:
                p = np.exp(np.minimum(p, 45))
            elif how == 2:
                p = np.sqrt(p)
            elif how == 3:
                return np.floor(x / 100) * 60 + x % 100 - np.rint(p)
            if col.style in (TRIM, FIXED):
                return (x - p) * 10.0 ** col.d
            step = {SIG: 10.0 ** (1 - col.extra) * 2, F32: 2.0 ** -24, F64: 2.0 ** -53}[col.style]
            return (x - p) / np.maximum(np.maximum(np.abs(x), np.abs(p)) * step, 1e-300)

    def target(self, t, how):
        x = self.x[t]
        with np.errstate(all="ignore"):
            return {0: x, 1: np.log(x), 2: x * x, 3: np.floor(x / 100) * 60 + x % 100}[how]

    def screen(self, t, y, cols, k=9):
        """The columns that say most about y: largest correlation of any function, and largest binned mutual information."""
        good = np.isfinite(y)
        yb = np.searchsorted(np.quantile(y[good], np.linspace(0, 1, 13)[1:-1]), y)
        cor, mi = {}, {}
        for c in cols:
            x = self.x[c]
            ok = good & np.isfinite(x)
            if ok.sum() < 100 or ok.mean() < 0.3:
                continue
            best = 0
            for name in self.f[c]:
                a = self.atoms.get((name, c))
                if a is None:
                    continue
                q = ok & np.isfinite(a)
                if q.sum() > 100 and a[q].std() > 0 and y[q].std() > 0:
                    with np.errstate(all="ignore"):
                        cc = np.corrcoef(a[q], y[q])[0, 1]
                    best = max(best, abs(np.nan_to_num(cc)))
            cor[c] = best
            xb = np.searchsorted(np.unique(np.quantile(x[ok], np.linspace(0, 1, 13)[1:-1])), x[ok])
            h = np.zeros((13, 13))
            np.add.at(h, (xb, yb[ok]), 1)
            h /= h.sum()
            with np.errstate(all="ignore"):
                mi[c] = np.nansum(h * np.log2(h / (h.sum(0) * h.sum(1)[:, None])))
        a = sorted(cor, key=cor.get, reverse=True)[:k]
        b = sorted(mi, key=mi.get, reverse=True)[:k]
        return sorted(set(a[:k // 2 + 2]) | set(b[:k // 2 + 2]))

    def candidates(self, t, allowed):
        """Formulas for column t over the allowed columns, best estimated price first."""
        col = self.columns[t]
        x = self.x[t]
        cols = [c for c in allowed if c != t and self.f.get(c)]
        if col.kind != "number" or len(np.unique(x[np.isfinite(x)])) < 2 or np.isfinite(x).mean() < 0.5 or not cols:
            return []
        if len(np.unique(x[np.isfinite(x)])) < 4:         # yes or no, 1 2 3: only plain sums
            return self.long(t, 0, self.target(t, 0), cols)
        hows = [0]
        simple = self.simple(t, [c for c in cols if self.columns[c].kind == "number"])
        ok = x[np.isfinite(x)]
        if (ok > 0).mean() > 0.95 and ok.max() > 3 * max(ok.min(), 1e-300):
            hows += [1, 2]
        elif ok.min() >= 0:
            hows += [2]
        if "hhmm" in self.f[t]:
            hows += [3]
        out = []
        for how in hows:
            y = self.target(t, how)
            near = self.screen(t, y, cols)
            if not near:
                continue
            out += self.greedy(t, how, y, near)
            if how in (0, 1, 3):
                out += self.long(t, how, y, cols)
        out.sort(key=lambda q: q[0])
        return simple + out[:4]

    def simple(self, t, cols):
        """One operation on one or two columns, with or without a constant factor: the three that hit most often within rounding.
        Every pair is first tried on 64 rows; those with enough hits on all sampled rows."""
        x, col = self.x[t], self.columns[t]
        have = np.flatnonzero(np.isfinite(x))
        loose = {F32: 2e-7, SIG: 10.0 ** (1 - col.extra)}.get(col.style, 1e-12)
        tol = np.maximum(0.501 * 10.0 ** -col.d, np.abs(x) * loose)
        one = [c for c in cols if ("x", c) in self.atoms]
        if not one or len(have) < 64:
            return []
        few = have[np.linspace(0, len(have) - 1, 64).astype(int)]
        X = np.column_stack([self.atoms["x", c] for c in one])[few].T
        y, e = x[few], tol[few]
        found, tried = [], set()

        def judge(names, terms):
            key = tuple(names), tuple(terms)
            if key in tried or not all(q in self.atoms for n in names for q in n):
                return
            tried.add(key)
            with np.errstate(all="ignore"):
                p = sum(c * self.col(n) for c, n in zip(terms, names))
                hit = float((np.abs(p - x) <= tol)[have].mean())
            if hit > 0.3:
                found.append((hit - 0.02 * len(names) - 0.01 * sum(len(n) for n in names), names, np.array(terms, float)))

        def pairs(P, names, free):
            """P[..., rows]: predictions of many candidates; the promising ones are judged, as they are and times a constant."""
            good = (np.abs(P - y) <= e).mean(-1) > 0.2
            for j in zip(*np.nonzero(good)):
                judge(names(*j), [1] * len(names(*j)))
            if free:
                q = np.where(np.isfinite(y / P), y / P, np.nan)
                q[(np.isfinite(q).sum(-1) < 10)] = 0
                q = np.nanmedian(q, -1)
                good = ((np.abs(P * q[..., None] - y) <= e).mean(-1) > 0.2) & ~good
                for j in zip(*np.nonzero(good)):
                    n = names(*j)
                    if not all(q in self.atoms for q in n[0]):
                        continue
                    with np.errstate(all="ignore"):
                        f = x / self.col(n[0])
                    f = f[np.isfinite(f)]
                    if len(f) > 50:
                        judge(n, [np.median(f)])
        with np.errstate(all="ignore"):
            for name, P in (("x", X), ("1/x", 1 / X), ("x^2", X * X)):
                pairs(P, lambda i, name=name: [((name, one[i]),)], True)
            d = y - X
            d = np.nanmedian(np.where(np.isfinite(d), d, np.nan), -1) if np.isfinite(d).any(-1).all() else np.zeros(len(one))
            for i in np.flatnonzero((np.abs(X + d[:, None] - y) <= e).mean(-1) > 0.2):
                judge([(("x", one[i]),), ()], [1, d[i]])
            A, B = X[:, None, :], X[None, :, :]
            for sign, P in (((1, 1), A + B), ((1, -1), A - B)):
                good = (np.abs(P - y) <= e).mean(-1) > 0.2
                for i, j in zip(*np.nonzero(good)):
                    if i != j and (sign[1] < 0 or i < j):
                        judge([(("x", one[i]),), (("x", one[j]),)], list(sign))
            for f, g, P in (("x", "x", A * B), ("x", "1/x", A / B), ("x^2", "x", A * A * B), ("x^2", "1/x", A * A / B),
                            ("x", "sqrt", A * np.sqrt(np.abs(B)))):
                names = lambda i, j, f=f, g=g: [((f, one[i]), (g, one[j]))]
                P[np.arange(len(one)), np.arange(len(one))] = np.nan
                pairs(P, names, True)
        found.sort(key=lambda q: -q[0])
        return [(0.0, 0, q[1], q[2]) for q in found[:3]]

    def eval(self, t, how, names, ok, test):
        A = np.column_stack([self.col(n) for n in names])
        good = ok & np.isfinite(A).all(1)
        tr, te = good & ~test, good & test
        if tr.sum() < 10 * len(names) + 20 or te.sum() < 20 or good.sum() < 0.5 * ok.sum():
            return None
        try:
            c = robust(A[tr], self.target(t, how)[tr])
        except np.linalg.LinAlgError:
            return None
        return price(self.error(t, how, A[te] @ c, te)), c, good

    def col(self, n):
        if not n:
            return np.ones(len(self.rows))
        a = self.atoms[n[0]]
        return a if len(n) == 1 else a * self.atoms[n[1]]

    def greedy(self, t, how, y, near):
        ok = np.isfinite(y)
        atoms = [(n, c) for (n, c) in self.atoms if c in near]
        names = [(a,) for a in atoms]
        for i, a in enumerate(atoms):
            for b in atoms[i + 1:]:
                if a[1] != b[1] or (a[0], b[0]) in (("sin", "cos"), ("cos", "sin")):
                    names.append((a, b))
        if not names:                                    # e.g. a date column with one date: functions, but none that varies
            return []
        M = np.column_stack([self.col(n) for n in names]).astype(np.float32)
        with np.errstate(all="ignore"):
            bad = ~np.isfinite(M)
            mean = np.where(bad, 0, M).sum(0) / np.maximum(1, (~bad).sum(0))
            M -= mean
            M[bad] = 0
            train = ok & ~self.half
            M = M[train]
            sd = np.sqrt((M.astype(np.float64) ** 2).sum(0))
            M /= np.where((sd > 0) & np.isfinite(sd), sd, np.inf).astype(np.float32)
        M[~np.isfinite(M)] = 0
        base = self.eval(t, how, [()], ok, self.half)
        if base is None:
            return []
        beams = [(base[0], [()], base[1])]
        out = []
        for step in range(MAX_TERMS):
            trial = {}
            for cost, have, c in beams:
                A = np.column_stack([self.col(n) for n in have])[train]
                r = y[train] - A @ c
                r[~np.isfinite(r)] = 0
                lo, hi = np.quantile(r, [0.01, 0.99])
                for res in (np.clip(r, lo, hi), np.sign(r)) if step else (np.clip(r, lo, hi),):
                    res = res - res.mean()
                    score = np.abs(M.T @ res.astype(np.float32))
                    for j in np.argsort(-score)[:12]:
                        if names[j] in have:
                            continue
                        new = have + [names[j]]
                        key = frozenset(new)
                        if key not in trial:
                            trial[key] = new
            scored = []
            for new in trial.values():
                for v in ([new, [n for n in new if n]] if step < 2 else [new]):
                    e = self.eval(t, how, v, ok, self.half)
                    if e:
                        scored.append((e[0], v, e[1]))
            scored.sort(key=lambda q: q[0])
            if not scored or scored[0][0] > beams[0][0] - 0.03:
                break
            beams = scored[:3] if step < 2 else scored[:1]
            out += [(q[0], how, q[1], q[2]) for q in beams]
            if beams[0][0] < 0.02:
                break
        return out

    def long(self, t, how, y, cols):
        """Plain sum of many columns, then dropping terms that do not matter."""
        name = {0: "x", 1: "log", 3: "hhmm"}[how]
        ok = np.isfinite(y)
        names = [()] + [((name, c),) for c in cols if (name, c) in self.atoms and np.isfinite(self.atoms[name, c][ok]).mean() > 0.95]
        if how == 3:
            names += [((("x", c)),) for c in cols if ("x", c) in self.atoms and np.isfinite(self.atoms["x", c][ok]).mean() > 0.95]
        if len(names) < 3:
            return []
        if len(names) > LONG:
            train = ok & ~self.half
            with np.errstate(all="ignore"):
                cor = {n: abs(np.corrcoef(np.nan_to_num(self.col(n)[train]), y[train])[0, 1]) for n in names[1:]}
            names = [()] + sorted(cor, key=lambda n: -np.nan_to_num(cor[n]))[:LONG - 1]
        e = self.eval(t, how, names, ok, self.half)
        while e and len(names) > 2:
            A = np.column_stack([self.col(n) for n in names])
            size = np.nan_to_num(np.abs(e[1]) * np.nanstd(A, axis=0))
            size[[i for i, n in enumerate(names) if not n]] = np.inf
            j = int(np.argmin(size))
            less = names[:j] + names[j + 1:]
            q = self.eval(t, how, less, ok, self.half)
            if q is None or q[0] > e[0] + 0.02:
                break
            names, e = less, q
        out = [(e[0], how, names, e[1])] if e else []
        less = [n for n in names if n]
        if e and len(less) < len(names):
            q = self.eval(t, how, less, ok, self.half)
            if q and q[0] <= e[0] + 0.05:
                out.append((q[0], how, less, q[1]))
        return out

    def shorten(self, t, how, names, c):
        """Coefficients with as few digits as possible: each tried as small fraction, then as ever longer decimals."""
        A = np.column_stack([self.col(n) for n in names])
        ok = np.isfinite(A).all(1) & np.isfinite(self.target(t, how))
        A, y = A[ok], self.target(t, how)[ok]
        def cost(c):
            return price(self.error(t, how, A @ c, ok)) * self.n
        c = min((robust(A, y), np.asarray(c, float)), key=cost)
        best = cost(c)
        done = [Fraction(0)] * len(c)
        fixed = np.zeros(len(c), bool)
        c = c.copy()
        for j in np.argsort(-np.abs(c) * np.abs(A).max(0)):
            options = set()
            for q in (1, 2, 3, 4, 6, 7, 10, 12, 60, 100):
                options.add(Fraction(round(float(c[j]) * q), q))
            for digits in range(1, 18):
                options.add(Fraction(Decimal(f"{float(c[j]):.{digits - 1}e}")))
            options = sorted(options, key=lambda f: len(coefficient(f)))
            pick, pick_cost, worse = None, None, 0
            for f in options:
                if worse > 6:
                    break
                trial = c.copy()
                trial[j] = float(f)
                free = ~fixed
                free[j] = False
                if free.any() and len(y) > 50 and len(c) <= MAX_TERMS:
                    trial[free] = robust(A[::2, free], y[::2] - A[::2, ~free] @ trial[~free], 2)
                k = cost(trial) + 8 * len(coefficient(f))
                worse += 1
                if pick is None or k < pick_cost - 1e-9:
                    if pick is None or k < pick_cost - 8:
                        worse = 0
                    pick, pick_cost, pick_c = f, k, trial
            done[j], c = pick, pick_c
            fixed[j] = True
        terms = [(f, n) for f, n in zip(done, names) if f]
        return Formula(t, how, terms) if any(n for _, n in terms) else None


# ---------------------------------------------------------------- container

def load(data):
    found = auto_table.detect(data[:1 << 20])
    best = None
    if not found:                                        # delimiters inside quotes hide the columns from it
        for delim in (b",", b"\t", b";"):
            rows = split(data, delim)
            counts = {}
            for r in rows:
                counts[len(r)] = counts.get(len(r), 0) + 1
            k = max(counts, key=counts.get)
            if k >= 3 and counts[k] >= 0.9 * len(rows):
                return delim, rows, k
        return None
    for d, _ in found:
        delim = bytes([d])
        rows = split(data, delim)
        counts = {}
        for r in rows:
            counts[len(r)] = counts.get(len(r), 0) + 1
        k = max(counts, key=counts.get)
        if k >= 2 and (best is None or counts[k] * k > best[0]):
            best = (counts[k] * k, delim, rows, k)
    if best is None:
        return None
    return best[1:]


def columns_of(rows, k, formats=None):
    body = [r for r in rows if len(r) == k]
    cells = list(zip(*body))
    return body, [Column(c, formats and formats[i]) for i, c in enumerate(cells)]


def replace(body, columns, formula, predictions=None):
    """New cells of the target column."""
    col = columns[formula.target]
    p = predictions or formula.predictions(columns, len(body))
    out = []
    for r, v, q in zip(body, col.v, p):
        c = r[formula.target]
        out.append(c if q is None else ESC + c if v is None else b"%d" % rank(col.spot(v), col.place(q)))
    return out


def packed(c):
    return bytes([c.d | (128 if c.kind == "date" else 0), c.style << 5 | c.extra])


def read_format(t, at):
    return ("date" if t[at] & 128 else "number", t[at] & 127, t[at + 1] >> 5, t[at + 1] & 31), at + 2


def stream(delim, k, formulas, columns, rows, cells):
    """The table with the cells of the predicted columns replaced, after a header with the formulas."""
    head = MAGIC + delim + varint(k) + varint(len(formulas))
    for f in formulas:
        head += f.pack() + packed(columns[f.target])
    used = sorted({p for f in formulas for p in f.parents()} - {f.target for f in formulas})
    head += varint(len(used))
    for p in used:                                       # numbers of the plain parents: decimals and style
        head += varint(p) + packed(columns[p])
    new, i = [], 0
    for r in rows:
        if len(r) == k:
            q = list(r)
            for t, x in cells.items():
                q[t] = x[i]
            new.append(q)
            i += 1
        else:
            new.append(r)
    return head + join(new, delim)


def decode(t):
    if t[:1] == b"\0":
        return t[1:]
    assert t[:3] == MAGIC
    delim = t[3:4]
    k, at = read_varint(t, 4)
    n, at = read_varint(t, at)
    formulas, formats = [], {}
    for _ in range(n):
        f, at = unpack(t, at)
        formats[f.target], at = read_format(t, at)
        formulas.append(f)
    m, at = read_varint(t, at)
    for _ in range(m):
        p, at = read_varint(t, at)
        formats[p], at = read_format(t, at)
    rows = split(t[at:], delim)
    body = [r for r in rows if len(r) == k]
    targets = {f.target for f in formulas}
    columns = {c: Column([r[c] for r in body], formats[c]) for c in formats if c not in targets}
    todo = list(formulas)
    while todo:
        f = next(f for f in todo if all(p in columns for p in f.parents()))
        todo.remove(f)
        col = Column([], formats[f.target])
        holder = dict(columns)
        holder[f.target] = col
        cells = []
        for r, q in zip(body, f.predictions(holder, len(body))):
            c = r[f.target]
            cells.append(c if q is None else c[1:] if c[:1] == ESC else col.text(unrank(int(c), col.place(q))))
        col.read(cells)
        columns[f.target] = col
        for r, c in zip(body, cells):
            r[f.target] = c
    return join(rows, delim)


def descends(formulas, a, b):
    """Is column a computed, directly or not, from column b?"""
    by = {f.target: f.parents() for f in formulas}
    stack, seen = [a], set()
    while stack:
        q = stack.pop()
        if q == b:
            return True
        if q not in seen:
            seen.add(q)
            stack += by.get(q, [])
    return False


def route(data, delim, fields, cap):
    """auto_table.route, the same bytes, without a Python loop."""
    b = np.frombuffer(data, np.uint8)
    n = np.arange(len(b))
    line, end = b == 10, b == delim
    start = np.concatenate([[0], np.flatnonzero(line | end) + 1])
    c = n - start[np.concatenate([[0], np.cumsum(line | end)[:-1]])]
    seen = np.concatenate([[0], np.cumsum(end)[:-1]])
    first = np.concatenate([[0], np.flatnonzero(line) + 1])
    first = first[np.concatenate([[0], np.cumsum(line)[:-1]])]
    f = np.minimum(seen - seen[np.minimum(first, len(b) - 1)], fields - 1)
    lane = f * cap + np.minimum(c, cap - 1) if cap else f
    k = fields * (cap or 1)
    head = bytes([1, delim, cap]) + fields.to_bytes(2, "little") + b"\0\0\0"
    return head + np.bincount(lane, minlength=k).astype("<u4").tobytes() + b[np.argsort(lane, kind="stable")].tobytes()


def lz(b):
    return len(lzma.compress(b, preset=6))


def cell_cost(cells):
    """Size of one column alone (xz): a cheap first judgement."""
    return lz(b"\n".join(cells))


def encode(data, log=None, accept=None):
    """Transformed stream and a report. accept(stream bytes) -> size decides; default: xz of the automatic layout."""
    none = {"columns": 0, "formulas": [], "tried": 0}
    got = load(data)
    if not got:
        return b"\0" + data, none
    delim, rows, k = got
    body, columns = columns_of(rows, k)
    n = len(body)
    if n < 100:
        return b"\0" + data, none
    names = [c.decode("utf-8", "replace").strip().strip('"') for c in body[0]]
    if any(NUM.fullmatch(c) for c in body[0]):            # no header line
        names = [f"column{i}" for i in range(k)]
    _, layout = auto_table.encode(data)

    def size(s):
        return min(lz(s), lz(route(s, *layout))) if layout else lz(s)
    size = accept or size
    s = Search(columns, n)
    numeric = [c for c in s.x]
    best = size(b"\0" + data)
    start = best
    formulas, cells, tried = [], {}, 0
    pending = []
    plain = {}

    def propose(t, allowed):
        """The candidate formula for t that makes its column cheapest."""
        seen, top = set(), None
        c = s.candidates(t, allowed)
        if not c:
            return None
        if t not in plain:
            plain[t] = cell_cost([r[t] for r in body])
        for cost, how, nm, co in c:
            f = s.shorten(t, how, nm, co)
            if f is None or f.key() in seen:
                continue
            seen.add(f.key())
            q = replace(body, columns, f)
            gain = plain[t] - cell_cost(q) - len(f.pack())
            if top is None or gain > top[0]:
                top = (gain, f, q)
        return top

    for t in numeric:
        p = propose(t, numeric)
        if p and p[0] > 0:
            pending.append(p)
    blocked = {}
    while pending:
        pending.sort(key=lambda q: -q[0])
        gain, f, q = pending.pop(0)
        if any(descends(formulas, p, f.target) for p in f.parents()):
            if blocked.get(f.target, 0) >= 2:
                continue
            blocked[f.target] = blocked.get(f.target, 0) + 1
            p = propose(f.target, [c for c in numeric if not descends(formulas, c, f.target)])
            if p and p[0] > 0:
                pending.append(p)
            continue
        tried += 1
        margin = max(16, MARGIN * best)
        trial = dict(cells)
        trial[f.target] = q
        b = size(stream(delim, k, formulas + [f], columns, rows, trial))
        if b < best - margin:                            # must also beat the same ranks around a constant: that is no formula
            g = constant(columns, f.target)
            trial_constant = dict(cells)
            trial_constant[f.target] = replace(body, columns, g)
            bar = min(best, size(stream(delim, k, formulas + [g], columns, rows, trial_constant)))
            if b < bar - margin:                         # and the same predictions given to the wrong rows
                trial_mixed = dict(cells)
                trial_mixed[f.target] = replace(body, columns, f, mixed(f.predictions(columns, n)))
                bar = min(bar, size(stream(delim, k, formulas + [f], columns, rows, trial_mixed)))
        else:
            bar = best
        if log:
            log(f"{best} -> {b} (constant {bar})  {f.show(names)}")
        if b < bar - margin:
            best, cells, formulas = b, trial, formulas + [f]
    info = {"columns": k, "rows": n, "tried": tried, "delimiter": delim.decode(), "gate_before": start, "gate_after": best,
            "formulas": [{"text": f.show(names), "target": f.target, "parents": f.parents(), "header_bytes": len(f.pack()) + 1,
                          "rank0": rank0(cells[f.target])} for f in formulas]}
    if not formulas:
        return b"\0" + data, info
    out = stream(delim, k, formulas, columns, rows, cells)
    assert decode(out) == data
    info["_formulas"] = formulas
    return out, info


def constant(columns, t):
    """The same ranks around the median, with no other column."""
    col = columns[t]
    v = sorted(q for q in col.v if q is not None)
    return Formula(t, 0, [(Fraction(v[len(v) // 2], 10 ** col.d), ())])


def mixed(p, seed=11):
    """The predictions shuffled over the rows that have one."""
    at = [i for i, q in enumerate(p) if q is not None]
    to = list(at)
    random.Random(seed).shuffle(to)
    p = list(p)
    for i, q in zip(at, [p[j] for j in to]):
        p[i] = q
    return p


def rank0(cells):
    d = [c for c in cells if c.isdigit()]
    return round(sum(c == b"0" for c in d) / max(1, len(d)), 4)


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
