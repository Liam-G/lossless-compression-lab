# Formulas as side information for lossless table compression

Many columns of real tables were computed from other columns. This program finds the formulas by itself and uses them to compress the table without loss. It is the
code, the data records and the paper of one study: **[paper/main.pdf](paper/main.pdf)**.

<img alt="FIGALT" src="paper/generated/full-length.svg" width="760">

*FIGCAPTION*

## Findings

RESULTS

What failed, including every attempt to find formulas in text or in already compressed files, is in [NEGATIVE-RESULTS.md](NEGATIVE-RESULTS.md).

## Use

Linux, Python 3.10 or later with NumPy, and a C++20 compiler.

```sh
make                                            # builds build/cm3, the context mixer
python3 -m tabhints encode table.csv table.hn1  # searches formulas, keeps the smallest archive
python3 -m tabhints decode table.hn1 back.csv
python3 -m tabhints.formulas show table.csv     # only prints the formulas it finds
```

This is research code: the search takes about a minute per table, the mixer is slow in both directions, and an archive must be decoded with the same binary on
the same type of processor.

## Reproduce

```sh
make test     # round trips, planted formulas, controls (a few minutes)
make check    # recomputes every number and table of the paper from results/ and compares
make paper    # figures and PDF (needs SciPy, Matplotlib, LaTeX)
```

To run the experiments again, download the tables and follow the header of each script:

```sh
python3 -m experiments.population CSVDIR population.json    # downloads Rdatasets at the pinned commit
python3 -m experiments.formulas search CSVDIR held-out formulas.jsonl 4
python3 -m experiments.hints CSVDIR formulas.jsonl hints.jsonl 4
```

| Folder | Content |
|---|---|
| [`tabhints/`](tabhints) | the method: formula search, ranks, hints, recurrences |
| [`cm3/`](cm3) | the context mixer, 765 lines of C++ |
| [`experiments/`](experiments) | one script per experiment, and the analysis scripts frozen before the held-out runs |
| [`results/`](results) | the records those scripts wrote |
| [`paper/`](paper) | LaTeX source, and `analysis.py`, which makes every number, table and figure |
| [`PROTOCOL.md`](PROTOCOL.md) | what was fixed before each run, and how often the held-out tables were used |

## Limits

There is no comparison with paq8px, cmix, Squish or Virtual on these tables. The tables come from one collection, made for teaching, where computed columns are common.
The held-out tables were used five times. Finding relations between columns for compression is not new; the paper cites the earlier systems and says what differs.

## History and licence

This branch replaces a much larger research notebook, which stays at commit
[`b540cff`](https://github.com/Liam-G/lossless-compression-lab/tree/b540cff). Code is under the [MIT licence](LICENSE); text, figures and records under
[CC BY 4.0](LICENSE-CC-BY-4.0.txt). The data tables belong to their owners and are not included.
