# Formula columns: numbers a table computed from its other columns

> **Verdict: wins on real data.** Three columns of the forest-cover table were computed by an illumination formula. Storing the
> formula and its small errors makes the 24 MiB table **25.7% smaller** with the best layout and xz, and pieces of the table that were
> never looked at **19% to 22% smaller** with CM3 told the columns, our strongest compressor for tables.
>
> Part of [chapter 4](../../report/4-preprocessing.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

Formulas that regenerate data failed on text and on the record archive, because nothing in them was made by a formula. Is there
real data where a formula *did* make the numbers, and does finding it help beyond what a strong compressor already sees?

## How it works

<picture><source media="(prefers-color-scheme: dark)" srcset="../../report/figures/how-hillshade-dark.svg"><img alt="A hillside lit by the sun and the illumination formula. Six rows of the forest table: real brightness values, what the formula predicts, and the small ranks stored instead, mostly 0. Bars: the whole table shrinks with xz, with the columns together, and on pieces never seen before with CM3." src="../../report/figures/how-hillshade-light.svg"></picture>

The columns *hillshade 9 am, noon, 3 pm* were computed from *aspect* $a$ (where the hillside faces) and *slope* $s$:

$$
h_k = c_k \big( \sin t_k \cos s + \cos t_k \sin s \cos(z_k - a) \big) + o_k, \qquad k = 1, 2, 3
$$

with sun height $t_k$ and direction $z_k$. The encoder fits six numbers per sun (two angles, scale, offset, and two small
corrections of $a$ and $s$) and stores them: 72 bytes. The table only holds whole degrees, so the fractions of $a$ and $s$ are unknown: the
predictor starts with 81 possible fractions, and every brightness that is already known removes the ones that do not fit. A
value is replaced, in place, by its rank among the whole numbers sorted by distance to the prediction (0 = nearest). All
arithmetic after the fit is in integers, sines included, so the decoder repeats it exactly.

## Results

**24 MiB forest-cover table, standard tools** ([data](results.jsonl); every stream decoded and compared, except the shuffled
control, which is not meant to be decoded):

| Compressor | Table as it is | Formula | Control: past values, no formula | Control: shuffled rows |
|---|---:|---:|---:|---:|
| xz -9e | 2,420,012 | **1,983,316 (−18.0%)** | 2,036,520 (−15.8%) | 2,619,696 (+8.3%) |
| PPMd order 10 | 2,538,196 | **2,166,902 (−14.6%)** | 2,210,485 (−12.9%) | 2,747,330 (+8.2%) |
| automatic layout, then xz | 1,418,472 | **1,053,740 (−25.7%)** | 1,121,900 (−20.9%) | 1,521,444 (+7.3%) |
| automatic layout, then PPMd | 1,435,520 | **1,061,347 (−26.1%)** | 1,137,979 (−20.7%) | 1,554,339 (+8.3%) |

- *Past values* predicts each brightness with the last one seen for the same aspect and slope: the same knowledge of which
  columns belong together, without the formula. It explains most of the gain on 24 MiB; on smaller pieces the formula is far ahead
  because it needs no examples.
- *Shuffled rows* gives the formula the aspect and slope of another row: it must not gain, and it loses.
- xz after both steps (1,053,740 bytes) is smaller than CM3 told the columns on the original table (1,126,892).

**24 MiB, CM3 told the columns** (2²⁰ buckets, real archives, decoded and compared): original 1,126,892, **formula 921,268
(−18.2%)**, past values 950,051 (−15.7%), 62% below xz on the table as it is. Smaller still: the formulas found automatically, given to the mixer as free [hints](../hints/README.md) beside the cells instead of replacing them, 894,037 (−20.7%).
The formula itself is worth only 3.0% over the control here; the rest is knowing that the brightness depends on
aspect and slope, which a long table lets the control learn. The shuffled control was not run at this size.

**2 MiB pieces, CM3 told the columns** (2¹⁸ buckets, real archives, decoded and compared). The code was written while looking at
the first 24 MiB; the pieces from 32 MiB on were not touched before this measurement. The 18 parameters are fitted per piece and included.

| Piece of the full table | CM3 with columns | Formula | Control: past values | Control: shuffled |
|---|---:|---:|---:|---:|
| 0 MiB in (looked at while developing) | 164,016 | **134,899 (−17.8%)** | 154,102 (−6.0%) | 172,450 (+5.1%) |
| 16 MiB in (looked at while developing) | 106,340 | **85,347 (−19.7%)** | 97,680 (−8.1%) | 121,554 (+14.3%) |
| 32 MiB in | 113,715 | **88,922 (−21.8%)** | 108,451 (−4.6%) | 128,562 (+13.1%) |
| 48 MiB in | 102,920 | **83,462 (−18.9%)** | 96,813 (−5.9%) | 120,532 (+17.1%) |
| 64 MiB in | 109,113 | **87,455 (−19.8%)** | 103,117 (−5.5%) | 125,783 (+15.3%) |

## Limits

- The formula was not discovered by a search: we knew from the data set's description that the columns are hillshades and
  tried the textbook illumination formula. The fit then found the sun positions.
- It is one data set. Tables with computed columns are common, but each needs its own formula; a general search for
  formulas between columns is in [formula search](../formula-search/README.md).
- On a long table a lookup of past values gets close to the formula (15.7% against 18.2% with CM3 on 24 MiB); on 2 MiB the
  formula gains three to five times as much as the lookup on the unseen pieces.
- Encoding and decoding take seconds for the transform; the fit needs SciPy, the decoder only NumPy.

## Run it

```sh
python3 research/formula-columns/formula_columns.py encode runs/large/raw/covertype-prefix runs/cover.fcl
python3 research/formula-columns/formula_columns.py decode runs/cover.fcl runs/cover.back
cmp runs/large/raw/covertype-prefix runs/cover.back
python3 research/formula-columns/evaluate.py standard runs/large/raw/covertype-prefix runs runs/formula.jsonl
```
