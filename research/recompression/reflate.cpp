// reflate: rebuild a deflate stream exactly from its decompressed content plus a small recipe.
//
// A deflate stream is a sequence of blocks; each block is a header (the Huffman code lengths) and a list of
// tokens (a literal byte, or "copy L bytes from D back"). Given the content, almost all of that is predictable:
// the tokens are what a zlib-style lazy matcher chooses, and only the choices where the original encoder did
// something else need storing. The recipe holds, per block, its header bits verbatim and its token count, plus
// the list of tokens the predictor got wrong (position in the token stream and the actual token).
//
//   reflate split STREAM CONTENT RECIPE     decode STREAM, write CONTENT and RECIPE, check that join rebuilds it
//   reflate join CONTENT RECIPE STREAM      rebuild STREAM from CONTENT and RECIPE
//
// The predictor replays zlib's deflate_slow (levels 4-9, 32 KiB window, 15-bit hash) and is steered: after every
// token it continues from the actual token, so one disagreement does not spoil the rest. The level whose replay
// needs the fewest corrections is chosen and stored in the recipe. Exit status 0 means the rebuilt stream was
// compared byte for byte with the input.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

using u8 = uint8_t;
using Bytes = std::vector<u8>;

static Bytes read_file(const char *p) {
    FILE *f = fopen(p, "rb");
    if (!f) { perror(p); exit(2); }
    Bytes b;
    u8 buf[1 << 16];
    size_t n;
    while ((n = fread(buf, 1, sizeof buf, f)) > 0) b.insert(b.end(), buf, buf + n);
    fclose(f);
    return b;
}
static void write_file(const char *p, const Bytes &b) {
    FILE *f = fopen(p, "wb");
    if (!f || fwrite(b.data(), 1, b.size(), f) != b.size()) { perror(p); exit(2); }
    fclose(f);
}
[[noreturn]] static void fail(const char *m) { fprintf(stderr, "reflate: %s\n", m); exit(1); }

// ---------------------------------------------------------------- deflate tables
static const int LBASE[29] = {3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115,
                              131, 163, 195, 227, 258};
static const int LEXT[29] = {0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0};
static const int DBASE[30] = {1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537,
                              2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577};
static const int DEXT[30] = {0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13};
static const int CLORD[19] = {16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15};

struct Token { uint16_t len, dist; };   // len 0: literal (the byte is the content at that position)
static bool operator==(Token a, Token b) { return a.len == b.len && (a.len == 0 || a.dist == b.dist); }

// ---------------------------------------------------------------- bits (LSB first, as deflate)
struct BitReader {
    const u8 *p; size_t nbits, pos = 0;
    BitReader(const u8 *d, size_t n) : p(d), nbits(n * 8) {}
    int bit() { if (pos >= nbits) fail("stream ends early"); int b = (p[pos >> 3] >> (pos & 7)) & 1; pos++; return b; }
    uint32_t get(int k) { uint32_t v = 0; for (int i = 0; i < k; i++) v |= uint32_t(bit()) << i; return v; }
};
struct BitWriter {
    Bytes out; uint64_t acc = 0; int n = 0;
    void put(uint32_t v, int k) {
        acc |= uint64_t(v) << n; n += k;
        while (n >= 8) { out.push_back(u8(acc)); acc >>= 8; n -= 8; }
    }
    void bits_from(const Bytes &src, size_t nb) { for (size_t i = 0; i < nb; i++) put((src[i >> 3] >> (i & 7)) & 1, 1); }
};

