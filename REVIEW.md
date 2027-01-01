# Review of both papers before publication

1 January 2027. This file records a review of `paper/main.tex` (*Formulas as Side Information*) and `paper/numbers.tex`
(*Digits from Densities*) made before they are deposited as preprints: every issue that was raised or found, how serious it is, the
evidence, what was changed, and what remains. It also says what the author still has to decide. No preprint was deposited, no
release was made and no DOI was assigned.

Two rules were kept throughout. No record in `results/` was edited and no file in `paper/generated/` was written by hand: every new
number comes from a new record or from the analysis scripts, and is called *computed afterwards* in the text. And every point of the
review brief was treated as a hypothesis and checked against the code and the records before anything was changed. One of them turned
out to be half right (issue 1), and the check of another found a flaw in the model that nobody had asked about (issue 4).

**Severity.** *Blocking*: a statement in the paper was wrong or contradicted another. *Major*: a claim was stronger than its evidence, or
something a reader needs was missing. *Minor*: wording, presentation, metadata.

## Summary

| # | Issue | Paper | Severity | State |
|---|---|---|---|---|
| 1 | "A 32-bit float holds 25 bits" stated as a general fact | numbers, README | blocking | corrected |
| 2 | Two different programs called "the smallest" | numbers, README | blocking | corrected |
| 3 | The equation from density to digits was stated without its conditions | numbers | major | corrected |
| 4 | The model does not satisfy that equation in trimmed columns | numbers | major | documented, not fixed |
| 5 | The weights of the origins were presented as if derived | numbers | major | corrected |
| 6 | Tables of one source treated as independent | both | major | corrected |
| 7 | "Level", "the same", "does not grow" concluded from tests that did not reject | both | major | corrected |
| 8 | Many tests, none corrected | both | major | corrected |
| 9 | Savings stated over the tables where a formula was kept | formulas | major | corrected |
| 10 | Formulas accepted under xz and used under a mixer | formulas | major | measured and stated |
| 11 | Length presented as the reason why hints win on long tables | formulas | major | corrected |
| 12 | Discovery and hints-against-ranks not kept apart; costs not itemised | formulas | major | corrected |
| 13 | Novelty claims broader than the search behind them | both | major | corrected |
| 14 | Prior work missing | both | major | corrected |
| 15 | Bibliography not checked against sources | both | minor | checked; the last entry by the author |
| 16 | No test on data from outside the collections used | numbers | major | run, all stages; one expectation of five failed |
| 17 | Time reported as a sum under load; no memory; no hardware | numbers | major | measured |
| 18 | Portability stated too mildly | both | minor | corrected |
| 19 | Wikipedia archives in the main argument of a paper about tables | formulas | minor | moved to an appendix |
| 20 | Abstracts too long; author, ORCID, date, PDF metadata, citation file | both | minor | corrected |
| 21 | Each paper leaned on the other without saying what is shared | both | minor | corrected |

## A. Required before the preprints are deposited

### 1. The entropy of a 32-bit float (blocking, corrected)

*Claim in the brief.* The papers say a 32-bit float holds 25 bits, which is wrong.

*Evidence.* The number 25 is right for the column it is printed for and wrong as a general sentence. The synthetic column is
`single(random())`: a double drawn uniformly from [0, 1) and rounded to a float. Half of the draws fall in [1/2, 1), a quarter in
[1/4, 1/2), and so on, with 2^23 floats in each range, so the entropy is 23 + Σ e·2^−e = 25 bits. Counting exactly how many of the 2^53
outcomes of the generator round to each float gives 25.0000000346 bits over 260,046,849 values
([`tests/test_entropy.py`](tests/test_entropy.py), checked against brute force on small formats and against the rounding of `struct`
on 20,000 draws). Four different quantities had been run together: the width of the storage (32 bits), the text (15 significant
digits, 49.8 bits if all were free; 144 bits per row as characters), the entropy of this source (25 bits), and what the archive
spends (25.1 to 25.3 bits).

*Correction.* `numbers.tex`, section on origins and caption of the table of known entropies: the sentence is now about floats drawn
uniformly from [0, 1), gives the derivation, and says that a float from another distribution holds another amount, up to 32 bits.
README, three places. The other nine entropies of that table were derived a second time by another route and agree to 0.002 bits;
the test is part of `make test`.

*Remains.* Nothing.

### 2. Which program is smallest (blocking, corrected)

*Evidence.* On the 59 tables, first 256 KiB, from `results/numbers/`:

| Program | Bytes | Smallest archive in |
|---|---:|---:|
| CM3 with the number model and formula hints | 2,156,355 | 10 tables |
| paq8px with the number model | 2,162,801 | 39 |
| cmix with the number model | 2,174,629 | 9 |
| CM3 with the number model | 2,212,107 | 1 |

The text said in one place that CM3 with model and formulas has the smallest total and in another that paq8px with the model is "the
smallest in total among the programs we ran". The table of all programs did not contain the two arms with formulas.

