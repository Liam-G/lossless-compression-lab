# Division chain: file → number → small divisions → encoding → compression

> **Verdict: exact, and never shorter than the input unless the number was built by the rule.** Each step removes
> about 39 bits from a random-looking number but needs about 45 bits to describe; on the 89 MB Neif archive the best
> encoding of 219 million steps is 107 bytes larger than the archive. A planted number built from recurring factors
> shrinks by 70%.
>
> Part of [chapter 1](../../report/1-record-archive.md#12-pipeline-a-number--chain-of-small-divisions--encoding--compression) of the [report](../../report/README.md).

## Method

The file is read as one integer $N$. At each step the encoder tries every correction $\delta \in [-R, R]$
($R = 10{,}000$), keeps the one for which $N+\delta$ has the most distinct primes $p \le 251$ (then the largest
product, then the smallest $|\delta|$), and divides:

$$
n_{i+1} = \frac{n_i + \delta_i}{D_i},\qquad D_i = \prod_{p\le 251} p^{e_{i,p}}\;(e \le 12),\qquad n_i = D_i\,n_{i+1} - \delta_i .
$$

It stops below $2^{64}$. The list of steps is written three ways (one text line per step `x = D*x - δ`; binary
16-bit δ + 4-bit exponents; columns: all δ, then each prime's exponents) and each is compressed with gzip, bzip2,
xz, zstd and PPMd, against the same tools on the original bytes.

**Accounting.** Removed per step: $\log_2 D_i$. Needed per step: $\log_2(2R+1) = 14.29$ bits for δ plus the
exponents (empirical entropy of each prime's exponent column).

## Worked example

$N = 1{,}000{,}003$ with $R = 10$. Among $N-10 \dots N+10$, the value $N - 4 = 999{,}999 = 3^3\cdot 7\cdot 11\cdot 13\cdot 37$ has
the most distinct small primes (five), so the step is $n_1 = (N-4)/999{,}999 = 1$, written `x = 3^3*7*11*13*37*x + 4`.
It removed $\log_2 999{,}999 \approx 19.9$ bits; describing it costs δ ($\log_2 21 \approx 4.4$ bits) plus which primes
and exponents (about 15 bits here). For a typical large number the best δ yields a
product of about 2³⁹ while δ and the exponents cost about 2⁴⁵: the chain grows.

## Results

The 64 KiB samples (text, xz output, random bytes, a piece of Q, planted control) and the 89 MB Neif archive are in
[chapter 1](../../report/1-record-archive.md#12-pipeline-a-number--chain-of-small-divisions--encoding--compression);
raw measurements in [`results/`](results).

## Why (theory)

A step is a bijection between $(n_i)$ and $(n_{i+1}, \delta_i, D_i)$, so the chain carries exactly the information of
$N$ (chapter 0, section 2). Choosing $\delta$ to maximise the factors makes each $D_i$ large, but the choice itself
has to be transmitted, and for a number with no arithmetic structure the expected cost of the choice exceeds what
it removes. Only a number that was *made* by multiplying recurring factors (the planted control) has a short chain.

## Run it

```sh
python3 research/division-chain/chain.py study INPUT runs/out.json        # encode, decode, compare, measure
python3 research/division-chain/chain.py encode INPUT runs/x.chain && python3 research/division-chain/chain.py decode runs/x.chain runs/x.back
CORPUS=../corpus bash research/division-chain/run.sh runs/division-chain  # all samples
```
