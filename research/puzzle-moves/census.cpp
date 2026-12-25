// Exact census of a small puzzle: every one of the 2^24 states of 24 bits.
//
// A state is 24 bits laid on a torus.  A geometry is a way to fold the 24
// cells into 1 to 4 axes (24, 4x6, 2x3x4, ...).  Moves are
//   shift : the slab {axis a = i} is rotated by s cells along another axis b
//           (for one axis: the whole ring is rotated),
//   xor   : slab {axis a = i} ^= slab {axis a = j}.
// Every move is a reversible linear map on GF(2)^24.  A description is
//   flag(1 bit) + start state (log2 |S|) + number of moves k (Elias gamma of
//   k+1) + k moves (log2 M each),
// and the alternative is flag + 24 raw bits.
//
// For each "variety level" (a set of geometries and move kinds) the program
// finds, for every state, the least number of moves from a start state and
// the total probability of all move lists that end in it.
//
// Usage: census [file ...]   (files are cut into 3-byte blocks and priced)
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <map>
#include <set>
#include <string>
#include <vector>

static const int N = 24;
static const uint32_t FULL = (1u << N);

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

// Moves of one geometry, added to `out`.
static void add_moves(const std::vector<int>& dims, bool shifts, bool xors, std::set<Move>& out) {
    int nd = dims.size();
    std::vector<int> stride(nd, 1);
    for (int a = nd - 2; a >= 0; a--) stride[a] = stride[a + 1] * dims[a + 1];
    auto coord = [&](int c, int a) { return c / stride[a] % dims[a]; };
    if (shifts) {
        if (nd == 1) {
            for (int s = 1; s < N; s++) {
                Move m;
                for (int c = 0; c < N; c++) m.img[c] = 1u << ((c + s) % N);
                out.insert(m);
            }
        }
        for (int a = 0; a < nd; a++)
            for (int b = 0; b < nd; b++) {
                if (a == b) continue;
                for (int i = 0; i < dims[a]; i++)
                    for (int s = 1; s < dims[b]; s++) {
                        Move m;
                        for (int c = 0; c < N; c++) {
                            int d = c;
                            if (coord(c, a) == i) {
                                int cb = coord(c, b);
                                d = c + ((cb + s) % dims[b] - cb) * stride[b];
                            }
                            m.img[c] = 1u << d;
                        }
                        out.insert(m);
                    }
            }
    }
    if (xors)
        for (int a = 0; a < nd; a++)
            for (int i = 0; i < dims[a]; i++)
                for (int j = 0; j < dims[a]; j++) {
                    if (i == j) continue;
                    Move m;  // slab i ^= slab j
                    for (int c = 0; c < N; c++) {
                        m.img[c] = 1u << c;
                        if (coord(c, a) == j) m.img[c] ^= 1u << (c + (i - j) * stride[a]);
                    }
                    out.insert(m);
                }
}

static int gamma_len(unsigned v) { int l = 0; while (v >> (l + 1)) l++; return 2 * l + 1; }

struct Level {
    std::string name;
    std::vector<std::vector<int>> geoms;
    bool shifts, xors;
    int start_set;  // 0: six states, 1: all patterns of period 1, 2, 3, 4
};

static std::vector<uint32_t> start_states(int which) {
    std::set<uint32_t> s;
    if (which == 0) {
        s.insert(0); s.insert(FULL - 1);
        s.insert(0x555555); s.insert(0xAAAAAA);
        s.insert(0x000FFF); s.insert(1);
    } else {
        for (int p = 1; p <= 4; p++)
            for (int v = 0; v < (1 << p); v++) {
                uint32_t x = 0;
                for (int c = 0; c < N; c++) if (v >> (c % p) & 1) x |= 1u << c;
                s.insert(x);
            }
        s.insert(0x000FFF); s.insert(1);
    }
    return {s.begin(), s.end()};
}