*Correction.* Both arms are in the table now, marked as needing the formula search, with the formulas counted in the archive. A new
paragraph separates three statements: the smallest total of the fourteen programs (CM3 with model and formulas, by 0.3%); the smallest
total among programs that need no search (paq8px with the model); the most tables (paq8px with the model, 39, or 49 of 59 without the
two arms that search). A rule for ties was needed and is stated: where the search keeps no formula, its archive is that of the arm
without it and the table counts for that arm. The analysis script asserts all three statements and that the counts add up to 59.
The paper now declines to rank the three mixers with the model, because 0.3% of a total is less than one table can move and the test
between the first two does not survive the correction of issue 8.

*Remains.* Nothing.

### 3. The equation from density to digits (major, corrected)

*Evidence.* The paper gave P(s | t) = F(V(ts)) / F(V(t)) and said the product "telescopes". That is true only if every value has
exactly one text and no text is the beginning of another. Neither was stated. The model has two formats per column (padded with
zeros, or trimmed), an end-of-cell symbol, a bound on the length of the whole part, and two learnt events outside the equation (an
empty cell; a cell with more decimals than the column).

*Correction.* The section now defines the set of values, the alphabet of thirteen characters with the end of the cell, the text of a
value in each format, and the set V(t), and gives the argument in two lines: the sets V(ts) split V(t), so the equation is a
distribution and its product along the text of v is F({v}). A new paragraph, "What is exact and what is not", gives the full
expression with the two events and the floor of the mixer's inputs, and says what a lossless code needs (that encoder and decoder
compute the same probabilities) as distinct from what the equation promises (that no bits are wasted). No theorem is claimed beyond
this.

*Remains.* The argument is elementary and is written as an argument, not as a numbered theorem with a formal proof. A reviewer in
information theory may ask for the latter.

### 4. The code does not satisfy the equation in trimmed columns (major, documented, not fixed)

*Evidence.* [`tests/number_values.cpp`](tests/number_values.cpp) multiplies the character probabilities that the model emits along
the text of a value and compares the product with the mass the model gives that value. For padded columns, whole numbers, and the
second of two columns they agree to rounding (1e-15 to 2e-10). In a trimmed column with three decimals, 18% of the values (those with
a zero inside their decimals) cost up to 0.17 bits more than the equation says: the end of the cell after such a zero keeps the mass
of the value that is printed without it.

*Correction.* None to the model. Every archive in `results/` was made with this code, and changing it would put two versions of the
model behind one set of numbers. The flaw is stated in the paper (section 3 and limitations) and in the protocol, and the test
measures it on every run so that it cannot silently change. The loss is a loss of bits, never of correctness: the probabilities of
the thirteen characters are scaled to one at every step.

*Remains.* Fixing the flaw and running the primary comparison again would most likely add a little to the gain in trimmed columns.
That is a new experiment and belongs in a later version (part E).

### 5. The weights of the origins (major, corrected)

*Evidence.* The weight of an origin is a product of four factors, clamped, and is not scaled to the mass it replaces; a value that
two origins print receives both weights; one prior was set by hand. The same test measures the mass left after a character against
the mass that was given to it: between 0.78 and 2.4 times on three synthetic columns, median 1.00.

*Correction.* The paper calls the formula "a rule of thumb and not a posterior probability", lists the three departures, gives the
measured range, and says that the only support for "a cell from an origin with N values costs about log2 N bits" is the table of
known entropies, not a bound.

*Remains.* A derivation, or a version that keeps the mass, is open.

### 6. Tables of one source (major, corrected)

*Evidence.* In the second population five tables are software metrics of NASA projects and three are feature sets of the same
handwritten digits: 53 sources for 59 tables. In the first, the 133 held-out tables with a formula come from 37 R packages. All
intervals and tests resampled tables.

*Correction.* Protocol use 18 fixed the families before anything was computed. [`paper/robust.py`](paper/robust.py) resamples
families, tests one value per family, leaves one family out at a time, and removes the tables that save most bytes. Both papers have
a table of the main comparisons by family, with medians, quartiles and standard deviations, and the second has an appendix with all
archives of all 59 tables.

| Comparison | Over tables | Over sources |
|---|---|---|
| paq8px with the model / paq8px, total | −11.1% | −11.1% [−15.3, −7.6], 53 of 53, p = 2e-10 |
| the same without the 1 / 3 / 5 tables that save most | | −9.9% / −9.1% / −8.5% |
| origins alone, in paq8px | −2.3% | [−5.7, −0.1], 11 of 53, p = 0.08 |
| formulas on top of the model | −2.5%, p = 0.02 | [−5.6, −0.4], p = 0.13 |
| ranks / table, held-out (first paper) | −10.9% | [−16.9, −5.4], 29 of 37 packages |
| hints / table, held-out | −12.1% | [−18.0, −6.9], 34 of 37 |

