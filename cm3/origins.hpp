// Where a long number comes from.
//
// Many cells with nine or more digits are a simple thing printed at length: a 32-bit float, 5/12, the logarithm of 37, a count divided
// by another cell of the row. Such numbers form a lattice much coarser than the printed digits. While the digits are read, the points of
// the lattice that still agree with them are few, soon one, and the rest of the number can be told.
//
// An origin has a share: how often it explained a cell of the column so far. A point of its lattice weighs
//     share * (mass of the values with these first digits) * (spacing of the lattice / width of the values with these first digits)
// so digits that agree with a point by chance do not count as evidence, and nothing has to be declared in a header.
#pragma once
#include <algorithm>
#include <charconv>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <numeric>
#include <vector>

constexpr double NONE = 1e300;                            // a missing value
static inline bool is(double v) { return v < 1e299 && v > -1e299; }

struct Print {                                            // a number as text
    enum { SIGNIFICANT, SHORTEST, PLACES, SHORTEST32, STYLES };
    char text[40];
    int length = 0;
    void put(double v, int style, int digits, int places) {
        char* end = text + sizeof text;
        std::to_chars_result r{end, std::errc()};
        if (style == SIGNIFICANT) r = std::to_chars(text, end, v, std::chars_format::general, digits);
        else if (style == SHORTEST) r = std::to_chars(text, end, v, std::chars_format::fixed);
        else if (style == PLACES) r = std::to_chars(text, end, v, std::chars_format::fixed, places);
        else r = std::to_chars(text, end, (float)v, std::chars_format::fixed);
        length = r.ec == std::errc() ? (int)(r.ptr - text) : 0;
    }
    bool same(const char* t, int n) const { return length == n && !std::memcmp(text, t, n); }
};

struct Origins {
    enum { SEEN, NEW, SQRT, LOG, LOG10, FLOAT, DOUBLE, ROW, KINDS = ROW + 14 };   // fraction with a known or a new denominator, functions of a
    static constexpr int MANY = 64, LARGEST = 4096;                               // short decimal, binary numbers, count / a cell of the row
    struct Column {
        double hits[KINDS] = {0}, cells = 0;
        float votes[KINDS][Print::STYLES] = {{0}};           // how often a way to print it gave the cell
        int style[KINDS] = {0}, digits[KINDS] = {0};      // digits: decimals inside the function
        bool single[KINDS] = {false};                     // rounded to a 32-bit float before it was printed
        int significant = 9, places = 0;                  // most digits seen, decimals of the last long cell
        std::vector<float> denominator;                   // how often
        std::vector<int> known;
    };
    struct Guess { double w; Print p; int kind; };
    std::vector<Guess> guess;
    bool open[KINDS];
    double shares = 0;                                    // of the origins that are open

    void begin() { guess.clear(); std::fill(open, open + KINDS, false); shares = 0; }

    static double inverse(int kind, double v) { return kind == SQRT ? v * v : kind == LOG ? std::exp(v) : std::pow(10.0, v); }
    static double function(int kind, double x) { return kind == SQRT ? std::sqrt(x) : kind == LOG ? std::log(x) : std::log10(x); }

    // Whole numbers from first up to end can be counted in a double: above 2^53 adding 1 changes nothing and the loop would not end.
    static bool exact(double first, double end) { return std::fabs(first) < 9007199254740992.0 && end < 9007199254740992.0; }