// canonical Huffman decoder (counts per length + symbols in canonical order)
struct Huff {
    int count[16] = {0}; std::vector<int> sym;
    explicit Huff(const std::vector<int> &len) {
        for (int l : len) count[l]++;
        count[0] = 0;
        int offs[16] = {0};
        for (int i = 1; i < 16; i++) offs[i] = offs[i - 1] + count[i - 1];
        sym.assign(len.size(), 0);
        for (size_t s = 0; s < len.size(); s++) if (len[s]) sym[offs[len[s]]++] = int(s);
    }
    int decode(BitReader &br) const {
        int code = 0, first = 0, index = 0;
        for (int l = 1; l < 16; l++) {
            code |= br.bit();
            int c = count[l];
            if (code - c < first) return sym[index + (code - first)];
            index += c; first += c; first <<= 1; code <<= 1;
        }
        fail("bad Huffman code");
    }
};
// canonical encoder: code per symbol, stored bit-reversed so it can be written LSB first
struct Codes {
    std::vector<uint32_t> code; std::vector<int> len;
    explicit Codes(const std::vector<int> &l) : code(l.size()), len(l) {
        int count[16] = {0}, next[16] = {0};
        for (int x : l) count[x]++;
        count[0] = 0;
        for (int b = 1, c = 0; b < 16; b++) { c = (c + count[b - 1]) << 1; next[b] = c; }
        for (size_t s = 0; s < l.size(); s++) if (l[s]) {
            uint32_t c = uint32_t(next[l[s]]++), r = 0;
            for (int i = 0; i < l[s]; i++) r |= ((c >> i) & 1) << (l[s] - 1 - i);
            code[s] = r;
        }
    }
};
static std::vector<int> fixed_lit() { std::vector<int> l(288); for (int i = 0; i < 288; i++) l[i] = i < 144 ? 8 : i < 256 ? 9 : i < 280 ? 7 : 8; return l; }
static std::vector<int> fixed_dist() { return std::vector<int>(30, 5); }

// read a dynamic header (after the 3 block-type bits); returns literal/length and distance code lengths
static void read_dynamic_header(BitReader &br, std::vector<int> &ll, std::vector<int> &dl) {
    int hlit = br.get(5) + 257, hdist = br.get(5) + 1, hclen = br.get(4) + 4;
    std::vector<int> cl(19, 0);
    for (int i = 0; i < hclen; i++) cl[CLORD[i]] = br.get(3);
    Huff ch(cl);
    std::vector<int> lens;
    while (int(lens.size()) < hlit + hdist) {
        int s = ch.decode(br);
        if (s < 16) lens.push_back(s);
        else if (s == 16) { if (lens.empty()) fail("repeat with no previous length"); int r = 3 + br.get(2); lens.insert(lens.end(), r, lens.back()); }
        else if (s == 17) lens.insert(lens.end(), 3 + br.get(3), 0);
        else lens.insert(lens.end(), 11 + br.get(7), 0);
    }
    if (int(lens.size()) != hlit + hdist) fail("code lengths overrun");
    ll.assign(lens.begin(), lens.begin() + hlit);
    dl.assign(lens.begin() + hlit, lens.end());
}

// ---------------------------------------------------------------- parsed stream
struct Block {
    int final = 0, type = 0;
    Bytes header; size_t header_bits = 0;      // dynamic: the header bits after BFINAL/BTYPE, verbatim
    uint32_t stored_len = 0, stored_pad = 0;   // stored: LEN and the value of the padding bits before it
    size_t ntokens = 0;
    int predicted = 0;                         // dynamic: the header equals zlib's tree builder's (not stored)
};
struct Parsed { Bytes content; std::vector<Block> blocks; std::vector<Token> tokens; uint32_t tail_pad = 0; int tail_bits = 0; };

