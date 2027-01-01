// CM3: a context-mixing compressor with optional table contexts and side information ("hints").
//
// Every bit is predicted by about thirty hashed contexts, two match models and, optionally, a small LSTM. Seven gated
// linear mixers combine the predictions in the logistic domain, an eighth combines the mixers, adaptive probability maps
// refine the result, and a 32-bit binary arithmetic coder writes it.
//
//     cm3 FILE            print the ideal code length, write nothing
//     cm3 c IN OUT        compress
//     cm3 d IN OUT        decompress
//
// The archive holds the length, four bytes of a SHA-256 over the settings and the input, and the code. It does NOT hold the settings: decode
// with the same environment, the same binary and the same CPU type, because the model uses floating point. If one of
// them differs, or the archive is damaged, the check fails and nothing is written.
//
//     CM3_BITS            log2 of the buckets per context table (64 bytes each)
//     CM3_SIZES           exceptions to CM3_BITS, "name:bits,..."
//     CM3_ADD             extra contexts, "name,...": w1o2 st1 st2 o3w s24 o10 h20 (text), cf cfp cfa cfl cfn cra (table
//                         columns), h hf ho (first hint), hb hbf hbo (second hint)
//     CM3_COLMIX=1        one more mixer, selected by the table column
//     CM3_NUMBERS=7       predict the numbers of a table as numbers (numbers.hpp): 1 + 2 for the rows that share a cell + 4 for the origins of
//                         long numbers. Includes CM3_QUOTES.
//     CM3_QUOTES=1        a delimiter inside quotes does not end a field; tables delimited by | or spaces (cells.hpp)
//     CM3_LSTM            LSTM cells (0: none)
//     CM3_HINT            "field:count,...": these fields have 1 or 2 hints each. A hint is a guess of the field that the decoder can
//                         compute by itself, one per line, in the order of the fields. c and cost modes read them from CM3_HINT_PATH.
//                         d mode asks for them: before such a field it writes to stdout a 4-byte count and the bytes decoded since it
//                         last asked, then reads the lines from stdin.
#include <algorithm>
#include <charconv>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <string>
#include <vector>

#include "columns.hpp"
#include "io.hpp"
#include "lstm.hpp"
#include "numbers.hpp"
#include "sha256.hpp"

// ---------------------------------------------------------------- arithmetic in the logistic domain

static float RATE[1024], STRETCH[4096];

static inline float clampp(float p) { return std::min(std::max(p, 1.0f / 4096), 1.0f - 1.0f / 4096); }
static inline float stretch(float p) { p = clampp(p); return std::log(p / (1 - p)); }
static inline float squash(float x) { return 1.0f / (1.0f + std::exp(-x)); }
static inline float st(float p) {                                                    // stretch, from a table
    int q = (int)(p * 4096);
    q = std::min(std::max(q, 0), 4095);
    return STRETCH[q];
}
static inline double cost(float p, int bit, float edge) { p = std::min(std::max(p, edge), 1 - edge); return -std::log2(bit ? p : 1 - p); }
static inline uint64_t hash(uint64_t a) { a *= 0x9E3779B97F4A7C15ull; return a ^ (a >> 29); }

// ---------------------------------------------------------------- tables

struct Slot { uint16_t p; uint8_t n; uint8_t s; };                                   // probability of a 1, count, bit-history state

struct alignas(64) Bucket { uint16_t check; uint8_t used; uint8_t pad; Slot slot[15]; };   // the 15 nodes of one half-byte
static_assert(sizeof(Bucket) == 64, "a bucket must be one cache line");

struct Table {
    std::vector<Bucket> b;
    size_t mask;
    explicit Table(int bits) : b((size_t)1 << bits), mask(((size_t)1 << bits) - 1) {}

    Bucket* find(uint64_t h) {                                                       // two candidates; a miss replaces the less used one
        uint16_t check = (uint16_t)(h >> 48);
        size_t i = (h >> 8) & mask;
        Bucket *a = &b[i], *c = &b[i ^ 1];
        if (a->check == check && a->used) return a;
        if (c->check == check && c->used) return c;
        Bucket* r = a->slot[0].n <= c->slot[0].n ? a : c;
        if (!a->used) r = a;
        else if (!c->used) r = c;
        std::memset(r, 0, sizeof(Bucket));
        r->check = check;
        r->used = 1;
        for (auto& s : r->slot) s.p = 32768;
        return r;
    }
};

