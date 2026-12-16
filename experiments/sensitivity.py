"""Added after the held-out run: how much do near copies between the two parts, one textbook, and big tables weigh?

    python3 -m experiments.sensitivity CSVDIR RESULTS.jsonl OTHER.jsonl
"""
import csv
import json
import statistics
import sys
from pathlib import Path

from .frozen import summary_formulas as Y

where, rows, other = Path(sys.argv[1]), *([json.loads(x) for x in open(p)] for p in sys.argv[2:4])
csv.field_size_limit(1 << 30)


def names(t):
    with open(where / (t.replace("/", "__") + ".csv"), newline="", encoding="utf-8", errors="replace") as f:
        return {c.strip().lower() for c in next(csv.reader(f))} - {"rownames", ""}


def same(a, b):
    return len(a & b) / len(a | b) >= 0.5


def line(label, group):
    d = [Y.change(r, "formula") for r in group]
    t = {a: Y.total(group, a)["change_percent"] for a in ("formula", "constant", "lookup")}
    return {"group": label, "tables": len(group), "found": sum(bool(r["packed"]) for r in group), "median": round(statistics.median(d), 2),
            "mean": round(statistics.mean(d), 2), "total": t}


N = {r["table"]: names(r["table"]) for r in rows + other}
copies, seen = [], []
for r in rows:
    twin = [o["table"] for o in other if same(N[r["table"]], N[o["table"]])]
    inside = [t for t in seen if same(N[r["table"]], N[t])]
    if twin or inside:
        copies.append([r["table"], twin[:3], inside[:3]])
    seen.append(r["table"])
bad = {c[0] for c in copies}
out = [line("all", rows), line("no column-name twin (half of the names shared) in either part", [r for r in rows if r["table"] not in bad]),
       line("without wooldridge", [r for r in rows if not r["table"].startswith("wooldridge/")]),
       line("wooldridge only", [r for r in rows if r["table"].startswith("wooldridge/")]),
       line("without twins and without wooldridge", [r for r in rows if r["table"] not in bad and not r["table"].startswith("wooldridge/")]),
       line("at least one exact formula", [r for r in rows if any(f["rank0"] >= .95 for f in r["info"]["formulas"])])]
saved = lambda g: sum(Y.size(r["original"]) - Y.size(r["formula"]) for r in g if r["packed"])  # noqa: E731
out.append({"share of the saved bytes in tables with an exact formula": round(100 * saved(
    [r for r in rows if any(f["rank0"] >= .95 for f in r["info"]["formulas"])]) / saved(rows), 1)})
out.append({"twins": copies})
print(json.dumps(out, indent=1, ensure_ascii=False))
