# Protocol

What was fixed, when, and what was looked at before. Dates are 2026.

## Population (fixed before any table was opened)

Every table of the [Rdatasets](https://github.com/vincentarelbundock/Rdatasets) collection, at a pinned commit, with at least 500 rows, 3 numeric
columns and 20,000 cells and at most 200 columns, identical files once: 389 tables. The parity of a hash of the name splits them into 198
development and 191 held-out tables ([`experiments/population.json`](experiments/population.json)). At most the first 2 MiB of each table is used,
unless an experiment says otherwise.

## Rules for every number

1. An archive counts all of its bytes: headers, formulas, number formats, parameters. The program is not counted, as is usual for a general tool.
2. An archive is decoded, and the result compared byte for byte with the input, before its size is recorded. Controls that cannot be decoded
   are marked.
3. Every table of an experiment is reported, also when it gets larger.
4. Code and summary script are committed before the held-out tables are run (use 6: fixed by the hashes of the files instead, and committed later). What was
   added afterwards is called *post hoc*.

## Uses of the held-out tables

| Use | Experiment | Frozen before? |
|---|---|---|
| 1 | Formula search, December 1–2 | code and summary |
| 2 | Recurrences | code and summary; the results of use 1 were known |
| 3 | Shared factors (not included here, see [NEGATIVE-RESULTS.md](NEGATIVE-RESULTS.md)) | code and summary |
| 4 | Hints | code and summary; formulas taken from use 1 |
| 5 | Full-length tables, December 16 | this file and [`experiments/full_length.py`](experiments/full_length.py) |

The number model ([second paper](paper/numbers.pdf)) did not use the held-out tables at all. It was designed on 24 of the development tables, cut to 75 kB, and is evaluated
on a second population (use 6).

So "held-out" means *not used to design the method*, not *seen once*. The comparison of hints with ranks reuses the formulas of use 1.

## Use 5: full-length tables (written before the run)

*Question.* On the two long tables measured so far, hints kept their gain and ranks lost it. Both tables had been looked at before. Does this hold on
long tables that nobody chose?

*Tables.* All tables of the population with at least one kept formula whose file is longer than 2 MiB: 20 held-out (primary) and 18 development
(secondary, run only if time allows). The first 24 MiB in whole lines. The formulas are those found in the first 2 MiB.

*Primary comparison.* Two hints against ranks, both relative to the table as it is, on the 20 held-out tables: total size, number of tables where hints
are smaller, and a two-sided Wilcoxon signed-rank test on the log ratio of the two sizes. *Expectation:* hints smaller.

*Secondary.* The arm with the columns moved and no hints; the same tables at 2 MiB (use 4) next to their full length.

*Settings.* Those of use 4; 2^18 buckets per context up to 4 MiB and 2^20 above, the rule already in the codec.

### What happened (written after the run)

The 20 held-out tables were run once, without errors, and all are reported (`results/full-length/held-out.jsonl`). Hints were smaller in 16 of 20, p = 0.001, as expected. The 18
development tables were not run. Added afterwards: the bootstrap interval, the total without the longest table, and the test that compares the advantage at 2 MiB and at full length.

In the same session 30 of the 133 tables of use 4, drawn with a fixed seed, were compressed again with the cleaned-up mixer: 163 of 210 sizes are identical and the others differ by 1 byte.

## Use 6: the number model on a second population (written before the run)

*Question.* Does predicting numbers as numbers make a strong context mixer better on tables that neither the author nor the design has seen, and does it
do so in a mixer that the author did not write?

*Tables.* The tables of two benchmark suites of OpenML that others put together, CC18 (72 data sets for classification) and CTR23 (35 for regression),
under the size rule of the first population: at least 500 rows, 3 numeric columns and 20,000 cells, at most 200 columns, identical files once, no sparse
files. 59 tables are left; [`experiments/openml.json`](experiments/openml.json) lists them with their hashes, and the 48 left out with the reason. The
text after the `@data` line is used byte for byte, so how a number is written (`5.0`, `0.1000000015`) is the choice of whoever uploaded the file. They
were downloaded and hashed before the model was finished; only names, sizes and counts of columns were looked at.

*Size.* The first 256 KiB of each table in whole lines, because paq8px codes about 2 kB per second.

*Arms.* Those of [`experiments/numbers.py`](experiments/numbers.py): xz, CM3 with the settings of the paper, CM3 in three steps (cells, values, origins), CM3
with formulas and with both, paq8px v217 at level 6 and the same program with the number model added
([`paq8px/number-line.patch`](paq8px/number-line.patch)). Real archives, decoded and compared.

*Primary comparison.* paq8px with the number model against paq8px as published: total size, number of tables where it is smaller, two-sided Wilcoxon
signed-rank test on the log ratio of the sizes. *Expectation:* smaller; on the 24 development tables, at 75 kB, the total
fell by 16.3% and every table got smaller.

*Secondary.* CM3 with against CM3 without the number model; CM3 with it against paq8px; what each step adds; whether formulas still help.
[`experiments/frozen/summary_numbers.py`](experiments/frozen/summary_numbers.py) computes all of them.

*Frozen.* SHA-256 of the code before the run, in [`experiments/frozen/numbers.sha256`](experiments/frozen/numbers.sha256). The tables are run once; an arm that
fails is reported as an error and not repaired.

### What happened (written after the run)

The 59 tables were run once, on December 24: 531 archives, all decoded and compared, no errors (`results/numbers/openml.jsonl`, summary in
`results/numbers/openml-summary.json`). The expectation held: paq8px with the number model is 11.1% smaller in total than paq8px (2,162,801 against 2,431,923 bytes),
12.2% on geometric average (95% interval 9.6% to 15.0%), smaller in 59 of 59 tables, p = 2 × 10⁻¹¹. The gain is smaller than on the development tables (16.3%).

Secondary: CM3 gains 12.1% (59 of 59). Of its steps, the number line gives 10.0%, the origins 2.3% in total but with no difference per table (smaller in 10, larger in 21 by at
most 1.0%, p = 0.84), and cells in quotes nothing, because no table has a delimiter inside quotes. Formulas alone save 6.4%, and 2.5% on top of the number model.

Deviations, none of which changed the code or the data of the run:

- The shell that started the run stops its jobs after two hours. The run was stopped after 254 archives, among them all 118 of paq8px, and resumed from a copy of the frozen
  files, checked against the hashes, with five workers instead of four. Finished archives were not run again.
- Partial results were read during the run: the first eight records, to see that it worked, and the frozen summary on the 254 archives of the first part, which held the whole
  primary comparison. Nothing was changed on either occasion.
- During the first part, `Makefile` and `cm3/enwik8.config` were edited in the working tree (the paper target; settings that the mixer no longer accepts). The binaries had been
  built before, the running code was already loaded, and the second part used the frozen copy. `sha256sum -c` therefore fails on these two files at the commit that holds the results, and passes on the commit before it.

Changed after the run (25 December 2026), so `sha256sum -c` also fails on `cm3/origins.hpp`, `tabhints/hints.py` and `experiments/openml.py` from that commit on:

- `cm3/origins.hpp`: the search for the numerator of a quotient did not end when the numerator was above 2^53, where adding 1 to a double changes nothing. A table with a quotient of two
  cells and one very large value made the program run forever. Such numerators are now skipped (`tests/test_numbers.py`, "quotients above 2^53").
- `tabhints/hints.py`: an archive header is accepted only with the two table sizes the encoder writes; other values made the decoder ask for much more memory.
- `experiments/openml.py`: the name of a table, which comes from the server, is reduced to letters, digits, dot, dash and underscore before it becomes a file name, and only web
  addresses are fetched. None of the 107 names listed in `experiments/openml.json` changes.

The arms *numbers* and *numbers + formulas* were run again on the 59 tables with the changed code: all 118 archives have the size recorded in `results/numbers/openml.jsonl`.

Added afterwards (post hoc): the total without a family of five related tables, the comparison of the best CM3 arm with the best paq8px arm, the development tables at 256 KiB and
with the LSTM of paq8px, ten columns of known entropy, text files without tables, the cost of each digit, and one table at 24 MiB in CM3 (`results/numbers/`).