struct AdaptiveMap {                                                                 // an index -> a probability with its own count
    std::vector<float> p;
    std::vector<uint16_t> n;
    explicit AdaptiveMap(size_t size) : p(size, 0.5f), n(size, 0) {}
    void update(size_t i, int bit) {
        p[i] += ((float)bit - p[i]) * RATE[n[i]];
        if (n[i] < 1023) n[i]++;
    }
};

// n0 and n1 (up to 7 each) and the last bit; the count of the other bit is halved when it is large
static inline uint8_t next_state(uint8_t s, int bit) {
    int n0 = s >> 4 & 7, n1 = s >> 1 & 7;
    if (bit) { n1 = std::min(7, n1 + 1); if (n0 > 2) n0 = (n0 + 2) / 2; }
    else { n0 = std::min(7, n0 + 1); if (n1 > 2) n1 = (n1 + 2) / 2; }
    return (uint8_t)(n0 << 4 | n1 << 1 | bit | 0x80);
}

// ---------------------------------------------------------------- mixers

struct Mixer {                                                                       // logistic regression, one weight vector per selector value
    int n, chosen = 0;
    float lr, pr = 0.5f, edge = 1.0f / 4096;                                         // no probability closer to 0 or 1 than edge
    std::vector<float> w;
    Mixer(int inputs, int sets, float rate, float start = 0.15f) : n(inputs), lr(rate), w((size_t)inputs * sets, start) {}
    float mix(const std::vector<float>& in, int set) {
        chosen = set;
        float d = 0;
        const float *W = &w[(size_t)set * n], *X = in.data();
        for (int i = 0; i < n; i++) d += W[i] * X[i];
        return pr = std::min(std::max(squash(d), edge), 1 - edge);
    }
    void update(const std::vector<float>& in, int bit) {
        float e = ((float)bit - pr) * lr;
        float* W = &w[(size_t)chosen * n];
        const float* X = in.data();
        for (int i = 0; i < n; i++) W[i] += e * X[i];
    }
};

struct APM {                                                                         // refines a probability in a context; 33 interpolated buckets
    std::vector<float> t;
    int at = 0;
    float part = 0;
    explicit APM(int contexts) : t((size_t)contexts * 33) {
        for (int c = 0; c < contexts; c++)
            for (int j = 0; j < 33; j++) t[(size_t)c * 33 + j] = squash((j - 16) / 2.0f);
    }
    float refine(float p, int c) {
        float s = std::min(std::max(stretch(p), -7.99f), 7.99f) * 2 + 16;
        int j = (int)s;
        part = s - j;
        at = c * 33 + j;
        return t[at] * (1 - part) + t[at + 1] * part;
    }
    void update(int bit) {
        const float rate = 0.02f;
        t[at] += ((float)bit - t[at]) * rate * (1 - part);
        t[at + 1] += ((float)bit - t[at + 1]) * rate * part;
    }
};

// ---------------------------------------------------------------- match models

// Follows the text after earlier occurrences of the last six bytes: the one whose past agrees longest with ours, and the best one that
// predicts a different byte.
struct Matches {
    static constexpr int MINIMUM = 6, CANDIDATES = 32;
    static constexpr size_t BACK = 400, HEADS = 1 << 22;
    std::vector<uint32_t> head, previous;
    size_t at[2] = {0, 0}, length[2] = {0, 0};
    AdaptiveMap map[2] = {AdaptiveMap(64 * 2 * 256), AdaptiveMap(64 * 2 * 256)};

    explicit Matches(size_t n) : head(HEADS, 0), previous(n, 0) {}

    void find(const std::vector<uint8_t>& x, size_t i, uint64_t history) {
        if (i < (size_t)MINIMUM) return;
        uint64_t key = hash(history & ((1ull << (8 * MINIMUM)) - 1)) & (HEADS - 1);
        if ((length[0] == 0 || length[1] == 0) && head[key]) {
            size_t best = 0, best_at = 0, second = 0, second_at = 0;
            uint32_t p = head[key];
            for (int c = 0; c < CANDIDATES && p; c++) {
                size_t a = p, b = i, l = 0;
                while (a > 0 && b > 0 && x[a - 1] == x[b - 1] && l < BACK) { a--; b--; l++; }
                if (l > best) { second = best; second_at = best_at; best = l; best_at = p; }
                else if (l > second && x[p] != x[best_at]) { second = l; second_at = p; }
                p = previous[p];
            }
            if (length[0] == 0 && best >= (size_t)MINIMUM) { at[0] = best_at; length[0] = best; }
            if (length[1] == 0 && second >= (size_t)MINIMUM) { at[1] = second_at; length[1] = second; }
        }
        previous[i] = head[key];
        head[key] = (uint32_t)i;
    }
    void observe(const int expected[2], uint8_t byte) {
        for (int m = 0; m < 2; m++)
            if (length[m]) {
                if (expected[m] == byte) { length[m]++; at[m]++; }
                else length[m] = 0;
            }
    }
};

