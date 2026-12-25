"""Hints: the model is shown columns that the decoder can compute by itself, so they cost nothing.

A formula found between columns (formulas.py, recurrences.py) gives a guess of a cell in every row. Ranks (formulas.py) replace the
cell by its distance from the guess, and with that they throw away what the cell's own column would have told the compressor. Here the
cell stays as it is. The guess is handed to our context mixer (mixer.py, CM3_HINT) as a hint: the mixer reads it next to the
cell but does not code it. The decoder computes the same hint from the cells it has already decoded, and only then asks the mixer for
the cell. A second hint is the value the column had the last time the cells the formula uses were the same.

A guessed column moves to the right only when it stands left of a column its formula needs; rows that are not regular stay as they are.

The encoder makes four archives and keeps the smallest: the table as it is (mode 0), with hints (mode 1), with ranks (mode 2: the cells
replaced by their ranks around the guess, as in formulas.py), and with ranks and the columns in the order of the hints (mode 3).
Modes 2 and 3 were added after the held-out run.

Archive: HN2, mode (+ 16: the mixer predicts numbers as numbers), table size class of the mixer, 4 bytes of the SHA-256 of the table; mode 1:
which hints, the formulas; then the mixer's archive. encode decodes what it made before it writes it.

    python3 -m tabhints encode IN OUT | decode IN OUT
"""
import hashlib
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from . import formulas as S
from . import mixer as M
from . import recurrences as R

MAGIC = b"HN2"
KINDS = ("", "f", "l", "fl")                             # which hints: f the formula's guess, l the last value seen with the same parent cells
SEARCH = 2 << 20                                         # the formulas are searched in the first 2 MiB
FIELD = re.compile(rb"[,\t;]")                           # what the mixer takes for the end of a field
FIRST = re.compile(rb" *(.?)", re.S)                    # the first character of a field that is not a space
NUMBERS = 16                                             # in the mode byte


class Cells:
    """The fields of a row as the mixer sees them; the same rule as ../cm3/cells.hpp, or any of , tab ; without quotes for the older settings."""

    def __init__(self, quotes):
        self.quotes, self.field, self.first = quotes, FIELD, True

    def row(self, line, whole=True):
        """The fields of a line (whole False: of its part so far)."""
        out = self.split(line)
        if whole and self.first:
            self.first = False
            if self.quotes and not FIELD.search(line) and re.search(rb"[| ]", line):
                self.field = re.compile(rb"\|" if b"|" in line else b" ")
        return out

    def split(self, line):
        if not self.quotes or b'"' not in line and b"'" not in line:
            return self.field.split(line)
        out, at, opened, quote = [], 0, False, FIRST.match(line).group(1)
        for m in re.finditer(b"[\"']|" + self.field.pattern, line):
            if m.group() in (b'"', b"'"):
                opened ^= m.group() == quote
            elif not opened:
                out.append(line[at:m.start()])
                at = m.end()
                quote = FIRST.match(line, at).group(1)
        out.append(line[at:])
        return out


def read_head(t, at=0):
    """delimiter, columns, formulas, number formats; the header of a formula stream after its magic."""
    delim = t[at:at + 1]
    k, at = S.read_varint(t, at + 1)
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
    return delim, k, formulas, formats, at


def arrange(formulas, k):
    """Order of the columns in the stream: a target moves right after the last column it needs, if that one is to its right."""
    order = list(range(k))
    for f in formulas:                                   # every parent in the same row is final before its child
        need = [order.index(p) for p in f.parents() if p < k]
        at = order.index(f.target)
        if need and max(need) > at:
            order.insert(max(need), order.pop(at))
    return order


