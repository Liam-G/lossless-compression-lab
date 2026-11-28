# Matrices and cellular automata: bits → U·V ⊕ E → reverse automaton → compression

> **Verdict: exact, finds planted structure, adds nothing on real or compressed data.** A real file's bit grid is full
> rank over GF(2); rank-k factors leave about half the bits to correct on compressed data; running the automaton
> backwards lowers the bit entropy of each block but the stored step counts make the total larger.
>
> Part of [chapter 1](../../report/1-record-archive.md#13-pipeline-b-bits--matrices--cellular-automaton--compression) of the [report](../../report/README.md).

## Method

1. **Grid.** The file's bits form an $H \times 512$ grid $M$.
2. **Matrices.** Over GF(2): $M = U V \oplus E$, $U \in \{0,1\}^{H\times k}$, $V \in \{0,1\}^{k \times 512}$,
   $k \in \{1,2,4,8\}$. $U$ and $V$ are fitted by alternating exact updates: each row of $U$ and each column of $V$
   is the best of the $2^k$ choices given the other. The rank of $M$ is computed exactly.
3. **Cellular automaton.** Each 8×8 block runs backwards through the reversible checkerboard rule
   $c \leftarrow c \oplus ((L \wedge R) \oplus (U \vee D))$ on one parity class at a time, for up to 255 steps; the
   sparsest state and the step count $t$ (one byte) are stored. $t$ steps forward restore the block.
4. **Compression.** $U, V, E$ and seeds + steps are serialised and compressed with xz, zstd and PPMd, against the
   same tools on the original.

$$
L = kW + Hk + L(E),\qquad L(E) \approx \log_2\binom{HW}{m}\quad(m = \text{ones in } E)
$$

## Worked example

A 4×4 grid whose rows are `1010, 1010, 0101, 1111` has rank 2: with $V = \binom{1010}{0101}$ and $U$'s rows
$(1,0), (1,0), (0,1), (1,1)$ it is rebuilt exactly, 8 + 8 bits instead of 16, no gain at this size but a factor
$k(H+W)/(HW)$ in general. A random grid has full rank, so $U$ and $V$ are as large as $M$, or $E$ is half ones.

## Example with real data

<!-- BEGIN EX:matrix-cellular -->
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
<!-- END EX:matrix-cellular -->

## Results

64 KiB samples (text, xz output, random bytes, a piece of Q, a planted rank-4 grid, planted automaton blocks) and
the full Neif archive are in [chapter 1](../../report/1-record-archive.md#13-pipeline-b-bits--matrices--cellular-automaton--compression);
raw measurements in [`results/`](results).

## Why (theory)

Low rank and "this block is a few steps from a sparse state" are both rare properties: among all $H \times W$ bit
grids only a fraction of about $2^{-(H-k)(W-k)}$ has rank $k$, and the automaton is a bijection, so as many blocks
evolve *into* sparse states as out of them. Data that was not produced this way has neither property, and storing
the search result (the step count) costs more than the lower entropy saves.

## Run it

```sh
python3 research/matrix-cellular/pipeline.py INPUT runs/out.json
CORPUS=../corpus bash research/matrix-cellular/run.sh runs/matrix-cellular
```
