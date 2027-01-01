// Numbers printed as text, predicted as numbers.
//
// A context mixer sees "19.99" as five characters. Here a few predictors guess the VALUE of the cell before it is read. Each has its
// own adaptive distribution of the error, on the line of the values that the column can print. The probability of the next character is
// the total probability of all values whose text starts with the characters read so far and that character:
//
//     P(next = s | read = t)  =  mass(values that print as t s ...) / mass(values that print as t ...)
//
// The values that share a prefix are a few intervals of the line (one for each possible number of further digits), so the sum costs a
// few differences of a cumulative distribution. Nothing is stored: every guess uses only cells that are already decoded.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <string>
#include <vector>
#include "cells.hpp"
#include "origins.hpp"

// ---------------------------------------------------------------- distribution of an integer error

struct ErrorLine {                                        // histogram with two bins per octave on both sides of zero, uniform inside a bin
    static constexpr int HALF = 124, BINS = 2 * HALF + 1; // bins ... -2 -1 | 0 | 1 2 ...
    static constexpr int64_t LAST = 6000000000000000000ll;
    double count[BINS], before[BINS + 1];
    double step = 1;                                      // a new observation counts this much; it grows, so that old ones fade

    ErrorLine() {
        for (int b = 0; b < BINS; b++) count[b] = 0.02 * std::pow(0.985, std::abs(b - HALF));
        count[HALF] = 0.1;
        sum();
    }
    static int bin(int64_t m) {                           // of a magnitude m >= 1, from 1
        if (m < 2) return 1;
        int e = 63 - __builtin_clzll((uint64_t)m);
        return 2 * e + (int)(m >> (e - 1) & 1);
    }
    static int64_t first(int b) { return b < 2 ? 1 : (int64_t)(2 + (b & 1)) << (b / 2 - 1); }   // smallest magnitude in a bin
    void sum() {
        double s = 0;
        for (int b = 0; b < BINS; b++) { before[b] = s; s += count[b]; }
        before[BINS] = s;
    }
    double same_side(int64_t a, int64_t z, int side) const {  // of the magnitudes a..z, 1 <= a <= z
        const int i = std::min(bin(a), HALF), j = std::min(bin(z), HALF);
        auto part = [&](int b, int64_t from, int64_t to) { return count[HALF + side * b] * ((double)(to - from) + 1) / (double)(first(b + 1) - first(b)); };
        if (i == j) return part(i, a, z);
        const double whole = side > 0 ? before[HALF + j] - before[HALF + i + 1] : before[HALF - i] - before[HALF - j + 1];
        return part(i, a, first(i + 1) - 1) + std::max(0.0, whole) + part(j, first(j), z);
    }
    double mass(int64_t lo, int64_t hi) const {           // of the errors lo..hi; no difference of nearly equal sums, it can be tiny
        if (hi < lo) return 0;
        lo = std::max(lo, -LAST); hi = std::min(hi, LAST);
        if (hi < lo) return 0;
        double s = lo <= 0 && hi >= 0 ? count[HALF] : 0;
        if (hi > 0) s += same_side(std::max<int64_t>(lo, 1), hi, 1);
        if (lo < 0) s += same_side(std::max<int64_t>(-hi, 1), -lo, -1);
        return s;
    }
    void learn(int64_t e) {
        int b = e ? bin(std::abs(e)) : 0, side = e < 0 ? -1 : 1;
        b = std::min(b, HALF - 2);
        if (b < 4) count[HALF + side * b] += step;
        else { count[HALF + side * b] += 0.6 * step; count[HALF + side * (b + 1)] += 0.2 * step; count[HALF + side * std::max(1, b - 1)] += 0.2 * step; }
        step *= 1.002;
        if (step > 1e6) { for (double& c : count) c /= step; step = 1; }
        sum();
    }
    void shift(int octaves2) {                            // the unit of the line got finer by 2^(octaves2 / 2)
        double old[BINS];
        std::copy(count, count + BINS, old);
        for (int b = 1; b <= HALF; b++)
            for (int side : {-1, 1}) {
                double& c = count[HALF + side * b];
                c = 0;
                if (b - octaves2 >= 1 && b - octaves2 <= HALF) c = old[HALF + side * (b - octaves2)];
                c += 1e-4 * step;
            }
        sum();
    }
};

