// The optimal recursive tree for every 24-bit number: add a small number, factor, replace every prime by its index,
// and describe each index the same way, down to small literals. Dynamic programming finds the cheapest tree for every n.
//
//   node(n) = LITERAL: size class, then the remaining bits
//           | FACTOR : number of prime factors, then node(index of p) for every prime (the order is not charged)
//           | ADD d  : d in -R..R, then FACTOR(n + d)
//
// The probabilities of the choices are refitted to the numbers being coded until they stop changing, and are given away
// free. Both favour the method. The decoder would recompute the primes; their table is not charged either.
//
//   recursive_index R FILE|random|planted     bits per 24-bit word: with the tree for every word, and with the choice to leave it
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iterator>
#include <random>
#include <vector>
using namespace std;
static const uint32_t N = 1u << 24;
static vector<uint32_t> spf, pidx;
static vector<float> C, F;
static int R;
static bool FORCE;                         // every word must use the tree
enum { LIT, FAC, ADD };
struct Table { double op[3], top[3], cls[25], cnt[25]; };
static Table P;
static inline int bl(uint32_t n) { int k = 0; while (n) k++, n >>= 1; return k; }
static double lg2fact[25];

static double factor_cost(uint32_t n, int* m_out = nullptr) {
    double c = 0; int m = 0, run = 0; uint32_t prev = 0; double order = 0;
    while (n > 1) {
        uint32_t p = spf[n]; n /= p; m++;
        c += C[pidx[p]];
        if (p == prev) run++; else { order -= lg2fact[run]; run = 1; prev = p; }
    }
    order -= lg2fact[run];
    if (m_out) *m_out = m;
    order += lg2fact[m];                      // the order of the factors carries no information: refund it
    return P.cnt[m] + max(0.0, c - order);
}
static double lit(uint32_t n) { int k = bl(n); return P.cls[k] + (k > 1 ? k - 1 : 0); }
static void solve() {
    for (uint32_t n = 0; n < N; n++) C[n] = (float)(P.op[LIT] + lit(n));
    const double addc = P.op[ADD] + log2(2.0 * R);
    F[0] = F[1] = 1e9f;
    // F(n) needs C(index) with index < n/2 for n > 100; C(i) needs F up to i + R
    uint32_t done = 1;
    for (uint32_t n = 2; n < N; n++) {
        F[n] = (float)factor_cost(n);
        for (; done + R <= n || (n == N - 1 && done < N); done++) {
            double best = min<double>(C[done], P.op[FAC] + F[done]);
            if (R) for (int d = -R; d <= R; d++) {
                int64_t t = (int64_t)done + d;
                if (d && t >= 2 && t <= n) best = min(best, addc + F[t]);
            }
            C[done] = (float)best;
        }
    }
}
struct Count { double op[3] = {1, 1, 1}, top[3] = {1, 1, 1}, cls[25], cnt[25]; Count() { for (auto& v : cls) v = .5; for (auto& v : cnt) v = .5; } };
static void walk(uint32_t n, Count& k, int depth);
static void walk_fac(uint32_t n, Count& k, int depth) {
    int m = 0;
    for (uint32_t t = n; t > 1; t /= spf[t]) { m++; walk(pidx[spf[t]], k, depth + 1); }
    k.cnt[m]++;
}
static int pick(uint32_t n, bool top, uint32_t& target, double& cost) {
    const double* op = top ? P.top : P.op;
    double best = top ? (FORCE ? 1e9 : op[LIT] + 24) : op[LIT] + lit(n); int o = LIT; target = n;
    if (n >= 2 && op[FAC] + F[n] < best) best = op[FAC] + F[n], o = FAC;
    for (int d = -R; d <= R; d++) {
        int64_t t = (int64_t)n + d;
        if (d && t >= 2 && t < N && op[ADD] + log2(2.0 * R) + F[t] < best) best = op[ADD] + log2(2.0 * R) + F[t], o = ADD, target = (uint32_t)t;
    }
    cost = best;
    return o;
}
static int deepest;
static void walk(uint32_t n, Count& k, int depth) {
    deepest = max(deepest, depth);
    uint32_t t; double c; int o = pick(n, false, t, c);
    k.op[o]++;
    if (o == LIT) k.cls[bl(n)]++; else walk_fac(o == ADD ? t : n, k, depth);
}
static void norm(const double* c, double* out, int n) { double s = 0; for (int i = 0; i < n; i++) s += c[i]; for (int i = 0; i < n; i++) out[i] = -log2(c[i] / s); }

