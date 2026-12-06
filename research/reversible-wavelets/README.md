# Integer lifting and color differences

> **Verdict: loses on real data.** Best real input: Photo 1 (RGB), +2.3% vs PPMd.
>
> Part of [chapter 5](../../report/5-specialised.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

Does a reversible colour transform followed by an integer wavelet compress photos better than PNG, WebP or JPEG XL?

## How it works

```mermaid
flowchart LR
    I["Image samples in a tile"] --> T["Decorrelate color and apply reversible lifting"]
    T --> W["Store signed subbands and layout"]
```

RGB is converted to reversible colour-difference planes, each plane goes through a multi-level integer wavelet, and coefficients are context-coded.

<details><summary>Technical details</summary>

Does a reversible 2D wavelet become more useful when it sees color-difference planes instead of red, green and blue?

**Mechanism and test.** Neighboring pixels can yield small high-frequency coefficients. Color-only and lifting-only profiles isolate their contributions. One image selects identical outputs for every profile, so image structure matters even within the same corpus.

Each tile can use direct, color-only, lifting-only or combined coding. The encoder tries one, two or three pyramid levels. Each subband retains signed coefficients using ZigZag mapping and low/high byte planes. Odd row and column counts reuse the nearest endpoint; the inverse reverses the predict/update steps. All variants use the same Zstandard backend.

</details>

## The formula

$$Y = \lfloor (R+2G+B)/4 \rfloor,\;C_b = B-G,\;C_r = R-G;\quad s = \lfloor (a+b)/2 \rfloor,\; d = a-b$$

## Worked example

Two neighbouring pixels 200 and 202 become average 201 and difference 2: smooth images turn into many small differences.

## Example with real data

**Real data: a 4×4 patch of green values from a photo and one level of the integer Haar step (average, difference).**

```text
pixels             averages    differences
 19  19  19  19     19  19       0   0    
 19  19  19  19     19  19       0   0    
 19  19  19  19     19  19       0   0    
 19  19  19  19     19  19       0   0    
```

## Results on 20 MiB inputs

Every archive below decoded byte-exact. *Our archive* is this project's own format. *Same standard tool* compresses the raw bytes with gzip, zstd or xz, then this project's transform output (its archive without any compressor at its end) with the same tool and settings; shown is the smallest result where the transform helps (bold), or else the smallest result. *Best standard tool* is the smallest of gzip, bzip2, xz, Zstandard, Brotli and PPMd (plus domain codecs for images, page rasters and video) on the raw bytes. *Difference* compares it with our archive, or with the transform followed by a tool where that beats the same tool alone; negative = ours is smaller.

| Input | Kind | Raw bytes | Our archive | Same standard tool: raw → our transform first | Best standard tool | Difference |
|---|---|---:|---:|---:|---:|---:|
| Photo 1 (RGB) | real | 99,532,817 | 19,619,307 (`wavelet-color`) | 11,545,660 → 10,745,868 (**6.9% smaller**; xz -9e, `wavelet-color`) | 10,502,827 (PPMd) | +2.3% |
| Photo 2 (RGB) | real | 99,532,817 | 644,213 (`wavelet-color`) | 493,756 → 403,656 (**18.2% smaller**; xz -9e, `wavelet-color`) | 383,782 (bzip2 -9) | +5.2% |
| Photo 3 (RGB) | real | 96,560,657 | 32,392,630 (`wavelet-joint`) | 31,106,120 → 25,196,227 (**19.0% smaller**; brotli -11, `wavelet-joint`) | 21,138,142 (JPEG XL) | +19.2% |

### Charts

*Left chart: every measured profile on every input, as a percentage of the raw size (lower is better; standard tools below the line). Other charts: entropy before and after the transform and the change in size with gzip, Zstandard and xz.*

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on wall2.ppm.](figures/paired-wall2.ppm.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on wall0.ppm.](figures/paired-wall0.ppm.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on wall1.ppm.](figures/paired-wall1.ppm.svg)

<details><summary>All profiles, timings and entropy tables</summary>

<!-- BEGIN generated project measurements -->

Each archive passed a byte-for-byte round trip. *Bytes saved* is raw size minus archive (and any reference the decoder needs). Timings are one run on a shared desktop.

These tables list every measured profile. The comparison with the best standard tool on each input (gzip, bzip2, xz, Zstandard, Brotli, PPMd and the domain codecs) is the Results table above.

### Archive comparison across inputs

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

Read down a column to compare methods on identical input. Lower is better. 100% is the raw file size. Where available, standard codecs appear below the dividing line. Near 100%, cells give the exact byte difference from raw (+ means larger). Below 0.1%, they give the exact delivered total. A dash means the combination was unmeasured.

The paired figures below measure preprocessing separately. H0 measures byte frequencies. H1 conditions on the previous byte. The tables give both in bits per byte of their own stream. The figures express model costs per original byte. H0 counts every byte. H1 counts each adjacent pair, omitting the first byte’s marginal cost. Positive compressor savings mean a smaller compressed file.

### wall2.ppm · 96,560,657 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on wall2.ppm.](figures/paired-wall2.ppm.svg)