The primary results stand. Two secondary results are weaker than the text had said (origins; formulas on top of the model) and the
text now says so. The median table gains much less than the total in the first paper (2.5% with ranks, 3.8% with hints), which the
abstract now states.

*Remains.* Families were fixed by what is known about the sources, with the results known. A finer grouping (for example by the
author of a dataset) was not attempted.

### 7. Equality concluded from a test that did not reject (major, corrected)

*Evidence and correction.* Use 18 sets one rule: two things are called equal only if the 90% interval of their ratio over families
lies inside one percent (one point for a difference of gains). The margin was chosen afterwards and the papers say so.

| Statement before | Interval | Now |
|---|---|---|
| "Hints and ranks are level" (section title, contribution, conclusion) | held-out [−0.6, +0.9]%: inside; development [−0.2, +2.1]%: not | title changed; both intervals given; "differ by less than about one percent on one part and two on the other" |
| "cmix is level with paq8px" | 75 kB [−0.12, +1.50]%; 256 KiB [−1.17, +1.08]%: neither inside | "we do not call the two mixers equal" |
| "the gain neither grows nor wears off" from 256 KiB to 2 MiB | paq8px [−1.0, +0.2] points: inside; CM3 [−1.1, +0.8]: not | "a change of more than about one point is unlikely; a smaller one is not excluded" |
| "from 75 kB to 256 KiB the gain does not grow" | [−0.6, +4.2] points on eight design tables | "eight tables do not say" |
| "the gain is the same at 2 MiB" (limitations, conclusion) | as above | "within about a point" |

*Remains.* One percent is a convention. A reader with another margin has the intervals.

### 8. Many tests (major, corrected)

*Evidence.* The analysis of the second paper makes 83 tests and that of the first 29. Only two were fixed before their data were
seen (the primary comparison of each pre-registered run).

*Correction.* Holm's correction over all of them, computed by the scripts. Second paper: 67 below 0.05, 59 after correction. Lost:
formulas on top of the model (two comparisons), cmix against paq8px at 75 kB by source, the columnar file against xz on 18 tables,
and four comparisons on eight tables (which no test on eight pairs can pass). First paper: 20 below 0.05, 14 after. Lost: hints
against ranks on the long tables cut at 2 MiB, the same at full length by package, the growth of that advantage with length, the
two splits by kind of formula, and the loss of the tables with estimates in paq8px with the number model. The pre-registered tests
survive. Both papers name what is lost and call everything after the primary comparison exploratory.

*Remains.* The family of tests is "every test the script makes", which is conservative. The tests on the external tables (issue 16)
are a separate experiment with its own primary comparison and are not in this count.

### 9. The 133 tables are selected by the search (major, corrected)

*Evidence.* Savings under CM3 were stated for the 133 of 191 held-out tables where a formula was kept. The other 58 had never been
coded with CM3.

*Correction.* [`experiments/whole_population.py`](experiments/whole_population.py) coded and decoded them once
(`results/formulas/cm3-held-out-none.jsonl`). Over all 191 tables ranks save 8.0% and hints 8.9% (10.9% and 12.1% on the 133); the
58 hold 26% of the bytes. Abstract, results, limitations and conclusion give both figures.

*Remains.* The collection itself is the larger selection: tables made for teaching, where computed columns are common. That is a
stated limitation and cannot be repaired inside this collection.

### 10. Acceptance by xz, use by a mixer (major, measured and stated)

*Evidence, computed afterwards from existing records.* Over the 133 tables the rank correlation between the change under xz and the
change under CM3 is 0.81 with ranks and 0.78 with hints. The sign differs: xz gets smaller in 130 tables, while the CM3 archive gets
larger in 31 with ranks (27 of them tables whose formulas are all estimates), in 22 with hints, in 14 with both. Median change for
tables with an exact formula: −17.4% under xz, −12.1% with ranks, −12.0% with hints; with estimates only: −2.8%, −0.5%, −1.4%.

*Correction.* A paragraph in the first results section and an item under limitations.

*Remains.* Only one side of the error is measured. Formulas that xz rejects and a mixer could have used were never kept, so their
number is unknown. Measuring it needs a new search with acceptance by the mixer (part E).

### 11. Length is not shown to be the cause (major, corrected)

*Evidence.* The pre-registered run shows that hints are smaller than ranks on the 20 long held-out tables (16 of 20, p = 0.001).
It does not show why. The same 20 tables already favour hints when cut at 2 MiB, the growth with length (p = 0.024) does not survive
correction, the tables come from 11 packages, and no table was lengthened or shortened at random.

*Correction.* Two section titles, the paragraph that interprets the run, a limitation, the abstract and the conclusion. The sentence
that offers a mechanism is marked as a conjecture that the runs do not test.

### 12. Two results in one, and what the archive pays for (major, corrected)

