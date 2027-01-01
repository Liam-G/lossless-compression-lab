#include "numbers.hpp"
#include <cstdio>
#include <random>
#include <string>
#include <functional>
// The product of the character probabilities of a cell against the mass of its value (equation 1 of the paper), for the formats the model knows.
// A cell that follows the format of its column must cost exactly: mass of the value / mass of all values that can be printed, times the learnt
// probability that the cell is not empty, times (1 - more) for every place where the text could have gone on beyond the line and did not.
static std::string trimmed(double v, int places) {
    char s[40];
    int k = snprintf(s, sizeof s, "%.*f", places, v);
    if (places) { while (s[k - 1] == '0') k--; if (s[k - 1] == '.') k--; }
    if (!strcmp(std::string(s, k).c_str(), "-0")) return "0";
    return std::string(s, k);
}
static void feed(NumberModel& n, const std::string& s) {
    n.begin();
    for (char ch : s) { n.predict(); if (n.observe((uint8_t)ch)) n.begin(); }
}
// probability of the text, and how often it passed a place where the line ends; -1 if the model is silent
static double cost(NumberModel& n, const std::string& s, uint8_t end, int& exits, double& leak) {
    n.begin();
    double p = 1;
    exits = 0;
    leak = 1;
    const int D = n.col[n.field].D;
    for (size_t i = 0; i <= s.size(); i++) {
        n.predict();
        if (!(n.alive[n.MIXTURE] > 0)) return -1;
        exits += n.whole && n.k == D && (n.dot || !D);
        // known and left as it is: where trailing zeros are dropped, the end of the cell after a zero keeps the mass of a value that is printed shorter
        if (i && i < s.size() && s[i - 1] == '0' && n.dot && n.k) leak *= 1 - n.M[n.MIXTURE][12] / n.alive[n.MIXTURE];
        const uint8_t ch = i < s.size() ? (uint8_t)s[i] : end;
        double m = 0;
        for (int q = 0; q < n.SYMBOLS; q++) if (n.symbol[q] == ch) m = n.M[n.MIXTURE][q];
        p *= m / n.alive[n.MIXTURE];
        if (i < s.size()) n.add(ch);
    }
    return p;
}
static int check(const char* name, const std::function<std::string(std::mt19937_64&)>& row, const std::function<std::string(int64_t, int)>& print, bool fix, int D,
                 const char* wrong, bool origins = false) {
    NumberModel n(true, origins);
    std::mt19937_64 r(3);
    for (int i = 0; i < 3000; i++) feed(n, row(r) + "\n");
    std::string lead = row(r);                              // the cells to the left of the last one, if any
    const size_t comma = lead.rfind(',');
    if (comma != std::string::npos) { n.begin(); for (size_t i = 0; i <= comma; i++) { n.predict(); if (n.observe((uint8_t)lead[i])) n.begin(); } }
    const NumberModel::Column& c = n.col[n.field];
    if (c.D != D || n.fixed(c) != fix) return printf("%s: format D=%d fixed=%d\n", name, c.D, (int)n.fixed(c)), 1;
    n.begin();
    const int64_t U = n.P10[D], top = n.P10[std::min(18 - D, c.whole + 2)] * U;
    auto mixed = [&](int64_t lo, int64_t hi) { double s = 0; for (int e = 0; e < n.EXPERTS; e++) if (n.on[e]) s += n.weight[e] * c.line[e].mass(lo - n.center[e], hi - n.center[e]); return s; };
    const double all = mixed(1 - top, top - 1);
    double worst = 0, least = 1, leaks = 0;
    int tried = 0;
    for (int t = 0; t < 4000; t++) {
        const int64_t v = t < 2000 ? (int64_t)(r() % 4001) - 2000 + n.center[n.ABOVE] : (int64_t)(r() % (2 * top - 1)) - (top - 1);
        if (std::abs(v) >= top) continue;
        const std::string s = print(v, D);
        int exits;
        double leak;
        const double p = cost(n, s, '\n', exits, leak), want = mixed(v, v) / all / (1 + c.empty) * std::pow(1 - c.more, exits) * leak;
        if (p < 0) return printf("%s: silent on %s\n", name, s.c_str()), 1;
        if (fix && leak != 1) return printf("%s: a leak in a padded column\n", name), 1;
        if (want > 1e-300) { worst = std::max(worst, std::fabs(p / want - 1)); tried++; least = std::min(least, leak); leaks += leak < 1; }
    }
    int exits;
    double leak;
    const double other = wrong ? cost(n, wrong, '\n', exits, leak) : 0;   // another spelling of a value has no mass of its own (or the model says nothing)
    if (worst > 1e-8 || tried < 1000 || other > 0) return printf("%s: worst %g in %d, %s has %g\n", name, worst, tried, wrong ? wrong : "", other), 1;
    printf("  %-26s %d decimals, %s: %d values, product = mass of the value within %.0e", name, D, fix ? "padded" : D ? "trimmed" : "whole", tried, worst);
    if (least < 1) printf("; %.0f%% of them have a zero inside the decimals and lose up to %.2f bits there", 100 * leaks / tried, -std::log2(least));
    printf("\n");
    if (least < 1) fprintf(stderr, "\"leak bits\": %.4f, \"leak share\": %.4f, ", -std::log2(least), leaks / tried);
    fprintf(stderr, "\"%s\": %.3g, ", name, worst);
    return 0;
}
int main() {
    std::normal_distribution<double> g(0, 30);
    auto fixed = [](int64_t v, int D) { char s[40]; snprintf(s, sizeof s, "%s%lld.%0*lld", v < 0 ? "-" : "", (long long)(std::abs(v) / NumberModel::P10[D]), D, (long long)(std::abs(v) % NumberModel::P10[D])); return std::string(s); };
    auto whole = [](int64_t v, int) { return std::to_string(v); };
    auto trim = [](int64_t v, int D) { return trimmed((double)v / (double)NumberModel::P10[D], D); };
    int bad = 0;
    bad += check("two decimals, padded", [&](std::mt19937_64& r) { char s[40]; snprintf(s, sizeof s, "%.2f", g(r) + 0.0); return std::string(s) == "-0.00" ? std::string("0.00") : std::string(s); }, fixed, true, 2, "1.5");
    bad += check("whole numbers", [&](std::mt19937_64& r) { return std::to_string((long long)std::llround(g(r) * 3)); }, whole, false, 0, "007");
    bad += check("three decimals, trimmed", [&](std::mt19937_64& r) { return trimmed(std::round(g(r) * 1000) / 1000 + 0.0, 3); }, trim, false, 3, nullptr);
    bad += check("second of two columns", [&](std::mt19937_64& r) { const long long x = (long long)(r() % 500); char s[60]; snprintf(s, sizeof s, "%lld,%.1f", x, 0.7 * (double)x + g(r) / 10 + 40); return std::string(s); }, fixed, true, 1, "-0.0");
    // origins: the weights are not made to sum to the mass they take the place of; how far off they are, per character, once an origin has opened
    for (int kind = 0; kind < 3; kind++) {
        NumberModel n;
        std::mt19937_64 r(5);
        std::vector<double> ratio;
        for (int i = 0; i < 6000; i++) {
            char s[60];
            const double u = (double)(r() >> 11) / 9007199254740992.0;
            const int k = kind == 0 ? snprintf(s, sizeof s, "%.15g\n", (double)(float)u) : kind == 1 ? snprintf(s, sizeof s, "%.17g\n", (double)(1 + r() % 3649) / 365) : snprintf(s, sizeof s, "%.15g\n", std::log((double)(100 + r() % 9900) / 100));
            n.begin();
            double before = -1;
            for (int j = 0; j < k; j++) {
                n.predict();
                if (n.alive[n.MIXTURE] > 0 && before > 0 && i >= 3000 && n.origins.shares > 0) ratio.push_back(n.alive[n.MIXTURE] / before);
                before = -1;
                if (n.alive[n.MIXTURE] > 0) for (int q = 0; q < n.SYMBOLS; q++) if (n.symbol[q] == (uint8_t)s[j]) before = n.M[n.MIXTURE][q];
                if (n.observe((uint8_t)s[j])) n.begin();
            }
        }
        std::sort(ratio.begin(), ratio.end());
        if (ratio.empty()) return printf("origins never opened\n"), 1;
        printf("  origins, %-22s mass after a character / mass given to it: %.3g at least, %.3g median, %.3g at most (%zu characters)\n",
               kind == 0 ? "32-bit float:" : kind == 1 ? "count / 365:" : "logarithm:", ratio.front(), ratio[ratio.size() / 2], ratio.back(), ratio.size());
        fprintf(stderr, "\"origins %d\": [%.4f, %.4f, %.4f]%s", kind, ratio.front(), ratio[ratio.size() / 2], ratio.back(), kind < 2 ? ", " : "");
    }
    return bad;
}
