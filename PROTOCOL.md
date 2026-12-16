# Protocol

What was fixed, when, and what was looked at before. Dates are 2026.

## Population (fixed before any table was opened)

Every table of the [Rdatasets](https://github.com/vincentarelbundock/Rdatasets) collection, at a pinned commit, with at least 500 rows, 3 numeric
columns and 20,000 cells and at most 200 columns, identical files once: 389 tables. The parity of a hash of the name splits them into 198
development and 191 held-out tables ([`experiments/population.json`](experiments/population.json)). At most the first 2 MiB of each table is used,
unless an experiment says otherwise.

## Rules for every number

1. An archive counts all of its bytes: headers, formulas, number formats, parameters. The program is not counted, as is usual for a general tool.
2. An archive is decoded, and the result compared byte for byte with the input, before its size is recorded. Controls that cannot be decoded
   are marked.
3. Every table of an experiment is reported, also when it gets larger.
4. Code and summary script are committed before the held-out tables are run. What was added afterwards is called *post hoc*.

## Uses of the held-out tables

| Use | Experiment | Frozen before? |
|---|---|---|
| 1 | Formula search, December 1–2 | code and summary |
| 2 | Recurrences | code and summary; the results of use 1 were known |
| 3 | Shared factors (not in this branch, see [NEGATIVE-RESULTS.md](NEGATIVE-RESULTS.md)) | code and summary |
| 4 | Hints | code and summary; formulas taken from use 1 |
| 5 | Full-length tables, December 16 | this file and [`experiments/full_length.py`](experiments/full_length.py) |

So "held-out" means *not used to design the method*, not *seen once*. The comparison of hints with ranks reuses the formulas of use 1.

## Use 5: full-length tables (written before the run)

*Question.* On the two long tables measured so far, hints kept their gain and ranks lost it. Both tables had been looked at before. Does this hold on
long tables that nobody chose?

*Tables.* All tables of the population with at least one kept formula whose file is longer than 2 MiB: 20 held-out (primary) and 18 development
(secondary, run only if time allows). The first 24 MiB in whole lines. The formulas are those found in the first 2 MiB.

*Primary comparison.* Two hints against ranks, both relative to the table as it is, on the 20 held-out tables: total size, number of tables where hints
are smaller, and a two-sided Wilcoxon signed-rank test on the log ratio of the two sizes. *Expectation:* hints smaller.

*Secondary.* The arm with the columns moved and no hints; the same tables at 2 MiB (use 4) next to their full length.

*Settings.* Those of use 4; 2^18 buckets per context up to 4 MiB and 2^20 above, the rule already in the codec.

### What happened (written after the run)

The 20 held-out tables were run once, without errors, and all are reported (`results/full-length/held-out.jsonl`). Hints were smaller in 16 of 20, p = 0.001, as expected. The 18
development tables were not run. Added afterwards: the bootstrap interval, the total without the longest table, and the test that compares the advantage at 2 MiB and at full length.

In the same session 30 of the 133 tables of use 4, drawn with a fixed seed, were compressed again with the cleaned-up mixer: 163 of 210 sizes are identical and the others differ by 1 byte.