// ---------------------------------------------------------------- online least squares

struct Regression {                                       // exponentially weighted normal equations, solved again after every row
    int n = 0, rows = 0;                                  // inputs, the first one constant; rows learnt
    double keep = 0.9998;
    std::vector<double> R, r, w, L, x, raw, old;          // raw: the inputs of this row, NONE if missing; old: the first rows, inputs and target
    std::vector<double> mid, width;                       // of every input and of the target, fixed after a few rows
    static constexpr int REPLAY = 256;

    void size(int m) {
        n = m;
        R.assign((size_t)m * m, 0); L = R;
        r.assign(m, 0); w = x = r;
        raw.assign(m, 1);
        mid.assign(m + 1, 0); width.assign(m + 1, 1);
    }
    double part(double v, int i) const { return is(v) ? std::min(std::max((v - mid[i]) / width[i], -1e4), 1e4) : 0; }
    double predict() {                                    // from raw
        double s = 0;
        x[0] = 1;
        for (int i = 1; i < n; i++) x[i] = part(raw[i], i);
        for (int i = 0; i < n; i++) s += w[i] * x[i];
        return s * width[n] + mid[n];
    }
    void add(double y) {
        for (int i = 0; i < n; i++) {
            for (int j = 0; j <= i; j++) R[i * n + j] = R[i * n + j] * keep + x[i] * x[j];
            r[i] = r[i] * keep + x[i] * y;
        }
    }
    void learn(double y) {
        rows++;
        if (rows <= REPLAY) {
            old.insert(old.end(), raw.begin(), raw.end());
            old.push_back(y);
        }
        if (rows <= REPLAY && (rows & (rows - 1)) == 0) {  // 1, 2, 4, ... rows: choose the units again and start over with them
            for (int i = 1; i <= n; i++) {
                double c = 0, m = 0, q = 0;
                for (int t = 0; t < rows; t++) { const double v = old[(size_t)t * (n + 1) + i]; if (is(v)) { c++; const double d = v - m; m += d / c; q += d * (v - m); } }
                mid[i] = m;
                width[i] = c > 1 && q > 1e-200 ? std::sqrt(q / c) : std::max(1.0, std::fabs(m));
            }
            std::fill(R.begin(), R.end(), 0.0);
            std::fill(r.begin(), r.end(), 0.0);
            for (int t = 0; t < rows; t++) {
                const double* v = &old[(size_t)t * (n + 1)];
                for (int i = 1; i < n; i++) x[i] = part(v[i], i);
                add((v[n] - mid[n]) / width[n]);
            }
            if (rows == REPLAY) std::vector<double>().swap(old);
        } else add(part(y, n));
        solve();
    }
    void solve() {
        for (int i = 0; i < n; i++)
            for (int j = 0; j <= i; j++) {
                double s = R[i * n + j] + (i == j ? 1e-3 + 1e-10 * R[i * n + i] : 0);
                for (int k = 0; k < j; k++) s -= L[i * n + k] * L[j * n + k];
                if (i == j) { if (!(s > 1e-12)) return; L[i * n + i] = std::sqrt(s); }
                else L[i * n + j] = s / L[j * n + j];
            }
        std::vector<double>& z = w;
        for (int i = 0; i < n; i++) { double s = r[i]; for (int k = 0; k < i; k++) s -= L[i * n + k] * z[k]; z[i] = s / L[i * n + i]; }
        for (int i = n - 1; i >= 0; i--) { double s = z[i]; for (int k = i + 1; k < n; k++) s -= L[k * n + i] * z[k]; z[i] = s / L[i * n + i]; }
    }
};

// ---------------------------------------------------------------- the last value and the mean of the rows that share a cell

