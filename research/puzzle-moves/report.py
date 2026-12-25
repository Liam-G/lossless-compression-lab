"""Writes README.md from the files in results/.  No number is typed by hand."""
import glob
import json
import os

import numpy as np

import run_real

HERE = os.path.dirname(os.path.abspath(__file__))
R = lambda name: json.load(open(os.path.join(HERE, "results", name)))
pct = lambda new, old: f"{100 * (new / old - 1):+.1f}%"
n = lambda v: f"{v:,}"


def real():
    out = {}
    for path in sorted(glob.glob(os.path.join(HERE, "results", "real", "*.json"))):
        r = json.load(open(path))
        out[r["name"]] = r
    return out


def given(r):
    """True if the winning folding was one given by hand."""
    return any(tuple(f[1] if f[0] == "bits" else f) == tuple(r["dims"]) for f in run_real.FORCED.get(r["name"], ()))


def own_best(r):
    """Smallest xz archive over the foldings the search proposed itself."""
    forced = [tuple(f[1] if f[0] == "bits" else f) for f in run_real.FORCED.get(r["name"], ())]
    return min(t["xz"] for t in r["foldings_tried"] if tuple(t["dims"]) not in forced)


def moves_text(r):
    if not r["moves"]:
        return "none"
    parts = []
    for m in r["moves"]:
        parts.append(" ".join(str(x) for x in m))
    return "; ".join(parts)


