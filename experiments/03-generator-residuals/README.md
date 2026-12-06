# Experiment 03 · Powers, generator sums and exact residuals

> **Verdict: loses on real data.** Best real input: Wikipedia text, another 24 MiB, 4.7× larger vs PPMd.
>
> Part of [chapter 2](../../report/2-formulas.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

Can a block be written as the output of a simple generator (a power, or a sum of seeded pseudo-random numbers) plus an exact correction?

## How it works

```mermaid
flowchart LR
    I["16-byte word"] --> T["Generate candidate values from seeds"]
    T --> W["Store seed and additive or XOR correction"]
```

The encoder tries a fixed budget of seeds or exponents, keeps the candidate closest to the block, and stores the choice plus the additive or XOR correction.

<details><summary>Technical details</summary>

Which predictor family and correction operator produce the smallest exact archive for a fixed seed budget?

The QGS1 prototype encoded its own 4,096-byte generated control in 21 bytes using three 8-bit seeds. A separate integer-formula search tested powers, products and low-bit filters.

**Mechanism and test.** The kind of error matters. A small integer offset is cheap as a signed difference, while a handful of bit flips can be cheaper as positions. The planted controls vary these independently.

Use 16-byte big-endian blocks. Generate a seventh power or the sum or product of two domain-separated SHAKE256 outputs derived from one seed. Reduce the prediction modulo the block width. Each tag carries the seed or the literal escape. Additive corrections use ZigZag LEB128. XOR corrections store a population count and the bit positions. A low-byte population bound prunes XOR candidates that already cost too much. Test seed budgets of 8, 32 and 64. The inverse requires only the profile, seed and residual.

The [codec](codec.py) defines the profiles in wire order. Pass a profile name with `encode --profile NAME`. The [benchmark protocol](../../PROTOCOL.md) specifies the common archive header, byte accounting and decoder delivery convention.

</details>

## The formula

$$x \approx g_\theta,\quad x = g_\theta + r \;\text{ or }\; x = g_\theta \oplus r,\qquad L = \log_2|\Theta| + L(r)$$

## Worked example

If a 4-byte block equals xorshift32(seed=7) exactly, the archive is the seed: 32 bits for a 32-bit block, no gain. It pays only when the generator produces many bytes from one seed, which happens only if the data really came from that generator.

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
| Wikipedia text, another 24 MiB | real | 25,165,824 | 26,751,758 (`pilot03-power-add-8`) | 6,743,812 → 6,784,084 (0.6% larger; xz -6, `pilot03-power-add-8`) | 5,635,275 (PPMd) | 4.7× larger |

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
| `pilot03-power-add-8` | 26,751,758 | 5.0850 → 5.1127 | 3.8807 → 3.6530 | 5.4349 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `pilot03-power-add-8` | 9,232,082 → 9,328,221 (-1.04%) | 8,968,455 → 9,001,874 (-0.37%) | 6,743,812 → 6,784,084 (-0.60%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) | Peak KiB (encode / decode) |
|---|---:|---:|---:|---:|---:|
| `pilot03-power-add-8` | 26,751,758 | -1,585,934 | 119.629 | 5.821 | 25,204 / 23,608 |
| `pilot03-sum-add-8` | 26,751,758 | -1,585,934 | 121.724 | 3.492 | — / — |

Same-input baseline archives (bytes) · XZ 9 extreme 6,637,336 · Zstandard 19 6,891,038 · Zstandard 3 8,968,456

[Input hash and all measured codecs](../../research/large-scale/results/by-dataset.md#wiki-transfer)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-03-generator-residuals --project 03-generator-residuals --all-profiles
```

[Dataset preparation](../../research/large-scale/README.md#inputs) · [Archive hashes and settings](../../research/large-scale/results/archives.jsonl)

A separate paired run also records entropy, stream hashes and the three backend sizes.

```sh
mkdir -p runs/paired
python3 research/large-scale/entropy_bench.py pilot03-power-add-8 runs/large/raw/wiki-transfer runs/paired/03-generator-residuals.json
```

[All paired stream hashes and compressor versions](../../research/large-scale/results/preprocessing.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

Trying |Θ| seeds buys about log₂|Θ| bits of lucky agreement and costs log₂|Θ| bits to name the seed (counting argument).

## Small-scale results

For each family, generate 24 words and perturb them with a small additive offset or two flipped bits. The real inputs are a cofactor window and medical-image bytes.

Each bounded family has one seed. The SHAKE construction differs from the original three-independent-seed QGS1 format. Timings include generating the catalog entries used by the profile.

The [benchmark driver](benchmark.py) freezes the corpus construction. The same seeded uniform control has the first planted input's length. Every profile runs once per file in a fresh worker. [Fixture provenance](../../fixtures/README.md).

For powers with small offsets, increasing the additive search budget from 8 to 32 to 64 seeds reduced the archive from 144 to 101 to 60 bytes.

| Input | Raw bytes | Smallest profile (first on ties) | Archive bytes | Zstd bytes |
|---|---:|---|---:|---:|
| power-small-offset | 384 | power-add-64 | 60 | 169 |
| uniform | 384 | power-add-8 | 420 | 397 |
| power-bit-flips | 384 | power-xor-64 | 108 | 181 |
| sum-small-offset | 384 | sum-add-64 | 60 | 361 |
| sum-bit-flips | 384 | sum-xor-64 | 108 | 361 |
| product-small-offset | 384 | product-add-64 | 60 | 362 |
| product-bit-flips | 384 | product-xor-64 | 108 | 362 |
| integer.bin | 512 | power-add-8 | 556 | 525 |
| medical.bin | 512 | power-xor-64 | 313 | 137 |

All 162 profile archives decoded byte for byte. The [trial measurements](results/reference/trials.csv) give timings, peak RSS, metadata, bundle bytes and method details. The [full comparison](results/reference/comparison.csv) includes every profile and both baselines. [Environment and source hashes](results/reference/environment.json).

### Search budget on additive power controls

| Seeds tested per word | Archive bytes | Encode time (ms) | Generated words |
|---:|---:|---:|---:|
| 8 | 144 | 0.208 | 24 |
| 32 | 101 | 0.671 | 24 |
| 64 | 60 | 1.398 | 24 |

Point labels give the number of seeds tested per word.

![Measured archive sizes and encoding times at three seed budgets](results/reference/seed-search.png)

## Run it

Run from this folder on Linux with Python 3.10 or newer and the Zstd CLI. The codec writes new output files. Choose a fresh directory for each benchmark run.

```sh
python3 ../../lab.py 03 test
python3 ../../lab.py 03 encode ../../fixtures/medical.bin sample.lcx
python3 ../../lab.py 03 decode sample.lcx sample.restored
cmp ../../fixtures/medical.bin sample.restored
python3 ../../lab.py 03 benchmark ../../runs/recheck-03
```
