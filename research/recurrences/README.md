# Recurrences: formulas that may use the row above

> **Verdict: wins on real tables, and keeps its gain with our strongest compressor; most of it is plain differences.** The formula search, allowed
> to use the previous row as well, was run on 122 held-out tables (under 900 kB and 30 columns; code frozen first, but these tables had been used once before by the formula search).
> The total got **13.1% smaller** with xz, against 10.4% for formulas inside the row. On the 57 tables where the row above was used, CM3 told the columns gets
> **14.6% smaller**, against 7.2% inside the row. Plain differences from the row above give about two thirds of the extra gain (CM3 −12.0%), searched
> recurrences such as the running total `position = distance + prev(position)` the rest.
>
> Part of [chapter 4](../../report/4-preprocessing.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

A table's rows are often a sequence: days, visits of one patient, a growing fish. A column can then be computed from the row above: a counter, a running total,
a price adjusted with the same factor as yesterday. Does the formula search find these recurrences, and are they worth more than what a compressor that already
sees the row above learns by itself?

## How it works

The [formula search](../formula-search/README.md#how-it-works) gets a second copy of every column, shifted by one row: `prev(x)`. Everything else is the same: exact
cells, sums of products of simple functions, shortened coefficients, cells replaced by ranks around the prediction, the xz gate on the whole table.

```text
fish   period  position  distance               stored               formula found
H.1    1        4.528    4.528                 4.528, 4.528
H.1    2        6.524    1.996       →         0, 1.996              position = distance + prev(position)
H.1    3        8.518    1.994                 0, 1.994              (0 = exactly the formula)
```

- **First the row, then the row above.** Formulas inside the row are chosen first; only the columns left over may use the row above. Without this order, cheap
  differences took columns that a formula inside the row explained better (18 development tables got worse).
- **The gate.** A formula with the row above must beat: the same cells around a constant, its own predictions given to the wrong rows, the plain difference from the
  row above (unless it is the plain difference), and the best formula for that column without the row above.
- **Decoding** goes row by row: in each row the columns are rebuilt in the order of their formulas, from the row above and the cells already rebuilt.
- **Shuffled rows.** Whole rows are permuted: formulas inside a row survive, recurrences must vanish.

## Results

Tables of the [fixed population](../formula-search/README.md#the-data-chosen-before-looking) under 900 kB and 30 columns, the same split (122 held-out, 106 development).
The code and the [summary](summary.py) were committed before the held-out tables were searched with it. Every stream was decoded and compared.

| | Held-out (122) | Development (106) |
|---|---:|---:|
| xz, all tables: formulas inside the row / with the row above | −10.4% / **−13.1%** | −8.3% / −10.5% |
| Tables that use the row above | 57 (86 formulas, 67 plain differences) | 52 (86, 66) |
| xz, those tables: inside the row / with the row above | −8.6% / **−15.1%** | −6.5% / −10.7% |
| CM3 told the columns, those tables: inside the row / with the row above | −7.2% / **−14.6%** | |
| ... tables where the row above helps CM3 | 46 of 57 | |
| Larger with the row above than without (xz) | 1 | 2 |
| Shuffled rows that still keep a formula with the row above | **2** | 2 |

**How much is plain differences** (added after the held-out run, no new search: each formula with the row above replaced by the plain difference of its column,
formulas inside the row kept; [data](results/differences-held-out.jsonl), every stream decoded):

| The 57 held-out tables that use the row above | xz | CM3 told the columns |
|---|---:|---:|
| formulas inside the row | −8.6% | −7.2% |
| ... and plain differences | −12.9% | −12.0% |
| ... and the searched recurrences | **−15.1%** | **−14.6%** |

Over all 122 tables (xz): −10.4%, −12.1%, −13.1%. 14 of the 86 differences are on row numbers or ids, which partly come from how the table was exported.

- **Differences survive the strongest compressor.** CM3 told the columns already sees the cell above as context, but a context is a lookup, not a
  subtraction: a sorted id or a running total is a new string every row. Storing the difference turns it into a few values that repeat.
- **Where it loses.** With CM3, 11 of 57 tables get a little larger (up to +11%). The gate decides with xz, not with CM3.
- **Found, held-out:** `position = distance + prev(position)` (fish growth, right in 75% of the rows); `Ketchup.hid = prev(Ketchup.hid) + 1/Ketchup.id`
  (a household counter); `experience = 1 + prev(experience) − 7·(id − prev(id))`: one more year per row of the same person (PSID panel); `log Adj_Close = log(Close) − log(prev(Close)) + log(prev(Adj_Close))`
  (an adjusted stock price keeps yesterday's adjustment factor, right in 76% of the rows); `BatterNumber = Outs + prev(BatterNumber) − prev(Outs)`.

## Limits

- Only the row directly above, and only one way through the table (its order). Panels sorted by person then by time work; a table sorted otherwise does not.
- The development set was used three times before freezing. The first run had two faults: a date column could become a target (it decoded wrongly; caught by
  the round-trip check), and 14 of 106 shuffled tables kept a formula with the row above, so the gate gained "must beat the best formula without the row above". The
  second made 18 tables worse than formulas inside the row, so the order became "row first". Only the third run and its code are committed.
- **The held-out tables were not new to the project.** The formula search had been run on them and its formulas read before this code was written; the
  code was frozen before it saw them, but this is their second use.
- Tables at most 900 kB and 30 columns, because the search is twice as wide (45 seconds for the median table, up to 7 minutes).
- Formulas found on 2 MiB can fade on long tables, as an electricity table of 24 MiB shows for formulas inside the row ([shared factors](../shared-factors/README.md#results)).

## Run it

```sh
python3 research/recurrences/recurrences.py encode TABLE.csv OUT && python3 research/recurrences/recurrences.py decode OUT BACK
python3 research/recurrences/evaluate.py search runs/formula-search/csv held-out runs/recurrences.jsonl 8
python3 research/recurrences/summary.py runs/recurrences.jsonl
python3 research/recurrences/test.py
```

Results: [held-out](results/held-out.jsonl) · [development](results/development.jsonl) · [CM3, held-out](results/cm3-held-out.jsonl).
