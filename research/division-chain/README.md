# Division chain: file → number → small divisions → encoding → compression

> **Verdict: exact, and never shorter than the input unless the number was built by the rule.** Each step removes
> about 39 bits from a random-looking number but needs about 45 bits to describe; on the 89 MB Neif archive the best
> encoding of 219 million steps is 107 bytes larger than the archive. A planted number built from recurring factors
> shrinks by 70%. A sweep of 72 settings (search radius, largest prime, three step rules, honest adaptive coding)
> finds none that helps: the best is still 9–21% larger than each real input, while the planted number falls to 17%
> (when the largest prime allowed covers its factors).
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

## Example with real data

<!-- BEGIN EX:division-chain -->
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
<!-- END EX:division-chain -->

## Results

The 64 KiB samples (text, xz output, random bytes, a piece of Q, planted control) and the 89 MB Neif archive are in
[chapter 1](../../report/1-record-archive.md#12-pipeline-a-number--chain-of-small-divisions--encoding--compression);
raw measurements in [`results/`](results).

## Sweep

Does pipeline A work with other settings? Three knobs, every combination on 2 KiB of each input:

- **radius** $R \in \{1, 10, 100, 1000, 10^4, 10^5\}$ (δ from −R to R),
- **largest prime** $B \in \{7, 31, 251, 1021\}$,
- **step rule**: *distinct* (most distinct primes; the original), *product* (largest $D$), or *efficiency*
  (fewest bits paid per bit removed under the decoder's own model; the cheapest greedy chain).

The size is now an **honest code length**: each δ and each exponent is charged what an adaptive coder that learns
as it goes would pay (exponents start from the prior of a random integer, $P(e_p = e) = (1-\tfrac1p)\,p^{-e}$):

$$
|\text{chain}| = \sum_i \Big[\underbrace{-\log_2 q(\delta_i)}_{\text{correction}} + \sum_{p \le B} \underbrace{-\log_2 q_p(e_{i,p})}_{\text{exponents}}\Big] + 64 + 32 .
$$

Code: [`sweep.py`](sweep.py), run with [`run-sweep.sh`](run-sweep.sh). Every chain is decoded and compared with
the input.

<!-- BEGIN SWEEP -->
| Input (2 KiB) | Settings tried | Best setting (rule, primes ≤ B, radius R) | Chain ÷ input, best | Chain ÷ input, worst | Bits removed / needed per step (best) |
|---|---:|---|---:|---:|---:|
| planted | 72 | efficiency, B = 251, R = 1 | **0.167** | 1.224 | 104.2 / 16.9 |
| random | 72 | efficiency, B = 7, R = 1 | **1.138** | 1.465 | 5.7 / 6.4 |
| archive Q | 60 | distinct, B = 7, R = 1 | **1.212** | 1.458 | 6.1 / 7.4 |
| text | 60 | efficiency, B = 7, R = 10,000 | **1.094** | 1.463 | 13.9 / 15.2 |
| xz output | 60 | efficiency, B = 7, R = 1 | **1.115** | 1.469 | 5.6 / 6.2 |

Best chain ÷ input for each way of choosing the step (any B, any R):

| Input | distinct | product | efficiency |
|---|---:|---:|---:|
| planted | 0.295 | 0.280 | 0.167 |
| random | 1.199 | 1.224 | 1.138 |
| archive Q | 1.212 | 1.234 | 1.216 |
| text | 1.210 | 1.222 | 1.094 |
| xz output | 1.205 | 1.227 | 1.115 |

*Chain size = honest adaptive code length of every δ and every exponent, plus the final number and the length. Below 1.000 means smaller than the input. Every chain was decoded and compared with the input. Random, text, xz output and archive Q: radius up to 10,000 (random also 100,000).*

<picture><source media="(prefers-color-scheme: dark)" srcset="../../report/figures/chain-sweep-dark.svg"><img alt="Chain size divided by input size against the search radius R, one line per input. Random, text, xz output and archive Q stay between 1.2 and 1.5 for every radius; the planted number stays near 0.17." src="../../report/figures/chain-sweep-light.svg"></picture>
<!-- END SWEEP -->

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
bash research/division-chain/run-sweep.sh runs/division-chain             # radius x primes x step rule, 2 KiB each
```
