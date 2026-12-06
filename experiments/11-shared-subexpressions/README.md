# Experiment 11 · Grammars and shared subexpressions

> **Verdict: wins on data derived from real data.** Best: Our formula listing as text, −6.2% vs PPMd.
>
> Part of [chapter 2](../../report/2-formulas.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

How often must a piece of an expression repeat before defining it once and referring to it pays off?

## How it works

```mermaid
flowchart LR
    I["Token stream"] --> T["Discover repeated pairs or nested expressions"]
    T --> W["Emit definitions once and refer back"]
```

The same instruction listing is stored flat, as a sequence grammar (repeated runs become rules) or as a graph of shared subexpressions.

<details><summary>Technical details</summary>

How often must an instruction or subexpression recur before a grammar definition pays for itself?

Statico M1 defines grammar symbols on first use and refers to them by frequency class and index. This study compares sequence and expression-aware sharing with a common literal alphabet.

**Mechanism and test.** Reuse repays the first definition only after sufficient repetition. The flat stream controls for token escaping. An expression DAG and a sequence grammar expose different kinds of repetition in the same input.

Flat emits byte tokens. Grammar replaces frequent adjacent token pairs when measured savings exceed a definition. DAG discovers repeated balanced parenthesized expressions, processing nested definitions before parents. Both serialize a rule count, lengths and token bodies, followed by a root token stream. The first 126 rules have one-byte references. High-byte literals use an escape. Every profile uses the same literal representation. The decoder expands only references to previously defined rules.

The [codec](codec.py) defines the profiles in wire order. Pass a profile name with `encode --profile NAME`. The [benchmark protocol](../../PROTOCOL.md) specifies the common archive header, byte accounting and decoder delivery convention.

</details>

## The formula

$$L(\text{rule}) + \sum_{\text{uses}} L(\text{reference}) \;<\; \text{uses}\times L(\text{subexpression})$$

## Worked example

If `(x*240+3)` occurs 100 times, defining it once (≈ 12 bytes) and referring to it with a 1-byte index saves about 100 × 11 bytes. Used twice, the rule does not pay.

## Example with real data

**Real data: the start of the project's instruction listing (each line maps x to a new x; the chain starts at 0 and ends at the target number).**

```text
x=0
x=(3*(80*x+1))
x=(3*(20*(4*x+1)+1))
x=(3*(10*(4*(2*x+1)+1)-1))
x=(2*(60*(2*x+1)+1))
x=(20*(12*x-1)-1)
```

## Entropy before and after

| Input | Stream | H₀ | H₁ | H₂ | adaptive order-2 | gzip | bzip2 | xz | PPMd | CM3 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Our formula listing as text | original | 3.611 | 1.153 | 0.888 | 0.890 | 2,723,451 | 1,520,262 | 1,773,272 | 1,409,680 | 1,333,802 |
| Our formula listing as text | `pilot11-dag` | 1.779 | 0.642 | 0.531 | 0.557 | 2,139,467 | 1,446,345 | 1,614,068 | 1,322,434 | 1,261,816 |

*Entropies in bits per **original** byte (H: plug-in, optimistic; adaptive: what a decoder that learns as it goes really pays). Sizes in bytes: gzip -9, bzip2 -9, xz -9e, PPMd order 10 (round-trip checked) and CM3 (our context mixer, cost only). A transform makes data more compressible for a tool when the second row is smaller than the first. Measured November 2026 with [`entropy_ladder.py`](../../research/large-scale/entropy_ladder.py).*

## Results on 20 MiB inputs

Every archive below decoded byte-exact. *Our archive* is this project's own format. *Same standard tool* compresses the raw bytes with gzip, zstd or xz, then this project's transform output (its archive without any compressor at its end) with the same tool and settings; shown is the smallest result where the transform helps (bold), or else the smallest result. *Best standard tool* is the smallest of gzip, bzip2, xz, Zstandard, Brotli and PPMd (plus domain codecs for images, page rasters and video) on the raw bytes. *Difference* compares it with our archive, or with the transform followed by a tool where that beats the same tool alone; negative = ours is smaller.

| Input | Kind | Raw bytes | Our archive | Same standard tool: raw → our transform first | Best standard tool | Difference |
|---|---|---:|---:|---:|---:|---:|
| Our formula listing as text | derived from real | 25,165,824 | 9,357,678 (`pilot11-dag`) | 1,409,680 → 1,322,434 (**6.2% smaller**; PPMd, `pilot11-dag`) | 1,409,680 (PPMd) | **−6.2%** |

### Charts

*Left chart: every measured profile on every input, as a percentage of the raw size (lower is better; standard tools below the line). Other charts: entropy before and after the transform and the change in size with gzip, Zstandard and xz.*

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on formula-text.](figures/paired-formula-text.svg)

<details><summary>All profiles, timings and entropy tables</summary>

<!-- BEGIN generated project measurements -->

Each archive passed a byte-for-byte round trip. *Bytes saved* is raw size minus archive (and any reference the decoder needs). Timings are one run on a shared desktop.