// ---------------------------------------------------------------- what the past says about the next byte

struct TextState {
    uint64_t word = 0, word1 = 0, word2 = 0;                                         // hashes of this word and of the two before it
    uint64_t cased = 0, stem = 0;                                                    // this word with its capitals; the last word without its ending
    std::string letters;
    int bracket = 0, line = 0, digits = 0, before_digits = 0;                        // open markup, kind of line, length of this number, byte before it
    std::vector<uint32_t> after2 = std::vector<uint32_t>(1 << 16, 0);                // the last two bytes that followed the last two bytes,
    std::vector<uint32_t> after1 = std::vector<uint32_t>(256, 0);                    // ... the last byte,
    std::vector<uint32_t> after_word = std::vector<uint32_t>(1 << 20, 0);            // ... the word so far

    void observe(const std::vector<uint8_t>& x, size_t i, uint64_t history) {
        auto push = [&](uint32_t& v) { v = (v << 8 | x[i]) & 0xFFFF; };
        push(after2[history & 0xFFFF]);
        push(after1[history & 0xFF]);
        push(after_word[word & 0xFFFFF]);
        int ch = x[i], last = i ? x[i - 1] : -1;
        bool letter = (ch >= 'a' && ch <= 'z') || (ch >= 'A' && ch <= 'Z') || ch >= 128;
        cased = letter ? (cased + (uint64_t)ch + 1) * 0x9E3779B1ull : 0;
        if (letter) {
            word = (word + (uint64_t)(ch | 32) + 1) * 0x2F0F3A9Bull;
            if (letters.size() < 40) letters += (char)(ch | 32);
        } else if (word) {
            word2 = word1;
            word1 = word;
            word = 0;
            for (const char* ending : {"ing", "ed", "es", "s", "ly", "er"}) {
                size_t l = std::strlen(ending);
                if (letters.size() >= l + 3 && letters.compare(letters.size() - l, l, ending) == 0) { letters.resize(letters.size() - l); break; }
            }
            stem = 0;
            for (char q : letters) stem = (stem + (uint8_t)q + 1) * 0x100000001B3ull;
            letters.clear();
        }
        if (ch == '[' && last == '[') bracket = 1;
        else if (ch == ']' && bracket == 1) bracket = 0;
        else if (ch == '{' && last == '{') bracket = 2;
        else if (ch == '}' && bracket == 2) bracket = 0;
        else if (ch == '<') bracket = 3;
        else if (ch == '>' && bracket == 3) bracket = 0;
        else if (ch == '\n') bracket = 0;
        if (last == '\n') line = ch == '=' ? 1 : (ch == '*' || ch == '#') ? 2 : (ch == '|' || ch == '!') ? 3 : ch == ':' ? 6 : 0;
        if (ch == '\'' && last == '\'') line = line == 4 ? 0 : 4;
        if (ch == '&') line = 5;
        else if (ch == ';' && line == 5) line = 0;
        if (ch == '\n') line = 0;
        if (ch >= '0' && ch <= '9') {
            if (!digits) before_digits = i ? last : 0;
            digits = std::min(digits + 1, 15);
        } else digits = 0;
    }

    enum { O1, O2, O3, O4, O5, O6, O7, O8, H12, W, W2, W3, WS, WC, BRK, FMT, NUM, IND, IND1, INDW, ST1, ST2, W1O2, O3W, S24, O10, H20 };
    static int number_of(const std::string& name) {                                  // of a context, in the order above
        static const char* NAMES[] = {"o1", "o2", "o3", "o4", "o5", "o6", "o7", "o8", "h12", "w", "w2", "w3", "ws", "wc", "brk", "fmt", "num", "ind", "ind1",
                                      "indw", "st1", "st2", "w1o2", "o3w", "s24", "o10", "h20"};
        for (int q = 0; q <= H20; q++) if (name == NAMES[q]) return q;
        return -1;
    }