static Parsed inflate_full(const Bytes &s) {
    Parsed P; BitReader br(s.data(), s.size());
    static const std::vector<int> FL = fixed_lit(), FD = fixed_dist();
    for (;;) {
        Block b; b.final = br.bit(); b.type = br.get(2);
        if (b.type == 0) {
            int pad = (8 - br.pos % 8) % 8;
            b.stored_pad = br.get(pad);
            uint32_t len = br.get(16), nlen = br.get(16);
            if ((len ^ 0xffff) != nlen) fail("stored block LEN/NLEN mismatch");
            b.stored_len = len;
            for (uint32_t i = 0; i < len; i++) P.content.push_back(u8(br.get(8)));
        } else if (b.type == 3) {
            fail("invalid block type");
        } else {
            std::vector<int> ll = FL, dl = FD;
            if (b.type == 2) {
                size_t start = br.pos;
                read_dynamic_header(br, ll, dl);
                b.header_bits = br.pos - start;
                b.header.assign((b.header_bits + 7) / 8, 0);
                for (size_t i = 0; i < b.header_bits; i++) b.header[i >> 3] |= u8(((s[(start + i) >> 3] >> ((start + i) & 7)) & 1) << (i & 7));
            }
            Huff lh(ll), dh(dl);
            for (;;) {
                int sym = lh.decode(br);
                if (sym < 256) { P.tokens.push_back({0, 0}); P.content.push_back(u8(sym)); b.ntokens++; continue; }
                if (sym == 256) break;
                sym -= 257;
                if (sym >= 29) fail("bad length code");
                int len = LBASE[sym] + int(br.get(LEXT[sym]));
                int ds = dh.decode(br);
                if (ds >= 30) fail("bad distance code");
                int dist = DBASE[ds] + int(br.get(DEXT[ds]));
                if (size_t(dist) > P.content.size()) fail("distance before start");
                // the writer emits length 258 with code 285; a 284+31 encoding would not be rebuilt
                if (len == 258 && sym != 28) fail("length 258 not coded as 285");
                size_t from = P.content.size() - dist;
                for (int i = 0; i < len; i++) P.content.push_back(P.content[from + i]);
                P.tokens.push_back({uint16_t(len), uint16_t(dist)});
                b.ntokens++;
            }
        }
        P.blocks.push_back(b);
        if (b.final) break;
    }
    P.tail_bits = int((8 - br.pos % 8) % 8);
    P.tail_pad = br.get(P.tail_bits);
    if (br.pos != br.nbits) fail("data after the final block");
    return P;
}

// ---------------------------------------------------------------- the predictor: zlib's deflate_slow, steered
struct Config { int good, lazy, nice, chain; };
static const Config CONFIG[10] = {{0, 0, 0, 0}, {4, 4, 8, 4}, {4, 5, 16, 8}, {4, 6, 32, 32}, {4, 4, 16, 16},
                                  {8, 16, 32, 32}, {8, 16, 128, 128}, {8, 32, 128, 256}, {32, 128, 258, 1024},
                                  {32, 258, 258, 4096}};
static const int WSIZE = 32768, WMASK = WSIZE - 1, MAX_DIST = WSIZE - 262, TOO_FAR = 4096, HMASK = (1 << 15) - 1;

struct Predictor {
    const Bytes &w; Config c; size_t n;
    std::vector<int64_t> head, prev; int64_t inserted = 0;   // positions [0, inserted) are in the hash chains
    Predictor(const Bytes &content, int level) : w(content), c(CONFIG[level]), n(content.size()),
                                                 head(1 << 15, -1), prev(WSIZE, -1) {}
    uint32_t hash(size_t p) const { return ((uint32_t(w[p]) << 10) ^ (uint32_t(w[p + 1]) << 5) ^ w[p + 2]) & HMASK; }
    // insert every position up to and including p into the hash chains (in order, like zlib)
    void insert_to(size_t p) {
        while (inserted <= int64_t(p)) {
            size_t q = size_t(inserted++);
            if (q + 3 > n) continue;            // zlib inserts only positions with 3 bytes of lookahead
            uint32_t k = hash(q);
            prev[q & WMASK] = head[k]; head[k] = int64_t(q);
        }
    }
    // zlib longest_match: best_len starts at prev_length; returns length (2: none) and sets start
    int longest(size_t s, int64_t cur, int prev_length, int64_t &start) {
        size_t lookahead = n - s;
        int chain = c.chain;
        if (prev_length >= c.good) chain >>= 2;
        int nice = c.nice < int(lookahead) ? c.nice : int(lookahead);
        int best = prev_length;
        int64_t limit = int64_t(s) > MAX_DIST ? int64_t(s) - MAX_DIST : 0;
        int maxlen = lookahead < 258 ? int(lookahead) : 258;
        do {
            const u8 *m = &w[size_t(cur)], *q = &w[s];
            if (best < maxlen ? (m[best] != q[best] || m[best - 1] != q[best - 1]) : true) {
                if (best >= maxlen) break;
                continue;
            }
            if (m[0] != q[0] || m[1] != q[1]) continue;
            int len = 2;
            while (len < maxlen && m[len] == q[len]) len++;
            if (len > best) { start = cur; best = len; if (len >= nice) break; }
        } while ((cur = prev[size_t(cur) & WMASK]) > limit && --chain != 0);
        return best;
    }
    // the match zlib holds as candidate at position s, given the candidate length at s-1
    struct Cand { int len; int64_t start; };
    Cand search(size_t s, int prev_length) {
        Cand r{2, -1};
        insert_to(s);
        if (s + 3 > n) return r;
        int64_t h = prev[s & WMASK];             // the previous position with the same hash
        if (h > 0 && prev_length < c.lazy && int64_t(s) - h <= MAX_DIST) {   // h == 0 is zlib's NIL
            int64_t st = -1;
            int len = longest(s, h, prev_length, st);
            if (st >= 0 && len > prev_length) {
                r = {len, st};
                if (len == 3 && int64_t(s) - st > TOO_FAR) r = {2, -1};
            }
        }
        return r;
    }
};