struct Groups {                                           // of every column and every column to its left; a hash table that forgets
    struct Entry { uint32_t check = 0; float n = 0; double last = 0, mean = 0; };
    std::vector<Entry> entry = std::vector<Entry>(1 << 18);
    Entry& of(size_t column, size_t by, uint64_t key, uint32_t& check) {
        uint64_t h = (key ^ (column * 1000003 + by + 1) * 0x9E3779B97F4A7C15ull) * 0xC2B2AE3D27D4EB4Full;
        h ^= h >> 29;
        check = (uint32_t)(h >> 32) | 1;
        return entry[h & (entry.size() - 1)];
    }
};

// ---------------------------------------------------------------- the columns

struct NumberModel {
    enum { ABOVE, TREND, MEAN, FIT, HINT, FAST, NEAREST, SAME, GROUP, EXPERTS, MIXTURE = EXPERTS, ORIGIN, ROWS_OF_M };
    static constexpr int SYMBOLS = 13, LEFT = 14, PAST = 1024;                // 0-9 - . end
    static constexpr int64_t P10[19] = {1, 10, 100, 1000, 10000, 100000, 1000000, 10000000, 100000000, 1000000000, 10000000000, 100000000000,
                                        1000000000000, 10000000000000, 100000000000000, 1000000000000000, 10000000000000000,
                                        100000000000000000, 1000000000000000000};
    struct Column {
        double share = 0;                                 // of numbers among the recent cells
        double places[20] = {0}, cells = 0;               // how many cells had this many decimals
        double zeros = 0, shorter = 0;                    // cells that end in a zero after the point, cells with fewer decimals than usual
        int D = 0, whole = 1;                             // decimals of the line; longest whole part seen
        double more = 0.01;                               // share of cells with more decimals than D
        double empty = 0.001, led = 0;                    // share of empty cells, and of numbers after a space or a quote
        uint8_t end = ',';                                // what comes after the number
        int64_t last = 0, last2 = 0;
        double mean = 0, n = 0;
        ErrorLine line[EXPERTS];
        double score[EXPERTS] = {0};
        Regression ols, fast;
        std::vector<double> past;                         // ring of the last rows: inputs and target
        size_t seen = 0;
        double chosen = 0;                                // cells when the columns of the regression were chosen last
        std::vector<int> from, near;                      // columns of this row that the regression uses; the nearest ones with numbers
        double miss[2][LEFT];                             // mean log2 error of the last value and of the mean of the group, by the column that makes it
        Origins::Column origin;
    };
    std::vector<Column> col;
    std::vector<double> now, above, above2;               // values of the cells, NONE if not a number
    std::vector<uint64_t> key;                            // hashes of the cells of this row
    std::vector<std::vector<double>> history;             // ring of the last rows, for the choice of the columns
    size_t row_number = 0;
    Groups groups;
    Origins origins;
    Cells cells;
    size_t field = 0;
    bool active = false, given = false;
    double given_value = 0;                               // the value that a formula predicts
    int64_t center[EXPERTS];
    double weight[EXPERTS];
    bool on[EXPERTS];
    double same = NONE, group = NONE;
    const bool use_groups, use_origins;
    const unsigned without;                               // predictors left out of the mixture, one bit each, for the ablation
    explicit NumberModel(bool g = true, bool o = true, unsigned w = 0) : use_groups(g), use_origins(o), without(w) {}

    // the characters of this cell so far
    bool valid = true, negative = false, dot = false, led = false;
    uint8_t closed = 0;                                   // a space, quote or \r after the number
    int whole = 0, k = 0, extra = 0;                      // digits before the point, after it (up to D), and beyond D
    int64_t A = 0;                                        // the digits as one number, those beyond D dropped
    int length = 0, zeros = 0;                            // characters; zeros before the first other digit
    char text[40];
    uint64_t hash = 0;
    double M[ROWS_OF_M][SYMBOLS], alive[ROWS_OF_M];
    double plain[SYMBOLS], tail = 0;                      // the mixture without the origins; its mass after a digit beyond D
    uint8_t symbol[SYMBOLS];

