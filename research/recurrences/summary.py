"""Summary of one evaluation file, fixed before the held-out tables were searched.

Size: xz -9e, with or without the automatic layout, whichever is smaller. "Plain differences" are formulas target = prev(target).

    python3 summary.py RESULTS.jsonl [CM3.jsonl]
"""
import json
import statistics
import sys


def size(a):
    return min(a["xz -9e"], a["layout, xz -9e"])


def main():
    rows = [json.loads(x) for x in open(sys.argv[1])]
    good = [r for r in rows if "error" not in r]

    def total(group, arm):
        return round(100 * (sum(size(r[arm]) for r in group) / sum(size(r["original"]) for r in group) - 1), 2)

    def lagged(r):
        return [f for f in r["row above info"]["formulas"] if f["lag"]]
    used = [r for r in good if lagged(r)]
    plain = lambda f: f["text"].endswith(f"= prev({f['text'].split(' = ')[0].split(' ', 1)[-1]})")  # noqa: E731
    out = {"tables": len(good), "errors": [r["table"] for r in rows if "error" in r], "total_percent": {a: total(good, a) for a in ("same row", "row above")},
           "row_above_used_in": len(used), "formulas_with_row_above": sum(len(lagged(r)) for r in used),
           "of_which_plain_differences": sum(plain(f) for r in used for f in lagged(r)),
           "on_those_tables_percent": {a: total(used, a) for a in ("same row", "row above")} if used else None,
           "larger_than_same_row": [r["table"] for r in good if size(r["row above"]) > size(r["same row"])],
           "shuffled_rows_with_row_above": [r["table"] for r in good if any(f[1] for f in r["shuffled"]["formulas"])],
           "best": [[r["table"], round(100 * (size(r["row above"]) / size(r["same row"]) - 1), 1), [f["text"][:100] for f in lagged(r)][:4]]
                    for r in sorted(used, key=lambda r: size(r["row above"]) / size(r["same row"]))[:12]]}
    if used:
        out["median_over_same_row_percent"] = round(statistics.median(100 * (size(r["row above"]) / size(r["same row"]) - 1) for r in used), 2)
    if len(sys.argv) > 2:
        c = [json.loads(x) for x in open(sys.argv[2])]
        out["cm3"] = {"tables": len(c), **{a: round(100 * (sum(r[a] for r in c) / sum(r["original"] for r in c) - 1), 2) for a in ("same row", "row above")},
                      "row_above_smaller_in": sum(r["row above"] < r["same row"] for r in c)}
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
