"""Alt texts of the picture schemas and the project pages they belong to (drawn by make_schemas.py)."""
from charts import picture

ALT = {
    "overview": "Three routes from one starting point. Describe it shorter (formulas, matrices, automata): no useful gain. Make it longer first (open up compressed files, store table columns together): 41 to 54 percent smaller. Predict it better (our compressor): 17.75 MB on Wikipedia, 43 percent smaller on a table.",
    "enlarge": "Real bytes drawn as grey squares. A gzip file of 26,208 bytes looks like noise; opened up it is 65,536 bytes of visibly structured text; compressed again with xz it is 24,404 bytes plus a 1-byte recipe, 6.9 percent smaller, while xz directly on the gzip file gains nothing.",
    "recompress": "Three lines of Dickens split into the letters and copies a deflate stream stores. Below: enwik8.zip is decoded to its text plus a 148-byte recipe; zlib's choices are replayed on the text, so only the block ends are stored.",
    "lanes": "Six weather records with each field in its own colour, then the same bytes with all stations together, all dates together, and so on. As one long line the colours alternate before and are grouped after.",
    "columns": "The same weather records. To predict the next character the model looks at the field to the left and the same field one row above. Bars: telling the model the columns beats re-laying the bytes on three tables.",
    "mixer": "Predicting one bit of the letter t after 'coun': five small models give 35, 31, 32, 95 and 86 percent; the mixer weighs them and outputs 86.6 percent, so the bit costs 0.21 bits.",
    "pixels": "The same page bytes cut at the right width (text readable) and at a wrong width (sheared); three pixel neighbourhoods around the pixel to predict; and an earlier letter predicting the rest of a half-decoded one.",
    "tiles": "A piece of a page read row by row, where the pixel above is 216 bytes back, and the same piece read in 8 by 8 tiles, where the pixel above is 1 byte back.",
    "glyphs": "A strip of a page with repeated letters outlined, the dictionary of shapes with how often each occurs, and the list of positions. 4,127 shapes on the page, 251 different ones.",
    "chain": "A 254-bit number shrinks by about 40 bits per division while the notes needed to undo the divisions grow by 44 bits per step, ending at 278 bits.",
    "factors": "A bit grid built from two small factors is rebuilt with no errors; the bits of 32 bytes of Wikipedia leave 47 errors, which cost as much as the data.",
    "automaton": "A grid with 4 ones spreads into a random-looking grid in 9 steps and is found again by running backwards. The same search on 8 bytes of Wikipedia only goes from 30 to 22 ones.",
    "landmarks": "A globe of 4,600 places with four landmarks. The distances to the landmarks fix every position, every other distance is predicted from the positions, and 94 percent of the errors are minus one, zero or one.",
}

PAGE = {"context-mixer": "mixer", "recompression": "recompress", "lattice-prediction": "lanes", "glyph-residuals": "glyphs",
        "distance-geometry": "landmarks", "checkerboard-orbits": "automaton", "hierarchical-gf2": "factors"}


def show(name, prefix="figures"):
    return picture("how-" + name, ALT[name], prefix)
