# Prime ordinal and product coding

> **Verdict: no meaningful gain on real data.** Best real input: Q: the record archive as an integer, +0.0110% vs zstd -19.
>
> Part of [chapter 2](../../report/2-formulas.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

Many words of a file are primes or products of primes. Is it cheaper to store a word as the index of its prime (the 1,000th prime) than as the word itself?

## How it works

```mermaid
flowchart LR
    I["Integer word"] --> T["Try partitions, prime ordinals and sums"]
    T --> W["Encode grammar choices and arithmetic streams"]
```

Words are replaced by prime ordinals or factor lists where that is shorter, with selectors marking which words were replaced.

<details><summary>Technical details</summary>

Do savings on many individual prime or factorable words survive the selectors needed for the whole file?

**Mechanism and test.** A prime index can be smaller than its value, but the partition and reconstruction instructions also consume bits. The uniform control tests whether those costs erase the numerical advantage on unstructured input.

Fixed, tree and exploratory profiles partition a source word, transmit the model choice, and use prime ordinals when the chosen grammar permits it. A fourth profile uses prime sums on 2-byte units. Small prime tables are deterministically rebuilt by the decoder. The mode and lengths of both arithmetic streams are in the archive.

</details>

## The formula

$$w = p_k \;\Rightarrow\; \text{store } k,\qquad \log_2 k \approx \log_2 w - \log_2\ln w$$

## Worked example

The 32-bit prime 4,294,967,291 is the 203,280,221st prime: its index needs 28 bits instead of 32, a 4-bit gain, but only about 1 word in 22 is prime and the decoder must be told which words are.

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
| Q: the record archive as an integer | derived from real | 96,994,187 | 97,005,287 (`prime-fixed`) | — | 96,994,649 (zstd -19) | +0.0110% |
| Uniform random bytes | control | 25,165,824 | 25,168,750 (`prime-fixed`) | — | 25,165,869 (brotli -11) | +0.0114% |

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

### cofattore-Q.base256 · 96,994,187 raw bytes

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `prime-explore` | 98,625,024 | -1,630,837 | 30.739 | 9.643 |
| `prime-fixed` | 97,005,287 | -11,100 | 14.531 | 10.304 |
| `prime-sums` | 104,419,953 | -7,425,766 | 12.284 | 9.355 |
| `prime-tree` | 97,006,292 | -12,105 | 23.746 | 9.904 |

Same-input baseline archives (bytes) · XZ 9 extreme 96,998,528 · Zstandard 19 96,994,649 · Zstandard 3 96,996,424

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#cofattore-qbase256)

### uniform · 25,165,824 raw bytes

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `prime-fixed` | 25,168,750 | -2,926 | 3.099 | 1.869 |
| `prime-sums` | 27,092,567 | -1,926,743 | 5.314 | 3.472 |

Same-input baseline archives (bytes) · XZ 9 extreme 25,167,136 · Zstandard 19 25,166,414 · Zstandard 3 25,166,414

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#uniform)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-prime-index-trees --project prime-index-trees --all-profiles
```

[Dataset preparation](../large-scale/README.md#inputs) · [Archive hashes and settings](../large-scale/results/archives.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

The prime-number theorem gives about log₂ ln w bits of gain for a prime word, while flagging which words are primes costs about the same: the selectors eat the savings.

## Small-scale results

The test includes all 96,994,187 bytes of canonical Q and a separate 24 MiB uniform control. Source and archive hashes identify the tested release.

The four whole-Q archives were 97,005,287 (fixed), 97,006,292 (tree), 98,625,024 (exploratory) and 104,419,953 bytes (sums). On this source the fixed representation came closest to raw size. [Full archive sizes, times and hashes](../large-scale/results/by-dataset.md)

## The recursive version: add, factor, index, repeat

A stronger form of the idea: add a small number $d$, factor, replace every prime by its index, treat every index as a new number and do
the same again, down to small literals. [`recursive_index.cpp`](recursive_index.cpp) finds the **cheapest such tree for every 24-bit number** by dynamic
programming, so no better choice of $d$ or of the recursion exists for these choices of code. Two things are given away free, in the method's favour: the probabilities of the
choices (fitted to the data, from three starting points) and the order of the factors.

| 24-bit words of | As they are | Best tree for every word (R = largest d) | Tree or as it is, whichever is shorter | Plain byte statistics |
|---|---:|---:|---:|---:|
| random | 24 | 26.05 (R = 15) | 24.00 | 24.02 |
| dickens (text) | 24 | 24.94 (R = 15) | 24.00 | 13.55 |
| dickens.xz | 24 | 26.05 (R = 15) | 24.00 | 24.02 |
| record archive Q | 24 | 26.05 (R = 15) | 24.00 | 24.02 |
| planted | 24 | 17.63 (R = 0) | 17.64 | 23.36 |

*Bits per word, 200,000 words ([data](recursive.jsonl)). Planted: products of the first 16 primes.*

- On planted products the tree is found and saves 27%.
- On random bytes, xz output and the record archive every word costs 2 bits more as a tree, and leaving words alone is best. An
  index is shorter than its prime (by $\log_2 \ln p$ bits), but the decoder must also be told how many factors there are and how long each
  index is. A number has exactly one factorisation, so a list of factors is another name for the same number: averaged over all 24-bit numbers
  no decodable code of this kind can be shorter than 24 bits.
- Text does not help it: plain byte statistics give 13.6 bits, because text is regular in its letters, not in its prime factors.

## Run it

Run these commands from the repository root. The [large-suite instructions](../large-scale/README.md) give input preparation, dependencies and the complete benchmark command.

```sh
mkdir -p runs
research/build/prime-indices tree "$Q" runs/q.qpi
research/build/prime-indices decode runs/q.qpi runs/q-primes.restored
cmp "$Q" runs/q-primes.restored
```
