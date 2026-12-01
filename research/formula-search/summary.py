"""Summary of one evaluation file, fixed before the held-out tables were searched.

Size of a table: xz -9e, with or without the automatic layout, whichever is smaller. A table where nothing is found counts as 0%.
An exact formula gives the cell itself in at least 95% of the rows (rank 0); the others are estimates.

    python3 summary.py RESULTS.jsonl [CM3.jsonl]
"""
import json
import statistics
import sys


def size(arm):
    return min(arm["xz -9e"], arm["layout, xz -9e"])


def change(r, arm):
    return 100 * (size(r[arm]) / size(r["original"]) - 1) if arm in r else 0.0


def total(rows, arm):
    a = sum(size(r.get(arm, r["original"])) for r in rows)
    b = sum(size(r["original"]) for r in rows)
    return {"bytes": a, "change_percent": round(100 * (a / b - 1), 2)}


def summary(rows):
    errors = [r["table"] for r in rows if "error" in r]
    rows = [r for r in rows if "error" not in r]
    found = [r for r in rows if r["packed"]]
    exact = [r for r in found if any(f["rank0"] >= .95 for f in r["info"]["formulas"])]
    fs = [f for r in found for f in r["info"]["formulas"]]
    out = {"tables": len(rows), "errors": errors, "found": len(found), "formulas": len(fs), "formulas_exact": sum(f["rank0"] >= .95 for f in fs),
           "found_with_exact": len(exact), "total": {a: total(rows, a) for a in ("original", "formula", "constant", "lookup")},
           "total_found": {a: total(found, a) for a in ("original", "formula", "constant", "lookup")}}
    for name, group in (("all", rows), ("found", found), ("found_with_exact", exact), ("found_estimates_only", [r for r in found if r not in exact])):
        d = {a: sorted(change(r, a) for r in group) for a in ("formula", "constant", "lookup")}
        out["median_" + name] = {a: round(statistics.median(v), 2) for a, v in d.items()} if group else None
    d = [change(r, "formula") for r in rows]
    out["tables_by_gain"] = {f"{q}% or more": sum(x <= -q for x in d) for q in (1, 2, 5, 10, 20, 30, 50)}
    out["larger_with_formula"] = [r["table"] for r in found if change(r, "formula") > 0]
    out["lookup_smaller_than_formula"] = [r["table"] for r in found if change(r, "lookup") < change(r, "formula")]
    sh = [r for r in rows if "shuffled" in r]
    hit = [r for r in sh if r["shuffled"]["formulas"]]
    out["shuffled"] = {"tables": len(sh), "found": len(hit), "change_percent": {
        r["table"]: round(100 * (size(r["shuffled"]["formula"]) / size(r["shuffled"]["original"]) - 1), 2) for r in hit}}
    out["best"] = [[r["table"], round(change(r, "formula"), 1), round(change(r, "constant"), 1), round(change(r, "lookup"), 1)]
                   for r in sorted(found, key=lambda r: change(r, "formula"))[:12]]
    out["seconds"] = {"total": sum(r["seconds"] for r in rows), "median": statistics.median(r["seconds"] for r in rows),
                      "largest": max(r["seconds"] for r in rows)}
    return out


def cm3(rows):
    out = {"tables": len(rows)}
    for a in ("formula", "constant", "lookup"):
        d = [100 * (r[a] / r["original"] - 1) for r in rows]
        out[a] = {"total_bytes": sum(r[a] for r in rows), "total_change_percent": round(100 * (sum(r[a] for r in rows) / sum(r["original"] for r in rows) - 1), 2),
                  "median_change_percent": round(statistics.median(d), 2), "smaller_in": sum(x < 0 for x in d)}
    out["original"] = {"total_bytes": sum(r["original"] for r in rows)}
    return out


if __name__ == "__main__":
    load = lambda p: [json.loads(x) for x in open(p)]  # noqa: E731
    out = {"xz": summary(load(sys.argv[1]))}
    if len(sys.argv) > 2:
        out["cm3"] = cm3(load(sys.argv[2]))
    print(json.dumps(out, indent=1, ensure_ascii=False))