// The steered replay. Calls back for each predicted token; the callback returns the token actually used.
template <class F> static void replay(Predictor &P, F next_actual) {
    size_t q = 0;
    Predictor::Cand cq = P.search(0, 2);
    while (q < P.n) {
        Token pred{0, 0};
        Predictor::Cand cn{2, -1};
        bool have_next = false;
        if (cq.len >= 3) {
            if (q + 1 < P.n) { cn = P.search(q + 1, cq.len); have_next = true; }
            if (!(have_next && cn.len > cq.len)) pred = {uint16_t(cq.len), uint16_t(int64_t(q) - cq.start)};
        }
        Token act = next_actual(q, pred);
        if (act.len) {                                   // a match: continue fresh after it
            q += act.len;
            cq = q < P.n ? P.search(q, 2) : Predictor::Cand{2, -1};
        } else {                                         // a literal: continue with the candidate at q+1
            if (!have_next && q + 1 < P.n) cn = P.search(q + 1, cq.len >= 3 ? cq.len : 2);
            // the original encoder chose a literal where the replay wanted the match: its candidate at q+1 is
            // unknown, so search there afresh
            else if (have_next && pred.len && cn.len < 3) cn = P.search(q + 1, 2);
            q += 1;
            cq = cn;
        }
    }
}