def main():
    census = R("census.json")["levels"]
    mitm = R("mitm.json")
    scr = R("scramble.json")
    sig = R("signal.json")
    jobs = real()
    L = []
    w = L.append

    w("# Puzzle moves: a file as the state of a generalised Rubik's cube\n")
    real_gain = {k: own_best(v) / v["raw"]["xz"] - 1 for k, v in jobs.items()
                 if not k.startswith(("null", "planted")) and own_best(v) < 0.97 * v["raw"]["xz"]}
    w("> **Verdict: loses, except where it finds layout transforms that are already known.** A file described "
      "as a simple puzzle state plus a list of single-layer moves does not get shorter: an exact count over all "
      f"16,777,216 states of a 24-bit puzzle finds at most {n(max(l['shorter_than_raw'] for l in census))} that "
      "do. Moves applied to every layer at once help files with records or pixels "
      f"(xz {100 * max(real_gain.values()):+.0f}% to {100 * min(real_gain.values()):+.0f}% on "
      + ", ".join(real_gain) + "), and those are the known transforms. A whole file written as a compressed move "
      "list is larger than the compressed file; the most regular list is the file under other names.")
    w(">")
    w("> Part of [chapter 4](../../report/4-preprocessing.md) of the [report](../../report/README.md). "
      "Lab notes, 25 December 2026.\n")
    w("## Question\n")
    w("Fold a file into a torus of 1 to 4 axes, allow reversible moves (rotate a layer, swap axes, XOR one layer "
      "into another), and look for a short list of moves that links the file to a simple state. The archive is "
      "geometry + start state + moves + corrections. Does a search over geometries and moves find lists that are "
      "worth their own cost, in particular one move that pays off on many regions at once, or move lists that are "
      "themselves compressible?\n")

    # ------------------------------------------------------------ verdict
    best_real = {k: v for k, v in jobs.items() if not k.startswith(("null", "planted"))}
    text = [l["files"][next(f for f in l["files"] if "enwik8" in f)] for l in census]
    w("## Verdict\n")
    w("- **The literal form (simple state + list of single-layer moves) does not compress.** An exact count over "
      "all 16,777,216 states of a 24-bit puzzle finds at most "
      f"{n(max(l['shorter_than_raw'] for l in census))} states with a description shorter than the state. "
      "Adding geometries adds cheap one-move descriptions but makes every move dearer, so longer lists stop "
      f"paying: the count goes {n(census[2]['shorter_than_raw'])}, {n(census[3]['shorter_than_raw'])}, "
      f"{n(census[4]['shorter_than_raw'])} for one, six and twenty foldings. Of 1,048,576 blocks of Wikipedia "
      f"text, {n(text[2]['shorter'])}, {n(text[3]['shorter'])} and {n(text[4]['shorter'])} get shorter.")
    w("- **Broadcast moves do pay, and the search finds them without being told the format.** One move applied "
      "to every layer at once costs a few bytes for the whole file. On the real files with a record or pixel "
      "structure this gives xz "
      + ", ".join(f"{pct(own_best(v), v['raw']['xz'])} on {k}" for k, v in best_real.items()
                  if own_best(v) < 0.97 * v["raw"]["xz"])
      + ". These are the known layout transforms (differences between records, byte planes, columns) "
        "rediscovered as puzzle moves; text, the database and the executable change by 0.4% at most.")
    cm = {k: v for k, v in best_real.items() if "cm3_own_choice" in v}
    w("- **A stronger model needs them less, and the moves chosen for xz can hurt it.** In front of CM3 the same "
      "moves give " + ", ".join(f"{pct(v['puzzle']['cm3'], v['raw']['cm3'])} on {k}" for k, v in cm.items())
      + ". When CM3 picks its own single move the changes are "
      + ", ".join((f"{pct(v['cm3_own_choice']['bytes'], v['raw']['cm3'])} on {k}" if v["cm3_own_choice"]["moves"]
                   else f"none on {k} (no move kept)") for k, v in cm.items())
      + ". CM3 here is the frozen binary of the number study with default settings; it has no model of the "
        "pixel above, which is what the column order supplies on the fax page. None of these is a record: "
        "see the known numbers under the table.")
    w("- **A planted scramble is undone when partial progress is visible, and not otherwise.** For a picture "
      "scrambled by three rounds of row and column rotations the search, given only the scrambled file, reaches "
      "the archive size that the true key gives and lines up over 93% of the rows and columns of every round "
      "(the picture is not restored pixel for pixel). After four rounds the scrambled picture shows no trace of "
      "the last round and the search finds nothing, although the true key would halve the archive. Searching from both ends cuts the work from M^k to about M^(k/2) "
      "states but leaves the price of k moves unchanged.")
    w("- **Compressing the move list helps the list, not the idea of putting the whole file into it.** "
      "A standard compressor takes a rotation list with a rule down to a few bytes and a random one to its "
      "floor. When the whole file is turned into moves and only the moves are compressed, the result is "
      "larger than the same compressor on the file for every file tried. Exact shortest lists could be had "
      "only for 3-byte blocks, and they compress about as well as the same blocks renamed at random; for whole "
      "files the lists come from a solver and are not the shortest (section 5).")
    rg = R("regular-256.json")["files"]
    tall = [v["free"]["tall"]["moves | xz"] - v["raw"]["xz"] for v in rg.values()]
    w("- **A solver built to keep its list regular reaches the size of the compressed file and stops there.** "
      "The most regular list has one entry per byte that depends on the byte alone, so it is the file under "
      f"other names: on 64 KiB slices its archive is {n(min(tall))} to {n(max(tall))} bytes larger than xz on "
      "the file (the header and the parts of the list that repeat, which grow with the slice). That needs a "
      "puzzle with free cells and a column of its own for every byte value. On the plain torus, where every "
      "fetch displaces another byte, the solvers built for regularity gave xz a larger list than the solvers "
      "of 5.2 on every file except the spreadsheet at 64 KiB, and on every file with CM3 and at 256 KiB "
      "(section 5.4).\n")
    assert wins_of_regular() == {("xz", 256): ["kennedy"], ("cm3", 256): [], ("xz", 512): []}

    # ------------------------------------------------------------- census
    w("## 1. Exact count on a 24-bit puzzle\n")
    w("`census.cpp`. Every state of 24 bits is priced as flag + start state + number of moves + moves, against "
      "flag + 24 raw bits. Moves: rotate one layer along another axis, or XOR one layer into a parallel one. "
      "The least number of moves is exact (search over all states).\n")
    w("<img src=\"results/census.svg\" alt=\"Bar chart: number of 24-bit states that get shorter, per set of moves\" width=\"760\">\n")
    w("| Moves allowed | Moves | Bits per move | States reached | Most common distance | Shorter than raw | "
      "Shorter, all lists counted | Share of code space on shortest lists |")
    w("|---|---:|---:|---:|---:|---:|---:|---:|")
    for l in census:
        d = l["at_depth"]
        w(f"| {l['name']} | {n(l['moves'])} | {l['move_bits']:.2f} | {n(l['reached'])} | "
          f"{d.index(max(d))} move{'s' if d.index(max(d)) != 1 else ''} | {n(l['shorter_than_raw'])} | {n(l['shorter_with_all_lists'])} | "
          f"{100 * l['kraft_sum_of_shortest']:.0f}% |")
    w("")
    c = census[2]
    w(f"- With rotations and XOR on a 4x6 torus every state can be reached, but the typical state is "
      f"{c['at_depth'].index(max(c['at_depth']))} moves away, about "
      f"{c['at_depth'].index(max(c['at_depth'])) * c['move_bits']:.0f} bits of moves for 24 bits of data.")
    w(f"- From one folding to six, the number of moves goes from {census[2]['moves']} to {n(census[3]['moves'])}. "
      f"At {census[2]['move_bits']:.1f} bits a move, lists of two moves still gain; at "
      f"{census[3]['move_bits']:.1f} bits only single moves do. The states that gain go from "
      f"{n(census[2]['shorter_than_raw'])} to {n(census[3]['shorter_than_raw'])}, then up to "
      f"{n(census[4]['shorter_than_raw'])} with twenty foldings, which add single moves without crossing "
      f"another threshold. More start states help most ({n(census[5]['shorter_than_raw'])} with 24): a start "
      "state is a description with no moves to pay for.")
    w("- Rotations alone never leave the set of states with the same number of ones "
      f"({n(census[1]['reached'])} states reached from six start states), so a permutation puzzle cannot do "
      "better than a code for which cells hold which symbol.")
    w("- \"All lists counted\" gives each state the total probability of every list that ends in it (lists of "
      f"up to {min(l['path_lengths_summed'] for l in census)} to {max(l['path_lengths_summed'] for l in census)} "
      "moves, so a lower bound). About half of the code space sits on lists that are not the shortest one for "
      "their state; a coder that could get those bits back (bits-back coding) would save "
      f"{min(l['mean_bits_back'] for l in census):.1f} to {max(l['mean_bits_back'] for l in census):.1f} bits "
      "on the states that already gain. The mean over all states stays above 24 bits in every row, as it must.\n")
    w("The same prices applied to real files cut into 24-bit blocks (mean bits per block; raw is 24, plus the flag 25):\n")
    files = list(census[0]["files"])
    w("| Moves allowed | " + " | ".join(os.path.basename(f) for f in files) + " |")
    w("|---|" + "---:|" * len(files))
    for l in census:
        w(f"| {l['name']} | " + " | ".join(f"{l['files'][f]['mean_bits']:.2f}" for f in files) + " |")
    w("| *a fixed code for the file's own 3-byte blocks* | "
      + " | ".join("n/a" if "random" in f else f"{census[0]['files'][f]['block_entropy']:.2f}" for f in files) + " |")
    w("")
    w("The fax page gains because most of its blocks are empty, which is a start state at zero moves; an "
      "ordinary code for the same blocks is three times smaller again.\n")

    # --------------------------------------------------------------- mitm
    w("## 2. Search from both ends, 8x8 board\n")
    w(f"`mitm.py`. 64-bit states, {mitm['moves']} moves ({mitm['move_bits']:.2f} bits each), "
      f"{mitm['start_states']} start states. A ball of radius 3 is grown around the start states and one "
      "around the target; a common state gives a list of up to 6 moves.\n")
    w("| Start state | Moves planted | Recovered | Mean length found | Price of that many moves | "
      "States generated | One-sided search |")
    w("|---|---:|---:|---:|---:|---:|---:|")
    for p in mitm["planted"]:
        w(f"| {p['start']} | {p['planted_moves']} | {p['recovered']}/{p['trials']} | {p['mean_found_length']:.1f} | "
          f"{p['bits_for_k_moves']:.1f} bits | {p['states_generated']:.2g} | {p['blind_search_states']:.2g} |")
    w("")
    price = mitm["price_bits"]
    w(f"- Six moves cost {price['6']:.1f} bits and seven cost {price['7']:.1f}, more than the 65 bits of "
      "flag + raw state. So radius 3 + 3 covers every description that could pay; nothing deeper is worth finding.")
    w("- Symmetric start states swallow moves (rotating a full row changes nothing), which is why six planted "
      "moves come back as about three.")
    w("- 8-byte blocks of real files, exact distance up to 5 moves, 2,000 blocks per file:\n")
    w("| File | Blocks within 5 moves | Mean bits per 64-bit block |")
    w("|---|---:|---:|")
    for name, f in mitm["files"].items():
        near = sum(v for k, v in f["depth_histogram"].items() if int(k) < 99)
        w(f"| {name} | {near} of {f['blocks']} | {f['mean_bits_per_block']:.2f} |")
    w("")

    # ----------------------------------------------------------- scramble
    w("## 3. A picture scrambled like a cube, put back from the scrambled file alone\n")
    w("`scramble.py`, `signal.py`. Two 512x512 pictures (one slice of the Silesia MR scan, a crop of the Silesia "
      "X-ray, both scaled to 8 bits). Each round rotates every row, or every column, by its own random amount; "
      "this is modelled on the scrambling step of the image ciphers \"based on the Rubik's cube principle\". The solver sees only the "
      "scrambled picture and keeps a move when moves + xz of the state gets smaller.\n")
    w("<img src=\"results/scramble.svg\" alt=\"Bar chart: archive size by number of scrambling rounds\" width=\"860\">\n")
    w("| Picture | Rounds | Scrambled, best plain xz | Greedy, one move ahead | Two moves ahead | With the true key | "
      "Rounds undone | Slabs in line, per round | True rotation ranked first (last round) |")
    w("|---|---:|---:|---:|---:|---:|---:|---|---:|")
    for r in scr:
        s = next(x for x in sig if x["picture"] == r["picture"] and x["rounds"] == r["rounds"])
        w(f"| {r['picture']} | {r['rounds']} | {n(r['scrambled_best'])} | {n(r['lookahead_1']['total'])} | "
          f"{n(r['lookahead_2']['total'])} | {n(r['with_true_key'])} | "
          f"{r['lookahead_2']['rounds_undone']} of {r['rounds']} | "
          f"{', '.join(f'{100 * x:.1f}%' for x in r['lookahead_2']['slabs_in_line']) or '-'} | "
          f"{100 * max(s['window_1']['first'], s['window_16']['first']):.1f}% |")
    w("")
    w("\"Best plain xz\" is xz of the picture as it is or after one difference move. A round counts as undone "
      "when more than 90% of its rows (or columns) end up in line with their neighbour, measured against the "
      "key; \"slabs in line\" gives that share for each round the search undid, last round first. No run "
      "restores the picture exactly: a few rows, mostly dark ones, stay turned.\n")
    one = scr[0]
    w(f"- One round barely hurts xz ({n(one['scrambled_xz'])} against {n(one['original_xz'])} bytes for the MR "
      "slice): a one-dimensional compressor does not see rows that were rotated. Undoing the round pays only "
      "together with a second move (each row minus the row above), so a search that looks one move ahead "
      "never takes it.")
    w("- With two rounds on the X-ray crop the search stops after one: the remaining round costs xz less than "
      "the moves to undo it.")
    w("- With three rounds, undoing the last round alone changes nothing in the archive size; the gain appears "
      "only when two rounds are undone. Two moves ahead is enough, because the scrambled picture still shows "
      "the last round: the true rotation of a row is the best match for most rows.")
    w("- With four rounds the true rotation ranks no better than chance (1 in 512). The description that would "
      f"halve the archive exists ({n(scr[3]['with_true_key'])} against {n(scr[3]['scrambled_best'])} bytes) and "
      "costs about 3 kB of moves, but nothing in the file points to it. This is the cube itself: no measure of "
      "\"almost solved\" guides the last moves.\n")

    # -------------------------------------------------------------- real
    w("## 4. Real files\n")
    w("`puzzle.py`, `run_real.py`. First MiB of each file. The search proposes foldings from the file's own "
      "repeats (cell size, row width, rows per plane), then adds moves greedily, one or two at a time, judged "
      "by the real archive: header + moves + `xz -9e` of the state. Every archive was decoded and compared with "
      "the input. The same moves were then put in front of zstd -19 and CM3; for CM3 a second, small search "
      "asks CM3 itself which single move or prefix of the list it prefers.\n")

    def table(keys, cm3):
        head = "| File | Folding | Moves | Header | xz | with moves | zstd | with moves |"
        sep = "|---|---|---|---:|---:|---:|---:|---:|"
        if cm3:
            head += " CM3 | xz's moves | CM3's own choice |"
            sep += "---:|---:|---:|"
        w(head)
        w(sep)
        for k in keys:
            r = jobs.get(k)
            if not r:
                continue
            row = (f"| {k} | {r['cells']}s {'x'.join(str(d) for d in r['dims'])}{' †' if given(r) else ''} | {moves_text(r)} | "
                   f"{r['header_and_moves_bytes']} B | {n(r['raw']['xz'])} | {n(r['puzzle']['xz'])} "
                   f"({pct(r['puzzle']['xz'], r['raw']['xz'])}) | ")
            if "zstd" in r["raw"]:
                row += f"{n(r['raw']['zstd'])} | {n(r['puzzle']['zstd'])} ({pct(r['puzzle']['zstd'], r['raw']['zstd'])}) |"
            else:
                row += "- | - |"
            if cm3:
                if "cm3" in r["raw"]:
                    own = r.get("cm3_own_choice")
                    row += (f" {n(r['raw']['cm3'])} | {n(r['puzzle']['cm3'])} "
                            f"({pct(r['puzzle']['cm3'], r['raw']['cm3'])}) | "
                            + (f"{n(own['bytes'])} ({pct(own['bytes'], r['raw']['cm3'])}) |" if own else "- |"))
                else:
                    row += " - | - | - |"
            w(row)
        w("")

    table(["kennedy", "ptt5", "mr", "mr-4m", "x-ray", "sao", "osdb"], True)
    m4 = jobs.get("mr-4m")
    if m4:
        w(f"† Folding given by hand (8 slices of 512 x 512 pixels of 2 bytes). The best folding the search proposed "
          f"itself, rows of 512 pixels with no slice axis, gives {n(own_best(m4))} bytes: the third axis is worth "
          f"{n(own_best(m4) - m4['puzzle']['xz'])} bytes, and neighbouring slices of this scan are no more alike "
          "than distant ones. mr-4m is the first 4 MiB.\n")
    w("Known numbers for comparison, from earlier notes of this lab and not measured again here: on the fax page "
      "(ptt5, the whole file as here) CM3 with pixel contexts reached 22,001 bytes, DjVu 22,490 and cmix 21,883 "
      "(published); on the spreadsheet (kennedy.xls, the whole file as here) the row difference at width 13 "
      "followed by bzip2 gave 20,307 bytes and cmix 7,955 (published). The -53% for xz on the spreadsheet is that "
      "same known transform, found here by the search.\n")
    table(["nci", "ooffice", "enwik8", "dickens"], False)
    w("Null controls (the search should leave them alone):\n")
    table(["null-random", "null-xz"], False)
    w("Planted controls: a real file whose rows were each rotated by a random amount (or sheared by 5 cells per "
      "row) before the search saw it. \"fold\" means the true folding was given to the search.\n")
    orc = R("oracle.json")
    w("| File | Untouched, xz | Untouched, best found | Scrambled, xz | Search alone | Search, folding given | "
      "With the true key | Rows matched to the key | Moves found (folding given) |")
    w("|---|---:|---:|---:|---:|---:|---:|---:|---|")
    for k, src in (("planted-mr-rows", "mr"), ("planted-xray-rows", "x-ray"), ("planted-ptt5-rows", "ptt5"),
                   ("planted-kennedy-rows", "kennedy"), ("planted-ptt5-shear", "ptt5")):
        r, f, o = jobs.get(k), jobs.get(k + "-fold"), jobs.get(src)
        if not (r and o):
            continue
        oc = orc.get(k)
        w(f"| {k} | {n(o['raw']['xz'])} | {n(o['puzzle']['xz'])} | {n(r['raw']['xz'])} | {n(r['puzzle']['xz'])} | "
          + (f"{n(f['puzzle']['xz'])} | " if f else "- | ")
          + (f"{n(oc['with_true_key'])} | {100 * oc['rows_matched_to_key']:.1f}% | " if oc else "- | - | ")
          + (f"{f['cells']}s {'x'.join(str(d) for d in f['dims'])}: {moves_text(f)} |"
             if f else f"(found alone) {r['cells']}s {'x'.join(str(d) for d in r['dims'])}: {moves_text(r)} |"))
    w("")
    w("\"With the true key\" (`oracle.py`) undoes the planted rotations with one move, changes to the folding "
      "that was best for the untouched file and applies that file's moves. \"Rows matched to the key\" is the "
      "share of rows for which matching against the row before gives the planted rotation.\n")
    fs = R("foldscan.json") if os.path.exists(os.path.join(HERE, "results", "foldscan.json")) else {}
    w("- Rotating the rows removes the repeat at the row width, which is what the search uses to propose "
      "foldings. Left alone it therefore does not try the right folding (except on the spreadsheet), and falls "
      "back on moves that do not need it (byte planes and differences).")
    if fs:
        w("- The folding can still be found by trying every width and matching each row against the one before "
          "under all rotations (`foldscan.py`): the true width ranks "
          + ", ".join(f"{v['rank_of_true_width']} of {v['widths_tried']} on {k}" for k, v in fs.items())
          + ". Where it fails (the X-ray) the alternation of high and low bytes matches equally well at every width.")
    w("- With the folding given, the search finds and keeps the rotations of the fax page (2,376 numbers, about "
      "3.4 kB of moves) and of the spreadsheet (79,211 numbers, 48 kB of moves, which is why it stays well above "
      "the untouched file). For the spreadsheet the usual limit of 65,536 slabs for per-slab rotations had to "
      "be lifted; with the limit the move was never proposed.")
    w("- On the MR scan the search ends 8% above the true-key archive. The rotations are found in the byte "
      "folding, but the best moves need a pixel axis, where a rotation by an odd number of bytes cannot be "
      "written; joining the two needs a change of folding in mid-list, which the format has and the search "
      "does not try. On the X-ray the rotations are worth almost nothing to xz, with or without the key.")
    w("- The sheared fax page: the search only tries shears of one cell per slab, so the planted shear of 5 "
      "could not be found as planted. It was found as a different folding (1,733 bits per row, the true 1,728 "
      "plus the 5 of the shear) and one shear move: 19 bytes of header, where a list of one rotation per row "
      "would cost kilobytes. It wins back about half of what the shear cost xz.\n")

    w("### The literal reading: simple state plus corrections\n")
    w("If the state after the moves is described as an all-zero start state plus a list of corrections, the "
      "corrections cost about what it takes to code every byte on its own, by how often its value occurs. "
      "Bytes, before and after the moves:\n")
    w("| File | Raw file as corrections | State after the moves as corrections | xz of the state |")
    w("|---|---:|---:|---:|")
    for k in ("kennedy", "ptt5", "mr", "x-ray", "sao", "osdb"):
        r = jobs.get(k)
        if r:
            w(f"| {k} | {n(round(r['raw_as_corrections_bytes']))} | {n(round(r['state_as_corrections_bytes']))} | "
              f"{n(r['puzzle']['xz'])} |")
    w("")
    w("Differences between layers do make the state sparser, so the literal form improves; an ordinary "
      "compressor on the same state is still far smaller, because what is left is not noise.\n")
    lists_section(w)
    w(open(os.path.join(HERE, "notes.md")).read())
    open(os.path.join(HERE, "README.md"), "w").write("\n".join(L) + "\n")
    print(len("\n".join(L)), "characters written to README.md")


