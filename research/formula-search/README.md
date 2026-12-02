# Formula search: let the computer find which columns were computed from which

> **Verdict: wins on real tables whose columns were computed from each other.** On 191 real tables that the code had never
> seen, the search kept formulas in 133. The whole set got **10.1% smaller** with xz (best layout of columns); a lookup of
> past values without a formula gives 2.7%, and the same re-coding without a formula makes it 1.0% larger. With CM3, our strongest compressor, the
> 133 tables get 10.9% smaller (−17.0% where a formula is exact, −2.5% where all are estimates). Nobody told it that a baseball ERA is 27 runs
> per out, that weight is body-mass index times height squared, or that a flight arrives at its schedule plus its delay.
>
> Part of [chapter 4](../../report/4-preprocessing.md) of the [report](../../report/README.md). Continues
> [formula columns](../formula-columns/README.md), where one formula was known in advance. Terms: [glossary](../../report/glossary.md).

## Question

[Formula columns](../formula-columns/README.md) made a real table smaller because we *knew* three columns were computed from two others. Can a program
find such formulas by itself, in any table? Does the stored formula pay for itself, and does the search stay silent when there is
nothing to find?

## How it works

<picture><source media="(prefers-color-scheme: dark)" srcset="../../report/figures/how-search-dark.svg"><img alt="Leaf measurements: the program found diameter = 1.128379 times the root of the area, compactness = perimeter squared over area and circularity = 12.56637 over compactness, so most cells become 0. Four steps: read every cell exactly, try formulas, shorten the numbers, keep only what pays. On 191 tables never seen before formulas were kept in 133 and the total is 10.1 percent smaller; controls without formulas: 2.7 percent smaller and 1.0 percent larger." src="../../report/figures/how-search-light.svg"></picture>

For every numeric column the encoder searches a formula over the other columns:

- **Shape of a formula:** a sum of at most eight terms, each a number times at most two functions of a column
  (x, x², 1/x, √x, log, sine and cosine of degrees, x mod 100, parts of dates and of HHMM clock times); or a long plain sum of columns. The target
  may be the column, its logarithm, its square or its clock time.
- **Cells are exact.** A cell is only read as a number if printing it again gives the same bytes. Columns printed with a fixed number of
  decimals, as 32- or 64-bit floating point, or with significant digits are recognised, so "the nearest value the formula could mean" can be counted.
- **A cell becomes its rank** among the possible values sorted by distance to the prediction: 0 when the formula gives it exactly, 1 for
  the next one, and so on. The decoder computes the prediction with integers and correctly rounded decimals, so it repeats it exactly. Floating point is used only to search.
- **A formula must pay.** It is kept only if xz on the whole table, with the best layout of columns and with the formula stored inside it, gets smaller by
  at least 0.25%, and if it beats two fakes: the same ranks around a constant, and *its own predictions given to the wrong rows*.
- Chains are allowed (a column computed from a computed column) as long as no formula depends on itself.

## The data, chosen before looking