    uint64_t context(int c, const std::vector<uint8_t>& x, size_t i, uint64_t history) const {
        const uint64_t P = 0x100000001B3ull, Q = 0x9E3779B97F4A7C15ull, R = 0xC2B2AE3D27D4EB4Full;
        auto last = [&](int n) {                                                     // the last n bytes
            uint64_t h = 0;
            for (int q = 1; q <= n; q++) h = (h + (i >= (size_t)q ? x[i - q] : 0) + 1) * P;
            return h;
        };
        switch (c) {
            case O10: return last(10);
            case H12: return last(12);
            case H20: return last(20);
            case O3W: return word * R ^ (history & 0xFFFFFF);
            case O8: return history;
            case W: return word;
            case W2: return word ^ word1 * P;
            case W3: return word ^ word1 * P ^ word2 * R;
            case WS: return word ^ word2 * Q;
            case WC: return cased;
            case BRK: return (uint64_t)bracket << 16 | (history & 0xFFFF);
            case FMT: return (uint64_t)(bracket * 16 + line) << 16 | (history & 0xFFFF);
            case NUM: return (uint64_t)digits << 16 | before_digits << 8 | (digits ? history & 255 : 0);
            case IND: return (uint64_t)after2[history & 0xFFFF] << 16 | (history & 0xFF);
            case IND1: return (uint64_t)after1[history & 0xFF] << 16 | (history & 0xFF);
            case INDW: return (uint64_t)after_word[word & 0xFFFFF] << 32 ^ word;
            case ST1: return stem;
            case ST2: return stem * Q ^ word;
            case W1O2: return word1 * Q ^ (history & 0xFFFF);
            case S24: return (history >> 8 & 0xFF) | (history >> 16 & 0xFF00);       // the second and the fourth byte back
            default: return history & ((1ull << (8 * (c - O1 + 1))) - 1);            // o1 ... o7
        }
    }
};

static const std::vector<std::string> ALWAYS = {"o1", "o2", "o3", "o4", "o5", "o6", "o7", "o8", "h12", "w", "w2", "w3", "ws", "wc", "brk", "fmt",
                                                "num", "ind", "ind1", "indw"};
static const std::vector<std::string> TEXT = {"st1", "st2", "w1o2", "o3w", "s24", "o10", "h20"};
static const std::vector<std::string> COLUMNS = {"cf", "cfp", "cfa", "cfl", "cra", "cfn", "h", "hf", "ho", "hb", "hbf", "hbo"};

// ---------------------------------------------------------------- program

static std::string env(const char* k, const char* d) { const char* v = std::getenv(k); return v ? v : d; }

static std::vector<std::string> list(const std::string& s) {
    std::vector<std::string> out;
    for (size_t a = 0; a < s.size();) {
        size_t b = std::min(s.find(',', a), s.size());
        out.push_back(s.substr(a, b - a));
        a = b + 1;
    }
    return out;
}

extern char** environ;

[[noreturn]] static void fail(const std::string& why) { std::fprintf(stderr, "cm3: %s\n", why.c_str()); std::exit(1); }