Of 1 measured profiles on this input, 1 reduced gzip size, 1 reduced Zstandard size and 1 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `wavelet-joint` | 164,919,810 | 7.2072 → 2.9570 | 6.3045 → 2.1214 | 5.0503 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `wavelet-joint` | 45,204,322 → 31,507,760 (+30.30%) | 47,585,582 → 32,931,905 (+30.79%) | 29,963,668 → 26,291,356 (+12.26%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `wavelet-color` | 37,365,473 | +59,195,184 | 9.655 | 3.314 |
| `wavelet-direct` | 37,922,336 | +58,638,321 | 2.065 | 0.995 |
| `wavelet-joint` | 32,392,630 | +64,168,027 | 46.298 | 7.595 |
| `wavelet-lifting` | 32,521,660 | +64,038,997 | 27.505 | 9.034 |

Same-input baseline archives (bytes) · Lossless JPEG XL 21,138,142 · PNG 29,015,774 · Lossless WebP 23,532,898 · Zstandard 3 47,585,586

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#wall2ppm)

### wall0.ppm · 99,532,817 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on wall0.ppm.](figures/paired-wall0.ppm.svg)

Of 1 measured profiles on this input, 1 reduced gzip size, 1 reduced Zstandard size and 1 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `wavelet-color` | 101,452,290 | 4.8988 → 4.9691 | 2.9888 → 2.9928 | 5.0649 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `wavelet-color` | 17,556,438 → 16,566,126 (+5.64%) | 20,699,045 → 19,209,902 (+7.19%) | 11,820,640 → 10,940,472 (+7.45%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `wavelet-color` | 19,619,307 | +79,913,510 | 7.321 | 1.932 |
| `wavelet-direct` | 19,630,612 | +79,902,205 | 2.269 | 2.472 |
| `wavelet-joint` | 19,619,307 | +79,913,510 | 41.836 | 1.109 |
| `wavelet-lifting` | 19,630,612 | +79,902,205 | 20.136 | 1.259 |

Same-input baseline archives (bytes) · Lossless JPEG XL 12,086,473 · PNG 23,521,445 · Lossless WebP 12,158,784 · Zstandard 3 20,699,049

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#wall0ppm)

### wall1.ppm · 99,532,817 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on wall1.ppm.](figures/paired-wall1.ppm.svg)

Of 1 measured profiles on this input, 1 reduced gzip size, 1 reduced Zstandard size and 1 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `wavelet-color` | 99,535,362 | 1.0660 → 1.0663 | 0.3568 → 0.3589 | 1.0663 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `wavelet-color` | 878,244 → 704,885 (+19.74%) | 733,969 → 639,748 (+12.84%) | 549,576 → 440,976 (+19.76%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `wavelet-color` | 644,213 | +98,888,604 | 4.100 | 0.955 |
| `wavelet-direct` | 644,213 | +98,888,604 | 0.633 | 0.923 |
| `wavelet-joint` | 644,213 | +98,888,604 | 19.535 | 1.080 |
| `wavelet-lifting` | 644,213 | +98,888,604 | 13.506 | 1.244 |

Same-input baseline archives (bytes) · Lossless JPEG XL 407,227 · PNG 900,638 · Lossless WebP 436,166 · Zstandard 3 733,973

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#wall1ppm)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-reversible-wavelets --project reversible-wavelets --all-profiles
```

[Dataset preparation](../large-scale/README.md#inputs) · [Archive hashes and settings](../large-scale/results/archives.jsonl)

A separate paired run also records entropy, stream hashes and the three backend sizes.

```sh
mkdir -p runs/paired
python3 research/large-scale/entropy_bench.py wavelet-joint runs/large/raw/wall2.ppm runs/paired/reversible-wavelets.json
```

[All paired stream hashes and compressor versions](../large-scale/results/preprocessing.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

Real gain, but JPEG XL does the same with far better prediction and context modelling.

## Small-scale results

The three original wallpaper PNGs were decoded to canonical 8-bit P6 RGB before benchmarking. Every method restores that complete canonical byte stream, including its header. Timings and sizes cover encoding the raster, rather than reproducing the source PNG container. Dedicated baselines include PNG, lossless WebP and lossless JPEG XL.

On wall2, 96,560,657 raw bytes, direct coding gave 37,922,336, color 37,365,473, lifting 32,521,660 and their combination 32,392,630. Lossless JPEG XL gave 21,138,142. On wall1 every wavelet profile chose the same 644,213-byte result. [Full archive sizes, times and hashes](../large-scale/results/by-dataset.md)

## Run it

Run these commands from the repository root. The [large-suite instructions](../large-scale/README.md) give input preparation, dependencies and the complete benchmark command.

```sh
mkdir -p runs
python3 research/reversible-wavelets/codec.py encode runs/large/raw/wall2.ppm runs/image.rwl --profile joint
python3 research/reversible-wavelets/codec.py decode runs/image.rwl runs/image.restored.ppm
cmp runs/large/raw/wall2.ppm runs/image.restored.ppm
```