    // The cells that start with this text have a magnitude in lo .. lo + w. mass: of these cells; near(v): their density at v, 1 on average.
    template <class F> void extend(const Column& c, const char* text, int length, bool negative, double lo, double w, double mass, const F& near,
                                   const std::vector<int>& from, const std::vector<double>& now) {
        const double hi = lo + w;
        auto add = [&](int kind, double v, double part) {
            Guess g;
            g.kind = kind;
            if (c.single[kind]) v = (float)v;
            g.p.put(negative ? -v : v, c.style[kind], c.significant, c.places);
            if (g.p.length < length || std::memcmp(g.p.text, text, length)) return;
            g.w = c.hits[kind] / (c.cells + 1) * mass * part * near(v);
            guess.push_back(g);
        };
        auto start = [&](int kind) { open[kind] = true; shares += c.hits[kind] / (c.cells + 1); };
        for (int kind = 0; kind < KINDS; kind++) {
            if (open[kind] || c.hits[kind] <= 0) continue;
            if (kind == SEEN) {
                double points = 0, all = 0;
                for (int q : c.known) all += c.denominator[q];
                size_t few = 0;
                for (; few < c.known.size() && points < MANY; few++) points += c.known[few] * w + 1;
                if (few < c.known.size() && w > 1e-5) continue;
                start(kind);
                for (int q : c.known) {
                    const double first = std::ceil(lo * q - 1e-9), end = hi * q + 1e-9;
                    if (!exact(first, end)) continue;
                    for (double p = first; p < end; p++)
                        if (p > 0 && std::gcd((int64_t)p, (int64_t)q) == 1) add(kind, p / q, c.denominator[q] / all / (q * w));
                }
            } else if (kind == NEW) {
                if (w > 1.1e-5) continue;
                start(kind);
                for (int q = 2; q <= LARGEST; q++) {
                    const double p = std::ceil(lo * q - 1e-9);
                    if (p > 0 && p < hi * q + 1e-9 && c.denominator[q] == 0 && std::gcd((int64_t)p, (int64_t)q) == 1) add(kind, p / q, 0.12 / q / (q * w));
                }
            } else if (kind < FLOAT) {
                const double ten = std::pow(10.0, c.digits[kind]);
                double a = inverse(kind, negative ? -lo : lo) * ten, b = inverse(kind, negative ? -hi : hi) * ten;
                if (a > b) std::swap(a, b);
                if (!(b - a < MANY) || b > 1e12) continue;
                start(kind);
                for (double m = std::ceil(a - 1e-6); m <= b + 1e-6; m++)
                    if (m > 0) add(kind, std::fabs(function(kind, m / ten)), 1 / (b - a));
            } else if (kind < ROW) {
                if (lo <= 0) continue;
                const double step = std::ldexp(1.0, std::ilogb(lo) - (kind == FLOAT ? 23 : 52));
                if (w / step > MANY) continue;
                start(kind);
                if (kind == FLOAT) {
                    float f = std::nextafter((float)lo, 0.0f);
                    for (int q = 0; q < 2 * MANY + 4 && f <= hi; q++, f = std::nextafter(f, 1e38f)) add(kind, f, step / w);
                } else {
                    double f = std::nextafter(lo, 0.0);
                    for (int q = 0; q < 2 * MANY + 4 && f <= hi; q++, f = std::nextafter(f, 1e300)) add(kind, f, step / w);
                }
            } else {
                const size_t s = kind - ROW;
                const double q = s < from.size() ? std::fabs(now[from[s]]) : NONE;
                if (!is(q) || q < 2 || q > 1e9 || q != std::floor(q)) { open[kind] = true; continue; }
                if (q * w > MANY) continue;
                start(kind);
                const double first = std::ceil(lo * q - 1e-7), end = hi * q + 1e-7;
                if (exact(first, end))
                    for (double p = first; p < end; p++) if (p > 0) add(kind, p / q, 1 / (q * w));
            }
        }
    }

    void observe(uint8_t byte, int at) {                  // the character number `at` of the cell: the guesses that said it stay
        size_t n = 0;
        for (size_t g = 0; g < guess.size(); g++)
            if (guess[g].p.length > at && (uint8_t)guess[g].p.text[at] == byte) { if (n != g) guess[n] = guess[g]; n++; }
        guess.resize(n);
    }

