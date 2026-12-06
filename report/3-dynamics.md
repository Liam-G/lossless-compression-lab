# 3 · Do reversible automata and matrix factors expose hidden structure?

| | |
|---|---|
| **Target** | Silesia numerical data and source code, video frames, rendered pages, the Neif archive; planted fields. |
| **Hypothesis** | Data are a simple state evolved by a reversible cellular automaton and/or a low-rank matrix; reversing the automaton and factoring ($M = U V \oplus E$ over GF(2)) exposes it. |
| **Prediction from theory** | An automaton is a bijection: it cannot lower $K(x)$, and as many states evolve *into* simple ones as out of them. Only data generated this way can benefit. |
| **Result** | Confirmed. Planted fields: up to 15× smaller than the best standard tool, though not every plant is won. Every real input: our archives are 24% to 65× *larger*. The only near miss hands the unchanged layout to a standard tool (samba, +0.6%). |

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/dynamics-dark.svg"><img alt="Diverging bar chart. On planted inputs the automaton methods are 61% to 93% smaller than the best standard tool. On real inputs (Silesia numerical and samba, video clips, rendered manuals) the same methods are 24% to 65 times larger." src="figures/dynamics-light.svg"></picture>

*Each bar compares our complete archive with the best standard tool on the same bytes (xz, zstd, bzip2, Brotli,
PPMd, or the domain codec: H.264 lossless for video, DjVu for rendered pages). Blue = smaller, red = larger. All archives
decoded byte-exact; re-verified November 2026.*

## The method in one picture

```mermaid
flowchart LR
    F["file"] --> M["cut into small<br/>bit or byte matrices"]
    M --> B["run a reversible automaton<br/>backwards k steps"]
    B --> L["look for low rank:<br/>matrix ≈ U × V"]
    L --> E["error matrix E = matrix XOR U×V"]
    B --> K["step count k"]
    L --> A["archive = k + U + V + E"]
    E --> A
    K --> A
```

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/how-factors-dark.svg"><img alt="A bit grid built from two small factors is rebuilt with no errors; the bits of 32 bytes of Wikipedia leave 47 errors, which take 172 of the 236 bits." src="figures/how-factors-light.svg"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/how-automaton-dark.svg"><img alt="A grid with 4 ones spreads into a random-looking grid in 9 steps and is found again by running backwards. The same search on 8 bytes of Wikipedia only goes from 30 to 22 ones." src="figures/how-automaton-light.svg"></picture>

To decode: multiply U × V, XOR with E, run the automaton forwards k steps. Every part must be paid for.

<!-- BEGIN EX:gf2 -->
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
<!-- END EX:gf2 -->

## What was tried

| Project | What it adds | Planted result | Real result |
|---|---|---|---|
| [Reversible automata, step counts](../experiments/06-reversible-automata/README.md) (exp. 06) | checkerboard and Margolus rules, fixed or searched step | finds the step on planted orbits | — |
| [Recursive GF(2) factorization](../research/hierarchical-gf2/README.md) (exp. 07) | automaton before or after a recursive bit-matrix factorization | 8,205 → 4,492 B on 256 evolved rank-4 matrices | rendered manual: 16× larger than DjVu |
| [Equivalent factor bases](../experiments/08-equivalent-factors/README.md) (exp. 08) | change basis so U and V cost fewer bits | small gains on plants | Silesia numerical: 2.1× xz |
| [Walsh–Hadamard bit planes](../experiments/09-walsh-bitplanes/README.md) (exp. 09) | spectral prediction of each bit plane | — | rendered manual: 65× DjVu |
| [3-D automata + matrix panels](../research/tensor-orbits/README.md) | volumes instead of planes | 25.2 → 9.6 MB | numerical +25.8% vs PPMd (transform then gzip), samba +83%, nci 3.2× |
| [4-D automata + factors](../research/four-dimensional-factors/README.md) | noisy space-time, equivalent bases | 25.2 → 9.4 MB | numerical +37%, samba +56% |
| [Byte orbits + Kronecker factors](../research/modular-kronecker/README.md) | full byte cells, arithmetic mod 256 | 25.2 → 4.5 MB | numerical +28% |
| [Learned cellular rules](../research/learned-cellular-rules/README.md) | learn the rule and the residual basis together | 29.5 → 11.1 MB (sequential fitting: 25.1 MB) | video: +34% (transform then xz) to 2.5× (own coder) H.264 lossless |
| [Shared automaton clock](../research/checkerboard-orbits/README.md) | one step count per page instead of per matrix | 13.6 → 12.4 MB | numerical +38% vs PPMd |
| Checkerboard automaton on the Neif archive (carried over) | 11.2 million 8-byte matrices, best of 128–256 steps each | — | bit entropy 0.989 → 0.894 per cell, yet the archive **grew** from 89.3 MB to 93.2 MB because each step index costs ~8 bits |

Planted inputs are rebuilt from fixed seeds by each project's `control.py`. Exact sizes for every profile:
[results by experiment](../research/large-scale/results/by-experiment.md).

<!-- BEGIN EX:06 -->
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
<!-- END EX:06 -->

## Controls that make the result trustworthy

- **The factor stage only fires when there is something to factor.** On the planted 4-D field the encoder chose
  matrix factors for 384 of 384 blocks; on numerical, samba and uniform data it chose them for **0** blocks,
  so adding factors saved exactly 0 bytes there.
- **The rule must be the right one.** On automaton-evolved stamps, the matching inverse rule gives 622,700 bytes
  and the rotated rule 5,366,106; swap the generator and the order swaps. The detector is specific.
- **Joint learning matters only when the rule is hidden.** Learning the cellular rule together with the
  residual basis cut the planted field from 25,054,265 to 11,051,733 bytes; a second random seed reproduced
  it; shifting the error planes independently removed the gain (one byte); on the three real clips joint and
  sequential fitting tied.

## Why it fails on real data (interpretation)

Real files are not evolved from simple states. Images and video are smooth, so a *predictor* (the pixel to
the left, the same pixel in the previous frame) explains them far better than any automaton, which is what
PNG, JPEG XL and H.264 use. Binary and numerical files are made of records and fields, which a context
model or a column transform captures ([chapter 4](4-preprocessing.md)). An automaton step mixes neighbouring
bits in a fixed way that does not match how any of these files were made, so the backward search mostly
finds noise and then pays to describe it.

The idea is sound as a **detector**: if some data really were produced by a known reversible rule, these
codecs would find it and compress it by large factors, as the planted rows show.

[← 2 · Formulas](2-formulas.md) · [Contents](README.md) · [4 · Preprocessing →](4-preprocessing.md)