    bool fixed(const Column& c) const { return c.D > 0 && c.zeros + 0.5 > c.shorter; }
    static int64_t to_line(double v) { return is(v) ? (int64_t)std::llround(std::min(std::max(v, -2e18), 2e18)) : 0; }

    void begin() {                                        // before the first byte of a cell
        if (col.size() <= field) col.resize(field + 1);
        if (now.size() < col.size()) { now.resize(col.size(), NONE); above.resize(col.size(), NONE); above2.resize(col.size(), NONE); key.resize(col.size(), 0); }
        valid = true; negative = dot = led = false; closed = 0; whole = k = extra = length = zeros = 0; A = 0; hash = 0;
        origins.begin();
        Column& c = col[field];
        active = c.share > 0.15 && c.cells >= 2;
        if (!active) return;
        const double unit = (double)P10[c.D];
        look_up(c);
        features(c);
        center[ABOVE] = c.last;
        center[TREND] = 2 * c.last - c.last2;
        center[MEAN] = to_line(c.mean * unit);
        center[FIT] = to_line(c.ols.predict() * unit);
        center[HINT] = given ? to_line(given_value * unit) : 0;
        c.fast.raw = c.ols.raw;
        center[FAST] = to_line(c.fast.predict() * unit);
        double y = 0;
        const bool near = nearest(c, y);
        center[NEAREST] = near ? to_line(y * unit) : 0;
        center[SAME] = is(same) ? to_line(same * unit) : 0;
        center[GROUP] = is(group) ? to_line(group * unit) : 0;
        std::fill(on, on + EXPERTS, true);
        on[HINT] = given; on[NEAREST] = near; on[SAME] = is(same); on[GROUP] = is(group);
        for (int e = 0; without && e < EXPERTS; e++) if (without >> e & 1) on[e] = false;
        double best = -1e300, s = 0;
        for (int e = 0; e < EXPERTS; e++) if (on[e]) best = std::max(best, c.score[e]);
        for (int e = 0; e < EXPERTS; e++) s += weight[e] = on[e] ? std::exp2(c.score[e] - best) : 0;
        for (int e = 0; e < EXPERTS; e++) weight[e] /= s * c.line[e].before[ErrorLine::BINS];
    }

    // the last value and the mean of the rows that agree with this one in a cell to the left; the column that did it best so far decides
    void look_up(Column& c) {
        same = group = NONE;
        if (!use_groups) return;
        double best[2] = {1e300, 1e300};
        for (int q = 0; q < LEFT && q < (int)field; q++) {
            uint32_t check;
            const Groups::Entry& g = groups.of(field, field - 1 - q, key[field - 1 - q], check);
            if (g.check != check) continue;
            if (c.miss[0][q] < best[0]) { best[0] = c.miss[0][q]; same = g.last; }
            if (c.miss[1][q] < best[1]) { best[1] = c.miss[1][q]; group = g.mean; }
        }
    }
    void remember(Column& c, double value) {
        const double unit = (double)P10[c.D];
        for (int q = 0; q < LEFT && q < (int)field; q++) {
            uint32_t check;
            Groups::Entry& g = groups.of(field, field - 1 - q, key[field - 1 - q], check);
            if (g.check != check) g = Groups::Entry{check, 0, value, value};
            else {
                c.miss[0][q] += (std::log2(1 + std::fabs(value - g.last) * unit) - c.miss[0][q]) * 0.02;
                c.miss[1][q] += (std::log2(1 + std::fabs(value - g.mean) * unit) - c.miss[1][q]) * 0.02;
            }
            g.n = std::min(g.n + 1, 255.0f);
            g.last = value;
            g.mean += (value - g.mean) / g.n;
        }
    }

    // the target of the past row whose inputs are closest, measured by what they mean for the regression
    bool nearest(const Column& c, double& y) const {
        const int n = c.ols.n, w = n + 1;
        const size_t rows = std::min<size_t>(c.seen, PAST);
        if (rows < 8) return false;
        double q[64], best = 1e300;
        for (int i = 1; i < n; i++) q[i] = (std::fabs(c.ols.w[i]) + 0.02) / c.ols.width[i];
        for (size_t t = 1; t <= rows; t++) {
            const double* v = &c.past[((c.seen - t) % PAST) * w];
            double d = 1e-9 * t;
            for (int i = 1; i < n && d < best; i++) {
                const bool a = is(v[i]), b = is(c.ols.raw[i]);
                const double z = a && b ? (v[i] - c.ols.raw[i]) * q[i] : a != b;
                d += z * z;
            }
            if (d < best) { best = d; y = v[n]; }
        }
        return true;
    }

