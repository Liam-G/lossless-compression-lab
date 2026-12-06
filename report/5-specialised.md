# 5 · Do models written for one kind of data beat the usual tools?

| | |
|---|---|
| **Target** | Rendered manuals, a fax page, distance tables, photos, video, software updates. |
| **Hypothesis** | A model written for one kind of data beats both general compressors and the domain standards (DjVu, JBIG, JPEG XL, H.264). |
| **Prediction from theory** | It wins when the model matches how the data was made (a page is fonts placed at positions; a distance table is computed from coordinates), not otherwise. |
| **Result** | Distance tables −77% vs xz. Glyph coding is about level with DjVu on rendered pages (−8.5% to +3.3% on five documents without dots, depending on how the pages are drawn); its −52% on Valgrind was mostly a [dot pattern](#correction-the-dots). The fax page is now −2% vs DjVu with [pixel contexts](#predicting-pixels-instead). Updates (+16% to +23%), photos (+2.3% to +19%) and video (+13% to +28%) lose, even with our transforms handed to a standard compressor (with our own coders: +53% to +87% and +46% to 2.1×). |

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/specialised-dark.svg"><img alt="Diverging bar chart. Smaller: distances between real places, 77 and 74 percent smaller than xz; Valgrind manual 52 percent smaller than DjVu, but only 4.2 percent with its dots erased; Ghostscript manual with its dots erased 6.9 percent; Graphviz library 8.5 percent; fax page with pixel contexts 2.2 percent; Graphviz guides 0.8 percent. Larger: NASM manual plus 3.0 percent vs DjVu; Mesa and NumPy updates plus 16 and 23 percent vs xz; video clips plus 13 to 28 percent vs H.264 lossless; photos plus 2.3 to 19 percent vs the best tool." src="figures/specialised-light.svg"></picture>

> **Correction, November 30, 2026.** Until this date the report called the four manuals *scanned*. They are PDF pages
> rendered to black and white with `pdftoppm` ([how](../research/large-scale/document_data.py)): no scanner noise, and the
> same letter is drawn with exactly the same pixels far more often than on paper. The sizes are unchanged, but the glyph
> results say nothing about real scans. The one real scan here is the fax page `ptt5`. On a synthetic noisy scan the glyph
> coder falls back to JBIG and is 25% larger than DjVu.

*Our specialised archive for each input (for the fax page, CM3 with pixel contexts; for photos and video, our transform followed by a standard tool, which is smaller than our own coder), relative to the best tool on the same bytes, including the domain standards.
Every archive decoded byte-exact; re-verified November 2026 except the per-file tools marked in the tables.*

## The two models that win, in pictures

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/how-glyphs-dark.svg"><img alt="A strip of a page with repeated letters outlined, the dictionary of shapes with how often each occurs, and the list of positions. 4,127 shapes on the page, 251 different ones." src="figures/how-glyphs-light.svg"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/how-landmarks-dark.svg"><img alt="A globe of 4,600 places with four landmarks. The distances to the landmarks fix every position, every other distance is predicted from the positions, and 77 percent of the errors are minus one, zero or one." src="figures/how-landmarks-light.svg"></picture>

The models that lose follow the usual recipes: photos go through a reversible colour transform and an integer wavelet,
video through motion vectors and a spatial predictor, and both code the exact leftover. Their transforms are
better than their own coders. Handed to a standard tool instead, the wavelet output then xz comes within 2.3% of
PPMd on Photo 1 (the best tool on that photo; lossless JPEG XL is larger there), and the motion residuals then PPMd within 13% of lossless H.264 on the best clip
([losing methods as preprocessors](4-preprocessing.md#every-losing-method-used-as-a-preprocessor)).


## Results

| Input | Kind | Ours | Best other tool | Difference |
|---|---|---:|---:|---:|
| Valgrind manual, 64 pages ([dots in grey boxes](#correction-the-dots)) | real | 394,104 | DjVu 828,622 | **−52.4%** |
| Graphviz library manual | real | 160,297 | DjVu 175,164 | **−8.5%** |
| Graphviz guides | real | 189,603 | DjVu 191,132 | **−0.8%** |
| NASM manual, 64 pages | real | 195,223 | DjVu 189,610 | +3.0% |
| Valgrind, the same pages, dots erased | real | 269,023 | DjVu 280,707 | **−4.2%** |
| Ghostscript manual, 40 pages, dots erased | real | 275,385 | DjVu 295,814 | **−6.9%** |
| Fax test page (ptt5), fax coder | real | 28,037 | DjVu 22,490 · JBIG 25,917 · Group 4 32,344 · xz 39,868 | +24.7% |
| Fax test page (ptt5), CM3 with pixel contexts | real | 22,001 | DjVu 22,490 (cmix, published: 21,883) | **−2.2%** |
| Distances between 4,600 real places | derived | 3,850,014 | xz -9e 16,711,344 | **−77.0%** |
| Great-circle angles between the same places | derived | 4,242,861 | xz -9e 16,371,240 | **−74.1%** |
| Random triangle of distances | control | 21,155,413 | zstd -19 21,155,900 | 0% (literal fallback) |
| Three photos, wavelet transform then xz or brotli | real | 0.40–25.2 MB | 0.38–21.1 MB (PPMd, bzip2 or JPEG XL; JPEG XL alone 0.41–21.1) | +2.3% to +19% (−11% to +19% vs lossless JPEG XL at its default effort 7; own coder +53% to +87%) |
| Three video clips, motion residuals then xz or PPMd | real | 0.68–3.02 MB | H.264 lossless 0.54–2.67 MB | +13% to +28% (own coder +46% to +106%) |
| NumPy release given the previous one | real | 10,201,056 | xz -9e 8,272,288 | +23.3% |
| Mesa release given the previous one | real | 18,718,222 | xz -9e 16,198,184 | +15.6% |

Per-input details: [glyph residuals](../research/glyph-residuals/README.md) ·
[distance geometry](../research/distance-geometry/README.md) · [shape context (fax)](../research/shape-context/README.md) ·
[reversible wavelets](../research/reversible-wavelets/README.md) · [motion residuals](../research/motion-residuals/README.md) ·
[reference patches](../research/arithmetic-references/README.md). Fax tools measured for this report:
[data/fax.json](data/fax.json).

### Correction: the dots

> **December 1, 2026.** The Valgrind pages have light grey boxes, which the renderer draws as a regular pattern of isolated
> dots (976,000 of them). DjVu's letter dictionary is not made for dots. With the isolated dots erased and the letters untouched, the
> same pages take 280,707 bytes with DjVu and 269,023 with our glyph coder: **−4.2%, not −52%**. The 40 Ghostscript pages: −60.7% with
> dots, −6.9% with the dots erased. Rendering the pages in grey instead gives −6.5% and +3.3%, because the letter edges change too. The Graphviz
> guides have some dots as well (76,000); the other two manuals fewer than 30 each. All sizes published before are right; the conclusion that the glyph model halves
> a manual was wrong. [Measurements](../research/context-mixer/README.md#the-dot-pattern).

## Predicting pixels instead

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/how-pixels-dark.svg"><img alt="The same page bytes cut at the right width (text readable) and at a wrong width (sheared); three pixel neighbourhoods around the pixel to predict; and an earlier letter predicting the rest of a half-decoded one." src="figures/how-pixels-light.svg"></picture>

Our context mixer can also be told the geometry of the page: each bit is predicted from the pixels around it, and the row
width is found from the bytes already decoded ([details and controls](../research/context-mixer/README.md#pixels-in-the-model-instead-of-tiles)).
Settings were frozen before the evaluation. (DjVu sizes here are 6 to 8 bytes below the first table: the archive stores shorter file
names. The glyph coder's fax size is its JBIG fallback.)

| Page images | CM3 told the pixels | Glyph coder | DjVu | JBIG | Pixels against DjVu |
|---|---:|---:|---:|---:|---:|
| Fax page ptt5 (a real scan) | **22,001** | 25,938 | 22,490 | 25,917 | **−2.2%** |
| Ghostscript manual, synthetic noisy scan | 1,174,880 | 1,466,332 | **1,171,948** | 1,467,167 | +0.3% |
| Graphviz library | 204,484 | **160,297** | 175,156 | 1,049,864 | +16.7% |
| NASM | 228,632 | 195,223 | **189,602** | 1,108,897 | +20.6% |
| Graphviz guides (partly tuned on) | 209,530 | **189,603** | 191,126 | 707,797 | +9.6% |
| Valgrind, with dots | **297,323** | 394,104 | 828,616 | 1,980,581 | −64.1% (dots) |
| Ghostscript manual, with dots | **306,237** | 375,852 | 955,517 | 1,210,768 | −68.0% (dots) |
| Valgrind, dots erased | 280,377 | **269,023** | 280,707 | 1,501,099 | −0.1% |
| Ghostscript manual, dots erased | 282,247 | **275,385** | 295,814 | 1,140,258 | −4.6% |

In short: where the same letter repeats exactly, a dictionary of letters wins; where it does not (the real scan), predicting
pixels wins or ties; dots belong to the pixel model. The obvious next step is both together.

## Why (interpretation)

- **Glyphs** work because a manual is printed from a few hundred letter shapes, so storing each shape once and
  then only positions is a genuinely better model of the page. DjVu's JB2 coder uses the same idea with one
  dictionary per band of about 14 pages (the largest DjVu allows); ours keeps one dictionary for the whole
  manual, which is our guess for why it wins where it does. A JBIG2 encoder with a whole-document dictionary was not available
  to test ([check](data/djvu-check.json)). The NASM manual has more varied shapes and DjVu wins.
- **Distance tables** win by a large margin because 21 MB of distances are really 4,600 points on a sphere.
  That is a property of how the table was *made* (computed from coordinates), not a general method: on a random
  triangle of the same size the codec stores the bytes literally.
- **Photos and video** lose because H.264 and JPEG XL are the product of decades of tuning on exactly this data,
  and our models are a few hundred lines each. On two photos even PPMd and bzip2 on the raw bytes beat both
  JPEG XL (lossless, default effort 7) and our transform.
- **Software updates** lose because xz with a large window already finds the long copies between versions, and
  our patch format pays for its own headers.

[← 4 · Preprocessing](4-preprocessing.md) · [Contents](README.md) · [6 · Text →](6-text.md)
