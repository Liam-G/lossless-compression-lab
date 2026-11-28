# 1 · The record archive: can an almost random file be re-encoded?

| | |
|---|---|
| **Target** | The Hutter-record archive of enwik9 (96,996,198 B, fx2-cmix-transformer) and a later entry's self-extracting archive (Neif, 89,346,392 B). |
| **Hypothesis** | Read as one number, the archive can be rewritten as a short chain of calculations, or as small matrices plus a cellular automaton, plus corrections, and that description compresses better than the archive. |
| **Prediction from theory** | No. A program $P$ with $\lvert P\rvert < \lvert A\rvert - c$ that prints the archive $A$ would compress enwik9 $c$ bytes better than the record, since $K(x) \le \lvert P\rvert + \lvert D\rvert + O(1)$. Only the parts the record compressor did not model (executable, weights, container) can shrink. |
| **Result** | Confirmed. Both pipelines end at the original size (±0.003%). The only saving, 73,220 B (0.075%), comes from rebuilding the executable and the model weights. |

## 1.1 How random is the archive?

<!-- H-ARCHIVE -->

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

<!-- BEGIN PIPE1-TABLE -->
| 64 KiB sample | Steps | Bits removed / step | Bits needed / step | Best tool on the original | Best tool on the chain (encoding) | Chain vs original |
|---|---:|---:|---:|---:|---:|---:|
| random bytes (seeded) | 13,385 | 39.2 | 45.4 | 65,550 (zstd -19) | 83,870 (PPMd, columns) | +27.9% |
| planted: number built from 4 recurring factors | 3,176 | 165.0 | 51.3 | 58,291 (zstd -19) | 17,251 (PPMd, columns) | **−70.4%** |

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
L = kW + Hk + L(E'),\qquad L(E') \approx \log_2\binom{HW}{m} + 8\cdot\#\text{blocks}\qquad (m = \text{ones left}).
$$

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

**Result on 64 KiB samples (re-run for this report, [code](../research/matrix-cellular/README.md)).**

<!-- PIPE2-TABLE -->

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