*Correction.* The introduction now says that discovery and hints-against-ranks are separate results and that the second does not
depend on the quality of the search. A paragraph lists what every archive contains (a short header, the formulas with coefficients
and parent columns, from which the column order follows, and the coded cells), what is not counted (the decoding program, as for
the tools compared), and what only the encoder pays: 5.0 hours of search for the 132 MB of the held-out tables, 136 seconds per
megabyte.

### 13. Novelty (major, corrected)

*Formulas.* Giving a prediction to a statistical coder as a context is not new. CALIC and LOCO-I choose the coding distribution of a
pixel by a context built from its neighbourhood; the image model of paq8px computes predictions of the pixel and hashes them, and
their differences from neighbours, into contexts (read in `Image8BitModel.cpp` of the source at commit `c84f576`; described by
Dorobanțiu and Brad, 2019). The paper now has a paragraph "Predictions as contexts" that says so and claims the device only for this
use: delimited tables, predictions from formulas found in the table, and the comparison with ranks under one mixer. Among table
compressors, C3 (Glas, 2023) is added next to Corra and Virtual, and the description of Corra follows its abstract.

*Numbers.* "Three things are new, as far as we know" is replaced by "The paper makes three contributions", followed by the precedent
of each part and a plain statement of what was not found in the work that was read, and that the search was not exhaustive.

### 14. Prior work added (major, corrected)

All from primary records (Crossref, arXiv, the authors' repository or thesis): CALIC (Wu and Memon 1997), LOCO-I (Weinberger,
Seroussi and Sapiro 2000), Dorobanțiu and Brad 2019, XWRT (Skibiński, Grabowski and Swacha 2008, and its repository, which lists "a
special model for numbers encoding" and containers for dates, times and fractional numbers), Elf (Li et al. 2023), DeXOR (Lv et al.
2026), Blitzcrank (Qiao, Gao and Zhang 2024), C3 (Glas, MSc thesis, TU München 2023). The sentence on Mazor, Morgan and Pass now
matches their abstract (equivalence up to an additive constant).

*Remains.* XWRT's number model is described only by the line in its documentation; its source was not read. A reviewer who knows it
may see a closer relation than the paper states.

### 15. The bibliography (minor, checked)

Every entry was compared with a primary record: twelve DOIs with Crossref (title, authors, year, volume, pages), two dataset DOIs
with DataCite, ten arXiv identifiers with the arXiv API, the technical report of Mahoney and the TMW paper with their PDFs, the
commits of paq8px and Rdatasets with the local clones and the download script. All matched, with one exception.

**OpenML-CTR23, settled by the author.** The entry listed four authors (Fischer, Harutyunyan, Feurer, Bischl). The record of the
venue at OpenReview lists three (Fischer, Feurer, Bischl), and the PDF could not be read by a script (the site asks for a browser
check), so the entry was left with the four authors it had and the question was passed to the author; venue and address were
corrected. The author has since compared the entry with the original PDF and reports that the four authors are right. The entry
stays as it is. This check was made by the author and not by the review.

### 20. Editorial (minor, corrected)

- Abstracts: 245 words (formulas) and 248 (numbers), counted on the PDF text; they were 309 and 434. Both within 200 to 250.
- Author "Liam Giannini" with ORCID 0009-0007-8328-3083 in both papers, in the PDF metadata, in the two self-citations and in
  `CITATION.cff`. No affiliation, no e-mail address. This replaces the alias used before; the author approved the name and the
  ORCID on 1 January 2027. The ORCID was copied from the brief and was not looked up by the review; the author has since
  verified it independently and reports that it is right.
- Date "January 2027". PDF keywords added.
- `CITATION.cff` describes the repository and lists both papers as unpublished, without DOIs. The review only loaded it as YAML;
  the author has since validated it against the official schema of version 1.2.0 and reports that it is valid.
- Absolute or slogan-like wording removed where found ("neither grows nor wears off", "level", "thinks in values and speaks in digits").
- Licences unchanged.

### 21. What the two papers share (minor, corrected)

Each paper has a paragraph "Relation to the companion paper": shared code (CM3, the cell reader, the harness), shared data (the
development part of Rdatasets, the two tables of 24 MiB, the rule for choosing tables), which records of one appear in the other, and
that a measurement that appears in both is one record. "Sequel" is now "companion paper".

## B. Done for peer review, beyond what a preprint needs

### 16. Tables from outside every collection used (major)

*Design (protocol use 19, written before any file was opened).* Sixteen files from sixteen publishers in five fields (finance,
science, sensors, administration, exports made for machine learning), used as published: no line dropped, no number rewritten.
Exclusion rules, programs, four stages, five expectations and the summary script were fixed and hashed
([`experiments/frozen/external.sha256`](experiments/frozen/external.sha256)) before the download. Fifteen are eligible; `noaa-co2` is
left out by the written rule (its eleventh line is a comment). The manifest with addresses, sizes and SHA-256 is
[`results/external/manifest.json`](results/external/manifest.json). Every archive was decoded and compared.

