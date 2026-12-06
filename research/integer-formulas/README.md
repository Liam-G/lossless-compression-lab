# Whole-file square, product and modular-square formulas

> **Verdict: no meaningful gain on real data.** Best real input: Q: the record archive as an integer, −0.0006% vs zstd -19.
>
> Part of [chapter 2](../../report/2-formulas.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

Can a whole file, read as one huge integer, be written as a sum of squares, a product of consecutive integers or a modular square, with a short remainder?

## How it works

```mermaid
flowchart LR
    I["Integer or interval"] --> T["Fit square, consecutive product or modular root"]
    T --> W["Transmit parameters and exact correction"]
```

Greedy searches fit each formula family to the full integer and store the formula plus the exact remainder.

<details><summary>Technical details</summary>

What is left to send after fitting a whole integer with squares, products of consecutive integers, or a modular square preceded by a sparse polynomial?

**Mechanism and test.** A compact root helps a restricted residue class or a value near a simple product. Outliers need more correction bits. Comparing profiles on the full integer limits conclusions drawn from specially chosen mathematical examples.

QFE1 recursively describes the signed error after a floor square, a nearest square or the nearest of the allowed squares and consecutive products. QMS1 chooses a compact root modulo 2ᵇ for eligible odd integers congruent to 1 modulo 8. QFC1 transmits the width, prefix length, divisor, positions and values of sparse prefix coefficients, and the modular root of the suffix. The QMS1/QFC1 encoders require at least three significant bits and the stated congruence.

</details>

## The formula

$$N = \sum_j s_j^2 \;\text{(greedy)},\quad N = s(s+1)+r,\quad N \equiv y^2 \pmod{2^b}$$

## Worked example

N = 1,000,003 = 1000² + 3: the square root 1000 plus the remainder 3 is shorter than N only because N happens to sit next to a square. For a random N the remainder is about √N, i.e. half the bits, and the root is the other half.

## Example with real data

**Real data: the first 16 bytes of Q as an integer.**

```text
bytes: 0a 9b 1b b0 80 2a c0 15 55 55 55 55 55 55 55 55
N     = 14097647579803721346536395006480307541   (124 bits)
factors below 1000: 3^2 · 7; cofactor 118 bits
square:    N = 3754683419384878225² + 5904961208401156916
           root 62 bits + remainder 63 bits = more than N
factoring and formulas re-express N; the parts together never need fewer bits than N
```

## Results on 20 MiB inputs

Every archive below decoded byte-exact. *Our archive* is this project's own format. *Same standard tool* compresses the raw bytes with gzip, zstd or xz, then this project's transform output (its archive without any compressor at its end) with the same tool and settings; shown is the smallest result where the transform helps (bold), or else the smallest result. *Best standard tool* is the smallest of gzip, bzip2, xz, Zstandard, Brotli and PPMd (plus domain codecs for images, page rasters and video) on the raw bytes. *Difference* compares it with our archive, or with the transform followed by a tool where that beats the same tool alone; negative = ours is smaller.

| Input | Kind | Raw bytes | Our archive | Same standard tool: raw → our transform first | Best standard tool | Difference |
|---|---|---:|---:|---:|---:|---:|
| Rendered manual: Graphviz library | real | 24,283,584 | 24,209,213 (`integer-modular-adjusted`) | 1,375,968 → 23,904,012 (17.4× larger; xz -6, `integer-modular-adjusted`) | 175,164 (DjVu) | 138.2× larger |
| Q: the record archive as an integer | derived from real | 96,994,187 | 96,994,051 (`integer-composite`) | 96,996,420 → 96,996,284 (136 bytes smaller; zstd -3, `integer-composite`) | 96,994,649 (zstd -19) | −0.0006% |
| Uniform random bytes | control | 25,165,824 | 25,165,838 (`integer-modular-adjusted`) | — | 25,165,869 (brotli -11) | −0.0001% |

### Charts

*Left chart: every measured profile on every input, as a percentage of the raw size (lower is better; standard tools below the line). Other charts: entropy before and after the transform and the change in size with gzip, Zstandard and xz.*

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on cofattore-Q.base256.](figures/paired-cofattore-Q.base256.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on manual-library.](figures/paired-manual-library.svg)

<details><summary>All profiles, timings and entropy tables</summary>

<!-- BEGIN generated project measurements -->

Each archive passed a byte-for-byte round trip. *Bytes saved* is raw size minus archive (and any reference the decoder needs). Timings are one run on a shared desktop.

These tables list every measured profile. The comparison with the best standard tool on each input (gzip, bzip2, xz, Zstandard, Brotli, PPMd and the domain codecs) is the Results table above.

### Archive comparison across inputs

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

Read down a column to compare methods on identical input. Lower is better. 100% is the raw file size. Where available, standard codecs appear below the dividing line. Near 100%, cells give the exact byte difference from raw (+ means larger). Below 0.1%, they give the exact delivered total. A dash means the combination was unmeasured.

