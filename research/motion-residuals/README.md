# Motion and spatial residuals on grayscale frame sequences

> **Verdict: loses on real data.** Best real input: Video clip 3 (grayscale frames), +13.1% vs H.264 lossless.
>
> Part of [chapter 5](../../report/5-specialised.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

In video, does storing a motion vector per block improve prediction enough to pay for itself?

## How it works

```mermaid
flowchart LR
    I["Video frame and decoded predecessor"] --> T["Compare spatial, temporal and motion predictors"]
    T --> W["Encode vectors and exact residual pixels"]
```

Each frame is predicted from the previous one with or without per-block motion and from spatial neighbours, and the residual is coded.

<details><summary>Technical details</summary>

When consecutive planes are actual frames, does a motion vector improve prediction enough to pay for its two stored coordinates?

**Mechanism and test.** Stable or translated content can be predicted from the last frame. Transmitting motion vectors pays off only if the improvement over a plain previous-frame residual exceeds the vector cost. A lossless video codec provides a separate deployment comparison.

The header supplies width, height and frame count. A frame can use literal pixels, spatial differences, the previous frame, or an integral motion vector per 32×32 tile. Coarse-to-fine search picks the vector using subsampled absolute differences. The joint profile can apply a left or median-edge predictor to temporal errors before ZigZag and Zstandard coding. The previous frame, vector field and residual determine the next frame exactly.

</details>

## The formula

$$e_{t}(p) = x_t(p) - x_{t-1}(p + v_B),\qquad L = \sum_B L(v_B) + L(e)$$

## Worked example

If a block moved 3 pixels right, predicting from 3 pixels left in the previous frame makes the residual near zero, for the cost of one vector.

## Results on 20 MiB inputs

Every archive below decoded byte-exact. *Our archive* is this project's own format. *Same standard tool* compresses the raw bytes with gzip, zstd or xz, then this project's transform output (its archive without any compressor at its end) with the same tool and settings; shown is the smallest result where the transform helps (bold), or else the smallest result. *Best standard tool* is the smallest of gzip, bzip2, xz, Zstandard, Brotli and PPMd (plus domain codecs for images, page rasters and video) on the raw bytes. *Difference* compares it with our archive, or with the transform followed by a tool where that beats the same tool alone; negative = ours is smaller.

| Input | Kind | Raw bytes | Our archive | Same standard tool: raw → our transform first | Best standard tool | Difference |
|---|---|---:|---:|---:|---:|---:|
| Video clip 1 (grayscale frames) | real | 29,491,200 | 1,188,089 (`motion-joint`) | 990,504 → 921,956 (**6.9% smaller**; xz -6, `motion-joint`) | 803,426 (H.264 lossless) | +14.8% |
| Video clip 2 (grayscale frames) | real | 29,491,200 | 1,102,656 (`motion-joint`) | 1,548,043 → 683,267 (**55.9% smaller**; PPMd, `motion-joint`) | 535,126 (H.264 lossless) | +27.7% |
| Video clip 3 (grayscale frames) | real | 29,491,200 | 3,882,245 (`motion-joint`) | 4,521,809 → 3,015,915 (**33.3% smaller**; PPMd, `motion-joint`) | 2,666,233 (H.264 lossless) | +13.1% |

### Charts

*Left chart: every measured profile on every input, as a percentage of the raw size (lower is better; standard tools below the line). Other charts: entropy before and after the transform and the change in size with gzip, Zstandard and xz.*

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on luma-rei.](figures/paired-luma-rei.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on luma-jake.](figures/paired-luma-jake.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on luma-kath.](figures/paired-luma-kath.svg)

<details><summary>All profiles, timings and entropy tables</summary>

<!-- BEGIN generated project measurements -->

Each archive passed a byte-for-byte round trip. *Bytes saved* is raw size minus archive (and any reference the decoder needs). Timings are one run on a shared desktop.

These tables list every measured profile. The comparison with the best standard tool on each input (gzip, bzip2, xz, Zstandard, Brotli, PPMd and the domain codecs) is the Results table above.

### Archive comparison across inputs

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

Read down a column to compare methods on identical input. Lower is better. 100% is the raw file size. Where available, standard codecs appear below the dividing line. Near 100%, cells give the exact byte difference from raw (+ means larger). Below 0.1%, they give the exact delivered total. A dash means the combination was unmeasured.

The paired figures below measure preprocessing separately. H0 measures byte frequencies. H1 conditions on the previous byte. The tables give both in bits per byte of their own stream. The figures express model costs per original byte. H0 counts every byte. H1 counts each adjacent pair, omitting the first byte’s marginal cost. Positive compressor savings mean a smaller compressed file.

### luma-rei · 29,491,200 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on luma-rei.](figures/paired-luma-rei.svg)

Of 1 measured profiles on this input, 1 reduced gzip size, 1 reduced Zstandard size and 1 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `motion-joint` | 29,496,176 | 4.3989 → 1.2020 | 1.5528 → 0.8417 | 1.2022 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `motion-joint` | 7,150,702 → 3,730,931 (+47.82%) | 5,307,282 → 3,856,858 (+27.33%) | 3,597,496 → 3,151,808 (+12.39%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) | Peak KiB (encode / decode) |
|---|---:|---:|---:|---:|---:|
| `motion-direct` | 7,416,559 | +22,074,641 | 1.640 | 2.128 | 36,400 / 35,876 |
| `motion-joint` | 3,882,245 | +25,608,955 | 4.980 | 0.733 | 38,932 / 36,724 |
| `motion-motion` | 3,889,130 | +25,602,070 | 2.288 | 0.844 | 38,240 / 36,892 |
| `motion-spatial` | 6,297,844 | +23,193,356 | 2.692 | 2.234 | 38,096 / 36,780 |
| `motion-time` | 3,890,440 | +25,600,760 | 2.633 | 1.563 | 38,120 / 36,748 |

