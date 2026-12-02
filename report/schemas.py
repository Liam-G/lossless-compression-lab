"""Alt texts of the picture schemas and the project pages they belong to (drawn by make_schemas.py)."""
import json
from pathlib import Path

from charts import picture

D = json.loads((Path(__file__).resolve().parent / "data/schemas.json").read_text())
M = D["mixer"]["bits"][D["mixer"]["show"]]
N = sum(round(r.get("note_delta", 0) + r.get("note_primes", 0), 1) for r in D["chain"]["steps"])
C = D["central"]

ALT = {
    "overview": "Three ways to make a file smaller. Find the formula: distances between places 77 percent smaller, a forest table 26 percent smaller with the sunlight formula, no gain on Wikipedia or the record archive. Make it longer first: enwik8.zip opened and packed with our compressor is 51 percent smaller, tables with their columns together 41 to 54 percent. Predict it better: 17.75 MB on Wikipedia, 53 percent smaller than xz on a table.",
    "hillshade": "A hillside lit by the sun and the illumination formula. Six rows of the forest table: real brightness values, what the formula predicts, and the small ranks stored instead, mostly 0. Bars: the whole table shrinks with xz, with the columns together, and on pieces never seen before with CM3.",
    "search": "Leaf measurements: the program found diameter = 1.128379 times the root of the area, compactness = perimeter squared over area and circularity = 12.56637 over compactness, so most cells become 0. Four steps: read every cell exactly, try formulas, shorten the numbers, keep only what pays. On 191 tables never seen before formulas were kept in 133 and the total is 10.1 percent smaller; controls without formulas: 2.7 percent smaller and 1.0 percent larger.",
    "units": "Birth weights in grams are split as 28.35 times q plus r; r is 0 for every baby, because they were weighed in ounces. The spectrum of the weights that occur has a peak at 28.35 grams. On 191 held-out tables such a hidden unit was found in 9, and in none of the same tables with noise added.",
    "enlarge": "Real bytes drawn as grey squares. A gzip file of 26,208 bytes looks like noise; opened up it is 65,536 bytes of visibly structured text; compressed again with xz it is 24,404 bytes plus a 1-byte recipe, 6.9 percent smaller, while xz directly on the gzip file gains nothing.",
    "recompress": "Three lines of Dickens split into the letters and copies a deflate stream stores. Below: enwik8.zip is decoded to its text plus a 148-byte recipe; zlib's choices are replayed on the text, so only the block ends are stored.",
    "lanes": "Six weather records with each field in its own colour, then the same bytes with all stations together, all dates together, and so on. As one long line the colours alternate before and are grouped after.",
    "columns": "The same weather records. To predict the next character the model looks at the field to the left and the same field one row above. Bars: telling the model the columns beats re-laying the bytes on three tables.",
    "mixer": "Predicting one bit of the letter t after 'coun': five small models give 35, 31, 32, 95 and 86 percent; the mixer weighs them and outputs 86.6 percent, so the bit costs 0.21 bits.",
    "pixels": "The same page bytes cut at the right width (text readable) and at a wrong width (sheared); three pixel neighbourhoods around the pixel to predict; and an earlier letter predicting the rest of a half-decoded one.",
    "tiles": "A piece of a page read row by row, where the pixel above is 216 bytes back, and the same piece read in 8 by 8 tiles, where inside a tile the pixel above is 1 byte back.",
    "glyphs": "A strip of a page with repeated letters outlined, the dictionary of shapes with how often each occurs, and the list of positions. 4,127 shapes on the page, 251 different ones.",
    "chain": "A 254-bit number shrinks by about 40 bits per division while the notes needed to undo the divisions grow by 44 bits per step, ending at 279 bits.",
    "factors": "A bit grid built from two small factors is rebuilt with no errors; the bits of 32 bytes of Wikipedia leave 47 errors, which take 172 of the 236 bits.",
    "automaton": "A grid with 4 ones spreads into a random-looking grid in 9 steps and is found again by running backwards. The same search on 8 bytes of Wikipedia only goes from 30 to 22 ones.",
    "landmarks": "A globe of 4,600 places with four landmarks. The distances to the landmarks fix every position, every other distance is predicted from the positions, and 77 percent of the errors are minus one, zero or one.",
}

PAGE = {"context-mixer": "mixer", "recompression": "recompress", "lattice-prediction": "lanes", "formula-search": "search", "shared-factors": "units", "glyph-residuals": "glyphs",
        "distance-geometry": "landmarks", "checkerboard-orbits": "automaton", "hierarchical-gf2": "factors"}


def show(name, prefix="figures"):
    return picture("how-" + name, ALT[name], prefix)


def check():
    """The numbers written in the alt texts are the ones in the data."""
    t = ALT
    for name, values in {"mixer": [f"{100 * M['mix']:.1f} percent", f"{M['cost']:.2f} bits", *(f"{100 * p:.0f}" for p in M["p"])],
                         "enlarge": [f"{C['gzip']:,}", f"{C['text']:,}", f"{C['xz_of_text']:,}"],
                         "chain": [f"{D['chain']['steps'][0]['bits']}-bit", f"{D['chain']['steps'][-1]['bits'] + round(N)} bits"],
                         "glyphs": [f"{D['glyphs']['components']:,}", str(D["glyphs"]["distinct"])],
                         "factors": [f"{D['gf2']['text']['ones']} errors"],
                         "recompress": [f"{D['deflate']['enwik8zip']['recipe_xz']}-byte"],
                         "search": [c["formula"].split("= ")[1].split("·")[0] for c in D["formula_search"]["columns"].values() if "·" in c["formula"]
                                    and c["formula"].split("= ")[1].split("·")[0][0].isdigit()],
                         "units": [f"{D['shared_factors']['rows'][0][1] and 28.35}"] + (["r is 0 for every baby"] if D["shared_factors"]["exact"] == 1 else ["?"]),
                         "landmarks": [f"{100 * D['landmarks']['within_1']:.0f} percent", f"{D['landmarks']['n']:,}"],
                         "automaton": [f"from {sum(r.count('1') for r in D['automaton']['block'])} to {sum(r.count('1') for r in D['automaton']['sparsest'])} ones"]}.items():
        for v in values:
            assert v in t[name], (name, v)


check()