    void features(Column& c) {
        if (!c.ols.n) {
            for (size_t f = field; f-- > 0 && c.near.size() < (size_t)LEFT;)
                if (col[f].share > 0.5) c.near.push_back((int)f);
            c.from = c.near;
            start(c);
        } else if (field > (size_t)LEFT && c.cells != c.chosen && (c.cells == 100 || c.cells == 400 || c.cells == 1600)) { c.chosen = c.cells; choose(c); }
        inputs(c, now, above, above2);
    }
    void start(Column& c) {
        const int n = 3 + (int)c.from.size() + (int)std::min<size_t>(c.from.size(), 4);
        c.ols = Regression(); c.fast = Regression();
        c.ols.size(n); c.fast.size(n);
        c.fast.keep = 0.99;
        c.past.assign((size_t)(n + 1) * PAST, 0);
        c.seen = 0;
    }
    void inputs(Column& c, const std::vector<double>& row, const std::vector<double>& up, const std::vector<double>& up2) const {
        std::vector<double>& x = c.ols.raw;
        auto at = [](const std::vector<double>& v, size_t f) { return f < v.size() ? v[f] : NONE; };
        int j = 1;
        x[j++] = at(up, field);
        x[j++] = at(up2, field);
        for (int f : c.from) x[j++] = at(row, f);
        for (size_t q = 0; q < c.from.size() && q < 4; q++) x[j++] = at(up, c.from[q]);
    }
    void train(Column& c, double value) {
        c.ols.learn(value);
        c.fast.raw = c.ols.raw;
        c.fast.x = c.ols.x;
        c.fast.learn(value);
        const int w = c.ols.n + 1;
        double* to = &c.past[(c.seen % PAST) * w];
        std::copy(c.ols.raw.begin(), c.ols.raw.end(), to);
        to[w - 1] = value;
        c.seen++;
    }
    // With more than LEFT columns to the left: the ones that explain most of this one in the last rows, one after the other (each time the
    // one that explains most of what is left), then the regression learns those rows again.
    void choose(Column& c) {
        std::vector<int> some;
        for (int f = 0; f < (int)field; f++) if (col[f].share > 0.5) some.push_back(f);
        if (some.size() <= (size_t)LEFT) return;
        const size_t rows = std::min<size_t>(row_number, PAST), m = some.size();
        std::vector<std::vector<double>> x(m + 1);         // standardised; the last one is the target
        std::vector<double> size(m + 1);
        for (size_t i = 0; i <= m; i++) {
            const size_t f = i < m ? (size_t)some[i] : field;
            std::vector<double>& v = x[i];
            double sum = 0, count = 0;
            for (size_t t = 0; t < rows; t++) {
                const std::vector<double>& r = history[(row_number - rows + t) % PAST];
                v.push_back(f < r.size() ? r[f] : NONE);
                if (is(v[t])) { sum += v[t]; count++; }
            }
            const double mean = sum / std::max(1.0, count);
            double q = 0;
            for (double& u : v) { u = is(u) ? u - mean : 0; q += u * u; }
            size[i] = q;
            if (q > 0) for (double& u : v) u /= std::sqrt(q);
        }
        std::vector<int> chosen;
        std::vector<bool> used(m, false);
        while (chosen.size() < (size_t)LEFT) {
            double best = 1e-4;                            // of what the target had at the start
            int at = -1;
            std::vector<double>& y = x[m];
            for (size_t i = 0; i < m; i++) {
                if (used[i]) continue;
                double xy = 0, xx = 0;
                for (size_t t = 0; t < rows; t++) { xy += x[i][t] * y[t]; xx += x[i][t] * x[i][t]; }
                if (xx > 1e-6 && xy * xy / xx > best) { best = xy * xy / xx; at = (int)i; }
            }
            if (at < 0) break;
            used[at] = true;
            chosen.push_back(some[at]);
            const std::vector<double> z = x[at];
            double zz = 0;
            for (double u : z) zz += u * u;
            for (size_t i = 0; i <= m; i++) {
                if (i < m && used[i]) continue;
                double s = 0;
                for (size_t t = 0; t < rows; t++) s += x[i][t] * z[t];
                s /= zz;
                for (size_t t = 0; t < rows; t++) x[i][t] -= s * z[t];
            }
        }
        for (int f : c.near) if (chosen.size() < (size_t)LEFT && !std::count(chosen.begin(), chosen.end(), f)) chosen.push_back(f);
        if (chosen == c.from) return;
        c.from = chosen;
        start(c);
        static const std::vector<double> none;
        for (size_t t = 0; t < rows; t++) {
            const size_t at = row_number - rows + t;
            const std::vector<double>& r = history[at % PAST];
            if (field >= r.size() || !is(r[field])) continue;
            inputs(c, r, t ? history[(at - 1) % PAST] : none, t > 1 ? history[(at - 2) % PAST] : none);
            c.ols.predict();
            train(c, r[field]);
        }
    }