*Run.* Once, on 1 January 2027 from 19:31 to 23:09, three and then four processes: 351 archives, none failed, every one decoded to
its input. Fifteen tables, 689 MB. The summary is [`results/external/summary.json`](results/external/summary.json), written by the
frozen script; the paper's table is made from the same records by `paper/analysis_numbers.py`.

| Stage | paq8px with the model / paq8px | CM3 with the model / CM3 |
|---|---|---|
| first 256 KiB (15 tables) | −9.5% in total (640,066 to 579,489 bytes); geometric mean −14.0% [−23.1, −6.5]; median −7.9%; 14 smaller, none larger; p = 0.001 | −12.6%; 14 smaller, one larger by 0.02% |
| middle 256 KiB (13) | −7.8%; 12 smaller, one larger by less than 0.05% | −10.4%; 12 smaller, one larger by 0.03% |
| last 256 KiB (13) | −9.2%; 12 smaller, none larger | −12.1%; 12 smaller, one larger by 0.02% |
| first 256 KiB, lines shuffled (15) | −8.6%; 14 smaller, none larger | −11.9%; 14 smaller, one larger by 0.03% |
| first 2 MiB (10) | −6.6%; 9 smaller, none larger | −9.7%; 9 smaller, one larger by 0.04% |
| first 16 MiB (7) | not run | −9.7% (17,473,064 to 15,783,547 bytes); 6 smaller, `higgs` +0.1% |

On the twelve tables whose numbers the model was expected to read, paq8px with the model is smaller in all twelve on the first
256 KiB, by 11.6% in total. In CM3 the one table that gets larger is `higgs` at every place, a table the model does not read.

| Expectation, written before the download | Outcome |
|---|---|
| (i) primary: a saving in total on the first 256 KiB, and in at least three quarters of the tables the model reads | **held** (12 of 12) |
| (ii) the three tables named as unread change by less than 1% | **failed**: `higgs` 0.0%, `miniboone` 0.0%, `air-quality` −7.9% |
| (iii) with the lines shuffled still a saving, and a smaller one | **held** in total (−8.6% against −9.5%); per table the gain is smaller in 10 and larger in 4, p = 0.16 |
| (iv) a saving at the middle and at the end | **held** |
| (v) a saving in CM3 at 16 MiB | **held** |

*The expectation that failed.* It was written from the description of `air-quality` ("decimal commas") without seeing the file. In
its first 256 KiB 26,105 of 53,397 cells are whole numbers, which the model reads. The paper reports the failure as a failure and
now speaks of cells the model does not read, not of tables.

*Two departures from "fixed and untouched", both in the protocol.* (1) The hash check passes for every frozen file except the
`Makefile`: two lines were changed during the run to make `paper/robust.py` a prerequisite of the generated files, and after the
run the list of tests in it gained one name (`verify`, see issue 18). None of the three lines touches the build of the mixer, and
`build/cm3` kept its SHA-256 (`8e4c9697…`). (2) The stages were read as each ended, not all at
the end. No program, rule or script of the entry was changed after any stage was read, but the analysis script of the paper was
written while the first stage was known.

*What this does and does not show.* It shows that the primary comparison of the paper, with its sign and roughly its size, holds
on files the model had no part in, at four places in a file and with the rows in another order. It does not show more than that:

- The fifteen files were chosen by the author of the model, by a written rule but not at random from any population. The gains run
  from nothing to more than half; a mean over fifteen chosen files is not an estimate for "tables in general".
- With fifteen tables one of them weighs on the total. Leaving one table out moves the saving on the first cut between 7.7% and
  10.5%; `census-counties` holds 29% of the bytes saved, `hyg-stars` 17% and `owid-covid`, the table with the largest gain
  (−54.4%), 14%. This was computed afterwards and is now a sentence of the paper, made by `paper/analysis_numbers.py`; the
  abstract quotes the total with all fifteen.
- The length comparisons do not reject (2 MiB against 256 KiB: p = 0.36 in paq8px; 16 MiB against 256 KiB in CM3: smaller gain
  in 5 of 7, p = 0.22). With ten and seven tables this is no evidence that the gain is kept with length; in CM3 the direction is
  towards a smaller gain.
- paq8px was not run above 2 MiB and cmix was not run on these files at all (part E, items 4 and 5).
- `miniboone` gets 2.6% smaller in CM3 although the model does not read its cells. A check made afterwards (48,452 bytes for CM3,
  47,174 with the reader of cells alone, 47,184 with the number model as well) shows that the gain belongs to the reader of cells,
  which the CM3 arm includes, and not to the number model. The CM3 column therefore measures the reader and the model together.
- This is now also a *first look* that has been used: any later analysis of these fifteen files is exploratory.

### 17. Time and memory (major, measured)

Protocol use 20. Three tables chosen by a rule that does not look at results, first 256 KiB, three repeats, coding and decoding
apart, one process at a time on one performance core (Intel Core Ultra 7 165U, Linux 7.3.8, g++ 16.2.1, `-O3 -march=native` and the
flags in the Makefile; paq8px v217 built by its own build file).