// ---------------------------------------------------------------- zlib's tree builder (trees.c), to predict headers
// Given the symbol frequencies of a block, zlib (and Info-ZIP, which shares its trees.c ancestry) builds each
// Huffman tree with a heap that breaks ties by subtree depth, limits code lengths by moving leaves, and codes
// the lengths with runs (16/17/18). Replaying that predicts a dynamic header from the block's tokens.
struct TreeBuilder {
    int heap[2 * 286 + 1], heap_len = 0, heap_max = 0; int depth[2 * 286 + 1];
    std::vector<int> freq, dad, len;
    bool smaller(int n, int m) { return freq[n] < freq[m] || (freq[n] == freq[m] && depth[n] <= depth[m]); }
    void down(int k) {
        int v = heap[k], j = k << 1;
        while (j <= heap_len) {
            if (j < heap_len && smaller(heap[j + 1], heap[j])) j++;
            if (smaller(v, heap[j])) break;
            heap[k] = heap[j]; k = j; j <<= 1;
        }
        heap[k] = v;
    }
    // returns code lengths for elems symbols and sets max_code
    std::vector<int> build(std::vector<int> f, int elems, int max_length, int &max_code) {
        const int HEAP_SIZE = 2 * 286 + 1;
        freq.assign(2 * elems + 1, 0); dad.assign(2 * elems + 1, 0); len.assign(2 * elems + 1, 0);
        for (int i = 0; i < elems; i++) freq[i] = f[i];
        heap_len = 0; heap_max = HEAP_SIZE; max_code = -1;
        for (int n = 0; n < elems; n++) if (freq[n]) { heap[++heap_len] = max_code = n; depth[n] = 0; }
        while (heap_len < 2) { int node = heap[++heap_len] = max_code < 2 ? ++max_code : 0; freq[node] = 1; depth[node] = 0; }
        for (int n = heap_len / 2; n >= 1; n--) down(n);
        int node = elems;
        do {
            int n = heap[1]; heap[1] = heap[heap_len--]; down(1);
            int m = heap[1];
            heap[--heap_max] = n; heap[--heap_max] = m;
            freq[node] = freq[n] + freq[m];
            depth[node] = (depth[n] >= depth[m] ? depth[n] : depth[m]) + 1;
            dad[n] = dad[m] = node;
            heap[1] = node++;
            down(1);
        } while (heap_len >= 2);
        heap[--heap_max] = heap[1];
        // gen_bitlen
        int bl_count[16] = {0}, overflow = 0;
        len[heap[heap_max]] = 0;
        int h;
        for (h = heap_max + 1; h < HEAP_SIZE; h++) {
            int n = heap[h], bits = len[dad[n]] + 1;
            if (bits > max_length) bits = max_length, overflow++;
            len[n] = bits;
            if (n > max_code) continue;
            bl_count[bits]++;
        }
        if (overflow) {
            do {
                int bits = max_length - 1;
                while (bl_count[bits] == 0) bits--;
                bl_count[bits]--; bl_count[bits + 1] += 2; bl_count[max_length]--;
                overflow -= 2;
            } while (overflow > 0);
            for (int bits = max_length; bits != 0; bits--) {
                int k = bl_count[bits];
                while (k != 0) { int m = heap[--h]; if (m > max_code) continue; len[m] = bits; k--; }
            }
        }
        std::vector<int> out(elems, 0);
        for (int i = 0; i < elems; i++) out[i] = freq[i] ? len[i] : 0;   // leaves (forced ones have freq 1)
        return out;
    }
};

// zlib scan_tree / send_tree: the run-length coding of a list of code lengths
template <class Emit> static void walk_tree(const std::vector<int> &l, int max_code, Emit emit) {
    int prevlen = -1, nextlen = l[0], count = 0, max_count = 7, min_count = 4;
    if (nextlen == 0) max_count = 138, min_count = 3;
    for (int n = 0; n <= max_code; n++) {
        int curlen = nextlen; nextlen = n + 1 <= max_code ? l[n + 1] : 0xffff;
        if (++count < max_count && curlen == nextlen) continue;
        else if (count < min_count) { do emit(curlen, -1); while (--count != 0); }
        else if (curlen != 0) { if (curlen != prevlen) { emit(curlen, -1); count--; } emit(16, count - 3); }
        else if (count <= 10) emit(17, count - 3);
        else emit(18, count - 11);
        count = 0; prevlen = curlen;
        if (nextlen == 0) max_count = 138, min_count = 3;
        else if (curlen == nextlen) max_count = 6, min_count = 3;
        else max_count = 7, min_count = 4;
    }
}

