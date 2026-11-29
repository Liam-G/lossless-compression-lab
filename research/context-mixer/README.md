# CM3 context mixing

> **Verdict: wins on real data.** Best: Wikipedia text, 24 MiB, −10.8% vs PPMd.
>
> On the full enwik8 (100 MB): **17,811,463 B**, better than paq8l -8 (17,916,450, published) and xz (24,703,772); see [chapter 6](../../report/6-text.md).
>
> Part of [chapter 6](../../report/6-text.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

How well can a context-mixing compressor written from scratch in this project compress English Wikipedia?

## How it works

```mermaid
flowchart LR
    I["Decoded bit prefix"] --> T["Blend context, match and learned predictions"]
    T --> W["Arithmetic-code the next bit and update state"]
```

Dozens of small models (previous bytes, words, markup, long matches, a small LSTM network) each predict the next bit; learned mixers combine them and an arithmetic coder writes the result.

<details><summary>Technical details</summary>

How much does the lab's text compressor gain when it combines byte and word contexts, longer matches, a second mixer and a recurrent predictor? The historic full-file run used the v9 configuration and the binary called cm3_v11. The retained log records the original result.

**Mechanism and test.** Better probabilities shorten the arithmetic-coded stream. Models share decoder-synchronized state, while large tables and neural updates cost time and memory. Compare model additions on the same prefix before transferring the conclusion to a full run.

Each predictor supplies a probability for the next bit. The mixer combines them before arithmetic coding. Both processors update from the same decoded prefix. The profile and floating-point implementation are part of the shared decoder configuration. Use the same binary and CPU for encoding and decoding. The file carries its length and range-coded data. The benchmark directly compares restored contents and hashes the source.

</details>

## The formula

$$p = \sigma\Big(\sum_i w_i\,\mathrm{st}(p_i)\Big),\;\mathrm{st}(p)=\ln\tfrac{p}{1-p},\qquad w_i \leftarrow w_i + \eta\,(y-p)\,\mathrm{st}(p_i),\qquad L = -\sum_t \log_2 p_t(y_t)$$

## Worked example

Predicting the bit after `th`: the order-2 model says 'e' is likely (p = 0.6 for the next bit pattern), the word model agrees (0.8), the mixer weights them by how often each was right recently and outputs 0.85; the arithmetic coder spends −log₂ 0.85 ≈ 0.23 bits if the guess is right.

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

## Entropy before and after

*Not applicable or not yet measured: this method writes its own archive rather than a reshaped stream for another compressor, or the entropy run has not reached it yet.*

## Results on 20 MiB inputs

Every archive below decoded byte-exact. *Our archive* is this project's own format. *Our transform → standard tool* reshapes the bytes reversibly and hands the result to gzip, zstd or xz; it is listed only where it beats that same tool on the raw bytes. *Best standard tool* is the smallest of gzip, bzip2, xz, Zstandard, Brotli and PPMd (plus domain codecs for images, scans and video) on the raw bytes. *Difference* compares the better of our two columns with it; negative = ours is smaller.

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

## Columns in the model instead of a table transform (2 MiB screens)

[`column_state.hpp`](column_state.hpp) tells CM3 which field the next byte is in, its offset there, and the same field
of the row above, from past bytes only (no field cap, nothing stored). Contexts and settings were chosen on the first
2 MiB of forest-cover (−22.4%) and NOAA 1990 (−8.2%), frozen, then run once on the samples below.

Small tables (`CM3_BITS=18`), no LSTM. The baseline and the control are exact code lengths; the column results are real
archives, decoded and compared ([data](results/columns-holdout.json), [script](columns_eval.py)). *Control* adds four
ordinary contexts (`o10,h20,o3w,st2`) instead.

| 2 MiB sample | CM3 | Control | Column contexts |
|---|---:|---:|---:|
| covertype, 16 MiB in | 180,234 | -0.10% | -41.00% |
| noaa-2020 | 79,443 | -0.51% | -8.82% |
| noaa-2020, 16 MiB in | 86,261 | -0.32% | -7.53% |
| kennedy.xls | 14,371 | +0.95% | -7.31% |
| nci | 77,935 | -0.47% | -11.03% |
| osdb | 485,213 | +0.02% | +0.04% |
| sao | 1,270,596 | -0.03% | -0.00% |
| xml | 148,384 | -0.07% | -0.26% |
| samba | 1,045,049 | -0.04% | -0.03% |
| webster | 338,824 | -0.04% | -0.50% |
| enwik8 | 448,773 | +0.03% | -0.29% |
| mozilla | 407,724 | -0.02% | -0.10% |

On the later forest-cover slice, re-laying the bytes by 64 fields × 16 positions first and then using plain CM3 gives
106,116 bytes (−41.1%): the transform and the contexts **tie** there. On the first 2 MiB the contexts win. The same re-layout makes NOAA
41% worse; it is not the transform the benchmark uses there (fields only), so it is no comparison. These are small
screens, not benchmark results.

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