| Program | Coding, s/MB | Decoding, s/MB | Memory, MiB |
|---|---:|---:|---:|
| CM3, told the columns | 10.9 | 11.1 | 529 |
| CM3 with the number model | 16.8 | 16.9 | 539 |
| paq8px, level 6 | 121.5 | 123.3 | 777 |
| paq8px with the number model | 137.6 | 136.1 | 808 |

The model adds 54% to CM3 and 12% to paq8px. Repeats differ by up to 18%, because the other cores were busy with the runs of issue
16, so this is what the model costs beside the mixer on one machine and not a benchmark. The formula search, which only the encoder
pays, made the arm that uses it 4.7 times as slow as CM3 with the model in the main run.

*Remains.* One machine, one compiler, three tables, a loaded machine. No energy, no second architecture, no multi-threaded figures
(all programs are single-threaded). cmix and the columnar codec were not timed in this way.

### 18. Reproducibility and losslessness

- Every size in both papers is an archive that was decoded and compared with its input, by the script that made it.
- `make test` now has ten parts. New: the second derivation of the entropies; the equation against the code for every format;
  six awkward tables (exponents and signs, decimal commas, separators of thousands, integers beyond 2^53, very small and very long
  numbers, a column whose format changes), all of which round-trip; and the check that a download of the external files is the
  one that was measured (below).
- The model is deterministic for a given binary: the timing run made every archive three times and the sizes agree.
- Portability is now stated as it is: the build uses `-march=native` and lets the compiler reorder floating-point sums, so an
  archive is only known to decode with the binary that made it. The replication in the first paper already shows why: of 210
  archives made again after the mixer was cleaned up, 47 differ by one byte, which that paper attributes to floating-point
  optimisation by the compiler.

#### What was run, and the outcome

All of it on 1 January 2027, on the machine named under issue 17. The working tree is branch `plain` at `263d78f` plus the
changes of this review, which were not yet committed when these commands were run. The *clean copy* is a directory outside the repository that holds only the tracked and new
files of the tree (no build products, no PDFs), so that nothing left over from earlier work can help. The rows marked *final* were
run after the last change to any file other than this one and one paragraph of prose added to `PROTOCOL.md` (after which
`make check` was run once more in the tree, exit 0); before them the clean copy was brought to the state of the tree and the
copy was checked to differ in no file.

| Command | Where | Outcome |
|---|---|---|
| `python3 paper/analysis.py` and `python3 paper/analysis_numbers.py` | tree, *final* | both exit 0; they assert the counts of records, the completeness of every stage and that no record they read is a failed archive (the external stage reports failures instead of asserting; there were none) |
| `make check` (regenerates every file of `paper/generated/` and compares it with the one on disk) | tree, *final* | exit 0 |
| `make paper` (latexmk, both papers) | tree, *final* | exit 0; 17 and 23 pages; no overfull box, no undefined reference or citation in either log |
| `make` | clean copy, *final* | exit 0; `build/cm3` has the SHA-256 `8e4c9697…`, the same as the binary that made the records |
| `make check` | clean copy, *final* | exit 0 |
| `make paper` | clean copy, *final* | exit 0; 17 and 23 pages; the text of both PDFs (`pdftotext`) is identical to the tree's |
| `make -j2 test` (nine parts) | clean copy, *final* | exit 0, nine parts passed |
| `make test` | tree | exit 0, nine parts passed; run earlier in the day, before later changes to the text, to the analysis scripts and to how one test handles the output of a helper. The final run of the tests is the one in the clean copy |
| `sha256sum -c experiments/frozen/external.sha256` | tree | every file OK except `Makefile` (see issue 16) |
| `experiments/model_checks.py` | tree | wrote `results/numbers/model-checks.json`: the flaw of issue 4 (0.17 bits), the mass kept by the origins (0.78 to 2.4), the entropy of issue 1 |
| `pdfinfo`, and a search of both PDFs (metadata, and all streams uncompressed with `qpdf --qdf`) for a home directory, a user or host name and an e-mail address | tree, *final* text | author "Liam Giannini", title and keywords set; creator and producer are those of LaTeX; nothing personal found |
| `CITATION.cff` loaded as YAML | tree | parses; `cff-version`, `message`, `title` and `authors` present; two references of type `unpublished`. Not validated against the schema (no validator installed) |

*Pages looked at as images.* Every page of both PDFs as contact sheets of six pages (legible for layout, not for text): no clipped
table, no float over text, no page with a stray line. At reading size: formulas, pages 1, 11, 13 and 14; numbers, pages 9, 16, 17,
18 and 23, which hold the three tables set smaller than the text (tables 4 and 14 of numbers, table 9 of formulas), the table of the
external files and the timing table. All are legible; table 14, an appendix of 59 rows and 11 columns, is the smallest. The sheets
were made before the last change, which added one sentence on page 17 of numbers; that page was rendered and read again after it,
and the build log after the change has no overfull box and the same 23 pages.