These tables list every measured profile. The comparison with the best standard tool on each input (gzip, bzip2, xz, Zstandard, Brotli, PPMd and the domain codecs) is the Results table above.

### Archive comparison across inputs

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

Read down a column to compare methods on identical input. Lower is better. 100% is the raw file size. Where available, standard codecs appear below the dividing line. Near 100%, cells give the exact byte difference from raw (+ means larger). Below 0.1%, they give the exact delivered total. A dash means the combination was unmeasured.

The paired figures below measure preprocessing separately. H0 measures byte frequencies. H1 conditions on the previous byte. The tables give both in bits per byte of their own stream. The figures express model costs per original byte. H0 counts every byte. H1 counts each adjacent pair, omitting the first byte’s marginal cost. Positive compressor savings mean a smaller compressed file.

### formula-text · 25,165,824 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on formula-text.](figures/paired-formula-text.svg)

Of 1 measured profiles on this input, 1 reduced gzip size, 1 reduced Zstandard size and 1 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `pilot11-dag` | 9,357,678 | 3.6110 → 4.7847 | 1.1528 → 1.7253 | 1.7791 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `pilot11-dag` | 2,958,719 → 2,322,775 (+21.49%) | 4,118,040 → 2,187,854 (+46.87%) | 1,856,404 → 1,625,172 (+12.46%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) | Peak KiB (encode / decode) |
|---|---:|---:|---:|---:|---:|
| `pilot11-dag` | 9,357,678 | +15,808,146 | 409.926 | 6.981 | — / — |
| `pilot11-flat` | 25,179,662 | -13,838 | 23.571 | 51.652 | 24,920 / 23,468 |

Same-input baseline archives (bytes) · XZ 9 extreme 1,773,272 · Zstandard 19 1,807,329 · Zstandard 3 4,118,041

[Input hash and all measured codecs](../../research/large-scale/results/by-dataset.md#formula-text)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-11-shared-subexpressions --project 11-shared-subexpressions --all-profiles
```

[Dataset preparation](../../research/large-scale/README.md#inputs) · [Archive hashes and settings](../../research/large-scale/results/archives.jsonl)

A separate paired run also records entropy, stream hashes and the three backend sizes.

```sh
mkdir -p runs/paired
python3 research/large-scale/entropy_bench.py pilot11-dag runs/large/raw/formula-text runs/paired/11-shared-subexpressions.json
```

[All paired stream hashes and compressor versions](../../research/large-scale/results/preprocessing.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

This is grammar compression: it pays exactly when repetitions are long and frequent. On our formula listing it helps xz-6 a lot, but PPMd on the raw text still does better.

## Small-scale results

Sweep one through sixteen copies of a parenthesized expression, plus a sequence of distinct bytes. Render actual affine instructions as expression strings for two further tests. Each measured decoder runs a second time in a fresh process for its own peak RSS measurement.

Subtrees are recognized by their exact byte spelling. The sequence parser is greedy and considers its most frequent pair at each round. Rule storage in bytes and process RSS are reported separately.

The [benchmark driver](benchmark.py) freezes the corpus construction. The same seeded uniform control has the first planted input's length. Every profile runs once per file in a fresh worker. [Fixture provenance](../../fixtures/README.md).

One full expression already contains two copies of its inner subtree. DAG beat flat on that first input, and two full expressions were the first tested case where its 28-byte archive also beat the 31-byte source.

| Input | Raw bytes | Smallest profile (first on ties) | Archive bytes | Zstd bytes |
|---|---:|---|---:|---:|
| reuse-1 | 15 | dag | 24 | 28 |
| uniform | 15 | flat | 32 | 28 |
| reuse-2 | 31 | dag | 28 | 31 |
| reuse-3 | 47 | dag | 30 | 31 |
| reuse-4 | 63 | dag | 32 | 32 |
| reuse-8 | 127 | dag | 40 | 32 |
| reuse-16 | 255 | grammar | 55 | 32 |
| distinct | 128 | flat | 141 | 141 |
| affine-0.bin-expressions | 1,727 | grammar | 367 | 307 |
| affine-1.bin-expressions | 1,731 | grammar | 362 | 314 |

All 30 profile archives decoded byte for byte. The [trial measurements](results/reference/trials.csv) give timings, peak RSS, metadata, bundle bytes and method details. The [full comparison](results/reference/comparison.csv) includes every profile and both baselines. [Environment and source hashes](results/reference/environment.json).

## Run it

Run from this folder on Linux with Python 3.10 or newer and the Zstd CLI. The codec writes new output files. Choose a fresh directory for each benchmark run.

```sh
python3 ../../lab.py 11 test
python3 ../../lab.py 11 encode ../../fixtures/grammar-1061fc7.txt sample.lcx
python3 ../../lab.py 11 decode sample.lcx sample.restored
cmp ../../fixtures/grammar-1061fc7.txt sample.restored
python3 ../../lab.py 11 benchmark ../../runs/recheck-11
```