// the header zlib would write for a block with these tokens (bits after BFINAL/BTYPE)
static void predict_header(const Token *t, size_t ntok, const u8 *content, Bytes &bits, size_t &nbits) {
    std::vector<int> lf(286, 0), df(30, 0);
    for (size_t i = 0; i < ntok; i++) {
        if (!t[i].len) { lf[*content++]++; continue; }
        int ls = 0; while (ls < 28 && LBASE[ls + 1] <= t[i].len) ls++;
        int ds = 0; while (ds < 29 && DBASE[ds + 1] <= t[i].dist) ds++;
        lf[257 + ls]++; df[ds]++; content += t[i].len;
    }
    lf[256] = 1;
    TreeBuilder tb; int lmax, dmax, bmax;
    std::vector<int> ll = tb.build(lf, 286, 15, lmax), dl = tb.build(df, 30, 15, dmax);
    std::vector<int> bf(19, 0);
    auto count_sym = [&](int s, int) { bf[s]++; };
    walk_tree(ll, lmax, count_sym); walk_tree(dl, dmax, count_sym);
    std::vector<int> bl = tb.build(bf, 19, 7, bmax);
    int max_blindex = 18;
    for (; max_blindex >= 3; max_blindex--) if (bl[CLORD[max_blindex]]) break;
    BitWriter bw;
    bw.put(uint32_t(lmax + 1 - 257), 5); bw.put(uint32_t(dmax + 1 - 1), 5); bw.put(uint32_t(max_blindex + 1 - 4), 4);
    for (int r = 0; r <= max_blindex; r++) bw.put(uint32_t(bl[CLORD[r]]), 3);
    Codes bc(bl);
    auto send = [&](int s, int extra) {
        bw.put(bc.code[s], bc.len[s]);
        if (s == 16) bw.put(uint32_t(extra), 2); else if (s == 17) bw.put(uint32_t(extra), 3); else if (s == 18) bw.put(uint32_t(extra), 7);
    };
    walk_tree(ll, lmax, send); walk_tree(dl, dmax, send);
    nbits = size_t(bw.out.size()) * 8 + size_t(bw.n);
    if (bw.n) bw.put(0, 8 - bw.n);
    bits = bw.out;
}

// ---------------------------------------------------------------- recipe encoding (varints)
static void vput(Bytes &b, uint64_t v) { while (v >= 128) { b.push_back(u8(v | 128)); v >>= 7; } b.push_back(u8(v)); }
struct VReader {
    const Bytes &b; size_t p = 0;
    explicit VReader(const Bytes &x) : b(x) {}
    uint64_t get() { uint64_t v = 0; int s = 0; for (;;) { if (p >= b.size()) fail("recipe ends early"); u8 c = b[p++]; v |= uint64_t(c & 127) << s; if (!(c & 128)) return v; s += 7; if (s > 56) fail("recipe number too long"); } }
    u8 byte() { if (p >= b.size()) fail("recipe ends early"); return b[p++]; }
};

// corrections: (number of right predictions since the last correction, actual token)
static Bytes encode_corrections(const Bytes &content, const std::vector<Token> &tokens, int level, size_t &count) {
    Predictor P(content, level);
    Bytes out; size_t i = 0, run = 0; count = 0;
    replay(P, [&](size_t, Token pred) {
        Token act = tokens[i++];
        if (act == pred) { run++; return act; }
        vput(out, run); run = 0; count++;
        vput(out, act.len ? act.len - 2 : 0);
        if (act.len) vput(out, act.dist);
        return act;
    });
    if (i != tokens.size()) fail("token count mismatch in replay");
    return out;
}

