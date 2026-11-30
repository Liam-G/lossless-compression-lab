# Reversible 3D automata before GF(2) panel coding

> **Verdict: detector only.** Best real input: Silesia numerical files (mr + x-ray + sao), +31.4% vs PPMd. Planted control: 3-D field from a hidden automaton + low rank, −60.9% vs brotli -11.
>
> Part of [chapter 3](../../report/3-dynamics.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

In three dimensions, can stepping a volume backwards through an automaton make its planes low rank, and therefore cheap?

## How it works

```mermaid
flowchart LR
    I["Three-dimensional bit volume"] --> T["Reverse axis updates and test panel rank"]
    T --> W["Store predecessor choice, factors and remaining data"]
```

The encoder evolves a 3-D volume backwards, stores the earlier state as low-rank panels plus corrections, and the decoder steps it forward again.

<details><summary>Technical details</summary>

A 3D automaton can spread local low-rank structure across planes. Can a decoder recover the original volume cheaply if the encoder stores an earlier state?cpp`. Historically it was applied to U, V and an XOR correction E derived from a Neif archive. Here it is paired with an exact panel coder on ordinary file bytes.

**Mechanism and test.** Reverse evolution can restore low-rank planes when the source was mixed by the tested dynamics. Orbit-only and panel-only coding help distinguish simpler predecessor bytes from a genuine factorization gain.

Each full 8 KiB slab is a volume of 64 planes, each 16 rows by 64 bits. A step updates alternating parities along x, y and z in six half-steps with zero boundaries. A cell XORs either its preceding neighbor or the AND of its two neighbors along the axis. An individual half-step is its own inverse because its donors remain fixed. Applying the six half-steps in reverse order therefore gives a predecessor.

For each candidate state, the panel coder groups a plane into eight 16 × 8 binary matrices. Rank zero needs only a tag. Rank one or two carries basis rows and binary coordinates. Higher rank escapes to literal row bytes. Tags, bases, coordinates and literal panels form separate lanes. Direct, orbit-only, rank-only and combined profiles all use DEFLATE level 6 on the candidate payload. The four-byte slab record pays for method, rule, step and compressed length. All four share a 12-byte file header. A partial slab can enter the geometry search if it contains whole planes.

</details>

## The formula

$$V = F^{\,t}\Big(\sum_{r=1}^{R} a_r \otimes b_r \oplus E\Big)\quad\text{(3-D volume, low-rank panels)}$$

## Worked example

A 64×64×64 volume made of 2 rank-1 panels needs a few hundred bits instead of 262,144; after the automaton mixes it, only running it back exposes the panels again.

## Example with real data

**Real data: 32 bytes of Wikipedia as a 16×16 bit matrix, factorised over GF(2) (1+1 = 0) as M = U·V ⊕ E with rank 2.** Rank of this M: 13 (full = 16).

```text
M (32 bytes of text,    U (16×2)    V (2×16)            E = M ⊕ U·V     
16×16 bits)                                             51 of 256 ones  
0010011100100111        10          0110011101100000    0100000001000111
0010011101000001        10          0110100101101101    0100000000100001
0110111001100001        10                              0000100100000001
0111001001100011        10                              0001010100000011
0110100001101001        01                              0000000100000100
0111001101101101        01                              0001101000000000
0010011100100111        10                              0100000001000111
0010011100100000        10                              0100000001000000
0110111101110010        10                              0000100000010010
0110100101100111        01                              0000000000001010
0110100101101110        01                              0000000000000011
0110000101110100        10                              0000011000010100
0110010101100100        10                              0000001000000100
0010000001100001        00                              0010000001100001
0111001100100000        10                              0001010001000000
0110000100100000        10                              0000011001000000
```

**Planted control: a true rank-2 matrix is rebuilt with E = 0.**

```text
planted M = U·V     U found    V found             E               
(rank 2, 8×16)                                     46 ones         
0011100011110011    00         0000000000000000    0011100011110011
0010111011100100    00         0000000000000000    0010111011100100
0010111011100100    00                             0010111011100100
0001011000010111    00                             0001011000010111
0001011000010111    00                             0001011000010111
0000000000000000    00                             0000000000000000
0001011000010111    00                             0001011000010111
0000000000000000    00                             0000000000000000
```

## Entropy before and after

*Not applicable or not yet measured: this method writes its own archive rather than a reshaped stream for another compressor, or the entropy run has not reached it yet.*

## Results on 20 MiB inputs

Every archive below decoded byte-exact. *Our archive* is this project's own format. *Our transform → standard tool* reshapes the bytes reversibly and hands the result to gzip, zstd or xz; it is listed only where it beats that same tool on the raw bytes. *Best standard tool* is the smallest of gzip, bzip2, xz, Zstandard, Brotli and PPMd (plus domain codecs for images, page rasters and video) on the raw bytes. *Difference* compares the better of our two columns with it; negative = ours is smaller.

| Input | Kind | Raw bytes | Our archive | Our transform → standard tool | Best standard tool | Difference |
|---|---|---:|---:|---:|---:|---:|
| Silesia nci (chemical database) | real | 33,553,445 | 4,690,214 (`tensor-combined`) | — | 1,449,272 (xz -9e) | 3.2× larger |
| Silesia numerical files (mr + x-ray + sao) | real | 25,696,748 | 14,514,489 (`tensor-combined`) | — | 11,045,191 (PPMd) | +31.4% |
| Silesia samba (source tarball) | real | 21,606,400 | 6,853,237 (`tensor-combined`) | — | 3,739,524 (xz -9e) | +83.3% |
| Census tables printed by our enumerator | self-generated | 33,554,432 | 3,090,273 (`tensor-combined`) | — | 2,076,250 (PPMd) | +48.8% |
| 3-D field from a hidden automaton + low rank | planted | 25,165,824 | 9,632,435 (`tensor-combined`) | — | 24,648,803 (brotli -11) | **−60.9%** |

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

### evolved-volume · 25,165,824 raw bytes

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `tensor-combined` | 9,632,435 | +15,533,389 | 49.090 | 4.947 |
| `tensor-direct` | 24,838,928 | +326,896 | 5.322 | 2.043 |
| `tensor-orbit` | 20,763,341 | +4,402,483 | 22.099 | 4.008 |
| `tensor-rank` | 24,837,235 | +328,589 | 9.457 | 1.485 |

Same-input baseline archives (bytes) · XZ 9 extreme 24,885,056 · Zstandard 19 24,870,519 · Zstandard 3 25,166,414

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#evolved-volume)

### nci · 33,553,445 raw bytes

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `tensor-combined` | 4,690,214 | +28,863,231 | 24.318 | 0.402 |
| `tensor-direct` | 4,690,214 | +28,863,231 | 0.698 | 0.512 |
| `tensor-orbit` | 4,690,214 | +28,863,231 | 10.560 | 0.486 |
| `tensor-rank` | 4,690,214 | +28,863,231 | 2.219 | 0.493 |

Same-input baseline archives (bytes) · XZ 9 extreme 1,449,272 · Zstandard 19 1,664,988 · Zstandard 3 2,835,400

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#nci)

### numerical · 25,696,748 raw bytes

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `tensor-combined` | 14,514,489 | +11,182,259 | 17.698 | 0.821 |
| `tensor-direct` | 16,487,419 | +9,209,329 | 0.577 | 0.303 |
| `tensor-orbit` | 16,483,488 | +9,213,260 | 3.303 | 0.451 |
| `tensor-rank` | 14,514,642 | +11,182,106 | 1.429 | 0.517 |

Same-input baseline archives (bytes) · XZ 9 extreme 11,662,476 · Zstandard 19 13,213,336 · Zstandard 3 15,163,683

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#numerical)

### repdigit-costs · 33,554,432 raw bytes

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) | Peak KiB (encode / decode) |
|---|---:|---:|---:|---:|---:|
| `tensor-combined` | 3,090,273 | +30,464,159 | 80.379 | 1.449 | 74,000 / 103,500 |
| `tensor-direct` | 3,090,273 | +30,464,159 | 5.638 | 1.369 | 73,180 / 102,788 |
| `tensor-orbit` | 3,090,273 | +30,464,159 | 32.159 | 2.256 | 72,812 / 103,824 |
| `tensor-rank` | 3,090,273 | +30,464,159 | 10.319 | 0.757 | 73,968 / 103,500 |

Same-input baseline archives (bytes) · XZ 9 extreme 2,203,672 · Zstandard 19 2,286,184 · Zstandard 3 3,513,689

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#repdigit-costs)

### samba · 21,606,400 raw bytes

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `tensor-combined` | 6,853,237 | +14,753,163 | 13.090 | 0.369 |
| `tensor-direct` | 6,853,254 | +14,753,146 | 0.713 | 0.298 |
| `tensor-orbit` | 6,853,252 | +14,753,148 | 5.074 | 0.407 |
| `tensor-rank` | 6,853,239 | +14,753,161 | 1.624 | 0.394 |

Same-input baseline archives (bytes) · XZ 9 extreme 3,739,524 · Zstandard 19 3,894,675 · Zstandard 3 4,957,768

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#samba)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-tensor-orbits --project tensor-orbits --all-profiles
```

[Dataset preparation](../large-scale/README.md#inputs) · [Archive hashes and settings](../large-scale/results/archives.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

Detector for a very specific generator; real data was not generated this way.

## Small-scale results

The primary trial measures `tensor-combined` on the complete `evolved-volume` input (25,165,824 raw bytes). The runner invokes a separate decoder and compares the reconstructed file byte for byte. The earlier measurements below retain their original input sizes.

| Input | Direct | Orbit only | Rank only | Both | XZ extreme |
|---|---:|---:|---:|---:|---:|
| Evolved rank-two volume, 256 KiB | 259,175 | 216,650 | 259,157 | 100,339 | 258,752 |
| Full Canterbury fax | 56,191 | 56,186 | 56,032 | 56,027 | 39,860 |
| Silesia MR, first MiB | 377,578 | 377,578 | 299,013 | 298,966 | 264,592 |
| Silesia X-ray, first MiB | 788,099 | 787,711 | 627,116 | 627,116 | 536,956 |

The plant uses independent rank-two panel bases and then evolves each slab forward by a search-supported distance. The combined decoder recovers this construction. On MR almost all the gain came from the panel representation, with 47 additional bytes from the orbit search. The same extra step saved five bytes on the fax and zero on X-ray, uniform noise, the spreadsheet and the enwik8 prefix. [All comparisons](results/comparisons.csv) · [Rule and step selections](results/trials.csv)

## Run it

```sh
mkdir -p runs
python3 research/tensor-orbits/codec.py encode "$CORPUS/canterbury/ptt5" runs/fax.tgf --profile combined
python3 research/tensor-orbits/codec.py decode runs/fax.tgf runs/fax.bin
cmp "$CORPUS/canterbury/ptt5" runs/fax.bin
python3 research/tensor-orbits/benchmark.py "$CORPUS" runs/volumes
```