[`tables.json`](tables.json) fixes the population: every table of the public [Rdatasets](https://github.com/vincentarelbundock/Rdatasets)
collection (pinned commit) with at least 500 rows, 3 numeric columns and 20,000 cells, at most 200 columns, once each: **389 tables**. They were split into **198 development** and **191 held-out** tables by a hash of
the name before any held-out table was opened. At most the first 2 MiB of each is used. The code and the [summary script](summary.py) were committed
before the held-out tables were searched, and they were searched once. The tables themselves are not published here, only names, sizes and hashes.

## Results

Size = xz -9e, with or without the automatic column layout, whichever is smaller. Every transformed table was decoded and compared
byte for byte with the original, except the controls, which are sizes only.

| | Held-out (191 tables) | Development (198) |
|---|---:|---:|
| Formulas kept in | **133 tables** (469 formulas) | 118 tables (417) |
| ... of which at least one is exact (right in ≥ 95% of the rows; a row where the formula has no value counts as not right) | 63 tables | 65 tables |
| Total size, with the formulas | **−10.1%** | −9.9% |
| Control: last value seen with the same inputs, no formula | −2.7% | −2.4% |
| Control: the same cells re-coded, no formula | +1.0% | −0.2% |
| Median table (tables without formulas count as 0) | −2.4% | −1.0% |
| Median of the tables with a formula | −6.8% | −6.6% |
| Median of the tables with an exact formula | −17.4% | −10.6% |
| Tables ≥ 10% smaller / ≥ 20% / ≥ 30% | 56 / 32 / 18 | 46 / 27 / 17 |
| Tables slightly larger (by 0.1% to 1%) with the formula | 3 | 3 |
| Control: a formula on the shuffled table | 9 of 191 | 3 of 198 |

- **Controls that may give up** (added after an independent review of the code): the two controls are applied to every column the search kept, while
  the formulas keep a column only where it pays. When every arm may fall back to the table as it is, table by table, held-out, xz: formulas −10.1%,
  lookup −3.6%, constant −0.9%; CM3 on the 133 tables: −11.1%, −2.4%, −1.0%. The formulas still win by far.
- **Other compressors, held-out, all 191 tables:** PPMd −8.1%; plain xz without the layout −7.6%.
- **CM3 told the columns** (2¹⁸ buckets, real archives, decoded and compared, held-out, only the 133 tables with formulas; xz is −13.6% on the same 133):
  total **−10.9%**, median −2.5%; the lookup control +0.7%, the constant control +2.2%. Where a formula is exact the gain **hardly fades** with the stronger compressor (xz −19.6%, CM3 −17.0%); the median of all 133 fades from −6.8% to −2.5%. And
  31 of the 133 tables get larger (up to +8.3%), most of them where all formulas are estimates: those 70 tables are worth −2.6% in total.
- **Where the gain is.** 84% of the saved bytes (held-out) come from the 63 tables with an exact formula; on the development tables it is 60%.
- **How sure.** The number on the development tables is not the test: the wrong-rows check was added because 25 of 198 shuffled
  development tables kept a formula before, and 3 after. The honest false-alarm rate is the held-out one: 9 of 191 shuffled tables (4.7%) kept a formula, and their
  size changed by −2.6% to +0.4%.
- **Sensitivity (done after the held-out run).** Tables with a near copy in the other part or the same part (half of the column names shared) removed: −10.0%. Without
  the textbook *wooldridge* (19 tables, full of computed logs and squares): −7.4%. Without both: −7.5%. Twins and the textbook do not carry the result, but
  a table's author computing columns on purpose does.
- **Forest cover, automatically.** On the 2 MiB pieces of [formula columns](../formula-columns/README.md), CM3 told the columns. The formulas found contain
  `sin(aspect)·sin(slope)` and `cos(aspect)·sin(slope)`, the terms of the illumination formula, but each is right in only 43% to 66% of the rows. Piece 0 was used in development.

| Piece | Original | Automatic search | Hand-written formula |
|---|---:|---:|---:|
| 0 MiB into the table | 164,021 | 137,416 (−16.2%) | 134,899 (−17.8%) |
| 16 MiB into the table | 106,341 | 90,277 (−15.1%) | 85,347 (−19.7%) |
| 32 MiB into the table | 113,721 | 91,594 (−19.5%) | 88,922 (−21.8%) |
| 48 MiB into the table | 102,925 | 86,370 (−16.1%) | 83,462 (−18.9%) |
| 64 MiB into the table | 109,115 | 91,402 (−16.2%) | 87,455 (−19.8%) |

**Found again, on tables never seen** (the program gets only the numbers; names are from the table):

| Table | Formula found | Right in |
|---|---|---:|
| baseball pitchers (Lahman) | `log ERA = 3.295847 − log(IPouts) + log(ER)`, that is ERA = 27 · ER / outs | 99% |
| New York flights | `clock(arr_time) = clock(sched_arr_time) + arr_delay` | 98% |
| New York flights | `sched_dep_time = 100·hour + minute` | 100% |
| clinical trial (adppk) | `WTBL = 0.0001·HTBL²·BMIBL`, the body-mass index solved for weight | 100% |
| fringe benefits (textbook) | `beratio = annbens / annearn` and 5 more exact ones | 100% |
| house sales (Ames) | `area = X1st.Flr.SF + X2nd.Flr.SF + Low.Qual.Fin.SF` | 100% |
| phone bills | `total_day_minutes = 5.882·total_day_charge` (the tariff) | 100% |
| house sales (Ames, other copy) | `Gr_Liv_Area = First_Flr_SF + Second_Flr_SF` | 99% |
| weather | `avg_temp = 0.5013·high + 0.5·low` | 83% |
| diamonds | `log z = −4.6 + 0.998871·log(depth) + 0.5·log(x) + 0.49964·log(y)` | 96% |
| textbook variables | `lwage = log(wage)`, `agesq = age²`, `husage = 6 + huseduc + husexp` | 92–100% |

Some of what the search finds is a *coincidence of the sample* (`married = 0.156·age`, right in 87% of the rows): it pays for itself in bytes, and it is not a law.

## Limits

- **Not independent.** The held-out tables come from the same public collection, and a few share columns with a development table (see sensitivity). The collection is made for teaching
  and textbooks, where authors add computed columns on purpose; a database from industry may have fewer or more.
- **2 MiB of each table, and approximate formulas fade on long ones.** The formulas found on the first 2 MiB of forest cover, applied to the whole 24 MiB
  ([data](results/covertype-24mib.jsonl), decoded and compared): xz −17.1%, but CM3 told the columns only **−6.9%** (1,048,640 bytes). The hand-written
  formula, which is exact up to the rounding of the table, keeps −18.2% (921,268), and even predicting from past values without a formula gives −15.7%. A formula right in half of the
  rows helps on a short table, where the compressor has little to learn from; on a long one the compressor learns more than that by itself.
  Giving the same seven formulas to the compressor as free [hints](../hints/README.md) beside the cells, instead of replacing the cells, gives −20.7%.
- **Same row only.** Formulas that use the previous row (running totals, counters) are in [recurrences](../recurrences/README.md): a further −2.7 points with xz on 122 held-out tables.
- **Cost.** The search takes 41 seconds for the median table and up to 20 minutes for a wide one (2 MiB, Python). Decoding is exact but slow.
- **Real formulas can be lost.** The wrong-rows check also dropped formulas in seven development tables, and one of them was exact (`lminwage = log(minwage)`).
- **The lookup control is a size only**; it is not decoded.
- The held-out tables were searched once by this code. Later projects ([recurrences](../recurrences/README.md), [shared factors](../shared-factors/README.md)) used them again, with their own code frozen first.

## Run it

```sh
python3 research/formula-search/tables.py runs/formula-search/csv runs/formula-search/tables.json   # downloads the tables (670 MB)
python3 research/formula-search/evaluate.py search runs/formula-search/csv held-out runs/held-out.jsonl 12
python3 research/formula-search/summary.py runs/held-out.jsonl
python3 research/formula-search/formula_search.py encode TABLE.csv OUT && python3 research/formula-search/formula_search.py decode OUT BACK
python3 research/formula-search/test.py
```

Results: [held-out](results/held-out.jsonl) · [development](results/development.jsonl) · [CM3, held-out](results/cm3-held-out.jsonl) ·
[forest cover](results/covertype.jsonl) · [sensitivity](results/sensitivity-held-out.json).