static Bytes write_stream(const Bytes &content, const Bytes &recipe) {
    VReader r(recipe);
    if (r.byte() != 'R') fail("not a reflate recipe");
    int level = r.byte();
    if (level < 4 || level > 9) fail("bad level");
    if (r.get() != content.size()) fail("content size differs from recipe");
    size_t nblocks = r.get();
    if (nblocks > recipe.size()) fail("too many blocks");      // every block takes at least one byte
    std::vector<Block> blocks(nblocks);
    for (auto &b : blocks) {
        u8 t = r.byte(); b.final = t & 1; b.type = (t >> 1) & 3; b.predicted = t >> 3;
        if (b.type == 0) { uint64_t l = r.get(); if (l > 65535) fail("stored block too long"); b.stored_len = uint32_t(l); b.stored_pad = r.byte(); }
        else {
            b.ntokens = r.get();
            if (b.type == 2 && !b.predicted) {
                b.header_bits = r.get(); if (b.header_bits > 4096) fail("header too long"); b.header.resize((b.header_bits + 7) / 8);
                for (auto &x : b.header) x = r.byte();
            }
        }
    }
    uint32_t tail_pad = r.byte();
    // corrections follow until the end of the recipe
    size_t until = r.p < recipe.size() ? r.get() : SIZE_MAX;
    Predictor P(content, level);
    std::vector<Token> tokens;
    replay(P, [&](size_t q, Token pred) {
        if (until > 0) { if (until != SIZE_MAX) until--; tokens.push_back(pred); return pred; }
        uint64_t l = r.get();
        Token act{0, 0};
        if (l) {
            uint64_t dist = r.get();
            if (l > 256 || l + 2 > content.size() - q) fail("bad match length in recipe");
            if (dist < 1 || dist > 32768 || dist > q) fail("bad distance in recipe");
            act.len = uint16_t(l + 2); act.dist = uint16_t(dist);
        }
        tokens.push_back(act);
        until = r.p < recipe.size() ? r.get() : SIZE_MAX;
        return act;
    });
    // emit
    BitWriter bw; size_t ti = 0, pos = 0;
    static const std::vector<int> FL = fixed_lit(), FD = fixed_dist();
    for (auto &b : blocks) {
        bw.put(uint32_t(b.final), 1); bw.put(uint32_t(b.type), 2);
        if (b.type == 0) {
            bw.put(b.stored_pad, (8 - bw.n % 8) % 8);
            bw.put(b.stored_len, 16); bw.put(b.stored_len ^ 0xffff, 16);
            if (b.stored_len > content.size() - pos) fail("stored block beyond content");
            for (uint32_t i = 0; i < b.stored_len; i++) bw.put(content[pos++], 8);
            // a stored block holds bytes, not tokens: skip the replayed tokens covering them
            size_t covered = 0;
            while (covered < b.stored_len) { if (ti >= tokens.size()) fail("stored block beyond tokens"); covered += tokens[ti].len ? tokens[ti].len : 1; ti++; }
            if (covered != b.stored_len) fail("stored block splits a token");
            continue;
        }
        if (b.type == 3) fail("invalid block type");
        if (b.ntokens > tokens.size() - ti) fail("recipe has more tokens than the content");
        std::vector<int> ll = FL, dl = FD;
        if (b.type == 2) {
            if (b.predicted) {
                predict_header(tokens.data() + ti, b.ntokens, content.data() + pos, b.header, b.header_bits);
            }
            bw.bits_from(b.header, b.header_bits);
            BitReader hr(b.header.data(), b.header.size());
            read_dynamic_header(hr, ll, dl);
            ll.resize(288); dl.resize(32);          // symbols the header does not list have no code
        }
        Codes lc(ll), dc(dl);
        for (size_t k = 0; k < b.ntokens; k++, ti++) {
            if (ti >= tokens.size()) fail("recipe has more tokens than the content");
            Token t = tokens[ti];
            if (!t.len) { int s = content[pos++]; if (!lc.len[s]) fail("literal has no code"); bw.put(lc.code[s], lc.len[s]); continue; }
            int ls = 0; while (ls < 28 && LBASE[ls + 1] <= t.len) ls++;
            int ds = 0; while (ds < 29 && DBASE[ds + 1] <= t.dist) ds++;
            if (!lc.len[257 + ls] || !dc.len[ds]) fail("match has no code");
            bw.put(lc.code[257 + ls], lc.len[257 + ls]); bw.put(uint32_t(t.len - LBASE[ls]), LEXT[ls]);
            bw.put(dc.code[ds], dc.len[ds]); bw.put(uint32_t(t.dist - DBASE[ds]), DEXT[ds]);
            pos += t.len;
        }
        if (!lc.len[256]) fail("no end-of-block code");
        bw.put(lc.code[256], lc.len[256]);
    }
    if (bw.n) bw.put(tail_pad, 8 - bw.n);
    return bw.out;
}

