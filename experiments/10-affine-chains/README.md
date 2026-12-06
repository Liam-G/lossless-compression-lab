# Experiment 10 · Affine instruction chains

> **Verdict: no meaningful gain on real data.** Best real input: Our archived formula instructions, −0.4% vs bzip2 -9.
>
> Part of [chapter 2](../../report/2-formulas.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

Our own lab produced long lists of 'multiply by a, add b' instructions. What is the most compact way to write that instruction stream, and how fast can it be replayed?

## How it works

```mermaid
flowchart LR
    I["Signed multiplier and offset pairs"] --> T["Use fixed shortcuts or learned dictionaries"]
    T --> W["Write instruction codes and escapes"]
```

Three encodings of the (a, b) pairs are compared, including one byte for the most common multiplier, and two ways of replaying the chain (one step at a time or by balanced composition).

<details><summary>Technical details</summary>

Which format best describes an affine instruction stream, and how does evaluation order affect reconstruction time?

The reference C encoder stores common a=240 instructions in one byte, falls back to ZigZag varints, and evaluates chains sequentially or by balanced composition using GMP.

**Mechanism and test.** Frequent pairs benefit when their common form has a short code. A learned table adds a delivery cost and its indexed instructions may be longer than a fixed shortcut. Reconstruction speed and instruction size answer different questions.

Input is a sequence of big-endian signed 16-bit (a,c) pairs with a verbatim partial tail. The fixed profile ports the 240 shortcut and both escape cases. Dictionary transmits the ordered multiplier table. Conditional additionally transmits the modal c per multiplier and codes deviations from it. Both dictionary profiles encode the multiplier index and signed residual with varints. Decode the same instructions into their original bytes, and evaluate x ← a·x+c from x=0 using both sequential and balanced algorithms. Compare the exact resulting integers.

The [codec](codec.py) defines the profiles in wire order. Pass a profile name with `encode --profile NAME`. The [benchmark protocol](../../PROTOCOL.md) specifies the common archive header, byte accounting and decoder delivery convention.

</details>

## The formula

$$x_{k+1} = a_k\,x_k + c_k,\qquad x_n = A\,x_0 + C \text{ by composing } (a,c)\circ(a',c') = (aa',\,ac'+c)$$

## Worked example

The chain (×240, +3), (×240, −7) is one byte each when 240 is the common multiplier and the offsets are small; the composition gives the same result in one step, which makes decoding faster but not the archive smaller.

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
| Our archived formula instructions | original | 3.794 | 2.386 | 1.988 | 2.010 | 9,024,248 | 6,265,260 | 6,867,572 | 6,374,796 | 6,256,771 |
| Our archived formula instructions | `pilot10-fixed` | 1.982 | 1.977 | 1.591 | 2.040 | 6,245,010 | 6,260,911 | 6,304,896 | 6,324,009 | 6,227,388 |

*Entropies in bits per **original** byte (H: plug-in, optimistic; adaptive: what a decoder that learns as it goes really pays). Sizes in bytes: gzip -9, bzip2 -9, xz -9e, PPMd order 10 (round-trip checked) and CM3 (our context mixer, cost only). A transform makes data more compressible for a tool when the second row is smaller than the first. Measured November 2026 with [`entropy_ladder.py`](../../research/large-scale/entropy_ladder.py).*

## Results on 20 MiB inputs

Every archive below decoded byte-exact. *Our archive* is this project's own format. *Same standard tool* compresses the raw bytes with gzip, zstd or xz, then this project's transform output (its archive without any compressor at its end) with the same tool and settings; shown is the smallest result where the transform helps (bold), or else the smallest result. *Best standard tool* is the smallest of gzip, bzip2, xz, Zstandard, Brotli and PPMd (plus domain codecs for images, page rasters and video) on the raw bytes. *Difference* compares it with our archive, or with the transform followed by a tool where that beats the same tool alone; negative = ours is smaller.

| Input | Kind | Raw bytes | Our archive | Same standard tool: raw → our transform first | Best standard tool | Difference |
|---|---|---:|---:|---:|---:|---:|
| Our archived formula instructions | derived from real | 25,165,824 | 6,304,526 (`pilot10-fixed`) | 7,130,652 → 6,241,135 (**12.5% smaller**; brotli -11, `pilot10-fixed`) | 6,265,260 (bzip2 -9) | **−0.4%** |

### Charts

*Left chart: every measured profile on every input, as a percentage of the raw size (lower is better; standard tools below the line). Other charts: entropy before and after the transform and the change in size with gzip, Zstandard and xz.*

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on affine-pairs.](figures/paired-affine-pairs.svg)

<details><summary>All profiles, timings and entropy tables</summary>

<!-- BEGIN generated project measurements -->

Each archive passed a byte-for-byte round trip. *Bytes saved* is raw size minus archive (and any reference the decoder needs). Timings are one run on a shared desktop.

These tables list every measured profile. The comparison with the best standard tool on each input (gzip, bzip2, xz, Zstandard, Brotli, PPMd and the domain codecs) is the Results table above.