int main(int argc, char** argv) {
    using G = std::vector<std::vector<int>>;
    G ring = {{24}};
    G one2d = {{4, 6}};
    G all2d = {{2, 12}, {12, 2}, {3, 8}, {8, 3}, {4, 6}, {6, 4}};
    G all = all2d;
    all.push_back({24});
    for (auto base : G{{2, 3, 4}, {2, 2, 6}, {2, 2, 2, 3}}) {
        std::sort(base.begin(), base.end());
        do all.push_back(base); while (std::next_permutation(base.begin(), base.end()));
    }
    std::vector<Level> levels = {
        {"ring 24, rotations", ring, true, false, 0},
        {"4x6, layer rotations", one2d, true, false, 0},
        {"4x6, rotations + XOR", one2d, true, true, 0},
        {"six 2-D foldings", all2d, true, true, 0},
        {"all 20 foldings, 1-D to 4-D", all, true, true, 0},
        {"all foldings, 24 start states", all, true, true, 1},
    };

    std::vector<std::vector<uint8_t>> files;
    for (int i = 1; i < argc; i++) {
        FILE* f = fopen(argv[i], "rb");
        if (!f) { perror(argv[i]); return 1; }
        std::vector<uint8_t> d(3 << 20);
        d.resize(fread(d.data(), 1, d.size(), f));
        fclose(f);
        d.resize(d.size() / 3 * 3);
        files.push_back(d);
    }

    printf("{\"levels\": [\n");
    for (size_t li = 0; li < levels.size(); li++) {
        const Level& L = levels[li];
        std::set<Move> ms;
        for (auto& g : L.geoms) add_moves(g, L.shifts, L.xors, ms);
        std::vector<Table> T;
        for (auto& m : ms) T.push_back(table_of(m));
        int M = T.size();
        double move_bits = std::log2((double)M);
        std::vector<uint32_t> S = start_states(L.start_set);
        double start_bits = std::log2((double)S.size());

        // Least number of moves to every state (the move set is closed under
        // inverses, so a state is at depth k when one of its neighbours is at k-1).
        std::vector<uint8_t> depth(FULL, 255);
        for (uint32_t s : S) depth[s] = 0;
        std::vector<uint64_t> at_depth = {S.size()};
        for (int k = 1; k < 255; k++) {
            uint64_t found = 0;
            #pragma omp parallel for reduction(+ : found) schedule(dynamic, 1 << 14)
            for (uint32_t y = 0; y < FULL; y++) {
                if (depth[y] != 255) continue;
                for (int m = 0; m < M; m++)
                    if (depth[apply(T[m], y)] == k - 1) { depth[y] = 254; found++; break; }
            }
            if (!found) break;
            #pragma omp parallel for
            for (uint32_t y = 0; y < FULL; y++) if (depth[y] == 254) depth[y] = k;
            at_depth.push_back(found);
        }
        uint64_t reached = 0;
        for (auto c : at_depth) reached += c;

        // Total probability of all move lists that end in each state, for the
        // lists short enough to matter (k * log2 M up to 30 bits).
        int K = std::min(12, (int)std::ceil(30.0 / move_bits));
        std::vector<double> cur(FULL, 0.0), nxt(FULL), prob(FULL, 0.0);
        for (uint32_t s : S) cur[s] = 1.0 / S.size();
        for (int k = 0; k <= K; k++) {
            double pk = std::ldexp(1.0, -gamma_len(k + 1));
            #pragma omp parallel for
            for (uint32_t y = 0; y < FULL; y++) prob[y] += pk * cur[y];
            if (k == K) break;
            #pragma omp parallel for schedule(static)
            for (uint32_t y = 0; y < FULL; y++) {
                double a = 0;
                for (int m = 0; m < M; m++) a += cur[apply(T[m], y)];
                nxt[y] = a / M;
            }
            cur.swap(nxt);
        }

        // Prices.  1 flag bit says "puzzle" or "raw".
        auto lmin = [&](uint32_t x) {
            if (depth[x] == 255) return 1e9;
            return 1 + start_bits + gamma_len(depth[x] + 1) + depth[x] * move_bits;
        };
        auto lsum = [&](uint32_t x) { return prob[x] > 0 ? 1 - std::log2(prob[x]) : 1e9; };
        const double RAW = 1 + N;
        uint64_t shorter_min = 0, shorter_sum = 0;
        double mean_min = 0, mean_sum = 0, kraft = 0, backs = 0;
        std::vector<uint64_t> saved(N + 2, 0);
        #pragma omp parallel for reduction(+ : shorter_min, shorter_sum, mean_min, mean_sum, kraft, backs)
        for (uint32_t x = 0; x < FULL; x++) {
            double a = lmin(x), b = lsum(x);
            if (a < N) { shorter_min++; backs += a - b; }
            if (b < N) shorter_sum++;
            mean_min += std::min(a, RAW);
            mean_sum += std::min(b, RAW);
            if (a < 1e8) kraft += std::exp2(-(a - 1));
        }
        for (uint32_t x = 0; x < FULL; x++) {
            double a = lmin(x);
            if (a < N) saved[(int)std::floor(N - a)]++;
        }

        printf(" {\"name\": \"%s\", \"geometries\": %zu, \"moves\": %d, \"move_bits\": %.4f, "
               "\"start_states\": %zu, \"reached\": %llu,\n",
               L.name.c_str(), L.geoms.size(), M, move_bits, S.size(), (unsigned long long)reached);
        printf("  \"at_depth\": [");
        for (size_t k = 0; k < at_depth.size(); k++) printf("%s%llu", k ? ", " : "", (unsigned long long)at_depth[k]);
        printf("],\n  \"shorter_than_raw\": %llu, \"shorter_with_all_lists\": %llu, "
               "\"mean_bits_uniform\": %.6f, \"mean_bits_uniform_all_lists\": %.6f,\n"
               "  \"kraft_sum_of_shortest\": %.6f, \"mean_bits_back\": %.4f, \"path_lengths_summed\": %d,\n",
               (unsigned long long)shorter_min, (unsigned long long)shorter_sum, mean_min / FULL,
               mean_sum / FULL, kraft, shorter_min ? backs / shorter_min : 0.0, K);
        printf("  \"saved_bits_histogram\": [");
        for (int g = 0; g <= N; g++) printf("%s%llu", g ? ", " : "", (unsigned long long)saved[g]);
        printf("],\n  \"files\": {");
        for (size_t fi = 0; fi < files.size(); fi++) {
            const auto& d = files[fi];
            size_t nb = d.size() / 3, hit = 0;
            double tot = 0, tot_sum = 0;
            std::map<uint32_t, uint32_t> seen;
            for (size_t i = 0; i < nb; i++) {
                uint32_t x = d[3 * i] | d[3 * i + 1] << 8 | d[3 * i + 2] << 16;
                double a = lmin(x);
                if (a < N) hit++;
                tot += std::min(a, RAW);
                tot_sum += std::min(lsum(x), RAW);
                seen[x]++;
            }
            double h = 0;
            for (auto& kv : seen) h -= kv.second * std::log2((double)kv.second / nb);
            printf("%s\"%s\": {\"blocks\": %zu, \"shorter\": %zu, \"mean_bits\": %.4f, "
                   "\"mean_bits_all_lists\": %.4f, \"block_entropy\": %.4f}",
                   fi ? ", " : "", argv[fi + 1], nb, hit, tot / nb, tot_sum / nb, h / nb);
        }
        printf("}}%s\n", li + 1 < levels.size() ? "," : "");
        fflush(stdout);
    }
    printf("]}\n");
    return 0;
}
