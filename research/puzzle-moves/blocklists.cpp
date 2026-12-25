// Shortest move lists for every 3-byte block of a file, written out uncompressed.
//
// Puzzle: 24 bits on a 4 x 6 torus, layer rotations and XOR between layers
// (80 moves, six start states; every one of the 2^24 states can be reached).
// A breadth-first search from the start states gives every state one
// shortest list (the first found, moves tried in a fixed order).
//
//   blocklists c FILE VAR FIXED   lists of FILE: VAR  = start, moves..., 255 per block
//                                                FIXED = start, then DEPTH slots (255 = unused)
//   blocklists d VAR OUT          blocks back from a VAR list
//   blocklists D FIXED OUT        blocks back from a FIXED list
// Prints one JSON line with counts.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <set>
#include <vector>

static const int N = 24;
static const uint32_t FULL = 1u << N;

struct Move { uint32_t img[N]; };
static bool operator<(const Move& a, const Move& b) { return memcmp(a.img, b.img, sizeof a.img) < 0; }
struct Table { uint32_t t[3][256]; };
static Table table_of(const Move& m) {
    Table T;
    for (int b = 0; b < 3; b++)
        for (int v = 0; v < 256; v++) {
            uint32_t r = 0;
            for (int t = 0; t < 8; t++) if (v >> t & 1) r ^= m.img[8 * b + t];
            T.t[b][v] = r;
        }
    return T;
}
static inline uint32_t apply(const Table& T, uint32_t x) {
    return T.t[0][x & 255] ^ T.t[1][x >> 8 & 255] ^ T.t[2][x >> 16];
}

// The same moves as census.cpp, level "4x6, rotations + XOR".
static std::vector<Table> moves_4x6() {
    const int dims[2] = {4, 6}, stride[2] = {6, 1};
    auto coord = [&](int c, int a) { return c / stride[a] % dims[a]; };
    std::set<Move> out;
    for (int a = 0; a < 2; a++) {
        int b = 1 - a;
        for (int i = 0; i < dims[a]; i++)
            for (int s = 1; s < dims[b]; s++) {
                Move m;
                for (int c = 0; c < N; c++) {
                    int d = c;
                    if (coord(c, a) == i) { int cb = coord(c, b); d = c + ((cb + s) % dims[b] - cb) * stride[b]; }
                    m.img[c] = 1u << d;
                }
                out.insert(m);
            }
        for (int i = 0; i < dims[a]; i++)
            for (int j = 0; j < dims[a]; j++) {
                if (i == j) continue;
                Move m;
                for (int c = 0; c < N; c++) {
                    m.img[c] = 1u << c;
                    if (coord(c, a) == j) m.img[c] ^= 1u << (c + (i - j) * stride[a]);
                }
                out.insert(m);
            }
    }
    std::vector<Table> T;
    for (auto& m : out) T.push_back(table_of(m));
    return T;
}

static const uint32_t START[6] = {0, 1, 0x000FFF, 0x555555, 0xAAAAAA, FULL - 1};

static std::vector<uint8_t> slurp(const char* path) {
    FILE* f = fopen(path, "rb");
    if (!f) { perror(path); exit(1); }
    std::vector<uint8_t> d;
    uint8_t buf[1 << 16];
    size_t n;
    while ((n = fread(buf, 1, sizeof buf, f)) > 0) d.insert(d.end(), buf, buf + n);
    fclose(f);
    return d;
}
static void spit(const char* path, const std::vector<uint8_t>& d) {
    FILE* f = fopen(path, "wb");
    if (!f) { perror(path); exit(1); }
    fwrite(d.data(), 1, d.size(), f);
    fclose(f);
}

int main(int argc, char** argv) {
    if (argc < 4) { fprintf(stderr, "usage: see the top of blocklists.cpp\n"); return 1; }
    std::vector<Table> T = moves_4x6();
    int M = T.size();
    char mode = argv[1][0];

    if (mode == 'd' || mode == 'D') {
        std::vector<uint8_t> in = slurp(argv[2]), out;
        size_t p = 0;
        while (p < in.size()) {
            uint32_t x = START[in[p++]];
            if (mode == 'd') {
                while (in[p] != 255) x = apply(T[in[p++]], x);
                p++;
            } else {
                int depth = in[in.size() - 1];          // last byte of a FIXED list: slots per block
                if (p + depth > in.size() - 1) { p = in.size(); break; }
                for (int k = 0; k < depth; k++) if (in[p + k] != 255) x = apply(T[in[p + k]], x);
                p += depth;
                if (p == in.size() - 1) p++;
            }
            out.push_back(x); out.push_back(x >> 8); out.push_back(x >> 16);
        }
        spit(argv[3], out);
        return 0;
    }

    std::vector<uint8_t> depth(FULL, 255), via(FULL);
    std::vector<uint32_t> parent(FULL), frontier, next;
    for (int s = 0; s < 6; s++) { depth[START[s]] = 0; via[START[s]] = s; frontier.push_back(START[s]); }
    int deepest = 0;
    for (int k = 1; !frontier.empty(); k++) {
        next.clear();
        for (uint32_t x : frontier)
            for (int m = 0; m < M; m++) {
                uint32_t y = apply(T[m], x);
                if (depth[y] == 255) { depth[y] = k; parent[y] = x; via[y] = m; next.push_back(y); }
            }
        if (!next.empty()) deepest = k;
        frontier.swap(next);
    }

    std::vector<uint8_t> d = slurp(argv[2]), var, fixed;
    size_t nb = d.size() / 3;
    unsigned long long total = 0;
    std::vector<uint8_t> list;
    for (size_t i = 0; i < nb; i++) {
        uint32_t x = d[3 * i] | d[3 * i + 1] << 8 | d[3 * i + 2] << 16, y = x;
        list.clear();
        while (depth[y]) { list.push_back(via[y]); y = parent[y]; }
        uint8_t start = via[y];
        uint32_t z = START[start];                       // check: the list rebuilds the block
        for (size_t k = list.size(); k-- > 0;) z = apply(T[list[k]], z);
        if (z != x) { fprintf(stderr, "list does not rebuild block %zu\n", i); return 1; }
        var.push_back(start); fixed.push_back(start);
        for (size_t k = list.size(); k-- > 0;) { var.push_back(list[k]); fixed.push_back(list[k]); }
        for (int k = list.size(); k < deepest; k++) fixed.push_back(255);
        var.push_back(255);
        total += list.size();
    }
    fixed.push_back(deepest);
    spit(argv[3], var);
    spit(argv[4], fixed);
    printf("{\"moves_in_puzzle\": %d, \"deepest\": %d, \"blocks\": %zu, \"moves\": %llu, "
           "\"var_bytes\": %zu, \"fixed_bytes\": %zu}\n", M, deepest, nb, total, var.size(), fixed.size());
    return 0;
}