int main(int argc, char** argv) {
    for (int i = 0; i < 1024; i++) RATE[i] = 1.0f / (i + 1.5f);
    for (int i = 0; i < 4096; i++) STRETCH[i] = stretch((i + 0.5f) / 4096);

    // the settings, for the check of the archive; a variable that means nothing is a mistake
    std::string settings;
    for (const char* name : {"CM3_ADD", "CM3_BITS", "CM3_COLMIX", "CM3_HINT", "CM3_LSTM", "CM3_NUMBERS", "CM3_QUOTES", "CM3_SIZES"}) settings += std::string(name) + "=" + env(name, "") + "\n";
    if (!env("CM3_NUMBERS_WITHOUT", "").empty()) settings += "CM3_NUMBERS_WITHOUT=" + env("CM3_NUMBERS_WITHOUT", "") + "\n";   // only when set: the other archives stay as they were
    for (char** v = environ; *v; v++) {
        const std::string name(*v, std::strcspn(*v, "="));
        if (name.rfind("CM3_", 0) == 0 && name != "CM3_HINT_PATH" && settings.find(name + "=") == std::string::npos) fail("unknown setting " + name);
    }
    auto check = [&](const std::vector<uint8_t>& data) {
        std::vector<uint8_t> all(settings.begin(), settings.end());
        all.insert(all.end(), data.begin(), data.end());
        const auto d = sha256(all.data(), all.size());
        return std::vector<uint8_t>(d.begin(), d.begin() + 4);
    };

    const std::string mode = argc >= 4 ? argv[1] : "";
    const bool packing = mode == "c", unpacking = mode == "d";
    std::vector<uint8_t> x, code, said;                                              // the input, the archive, its check
    size_t next = 0;                                                                 // position in the archive
    if (packing || unpacking) { if (!read_all(argv[2], unpacking ? code : x)) fail("cannot read the input"); }
    else if (argc != 2 || !read_all(argv[1], x)) fail("usage: cm3 FILE | c IN OUT | d IN OUT");
    if (unpacking) {
        uint64_t n = 0;
        for (int shift = 0;; shift += 7) {
            if (next >= code.size() || shift > 56) fail("not an archive");
            n |= (uint64_t)(code[next] & 127) << shift;
            if (code[next++] < 128) break;
        }
        if (code.size() < next + 4) fail("not an archive");
        said.assign(code.begin() + next, code.begin() + next + 4);
        next += 4;
        if (n / 80000 > code.size()) fail("damaged archive");                        // no prediction is that good: a bit costs at least 1 / 46000
        x.assign(n, 0);
    }
    const size_t n = x.size();

    // contexts and their tables
    std::vector<std::string> ctx = ALWAYS;
    for (const std::string& c : list(env("CM3_ADD", ""))) {
        if (!std::count(TEXT.begin(), TEXT.end(), c) && !std::count(COLUMNS.begin(), COLUMNS.end(), c)) fail("unknown context in CM3_ADD: " + c);
        ctx.push_back(c);
    }
    const int NC = (int)ctx.size(), BITS = std::atoi(env("CM3_BITS", n > 20000000 ? "22" : "20").c_str());
    if (NC > 48) fail("too many contexts");
    std::vector<int> bits_of(NC, BITS);
    for (const std::string& s : list(env("CM3_SIZES", ""))) {
        size_t c = s.find(':');
        for (int j = 0; j < NC; j++)
            if (ctx[j] == s.substr(0, c)) bits_of[j] = std::atoi(s.c_str() + c + 1);
    }
    std::vector<Table> table;
    double gigabytes = 0;
    for (int j = 0; j < NC; j++) { table.emplace_back(bits_of[j]); gigabytes += 64.0 * (1ull << bits_of[j]) / 1e9; }
    std::vector<int> text_context(NC), column_context(NC);                           // -1: the other kind
    for (int j = 0; j < NC; j++) { text_context[j] = TextState::number_of(ctx[j]); column_context[j] = ColumnState::number_of(ctx[j]); }

    // hints
    std::vector<uint8_t> hints_of;                                                   // per field: how many hints it gets
    for (const std::string& s : list(env("CM3_HINT", ""))) {
        size_t c = s.find(':'), f = (size_t)std::atoll(s.c_str());
        int k = c == std::string::npos ? 1 : std::atoi(s.c_str() + c + 1);
        if (k < 1 || k > 2) fail("CM3_HINT: 1 or 2 hints per field");
        if (hints_of.size() <= f) hints_of.resize(f + 1, 0);
        hints_of[f] = (uint8_t)k;
    }
    FILE* hints = hints_of.empty() ? nullptr : unpacking ? stdin : std::fopen(env("CM3_HINT_PATH", "").c_str(), "rb");
    if (!hints_of.empty() && !hints) fail("CM3_HINT needs CM3_HINT_PATH");
    size_t told = 0;                                                                 // bytes already sent to the program that computes the hints
    auto fetch_hints = [&](ColumnState& col, size_t i) {
        int k = col.field < hints_of.size() ? hints_of[col.field] : 0;
        if (k && unpacking) {
            uint32_t m = (uint32_t)(i - told);
            std::fwrite(&m, 4, 1, stdout);
            std::fwrite(x.data() + told, 1, m, stdout);
            std::fflush(stdout);
            told = i;
        }
        for (int h = 0; h < 2; h++) {
            col.side[h] = 0;
            col.hint[h].clear();
            if (h >= k) continue;
            int ch;
            while ((ch = std::fgetc(hints)) != EOF && ch != '\n') col.hint[h].push_back((uint8_t)ch);
            if (ch == EOF) fail("hints ran out");
        }
    };

    // predictors and mixers
    const int CELLS = std::atoi(env("CM3_LSTM", "0").c_str());
    std::unique_ptr<LSTM> lstm(CELLS ? new LSTM(CELLS) : nullptr);
    const bool by_column = env("CM3_COLMIX", "0") == "1";
    const int numbers = std::atoi(env("CM3_NUMBERS", "0").c_str());                  // 1, + 2 for the groups, + 4 for the origins
    const bool numeric = numbers > 0;
    const int NI = 2 * NC + 1 + 2 + 2 + (CELLS ? 2 : 0) + (numeric ? NumberModel::ROWS_OF_M : 0) + 1, FIRST = 6 + by_column;
    const float RATE0 = 0.02f, RATE_MIN = 0.0015f, RATE_HALF = 150000;
    std::vector<float> in(NI), in2(FIRST + 1), in3(5);
    Mixer by_match(NI, 16 * 8 * 8, RATE0), by_byte(NI, 256 * 8, RATE0), by_node(NI, 4096, RATE0), by_word(NI, 1024 * 8, RATE0),
        by_markup(NI, 64 * 8, RATE0), by_two(NI, 1024 * 8, RATE0), by_field(NI, by_column ? 256 * 8 : 1, RATE0);
    Mixer second(FIRST + 1, 8 * 16, 0.00015f, 1.0f / FIRST), last(5, 8 * 16, 0.003f, 0.2f);
    APM apm1(256 * 256), apm2(65536), apm3(1024 * 64), apm4(16 * 2 * 256);
    AdaptiveMap order0(256);
    std::vector<AdaptiveMap> by_state(NC, AdaptiveMap(256));
    Matches match(n);
    TextState text;
    ColumnState col;
    const unsigned without = std::atoi(env("CM3_NUMBERS_WITHOUT", "0").c_str());      // ablation: 1 above, 2 trend, 4 mean, 8 fit, 32 fast, 64 nearest, 128 same, 256 group
    if ((without & 47) == 47) fail("CM3_NUMBERS_WITHOUT leaves no predictor");
    NumberModel num(numbers & 2, numbers & 4, without);
    col.quotes = numeric || env("CM3_QUOTES", "0") == "1";
    std::vector<uint64_t> hc(NC);
    std::vector<Bucket*> bucket(NC);
    std::vector<Slot*> slot(NC);

    // arithmetic coder
    uint32_t low = 0, high = 0xffffffffu, value = 0;
    std::vector<uint8_t> out;
    if (packing) {
        size_t m = n;
        for (; m >= 128; m >>= 7) out.push_back((uint8_t)(m | 128));
        out.push_back((uint8_t)m);
        for (uint8_t c : check(x)) out.push_back(c);
    }
    if (unpacking) for (int q = 0; q < 4; q++) value = value << 8 | (next < code.size() ? code[next++] : 0);

    Mixer line(3, numeric ? 256 * 24 : 1, 0.005f, 0.0f);                             // the usual prediction and that of the numbers
    if (numeric) for (size_t q = 0; q < line.w.size(); q += 3) { line.w[q] = 0.6f; line.w[q + 1] = 0.4f; }
    std::vector<float> in4(3, 0.0f);
    Mixer sharp(2, 16 * 8, 0.005f, 0.0f);                                            // where there is no number: lets a safe prediction get safer
    for (size_t q = 0; q < sharp.w.size(); q += 2) sharp.w[q] = 1.0f;
    line.edge = sharp.edge = 1.5f / 65536;
    std::vector<float> in5(2, 0.0f);
    double bits = 0;
    const auto start = std::chrono::steady_clock::now();
    for (size_t i = 0; i < n; i++) {
        if (hints && col.offset == 0) {
            fetch_hints(col, i);
            const std::string h(col.hint[0].begin(), col.hint[0].end());             // the first hint, if it is a number, is a prediction of the value
            const size_t from = std::min(h.find_first_not_of(" \""), h.size()), to = h.find_last_not_of(" \"\r") + 1;
            num.given = from < to && std::from_chars(h.data() + from, h.data() + to, num.given_value).ptr == h.data() + to;
        }
        if (numeric) { if (col.offset == 0) num.begin(); num.predict(); }
        uint64_t history = 0;                                                        // the last eight bytes, the newest in the low byte
        for (int k = 1; k <= 8; k++) history |= (uint64_t)(i >= (size_t)k ? x[i - k] : 0) << (8 * (k - 1));
        const int c1 = (int)(history & 255), c2 = (int)(history >> 8 & 255);
        for (int j = 0; j < NC; j++)
            hc[j] = hash((uint64_t)(j + 1) << 58 ^ (text_context[j] < 0 ? col.context(column_context[j], x.data()) : text.context(text_context[j], x, i, history)));
        match.find(x, i, history);
        const int expected[2] = {match.length[0] ? x[match.at[0]] : -1, match.length[1] ? x[match.at[1]] : -1};

        int node = 1;                                                                // 1 followed by the bits of this byte seen so far
        for (int b = 7; b >= 0; b--) {
            const int done = 7 - b;
            if (b == 7 || b == 3)
                for (int j = 0; j < NC; j++) bucket[j] = table[j].find(hash(hc[j] + (b == 3 ? (uint64_t)(node & 15) * 0x9E3779B1ull + 1 : 0)));
            const int si = b >= 4 ? node - 1 : ((1 << (3 - b)) | (node & ((1 << (3 - b)) - 1))) - 1;

            // predictions
            int k = 0, known = 0;
            for (int j = 0; j < NC; j++) {
                slot[j] = &bucket[j]->slot[si];
                known += slot[j]->n > 0;
                in[k++] = st(slot[j]->p / 65536.0f);
                in[k++] = st(by_state[j].p[slot[j]->s]);
            }
            in[k++] = st(order0.p[node]);
            int lb[2] = {0, 0}, says[2] = {0, 0};                                    // how long each match is (0: no prediction), the bit it predicts
            size_t cell[2] = {0, 0};
            float mv[2] = {0, 0};
            for (int m = 0; m < 2; m++)
                if (expected[m] >= 0 && ((expected[m] + 256) >> (b + 1)) == node) {
                    says[m] = expected[m] >> b & 1;
                    lb[m] = (int)std::min<size_t>(15, match.length[m] / 4 + 1);
                    cell[m] = (size_t)(lb[m] * 2 + says[m]) * 256 + node;
                    mv[m] = st(match.map[m].p[cell[m]]);
                }
            in[k++] = mv[0];
            in[k++] = lb[0] ? (says[0] ? 1.0f : -1.0f) * std::min(4.0f, lb[0] / 2.0f) : 0.0f;
            in[k++] = mv[1];
            in[k++] = lb[0] && lb[1] ? (says[0] == says[1] ? 1.0f : -1.0f) : 0.0f;
            if (lstm) {
                float s = st(lstm->pbit(node, b));
                in[k++] = s;
                in[k++] = lb[0] ? s * 0.5f : 0.0f;
            }
            if (numeric)
                for (int e = 0; e < NumberModel::ROWS_OF_M; e++) { const float q = num.bit(e, node, done); in[k++] = q < 0 ? 0 : stretch(q); }
            in[k] = 0.25f;

            // mixing: by_word, by_markup and by_two keep the starting rate, the others slow down
            by_match.lr = by_byte.lr = by_node.lr = by_field.lr = std::max(RATE_MIN, RATE0 / (1.0f + (float)i / RATE_HALF));
            in2[0] = st(by_match.mix(in, (lb[0] * 8 + std::min(7, known * 8 / NC)) * 8 + done));
            in2[1] = st(by_byte.mix(in, c1 * 8 + done));
            in2[2] = st(by_node.mix(in, ((c2 & 0xF0) << 4 | node) % 4096));
            in2[3] = st(by_word.mix(in, (numeric && num.alive[NumberModel::MIXTURE] > 0 ? num.place() : (int)(text.word & 1023)) * 8 + done));
            in2[4] = st(by_markup.mix(in, (text.bracket * 8 + std::min(7, text.line)) * 8 + done));
            in2[5] = st(by_two.mix(in, (int)((c1 << 8 | c2) * 0x9E37u >> 19 & 1023) * 8 + done));
            if (by_column) in2[6] = st(by_field.mix(in, (int)std::min<size_t>(255, col.field) * 8 + done));
            in2[FIRST] = 0.25f;
            const int by_length = done * 16 + std::min(15, lb[0]);
            const float pm = second.mix(in2, by_length);

            // refinement
            const float pa = apm1.refine(pm, c1 * 256 + node), pb = apm2.refine(pm, (c1 << 8 | c2) & 0xFFFF),
                        pc = apm3.refine(pm, (int)((hash(history & 0xFFFFFF) >> 20) & 1023) * 64 + (node & 63));
            in3[0] = st(pm); in3[1] = st(pa); in3[2] = st(pb); in3[3] = st(pc); in3[4] = 0.25f;
            float p = last.mix(in3, by_length);
            p = p * 0.5f + (1 - 0.5f) * (2 * pm + pa + pb + 2 * pc) / 6;
            const float pd = apm4.refine(p, lb[0] ? (int)cell[0] : node);
            p = p * (1 - 0.3f) + pd * 0.3f;

            bool lined = false;
            if (numeric) {
                const float q = num.bit(NumberModel::MIXTURE, node, done);
                if (q >= 0) {
                    lined = true;
                    in4[0] = stretch(p); in4[1] = stretch(q); in4[2] = 0.1f;
                    p = line.mix(in4, (int)std::min<size_t>(255, col.field) * 24 + num.step());
                }
            }

            if (numeric && !lined) { in5[0] = stretch(p); in5[1] = 0.1f; p = sharp.mix(in5, by_length); }

            // coding
            const uint32_t p16 = (uint32_t)std::min(65535.0f, std::max(1.0f, p * 65536.0f));
            const uint32_t middle = low + (uint32_t)(((uint64_t)(high - low) * p16) >> 16);
            const int bit = unpacking ? value <= middle : x[i] >> b & 1;
            if (bit) high = middle;
            else low = middle + 1;
            while (((low ^ high) & 0xff000000u) == 0) {
                if (packing) out.push_back((uint8_t)(high >> 24));
                low <<= 8;
                high = high << 8 | 255;
                if (unpacking) value = value << 8 | (next < code.size() ? code[next++] : 0);
            }
            bits += cost(p, bit, numeric ? 1.0f / 65536 : 1.0f / 4096);

            // learning
            for (Mixer* m : {&by_match, &by_byte, &by_node, &by_word, &by_markup, &by_two}) m->update(in, bit);
            if (by_column) by_field.update(in, bit);
            second.update(in2, bit);
            last.update(in3, bit);
            if (lined) line.update(in4, bit);
            if (numeric && !lined) sharp.update(in5, bit);
            for (APM* a : {&apm1, &apm2, &apm3, &apm4}) a->update(bit);
            for (int j = 0; j < NC; j++) {
                Slot& z = *slot[j];
                z.p = (uint16_t)std::min(65535.0f, std::max(1.0f, z.p + ((bit ? 65535.0f : 0.0f) - z.p) * RATE[z.n]));
                if (z.n < 255) z.n++;
                by_state[j].update(z.s, bit);
                z.s = next_state(z.s, bit);
            }
            order0.update(node, bit);
            for (int m = 0; m < 2; m++) if (lb[m]) match.map[m].update(cell[m], bit);
            node = node * 2 + bit;
        }
        if (unpacking) x[i] = (uint8_t)(node & 255);
        col.observe(x[i], i);
        if (numeric) num.observe(x[i]);
        if (lstm) lstm->update(x[i]);
        match.observe(expected, x[i]);
        text.observe(x, i, history);
    }

    if (packing) {
        out.push_back((uint8_t)(low >> 24));
        for (int q = 0; q < 3; q++) out.push_back(255);
        if (!write_all(argv[3], out)) fail("cannot write the output");
    }
    if (unpacking && check(x) != said) fail("the archive is damaged, or was made with other settings or another build");
    if (unpacking && !write_all(argv[3], x)) fail("cannot write the output");
    if (hints && !unpacking && std::fgetc(hints) != EOF) fail("hints left over");
    const auto digest = sha256(x.data(), x.size());
    const double seconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
    std::fprintf(hints && unpacking ? stderr : stdout, "%12.0f bytes  %.4f bits/byte  [%.0fs]  cm3 BITS=%d (%.1f GB tables) LSTM=%d%s sha256 %02x%02x%02x%02x\n",
                 packing ? (double)out.size() : bits / 8, bits / n, seconds, BITS, gigabytes, CELLS,
                 packing ? " (archive)" : unpacking ? " (decoded)" : "", digest[0], digest[1], digest[2], digest[3]);
    return 0;
}