    // the mass of the values lo..hi of the line, for one predictor
    double mass(const Column& c, int e, int64_t lo, int64_t hi) const { return hi < lo ? 0 : c.line[e].mass(lo - center[e], hi - center[e]); }
    double magnitudes(const Column& c, int e, int64_t lo, int64_t hi) const { return negative ? mass(c, e, -hi, -std::max<int64_t>(lo, 1)) : mass(c, e, lo, hi); }

    void row(const Column& c, int e, double* m) const {   // the mass of each possible next character for one predictor
        const bool fix = fixed(c);
        const int D = c.D, longest = std::min(18 - D, c.whole + 2);
        if (!dot) {
            const int64_t U = P10[D];
            for (int d = 0; d < 10; d++) {
                if (whole && A == 0) break;                // no digit follows a leading zero
                if (!whole && d == 0) { m[0] = magnitudes(c, e, 0, U - 1); continue; }
                const int64_t a = A * 10 + d;
                for (int more = 0; whole + 1 + more <= longest; more++) {
                    const int64_t w = P10[more] * U;
                    m[d] += magnitudes(c, e, a * w, (a + 1) * w - 1);
                }
            }
            if (!whole && !negative) m[10] = mass(c, e, 1 - P10[longest] * U, -1);
            if (whole) {
                if (D) m[11] = magnitudes(c, e, A * U + !fix, A * U + U - 1);
                if (!D || !fix) m[12] = magnitudes(c, e, A * U, A * U);
            }
        } else {
            const int64_t U = P10[D - k];
            if (k < D)
                for (int d = 0; d < 10; d++) {
                    const int64_t a = (A * 10 + d) * (U / 10);
                    m[d] = magnitudes(c, e, a + (!fix && d == 0), a + U / 10 - 1);
                }
            if (k == D || (!fix && k)) m[12] = magnitudes(c, e, A * U, A * U);
        }
        if (whole && k == D && (dot || !D)) {              // the line ends here, but some cells go on
            double s = 0;
            for (int q = 0; q < SYMBOLS; q++) s += m[q];
            for (int q = 0; q < SYMBOLS; q++) m[q] *= 1 - c.more;
            if (!D) m[11] = s * c.more;
            else for (int d = 0; d < 10; d++) m[d] = s * c.more / 10;
        }
    }