class Hinter:
    """The hints of every cell, from the cells before it. Encoder and decoder run the same code on the same bytes."""

    def __init__(self, head, kinds, quotes=True):
        self.cells = Cells(quotes)
        self.delim, self.k, formulas, formats, _ = read_head(head)
        k = self.k
        formulas = R.order(formulas, k)
        self.order = arrange(formulas, k)
        self.pos = {c: i for i, c in enumerate(self.order)}
        col = {c: S.Column([], formats[c]) for c in formats}
        for c in list(formats):                          # the format of a column of the row above comes under its number + k
            if c >= k and c - k not in col:
                col[c - k] = S.Column([], formats[c])
        every = {p: S.Column([], col[p - k].format()) if p >= k and p not in col else col[p] for f in formulas for p in f.parents()}
        every.update({f.target: col[f.target] for f in formulas})
        self.needed = sorted({p % k if p >= k else p for f in formulas for p in f.parents()} | {f.target for f in formulas})
        self.read = {c: {"number": col[c].value, "date": S.iso}[col[c].kind] for c in self.needed}
        self.targets = {self.pos[f.target]: (f, R.Row(f, every), col[f.target], {}) for f in formulas}
        for f in formulas:
            assert all(self.pos[p] < self.pos[f.target] for p in f.parents() if p < k)
        self.kinds, self.slots = kinds, len(kinds)
        self.spec = ",".join(f"{i}:{self.slots}" for i in sorted(self.targets))
        self.last = dict.fromkeys(self.needed)           # exact values of the last regular row, and its cells
        self.above = None
        self.now = {}

    def value(self, cells, c):
        if c not in self.now:
            self.now[c] = self.read[c](cells[self.pos[c]])
        return self.now[c]

    def key(self, f, cells):
        return tuple(cells[self.pos[p]] if p < self.k else self.above[self.pos[p - self.k]] if self.above else b"" for p in f.parents())

    def hints(self, cells):
        """Hint lines of the field after these cells of the row (they are the fields the mixer has seen in this row)."""
        f, predict, col, seen = self.targets[len(cells)]
        if any(c.count(b'"') & 1 for c in cells):        # a quoted delimiter has shifted the fields: no hints in this row
            return [b""] * self.slots
        out = []
        if "f" in self.kinds:
            q = predict(lambda p: self.last[p - self.k] if p >= self.k else self.value(cells, p))
            out.append(b"" if q is None or col.kind != "number" else col.text(S.unrank(0, col.place(q))))
        if "l" in self.kinds:
            out.append(seen.get(self.key(f, cells), b""))
        return out

    def row(self, cells):
        """A whole row has gone by."""
        self.now = {}
        if len(cells) != self.k or any(c.count(b'"') & 1 for c in cells):
            return
        if "l" in self.kinds:
            for i, (f, _, _, seen) in self.targets.items():
                seen[self.key(f, cells)] = cells[i]
        self.last = {c: self.read[c](cells[self.pos[c]]) for c in self.needed}
        self.above = cells

    def asked(self, text):
        """(field, its hints) for every field with hints, in the order in which the mixer meets them."""
        out, rows = [], text.split(b"\n")
        for j, r in enumerate(rows):
            cells = self.cells.row(r, j < len(rows) - 1)
            if j == len(rows) - 1 and not cells[-1]:      # no newline at the end: an empty last field never starts
                cells.pop()
            out += [(i, self.hints(cells[:i])) for i in sorted(self.targets) if i < len(cells)]
            if j < len(rows) - 1:
                self.row(cells)
        return out

    def lines(self, text):
        return b"".join(x + b"\n" for _, hints in self.asked(text) for x in hints)

    def serve(self, process):
        """Answer the decoding mixer: it sends the bytes decoded since its last question, then waits for the hints of the next field."""
        pipe, send, tail = process.stdout, process.stdin, b""
        while True:
            n = pipe.read(4)
            if len(n) < 4:
                return
            tail += pipe.read(int.from_bytes(n, "little"))
            *done, tail = tail.split(b"\n")
            for r in done:
                self.row(self.cells.row(r))
            send.write(b"".join(x + b"\n" for x in self.hints(self.cells.row(tail, False)[:-1])))
            send.flush()


def layout(data, delim, k, order):
    rows = S.split(data, delim)
    return S.join([[r[c] for c in order] if len(r) == k else r for r in rows], delim)


def unlayout(text, delim, k, order):
    back = sorted(range(k), key=order.__getitem__)
    rows = S.split(text, delim)
    return S.join([[r[c] for c in back] if len(r) == k else r for r in rows], delim)


def squeeze(text, bits, work, hinter=None, lines=None, arm=M.NUMBERS):
    """The mixer's archive of a stream; lines replaces the hinter's own hints (controls)."""
    a, b = work / "in", work / "out"
    a.write_bytes(text)
    if hinter and not hinter.slots:                       # the moved columns alone
        hinter = None
    env = M.settings(bits, arm, hinter.slots if hinter else 0)
    if hinter:
        (work / "hints").write_bytes(hinter.lines(text) if lines is None else lines)
        env.update(CM3_HINT=hinter.spec, CM3_HINT_PATH=str(work / "hints"))
    M.run("c", a, b, env)
    return b.read_bytes()