Abstract lengths were counted on the text of the PDF: 245 words (formulas) and 248 (numbers).

*Not verified.* Nothing was built on a second machine or with a second compiler. The external files were downloaded once, and a
second download was not tried.

*A correction to this file, made after it was first committed.* It said here that `experiments/external.py fetch` checks a later
download against the recorded SHA-256. It does not: it writes a new manifest and compares nothing, so a reader who downloads again
could measure other bytes without being told. Several of the sixteen publishers update their files (rates, yields, earthquakes,
daily counts), and one address (`intel-lab`) is served over http only in the script. The script of the run is among the frozen
files and was left as it is. A separate check was added, [`experiments/verify_external.py`](experiments/verify_external.py): it
compares the tables of a download with [`results/external/manifest.json`](results/external/manifest.json) and fails with the names
of those that differ. A download that differs is a new measurement, not a reproduction.

*A defect in that check, found by the author and corrected.* As first written, the check passed when it could not compare: with
the manifest of the download missing or empty, or with a candidate that had no hash of the downloaded file in it, it skipped the
comparison and reported no difference. It now requires a matching SHA-256 wherever the record has one: for each of the 14
candidates whose downloaded file the record hashed, the manifest of the download must be there, be readable, name the candidate
and give the same hash, and a downloaded file that was kept must have it too; a record that is missing, empty or names no table
fails as well. [`tests/test_verify.py`](tests/test_verify.py), part of `make test`, makes up a small download and damages it in
twenty ways, each of which must fail with the name of what is wrong; the first version passed in six of them and stopped with an
error in four. On the files that were measured the corrected check finds no difference in the fifteen tables and fourteen hashes of
downloads. The two files read as streams (`higgs`, `year-prediction`) were never hashed as downloaded, so for them only the table
can be compared; that is a limit of the record and stays.

The 351 external archives and the 36 timing archives were made once each (the timing
sizes agree across three repeats); the older records were not made again in this review.

#### After the first commit: the corrections, and the checks run on them

The table above is the state of commit `89598e7`, where `make test` had nine parts. After it the check of downloads was added and
then corrected (above), the three items that the review had left to the author were settled (issues 15 and 20), and nothing else
was changed: no source of either paper, no generated file, no record and neither PDF differs from that commit. The limitation of
issue 4 is unchanged. These were run last, on 1 January 2027, after the last change to any file other than this one:

| Command | Where | Outcome |
|---|---|---|
| `make check` | tree | exit 0 |
| `git diff` of `paper/*.tex`, `paper/references.bib`, `paper/generated/` and `results/` against the commit | tree | no difference; both PDFs are byte for byte those of the commit |
| `make` | clean copy | exit 0; `build/cm3` has the SHA-256 `8e4c9697…` |
| `make check` | clean copy | exit 0 |
| `make paper`, after removing every product of an earlier build | clean copy | exit 0; 17 and 23 pages; no overfull box, no undefined reference or citation; the text of both PDFs (`pdftotext`) is identical to the committed ones |
| `make -j2 test` (ten parts) | clean copy | exit 0, ten parts passed |
| `python3 -I experiments/verify_external.py` on the files that were measured | tree | 15 tables and 14 downloaded files of the record, no difference |
| `sha256sum -c experiments/frozen/external.sha256` | tree | every file OK except `Makefile` (issue 16) |

So the PDFs in the repository are what the sources and the records give: the generated files are reproduced from the records
(`make check`), and a build from nothing gives the same text. The PDF files themselves are not reproducible byte for byte (they
carry the time of the build); the comparison is of their text.

### 19. The Wikipedia archives (minor)

The experiments on the four smallest archives of Wikipedia text are now Appendix A of the first paper, unchanged in content, with a
short pointer in the section on data without formulas. The pointer and the conclusion say what the result is (a null result for
four files, the tools available and five families of rules) and that it is not a statement about rules outside those families.
Two rows of `NEGATIVE-RESULTS.md` that pointed to section 7 for these experiments now point to Appendix A.

## C. Limits that remain after this review

1. One collection for the formulas (Rdatasets); two suites, fifteen outside files and two long tables for the number model.
2. The trimmed-column flaw (issue 4) is in every archive of the second paper.
3. The weights of the origins are heuristic (issue 5).
4. Formulas are accepted under xz; the cost of that on the rejected side is unknown (issue 10).
5. Everything except the two pre-registered comparisons and the primary comparison on the external tables is exploratory.
6. One machine and one compiler; archives are not portable between builds.
7. cmix was run on 256 KiB only, and not on the external tables; the LSTM of paq8px on 75 kB only.
8. No comparison with Corra (no public code) or with XWRT (not run).
9. paq8px was not run above 2 MiB on the external tables; at 16 MiB only CM3 was.
10. That the design of the external test came before its data rests on this machine alone: the hash file has the time 19:27:16,
    the first download 19:27:16 and the last 19:28, the manifest 19:28:58, and the run began after it. No commit and no outside
    timestamp precedes the run, because nothing of this review was committed until it was complete. A reader has the author's word and the protocol for
    it. For a later test the protocol entry and the hashes should be committed, or deposited, before the download.

