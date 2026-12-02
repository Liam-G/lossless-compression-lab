"""Summary of one hints evaluation, fixed before the held-out tables were run.

    python3 summary.py HINTS.jsonl FOUND.jsonl OLD-CM3.jsonl

FOUND is the search's result file (which formulas are exact: the guess is the cell in at least 95% of the rows), OLD-CM3 the sizes of
the same formulas used the old way (the cell replaced by its rank), same mixer and settings.
"""
import json
import statistics
import sys

ARMS = ("moved", "formula hint", "lookup hint", "two hints", "wrong rows")


def pct(a, b):
    return round(100 * (a / b - 1), 2)


def block(rows, old):
    base = sum(r["as it is"] for r in rows)
    out = {"tables": len(rows), "as it is": base}
    if not rows:
        return out
    for a in ARMS:
        out[a] = {"bytes": sum(r[a] for r in rows), "percent": pct(sum(r[a] for r in rows), base),
                  "median_percent": round(statistics.median(pct(r[a], r["as it is"]) for r in rows), 2),
                  "smaller_in": sum(r[a] < r["as it is"] for r in rows)}
    have = [r for r in rows if r["table"] in old]
    if have:
        b = sum(old[r["table"]]["original"] for r in have)
        t = sum(old[r["table"]]["formula"] for r in have)
        out["old way (rank)"] = {"tables": len(have), "percent": pct(t, b),
                                 "median_percent": round(statistics.median(pct(old[r["table"]]["formula"], old[r["table"]]["original"]) for r in have), 2),
                                 "smaller_in": sum(old[r["table"]]["formula"] < old[r["table"]]["original"] for r in have),
                                 "two hints smaller than it in": sum(r["two hints"] < old[r["table"]]["formula"] for r in have)}
        # an encoder that tries both ways and keeps the smaller (one byte says which; both decode)
        best = sum(min(r["as it is"], r["two hints"], old[r["table"]]["formula"]) for r in have)
        out["best of as it is, hints, old way"] = {"percent": pct(best, sum(r["as it is"] for r in have)),
                                                   "over old way, percent": pct(best, t)}
    out["hints over moved, percent"] = pct(sum(r["two hints"] for r in rows), sum(r["moved"] for r in rows))
    out["formula over lookup alone, percent"] = pct(sum(r["two hints"] for r in rows), sum(r["lookup hint"] for r in rows))
    out["codec (smaller of as it is and two hints)"] = pct(sum(min(r["two hints"], r["as it is"]) for r in rows), base)
    return out


def main():
    rows = [json.loads(x) for x in open(sys.argv[1])]
    errors = [r["table"] for r in rows if "error" in r]
    rows = [r for r in rows if "error" not in r]
    found = {r["table"]: r for r in map(json.loads, open(sys.argv[2])) if r.get("packed")}
    old = {r["table"]: r for r in map(json.loads, open(sys.argv[3]))}
    exact = {t for t, r in found.items() if any(f["rank0"] >= 0.95 for f in r["info"]["formulas"])}
    each = sorted((pct(r["two hints"], r["as it is"]), r["table"], pct(old[r["table"]]["formula"], old[r["table"]]["original"]) if r["table"] in old else None)
                  for r in rows)
    out = {"errors": errors, "all": block(rows, old),
           "with an exact formula": block([r for r in rows if r["table"] in exact], old),
           "estimates only": block([r for r in rows if r["table"] not in exact], old),
           "columns moved in": sum(r["moved_columns"] > 0 for r in rows),
           "largest two-hints archive against as it is": each[-1][:2] if each else None,
           "best": each[:12], "worst": each[-8:],
           "seconds": {"total": sum(r["seconds"] for r in rows), "median": statistics.median(r["seconds"] for r in rows) if rows else 0}}
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
