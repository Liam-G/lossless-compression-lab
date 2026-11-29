# 0 · The mission, and the theory needed to judge it

## The mission

The [Hutter Prize](http://prize.hutter1.net/) pays for compressing **enwik9**, the first 10⁹ bytes of an English
Wikipedia dump. The score is the size of the archive **plus** the decompressor. When this project started the
record was **100,424,672 bytes** (fx2-cmix-transformer: a 96,996,198-byte archive and a 3,428,474-byte program).

The project's first idea was not to build a better text compressor. It was to take **the record archive itself**,
a binary file that is already almost random, and **re-encode it shorter**: read it as one huge number and find a
formula, a factorisation, an automaton or any other short program that regenerates it, either for the whole file
or for the best stretch of it. The starting point was this formula:

$$
G(b,c,r) \;=\; c\sum_{k=0}^{r-1} b^{k} \;=\; c\,\frac{b^{r}-1}{b-1}
\qquad\text{(the digit } c \text{ repeated } r \text{ times in base } b\text{)}
$$

$$
d \;=\; \frac{G(b_1,c_1,r_1)}{G(b_2,c_2,r_2)} \;=\; \frac{c_1}{c_2}\cdot\frac{b_1^{r_1}-1}{b_1-1}\cdot\frac{b_2-1}{b_2^{r_2}-1}
$$

Six small numbers $(b_1,c_1,r_1,b_2,c_2,r_2)$ would stand for a number $d$ of hundreds of bits.

This page explains the three ideas needed to judge that plan and everything that followed: **Shannon entropy**
(how many bits data needs *on average* under a model), **Kolmogorov complexity** (the length of the *shortest
program* for one particular file) and **minimum description length** (how to price a model together with what it
gets wrong). The last section explains the project's other recurring idea: **preprocessing**, not compressing
data directly but making it *more compressible* for a compressor that follows.

```mermaid
flowchart LR
    A["record archive<br/>≈ 8 bits/byte"] -->|"re-encode? (chapters 1–3)"| B["formulas, factors,<br/>automata, catalogues"]
    C["any file"] -->|"preprocess (chapter 4)"| D["reversible transform T"] --> E["ordinary compressor"]
    F["Wikipedia text"] -->|"model it (chapter 6)"| G["context mixing CM3"]
```

---

## 1. Shannon entropy: the average cost under a model

A source that emits symbol $x$ with probability $p(x)$ has **entropy**

$$
H(X) \;=\; -\sum_{x} p(x)\,\log_2 p(x) \quad\text{bits per symbol.}
$$

**Source coding theorem.** No lossless code can use fewer than $H(X)$ bits per symbol on average, and arithmetic
coding gets arbitrarily close: a symbol predicted with probability $p$ costs $-\log_2 p$ bits. So *a compressor is
a probability model followed by an arithmetic coder*, and two compressors differ only in their model.

**Worked example.** In `abracadabra` (11 characters) the letters occur 5, 2, 2, 1 and 1 times. With
$p(a)=5/11$, $p(b)=p(r)=2/11$, $p(c)=p(d)=1/11$:

$$
H_0 = -\tfrac{5}{11}\log_2\tfrac{5}{11} - 2\cdot\tfrac{2}{11}\log_2\tfrac{2}{11} - 2\cdot\tfrac{1}{11}\log_2\tfrac{1}{11} \approx 2.04 \text{ bits/char},
$$

so about 22.4 bits instead of 88 for plain 8-bit bytes (not counting the table of counts).

**Empirical entropy of order k.** For real files we estimate the entropy of the next byte given the previous $k$:

$$
H_k(x) \;=\; -\sum_{w,\,s} \frac{n(ws)}{n}\,\log_2 \frac{n(ws)}{n(w)}
\qquad (w = \text{the } k \text{ previous bytes},\ s = \text{next byte})
$$

On the first 10 MB of enwik8: <!-- BEGIN H-E10M -->
| Stream | H₀ | H₁ | H₂ | adaptive order 2 | gzip -9 | bzip2 -9 | xz -9e | PPMd | CM3 (ours) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| first 10 MB of enwik8 | 5.099 | 3.867 | 3.051 | 3.219 | 3,685,289 | 2,916,026 | 2,720,256 | 2,302,200 | 1,993,017 |
| after words | 3.905 | 2.892 | 2.252 | 2.529 | 3,308,872 (**−10.2%**) | 2,755,698 (**−5.5%**) | 2,639,496 (**−3.0%**) | 2,327,583 (+1.1%) | 2,056,061 (+3.2%) |
| after caps | 5.130 | 3.897 | 3.106 | 3.249 | 3,662,511 (**−0.6%**) | 2,914,017 (**−0.069%**) | 2,706,244 (**−0.5%**) | 2,294,839 (**−0.3%**) | 1,998,357 (+0.3%) |
| after words+bwt | 3.905 | 2.375 | 2.050 | 2.371 | 2,850,432 (**−22.7%**) | 2,913,909 (**−0.073%**) | 2,564,696 (**−5.7%**) | 2,701,553 (+17.3%) | 2,351,022 (+18.0%) |
| after bwt | 5.099 | 2.669 | 2.290 | 2.461 | 3,008,690 (**−18.4%**) | 3,090,296 (+6.0%) | 2,629,496 (**−3.3%**) | 2,802,227 (+21.7%) | 2,315,556 (+16.2%) |

*Entropies in bits per original byte (plug-in H, and the adaptive order-2 code length a decoder that learns as it goes really pays); sizes in bytes, CM3 as an exact coding cost. Generated from [`entropy_ladder.py`](../research/large-scale/entropy_ladder.py) output.*
<!-- END H-E10M -->

<!-- BEGIN EX:theory -->
**Real data: 4,096 bytes of the enwik8 'Anarchism' article, before and after xz.**

```text
text:  "'''Anarchism''' originated as a term of abuse first used against early ["
bytes: 27 27 27 41 6e 61 72 63 68 69 73 6d 27 27 27 20 6f 72 69 67 69 6e 61 74 …

most frequent bytes:
  ' '     425 times   p = 0.104   −log₂ p = 3.27 bits
  't'     292 times   p = 0.071   −log₂ p = 3.81 bits
  'e'     268 times   p = 0.065   −log₂ p = 3.93 bits
  'a'     259 times   p = 0.063   −log₂ p = 3.98 bits
  'i'     254 times   p = 0.062   −log₂ p = 4.01 bits
  'o'     251 times   p = 0.061   −log₂ p = 4.03 bits

H0 of the text      = 4.994 bits/byte  -> at best 2,557 bytes with an order-0 coder
xz output           = 2,064 bytes, its H0 = 7.903 bits/byte (close to 8: almost random)
xz output, bytes:     fb d4 2b 15 5e ff 51 c0 36 f1 7b 3f e0 4e 33 17 ba 64 ab a0 96 e9 d0 e0 …
```
<!-- END EX:theory -->

**Cross-entropy is what you pay.** A compressor with model $q$ spends $-\sum_i \log_2 q(x_i \mid x_{<i})$ bits on a
file. Better prediction means fewer bits; *compression is prediction*. That is why every record holder is a
prediction engine (PPM, context mixing, neural networks), and why our best result is one too ([chapter 6](6-text.md)).

**Estimates can lie: plug-in entropy ignores the model's own cost.** $H_k$ above assumes the decoder already knows
the counts $n(ws)$. With many contexts and few samples that is badly optimistic. On 1 MiB of random bytes the
plug-in $H_2$ is **3.98** bits/byte, which looks compressible, but an *adaptive* coder that must learn the counts as
it goes (Krichevsky–Trofimov estimator) pays **8.04** bits/byte. The adaptive cost has a closed form per context:

$$
L_{KT} = \sum_{w}\Big[\log_2\Gamma(N_w + 128) - \log_2\Gamma(128)\Big] - \sum_{w,s}\Big[\log_2\Gamma(n_{ws}+\tfrac12) - \log_2\Gamma(\tfrac12)\Big],
$$

with $N_w$ the number of bytes seen after context $w$. All entropy tables in this report give both numbers.

**What entropy looks like.** 64 KiB of eight files, each byte one pixel along a Hilbert curve (neighbouring bytes
stay neighbouring pixels). Files with structure show texture; the output of a good compressor, the record
archive and random bytes are the same static. Details and the whole-archive scan:
[data portraits](../research/data-portraits/README.md).

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/portrait-bytes-dark.svg"><img alt="Eight 256 by 256 pixel maps of 64 KiB each: Wikipedia text, a weather table, a forest table, a program archive and a photo show texture; xz output, the Neif Hutter-entry archive and random bytes look identical, like static." src="figures/portrait-bytes-light.svg"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/portrait-entropy-dark.svg"><img alt="The same eight samples coloured by the order-0 entropy of each 256-byte square: structured files are dark to mid-grey, the three high-entropy files are uniformly bright." src="figures/portrait-entropy-light.svg"></picture>

---

## 2. Kolmogorov complexity: the shortest program

The **Kolmogorov complexity** $K(x)$ of a file $x$ is the length of the shortest program that prints $x$ and stops.
It depends on the programming language only up to a constant (*invariance theorem*), and it cannot be computed,
only bounded from above. Every compressor $C$ gives a bound:

$$
K(x) \;\le\; |C(x)| + |\text{decompressor}| + O(1).
$$

The Hutter Prize score is exactly this right-hand side for $x$ = enwik9.

**Most data cannot be compressed (counting).** There are $2^n$ files of $n$ bits but only
$2^0 + 2^1 + \dots + 2^{n-c-1} < 2^{n-c}$ programs shorter than $n-c$ bits. So

$$
\Pr\big[K(x) < n - c\big] \;<\; 2^{-c}:
$$

at most one file in 256 can be shortened by 8 bits, one in 65,536 by 16 bits.

**Searching costs bits.** If an encoder tries $G$ candidate rules and keeps the best, the decoder must be told which
one: $\log_2 G$ bits. On data the rules did not generate, the best of $G$ random-looking candidates agrees with the
target on about $\log_2 G$ leading bits by pure luck. The two cancel. [Chapter 2](2-formulas.md) measures this on
ten billion candidates: every point lands on the line "bits found = bits needed to name".

<!-- BEGIN PRICE-OF-CHOICE -->
<picture><source media="(prefers-color-scheme: dark)" srcset="figures/price-of-choice-dark.svg"><img alt="Scatter plot, log scales: bits needed to name the choice against bits the best choice saves, for the division chain, the automaton rule tournament and the coincidence hunt. Planted inputs lie above the diagonal; every real input lies on or below it." src="figures/price-of-choice-light.svg"></picture>

| Search | Input | Bits to name the choice | Bits the best choice saves | Net per choice |
|---|---|---:|---:|---:|
| division chain, per step | planted | 17.2 | 104.2 | **+87.1** |
| division chain, per step | random | 36.1 | 29.4 | **-6.7** |
| division chain, per step | archive Q | 35.4 | 28.8 | **-6.7** |
| division chain, per step | text | 38.3 | 31.5 | **-6.8** |
| division chain, per step | xz output | 37.3 | 30.6 | **-6.7** |
| automaton rule tournament, per block | planted | 24.0 | 29.0 | **+5.0** |
| automaton rule tournament, per block | random | 24.0 | 16.5 | **-7.5** |
| automaton rule tournament, per block | archive Q | 24.0 | 16.9 | **-7.1** |
| automaton rule tournament, per block | text | 24.0 | 17.7 | **-6.3** |
| automaton rule tournament, per block | xz output | 24.0 | 17.1 | **-6.9** |
| coincidence hunt on 300 characters (one point per generator family) | digits+sequences | 34.9 | 33.0 | **-1.9** |
| coincidence hunt on 300 characters (one point per generator family) | roots+fractions | 29.3 | 24.0 | **-5.3** |
| coincidence hunt on 300 characters (one point per generator family) | random generators | 36.4 | 32.0 | **-4.4** |
| coincidence hunt on 300 characters (one point per generator family) | formulas | 27.1 | 25.0 | **-2.1** |
| coincidence hunt on 300 characters (one point per generator family) | recurrences | 29.3 | 25.0 | **-4.3** |
| coincidence hunt on 300 characters (one point per generator family) | integer sequences | 26.4 | 18.0 | **-8.4** |
| coincidence hunt on 300 characters (one point per generator family) | Fourier | 3.0 | 0.0 | **-3.0** |
| coincidence hunt on 300 characters (one point per generator family) | geometry | 32.2 | 23.0 | **-9.2** |

*Division chain: per step, radius 10,000, primes up to 251, cheapest step rule, honest adaptive code ([sweep](../research/division-chain/README.md#sweep)). Rule tournament: per 8×8 block, best of 65,536 rules × 128 steps; saving before naming the rule ([tournament](../research/matrix-cellular/README.md#all-65536-rules)). Coincidence hunt: bits reproduced exactly from the start of 300 characters of Wikipedia ([chapter 2](2-formulas.md)).*
<!-- END PRICE-OF-CHOICE -->

**Three searches, one law.** Measured on the same inputs, every real input (text, xz output, the archive's
number Q, random bytes) lands **2–9 bits below the diagonal** in every search: a division-chain step (radius
10,000, primes ≤ 251) saves about 30 bits and costs about 37; the best of 8.4 million automaton rules saves about 17 bits per block and costs 24;
the best of billions of generators matches 18–33 bits and costs 26–36. Only planted data, made by the very rule
being searched for, lands above.

**Reversible transforms do not change K by more than their own size.** For a computable bijection $T$:

$$
K(x) \;\le\; K\big(T(x)\big) + K(T^{-1}) + O(1)
\qquad\text{and}\qquad
K\big(T(x)\big) \;\le\; K(x) + K(T) + O(1).
$$

No reordering, change of base, transposition or automaton step can make data *intrinsically* simpler. It can only
make existing structure **visible to a particular compressor**, one with a short memory or a simple model.

**What this means for the mission.** The record archive is the output of one of the best text models ever built.
If a short program could regenerate it, that program plus the decompressor would be a shorter description of
enwik9, i.e. a better compressor of Wikipedia. So the archive can only be shortened where the record compressor
did *not* use its model: the executable, the stored network weights and the container. That is exactly where the
0.075% we found came from ([chapter 1](1-record-archive.md)).

---

## 3. Minimum description length: price the model with the data

The **two-part code** of MDL charges a model and the data given the model:

$$
L(x) \;=\; L(M) + L(x \mid M).
$$

The project's own form of it, used throughout: the file is rebuilt as $x = T^{-1}\big(G(\theta) \oplus R\big)$, a
generator $G$ with parameters $\theta$, a residual $R$ of corrections, and a reversible transform $T$, at a cost

$$
L(x) \;=\; L(T) + L(G) + L(\theta) + L(R).
$$

**Pricing corrections.** If the generator gets $m$ of $n$ bits wrong, the decoder needs $m$ and *which* bits:

$$
L(R) = \log_2(n+1) + \log_2\binom{n}{m} \;\approx\; n\,h\!\left(\tfrac{m}{n}\right),
\qquad h(p) = -p\log_2 p - (1-p)\log_2(1-p).
$$

Worked example from the coincidence hunt: the best formula found for 300 characters of Wikipedia
($n = 2400$ bits) gets $m = 709$ bits wrong. Naming it costs 27 bits plus 3 for its family; the corrections cost
$\log_2 2401 + \log_2\binom{2400}{709} \approx 2{,}107$ bits; the total is 2,134 bits, worse than gzip's 1,760.
A rule that is right 70% of the time is still a poor model when the corrections are this many.

---

## 4. Preprocessing: making data more compressible

This is the heart of the project: **temporarily make the data bigger, in a more structured form, so that a
compressor can make it smaller than before** (for example 100 bits → a reversible transformation → 150 more
structured bits → entropy coding → 80 bits; a hypothetical illustration). The project does not compress anything
directly. It applies a reversible transform $T$, maximising not the shortness but the *compressibility* of the
representation, and hands $T(x)$ to an ordinary compressor $C$. The transform wins when

$$
L(T) + |C(T(x))| \;<\; |C(x)|.
$$

Because of the inequality in section 2, this can only happen when $C$ is **missing** some structure that $T$ moves
within its reach:

| Transform | What it does | Why it can help a compressor |
|---|---|---|
| Delta / prediction | $y_i = x_i - \hat x_i$ | Smooth numbers become small residuals: lower $H_0$. |
| Field split / transpose | put each column of a table in its own stream | Repeats move close together, inside the compressor's window. |
| Scanline XOR | $y_{r} = x_{r} \oplus x_{r-1}$ (row above) | Most pixels equal the one above: long runs of 0. |
| BWT | sort rotations, keep the last column | Bytes with the same following context become neighbours; an order-0 coder on the BWT reaches about the order $k$ entropy $H_k$ of the input (Manzini, 2001). |
| Word codes, capital flags | replace words by short codes, mark capitals | A short-memory compressor sees longer units. |

The same argument predicts which transforms survive a strong compressor. If a strong model (PPMd, context
mixing) can already reach the structure the transform exposes, the gain fades and only the overhead is left: this
is what happens to field splits and word codes. If the structure is out of the model's reach in the original
layout (a pixel 216 bytes back, a table column), the gain stays even against our context mixer CM3.
[Chapter 4](4-preprocessing.md) measures every transform from gzip up to CM3.

**The idea on already-compressed data: recompression.** A gzip file of Wikipedia text is about 8 bits per byte
and nothing shrinks it. Expanded back to the text (2.7× longer), plus a 1-byte recipe that rebuilds the gzip file
exactly, PPMd stores it 38% smaller. "Compressed" means random *for the model that made it*; a stronger model
still finds structure, and $K(y) \le K(x) + K(r) + O(1)$ for $y = A_r(x)$. The route works only when the new model
is stronger than the old one, which is why it cannot shrink the record archive
([recompression](../research/recompression/README.md)).

**Lower entropy does not guarantee a smaller file.** On 24 MiB of Wikipedia, BWT lowers the order-1 entropy from
3.88 to 2.80 bits/byte, yet `xz -6` output grows by 9%: xz exploits long repeats, which BWT scatters.

---

## How to read the rest

| You see | It means |
|---|---|
| A blue bar left of "same" | Our method beat the best standard tool on that input. |
| *planted* | The input was generated with the structure the method looks for: a **detector test**, not evidence about real files. |
| *re-verified* / *carried over* / *published* | Rerun for this report / verified earlier, log kept / third-party number. |
| *cost* | An adaptive coding cost; real archives of the same model are within about 0.02% on text, and up to 0.5% smaller on very compressible tables ([methods](methods.md)). |
| $H_k$ and $L_{KT}$ | Plug-in and adaptive entropy, in bits per **original** byte. |

Measurement rules: [methods](methods.md) · terms: [glossary](glossary.md).

[Contents](README.md) · [1 · The record archive →](1-record-archive.md)
