# Experiment 06 · Reversible automata and step counts

> **Verdict: planted data only.** Planted control: Matrices 1,000 automaton steps from simple, +15.0% vs PPMd.
>
> Part of [chapter 3](../../report/3-dynamics.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

A reversible cellular automaton can be run backwards. If a grid looks like the result of many automaton steps, is it cheaper to store the earlier, simpler grid plus the number of steps?

## How it works

```mermaid
flowchart LR
    I["Binary tile"] --> T["Walk backwards and rank sparse seeds"]
    T --> W["Store seed plus forward step information"]
```

For each small bit grid the encoder runs checkerboard or Margolus rules backwards, keeps the state that is cheapest to code, and stores it with the step count (fixed, limited or searched).

<details><summary>Technical details</summary>

Can a simpler predecessor grid repay the cost of telling the decoder how many automaton steps to run?

The original 8×8 experiment reduced a 20,000-byte evolved-grid control from 17,050 to 12,189 bytes. Its executable test selected step zero on all 17 selected grids.

**Mechanism and test.** Many zero cells make a seed cheap to enumerate. The step count can spend that gain, particularly when every tile needs a different index. Zero-step coding isolates the benefit of the orbit search.

Read each eight bytes as a 64-cell torus. Checkerboard uses the original alternating parity update. Margolus alternates two partitions with an explicit reversible four-cell substitution. Search backwards 3 or 15 steps, retaining the earliest minimum-minority state. Encode the seed by weight and combinadic rank. A fixed index uses the full step range. Restricted indices derive legal bounds by walking the orbit from the seed. Step bits are packed across blocks. Literal tags, seed widths, step padding and the verbatim tail are charged. The zero profile only considers the input state.

The [codec](codec.py) defines the profiles in wire order. Pass a profile name with `encode --profile NAME`. The [benchmark protocol](../../PROTOCOL.md) specifies the common archive header, byte accounting and decoder delivery convention.

</details>

## The formula

$$x = F^{\,t}(s),\qquad L = L(s) + L(t),\quad \text{worth it only if } L(s)+L(t) < L(x)$$

## Worked example

An 8×8 bit grid with 32 ones costs about log₂C(64,32) ≈ 61 bits. If running the reversible rule backwards 5 steps gives a seed with 4 ones (log₂C(64,4) ≈ 19 bits), the archive is 19 bits + 3 bits for t = 5. On random grids the backward search finds no sparser seed.

## Example with real data

**Real data: one 8×8 block of Wikipedia bits through the reversible checkerboard automaton c ← c ⊕ ((L∧R) ⊕ (U∨D)).** The search keeps the sparsest state within 255 steps back; the block needs its 8 bytes of state *plus* one byte for t.

```text
8 bytes of text    sparsest state,      t steps forward
"'''Anarc"         t = 12 steps back    (decoder)      
··■··■■■           ·····■··             ··■··■■■       
··■··■■■           ■·■■···■             ··■··■■■       
··■··■■■           ··■■····             ··■··■■■       
·■·····■           ■··■■···             ·■·····■       
·■■·■■■·           ··■·■·■·             ·■■·■■■·       
·■■····■           ·······■             ·■■····■       
·■■■··■·           ··■·■■·■             ·■■■··■·       
·■■···■■           ■■····■■             ·■■···■■       
30 ones            22 ones              identical: True
```

**Planted control: a sparse seed evolved 9 steps is recovered exactly.**

```text
planted seed    after 9 steps    found by the 
(4 ones)        forward          search: t = 9
·····■··        ■·■■···■         ·····■··     
···■···■        ····■■■·         ···■···■     
········        ····■■■·         ········     
········        ·■·■·■·■         ········     
········        ····■·■·         ········     
········        ········         ········     
·■······        ■·■·■■■·         ·■······     
········        ■·■■···■         ········     
```

## Results on 20 MiB inputs

Every archive below decoded byte-exact. *Our archive* is this project's own format. *Same standard tool* compresses the raw bytes with gzip, zstd or xz, then this project's transform output (its archive without any compressor at its end) with the same tool and settings; shown is the smallest result where the transform helps (bold), or else the smallest result. *Best standard tool* is the smallest of gzip, bzip2, xz, Zstandard, Brotli and PPMd (plus domain codecs for images, page rasters and video) on the raw bytes. *Difference* compares it with our archive, or with the transform followed by a tool where that beats the same tool alone; negative = ours is smaller.

| Input | Kind | Raw bytes | Our archive | Same standard tool: raw → our transform first | Best standard tool | Difference |
|---|---|---:|---:|---:|---:|---:|
| Matrices 1,000 automaton steps from simple | planted | 25,165,824 | 22,274,238 (`pilot06-checker-3-fixed`) | 22,067,549 → 21,470,554 (**2.7% smaller**; gzip -6, `pilot06-checker-3-fixed`) | 18,676,609 (PPMd) | +15.0% |

### Charts

*Left chart: every measured profile on every input, as a percentage of the raw size (lower is better; standard tools below the line). Other charts: entropy before and after the transform and the change in size with gzip, Zstandard and xz.*

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on shared-orbit-1000.](figures/paired-shared-orbit-1000.svg)

