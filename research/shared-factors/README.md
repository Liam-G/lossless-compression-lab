# Shared-factor trees: hidden units in table columns

> **Verdict: finds real hidden units, but they are rare.** One number m, shared by a whole column, splits every value as
> v = o + m·q + r, and the parts are split again. On 191 held-out tables (code frozen first; their formulas had been read before), 9 kept such a factor and none of 191 copies with
> noise added did. Found unaided: grams that were ounces (×28.35), kilograms that were half pounds, a phone tariff, prices that were binary
> floating point. On those 9 tables CM3 gets 3.2% smaller (powers of ten and differences alone: 0.2%); over all 191 tables xz gains 0.05 points.
>
> Part of [chapter 4](../../report/4-preprocessing.md) of the [report](../../report/README.md). The recursive factor ideas of
> [chapter 1](../../report/1-record-archive.md) made to share their factor. Terms: [glossary](../../report/glossary.md).

## Question

Splitting *one* number into factors, or adding a number and factoring again, never paid in this project: the choice of factors costs as much
as it saves ([division chain](../division-chain/README.md), [prime trees](../prime-index-trees/README.md)). What if one factor is shared by
millions of numbers, so that it is paid once? Then the data becomes longer (each number becomes two or three), as the
[central idea](../../README.md#the-central-idea-make-data-bigger-to-make-it-more-compressible) wants. Does it expose structure?

## How it works

<picture><source media="(prefers-color-scheme: dark)" srcset="../../report/figures/how-units-dark.svg"><img alt="Birth weights in grams are split as 28.35 times q plus r; r is 0 for every baby, because they were weighed in ounces. The spectrum of the weights that occur has a peak at 28.35 grams. On 191 held-out tables such a hidden unit was found in 9, and in none of the same tables with noise added." src="../../report/figures/how-units-light.svg"></picture>

A column of exact numbers (in units of its last decimal) is split by a factor m and an offset o into a quotient q and a remainder r:

$$
v = o + \mathrm{round}(m\,q) + r .
$$

q and r are columns again and are split again, up to three levels. A part is written as it is or as its difference from the row above.
Each value becomes two to four cells in the same row, so the table gets wider.

```text
BirthWeightGm      tree (2835: •, •)            stored
3146.85      →     q = 111, r = 0         →     111,
3288.60      →     q = 116, r = 0         →     116,
3912.30      →     q = 138, r = 0         →     138,
(1,450 births: r = 0 in all of them; 28.35 grams is one ounce)
```

- **Guessing m:** peaks of the spectrum of the set of values (a lattice of step m shows up as a peak at 1/m), the
  greatest common divisor, the commonest gaps, small numbers and clock units (60, 3600, 86400 …). A peak can give a fraction
  such as 2.54, written as the shortest decimal within the resolution of the spectrum.
- **A factor must be exact somewhere:** in at least one split of the tree the remainder must be 0 in 95% of the rows. Without this rule, 38
  of 198 copies with noise added "found" a factor, because splitting a number differently also changes how xz sees its digits.
- **Controls inside the gate:** the same tree search with only powers of ten (10, 100, 1000, 10000) and differences ("ten"). A factor is kept only if
  xz of the whole table (best layout of columns) gets smaller by 0.25% more than with the best tree of that control.
- **Smeared copies:** every number gets noise of a tenth of its standard deviation, which destroys any lattice. Nothing should be found.

Everything after the search is integer arithmetic: $\mathrm{round}(m q) = \lfloor (2qa + b) / 2b \rfloor$ for $m = a/b$.

## Results

The 389 tables of the [formula search](../formula-search/README.md#the-data-chosen-before-looking), the same split. The code and the
[summary](summary.py) were committed before the held-out tables were searched. Every stream was decoded and compared.

| | Held-out (191) | Development (198) |
|---|---:|---:|
| Tables with a factor kept | **9** (17 columns) | 10 (14 columns) |
| Smeared copies with a factor kept | **0** | 2 |
| xz, all tables: powers of ten and differences / with factors | −2.05% / −2.10% | −1.73% / −1.89% |
| xz, the tables with a factor: control / factors | −6.2% / **−7.3%** | −2.3% / −4.8% |
| CM3 told the columns, the same tables: control / factors | −0.2% / **−3.2%** | −1.6% / −3.1% |
| ... tables where the factor beats the control with CM3 | 9 of 9 | 8 of 10 |
| ... tables smaller than as they are with CM3 | 8 of 9 | 8 of 10 |

**What it found, held-out** (decimals as in the table; m in units of the last decimal):

| Table | Column | Tree | Meaning | xz, against the control |
|---|---|---|---|---:|
| births in North Carolina | BirthWeightGm (2 decimals) | 2835 | 28.35 g = one ounce: weighed in ounces | −24.7% |
| youth risk survey | weight (2 decimals) | 22.68 | 0.2268 kg = half a pound | −4.1% |
| health survey (NHEFS, two copies) | ht (5 decimals), wt71 (2) | 3125; 5.67 | heights in steps of 1/32; weights in steps of 0.0567 kg, two ounces | −3.1% |
| the same survey | price71, tax82 (12–15 decimals) | 2.44·10⁸, 3.05·10¹⁰ | 1/4096 and 1/32768: numbers stored as binary floating point | (same) |
| phone churn | total_intl_charge (2 decimals) | 2.7 | the tariff: 27 cents a minute, minutes in tenths | −0.3% |
| New York weather | temp | 18 | Fahrenheit from tenths of a degree Celsius (×1.8) | +2.5% |

**On the development tables:** inches as centimetres (2.54), acres per hectare (2.47105), a bushel weight (1.287), heights in feet
from tenths of a metre (0.328), π/6 in a heart volume (5.23599), and US births counted in steps of 2, then 30, then 10.

**Big data.** The electricity table of a household (2 million rows of meter readings, UCI), the trees found on its first 2 MiB and used unchanged on longer
pieces ([data](results/power.jsonl)):

| Piece | Arm | xz (best layout) | CM3 told the columns |
|---|---|---:|---:|
| 2 MiB | table as it is | 125,028 | 99,981 |
| | powers of ten and differences | −2.8% | −0.7% |
| | factors (current in steps of 0.2 A) | −2.8% | −0.4% |
| | formula (`active = 0.00100447·voltage·current − 2·reactive²/current`) | −3.2% | −1.5% |
| 8 MiB | table as it is | 469,844 | 372,865 |
| | powers of ten and differences / factors / formula | −2.8% / −3.3% / −2.8% | −0.7% / −0.4% / −0.4% |
| 24 MiB | table as it is | 1,296,552 | 1,016,787 |
| | powers of ten and differences / factors / formula | −3.6% / −2.8% / −1.1% | −0.7% / −0.4% / **+1.9%** |

On big data the factor and the formula do **not** grow in value: with CM3 the factor stays at −0.4% and the formula, found on the first 2 MiB,
turns into a loss on 24 MiB (the electricity of a house is not exactly V·I, and the error columns cost more than the model learns
by itself). After the formula, no factor was worth keeping.

## Why so little

- **A unit is a relabelling.** Grams that are ounces have exactly as many different values as the ounces. A strong model that has
  seen each value a few times pays the same for both, so the factor only saves the cost of learning the alphabet of values, and that cost
  shrinks as the table grows. It helps where values hardly repeat (finely printed conversions, floating-point prices) and fades elsewhere.
- **The formula search already gets some of them.** In the birth table the ounces are a column of their own, and the
  [formula search](../formula-search/README.md) found `BirthWeightGm = 28.35·BirthWeightOz`. A shared factor helps when the original unit is no longer in the table.
- **Digits change too.** Splitting a number changes how a text compressor sees its digits. That is why the exact-remainder rule and the
  smeared control are needed. The 0 of 191 smeared hits shows that the rule removes the digit effect, but it passes almost by construction: noise leaves no exact remainder.

## Limits

- Same population and limits as the [formula search](../formula-search/README.md#limits): public teaching tables, at most 2 MiB each.
- **Second use of the held-out tables.** The formula search had been run on them and its formulas read (it found `BirthWeightGm = 28.35·BirthWeightOz`) before this code was written. The code was frozen before it saw them.
- The Fahrenheit factor (New York weather) is kept by the xz gate but makes the table larger than as it is with CM3 (+9%).
- Only integers up to 2⁵² (numbers printed with more digits are left alone) and columns with at least 300 numbers and 24 different values.
- The "ten" control also gains on its own: about 2% from differences, mostly on sorted columns. Both arms are counted against the table as it is.
- With CM3, differences can hurt a lot (New York weather: +25% with the control, +9% with the factor, against the table as it is). A real compressor would choose per column with CM3, not with xz.

## Run it

```sh
python3 research/shared-factors/shared_factors.py encode TABLE.csv OUT && python3 research/shared-factors/shared_factors.py decode OUT BACK
python3 research/shared-factors/evaluate.py search runs/formula-search/csv held-out runs/factors.jsonl 8
python3 research/shared-factors/summary.py runs/factors.jsonl
python3 research/shared-factors/test.py
```

Results: [held-out](results/held-out.jsonl) · [development](results/development.jsonl) · [CM3, held-out](results/cm3-held-out.jsonl) ·
[CM3, development](results/cm3-development.jsonl).
