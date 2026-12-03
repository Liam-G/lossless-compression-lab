# Hints: give the compressor the formula's guess instead of replacing the cell

> **Verdict: a better way to use formulas that are only approximately right, and on a long table much better.** The cell stays as it is, and the
> formula's guess is given to our context mixer as a free *hint* that the decoder computes by itself. On the full 24 MiB forest-cover table the formulas found
> automatically then save **20.7% instead of 6.9%**, more than our hand-written formula (18.2%); this table was used to design the method. On 133 held-out tables
> of at most 2 MiB (code frozen first; the fourth use of these tables) hints give **−12.1% against −10.9%**: −18.2% against −17.1% where a formula is
> exact, −3.9% against −2.6% where the formulas are only estimates. On the development tables the two ways were level. The codec keeps the smallest of three archives (as it is, hints, cells replaced by ranks): **−12.6%**.
> On a 24 MiB electricity table never used before, the formula found in its first 2 MiB gives **−6.5%** where the old way made the table 1.9% larger;
> most of that (−4.9%) comes from moving the guessed column next to the columns it is computed from, and the hint adds 1.6%.
>
> Part of [chapter 4](../../report/4-preprocessing.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

The [formula search](../formula-search/README.md) replaces a cell by its distance from the formula's guess (its *rank*: 0 = exactly the guess). On short
tables this pays. On the full 24 MiB forest-cover table it fades: the formulas found automatically save 17% with xz but only 6.9% with our context mixer,
less than predicting from past values without any formula. A formula that is right in half of the rows turns the other half into ranks that mean nothing
to the compressor, and the compressor can no longer use what the column itself would have told it.

Can the compressor keep the cell **and** get the guess?

## How it works

The core idea of this repository, enlarge the data so it compresses better, in its cleanest form: the table gets extra columns that cost nothing,
because the decoder can compute them by itself.

```text
                      what the mixer codes        what it is told, free
aspect  slope  ...    shade at 9 am               guess of the formula   last value with this aspect and slope
  45     12           221                         221                    219
 130      8           236                         234                    236
```

- **Two hints per cell.** The formula's guess (written like the column's cells), and the value the column had the last time the cells the formula uses
  were the same (a lookup, no arithmetic). The search decides which columns matter; the mixer decides how much to trust each hint, cell by cell.
- **Free.** The hints are not in the archive. Our [context mixer](../context-mixer/README.md) (`CM3_HINT`) reads them next to the field it is coding:
  three new contexts see the next bytes of the hint, whether the cell has followed the hint so far, and the position in the field.
- **Decoding.** Before each hinted field, the decoding mixer sends the bytes it has decoded since it last asked to a small Python program
  ([hints.py](hints.py)), which computes the hints with the same exact integer arithmetic as the formula search and sends them back.
- **Column order.** A column moves to the right of the columns its formula needs, so that they are decoded first. The archive stores the formulas
  (as in the formula search) and which hints are used; the encoder keeps the table as it is when that is smaller.