int main(int argc, char** argv) {
    if (argc != 3) return 1;
    R = atoi(argv[1]);
    for (int i = 2; i < 25; i++) lg2fact[i] = lg2fact[i - 1] + log2(i);
    spf.assign(N, 0); pidx.assign(N, 0);
    uint32_t np = 0;
    for (uint32_t i = 2; i < N; i++) {
        if (!spf[i]) { for (uint64_t j = i; j < N; j += i) if (!spf[j]) spf[j] = i; }
        if (spf[i] == i) pidx[i] = ++np;
    }
    C.resize(N); F.resize(N);
    vector<uint32_t> w;
    mt19937 rng(5);
    string in = argv[2];
    if (in == "random") for (int i = 0; i < 200000; i++) w.push_back(rng() >> 8);
    else if (in == "planted") {               // products of a few primes whose indices are small products again
        vector<uint32_t> pr; for (uint32_t i = 2; i < 200; i++) if (spf[i] == i && pidx[i] <= 16) pr.push_back(i);
        while (w.size() < 200000) { uint64_t n = 1; while (true) { uint32_t p = pr[rng() % pr.size()]; if (n * p >= N) break; n *= p; } w.push_back((uint32_t)n); }
    } else {
        ifstream f(in, ios::binary); vector<uint8_t> d(600000); f.read((char*)d.data(), d.size()); d.resize(f.gcount());
        for (size_t i = 0; i + 2 < d.size(); i += 3) w.push_back(d[i] << 16 | d[i + 1] << 8 | d[i + 2]);
    }
    double total = 0, last, treeonly = 1e300, uniform = 24;
    Count k;
    size_t wins = 0; double bestsave = 0; uint32_t bestn = 0;
    auto em = [&](int rounds) {
        last = 1e300;
        for (int it = 0; it < rounds; it++) {
            solve();
            k = Count(); total = 0; deepest = 0; wins = 0; bestsave = 0;
            for (uint32_t n : w) {
                uint32_t t; double c; int o = pick(n, true, t, c);
                total += c; k.top[o]++;
                if (c < uniform) wins++;
                if (uniform - c > bestsave) bestsave = uniform - c, bestn = n;
                if (o != LIT) walk_fac(o == ADD ? t : n, k, 1);
            }
            if (fabs(last - total) < 1e-5 * total) break;
            last = total;
            norm(k.op, P.op, 3); norm(k.top, P.top, 3); norm(k.cls, P.cls, 25); norm(k.cnt, P.cnt, 25);
            if (FORCE) { double z = k.top[1] + k.top[2]; P.top[1] = -log2(k.top[1] / z); P.top[2] = -log2(k.top[2] / z); }
        }
        return total;
    };
    // the fit is a local search, so it starts from "adding is common" and from "adding is rare"
    Table best;
    FORCE = true;
    for (double add : {1.0, 6.0, 14.0}) {
        for (auto* q : {P.op, P.top}) { q[LIT] = 1; q[FAC] = 2; q[ADD] = add; }
        for (int i = 0; i < 25; i++) P.cls[i] = log2(25), P.cnt[i] = i ? min(24, i) * 0.8 + 0.8 : 20;
        double t = em(25);
        if (t < treeonly) treeonly = t, best = P;
        if (!R) break;
    }
    P = best;
    FORCE = false;                            // now a word may also stay as it is
    P.top[LIT] = 1; P.top[FAC] += 1; P.top[ADD] += 1;
    em(25);
    // what plain symbol statistics reach: adaptive order-0 over the three byte positions
    double h = 0; vector<vector<double>> cnt(3, vector<double>(256, .5));
    for (uint32_t n : w) for (int b = 0; b < 3; b++) { int v = n >> (16 - 8 * b) & 255; double sum = 0; for (double q : cnt[b]) sum += q; h -= log2(cnt[b][v] / sum); cnt[b][v]++; }
    printf("{\"input\": \"%s\", \"R\": %d, \"words\": %zu, \"tree_for_every_word\": %.3f, \"tree_or_as_is\": %.3f, \"byte_statistics\": %.3f, \"share_shorter_than_24\": %.4f, "
           "\"used_tree\": %.4f, \"best_saving_bits\": %.2f, \"best_word\": %u, \"depth\": %d}\n",
           in.substr(in.find_last_of('/') + 1).c_str(), R, w.size(), treeonly / w.size(), total / w.size(), h / w.size(), (double)wins / w.size(),
           1 - k.top[LIT] / (k.top[0] + k.top[1] + k.top[2]), bestsave, bestn, deepest);
}