int main(int argc, char **argv) {
    if (argc == 5 && !strcmp(argv[1], "split")) {
        Bytes s = read_file(argv[2]);
        Parsed P = inflate_full(s);
        // stored blocks have no tokens: the replay still predicts tokens over their bytes, which are skipped.
        // To keep one token list for the whole stream, give stored bytes the predicted tokens (see below).
        bool has_stored = false;
        for (auto &b : P.blocks) if (b.type == 0) has_stored = true;
        int best_level = 0; Bytes best; size_t best_count = SIZE_MAX;
        for (int level = 4; level <= 9; level++) {
            size_t count; Bytes corr;
            if (has_stored) {
                // build the full token list: actual tokens for coded blocks, predicted ones inside stored blocks
                Predictor Pr(P.content, level);
                std::vector<Token> full; size_t ti = 0, bi = 0, inblock = 0, pos = 0, stored_end = 0;
                auto start_block = [&]() { while (bi < P.blocks.size() && ((P.blocks[bi].type == 0 && P.blocks[bi].stored_len == 0) || (P.blocks[bi].type != 0 && P.blocks[bi].ntokens == 0))) bi++; inblock = 0; if (bi < P.blocks.size() && P.blocks[bi].type == 0) stored_end = pos + P.blocks[bi].stored_len; };
                start_block();
                replay(Pr, [&](size_t q, Token pred) {
                    Token act;
                    if (bi < P.blocks.size() && P.blocks[bi].type == 0) {
                        act = pred;
                        size_t len = act.len ? act.len : 1;
                        if (q + len > stored_end) act = {0, 0}, len = 1;   // a token may not cross the stored block's end
                        pos = q + len;
                        if (pos == stored_end) { bi++; start_block(); }
                    } else {
                        act = P.tokens[ti++];
                        pos = q + (act.len ? act.len : 1);
                        if (++inblock == P.blocks[bi].ntokens) { bi++; start_block(); }
                    }
                    full.push_back(act);
                    return act;
                });
                if (ti != P.tokens.size()) fail("could not align stored blocks");
                corr = encode_corrections(P.content, full, level, count);
            } else {
                corr = encode_corrections(P.content, P.tokens, level, count);
            }
            if (count < best_count) { best_count = count; best = corr; best_level = level; }
        }
        Bytes recipe = {'R', u8(best_level)};
        vput(recipe, P.content.size()); vput(recipe, P.blocks.size());
        size_t header_bytes = 0, predicted = 0, dynamic = 0, ti = 0, pos = 0;
        for (auto &b : P.blocks) {
            if (b.type == 2) {
                Bytes hb; size_t hn;
                predict_header(P.tokens.data() + ti, b.ntokens, P.content.data() + pos, hb, hn);
                b.predicted = hn == b.header_bits && hb == b.header;
                predicted += b.predicted; dynamic++;
            }
            if (b.type == 0) pos += b.stored_len;
            else for (size_t k = 0; k < b.ntokens; k++, ti++) pos += P.tokens[ti].len ? P.tokens[ti].len : 1;
            recipe.push_back(u8(b.final | (b.type << 1) | (b.predicted << 3)));
            if (b.type == 0) { vput(recipe, b.stored_len); recipe.push_back(u8(b.stored_pad)); }
            else {
                vput(recipe, b.ntokens);
                if (b.type == 2 && !b.predicted) { vput(recipe, b.header_bits); recipe.insert(recipe.end(), b.header.begin(), b.header.end()); header_bytes += b.header.size(); }
            }
        }
        recipe.push_back(u8(P.tail_pad));
        recipe.insert(recipe.end(), best.begin(), best.end());
        Bytes back = write_stream(P.content, recipe);
        if (back != s) fail("rebuilt stream differs from the input");
        write_file(argv[3], P.content); write_file(argv[4], recipe);
        printf("{\"stream_bytes\": %zu, \"content_bytes\": %zu, \"blocks\": %zu, \"tokens\": %zu, \"level\": %d, "
               "\"corrections\": %zu, \"dynamic_blocks\": %zu, \"headers_predicted\": %zu, \"header_bytes\": %zu, \"correction_bytes\": %zu, \"recipe_bytes\": %zu, \"verified\": true}\n",
               s.size(), P.content.size(), P.blocks.size(), P.tokens.size(), best_level, best_count, dynamic, predicted, header_bytes,
               best.size(), recipe.size());
        return 0;
    }
    if (argc == 5 && !strcmp(argv[1], "join")) {
        write_file(argv[4], write_stream(read_file(argv[2]), read_file(argv[3])));
        return 0;
    }
    fprintf(stderr, "usage: reflate split STREAM CONTENT RECIPE | reflate join CONTENT RECIPE STREAM\n");
    return 2;
}