Every size below is a real archive of our context mixer told the columns (the settings of the [column contexts](../context-mixer/README.md#columns-in-the-model-instead-of-a-table-transform)),
**decoded and compared** with the table, except the control "hints given to the wrong rows", which cannot be decoded.

## Results

### The forest-cover table, 24 MiB

The formulas are those the search found in the first 2 MiB (the same seven as in the [formula search](../formula-search/README.md#limits)). 2²⁰ buckets per
context. [Data](results/covertype-24mib.jsonl).

<picture><source media="(prefers-color-scheme: dark)" srcset="../../report/figures/hints-dark.svg"><img alt="Bars, change in size with our context mixer. Forest cover, 24 MiB: formulas found, old way, minus 6.9 percent; hand-written formula, old way, minus 18.2; columns moved only, minus 7.2; formulas found, as hints, minus 20.7; hints given to the wrong rows, minus 7.4. Household electricity, 24 MiB, not used before: formula found, old way, plus 1.9 percent; column moved only, minus 4.9; as hints, minus 6.5; hints given to the wrong rows, minus 4.9." src="../../report/figures/hints-light.svg"></picture>

| Forest-cover table, 25,165,824 bytes | Archive | Change |
|---|---:|---:|
| As it is | 1,126,897 | |
| Old way: cells replaced by ranks, formulas found automatically | 1,048,640 | −6.9% |
| Old way: the [hand-written sunlight formula](../formula-columns/README.md) | 921,268 | −18.2% |
| Old way: past values with the same aspect and slope, no formula | 950,051 | −15.7% |
| Hints: columns moved only, no hint | 1,045,671 | −7.2% |
| Hints: last value with the same cells | 921,807 | −18.2% |
| Hints: the formula's guess | 926,065 | −17.8% |
| **Hints: both** | **894,037** | **−20.7%** |
| Control: both hints given to the wrong rows | 1,043,000 | −7.4% |

The automatic formulas with both hints are **3.0% smaller than our hand-written formula** and 14.7% smaller than the same formulas used the old way.
The old-way automatic row was measured on 32 bytes less (the last, broken line).

This table is **development data** for hints: the design (hints beside the cell rather than inside the row, two hints) was chosen on its first 8 MiB.

### An electricity table, 24 MiB, not used before

Household power, one row a minute ([UCI](https://archive.ics.uci.edu/dataset/235/individual+household+electric+power+consumption)), the same
first 24 MiB as in [shared factors](../shared-factors/README.md#results). The search finds one formula in the first 2 MiB,
`Global_active_power = 0.00100447·Voltage·Global_intensity − 2·Global_reactive_power²·1/Global_intensity` (power is voltage times current).
2²⁰ buckets. [Data](results/power-24mib.jsonl); the old way from [shared factors](../shared-factors/results/power.jsonl).

| Electricity, 25,165,761 bytes | Archive | Change |
|---|---:|---:|
| As it is | 1,016,791 | |
| Old way: cells replaced by ranks | 1,036,102 | +1.9% |
| Hints: column moved only, no hint | 966,716 | −4.9% |
| Hints: last value with the same cells | 966,505 | −4.9% |
| Hints: the formula's guess | 950,741 | −6.5% |
| **Hints: both** | **950,948** | **−6.5%** |
| Control: both hints given to the wrong rows | 966,829 | −4.9% |

Here most of the gain is the order of the columns: the power column, moved right after voltage and current, is predicted much better by the mixer's
contexts for the field to the left. The formula found the columns; the hint itself adds 1.6% (950,948 against 966,716).


### Tables of the fixed population (2 MiB at most)

The tables of the [fixed population](../formula-search/README.md#the-data-chosen-before-looking) where the formula search kept a formula, with the formulas
it stored: nothing is searched again. 2¹⁸ buckets. The code and the [summary](summary.py) were committed before the held-out tables were run; these
held-out tables had been used three times before (formula search, recurrences, shared factors). The old way: the same formulas, cells replaced by ranks,
same mixer and settings ([formula search, CM3](../formula-search/README.md#results)).

| Our context mixer told the columns, 2¹⁸ buckets | Held-out (133 tables) | Development (118) |
|---|---:|---:|
| Old way: cells replaced by ranks | −10.9% (smaller in 102) | **−12.5%** (93) |
| Hints: columns moved only | −0.9% | −0.3% |
| Hints: last value with the same cells | −3.2% | −2.1% |
| Hints: the formula's guess | −12.0% | −12.2% |
| **Hints: both** | **−12.1%** (smaller in 111) | −12.3% (99) |
| Control: both hints given to the wrong rows | −1.3% | −0.9% |
| Tables where both hints beat the old way | 75 of 133 | 61 of 118 |
| ... tables with an exact formula (63 / 65): old way, both hints | −17.1%, −18.2% | −17.1%, −17.2% |
| ... tables with estimates only (70 / 53): old way, both hints | −2.6%, **−3.9%** | −8.7%, −8.0% |
| Median table: old way, both hints | −2.5%, **−3.8%** | −2.3%, −3.3% |
| **The codec: the smallest of as it is, hints, old way** | **−12.6%** | **−13.6%** |
| ... chosen: hints, old way, as it is | 66, 53, 14 | 55, 51, 12 |

[Held-out](results/held-out.jsonl), [development](results/development.jsonl). The codec's line adds up archives that were each decoded: the hints arms
from this run, the old way from the formula search's CM3 run (the codec's own old-way archive is 5 bytes larger, its header; checked on three tables).
"Exact" means the guess is the cell in at least 95% of the rows ([formula search](../formula-search/README.md#results)).

- **On short tables the two ways are close**; the held-out tables favour hints, the development tables ranks. A rank of 0 for an exact formula costs
  next to nothing either way. Where the formula is only an estimate, the hint keeps what the cell's own column says, and the mixer decides how far to trust it.
- **Both hints together** add much to either alone only on the long table (forest: −18.2% and −17.8% alone, −20.7% together). On short tables the
  last value with the same cells adds little to the formula's guess.
- **Moving the columns** costs or saves about 1%; it is needed so that the decoder knows a formula's inputs before its target.

## Limits

- **Slow.** The mixer stops before every hinted field to ask the Python program: on the 24 MiB table, encoding with hints took 11 minutes and decoding
  14 (as it is: 5 and 5). The codec makes three archives to keep one.
- **Formulas from the first 2 MiB only**, found by the search with the xz gate of the old way. A search that judged formulas by their worth as hints might
  pick others; our hand-written formula was not tried as a hint.
- **Exact on both sides.** The hints are computed from exact integers, on the decoded bytes only, by the same code in the encoder and the decoder. A row
  with a quoted delimiter gets no hints; rows that do not have all the columns are left alone.
- **The wrong-rows control is not zero.** On the held-out tables the hints given to the wrong rows still save 1.3% (moving the columns alone 0.9%):
  the hints of a column, even in the wrong order, say which values the column takes.
- **Tried and dropped** (8 MiB of the forest table): the hints as extra columns inside the row cost more than they saved when given to the wrong rows
  (+6%), because a hint column pushes the real neighbours out of the mixer's field contexts; choosing the mixer's weights also by whether the cell follows
  its hint gained 0.1%; finding the columns that best predict each column by lookup alone, without formulas, gained 1.6% over moving the columns.

## Run it

```bash
make -C research build/cm3
python3 research/hints/test.py                       # planted formulas, controls, round trips through the mixer (a few minutes)
python3 research/hints/hints.py encode TABLE.csv OUT && python3 research/hints/hints.py decode OUT BACK
python3 research/hints/evaluate.py runs/formula-search/csv research/formula-search/results/held-out.jsonl runs/hints.jsonl 4
python3 research/hints/summary.py runs/hints.jsonl research/formula-search/results/held-out.jsonl research/formula-search/results/cm3-held-out.jsonl
python3 research/hints/big.py TABLE 24 runs/hints-24mib.jsonl
```