    template <class F> int fraction(Column& c, double size, double off, bool single, const F& says) {
        double x = size, a0 = 0, a1 = 1, b0 = 1, b1 = 0;  // continued fraction
        for (int t = 0; t < 12; t++) {
            const double k = std::floor(x), a = k * a1 + a0, b = k * b1 + b0;
            if (b > LARGEST || a > 1e12 || b * b * off * 100 > 1) return -1;
            a0 = a1; a1 = a; b0 = b1; b1 = b;
            if (std::fabs(a / b - size) <= off) {
                if (b < 2 || !says(SEEN, a / b, single)) return -1;
                const int q = (int)b;
                if (c.denominator.empty()) c.denominator.assign(LARGEST + 1, 0);
                const bool before = c.denominator[q] > 0;
                c.style[NEW] = c.style[SEEN];
                c.single[NEW] = c.single[SEEN];
                if (!before) c.known.push_back(q);
                c.denominator[q]++;
                size_t j = std::find(c.known.begin(), c.known.end(), q) - c.known.begin();   // the frequent ones first
                for (; j && c.denominator[c.known[j - 1]] < c.denominator[q]; j--) std::swap(c.known[j], c.known[j - 1]);
                return before ? SEEN : NEW;
            }
            if (x - k < 1e-12) return -1;
            x = 1 / (x - k);
        }
        return -1;
    }

    // a finished cell, a number with so many significant digits and decimals
    void learn(Column& c, const char* text, int length, int significant, int places, const std::vector<int>& from, const std::vector<double>& now) {
        if (++c.cells > 1000) { c.cells /= 2; for (double& h : c.hits) h /= 2; }
        if (significant < 6 || length >= 39 || !places) return;
        c.significant = std::min(17, std::max(c.significant, significant));
        const int usual = c.places;                       // decimals of the cell before: that many decimals is a style only if it is a habit
        c.places = places;
        double v = 0;
        std::from_chars(text, text + length, v);
        const double size = std::fabs(v);
        if (!(size > 1e-12 && size < 1e12)) return;
        Print p;
        auto says = [&](int kind, double u, bool single) {   // does this value print as the cell?
            if (single) u = (float)u;
            bool any = false;
            float* const vote = c.votes[kind];
            for (int style = 0; style < (kind == FLOAT ? 4 : 3); style++) {
                p.put(v < 0 ? -u : u, style, c.significant, style == Print::PLACES ? usual : places);
                const bool yes = p.same(text, length);
                any |= yes;
                vote[style] = 0.98f * vote[style] + yes;
            }
            if (!any) return false;
            c.style[kind] = (int)(std::max_element(vote, vote + Print::STYLES) - vote);
            c.single[kind] = single;
            return true;
        };
        int found = -1;
        for (int single = 0; single < 2 && found < 0; single++) {
            const double off = 0.6 * std::pow(10.0, -places) + (single ? 6e-8 : 1e-15) * size;   // rounding; a point must be 50 times rarer than that
            double most = 0;
            for (size_t s = 0; s < from.size() && s < KINDS - ROW; s++) {
                const double q = std::fabs(now[from[s]]);
                if (!is(q) || q < 2 || q > 1e9 || q != std::floor(q) || q * off * 50 > 1) continue;
                const double m = std::round(size * q);
                if (m > 0 && std::fabs(size * q - m) < off * q && c.hits[ROW + s] + 1 > most && says(ROW + (int)s, m / q, single)) { found = ROW + (int)s; most = c.hits[found] + 1; }
            }
            if (found < 0) found = fraction(c, size, off, single, says);
            for (int kind = SQRT; found < 0 && kind < FLOAT; kind++) {
                if (kind == SQRT && v < 0) continue;
                const double x = inverse(kind, v), dx = off * (kind == SQRT ? 2 * size : kind == LOG ? x : 2.302585 * x);
                if (!(x > 1e-6 && x < 1e9)) continue;
                double ten = 1;
                for (int d = 0; d <= 4 && dx * ten * 50 < 1; d++, ten *= 10) {
                    const double m = std::round(x * ten);
                    if (m < 1 || std::fabs(x * ten - m) > dx * ten + 1e-9 * m) continue;
                    if (says(kind, std::fabs(function(kind, m / ten)), single)) { found = kind; c.digits[kind] = std::max(c.digits[kind], d); }
                    break;
                }
            }
        }
        if (significant < 8) { if (found >= 0) c.hits[found]++; return; }
        if (found < 0 && says(FLOAT, size, true)) found = FLOAT;
        if (found < 0 && significant >= 16 && says(DOUBLE, size, false)) found = DOUBLE;
        if (found >= 0) c.hits[found]++;
    }
};
