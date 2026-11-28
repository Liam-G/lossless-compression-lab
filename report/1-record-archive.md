# 1 · The record archive: can an almost random file be re-encoded?

| | |
|---|---|
| **Target** | The Hutter-record archive of enwik9 (96,996,198 B, fx2-cmix-transformer) and a later entry's self-extracting archive (Neif, 89,346,392 B). |
| **Hypothesis** | Read as one number, the archive can be rewritten as a short chain of calculations, or as small matrices plus a cellular automaton, plus corrections, and that description compresses better than the archive. |
| **Prediction from theory** | No. A program $P$ with $\lvert P\rvert < \lvert A\rvert - c$ that prints the archive $A$ would compress enwik9 $c$ bytes better than the record, since $K(x) \le \lvert P\rvert + \lvert D\rvert + O(1)$. Only the parts the record compressor did not model (executable, weights, container) can shrink. |
| **Result** | Confirmed. Both pipelines end at the original size (±0.003%). The only saving, 73,220 B (0.075%), comes from rebuilding the executable and the model weights. |

## 1.1 How random is the archive?

<!-- BEGIN H-ARCHIVE -->
| Stream | Bytes | H₀ | H₁ | H₂ | adaptive order 2 | gzip -9 | bzip2 -9 | xz -9e | PPMd | CM3 (ours) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| record archive (archive9) | 96,994,188 | 8.000 | 8.000 | 7.871 | 8.221 | 97,005,786 | 97,428,340 | 96,995,364 | 99,601,426 | 97,056,747 |
| Q = archive9 ÷ 3,072 | 96,994,187 | 8.000 | 8.000 | 7.871 | 8.221 | 97,007,989 | 97,428,032 | 96,998,528 | 99,600,449 | 97,059,376 |
| Neif archive | 89,346,392 | 8.000 | 7.999 | 7.859 | 8.229 | 89,360,630 | 89,741,406 | 89,350,880 | 91,715,169 | 89,409,174 |

*Entropies in bits per original byte (plug-in H, and the adaptive order-2 code length a decoder that learns as it goes really pays); sizes in bytes, CM3 as an exact coding cost. Generated from [`entropy_ladder.py`](../research/large-scale/entropy_ladder.py) output. The only size below the input: zstd-19-long makes the record archive (archive9) 2,308 bytes smaller (0.0024%); see 1.5 for what in the archive is not compressed text.*
<!-- END H-ARCHIVE -->

**Position by position.** The whole Neif archive in 1 MiB windows: each window's entropy deficit $8 - H_0$ divided
by the deficit that 1 MiB of random bytes shows by chance, $255/(2N\ln 2)$. Random data gives $1 \pm 0.09$.

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/archive-profile-dark.svg"><img alt="Line chart over 86 one-MiB windows of the record archive: the deficit-to-chance ratio stays between 0.72 and 1.28, around 1, like random bytes." src="figures/archive-profile-light.svg"></picture>

No window stands out. The windows are a little more uneven than random (p = 0.007), but summed over the whole
archive that is worth 89 bytes, while describing one byte-frequency table costs about 320 bytes per window
([data portraits](../research/data-portraits/README.md)).

## 1.2 Pipeline A: number → chain of small divisions → encoding → compression

```mermaid
flowchart LR
    F["file"] --> N["integer N<br/>(big-endian)"]
    N --> S["step: pick δ ∈ [−10⁴, 10⁴]<br/>so that N+δ has many small factors;<br/>N ← (N+δ)/D"]
    S -->|"repeat until N < 2⁶⁴"| S
    S --> L["list of steps<br/>x = D·x − δ"]
    L --> E["encoding<br/>(text, binary, columns)"]
    E --> C["gzip / bzip2 / xz /<br/>zstd / PPMd"]
```

**Method.** One step and its inverse:

$$
n_{i+1} = \frac{n_i + \delta_i}{D_i},\qquad D_i = \prod_{p \le 251} p^{e_{i,p}},\qquad n_i = D_i\,n_{i+1} - \delta_i .
$$