    void predict() {                                      // before every byte
        std::fill(alive, alive + ROWS_OF_M, 0.0);
        if (!active || !valid || closed) return;
        const Column& c = col[field];
        if (!length && !led && c.led > 0.5) return;
        for (int d = 0; d < 10; d++) symbol[d] = (uint8_t)('0' + d);
        symbol[10] = '-'; symbol[11] = '.'; symbol[12] = c.end;
        std::fill(&M[0][0], &M[0][0] + ROWS_OF_M * SYMBOLS, 0.0);
        double all = 0;
        std::fill(plain, plain + SYMBOLS, 0.0);
        if (!extra)
            for (int e = 0; e < EXPERTS; e++) {
                if (!on[e]) continue;
                row(c, e, M[e]);
                for (int q = 0; q < SYMBOLS; q++) { alive[e] += M[e][q]; plain[q] += weight[e] * M[e][q]; }
            }
        else {
            if (origins.guess.empty()) return;
            for (int d = 0; d < 10; d++) plain[d] = 0.08 * tail;
            plain[12] = 0.2 * tail;
        }
        for (double p : plain) all += p;
        if (!length) { plain[12] += all * c.empty; all += all * c.empty; }

        double* mix = M[MIXTURE];
        if (dot && k && !extra && all > 0 && use_origins) {
            const double ten = (double)P10[k], unit = (double)P10[c.D];
            const int64_t half = P10[c.D - k] / 16;
            auto density = [&](double v) {                // near a value, 1 on average
                if (half < 1) return 1.0;
                const int64_t at = to_line(v * unit);
                double s = 0;
                for (int e = 0; e < EXPERTS; e++) if (on[e]) s += weight[e] * magnitudes(c, e, at - half, at + half);
                return std::min(8.0, std::max(0.05, 8 * s / all));
            };
            origins.extend(c.origin, text, length, negative, (double)A / ten, 1 / ten, all, density, c.near, now);
        }
        for (int q = 0; q < SYMBOLS; q++) mix[q] = plain[q] * std::max(0.0, 1 - origins.shares);
        for (const Origins::Guess& g : origins.guess) {
            const char next = g.p.length > length ? g.p.text[length] : 0;
            const int q = !next ? 12 : next == '.' ? 11 : next == '-' ? 10 : next - '0';
            M[ORIGIN][q] += g.w;
        }
        for (int q = 0; q < SYMBOLS; q++) { alive[ORIGIN] += M[ORIGIN][q]; mix[q] += M[ORIGIN][q]; alive[MIXTURE] += mix[q]; }
    }

    // probability that the next bit is 1, from one row of M, or -1
    float bit(int e, int node, int done) const {
        if (alive[e] <= 0) return -1;
        double one = 0, zero = 0;
        for (int q = 0; q < SYMBOLS; q++) {
            const int s = symbol[q] | 256;
            if (s >> (8 - done) != node) continue;
            (s >> (7 - done) & 1 ? one : zero) += M[e][q];
        }
        const double floor = 2e-4 * alive[e];
        if (one + zero <= 0) return -1;
        return (float)((one + floor) / (one + zero + 2 * floor));
    }

    int place() const {                                   // column and position in the number, for the choice of mixer weights
        return (int)(field % 64) * 16 + (dot ? 8 + std::min(7, k) : std::min(7, length));
    }
    int step() const {                                    // position in the number or, once origins have a say, how sure they are; below 24
        if (alive[ORIGIN] <= 0) return std::min(15, length);
        const double sure = alive[ORIGIN] / alive[MIXTURE];
        return 16 + (sure > 0.1) + (sure > 0.3) + (sure > 0.6) + (sure > 0.9) + (sure > 0.97) + (sure > 0.99) + (sure > 0.999);
    }

