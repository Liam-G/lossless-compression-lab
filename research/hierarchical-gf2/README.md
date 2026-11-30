# Hierarchical GF(2) with checkerboard evolution

> **Verdict: loses on real data.** Best real input: Rendered manual: Graphviz guides, 16.2× larger vs DjVu.
>
> Part of [chapter 3](../../report/3-dynamics.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

Does running a cellular automaton backwards before factoring a bit matrix expose low rank that factoring alone misses?

## How it works

<picture><source media="(prefers-color-scheme: dark)" srcset="../../report/figures/how-factors-dark.svg"><img alt="A bit grid built from two small factors is rebuilt with no errors; the bits of 32 bytes of Wikipedia leave 47 errors, which take 172 of the 236 bits." src="../../report/figures/how-factors-light.svg"></picture>

Files are cut into 16×16 bit matrices; each matrix may be evolved backwards, then factored recursively as basis rows, coefficients and an error mask.

<details><summary>Technical details</summary>

Can backward cellular evolution recover the low rank of a matrix before recursive factorization? GFH1 divides a file into 16 × 16 binary matrices.py}`. The ten original inputs and ten corresponding full-profile archives are included as compatibility vectors.

**Mechanism and test.** A predecessor can turn dependent rows into a cheaper tree. Depth and beam limits constrain what is found. Only the measured large-file profile supports a file-scale claim here.

The six profiles measure direct coding, automaton alone, a single factorization, recursive factorization, automata at leaves, and the full ordering with predecessor search before factorization. A factor node transmits a rank, a subset of independent row positions and recursively coded factor data. A predecessor carries the forward step count needed for reconstruction. GFH1 can fall back to the original file plus its 13-byte header. The benchmark uses up to 100 steps, depth 3 and a beam of 2 candidates. The previously published pilot explores a smaller search.

</details>

## The formula

$$M_t = F^{\,t}(M_0),\qquad M_0 = U V \oplus E \text{ (recursively for } U, V)$$

## Worked example

A 16×16 matrix of rank 4 needs 128 bits as factors; evolved 2 steps by the automaton it looks full rank, and undoing the 2 steps (2 bits to say so) brings back rank 4.

## Example with real data

**Real data: 32 bytes of Wikipedia as a 16×16 bit matrix, factorised over GF(2) (1+1 = 0) as M = U·V ⊕ E with rank 2.** Rank of this M: 13 (full = 16). The fit is a local search: one start can get stuck, so the best of 32 random starts is shown.

```text
M (32 bytes of text,    U (16×2)    V (2×16)            E = M ⊕ U·V     
16×16 bits)                                             47 of 256 ones  
0010011100100111        11          0110000101100100    0010000000100010
0010011101000001        01          0110011001100001    0100000100100000
0110111001100001        01                              0000100000000000
0111001001100011        01                              0001010000000010
0110100001101001        01                              0000111000001000
0111001101101101        10                              0001001000001001
0010011100100111        11                              0010000000100010
0010011100100000        01                              0100000101000001
0110111101110010        01                              0000100100010011
0110100101100111        10                              0000100000000011
0110100101101110        10                              0000100000001010
0110000101110100        10                              0000000000010000
0110010101100100        10                              0000010000000000
0010000001100001        01                              0100011000000000
0111001100100000        10                              0001001001000100
0110000100100000        10                              0000000001000100
```

**Planted control: a true rank-2 matrix is rebuilt with E = 0.**

```text
planted M = U·V     U found    V found             E               
(rank 2, 8×16)                                     0 ones          
0011100011110011    11         0010111011100100    0000000000000000
0010111011100100    10         0001011000010111    0000000000000000
0010111011100100    10                             0000000000000000
0001011000010111    01                             0000000000000000
0001011000010111    01                             0000000000000000
0000000000000000    00                             0000000000000000
0001011000010111    01                             0000000000000000
0000000000000000    00                             0000000000000000
```

## Results on 20 MiB inputs

Every archive below decoded byte-exact. *Our archive* is this project's own format. *Our transform → standard tool* reshapes the bytes reversibly and hands the result to gzip, zstd or xz; it is listed only where it beats that same tool on the raw bytes. *Best standard tool* is the smallest of gzip, bzip2, xz, Zstandard, Brotli and PPMd (plus domain codecs for images, page rasters and video) on the raw bytes. *Difference* compares the better of our two columns with it; negative = ours is smaller.

| Input | Kind | Raw bytes | Our archive | Our transform → standard tool | Best standard tool | Difference |
|---|---|---:|---:|---:|---:|---:|
| Rendered manual: Graphviz guides | real | 24,642,792 | 3,098,408 (`gfh-3-1`) | — | 191,132 (DjVu) | 16.2× larger |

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

### manual-graphs · 24,642,792 raw bytes

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) | Peak KiB (encode / decode) |
|---|---:|---:|---:|---:|---:|
| `gfh-3-1` | 3,098,408 | +21,544,384 | 82.681 | 65.656 | 27,816 / 18,960 |

Same-input baseline archives (bytes) · DjVu 214,067 · DjVu (separated foreground) 213,732 · DjVu (wide strips) 191,132 · CCITT Group 4 1,270,850 · JBIG 707,797 · 1-bit PNG 1,418,635 · XZ 9 extreme 930,864 · Zstandard 19 1,034,431 · Zstandard 3 1,325,134

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#manual-graphs)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-hierarchical-gf2 --project hierarchical-gf2 --all-profiles
```

[Dataset preparation](../large-scale/README.md#inputs) · [Archive hashes and settings](../large-scale/results/archives.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

Works on matrices made this way (planted), not on page images or binaries, where neither low rank nor the automaton is present.

## Small-scale results

The primary trial measures `gfh-3-1` on the complete `manual-graphs` input (24,642,792 raw bytes). The runner invokes a separate decoder and compares the reconstructed file byte for byte. The earlier measurements below retain their original input sizes.

Each input is 8,192 bytes. On the evolved rank-four fixture, all restricted profiles gave 8,205 bytes. The full profile gave 4,492. On the hierarchical fixture, single-level factorization gave 6,471 and recursive factorization gave 5,514. Plain rank-four matrices already reached 4,267 bytes with one factorization. The uniform and Neif payload fixtures selected literal files. All 60 trials matched the original measured sizes, and all ten full-profile encodes reproduced the historical archive bytes exactly. [Replay with decoded node counts](results/replay/trials.csv)

## Run it

```sh
mkdir -p runs
python3 research/hierarchical-gf2/codec.py pack --profile full research/hierarchical-gf2/fixtures/rank-4-evolved.bin runs/matrix.gfh
python3 research/hierarchical-gf2/codec.py unpack runs/matrix.gfh runs/matrix.bin
cmp research/hierarchical-gf2/fixtures/rank-4-evolved.bin runs/matrix.bin
cmp research/hierarchical-gf2/fixtures/rank-4-evolved.gfh runs/matrix.gfh
python3 research/hierarchical-gf2/benchmark.py runs/gf2-replay
```
