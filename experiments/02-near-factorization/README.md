# Experiment 02 · Near-factorization and digit concatenation

> **Verdict: loses on real data.** Best real input: Wikipedia text, another 24 MiB, 4.7× larger vs PPMd.
>
> Part of [chapter 2](../../report/2-formulas.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

Can a number that is *almost* a product of two smaller numbers be stored as the two factors plus a small correction? Does writing a factor's digits side by side make it cheaper?

## How it works

```mermaid
flowchart LR
    I["16-byte integer"] --> T["Try corrected products and split operands"]
    T --> W["Store operands and correction or literal"]
```

For each block the encoder looks for a nearby value that factors well, then stores the factors and the signed difference. A variant splits a large factor into decimal digit groups and recurses into them.

<details><summary>Technical details</summary>

When does a nearby product pay for both factors and the signed correction? Can decimal concatenation make an otherwise expensive factor cheap?

The zero-gap study recovered a hidden factor of a constructed 260-bit product from known decimal geometry. A separate prime-index codec reduced a 130,001-byte planted file to 121,341 bytes.

**Mechanism and test.** A small factor is useful only if both operands and the signed correction are cheap to describe. Perturbed products test that condition directly. Searching more divisors can find shorter records at additional encode cost.

Read 16-byte big-endian words. For each signed correction in {0, ±1, ±2}, try divisors 2–129 and candidates near the integer square root. A product record stores its ZigZag correction and both operands. Each operand carries a decimal suffix width. Width zero stores one integer, while a positive width stores high and low parts, including any internal zero padding. A tag per word selects raw bytes or a product. The first strategy accepts the first improving divisor group. The best strategy retains the cheapest candidate found. Each uses the same 5 ms CPU ceiling per word.

The [codec](codec.py) defines the profiles in wire order. Pass a profile name with `encode --profile NAME`. The [benchmark protocol](../../PROTOCOL.md) specifies the common archive header, byte accounting and decoder delivery convention.

</details>

## The formula

$$N = a\cdot b - \delta,\qquad L = L(a)+L(b)+L(\delta)\;\stackrel{?}{<}\;\lceil\log_2 N\rceil$$

## Worked example

N = 10,403 = 101 × 103 needs 14 bits. The factors need 7 + 7 = 14 bits plus a marker, so even an exact factorisation does not save: the information in N is the information in its factors. With a correction, N = 10,401 = 101·103 − 2 costs 14 bits + δ.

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
| Wikipedia text, another 24 MiB | real | 25,165,824 | 26,751,758 (`pilot02-first-exact`) | 6,743,812 → 6,784,164 (0.6% larger; xz -6, `pilot02-first-exact`) | 5,635,275 (PPMd) | 4.7× larger |

### Charts

*Left chart: every measured profile on every input, as a percentage of the raw size (lower is better; standard tools below the line). Other charts: entropy before and after the transform and the change in size with gzip, Zstandard and xz.*

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on wiki-transfer.](figures/paired-wiki-transfer.svg)

<details><summary>All profiles, timings and entropy tables</summary>

<!-- BEGIN generated project measurements -->

Each archive passed a byte-for-byte round trip. *Bytes saved* is raw size minus archive (and any reference the decoder needs). Timings are one run on a shared desktop.

These tables list every measured profile. The comparison with the best standard tool on each input (gzip, bzip2, xz, Zstandard, Brotli, PPMd and the domain codecs) is the Results table above.

### Archive comparison across inputs

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

Read down a column to compare methods on identical input. Lower is better. 100% is the raw file size. Where available, standard codecs appear below the dividing line. Near 100%, cells give the exact byte difference from raw (+ means larger). Below 0.1%, they give the exact delivered total. A dash means the combination was unmeasured.

The paired figures below measure preprocessing separately. H0 measures byte frequencies. H1 conditions on the previous byte. The tables give both in bits per byte of their own stream. The figures express model costs per original byte. H0 counts every byte. H1 counts each adjacent pair, omitting the first byte’s marginal cost. Positive compressor savings mean a smaller compressed file.

### wiki-transfer · 25,165,824 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on wiki-transfer.](figures/paired-wiki-transfer.svg)

Of 1 measured profiles on this input, 0 reduced gzip size, 0 reduced Zstandard size and 0 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `pilot02-first-exact` | 26,751,758 | 5.0850 → 5.1109 | 3.8807 → 3.6536 | 5.4330 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `pilot02-first-exact` | 9,232,082 → 9,326,152 (-1.02%) | 8,968,455 → 9,001,728 (-0.37%) | 6,743,812 → 6,784,164 (-0.60%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `pilot02-first-exact` | 26,751,758 | -1,585,934 | 705.904 | 4.083 |

Same-input baseline archives (bytes) · XZ 9 extreme 6,637,336 · Zstandard 19 6,891,038 · Zstandard 3 8,968,456

[Input hash and all measured codecs](../../research/large-scale/results/by-dataset.md#wiki-transfer)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-02-near-factorization --project 02-near-factorization --all-profiles
```

[Dataset preparation](../../research/large-scale/README.md#inputs) · [Archive hashes and settings](../../research/large-scale/results/archives.jsonl)

A separate paired run also records entropy, stream hashes and the three backend sizes.

```sh
mkdir -p runs/paired
python3 research/large-scale/entropy_bench.py pilot02-first-exact runs/large/raw/wiki-transfer runs/paired/02-near-factorization.json
```

[All paired stream hashes and compressor versions](../../research/large-scale/results/preprocessing.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

For a typical n-bit number the factors together carry about n bits (log a + log b ≈ log N). Factoring re-expresses the number, it does not shorten it, unless the factors themselves are special (repeated, small, or shared).

## Small-scale results

The generator draws hidden small factors and decimal factors with long internal zero runs. Only serialized products reach the encoder. Exact and perturbed products share the factors. Real inputs include a cofactor window and two executable prefixes.

CPU ceilings can change which candidate is reached on a different machine. The first strategy can finish early. This measures search under an equal upper bound, and actual elapsed search time is recorded.

The [benchmark driver](benchmark.py) freezes the corpus construction. The same seeded uniform control has the first planted input's length. Every profile runs once per file in a fresh worker. [Fixture provenance](../../fixtures/README.md).

On the perturbed products the best combined search used 236 bytes, saving 156 bytes over its better individual extension.

| Input | Raw bytes | Smallest profile (first on ties) | Archive bytes | Zstd bytes |
|---|---:|---|---:|---:|
| hidden-products | 512 | best-split | 236 | 203 |
| uniform | 512 | first-exact | 556 | 525 |
| perturbed-products | 512 | best-combined | 236 | 203 |
| integer.bin | 512 | first-exact | 556 | 525 |
| rusage.elf | 512 | first-exact | 556 | 173 |
| scanner.elf | 512 | first-exact | 556 | 179 |

All 48 profile archives decoded byte for byte. The [trial measurements](results/reference/trials.csv) give timings, peak RSS, metadata, bundle bytes and method details. The [full comparison](results/reference/comparison.csv) includes every profile and both baselines. [Environment and source hashes](results/reference/environment.json).

## Run it

Run from this folder on Linux with Python 3.10 or newer and the Zstd CLI. The codec writes new output files. Choose a fresh directory for each benchmark run.

```sh
python3 ../../lab.py 02 test
python3 ../../lab.py 02 encode ../../fixtures/integer.bin sample.lcx
python3 ../../lab.py 02 decode sample.lcx sample.restored
cmp ../../fixtures/integer.bin sample.restored
python3 ../../lab.py 02 benchmark ../../runs/recheck-02
```