### Archive comparison across inputs

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

Read down a column to compare methods on identical input. Lower is better. 100% is the raw file size. Where available, standard codecs appear below the dividing line. Near 100%, cells give the exact byte difference from raw (+ means larger). Below 0.1%, they give the exact delivered total. A dash means the combination was unmeasured.

The paired figures below measure preprocessing separately. H0 measures byte frequencies. H1 conditions on the previous byte. The tables give both in bits per byte of their own stream. The figures express model costs per original byte. H0 counts every byte. H1 counts each adjacent pair, omitting the first byte’s marginal cost. Positive compressor savings mean a smaller compressed file.

### affine-pairs · 25,165,824 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on affine-pairs.](figures/paired-affine-pairs.svg)

Of 2 measured profiles on this input, 2 reduced gzip size, 2 reduced Zstandard size and 1 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `pilot10-conditional` | 15,979,518 | 3.7941 → 4.8886 | 2.3861 → 3.4200 | 3.1041 |
| `pilot10-fixed` | 6,304,526 | 3.7941 → 7.9116 | 2.3861 → 7.8929 | 1.9820 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `pilot10-conditional` | 9,973,948 → 9,032,831 (+9.44%) | 9,297,291 → 9,175,295 (+1.31%) | 6,866,512 → 7,840,772 (-14.19%) |
| `pilot10-fixed` | 9,973,948 → 6,245,010 (+37.39%) | 9,297,291 → 6,304,683 (+32.19%) | 6,866,512 → 6,304,896 (+8.18%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `pilot10-conditional` | 15,979,518 | +9,186,306 | 14.732 | 40.837 |
| `pilot10-dictionary` | 15,534,921 | +9,630,903 | 10.654 | 41.492 |
| `pilot10-fixed` | 6,304,526 | +18,861,298 | 1.531 | 28.034 |

Same-input baseline archives (bytes) · XZ 9 extreme 6,867,572 · Zstandard 19 7,421,335 · Zstandard 3 9,297,292

[Input hash and all measured codecs](../../research/large-scale/results/by-dataset.md#affine-pairs)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-10-affine-chains --project 10-affine-chains --all-profiles
```

[Dataset preparation](../../research/large-scale/README.md#inputs) · [Archive hashes and settings](../../research/large-scale/results/archives.jsonl)

A separate paired run also records entropy, stream hashes and the three backend sizes.

```sh
mkdir -p runs/paired
python3 research/large-scale/entropy_bench.py pilot10-conditional runs/large/raw/affine-pairs runs/paired/10-affine-chains.json
```

[All paired stream hashes and compressor versions](../../research/large-scale/results/preprocessing.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

The stream is our own lab output; its regularity (a frequent multiplier) is real but modest, and a good general compressor (bzip2) finds about as much of it.

## Small-scale results

Use a frequent multiplier control and a multiplier-dependent offset control. The two real samples normalize consecutive original formula.bin instructions into the 16-bit interchange format.

The original permits arbitrary-size operands. This study fixes input operand width while the accumulator and composed results use arbitrary-precision integers. The trial details report separate evaluation times in nanoseconds. Overall decode time includes both evaluations.

The [benchmark driver](benchmark.py) freezes the corpus construction. The same seeded uniform control has the first planted input's length. Every profile runs once per file in a fresh worker. [Fixture provenance](../../fixtures/README.md).

The fixed 240 shortcut won the frequent-multiplier case, while the conditional model won the multiplier-dependent offset control. Both evaluation orders produced the same integer for every trial.

| Input | Raw bytes | Smallest profile (first on ties) | Archive bytes | Zstd bytes |
|---|---:|---|---:|---:|
| frequent-multiplier | 640 | fixed | 172 | 358 |
| uniform | 640 | fixed | 1,047 | 653 |
| conditional-offset | 640 | conditional | 347 | 267 |
| affine-0.bin | 512 | fixed | 140 | 309 |
| affine-1.bin | 512 | fixed | 140 | 300 |

All 15 profile archives decoded byte for byte. The [trial measurements](results/reference/trials.csv) give timings, peak RSS, metadata, bundle bytes and method details. The [full comparison](results/reference/comparison.csv) includes every profile and both baselines. [Environment and source hashes](results/reference/environment.json).

### Affine evaluation on the multiplier-dependent offset control

| Format | Archive bytes | Sequential (µs) | Balanced (µs) |
|---|---:|---:|---:|
| fixed | 652 | 13.1 | 34.2 |
| dictionary | 533 | 22.4 | 45.9 |
| conditional | 347 | 13.9 | 38.3 |

## Run it

Run from this folder on Linux with Python 3.10 or newer and the Zstd CLI. The codec writes new output files. Choose a fresh directory for each benchmark run.

```sh
python3 ../../lab.py 10 test
python3 ../../lab.py 10 encode ../../fixtures/affine-0.bin sample.lcx
python3 ../../lab.py 10 decode sample.lcx sample.restored
cmp ../../fixtures/affine-0.bin sample.restored
python3 ../../lab.py 10 benchmark ../../runs/recheck-10
```