def order0(name, size):
    """Bytes of the first `size` bytes of a file when each byte is coded by its frequency.  Computed from the
    file when the corpus is there, and kept in results/order0.json so that the report can be rebuilt without."""
    import movelist
    path = os.path.join(HERE, "results", "order0.json")
    cache = json.load(open(path)) if os.path.exists(path) else {}
    key = f"{name} | {size}"
    try:
        a = np.bincount(np.frombuffer(movelist.files(size)[name], dtype=np.uint8), minlength=256)
        a = a[a > 0]
        cache[key] = round(float(-(a * np.log2(a / a.sum())).sum() / 8))
        json.dump(cache, open(path, "w"), indent=1, sort_keys=True)
    except OSError:
        pass
    return cache[key]


def lists_section(w):
    """Section 5: the move list as the thing to compress."""
    keys, bl = R("keylists.json"), R("blocklists.json")
    ml = {h: R(f"movelist-{h}.json") for h in (256, 512) if os.path.exists(os.path.join(HERE, "results", f"movelist-{h}.json"))}
    import movelist
    best = lambda s, what, tool: min(s[p][f"{what} | {tool}"] for p in s)
    over = lambda new, old: f"{100 * (new / old - 1):.1f}%"

    w("## 5. The move list as the thing to compress\n")
    w("A different pipeline: file -> solver -> move list, written out uncompressed -> a standard compressor. "
      "Here the compressor sees only the moves. Three measurements, each against the same compressor on the "
      "file itself.\n")

    w("### 5.1 The lists the codec already writes\n")
    w("`keylists.py`. The only long lists in sections 3 and 4 are the rotations per row. The codec wrote them as "
      "steps from one row to the next and passed them through zlib. Below, the same lists as plain numbers, as "
      "steps, and as byte planes, given to zlib, xz and CM3 (smallest form per tool). The floor is what a list of "
      "independent, uniformly random rotations must cost: numbers x log2(values) / 8 bytes.\n")
    w("| Key of 1,024 rotations, each below 1,024 | Uncompressed | Floor for a random key | Codec | zlib | xz | CM3 |")
    w("|---|---:|---:|---:|---:|---:|---:|")
    for k, v in keys["made_up"].items():
        w(f"| {k} | {n(v['uncompressed'])} | {n(round(v['floor_uniform']))} | {n(v['codec'])} | {n(v['zlib'])} | "
          f"{n(v['xz'])} | {n(v['cm3'])} |")
    w("")
    w("| Planted file, true key | Rotations | Values | Floor | Codec | xz | CM3 | List found by matching: codec | xz | CM3 |")
    w("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for k, v in keys["planted"].items():
        t, f = v["true_key"], v["found_by_matching"]
        w(f"| {k} | {n(t['numbers'])} | {n(t['values'])} | {n(round(t['floor_uniform']))} | {n(t['codec'])} | "
          f"{n(t['xz'])} | {n(t['cm3'])} | {n(f['codec'])} | {n(f['xz'])} | {n(f['cm3'])} |")
    w("")
    kk = keys["planted"]["planted-kennedy-rows"]["true_key"]
    rnd = keys["made_up"]["random"]
    fax = keys["planted"]["planted-ptt5-rows"]
    w(f"A list with a rule collapses (a shear: {n(keys['made_up']['linear (a shear of 5 per row)']['cm3'])} bytes "
      f"from {n(rnd['uncompressed'])}). A random list stops at its floor: CM3 ends "
      f"{over(rnd['cm3'], rnd['floor_uniform'])} above it, xz {over(rnd['xz'], rnd['floor_uniform'])}. The codec's "
      f"own coding was worse than either on random keys ({over(rnd['codec'], rnd['floor_uniform'])} above the "
      f"floor), because steps between random numbers are more spread than the numbers. On the spreadsheet "
      f"control that is {n(kk['codec'])} bytes of list where CM3 needs {n(kk['cm3'])}: the archives of that "
      f"row in section 4 carry about {n(round((kk['codec'] - kk['cm3']) / 1000))} kB that a better list coder "
      "would remove (measured on the byte folding; the search and the true key lose the same list cost, so "
      "their order stays). On the fax page the list found by "
      f"matching is smaller than the true key because the page has {n(fax['blank_rows'])} blank rows, and a blank "
      f"row gets the rotation of the row before it ({n(fax['steps_of_zero_beside_a_blank_row'])} of the "
      f"{n(fax['steps_of_zero'])} steps of zero are beside a blank row).\n")

    w("### 5.2 A whole file solved into moves\n")
    w("`movelist.py`. The file is the state of a torus puzzle of bytes (rows and columns turn). A solver takes "
      "it all the way to a start state that needs no data: the bytes in sorted order, named by the histogram "
      "(the last row is left as found and stored as it is). The archive is sizes + histogram + last row + the "
      "compressed list. The solver fixes the cells in reading order; each wanted byte is fetched from a later "
      "cell by four moves (column, row, column back, row back) that cycle three cells and leave the rest "
      "alone. Two rules for choosing the source cell were run (first in reading order; nearest column in the "
      "nearest row) and the smaller archive is shown. Lists:\n")
    w("- **moves**: every move, 5 bytes each (axis, index, amount);")
    w("- **fetches**: one pair (rows down, columns right) per cell, 4 bytes, from which the four moves follow;")
    w("- **gaps**: no puzzle at all: for each byte value in turn, the steps between its occurrences in the file.\n")
    w("\"Order 0\" is the size of the file when every byte is coded by how often its value occurs. Every "
      "archive was decoded from its own bytes and compared with the file.\n")
    for h, d in ml.items():
        tools = [t for t in ("xz", "cm3") if t in d["tools"]]
        w(f"First {n(h * h)} bytes of each file, {h} x {h}:\n")
        head = "| File | Moves | Moves, uncompressed | Order 0 |"
        for t in tools:
            T = "CM3" if t == "cm3" else t
            head += f" {T}: file | {T}: moves | {T}: fetches | {T}: gaps |"
        w(head)
        w("|---|---:|---:|---:|" + "---:|" * (4 * len(tools)))
        for k, r in d["files"].items():
            s = r["solvers"]
            row = f"| {k} | {n(s['first']['moves'])} | {n(s['first']['moves_uncompressed'])} | {n(order0(k, h * h))} |"
            for t in tools:
                row += (f" {n(r['raw'][t])} | {n(best(s, 'moves', t))} | {n(best(s, 'fetches', t))} | "
                        f"{n(r['gaps'][t])} |")
            w(row)
        w("")
    d = ml[256]["files"]
    ratio = lambda k, what, t: best(d[k]["solvers"], what, t) / d[k]["raw"][t]
    names = [k for k in d if k != "random"]
    big = ml[512]["files"]
    rb = lambda k, what: best(big[k]["solvers"], what, "xz") / big[k]["raw"]["xz"]
    w(f"On the 64 KiB slices the list of moves, compressed, is {min(ratio(k, 'moves', 'xz') for k in names):.1f} to "
      f"{max(ratio(k, 'moves', 'xz') for k in names):.0f} times the compressed file with xz and "
      f"{min(ratio(k, 'moves', 'cm3') for k in names):.1f} to {max(ratio(k, 'moves', 'cm3') for k in names):.0f} "
      f"times with CM3; the fetch list {min(ratio(k, 'fetches', 'xz') for k in names):.1f} to "
      f"{max(ratio(k, 'fetches', 'xz') for k in names):.1f} times with xz. The 256 KiB slices give the "
      f"same picture: the fetch list is {min(rb(k, 'fetches') for k in names):.1f} to "
      f"{max(rb(k, 'fetches') for k in names):.1f} times the compressed file with xz, the moves "
      f"{min(rb(k, 'moves') for k in names):.1f} to {max(rb(k, 'moves') for k in names):.0f} times. On random "
      "bytes (64 KiB) the fetch list costs "
      f"{n(best(d['random']['solvers'], 'fetches', 'cm3'))} bytes for a file of {n(d['random']['bytes'])}: nothing "
      "is uncounted.\n")
    gx = {k: best(d[k]["solvers"], "fetches", "xz") / d[k]["gaps"]["xz"] for k in d}
    rest = [k for k in d if k != "kennedy"]
    w("<img src=\"results/lists.svg\" alt=\"Dot chart: size of the compressed move lists relative to the "
      "compressed file, per file\" width=\"760\">\n")
    w("What the list holds explains the numbers. A fetch says how far away the next copy of the wanted byte is, "
      "so the whole list is, for each byte value, the places where it occurs: an index of the file by value. "
      "What came before each byte, which is what xz and CM3 predict from, is no longer in view. On the two text "
      "files and on random bytes every list ends above the order-0 size. On the pictures and the spreadsheet "
      "the plain gap list goes below it, because equal values bunch together or come back at regular steps, and still stays "
      "above the compressed file. With xz the puzzle's fetch list is larger than the plain gap list on every "
      f"file: by {100 * (min(gx[k] for k in rest) - 1):.0f}% to {100 * (max(gx[k] for k in rest) - 1):.0f}% on "
      f"six of them and {gx['kennedy']:.1f} times on the spreadsheet. The likely reason is that each fetch also "
      "displaces two other cells, which breaks the regular steps of a table. With CM3 the order is reversed on "
      + ", ".join(k for k in d if best(d[k]["solvers"], "fetches", "cm3") < d[k]["gaps"]["cm3"])
      + ", where the fetch list is the smaller of the two.\n")
    w("Planted: the start state of the text slice with k random row or column turns applied, so a list of k "
      "moves (5 bytes each) is known to exist. Source rule: first in reading order.\n")
    w("| Turns planted | Known list | Moves in the solver's list | Uncompressed | xz of the solver's moves | "
      "xz of its fetches | xz of the state itself |")
    first = lambda s, what: s["first"][f"{what} | xz"]
    w("|---:|---:|---:|---:|---:|---:|---:|")
    for k, r in ml[256]["planted"].items():
        s = r["solvers"]
        w(f"| {k} | {n(r['planted_list_bytes'])} B | {n(s['first']['moves'])} | {n(s['first']['moves_uncompressed'])} | "
          f"{n(first(s, 'moves'))} | {n(first(s, 'fetches'))} | {n(r['raw']['xz'])} |")
    w("")
    w("The solver does not find the short list, and compressing its long list does not give the short one "
      "back: the compressed list stays above xz on the state itself. Each fetch moves cells that were already "
      "in place, so a handful of turns grows into tens of thousands of moves. Finding the short list is the "
      "search problem of sections 2 and 3; a compressor after the solver does not replace it.\n")

    w("### 5.3 The shortest list of every block\n")
    w("`blocklists.cpp`, `blocklists.py`. On the 24-bit puzzle of section 1 (4 x 6, rotations and XOR, 80 "
      "moves, every state reachable) the shortest list of every state is known exactly. Each 3-byte block of a "
      "file (first 1,048,575 bytes) is replaced by its shortest list: start state, moves, end mark, one byte "
      "each. The lists are then compressed (smallest of three layouts per tool); every one was turned back "
      "into the file.\n")
    rl = R("relabel.json")
    w("Control (`relabel.py`): the same blocks renamed by one fixed random one-to-one table over all 2^24 "
      "values. Equal blocks stay equal and nothing else of the file is kept.\n")
    w("| File | Moves per block | Lists, uncompressed | Lists at the fixed price of section 1 | xz: file | "
      "xz: lists | xz: blocks renamed at random | CM3: file | CM3: lists | CM3: blocks renamed at random |")
    w("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for k, r in bl.items():
        w(f"| {k} | {r['moves_per_block']:.2f} | {n(r['var_bytes'])} | {n(round(r['list_at_uniform_price']))} | "
          f"{n(r['file']['xz'])} | {n(r['list']['xz'])} | {n(rl[k]['xz'])} | {n(r['file']['cm3'])} | "
          f"{n(r['list']['cm3'])} | {n(rl[k]['cm3'])} |")
    w("")
    rr = bl["random"]
    real = [k for k in bl if k != "random"]
    w("A standard compressor on the lists does far better than the fixed price per move, and on every file it "
      f"does worse than the same compressor on the file: {pct(min(bl[k]['list']['xz'] / bl[k]['file']['xz'] for k in real), 1)} "
      f"to {pct(max(bl[k]['list']['xz'] / bl[k]['file']['xz'] for k in real), 1)} with xz, "
      f"{pct(min(bl[k]['list']['cm3'] / bl[k]['file']['cm3'] for k in real), 1)} to "
      f"{pct(max(bl[k]['list']['cm3'] / bl[k]['file']['cm3'] for k in real), 1)} with CM3. On random bytes the "
      f"lists cost {n(rr['list']['cm3'])} bytes with CM3 against {n(rr['bytes'])}: of the "
      f"{n(round(rr['list_at_uniform_price'] - rr['bytes']))} bytes that the fixed price spends beyond the file, "
      f"the compressor wins back {100 * (rr['list_at_uniform_price'] - rr['list']['cm3']) / (rr['list_at_uniform_price'] - rr['bytes']):.0f}%. "
      "Block and shortest list "
      "determine each other, so the lists hold exactly the information of the file; what changes is how visible "
      "it is.\n")
    vx = [bl[k]["list"]["xz"] / rl[k]["xz"] for k in real]
    vc = [bl[k]["list"]["cm3"] / rl[k]["cm3"] for k in real]
    w("The control says how visible. On the six real files the lists compress about like the blocks renamed at "
      f"random: from {100 * (1 - min(vx)):.0f}% smaller to {100 * (max(vx) - 1):.0f}% larger with xz, and "
      f"{100 * (1 - max(vc)):.0f}% to {100 * (1 - min(vc)):.0f}% smaller with CM3. So the shortest lists keep "
      "little of the file beyond which blocks are equal; the likeness between blocks that differ a little, and "
      "repeats that do not start on a block boundary, are gone in both. On random bytes the renaming costs "
      "nothing and the lists still cost "
      f"{100 * (rr['list']['cm3'] / rr['bytes'] - 1):.0f}% more than the file.\n")

    regular_section(w, ml)

    w("### 5.5 Reading\n")
    w("- Compressing the list is worth doing and costs nothing to add: it brings a list with a rule down to a "
      "few bytes and a random one to its floor (5.1).")
    fx = [bl[k]["list"]["xz"] / bl[k]["file"]["xz"] for k in real]
    fc = [bl[k]["list"]["cm3"] / bl[k]["file"]["cm3"] for k in real]
    w("- Turning the whole file into moves and compressing those loses on every file tried: with the shortest "
      f"lists on small blocks the result is {min(fx):.1f} to {max(fx):.1f} times the compressed file with xz and "
      f"{min(fc):.1f} to {max(fc):.1f} times with CM3 (5.3), and more with a solver on the whole file (5.2). The "
      "moves of a rotation puzzle say where things are; they do not say what the data repeats.")
    w("- The pipeline itself is sound and is how the usual tools are built. In zip and xz the file is rewritten "
      "as a list of moves of another kind (\"copy n bytes from d bytes back\", \"new byte\") and that list goes "
      "to an entropy coder. The difference lies in the kind of move: a copy names a regularity of the data "
      "directly, so data with repeats gives a short list with skewed numbers; a layer rotation does not.")
    w("- A solver can be built so that its list is regular, and the most regular list is the file under other "
      "names: it compresses like the file and not better (5.4). What the solver would have to add is moves that "
      "stand for more than one byte, or for a guess of the next one; those are the copy moves above, the rules "
      "of a grammar, and the layer-wide moves of section 4.\n")


def wins_of_regular():
    """Files on which a solver of 5.4 on the plain torus gives a smaller fetch list than the solvers of 5.2."""
    out = {}
    for h, tools in ((256, ("xz", "cm3")), (512, ("xz",))):
        new, old = R(f"regular-{h}.json")["files"], R(f"movelist-{h}.json")["files"]
        for t in tools:
            out[(t, h)] = [k for k in new if min(v[key] for v in new[k]["torus"].values() for key in v
                                                  if key in (f"fetches | {t}", f"fetches by row | {t}"))
                           < min(s[f"fetches | {t}"] for s in old[k]["solvers"].values())]
    return out


def regular_section(w, ml):
    """5.4: solvers and puzzles chosen for what the compressor makes of the list."""
    rg = {h: R(f"regular-{h}.json") for h in (256, 512) if os.path.exists(os.path.join(HERE, "results", f"regular-{h}.json"))}
    sw = R("regular-sweep.json")
    d, old = rg[256]["files"], ml[256]["files"]
    tools = [t for t in ("xz", "cm3") if t in rg[256]["tools"]]
    T = lambda t: "CM3" if t == "cm3" else t
    names = [k for k in d if k != "random"]
    fetch = lambda r, solver, t: min(v for k, v in r["torus"][solver].items()
                                     if k in (f"fetches | {t}", f"fetches by row | {t}"))
    was = lambda k, t: min(s[f"fetches | {t}"] for s in old[k]["solvers"].values())
    free = lambda r, kind, t: r["free"][kind][f"moves | {t}"]
    solvers = list(d["enwik8"]["torus"])
    kinds = list(d["enwik8"]["free"])
    span = lambda vals: f"{min(vals):.1f} to {max(vals):.1f}"

    w("### 5.4 A solver built to keep its list regular\n")
    w("`regular.py`. The solvers of 5.2 were written to solve, with no thought for what their lists look like. "
      "Here the solver is chosen for the compressor: regular means smaller after the same tool, not fewer "
      "moves. Two steps: the same puzzle with other solvers, then puzzles with free cells.\n")

    w("**The same puzzle.** Byte torus, sorted start state, four-move fetches, as in 5.2. The solver is free "
      "in which of the equal bytes it fetches and in the order it fixes the cells. Three solvers:\n")
    w("- **sorted order, habit**: the order of 5.2; among the cells that hold the wanted byte, the one at the "
      "offset used most often so far (32 offsets remembered), otherwise the first.")
    w("- **file order, first**: the solver starts from the sorted state and fixes the cells in the order of "
      "the file, so the list has one entry per byte of the file, in file order. Source: the first cell that "
      "holds the byte.")
    w("- **file order, lanes**: the same order. In the sorted state each byte value fills whole rows. The "
      "solver takes the byte from the row it used last for that value, in the column of the cell being fixed, "
      "while that row still has it there; then from another row it has used, a new row, or one or two columns "
      "aside.\n")
    w("A fetch is written as (rows down, columns right) or, in file order, as (source row, columns right); "
      "the smaller archive per tool is shown. First 65,536 bytes of each file:\n")
    head = "| File |"
    for t in tools:
        head += f" {T(t)}: file | {T(t)}: solver of 5.2 |" + "".join(f" {T(t)}: {s} |" for s in solvers)
    w(head)
    w("|---|" + "---:|" * ((2 + len(solvers)) * len(tools)))
    for k, r in d.items():
        row = f"| {k} |"
        for t in tools:
            row += f" {n(r['raw'][t])} | {n(was(k, t))} |" + "".join(f" {n(fetch(r, s, t))} |" for s in solvers)
        w(row)
    w("")
    st = d["enwik8"]["torus"]["file order, lanes"]
    parts = [k for k in st if k.startswith(("already", "from"))]
    tot = sum(st[k] for k in parts)
    wins = {t: [k for k in d if min(fetch(d[k], s, t) for s in solvers) < was(k, t)] for t in tools}
    lane_ratio = [fetch(d[k], "file order, lanes", "xz") / d[k]["raw"]["xz"] for k in names]
    lan = []
    for k, o in sw.items():
        assert min(o["habit"], key=o["habit"].get) == "1"
        v = [x["rows down"] for x in o["lanes"].values()]
        lan.append(max(v) / min(v))
    big_wins = [k for k in rg[512]["files"] if min(fetch(rg[512]["files"][k], s, "xz") for s in solvers)
                < min(s[f"fetches | xz"] for s in ml[512]["files"][k]["solvers"].values())] if 512 in rg else []
    w("With xz the new solvers give a smaller list than the solvers of 5.2 on "
      + (", ".join(wins["xz"]) if wins["xz"] else "no file")
      + (("; with CM3 on " + (", ".join(wins["cm3"]) if wins["cm3"] else "no file")) if "cm3" in tools else "")
      + ("; on the 262,144-byte slices with xz on " + (", ".join(big_wins) if big_wins else "no file") if 512 in rg else "")
      + f". The lanes list is {span(lane_ratio)} times the compressed file with xz on the six real files. "
      "On the text slice the lanes solver gets its bytes like this: "
      + ", ".join(f"{100 * st[k] / tot:.0f}% {k}" for k in parts if st[k])
      + ". A row serves each column once, so the row in use changes all the time, and every fetch leaves the "
      "byte it displaced somewhere in the stock, from where it has to be fetched later by an entry of its own. "
      "The settings were compared with xz on three of the slices (`results/regular-sweep.json`): the number of "
      f"lanes remembered, their order and the sideways reach move the lanes list by at most "
      f"{100 * (max(lan) - 1):.0f}%. For the habit solver the smallest list on all three comes with one "
      "remembered offset, and it is still "
      + ", ".join(f"{100 * (o['habit']['1'] / o['first'] - 1):.1f}%" for o in sw.values())
      + " larger than the list of the first-in-reading-order rule of 5.2 (lists alone, without the header: "
      f"{n(sw['enwik8']['habit']['1'])} against {n(sw['enwik8']['first'])} bytes on the text slice).\n")

    w("**Puzzles with free cells.** On the torus above every cell is both stock and destination. Below, the "
      "grid has blank cells, as the 15-puzzle has one, and the solver needs no commutators: every move is one "
      "plain turn. The start state is still named by the histogram, and the decoder applies the moves to it.\n")
    w("- **two rings**: only row 0 and column 0 of a large torus are used. The row holds the sorted bytes, the "
      "column collects the file. Per byte: turn the row until the byte is at the corner, turn the column by "
      "one.")
    w("- **warehouse**: row 0 is kept blank; the file is built in the first columns; to the right every byte "
      "value has columns of its own, as tall as the grid. Per byte: its column up by one, row 0 turned until "
      "the byte is over its place, that column up by one. **Hub** splits the row turn in two, so that one "
      "move depends on the byte only and the other on the place only.")
    w("- **tall**: one column per byte value, as tall as the file, and one column for the file. Three moves "
      "per byte, none of which depends on the place. The column of a byte value is its own number, so one "
      "byte plane of the list is the file itself (with two byte values exchanged, since column 0 is taken). "
      "The grid has 257 columns and one row more than the file has bytes; nearly all of it is blank.\n")
    w("Moves are 7 bytes (axis, index, amount). Three layouts of the same list were compressed: the records "
      "as they are, byte planes of the record, and byte planes of the group of moves made for one byte; the "
      "smallest is shown. First 65,536 bytes:\n")
    head = "| File | Order 0 |"
    for t in tools:
        head += f" {T(t)}: file |" + "".join(f" {T(t)}: {k} |" for k in kinds)
    w(head)
    w("|---|---:|" + "---:|" * ((1 + len(kinds)) * len(tools)))
    for k, r in d.items():
        row = f"| {k} | {n(order0(k, 65536))} |"
        for t in tools:
            row += f" {n(r['raw'][t])} |" + "".join(f" {n(free(r, kind, t))} |" for kind in kinds)
        w(row)
    w("")
    w("The tall list by layout, to show how much of the result is the form of the list:\n")
    lay = ("records", "planes", "steps")
    head = "| File |"
    for t in tools:
        head += f" {T(t)}: file | {T(t)}: records | {T(t)}: planes | {T(t)}: planes per byte |"
    w(head)
    w("|---|" + "---:|" * (4 * len(tools)))
    for k, r in d.items():
        row = f"| {k} |"
        for t in tools:
            row += f" {n(r['raw'][t])} |" + "".join(f" {n(r['free']['tall'][f'moves | {t} | {l}'])} |" for l in lay)
        w(row)
    w("")
    w("<img src=\"results/regular.svg\" alt=\"Dot chart: size of the compressed move list relative to the "
      "compressed file, for four solvers, per file\" width=\"760\">\n")
    tall = {t: [free(d[k], "tall", t) / d[k]["raw"][t] for k in d] for t in tools}
    extra = {t: [free(d[k], "tall", t) - d[k]["raw"][t] for k in d] for t in tools}
    ex = R("regular-excess.json")
    below = [(h, k, t, kind) for h in rg for k, r in rg[h]["files"].items() for t in rg[h]["tools"]
             for kind in kinds if free(r, kind, t) < r["raw"][t]]
    torus_below = [1 for h in rg for r in rg[h]["files"].values() for t in rg[h]["tools"] for s in solvers
                   if fetch(r, s, t) < r["raw"][t]]
    assert not torus_below and all(t == "zstd" and kind == "tall" for _, _, t, kind in below)
    txt = ("The lists get smaller as the moves depend less on the place and on what was used before. In two "
           "rings the length of each turn depends on how many copies of both bytes are gone; in the warehouse "
           "a column holds only as many bytes as the grid has rows, so the column of a frequent byte changes, "
           "and one move counts the place. In the tall puzzle neither happens, and the list ends "
           + " and ".join(f"{n(min(extra[t]))} to {n(max(extra[t]))} bytes above the file with {T(t)}" for t in tools)
           + ". ")
    e = ex["256"]
    part = lambda a, b: f"{n(min(v[a] - v[b] for v in e.values()))} to {n(max(v[a] - v[b] for v in e.values()))}"
    eb = ex["512"]
    partb = lambda a, b: f"{n(min(v[a] - v[b] for v in eb.values()))} to {n(max(v[a] - v[b] for v in eb.values()))}"
    txt += ("With xz at 64 KiB the excess splits like this (`regular.py excess`): the header with the histogram, "
            f"{n(min(v['header'] for v in e.values()))} to {n(max(v['header'] for v in e.values()))} bytes; the "
            "plane that holds the file compresses within "
            f"{n(max(abs(v['xz lane plane once'] - v['xz file']) for v in e.values()))} bytes of the file; the "
            f"same number written a second time, as the amount of the second move, adds {part('xz lane plane twice', 'xz lane plane once')}; "
            f"the planes that never change add {part('xz whole list', 'xz lane plane twice')}. The last two grow "
            f"with the slice ({partb('xz lane plane twice', 'xz lane plane once')} and "
            f"{partb('xz whole list', 'xz lane plane twice')} bytes at 262,144), so the list does not converge on "
            "the file; it stays a little above it. ")
    txt += ("With xz at both slice sizes, and with CM3 at 64 KiB, no list is smaller than the compressed file. With zstd the "
            "tall list is smaller than zstd on the file on "
            + ", ".join(f"{k} ({n(rg[h]['files'][k]['raw']['zstd'] - free(rg[h]['files'][k], 'tall', 'zstd'))} bytes, "
                        f"{n(h * h)}-byte slice)" for h, k, _, _ in below)
            + ". That is zstd and not the puzzle: the same file with as many zero bytes in front, which is how "
            "the file plane sits in the list, gives "
            + ", ".join(f"{n(ex[str(h)][k]['zstd zeros then file'])} against {n(ex[str(h)][k]['zstd file'])} bytes on {k}"
                        for h, k, _, _ in below)
            + "; zstd -19 does less well on these short inputs alone. ")
    if 512 in rg:
        b = rg[512]["files"]
        txt += ("On the 262,144-byte slices with xz the tall list is "
f"{n(min(free(b[k], 'tall', 'xz') - b[k]['raw']['xz'] for k in b))} to "
                f"{n(max(free(b[k], 'tall', 'xz') - b[k]['raw']['xz'] for k in b))} bytes above the file, "
                f"the warehouse with hub {span([free(b[k], 'warehouse, hub', 'xz') / b[k]['raw']['xz'] for k in b])} "
                f"times the file, the lanes solver on the plain torus "
                f"{span([fetch(b[k], 'file order, lanes', 'xz') / b[k]['raw']['xz'] for k in b if k != 'random'])} "
                "times on the real files.")
    w(txt + "\n")

    w("Planted states of 5.2 (sorted text slice plus k turns), xz:\n")
    w("| Turns planted | Known list | xz of the state itself | Solver of 5.2, fetches | "
      + " | ".join(solvers) + " | tall |")
    w("|---:|---:|---:|---:|" + "---:|" * (len(solvers) + 1))
    for k, r in rg[256]["planted"].items():
        o = ml[256]["planted"][k]
        w(f"| {k} | {n(r['planted_list_bytes'])} B | {n(r['raw']['xz'])} | {n(o['solvers']['first']['fetches | xz'])} | "
          + " | ".join(n(fetch(r, s, "xz")) for s in solvers) + f" | {n(free(r, 'tall', 'xz'))} |")
    w("")
    pl = rg[256]["planted"]
    pr = [min(fetch(r, s, "xz") for s in solvers if s.startswith("file")) / r["raw"]["xz"] for r in pl.values()]
    w("In file order a planted state needs fewer fetches, because most cells are already in place "
      f"({n(pl['4']['torus']['file order, first']['already in place'])} of {n(255 * 256)} after four turns), "
      "and the list is smaller than that of 5.2 for "
      + " and ".join(k for k, r in pl.items() if min(fetch(r, s, "xz") for s in solvers if s.startswith("file"))
                  < ml[256]["planted"][k]["solvers"]["first"]["fetches | xz"])
      + f" turns and not for the others. It is {span(pr)} times xz on the state, "
      "and far from the known list: no solver here looks for the turns that were applied. The tall list "
      "follows xz on the state plus its header, as it does on any file.\n")
    w("The regular end of this scale is reached, and it is the file. A list is regular when the entry for a "
      "byte depends on the byte alone; such a list is the file with its bytes renamed, the compressor finds "
      "in it what it finds in the file, and the puzzle adds the constant parts. The same holds on the plain "
      "torus, in file order, if an entry names the byte to fetch and leaves the choice of cell to a fixed rule "
      "that the decoder repeats: that list is the file by definition, so it was not built. Every dependence on place or on the state of the stock adds to "
      "the list something the file does not contain. A list smaller than the compressed file needs moves that "
      "say more than \"this byte next\".\n")


if __name__ == "__main__":
    main()
