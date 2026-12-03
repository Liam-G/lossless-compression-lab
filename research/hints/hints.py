"""Hints: the model is shown columns that the decoder can compute by itself, so they cost nothing.

A formula found between columns (../formula-search, ../recurrences) gives a guess of a cell in every row. The older codecs replace the
cell by its distance from the guess, and with that they throw away what the cell's own column would have told the compressor. Here the
cell stays as it is. The guess is handed to our context mixer (../context-mixer, CM3_HINT) as a hint: the mixer reads it next to the
cell but does not code it. The decoder computes the same hint from the cells it has already decoded, and only then asks the mixer for
the cell. A second hint is the value the column had the last time the cells the formula uses were the same.

A guessed column moves to the right only when it stands left of a column its formula needs; rows that are not regular stay as they are.

The encoder makes four archives and keeps the smallest: the table as it is (mode 0), with hints (mode 1), the old way (mode 2: the cells
replaced by their ranks around the guess, as in ../formula-search), and the old way with the columns in the order of the hints (mode 3).
Modes 2 and 3 were added after the held-out run.

Archive: HN1, mode, table size class of the mixer; mode 1: which hints, the formulas; then the mixer's archive.

    python3 hints.py encode IN OUT | decode IN OUT
"""
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
for d in ("context-mixer", "lattice-prediction", "formula-search", "recurrences"):
    sys.path.insert(0, str(HERE.parent / d))
import recurrences as R  # noqa: E402

S = R.S
MAGIC = b"HN1"
CM3 = HERE.parent / "build/cm3"
CLEAN = {k: v for k, v in os.environ.items() if not k.startswith("CM3_")}
MODEL = dict(CM3_SLOT="4", CM3_LSTM="0", CM3_MCAND="32", CM3_M2="1", CM3_L2="6", CM3_L2LR="0.00015", CM3_COLMIX="1")
COLUMNS = "w1o2,s24,st1,cf,cfp,cfa,cfl,cfn,cra"         # the settings of ../context-mixer/columns_eval.py, arm "columns"
CONTEXTS = ("", ",h,hf,ho", ",h,hf,ho,hb,hbf,hbo")      # by hints per cell
KINDS = ("", "f", "l", "fl")                             # which hints: f the formula's guess, l the last value seen with the same parent cells
SEARCH = 2 << 20                                         # the formulas are searched in the first 2 MiB
FIELD = re.compile(rb"[,\t;]")                           # what the mixer takes for the end of a field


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

    def __init__(self, head, kinds):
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
            cells = FIELD.split(r)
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
                self.row(FIELD.split(r))
            send.write(b"".join(x + b"\n" for x in self.hints(FIELD.split(tail)[:-1])))
            send.flush()


def layout(data, delim, k, order):
    rows = S.split(data, delim)
    return S.join([[r[c] for c in order] if len(r) == k else r for r in rows], delim)


def unlayout(text, delim, k, order):
    back = sorted(range(k), key=order.__getitem__)
    rows = S.split(text, delim)
    return S.join([[r[c] for c in back] if len(r) == k else r for r in rows], delim)


def settings(bits, slots=0):
    return {**CLEAN, **MODEL, "CM3_BITS": str(bits), "CM3_ADD": COLUMNS + CONTEXTS[slots]}


def squeeze(text, bits, work, hinter=None, lines=None):
    """The mixer's archive of a stream; lines replaces the hinter's own hints (controls)."""
    a, b = work / "in", work / "out"
    a.write_bytes(text)
    if hinter and not hinter.slots:                       # the moved columns alone
        hinter = None
    env = settings(bits, hinter.slots if hinter else 0)
    if hinter:
        (work / "hints").write_bytes(hinter.lines(text) if lines is None else lines)
        env.update(CM3_HINT=hinter.spec, CM3_HINT_PATH=str(work / "hints"))
    subprocess.run([CM3, "c", a, b], env=env, check=True, stdout=subprocess.DEVNULL)
    return b.read_bytes()


def unsqueeze(archive, bits, work, hinter=None):
    a, b = work / "in", work / "out"
    a.write_bytes(archive)
    if not hinter or not hinter.slots:
        subprocess.run([CM3, "d", a, b], env=settings(bits), check=True, stdout=subprocess.DEVNULL)
        return b.read_bytes()
    env = dict(settings(bits, hinter.slots), CM3_HINT=hinter.spec)
    with subprocess.Popen([CM3, "d", a, b], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as p:
        hinter.serve(p)
        p.stdin.close()
    if p.returncode:
        raise ValueError("the mixer failed")
    return b.read_bytes()


def size_class(n):
    return 18 if n <= 4 << 20 else 20


def formulas_of(data, above=False, log=None):
    """Header of the formula stream of the first 2 MiB, or None."""
    piece = data if len(data) <= SEARCH else data[:data.rfind(b"\n", 0, SEARCH) + 1]
    out, _ = (R.encode(piece, log=log) if above else S.encode(piece, log=log))
    if out[:1] == b"\0":
        return None
    return out[3:read_head(out, 3)[4]]


def pack(data, head, kinds, work, lines=None):
    """Archive with these formulas as hints (head None: the table as it is; kinds "": only the columns moved)."""
    bits = size_class(len(data))
    if head is None:
        return MAGIC + bytes([0, bits]) + squeeze(data, bits, work)
    h = Hinter(head, kinds)
    text = layout(data, h.delim, h.k, h.order)
    if unlayout(text, h.delim, h.k, h.order) != data:    # a lone quote can glue cells together differently after the move
        return pack(data, None, "", work)
    return MAGIC + bytes([1, bits, KINDS.index(kinds)]) + S.varint(len(head)) + head + squeeze(text, bits, work, h, lines)


def ranks(data, head):
    """The old way: the stream of ../formula-search (or ../recurrences) with these formulas on the whole table, or None."""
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


def pack_ranks(data, head, work, moved=False):
    """The old way (mode 2), or the old way with the columns moved as for the hints (mode 3)."""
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
    bits = size_class(len(data))
    return MAGIC + bytes([3 if moved else 2, bits]) + squeeze(s, bits, work)


def encode(data, work, above=False, kinds="fl", log=None):
    """The smallest of the table as it is, with hints, and the old way."""
    plain = pack(data, None, "", work)
    head = formulas_of(data, above, log)
    if head is None:
        return plain
    tries = [plain, pack(data, head, kinds, work), pack_ranks(data, head, work), pack_ranks(data, head, work, moved=True)]
    return min((a for a in tries if a is not None), key=len)


def decode(t, work):
    assert t[:3] == MAGIC
    mode, bits = t[3], t[4]
    if mode == 0:
        return unsqueeze(t[5:], bits, work)
    if mode in (2, 3):
        s = unsqueeze(t[5:], bits, work)
        if mode == 3:
            at = read_head(s, 3)[4]
            h = Hinter(s[3:at], "")
            s = s[:at] + unlayout(s[at:], h.delim, h.k, h.order)
        return (R.decode if s[:3] == R.MAGIC else S.decode)(s)
    n, at = S.read_varint(t, 6)
    h = Hinter(t[at:at + n], KINDS[t[5]])
    return unlayout(unsqueeze(t[at + n:], bits, work, h), h.delim, h.k, h.order)


def main():
    a = sys.argv
    with TemporaryDirectory(dir=Path(a[3]).resolve().parent) as td:
        data = Path(a[2]).read_bytes()
        out = encode(data, Path(td), log=lambda m: print(m, flush=True)) if a[1] == "encode" else decode(data, Path(td))
    Path(a[3]).write_bytes(out)


if __name__ == "__main__":
    main()
