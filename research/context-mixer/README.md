# CM3 context mixing

> **Verdict: wins on real data.** Best: Wikipedia text, 24 MiB, −10.8% vs PPMd.
>
> On the full enwik8 (100 MB): **17,752,803 B** with column contexts (17,811,463 without), better than paq8l -8 (17,916,450, published) and xz (24,703,772); see [chapter 6](../../report/6-text.md).
>
> Part of [chapter 6](../../report/6-text.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

How well can a context-mixing compressor written from scratch in this project compress English Wikipedia?

## How it works

<picture><source media="(prefers-color-scheme: dark)" srcset="../../report/figures/how-mixer-dark.svg"><img alt="Predicting one bit of the letter t after 'coun': five small models give 35, 31, 32, 95 and 86 percent; the mixer weighs them and outputs 86.6 percent, so the bit costs 0.21 bits." src="../../report/figures/how-mixer-light.svg"></picture>

Dozens of small models (previous bytes, words, markup, long matches, a small LSTM network) each predict the next bit; learned mixers combine them and an arithmetic coder writes the result.

<details><summary>Technical details</summary>

How much does the lab's text compressor gain when it combines byte and word contexts, longer matches, a second mixer and a recurrent predictor? The historic full-file run used the v9 configuration and the binary called cm3_v11. The retained log records the original result.

**Mechanism and test.** Better probabilities shorten the arithmetic-coded stream. Models share decoder-synchronized state, while large tables and neural updates cost time and memory. Compare model additions on the same prefix before transferring the conclusion to a full run.

Each predictor supplies a probability for the next bit. The mixer combines them before arithmetic coding. Both processors update from the same decoded prefix. The profile and floating-point implementation are part of the shared decoder configuration. Use the same binary and CPU for encoding and decoding. The file carries its length and range-coded data. The benchmark directly compares restored contents and hashes the source.

</details>

## The formula

$$p = \sigma\Big(\sum_i w_i\,\mathrm{st}(p_i)\Big),\;\mathrm{st}(p)=\ln\tfrac{p}{1-p},\qquad w_i \leftarrow w_i + \eta\,(y-p)\,\mathrm{st}(p_i),\qquad L = -\sum_t \log_2 p_t(y_t)$$

## Worked example

Wikipedia after `ll but 7 coun`, fourth bit of the next letter: models that remember 1, 2 and 3 letters give 35%, 31% and 32% for a 1; the ones that remember 4 letters and the word give 95% and 86%. The mixer has learned to trust the last two and outputs 86.6%. The bit is 1, so it costs −log₂ 0.866 ≈ 0.21 bits (a 5-model miniature, [numbers](../../report/data/schemas.json)).

## Example with real data

**Real data: what follows the two letters 'th' in the first 10 MB of enwik8 (an order-2 model).** A context mixer combines many such tables (orders 1–8, words, matches) into one probability per bit.

```text
after 'th' (134,544 times):
  next = 'e'   p = 0.668  cost  0.58 bits
  next = ' '   p = 0.098  cost  3.35 bits
  next = 'a'   p = 0.076  cost  3.72 bits
  next = 'o'   p = 0.038  cost  4.70 bits
  next = 'i'   p = 0.038  cost  4.73 bits
```

## Results on 20 MiB inputs

Every archive below decoded byte-exact. *Our archive* is this project's own format. *Our transform → standard tool* reshapes the bytes reversibly and hands the result to gzip, zstd or xz; it is listed only where it beats that same tool on the raw bytes. *Best standard tool* is the smallest of gzip, bzip2, xz, Zstandard, Brotli and PPMd (plus domain codecs for images, page rasters and video) on the raw bytes. *Difference* compares the better of our two columns with it; negative = ours is smaller.

| Input | Kind | Raw bytes | Our archive | Our transform → standard tool | Best standard tool | Difference |
|---|---|---:|---:|---:|---:|---:|
| Wikipedia text, 24 MiB | real | 25,165,824 | 4,997,716 (`cm3-lstm32`) | — | 5,604,383 (PPMd) | **−10.8%** |

### Charts

*Left chart: every measured profile on every input, as a percentage of the raw size (lower is better; standard tools below the line). Other charts: entropy before and after the transform and the change in size with gzip, Zstandard and xz.*

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

<details><summary>All profiles, timings and entropy tables</summary>

<!-- BEGIN generated project measurements -->

Each archive passed a byte-for-byte round trip. *Bytes saved* is raw size minus archive (and any reference the decoder needs). Timings are one run on a shared desktop.

These tables list every measured profile. The comparison with the best standard tool on each input (gzip, bzip2, xz, Zstandard, Brotli, PPMd and the domain codecs) is the Results table above.

### Archive comparison across inputs

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

Read down a column to compare methods on identical input. Lower is better. 100% is the raw file size. Where available, standard codecs appear below the dividing line. Near 100%, cells give the exact byte difference from raw (+ means larger). Below 0.1%, they give the exact delivered total. A dash means the combination was unmeasured.

This project's published large-file trials measure complete archives. The effect on gzip, Zstandard or XZ after an isolated preprocessing step is unmeasured here.

### wiki-dev · 25,165,824 raw bytes

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `cm3-context` | 5,128,905 | +20,036,919 | 176.900 | 261.540 |
| `cm3-lstm32` | 4,997,716 | +20,168,108 | 1761.612 | 1960.914 |
| `cm3-mix` | 5,017,931 | +20,147,893 | 739.683 | 1013.867 |

Same-input baseline archives (bytes) · XZ 9 extreme 6,602,488 · Zstandard 19 6,873,848 · Zstandard 3 8,951,574

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#wiki-dev)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-context-mixer --project context-mixer --all-profiles
```

[Dataset preparation](../large-scale/README.md#inputs) · [Archive hashes and settings](../large-scale/results/archives.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

Compression is prediction: CM3 lowers the cross-entropy directly, and every extra model that predicts better lowers the size.

## Small-scale results

The primary trial measures `cm3-mix` on the complete `wiki-dev` input (25,165,824 raw bytes). The runner invokes a separate decoder and compares the reconstructed file byte for byte. The earlier measurements below retain their original input sizes.

On the first 131,072 bytes of enwik8, small context tables produced a 34,010-byte archive. The match and second-layer profile produced 33,759. Adding a 32-cell LSTM reduced that to 33,727. The original full 100,000,000-byte run used larger context tables and a 192-cell LSTM. Its verified archive measured 17,811,463 bytes. The prefix run was repeated here. The full result comes from the retained encode/decode log. [Fresh benchmark](results/enwik8-prefix.csv) · [Historical full-file log](results/original-enwik8.log)

## Columns in the model instead of a table transform

<picture><source media="(prefers-color-scheme: dark)" srcset="../../report/figures/how-columns-dark.svg"><img alt="The same weather records. To predict the next character the model looks at the field to the left and the same field one row above. Bars: telling the model the columns beats re-laying the bytes on three tables." src="../../report/figures/how-columns-light.svg"></picture>

> **Result.** Telling CM3 which field it is in shrinks three 24 MiB tables by 16% to 43%, more than re-laying their bytes
> first. It stores nothing extra. On the first 10 MB of enwik8 (full v9 model, LSTM included) it saves 0.29%.

[`column_state.hpp`](column_state.hpp) derives, from past bytes only, the field of the next byte, its offset, and the same
field of the row above (rows end at a newline; fields are split by comma, tab and semicolon; no field cap). Six contexts
use it (`cf,cfp,cfa,cfl,cfn,cra` in `CM3_ADD`) and `CM3_COLMIX=1` adds a mixer selected by the field. Contexts and settings
were chosen on the first 2 MiB of forest-cover and NOAA 1990, then frozen. The default model is unchanged.

Every size below is a real archive, decoded and compared ([script](columns_eval.py)). *Control* adds four ordinary
contexts (`o10,h20,o3w,st2`) instead, to separate column knowledge from simply having more contexts.

**24 MiB tables** (2²⁰ buckets per context, two mixing layers, second match model, no LSTM; [data](results/columns-24mib.jsonl)).
*Transform* is the one the [ladder](../../report/4-preprocessing.md) uses for that table. Before measuring, the script
reproduces the ladder's stream hashes and CM3 sizes exactly.

| Table | CM3 | Control | Transform, then CM3 | Column contexts |
|---|---:|---:|---:|---:|
| NOAA 2020 (fully held out) | 792,642 | −0.62% | 752,557 (−5.06%) | **662,391 (−16.43%)** |
| NOAA 1990 | 753,970 | −0.61% | 698,462 (−7.36%) | **609,614 (−19.15%)** |
| Forest-cover | 1,977,017 | −0.21% | 1,458,635 (−26.22%) | **1,126,892 (−43.00%)** |

- NOAA 1990 and forest-cover contain the 2 MiB used for tuning (8% of each); only NOAA 2020 was never seen.
- The ladder's forest-cover transform stops at 8 fields. Without that cap (64 fields × 16 positions, inverse run and
  compared) it gives 1,247,126 bytes (−36.92%); the column contexts are
  9.6% smaller than that. On one 2 MiB slice the two had tied (106,116 and 106,340 bytes, the first an estimate).
- The NOAA transforms give CM3 +0.1% and +1.1% in the ladder's profile, but −7.4% and −5.1% in this stronger one.
  "A strong model already has this information" was true of one set of settings, not of the model in general. We have
  not found out which setting makes the difference.

**Held-out 2 MiB samples** (2¹⁸ buckets, no LSTM; [data](results/columns-holdout.jsonl)):

| Sample | CM3 | Control | Column contexts |
|---|---:|---:|---:|
| covertype, 16 MiB in | 180,025 | −0.10% | −40.93% |
| noaa-2020 | 79,271 | −0.51% | −8.62% |
| noaa-2020, 16 MiB in | 86,108 | −0.32% | −7.36% |
| kennedy.xls | 14,294 | +0.97% | −6.81% |
| nci | 77,751 | −0.46% | −10.82% |
| osdb | 485,108 | +0.03% | +0.06% |
| sao | 1,270,578 | −0.03% | −0.00% |
| xml | 148,202 | −0.06% | −0.13% |
| samba | 1,045,023 | −0.04% | −0.03% |
| webster | 338,760 | −0.04% | −0.48% |
| enwik8 | 448,762 | +0.03% | −0.29% |
| mozilla | 407,701 | −0.02% | −0.09% |

Text and binaries are not hurt by more than 0.06%. Why kennedy.xls, a binary spreadsheet, gains is not known.

**First 10 MB of enwik8**, full `cm3_v9.config` with the LSTM ([data](results/columns-enwik8-10mb.json)): CM3 v9 1,939,288,
control 1,939,166 (−0.01%), column contexts **1,933,692 (−0.29%)**.

**Full enwik8** (`cm3_columns.config`, the six new tables at 2²⁰ buckets; [data](results/columns-enwik8.json)): 17,811,463 →
**17,752,803 bytes (−0.33%)**, decoded and identical. Why prose gains is not known; timings are not reported, because the
machine was shared and suspended during the run.

A first version of the 2 MiB table compared estimated sizes (baseline) with real archives (columns). The estimate charges
at least 0.00035 bits per bit, so it was 0.1–0.5% high on the compressible samples and overstated those gains by up to
half a point. All arms are archives now.

## Pixel contexts (evaluation running)

`CM3_PIX=1` gives the model the pixels around each bit of a 1-bit page image ([`pixel_state.hpp`](pixel_state.hpp)). The code and
settings were frozen on November 30, 2026, before the evaluation ([script](pixels_eval.py)); the results, good or bad, will be
published here. It is off by default and no number in this report uses it yet.

## Run it

```sh
mkdir -p runs
python3 research/context-mixer/benchmark.py "$CORPUS/enwik8/enwik8" runs/cm3-prefix.csv
CM3_BITS=13 research/build/cm3 c research/statico/tests/data/sample.txt runs/sample.cm
CM3_BITS=13 research/build/cm3 d runs/sample.cm runs/sample.decoded
cmp research/statico/tests/data/sample.txt runs/sample.decoded
```

The benchmark clears inherited CM3 settings and supplies the same explicit profile for encoding and decoding. For the historical configuration, run the following in a clean shell from the repository root. This substantial run originally took about 6,200 seconds to encode and 6,300 seconds to decode, with 2.8 GB of context tables.

```sh
(
  set -a
  . ./research/context-mixer/cm3_v9.config
  set +a
  research/build/cm3 c "$CORPUS/enwik8/enwik8" runs/enwik8.cm
  research/build/cm3 d runs/enwik8.cm runs/enwik8.restored
  cmp "$CORPUS/enwik8/enwik8" runs/enwik8.restored
)
```