## D. Novelty and readiness, paper by paper

### Formulas as Side Information

*What is established.* A search finds sparse nonlinear formulas in real tables and they make a context mixer's archives smaller:
8 to 9% over all held-out tables that were searched, about 11 to 12% where a formula is kept, mostly from exact formulas, with the
same size of effect in a stronger mixer that the author did not write. Hints are smaller than ranks on long tables in a
pre-registered test. The controls are unusually thorough for this literature.

*What is new.* Not the idea of functions between columns (Virtual, Corra, C3, Squish, SPARTAN), and not the device of a prediction
as a context (CALIC, LOCO-I, the image models of PAQ). New are the function class with exact decoding of printed precision, the
head-to-head comparison of ranks and hints under one mixer, and the finding that a number model inside the mixer takes over the
estimated formulas and leaves the exact ones. This is an incremental and honest contribution.

*Weakest points.* One collection biased towards computed columns. Acceptance by a proxy. The central comparison (hints against
ranks at 2 MiB) is a bounded null. The effect on long tables is not explained. The appendix on Wikipedia archives is a curiosity
beside the main line and a reviewer may ask to drop it.

*Readiness.* Ready as a preprint once the author has checked the items in part F. For a journal or a conference (a data compression
or database venue), a second collection of tables and acceptance by the mixer itself would be expected.

### Digits from Densities

*What is established.* One model, added to a mixer written by others and tested once with frozen code, makes its archives of 59
numeric tables 11.1% smaller, every table smaller, robust to grouping by source and to removing the tables that gain most; the same
model in a second mixer saves nine tenths as much; on fifteen files from other publishers the primary comparison holds again.

*What is new.* The conversion of a distribution over values into probabilities of the next decimal character of a text of variable
length and format, inside a general mixer, and lattices of origins learnt while a number is read. The nearest precedents are the
error histograms of the paq8px image model (binary digits of one byte), Squish (bisection of a cumulative distribution, in a
compressor built around it) and XWRT (a model for numbers inside a transform). The claim is narrow and, as far as the search went,
holds.

*Weakest points.* The mathematics is elementary and the implementation departs from it in one place (issue 4). Origins, the more
original half, carry a fifth of the gain, from few tables, and are not significant by source. Speed: the mixers it improves code
a few kilobytes per second, so the practical reach is archival only. Most analyses are repeated uses of the same 59 tables.

*Readiness.* Ready as a preprint once the author has checked the items in part F. It is the stronger of the two papers. For peer
review the flaw of issue 4 should be fixed and the primary comparison run again under a new protocol entry, and a reviewer will
probably ask for cmix or paq8px on files of tens of megabytes.

## E. Experiments worth doing before or during peer review

1. Fix the trimmed-zero flaw, freeze, and run the primary comparison of the second paper again on the 59 tables and the external
   fifteen; report both versions.
2. A formula search that accepts by the mixer's own archive, on the development tables only, to measure what acceptance by xz loses.
3. The formula search and the hints on a second collection of tables (for example the OpenML suites or the external files), with a
   protocol entry written first.
4. paq8px with the model at 16 to 100 MiB on the external tables (about three hours per archive at 16 MiB).
5. cmix, without and with the model, on the external tables at 256 KiB (a quarter of an hour and 12 GB each).
6. A randomised test of length: the same long tables cut at several lengths, hints against ranks, to separate length from kind of
   table.
7. A second machine and a second compiler: build without `-march=native` and without reordering of sums, measure the cost in speed
   and check that archives then decode across builds.
8. Origins learnt instead of listed, and a weight that keeps the mass.
9. A larger sample for timing on an idle machine, with a numeric codec (pcodec) and cmix in the same table.

## F. For the author to decide before the preprints are deposited

1. **Author name and ORCID.** Approved by the author on 1 January 2027; the ORCID has been verified by the author. The check for
   personal data that is run before every push allows the name.
2. **OpenML-CTR23 author list** (issue 15). Settled: the author compared the entry with the original PDF; the four authors stay.
3. **Zenodo.** Two records of type *Preprint*, each with its PDF; title, author and ORCID from the paper; licence CC BY 4.0; related
   identifier: the repository (and each record the other, as "is supplemented by" or "references"). After the DOIs exist: add them
   to `CITATION.cff`, to the README and to the two self-citations in `paper/references.bib`, and rebuild.
4. **Commit and push.** The changes of this review were committed to branch `plain` and pushed once the review was complete
   (`89598e7`), and the corrections described under issue 18 in a second commit, both on the author's go-ahead of 1 January 2027.
   No tag and no release were made, nothing was deposited and no DOI was assigned.
5. **`CITATION.cff`.** Validated by the author against the schema of version 1.2.0.
