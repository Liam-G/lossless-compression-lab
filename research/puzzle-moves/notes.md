## 6. The four open points of the idea

1. **One move that pays off in many places.** Yes, and it is the only kind that paid on real files: a move
   applied to every layer at once costs a few bytes whatever the file size. Such moves exist when the file really
   has axes (records, pixels, samples). They are the layout steps that image formats and column stores already
   use; the puzzle search finds them from the data, and a shear can make up for a folding that is slightly off.
2. **Move lists that are themselves compressible.** A rotation per layer is a list of numbers. When the list
   follows a rule (a shear) it costs a few bytes; when it does not (a random scramble) it costs its full length
   and pays only if what it uncovers is worth more, as in the scrambled pictures. Section 5 measures this
   directly, and also the stronger form in which the whole file becomes a move list: that form loses to the
   same compressor on the file, on every file tried. A solver that keeps the whole-file list regular
   brings it down to the size of the compressed file, at which point the list is the file under other names
   (5.4).
3. **More variety.** More geometries and more kinds of moves make every move cost more bits. On the 24-bit
   puzzle the number of states that gain falls when geometries are added; on random bytes and on compressed data
   the search changes nothing. Variety helps only where it adds cheap descriptions that real data actually has.
4. **Search from both ends.** It cuts the work to about the square root and recovers every planted list of up
   to six moves on the 8x8 board. It does not shorten the description, and the price of seven moves already
   exceeds the 64 bits of the board. On large states the limit is elsewhere: after four scrambling rounds
   nothing in the file says which move comes next, and no search short of trying keys can start.

## 7. Limits

- First MiB of each file (4 MiB for one run of the MR scan). The search is driven by xz; for CM3 only single
  moves and prefixes of xz's list were tried. paq8px was not run: it needed more than twelve minutes of
  processor time per MiB on this machine while it was busy.
- The search is greedy with two moves of lookahead and ranks candidates with quick stand-ins (zstd -3, xz -1)
  before the real archive decides. It does not change folding in mid-list, tries shears of one cell per slab
  only, proposes per-slab rotations only up to 65,536 slabs (lifted for the spreadsheet control), and does not
  try single-layer moves on large states.
- A first version of the search (one move ahead, three candidates per step) gave the same archives within
  0.3% on the four files it finished; its logs are in `results/first-run`.
- "Four rounds cannot be undone" is measured for two matchers (a row against the row before, and against the
  16 rows before); it is not a proof that no test finds a signal.
- Only the permutation stage of the Rubik's-cube image ciphers was used; their XOR stage was not attacked, and
  only the abstract of the cipher paper could be read.
- Section 5.2 uses one puzzle (byte torus), one start state (sorted bytes) and one family of solvers (fix
  the cells in reading order, two rules for the source cell), on slices of 64 KiB and 256 KiB; CM3 was run on
  the 64 KiB slices only. Section 5.3 takes, for each
  block, the first shortest list the search meets; other shortest lists of the same block were not compared.
- Section 5.4 tries three solvers on the plain torus and three puzzles with free cells. Their settings were
  compared with xz on three 64 KiB slices only. "The most regular list is the file" is true of the tall puzzle
  by the way it is built; that no solver on the plain torus can do better than the ones tried is not shown.
  A solver whose entries stand for more than one byte (a phrase, a guess from the row above) was not built
  here: it would be a dictionary or a filter in front of the compressor, which other parts of the lab measure.
- The 24-bit count uses six or 24 start states chosen by hand. "All lists counted" stops at 3 to 7 moves.
- The two pictures are scaled to 8 bits from 16-bit medical scans; they are not standard test pictures.
- Timings are not reported: the machine was heavily loaded by other work.

## 8. Related work

- Amano et al., *How to Solve the Torus Puzzle*, Algorithms 5(1), 2012, doi:10.3390/a5010018
  (<https://www.mdpi.com/1999-4893/5/1/18>): rows and columns of an m x n grid rotated cyclically. Every
  arrangement can be reached when m or n is even, half of them otherwise; at most 4mn + c·max(m, n) moves are
  needed and, by counting, at least ε·mn for some boards. The rotations-only rows of the census are this puzzle
  on 24 bits.
- Demaine, Demaine, Eisenstat, Lubiw, Winslow, *Algorithms for Solving Rubik's Cubes*, arXiv:1106.5736
  (<https://arxiv.org/abs/1106.5736>): the n x n x n cube needs Θ(n²/log n) moves, the lower bound again by
  counting; shortest solutions are NP-hard for an n x n x 1 variant with some cubies ignored.
- Loukhaoukha, Chouinard, Berdai, *A Secure Image Encryption Algorithm Based on Rubik's Cube Principle*,
  Journal of Electrical and Computer Engineering 2012, doi:10.1155/2012/173931
  (<https://doi.org/10.1155/2012/173931>): the scramble of section 3 is modelled on its row and column
  rotations; the cipher then applies XOR with two keys. Only the abstract could be read.
- Hoogeboom, Peters, van den Berg, Welling, *Integer Discrete Flows and Lossless Compression*, NeurIPS 2019,
  arXiv:1905.07376 (<https://arxiv.org/abs/1905.07376>): data = a chain of learned reversible integer maps
  applied to a simple state. The moves are trained once and shared by all data, which is how their cost is
  spread.
- Zenil et al., *A Decomposition Method for Global Evaluation of Shannon Entropy and Local Estimations of
  Algorithmic Complexity*, arXiv:1609.00110 (<https://arxiv.org/abs/1609.00110>): small blocks priced by
  the total probability of all small programs that print them, the idea behind "all lists counted".
- The Burrows–Wheeler transform is the standard example of one reversible permutation, named by a single
  index, that helps every later stage; earlier results in this notebook are in
  [reshape-tournament](../reshape-tournament/README.md), [stride-scan](../stride-scan/README.md),
  [transform-controls](../transform-controls/README.md) and [coincidence-hunt](../coincidence-hunt/README.md).

## 9. Run it again

`CORPUS` is a folder with `enwik8/enwik8`, `silesia/*` and `canterbury/*` (the public downloads; default
`../corpus` beside the repository). `PUZZLE_CM3` is the `cm3` binary of the tables study (branch `plain`).

```
mkdir -p work && head -c 1048576 /dev/urandom > work/random.bin && head -c 3145728 $CORPUS/enwik8/enwik8 > work/enwik8.3m
g++ -O3 -march=native -fopenmp -std=c++20 -o work/census census.cpp
./work/census work/random.bin work/enwik8.3m $CORPUS/canterbury/ptt5 $CORPUS/canterbury/kennedy.xls > results/census.json
python3 test_puzzle.py          # 300 round trips of random move lists
python3 mitm.py work/random.bin $CORPUS/enwik8/enwik8 $CORPUS/canterbury/ptt5 $CORPUS/canterbury/kennedy.xls
python3 scramble.py && python3 signal.py && python3 foldscan.py
./run_all.sh                    # real files, null and planted controls (results/real)
python3 keylists.py             # section 5.1 (needs PUZZLE_CM3)
python3 movelist.py 256 && python3 movelist.py 512 xz,zstd      # section 5.2
g++ -O3 -march=native -std=c++20 -o work/blocklists blocklists.cpp && python3 blocklists.py && python3 relabel.py   # section 5.3
python3 regular.py test && python3 regular.py sweep && python3 regular.py 256 && python3 regular.py 512 xz,zstd && python3 regular.py excess   # section 5.4
python3 figures.py && python3 report.py     # these two need only results/
```

The random file is new on every run, so the counts for random blocks and the sizes on random bytes change
slightly; the results here were made with one such file, which is not kept.