<!-- BEGIN EX:pipeline-a -->
**Real data: 32 bytes of Wikipedia through the division chain (the project's own code).**

```text
input (32 bytes):  "'''Anarchism''' originated as a "
as one integer N = 17709379062402243716179307338370106920042747562282895486679740946935470645536
(254 bits)

step  δ        D (factorised)                          n after the step
   1   -1382   2·3^2·13·19·31·43·149·173               115923465194866451625838848585334101162214233875713000609953077239
   2   +7577   2^4·3·7·17^2·31·59·97·163               41282043803976372407279899240997768916028919421760891
   3   +5949   2^3·5·23·31·41·43·71·137                84407384076745914012558035493616178409967
   4   -9733   2·3·19·47·131·139·197·229               19177408853098226959550085419
   5   +3511   2·3·5·47·67·113·149·157                 76794770638830091

decoder: start from 76794770638830091, apply x = D·x − δ backwards -> "'''Anarchism''' originated as a "
identical: True

bits removed by the 5 divisions: 197; bits to store the δ alone: 71; exponents: extra.
```
<!-- END EX:pipeline-a -->

**Information per step.** A step removes $\log_2 D_i$ bits from the number. To undo it the decoder needs
$\delta_i$ (one of $2R+1 = 20{,}001$ values: 14.3 bits) and the exponents $e_{i,p}$. The chain is shorter than the
number only if

$$
\mathbb{E}\big[\log_2(2R+1) + L(e_i)\big] \;<\; \mathbb{E}\big[\log_2 D_i\big].
$$

**Result on the Neif archive (89,346,392 B, carried over).** 219,001,648 steps, 183,257,061 with a correction;
rebuilt byte-exact from the chain.

| Representation of the same chain | Bytes | vs original |
|---|---:|---:|
| Steps written out (3 bytes each) | 657,004,551 | 7.4× |
| … + Zstandard | 178,771,586 | 2.0× |
| … + bzip2 | 127,050,420 | 1.42× |
| Pair indices + Zstandard | 146,442,633 | 1.64× |
| Best encoding (groups as base-44,100 digits) | 89,346,499 | **+107 B** |
| Original archive | 89,346,392 | — |

Why the best encoding lands exactly on the original size: in the long middle part every group of steps divides by
the same product $44{,}100 = 2^2 3^2 5^2 7^2$, so a group is one **digit of N in base 44,100**. The 46,327,670 group
identifiers are uniformly distributed (15.4278 bits each against the maximum 15.4285). The chain is the number
rewritten in another base: same information, no gain.

**Result on 64 KiB samples (re-run for this report, [code](../research/division-chain/README.md)).**

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/pipeline-a-dark.svg"><img alt="Bar chart: division-chain output relative to the best standard tool on the original 64 KiB samples. Planted smooth number: 70 percent smaller. Random bytes, xz output and Q: about 28 to 30 percent larger. Wikipedia text: about 4 times larger." src="figures/pipeline-a-light.svg"></picture>

<!-- BEGIN PIPE1-TABLE -->
| 64 KiB sample | Steps | Bits removed / step | Bits needed / step | Best tool on the original | Best tool on the chain (encoding) | Chain vs original |
|---|---:|---:|---:|---:|---:|---:|
| Wikipedia text (enwik8) | 13,379 | 39.2 | 45.4 | 20,642 (PPMd) | 83,866 (PPMd, columns) | +306.3% |
| xz output of enwik8 (already compressed) | 13,382 | 39.2 | 45.4 | 65,550 (zstd -19) | 83,926 (PPMd, columns) | +28.0% |
| random bytes (seeded) | 13,385 | 39.2 | 45.4 | 65,550 (zstd -19) | 83,870 (PPMd, columns) | +27.9% |
| record archive Q | 13,387 | 39.2 | 45.4 | 64,740 (zstd -19) | 83,914 (PPMd, columns) | +29.6% |
| planted: number built from 4 recurring factors | 3,176 | 165.0 | 51.3 | 58,291 (zstd -19) | 17,251 (PPMd, columns) | **−70.4%** |

The number of steps depends only on the size of the number, not on what the bytes mean: every 64 KiB input needs about 13,380 steps, and each step costs about 6 bits more than it removes. Only the planted number, built from recurring factors, has steps that remove more than they cost.

*Every chain was decoded back to the sample and compared byte for byte. Bits needed per step = log₂ 20,001 for δ + the empirical entropy of each prime's exponent (an optimistic bound).*
<!-- END PIPE1-TABLE -->

## 1.3 Pipeline B: bits → matrices → cellular automaton → compression

```mermaid
flowchart LR
    F["file"] --> G["bit grid M<br/>(H × W)"]
    G --> X["GF(2) factors<br/>M = U·V ⊕ E"]
    X --> A["each 8×8 block:<br/>run the automaton backwards,<br/>keep the sparsest state + steps t"]
    A --> C["xz / zstd / PPMd"]
```

**Method.** Over GF(2) (bits, $1+1=0$): $M = U V \oplus E$ with $U \in \{0,1\}^{H\times k}$ and
$V \in \{0,1\}^{k\times W}$. Then each 8×8 block runs backwards through the reversible checkerboard rule
$c \leftarrow c \oplus \big((L \wedge R) \oplus (U \vee D)\big)$ (one parity class at a time); the sparsest state and its
step count are stored. Cost:

$$
L = kW + Hk + L(E'),\qquad L(E') \approx \log_2\binom{HW}{m} + 8B\qquad (m = \text{ones left},\; B = \text{number of blocks})
$$

<!-- BEGIN EX:pipeline-b-factors -->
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
<!-- END EX:pipeline-b-factors -->

**Result on the Neif archive (carried over).** Grid 26,734 × 26,736 bits.

| Stage | Measurement | Result |
|---|---|---|
| Rank over GF(2) | whole grid | 26,733 of 26,734: **full rank** |
| Rank-k factors, k = 1…8 | share of bits still to correct in E | 49.07–49.79% (random = 50%) |
| Best factor package | total bytes | 89,352,508 (**+6,116 B**) |
| Cellular automaton forward with corrections | bits to correct | 357,353,887 of 714,769,408 (50.0%) |
| Reverse automaton on U, V, E | bytes saved | **0** (ones in E: 357,282,380 → 357,248,108, about 4 bytes of entropy) |
| U, V, E encoded + Zstandard | total bytes | 89,348,949 (+2,557 B) |
| Planted controls: rule 30, rule 110, Game of Life | 1 MiB / 1 MiB / 16 KiB | 119 B, 352 B, 195 B: **found** |
| Random control | 64 KiB | 65,585 B: no gain |

<!-- BEGIN EX:pipeline-b -->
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
<!-- END EX:pipeline-b -->

**Result on 64 KiB samples (re-run for this report, [code](../research/matrix-cellular/README.md)).**

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/pipeline-b-dark.svg"><img alt="Bar chart: matrices plus automaton output relative to the best standard tool on the original 64 KiB samples. Planted rank-4 grid and planted automaton blocks: smaller. Real and compressed samples: larger." src="figures/pipeline-b-light.svg"></picture>

<!-- BEGIN PIPE2-TABLE -->
| 64 KiB sample | GF(2) rank (max 512) | Ones in E (best k) | Best tool on the original | Best tool on U, V, E | Block entropy before → after automaton | Best tool on blocks → on seeds + steps |
|---|---:|---:|---:|---:|---:|---:|
| Wikipedia text (enwik8) | 476 / 1024 | 29.2% (k = 1) | 20,642 (PPMd) | 34,050 (PPMd) | 0.987 → 0.907 | 41,032 → 68,812 (+67.7%) |
| xz output of enwik8 (already compressed) | 512 / 1024 | 47.8% (k = 1) | 65,550 (zstd -19) | 65,742 (zstd -19) | 0.989 → 0.908 | 65,550 → 68,982 (+5.2%) |
| random bytes (seeded) | 512 / 1024 | 47.8% (k = 1) | 65,550 (zstd -19) | 65,742 (zstd -19) | 0.989 → 0.908 | 65,550 → 68,946 (+5.2%) |
| record archive Q | 512 / 1024 | 47.0% (k = 1) | 64,740 (zstd -19) | 65,399 (zstd -19) | 0.986 → 0.908 | 65,142 → 68,877 (+5.7%) |
| planted: rank-4 bit grid, 0.5% noise | 511 / 1024 | 0.5% (k = 4) | 8,272 (xz -9e) | 4,553 (PPMd) | 0.982 → 0.905 | 58,419 → 68,744 (+17.7%) |
| planted: sparse blocks run forward by the automaton | 512 / 1024 | 22.4% (k = 1) | 49,588 (zstd -19) | 49,611 (zstd -19) | 0.730 → 0.336 | 46,608 → 32,399 (**−30.5%**) |

The automaton always lowers the bit entropy of the blocks (0.99 → 0.91 on every real input), yet the files grow: the step count costs a byte per block and the sparser states are no easier for xz, zstd or PPMd. Only the planted inputs, made by a low-rank product or by the automaton itself, shrink.

*Every factorisation and every automaton run was inverted and compared bit for bit. Block entropy = mean binary entropy of the 64 bits of each 8×8 block.*
<!-- END PIPE2-TABLE -->

## 1.4 Whole-number formulas and best blocks on Q

Q = archive9 ÷ 3,072 (exact), 96,994,187 B. All re-verified.

| Method | Bytes vs Q |
|---|---:|
| Decimal digits + Zstandard | +12,071,796 |
| Best of 256 number bases, then ZIP | +28,286 |
| Recursive fourth powers $\lfloor (a^4+d^4)/2^k \rfloor$ | ×2.6 |
| Prime-index trees | +11,100 |
| Factor trees (split, recurse) | +27 to +31 |
| Sum of three generators $g_1(s_1)+g_2(s_2)+g_3(s_3)$ + residual | +18 |
| Repdigit ratios $\frac{c_1(b_1^{r_1}-1)(b_2-1)}{c_2(b_2^{r_2}-1)(b_1-1)}$ at the best offsets | −86 |
| Sparse prefix + modular square $y^2 \bmod 2^b$ | −136 |
| Factor 12 + sparse arithmetic regions | −3,772 (0.004%) |

Best blocks found anywhere in the Neif archive by a catalogue of 18 byte-writing formula families: 18 intervals
covering 187 bytes (zero runs, copies, two constants in the executable header): −107 B, **+5,718 B** with its decoder.

## 1.5 What did shrink: the parts that are not compressed text

```mermaid
flowchart LR
    A["archive9"] --> Q["÷ 3,072 = Q"] --> X["× 12 restores the layout"]
    X --> E["executable (~160 kB)"]
    X --> W["model weights (~2.9 MB)"]
    X --> C["coded enwik9 (~94 MB)"]
```

| Package that rebuilds Q exactly, decoder included | Bytes | Saving |
|---|---:|---:|
| V8: executable tables and weights rebuilt inside 12Q | 96,930,189 | 63,998 |
| V10: + weight-tensor correlations, streaming division | 96,923,859 | 70,328 |
| V12: + grouped unwind records | 96,921,555 | 72,632 |
| V15: + compact weight directory | **96,920,967** | **73,220 (0.075%)** |

A new prize award needs at least 1% (about 1,004,000 B). Components of later entries' models were also improved one
at a time (link titles −111,826 B on a 2.47 MB stream, target trie −559 B, URL model −150 B): three to five orders of
magnitude below what a prize needs.

## Conclusion

- Both pipelines are exact (every reconstruction compared byte for byte), and both end at the size of the input:
  the information moves into the chain or into the correction matrix; it does not disappear.
- The planted controls show the methods work when the structure exists.
- The record archive has no structure of that kind left, as the theory requires. The savings that exist are tiny
  and come from the non-text parts.

Inputs: Q is the record's `archive9` divided by 3,072 (SHA-256 of Q
`5f7921346a0b045f6196be84b1c794344455a47eaf84bf9ef81b8707559ca547`); Neif is the cmix-neif 2.0 release file. Place both
in `runs/external/` ([input table](../research/large-scale/README.md#inputs)).

[← 0 · Mission and theory](0-mission-and-theory.md) · [Contents](README.md) · [2 · Formulas →](2-formulas.md)
