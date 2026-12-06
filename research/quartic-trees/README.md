# Recursive fourth-power quotients

> **Verdict: loses on real data.** Best real input: Q: the record archive as an integer, 2.6× larger vs zstd -19.
>
> Part of [chapter 2](../../report/2-formulas.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

Can Q be written as nested formulas of the form (a⁴ + d⁴) / 2ᵏ, recursing into a and d?

## How it works

```mermaid
flowchart LR
    I["Whole-file integer"] --> T["Decompose recursively into fourth-power operands"]
    T --> W["Write subtree references or explicit operands"]
```

Each node solves for two operands whose fourth powers produce the target, then recurses into the operands until they are small.

<details><summary>Technical details</summary>

How long is a whole-file formula when its operands also have to be specified?cpp` constructs nodes of the form `F(k,a,d) = floor((a⁴ + d⁴) / 2ᵏ)`. The decoder knows how to derive the shift and child widths. The encoder uses integer fourth roots and remainders to construct both children and continues recursively. Small subtrees use a shared 65,536-entry dictionary whose terminal operands are the integers 0 through 15.

**Mechanism and test.** An exact formula can lengthen an archive when each operand requires another description. The fresh full-Q and Wikipedia runs measure how much the recursive operands cost at file scale.

The historical engine accepted the integer width separately. The QW01 wrapper stores the original byte count and significant bit width in a 20-byte header, preserving empty input and leading zero bytes. The original engine supplies the remaining bytes. Each recursive reference or explicitly encoded pair of child descriptions contributes to the formula length.

</details>

## The formula

$$F(k,a,d) = \Big\lfloor\frac{a^4 + d^4}{2^k}\Big\rfloor,\quad a, d \text{ described recursively}$$

## Worked example

To write N with a⁴ + d⁴ ≈ N·2ᵏ, a and d each need about (log₂N + k)/4 bits; recursing into them multiplies the overhead at every level.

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
| Wikipedia text, another 24 MiB | real | 25,165,824 | 69,926,330 (`quartic`) | 6,743,812 → 67,775,588 (10.1× larger; xz -6, `quartic`) | 5,635,275 (PPMd) | 12.4× larger |
| Q: the record archive as an integer | derived from real | 96,994,187 | 247,891,575 (`quartic`) | 96,998,528 → 242,156,092 (2.5× larger; xz -6, `quartic`) | 96,994,649 (zstd -19) | 2.6× larger |

### Charts

*Left chart: every measured profile on every input, as a percentage of the raw size (lower is better; standard tools below the line). Other charts: entropy before and after the transform and the change in size with gzip, Zstandard and xz.*

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on wiki-transfer.](figures/paired-wiki-transfer.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on cofattore-Q.base256.](figures/paired-cofattore-Q.base256.svg)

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
| `quartic` | 69,926,330 | 5.0850 → 7.9560 | 3.8807 → 7.8495 | 22.1067 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `quartic` | 9,232,082 → 69,843,129 (-656.53%) | 8,968,455 → 69,927,942 (-679.71%) | 6,743,812 → 67,775,588 (-905.00%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `quartic` | 69,926,330 | -44,760,506 | 349.841 | 133.186 |

Same-input baseline archives (bytes) · XZ 9 extreme 6,637,336 · Zstandard 19 6,891,038 · Zstandard 3 8,968,456

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#wiki-transfer)

### cofattore-Q.base256 · 96,994,187 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on cofattore-Q.base256.](figures/paired-cofattore-Q.base256.svg)

Of 1 measured profiles on this input, 0 reduced gzip size, 0 reduced Zstandard size and 0 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `quartic` | 247,891,575 | 8.0000 → 7.9669 | 7.9995 → 7.8785 | 20.3612 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `quartic` | 97,007,989 → 247,750,019 (-155.39%) | 96,996,420 → 247,897,261 (-155.57%) | 96,998,528 → 242,156,092 (-149.65%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `quartic` | 247,891,575 | -150,897,388 | 1986.913 | 1309.108 |

Same-input baseline archives (bytes) · XZ 9 extreme 96,998,528 · Zstandard 19 96,994,649 · Zstandard 3 96,996,424

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#cofattore-qbase256)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-quartic-trees --project quartic-trees --all-profiles
```

[Dataset preparation](../large-scale/README.md#inputs) · [Archive hashes and settings](../large-scale/results/archives.jsonl)

A separate paired run also records entropy, stream hashes and the three backend sizes.

```sh
mkdir -p runs/paired
python3 research/large-scale/entropy_bench.py quartic runs/large/raw/wiki-transfer runs/paired/quartic-trees.json
```

[All paired stream hashes and compressor versions](../large-scale/results/preprocessing.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

The two operands together carry at least the information of N, plus the tree's bookkeeping: the archive grew 2.6×.

## Small-scale results

The primary trial measures `quartic` on the complete `wiki-transfer` input (25,165,824 raw bytes). The runner invokes a separate decoder and compares the reconstructed file byte for byte. The earlier measurements below retain their original input sizes.

Fresh Q prefixes of 4 KiB, 64 KiB and 1 MiB produced 11,450, 181,137 and 2,483,741 archive bytes with the wrapper. All decoded exactly. The [historical full-Q measurement](original-full-q.json) recorded 247,891,597 formula bytes before wrapper framing, with 956,890,129 fourth-power nodes when fully expanded and maximum depth 39. It includes matching input and reconstructed SHA-256 digests. A fresh QW01 encode of all 96,994,187 Q bytes produced 247,891,575 archive bytes and passed independent decoding. The receipts preserve each measurement under its own format and build. Both full runs spent more bytes describing the two operands than the original integer occupied. [Prefix replay](../large-scale/results/native-replay/trials.csv)

## Run it

```sh
mkdir -p runs
head -c 4096 "$Q" > runs/q-prefix.bin
python3 research/quartic-trees/codec.py encode runs/q-prefix.bin runs/q.quartic
python3 research/quartic-trees/codec.py decode runs/q.quartic runs/q-prefix.restored
cmp runs/q-prefix.bin runs/q-prefix.restored
python3 research/benchmark_native.py "$Q" runs/native-quartics
```