Same-input baseline archives (bytes) · FFV1 4,208,993 · Lossless H.264 2,666,233 · XZ 9 extreme 3,550,008 · Zstandard 19 4,432,349 · Zstandard 3 5,307,286

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#luma-rei)

### luma-jake · 29,491,200 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on luma-jake.](figures/paired-luma-jake.svg)

Of 1 measured profiles on this input, 1 reduced gzip size, 1 reduced Zstandard size and 1 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `motion-joint` | 29,500,016 | 6.0905 → 0.3956 | 2.2173 → 0.2329 | 0.3957 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `motion-joint` | 8,869,318 → 1,121,922 (+87.35%) | 1,716,540 → 1,204,708 (+29.82%) | 990,504 → 921,956 (+6.92%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) | Peak KiB (encode / decode) |
|---|---:|---:|---:|---:|---:|
| `motion-direct` | 9,488,913 | +20,002,287 | 2.092 | 1.059 | 36,568 / 35,612 |
| `motion-joint` | 1,188,089 | +28,303,111 | 6.109 | 1.453 | 36,804 / 36,852 |
| `motion-motion` | 1,201,281 | +28,289,919 | 2.471 | 1.459 | 38,284 / 36,664 |
| `motion-spatial` | 7,865,422 | +21,625,778 | 4.687 | 1.899 | 38,300 / 36,892 |
| `motion-time` | 1,201,348 | +28,289,852 | 2.054 | 1.263 | 36,092 / 36,384 |

Same-input baseline archives (bytes) · FFV1 4,229,103 · Lossless H.264 803,426 · XZ 9 extreme 956,552 · Zstandard 19 1,238,496 · Zstandard 3 1,716,544

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#luma-jake)

### luma-kath · 29,491,200 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on luma-kath.](figures/paired-luma-kath.svg)

Of 1 measured profiles on this input, 1 reduced gzip size, 1 reduced Zstandard size and 0 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `motion-joint` | 29,497,136 | 6.2613 → 0.4187 | 2.1793 → 0.2270 | 0.4188 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `motion-joint` | 8,966,123 → 1,061,294 (+88.16%) | 1,077,168 → 990,734 (+8.02%) | 577,596 → 740,708 (-28.24%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) | Peak KiB (encode / decode) |
|---|---:|---:|---:|---:|---:|
| `motion-direct` | 9,451,851 | +20,039,349 | 2.115 | 1.103 | 36,272 / 35,820 |
| `motion-joint` | 1,102,656 | +28,388,544 | 5.827 | 0.879 | 38,448 / 36,912 |
| `motion-motion` | 1,168,013 | +28,323,187 | 3.297 | 0.982 | 38,224 / 36,996 |
| `motion-spatial` | 6,898,428 | +22,592,772 | 3.978 | 2.190 | 38,268 / 36,716 |
| `motion-time` | 1,170,541 | +28,320,659 | 2.427 | 1.636 | 37,940 / 36,528 |

Same-input baseline archives (bytes) · FFV1 3,538,225 · Lossless H.264 535,126 · XZ 9 extreme 553,924 · Zstandard 19 732,848 · Zstandard 3 1,077,172

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#luma-kath)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-motion-residuals --project motion-residuals --all-profiles
```

[Dataset preparation](../large-scale/README.md#inputs) · [Archive hashes and settings](../large-scale/results/archives.jsonl)

A separate paired run also records entropy, stream hashes and the three backend sizes.

```sh
mkdir -p runs/paired
python3 research/large-scale/entropy_bench.py motion-joint runs/large/raw/luma-rei runs/paired/motion-residuals.json
```

[All paired stream hashes and compressor versions](../large-scale/results/preprocessing.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

Real structure, but H.264 uses sub-pixel motion, more modes and stronger entropy coding.

## Small-scale results

Each source supplies its first 128 frames, scaled once to 640×360 unsigned 8-bit luma. The raw streams are 29,491,200 bytes each. FFV1 and lossless H.264 are compared by decoding back to identical luma bytes. The experiment measures compression of these canonical frames.

On Jake, spatial-only used 7,865,422 bytes, previous-frame prediction 1,201,348, and the combined codec 1,188,089. Lossless H.264 was smaller at 803,426. On Rei the combined archive gave 3,882,245, again above lossless H.264 (2,666,233). The time axis explained much more than the extra motion search on these clips. [Full archive sizes, times and hashes](../large-scale/results/by-dataset.md)

## Run it

Run these commands from the repository root. The [large-suite instructions](../large-scale/README.md) give input preparation, dependencies and the complete benchmark command.

```sh
mkdir -p runs
python3 research/motion-residuals/codec.py encode runs/large/raw/luma-jake runs/movie.mvr --width 640 --height 360 --profile joint
python3 research/motion-residuals/codec.py decode runs/movie.mvr runs/movie.restored
cmp runs/large/raw/luma-jake runs/movie.restored
```