The paired figures below measure preprocessing separately. H0 measures byte frequencies. H1 conditions on the previous byte. The tables give both in bits per byte of their own stream. The figures express model costs per original byte. H0 counts every byte. H1 counts each adjacent pair, omitting the first byte’s marginal cost. Positive compressor savings mean a smaller compressed file.

### cofattore-Q.base256 · 96,994,187 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on cofattore-Q.base256.](figures/paired-cofattore-Q.base256.svg)

Of 1 measured profiles on this input, 0 reduced gzip size, 1 reduced Zstandard size and 0 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `integer-composite` | 96,994,051 | 8.0000 → 8.0000 | 7.9995 → 7.9995 | 8.0000 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `integer-composite` | 97,007,989 → 97,009,424 (-0.00%) | 96,996,420 → 96,996,284 (+0.00%) | 96,998,528 → 96,998,916 (-0.00%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `integer-composite` | 96,994,051 | +136 | 225.062 | 27.288 |
| `integer-floor` | 96,994,288 | -101 | 95.815 | 24.662 |
| `integer-mixed` | 96,994,272 | -85 | 134.060 | 45.895 |
| `integer-modular` | 96,994,197 | -10 | 286.466 | 38.694 |
| `integer-nearest` | 96,994,277 | -90 | 119.752 | 34.661 |

Same-input baseline archives (bytes) · XZ 9 extreme 96,998,528 · Zstandard 19 96,994,649 · Zstandard 3 96,996,424

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#cofattore-qbase256)

### manual-library · 24,283,584 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on manual-library.](figures/paired-manual-library.svg)

Of 1 measured profiles on this input, 0 reduced gzip size, 0 reduced Zstandard size and 0 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `integer-modular-adjusted` | 24,209,213 | 1.0898 → 7.9849 | 0.7688 → 7.9163 | 7.9604 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `integer-modular-adjusted` | 2,189,641 → 23,913,542 (-992.12%) | 1,903,362 → 23,909,032 (-1156.15%) | 1,375,968 → 23,904,012 (-1637.25%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) | Peak KiB (encode / decode) |
|---|---:|---:|---:|---:|---:|
| `integer-composite-adjusted` | 24,283,599 | -15 | 346.351 | 6.927 | 436,328 / 180,836 |
| `integer-modular-adjusted` | 24,209,213 | +74,371 | 89.804 | 11.867 | 378,504 / 178,516 |

Same-input baseline archives (bytes) · DjVu 202,780 · DjVu (separated foreground) 202,666 · DjVu (wide strips) 175,164 · CCITT Group 4 1,678,602 · JBIG 1,049,864 · 1-bit PNG 1,996,848 · XZ 9 extreme 1,304,420 · Zstandard 19 1,457,017 · Zstandard 3 1,903,366

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#manual-library)

### uniform · 25,165,824 raw bytes

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) | Peak KiB (encode / decode) |
|---|---:|---:|---:|---:|---:|
| `integer-composite-adjusted` | 25,165,841 | -17 | 106.419 | 23.725 | 377,976 / 185,312 |
| `integer-modular-adjusted` | 25,165,838 | -14 | 92.722 | 14.407 | 377,716 / 184,604 |

Same-input baseline archives (bytes) · XZ 9 extreme 25,167,136 · Zstandard 19 25,166,414 · Zstandard 3 25,166,414

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#uniform)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-integer-formulas --project integer-formulas --all-profiles
```

[Dataset preparation](../large-scale/README.md#inputs) · [Archive hashes and settings](../large-scale/results/archives.jsonl)

A separate paired run also records entropy, stream hashes and the three backend sizes.

```sh
mkdir -p runs/paired
python3 research/large-scale/entropy_bench.py integer-composite runs/large/raw/cofattore-Q.base256 runs/paired/integer-formulas.json
```

[All paired stream hashes and compressor versions](../large-scale/results/preprocessing.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

s and r together carry log₂ N bits for a typical N; formulas move bits around without removing them.

## Small-scale results

The entire 96,994,187-byte FX2 cofactor was encoded by each profile. Each independent decode was compared with canonical Q; the final archive includes all coefficients, signs and widths. Shared arithmetic software and the encoder’s temporary root are excluded.

Floor, nearest and mixed QFE1 descriptors gave 96,994,288, 96,994,277 and 96,994,272 bytes. QMS1 gave 96,994,197. The sparse prefix and modular suffix gave 96,994,051, saving 136 bytes. The original search identified 232 prefix bytes, 42 nonzero coefficients and divisor 12. [Full archive sizes, times and hashes](../large-scale/results/by-dataset.md)

## Run it

Run these commands from the repository root. The [large-suite instructions](../large-scale/README.md) give input preparation, dependencies and the complete benchmark command.

```sh
mkdir -p runs
# Use a Python environment containing gmpy2 for this project.
"${GMP_PYTHON:-python3}" research/integer-formulas/run.py composite "$Q" runs/q.qfc
"${GMP_PYTHON:-python3}" research/integer-formulas/run.py decode runs/q.qfc runs/q-formula.restored
cmp "$Q" runs/q-formula.restored
```