    bool observe(uint8_t byte) {                          // true if the next byte starts a cell
        if (cells.ends(byte)) {
            finish(byte);
            if (byte == '\n') {
                if (history.size() < PAST) history.push_back(now); else history[row_number % PAST] = now;
                row_number++;
                above2.swap(above);
                above.swap(now);
                std::fill(now.begin(), now.end(), NONE);
                field = 0;
            } else field++;
            return true;
        }
        add(byte);
        return false;
    }
    void add(uint8_t byte) {
        hash = (hash ^ (byte + 1)) * 0x9E3779B97F4A7C15ull;
        hash ^= hash >> 29;
        if (closed) { valid = valid && (byte == ' ' || byte == '\r'); return; }
        if (byte == ' ' || byte == '"' || byte == '\'' || byte == '\r') {
            if (length) closed = byte; else led = true;
            return;
        }
        const int at = length++;
        if (at < 39) text[at] = (char)byte; else valid = false;
        if (!valid) return;
        const int D = field < col.size() ? col[field].D : 0;
        if (byte == '-') { if (at) valid = false; negative = true; }
        else if (byte == '.') { if (dot || !whole) valid = false; dot = true; }
        else if (byte >= '0' && byte <= '9') {
            if (byte == '0' && zeros == whole + k) zeros++;
            if (!dot) { if ((whole && A == 0) || whole >= 17 - D) { valid = false; return; } A = A * 10 + byte - '0'; whole++; }
            else if (k < D) { A = A * 10 + byte - '0'; k++; }
            else extra++;
            tail = extra > 1 ? tail * 0.08 : plain[byte - '0'];
        } else valid = false;
        if (valid) origins.observe(byte, at);
    }

    void finish(uint8_t byte) {
        if (col.size() <= field) begin();
        Column& c = col[field];
        key[field] = hash;
        const bool number = valid && whole && (!dot || k + extra > 0);
        if (c.cells == 0) for (auto& m : c.miss) std::fill(m, m + LEFT, 20.0);
        c.share += (number - c.share) * std::max(0.05, 1 / (c.cells + 2));
        c.empty += ((hash == 0) - c.empty) * 0.02;
        now[field] = NONE;
        if (!number) return;
        c.end = closed ? closed : byte;
        c.led += (led - c.led) * std::max(0.05, 1 / (c.cells + 1));
        const int places = k + extra;
        int64_t v = (negative ? -A : A) * P10[c.D - k];
        double value = 0;
        std::from_chars(text, text + length, value);
        now[field] = value;
        if (active) {
            double p[EXPERTS], mixed = 0;
            for (int e = 0; e < EXPERTS; e++) { p[e] = on[e] ? mass(c, e, v, v) : 0; mixed += weight[e] * p[e]; }
            for (int e = 0; e < EXPERTS; e++) {           // one that had nothing to say counts as good as the mixture
                ErrorLine& l = c.line[e];
                c.score[e] = 0.98 * c.score[e] + std::log2((on[e] ? p[e] / l.before[ErrorLine::BINS] : mixed) + 1e-30);
                if (!on[e]) continue;
                l.learn(std::min<int64_t>(std::max<int64_t>(v - center[e], -4000000000000000000ll), 4000000000000000000ll));
            }
            train(c, value);
        }
        if (use_origins) origins.learn(c.origin, text, length, whole + places - zeros, places, c.near, now);
        // the format
        c.cells++;
        c.places[std::min(places, 19)]++;
        c.whole = std::max(c.whole, whole);
        c.more += ((extra > 0) - c.more) * std::max(0.01, 1 / (c.cells + 2));
        if (places && text[length - 1] == '0') c.zeros++;
        if (places < c.D) c.shorter++;
        double s = 0;
        int D = 0;
        for (; D < 19; D++) if ((s += c.places[D]) >= 0.95 * c.cells) break;
        D = std::max(0, std::min(D, 17 - c.whole));
        if (D != c.D) {
            if (D > c.D) {
                const int64_t f = P10[D - c.D];
                v = to_line(value * (double)P10[D]);
                c.last *= f; c.last2 *= f;
                for (ErrorLine& l : c.line) l.shift((int)std::lround(2 * 3.3219281 * (D - c.D)));
            } else {
                const int64_t f = P10[c.D - D];
                v /= f; c.last /= f; c.last2 /= f;
                for (ErrorLine& l : c.line) l = ErrorLine();
            }
            c.D = D;
            c.shorter = 0;
            for (int q = 0; q < D; q++) c.shorter += c.places[q];
        }
        c.last2 = c.cells > 1 ? c.last : v;
        c.last = v;
        c.n = std::min(c.n + 1, 5000.0);
        c.mean += (value - c.mean) / c.n;
        remember(c, value);
    }
};