def unsqueeze(archive, bits, work, hinter=None, arm=M.NUMBERS):
    a, b = work / "in", work / "out"
    a.write_bytes(archive)
    if not hinter or not hinter.slots:
        M.run("d", a, b, M.settings(bits, arm))
        return b.read_bytes()
    env = dict(M.settings(bits, arm, hinter.slots), CM3_HINT=hinter.spec)
    with subprocess.Popen([M.CM3, "d", a, b], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as p:
        hinter.serve(p)
        p.stdin.close()
    if p.returncode:
        raise ValueError("the mixer failed")
    return b.read_bytes()


def formulas_of(data, above=False, log=None):
    """Header of the formula stream of the first 2 MiB, or None."""
    piece = data if len(data) <= SEARCH else data[:data.rfind(b"\n", 0, SEARCH) + 1]
    out, _ = (R.encode(piece, log=log) if above else S.encode(piece, log=log))
    if out[:1] == b"\0":
        return None
    return out[3:read_head(out, 3)[4]]


def start(mode, bits, data, arm):
    return MAGIC + bytes([mode + NUMBERS * ("CM3_NUMBERS" in arm), bits]) + hashlib.sha256(data).digest()[:4]


def pack(data, head, kinds, work, lines=None, arm=M.NUMBERS):
    """Archive with these formulas as hints (head None: the table as it is; kinds "": only the columns moved)."""
    bits = M.size_class(len(data))
    if head is None:
        return start(0, bits, data, arm) + squeeze(data, bits, work, arm=arm)
    h = Hinter(head, kinds, "CM3_NUMBERS" in arm)
    text = layout(data, h.delim, h.k, h.order)
    if unlayout(text, h.delim, h.k, h.order) != data:    # a lone quote can glue cells together differently after the move
        return pack(data, None, "", work, arm=arm)
    return start(1, bits, data, arm) + bytes([KINDS.index(kinds)]) + S.varint(len(head)) + head + squeeze(text, bits, work, h, lines, arm)


def ranks(data, head):
    """The stream of formulas.py (or recurrences.py) with these formulas on the whole table, or None."""
    delim, k, formulas, _, _ = read_head(head)
    got = S.load(data)
    if not got or got[0] != delim or got[2] != k:
        return None
    rows = got[1]
    body, plain = S.columns_of(rows, k)
    above = any(p >= k for f in formulas for p in f.parents())
    columns = plain + ([S.Column([b""] + [r[c] for r in body[:-1]], plain[c].format()) for c in range(k)] if above else [])
    cells = {f.target: S.replace(body, columns, f) for f in formulas}
    out = (R.stream if above else S.stream)(delim, k, formulas, columns, rows, cells)
    return out if (R.decode if above else S.decode)(out) == data else None


def pack_ranks(data, head, work, moved=False, arm=M.NUMBERS):
    """Ranks (mode 2), or ranks with the columns moved as for the hints (mode 3)."""
    s = ranks(data, head)
    if s is None:
        return None
    if moved:
        h = Hinter(head, "")
        at = read_head(s, 3)[4]
        t = s[:at] + layout(s[at:], h.delim, h.k, h.order)
        if s[:at] + unlayout(t[at:], h.delim, h.k, h.order) != s:
            return None
        s = t
    bits = M.size_class(len(data))
    return start(3 if moved else 2, bits, data, arm) + squeeze(s, bits, work, arm=arm)


def encode(data, work, above=False, kinds="fl", log=None, arm=M.NUMBERS):
    """The smallest of the table as it is, with hints, and with ranks; decoded and compared before it is returned."""
    tries = [pack(data, None, "", work, arm=arm)]
    head = formulas_of(data, above, log)
    if head is not None:
        tries += [pack(data, head, kinds, work, arm=arm), pack_ranks(data, head, work, arm=arm), pack_ranks(data, head, work, True, arm)]
    best = min((a for a in tries if a is not None), key=len)
    if decode(best, work) != data:
        raise ValueError("the archive does not decode to the input")
    return best


def decode(t, work):
    if t[:3] == b"HN1":
        raise ValueError("an archive of the first version (HN1): decode it with that version")
    if t[:3] != MAGIC or len(t) < 9 or t[3] & 15 > 3 or t[3] > 19 or t[4] not in (18, 20):     # the two sizes pack() writes
        raise ValueError("not an archive")
    mode, bits, arm = t[3] & 15, t[4], M.NUMBERS if t[3] & NUMBERS else M.TOLD
    try:
        data = unpack(t[9:], mode, bits, work, arm)
    except (IndexError, KeyError, AssertionError, OSError) as e:
        raise ValueError("damaged archive") from e
    if hashlib.sha256(data).digest()[:4] != t[5:9]:
        raise ValueError("damaged archive")
    return data


def unpack(t, mode, bits, work, arm):
    if mode == 0:
        return unsqueeze(t, bits, work, arm=arm)
    if mode in (2, 3):
        s = unsqueeze(t, bits, work, arm=arm)
        if mode == 3:
            at = read_head(s, 3)[4]
            h = Hinter(s[3:at], "")
            s = s[:at] + unlayout(s[at:], h.delim, h.k, h.order)
        return (R.decode if s[:3] == R.MAGIC else S.decode)(s)
    n, at = S.read_varint(t, 1)
    h = Hinter(t[at:at + n], KINDS[t[0]], "CM3_NUMBERS" in arm)
    return unlayout(unsqueeze(t[at + n:], bits, work, h, arm), h.delim, h.k, h.order)


def main():
    a = sys.argv
    if len(a) != 4 or a[1] not in ("encode", "decode"):
        sys.exit("usage: python3 -m tabhints encode IN OUT | decode IN OUT")
    try:
        with TemporaryDirectory(dir=Path(a[3]).resolve().parent) as td:
            data = Path(a[2]).read_bytes()
            out = encode(data, Path(td), log=lambda m: print(m, flush=True)) if a[1] == "encode" else decode(data, Path(td))
    except (ValueError, OSError) as e:
        sys.exit(f"tabhints: {e}")
    Path(a[3]).write_bytes(out)


if __name__ == "__main__":
    main()
