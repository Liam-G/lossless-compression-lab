# Formula search: let the computer find which columns were computed from which

> **Verdict: wins on real data where columns were really computed, and almost nothing elsewhere.** On 191 real tables that
> the code had never seen, the search kept formulas in 133. The whole set got **10.1% smaller** with xz (best layout of
> columns), against 2.7% for a lookup of past values and +1.0% (larger) for the same re-coding without formulas. It found again, without being told:
> the definition of a baseball statistic (ERA), the body-mass index, the sum of two house areas, the arrival time of a flight
> from its delay, 4π, and the formula that lights hillsides.
>
> Part of [chapter 4](../../report/4-preprocessing.md) of the [report](../../report/README.md). Continues
> [formula columns](../formula-columns/README.md), where one formula was known in advance. Terms: [glossary](../../report/glossary.md).

## Question

[Formula columns](../formula-columns/README.md) made a real table smaller because we *knew* three columns were computed from two others. Can a program
find such formulas by itself, in any table, and is it still honest: does the stored formula pay for itself, and does it say nothing when
there is nothing to find?

## How it works

<picture><source media="(prefers-color-scheme: dark)" srcset="../../report/figures/how-search-dark.svg"><img alt="@ALT@" src="../../report/figures/how-search-light.svg"></picture>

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
| ... of which at least one is exact (right in ≥ 95% of the rows) | 63 tables | 65 tables |
| Total size, with the formulas | **−10.1%** | −9.9% |
| Control: last value seen with the same inputs, no formula | −2.7% | −2.4% |
| Control: the same cells re-coded, no formula | +1.0% | −0.2% |
| Median table (tables without formulas count as 0) | −2.4% | −1.0% |
| Median of the tables with a formula | −6.8% | −6.6% |
| Median of the tables with an exact formula | −17.4% | −10.6% |
| Tables ≥ 10% smaller / ≥ 20% / ≥ 30% | 56 / 32 / 18 | 46 / 27 / 17 |
| Tables slightly larger (by 0.1% to 1%) with the formula | 3 | 3 |
| Control: a formula on the shuffled table | 9 of 191 | 3 of 198 |

- **Other compressors.** With PPMd the total is −8.1% (held-out); with plain xz without the layout −7.6%. @CM3@
- **Shuffled columns.** Every column was permuted on its own, so that no formula can be true. Nine held-out tables (4.7%) still kept one. They change the size
  by between −2.6% and +0.4%, so the noise of the method is of that order. On the development tables the worst case is −7.3%: there the "formula" only re-coded digits
  of logarithms. The real gains above the shuffled level are the ones that count: two thirds of the total gain
  comes from tables with exact formulas (84% of the saved bytes held-out).
- **Who wins.** @WHO@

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