<details><summary>All profiles, timings and entropy tables</summary>

<!-- BEGIN generated project measurements -->

Each archive passed a byte-for-byte round trip. *Bytes saved* is raw size minus archive (and any reference the decoder needs). Timings are one run on a shared desktop.

These tables list every measured profile. The comparison with the best standard tool on each input (gzip, bzip2, xz, Zstandard, Brotli, PPMd and the domain codecs) is the Results table above.

### Archive comparison across inputs

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

Read down a column to compare methods on identical input. Lower is better. 100% is the raw file size. Where available, standard codecs appear below the dividing line. Near 100%, cells give the exact byte difference from raw (+ means larger). Below 0.1%, they give the exact delivered total. A dash means the combination was unmeasured.

The paired figures below measure preprocessing separately. H0 measures byte frequencies. H1 conditions on the previous byte. The tables give both in bits per byte of their own stream. The figures express model costs per original byte. H0 counts every byte. H1 counts each adjacent pair, omitting the first byte’s marginal cost. Positive compressor savings mean a smaller compressed file.

### shared-orbit-1000 · 25,165,824 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on shared-orbit-1000.](figures/paired-shared-orbit-1000.svg)

Of 1 measured profiles on this input, 1 reduced gzip size, 1 reduced Zstandard size and 0 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `pilot06-checker-3-fixed` | 22,274,238 | 6.9648 → 7.7281 | 6.3175 → 7.4767 | 6.8401 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `pilot06-checker-3-fixed` | 22,067,549 → 21,470,554 (+2.71%) | 21,987,747 → 21,474,587 (+2.33%) | 20,184,408 → 20,716,428 (-2.64%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) | Peak KiB (encode / decode) |
|---|---:|---:|---:|---:|---:|
| `pilot06-checker-3-fixed` | 22,274,238 | +2,891,586 | 131.233 | 214.897 | 24,616 / 23,604 |
| `pilot06-zero` | 25,076,546 | +89,278 | 58.622 | 115.018 | 24,836 / 23,588 |

[Input hash and all measured codecs](../../research/large-scale/results/by-dataset.md#shared-orbit-1000)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-06-reversible-automata --project 06-reversible-automata --all-profiles
```

[Dataset preparation](../../research/large-scale/README.md#inputs) · [Archive hashes and settings](../../research/large-scale/results/archives.jsonl)

A separate paired run also records entropy, stream hashes and the three backend sizes.

```sh
mkdir -p runs/paired
python3 research/large-scale/entropy_bench.py pilot06-checker-3-fixed runs/large/raw/shared-orbit-1000 runs/paired/06-reversible-automata.json
```

[All paired stream hashes and compressor versions](../../research/large-scale/results/preprocessing.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

F is a bijection, so as many grids reach a sparse seed as start from one. Only data actually evolved by F has sparse predecessors.

## Small-scale results

Three-particle seeds evolve under each of the two rules. The suite also tests fax bitmap and medical-image samples. Each trial reports seed bytes (including literal full grids), step bits and padded step bytes.

The restricted index uses a fixed bit width within the legal interval. The one-byte population or literal selector for each block is in the metadata stream.

The [benchmark driver](benchmark.py) freezes the corpus construction. The same seeded uniform control has the first planted input's length. Every profile runs once per file in a fresh worker. [Fixture provenance](../../fixtures/README.md).

On the Checkerboard control the zero-step profile needed 148 bytes. With a 15-step search, a fixed index used 97 and the restricted index used 95.

| Input | Raw bytes | Smallest profile (first on ties) | Archive bytes | Zstd bytes |
|---|---:|---|---:|---:|
| checker-sparse-orbits | 192 | checker-15-restricted | 95 | 167 |
| uniform | 192 | zero | 228 | 205 |
| margolus-sparse-orbits | 192 | margolus-15-fixed | 97 | 205 |
| fax.bin | 192 | zero | 37 | 22 |
| fax-mid.bin | 192 | zero | 71 | 61 |
| medical.bin | 192 | zero | 145 | 106 |

All 54 profile archives decoded byte for byte. The [trial measurements](results/reference/trials.csv) give timings, peak RSS, metadata, bundle bytes and method details. The [full comparison](results/reference/comparison.csv) includes every profile and both baselines. [Environment and source hashes](results/reference/environment.json).

## Run it

Run from this folder on Linux with Python 3.10 or newer and the Zstd CLI. The codec writes new output files. Choose a fresh directory for each benchmark run.

```sh
python3 ../../lab.py 06 test
python3 ../../lab.py 06 encode ../../fixtures/fax-mid.bin sample.lcx
python3 ../../lab.py 06 decode sample.lcx sample.restored
cmp ../../fixtures/fax-mid.bin sample.restored
python3 ../../lab.py 06 benchmark ../../runs/recheck-06
```
