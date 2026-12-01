# Report

The project began as an attempt to re-encode the Hutter-record archive, an almost random binary, into something shorter. Chapter 0 gives the theory needed to judge that; chapters 1–3 follow the attempt; chapters 4–6 follow what the project turned to: making data more compressible, and modelling the text itself. Read in order, or jump to the chapter you care about. Each chapter starts with its question and a one-paragraph
answer, then shows how the method works in pictures, a chart of the results, the tables behind it, and why it came out
that way.

| | Chapter | One-line answer |
|---|---|---|
| 0 | [The mission and the theory](0-mission-and-theory.md) | Shannon entropy, Kolmogorov complexity, MDL and why preprocessing can only expose structure, never create it. |
| 1 | [The record archive: can an almost random file be re-encoded?](1-record-archive.md) | Only its non-text parts: 73 kB (0.075%), nowhere near the 1% a prize needs. |
| 2 | [Can a file be regenerated from a short formula?](2-formulas.md) | No for files; between the columns of a table yes: a search for formulas made 191 unseen tables 10.1% smaller. |
| 3 | [Do automata and matrix factors expose hidden structure?](3-dynamics.md) | Only in data built that way. |
| 4 | [Preprocessing: making data more compressible](4-preprocessing.md) | Yes for tables and rasters. Against our context mixer, field splits mostly fade (and telling it the columns is better); page images as 8×8 tiles keep −42% to −50%, though DjVu stays smaller. |
| 5 | [Do specialised models beat the usual tools?](5-specialised.md) | Distance tables yes; page images are level with DjVu (a little ahead on the fax scan); photos and video no. |
| 6 | [Back to the source: compressing Wikipedia text](6-text.md) | 17.8 MB with our context mixer: better than paq8l, behind paq8px and cmix. |

Reference pages: [methods](methods.md) · [glossary](glossary.md) · [every idea tried](ideas.md) ·
[rerun summary](data/rerun-summary.md).

## How the report was made

- Every chart is drawn by [`make_figures.py`](make_figures.py) from the receipts in
  [`research/large-scale/results`](../research/large-scale/results) and the files in [`data/`](data).
- [`build_scoreboard.py`](build_scoreboard.py) pairs each input with our best archive and the best standard tool.
- The pictures of how each system works are drawn by [`make_schemas.py`](make_schemas.py) from real data cut by
  [`schema_data.py`](schema_data.py).
- Every chart and picture has a light and a dark version and switches with your GitHub theme.
