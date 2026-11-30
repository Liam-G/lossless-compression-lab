#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

// 1-bit images for CM3 (CM3_PIX=1). Every predicted bit is a pixel (most significant bit first); the contexts are the
// pixels already coded around it: left in this row and in the rows above. The row width in bytes is found from past
// bytes only (CM3_PIXW=n forces one, for controls), so nothing is stored. A pixel match model follows the last place
// with the same large neighbourhood.
struct PixelModel {
    static constexpr int T = 11, INPUTS = 2 * T + 4, ROWS = 6, TB = 22;
    struct Cell { uint16_t p = 32768; uint8_t n = 0, check = 0; };
    std::vector<Cell> table[T];
    std::vector<uint32_t> mtab;
    std::vector<float> mp, hp[2];
    std::vector<uint16_t> mn, hn[2];
    Cell* cell[T] = {};
    float in[INPUTS] = {};
    const uint8_t* x = nullptr;
    size_t pos = 0, width = 0, forced = 0, next_detect = 4096, mptr = 0, mlen = 0;
    uint64_t rowbits[ROWS + 1] = {}, cur = 0;
    uint32_t small = 0, small16 = 0, key = 0;
    int expected = -1, mq = 0, matched = 0;
    std::vector<uint32_t> vp;                 // per column: the place the pixel above was copied from (+1), 0 = none
    std::vector<uint8_t> vl;                  // how many rows that copy has been right
    size_t col = 0, vcand = 0;
    int vexp = -1, vq = 0;
    std::vector<float> vpm;
    std::vector<uint16_t> vn;
    bool blank = true;
    float fin[4] = {}, fout = 0.5f;
    std::vector<float> fw;
    int fs = 0;
    uint32_t hi[2] = {};

    PixelModel(size_t forced_width) : forced(forced_width) {
        width = forced;
        for (auto& t : table) t.resize((size_t)1 << TB);
        mtab.resize((size_t)1 << 22);
        mp.assign(64 * 2, 0.5f);
        mn.assign(64 * 2, 0);
        vpm.assign(32 * 2 * 4, 0.5f);
        vn.assign(32 * 2 * 4, 0);
        for (auto& v : hp) v.assign((size_t)1 << 20, 0.5f);
        for (auto& v : hn) v.assign((size_t)1 << 20, 0);
        fw.resize(1024 * 4);
        for (size_t i = 0; i < fw.size(); i++) fw[i] = i % 4 == 0 ? 0.6f : i % 4 == 3 ? 0.0f : 0.2f;
    }
    static uint64_t mixin(uint64_t h, uint64_t v) { h = (h ^ (v + 1)) * 0x9E3779B97F4A7C15ull; return h ^ (h >> 31); }
    static float hst(float p) { p = std::min(std::max(p, 1.0f / 65536), 1.0f - 1.0f / 65536); return std::log(p / (1 - p)); }
    static float sq(float v) { return 1.0f / (1.0f + std::exp(-v)); }

    // the row width whose distance repeats the most bytes, counted where a byte differs from the one before it
    void detect(const uint8_t* d, size_t n) {
        if (forced || n < next_detect) return;
        next_detect = !width && n < 262144 ? n + 4096 : n < 131072 ? n * 2 : n + 131072;
        const size_t span = std::min<size_t>(n, 131072), maxw = std::min<size_t>(4096, n / 4);
        std::vector<size_t> at;
        for (size_t j = n - span + 1; j < n; j++)
            if (j > maxw && d[j] != d[j - 1]) at.push_back(j);
        if (at.size() < 100) return;
        if (at.size() > 12000) {
            std::vector<size_t> few;
            for (size_t j = 0; j < 12000; j++) few.push_back(at[j * at.size() / 12000]);
            at.swap(few);
        }
        size_t best = 0, bw = 0, now = 0;
        for (size_t W = 8; W <= maxw; W++) {
            size_t c = 0;
            for (size_t j : at) c += d[j] == d[j - W];
            if (W == width) now = c;
            if (c > best) { best = c; bw = W; }
        }
        if (best * 100 < at.size() * 15) return;
        if (!width || (double)best > 1.15 * (double)now) width = bw;
    }

    uint64_t row(size_t r) const {          // 64 pixels of the row r above, the one above bit 7 of this byte at bit 32
        uint64_t v = 0;
        for (int k = -3; k <= 4; k++) {
            size_t off = r * width;
            size_t q = pos + (size_t)(k + 4096) - 4096;
            uint8_t b = (pos + (size_t)4 >= off && pos + k >= off && pos + k - off < pos) ? x[q - off] : 0;
            v = v << 8 | b;
        }
        return v;
    }

    void start_byte(const uint8_t* d, size_t i) {
        x = d;
        pos = i;
        if (vp.size() != width * 8) { vp.assign(width * 8, 0); vl.assign(width * 8, 0); }
        for (int r = 1; r <= ROWS; r++) rowbits[r] = width ? row(r) : 0;
        cur = 0;
        for (int k = 8; k >= 1; k--) cur = cur << 8 | (i >= (size_t)k ? d[i - k] : 0);
    }

    // pixels dx = -left .. right of the row r above, relative to the pixel at bit b of this byte
    uint64_t win(int r, int b, int left, int right) const {
        int at = 32 + b;                     // bit index in rowbits of the pixel straight above
        return (rowbits[r] >> (at - right)) & ((1ull << (left + right + 1)) - 1);
    }

    // predictions for the pixel at bit b; node = the bits of this byte already known
    void predict(int node, int b) {
        const int done = 7 - b;
        const uint64_t l = cur << done | (node & ((1 << done) - 1));
        auto L = [&](int k) { return l & ((1ull << k) - 1); };
        small = (uint32_t)(L(4) << 6 | win(1, b, 1, 2) << 2 | win(2, b, 0, 1));
        small16 = (uint32_t)(L(6) << 12 | win(1, b, 3, 3) << 5 | win(2, b, 2, 2));
        uint64_t k[T];
        k[0] = L(4) << 8 | win(1, b, 2, 2) << 3 | win(2, b, 1, 1);
        k[1] = small16;
        k[2] = mixin(mixin(L(12), win(1, b, 5, 5)), win(2, b, 4, 4) << 5 | win(3, b, 2, 2));
        k[3] = mixin(mixin(mixin(L(16), win(1, b, 8, 8)), win(2, b, 6, 6)), win(3, b, 5, 5) << 7 | win(4, b, 3, 3));
        k[4] = mixin(mixin(mixin(mixin(L(24), win(1, b, 12, 12)), win(2, b, 10, 10)), win(3, b, 8, 8)), win(4, b, 6, 6) << 11 | win(5, b, 5, 5));
        k[5] = mixin(L(3), win(1, b, 1, 1) | win(2, b, 1, 1) << 3 | win(3, b, 1, 1) << 6 | win(4, b, 1, 1) << 9 | win(5, b, 1, 1) << 12 | win(6, b, 1, 1) << 15);
        k[6] = L(6) << 10 | win(1, b, 3, 6);
        k[7] = L(20);
        k[8] = L(1) << 17 | win(1, b, 8, 8);
        k[9] = mixin(L(4) << 9 | win(1, b, 4, 4), win(2, b, 4, 4) << 9 | win(3, b, 4, 4));
        k[10] = mixin(mixin(mixin(L(32), win(1, b, 20, 12)), win(2, b, 20, 12)), win(3, b, 12, 12));
        for (int j = 0; j < T; j++) {
            uint64_t h = mixin(0x51ull * (j + 1), k[j] * 2 + 1);
            Cell& c = table[j][h >> (64 - TB)];
            uint8_t chk = (uint8_t)(h & 255);
            if (c.check != chk) c = Cell{32768, 0, chk};
            cell[j] = &c;
            float p = c.p / 65536.0f, s = hst(p);
            in[2 * j] = c.n ? std::min(8.0f, std::max(-8.0f, s)) : 0.0f;
            in[2 * j + 1] = in[2 * j] * std::min(1.0f, c.n / 32.0f);
        }
        // match model: the last place with the same large neighbourhood
        uint64_t hk = mixin(mixin(mixin(L(16), win(1, b, 8, 8)), win(2, b, 8, 8)), win(3, b, 6, 6) << 13 | win(4, b, 4, 4));
        blank = !(L(16) | win(1, b, 8, 8) | win(2, b, 8, 8) | win(3, b, 6, 6) | win(4, b, 4, 4));
        key = (uint32_t)(hk >> 42);
        const size_t bit = pos * 8 + done;
        if (mlen == 0 && !blank && mtab[key]) mptr = mtab[key] - 1, mlen = 1;
        expected = -1;
        matched = 0;
        in[2 * T] = in[2 * T + 1] = 0;
        if (mlen && mptr < bit) {
            expected = pixel_at(mptr, l, bit);
            matched = (int)std::min<size_t>(63, mlen < 32 ? mlen : 32 + mlen / 16);
            mq = matched * 2 + expected;
            float s = hst(mp[mq]);
            in[2 * T] = std::min(8.0f, std::max(-8.0f, s));
            in[2 * T + 1] = (expected ? 1.0f : -1.0f) * std::min(1.0f, mlen / 32.0f);
        }
        // the same source, one row down: follows a repeated letter from row to row
        vexp = -1;
        vcand = 0;
        in[2 * T + 2] = in[2 * T + 3] = 0;
        if (width) {
            col = bit % (width * 8);
            if (vp[col] && vp[col] - 1 + width * 8 < bit) {
                vcand = vp[col] - 1 + width * 8;
                vexp = pixel_at(vcand, l, bit);
                vq = ((std::min(31, (int)vl[col])) * 2 + vexp) * 4 + (expected < 0 ? 0 : expected == vexp ? 1 : 2);
                in[2 * T + 2] = std::min(8.0f, std::max(-8.0f, hst(vpm[vq])));
                in[2 * T + 3] = (vexp ? 1.0f : -1.0f) * std::min(1.0f, vl[col] / 16.0f);
            }
        }
        if (!blank) mtab[key] = (uint32_t)(bit + 1);
    }

    int pixel_at(size_t p, uint64_t l, size_t bit) const {       // a pixel before bit; the current byte is in l
        if (p / 8 < pos) return x[p / 8] >> (7 - p % 8) & 1;
        return (int)(l >> (bit - p - 1) & 1);
    }

    // last stage at full precision: CM3's own probability and two directly counted neighbourhoods
    float refine(float pm) {
        hi[0] = small16;
        hi[1] = (uint32_t)(mixin(small16, rowbits[3] >> 28 & 0xFFF) >> 44);
        fin[0] = hst(pm);
        for (int q = 0; q < 2; q++) fin[1 + q] = hst(hp[q][hi[q]]);
        fin[3] = 0.3f;
        fs = (int)(small & 1023) * 4;
        float d = 0;
        for (int q = 0; q < 4; q++) d += fw[fs + q] * fin[q];
        fout = std::min(std::max(sq(d), 1.0f / 65536), 1.0f - 1.0f / 65536);
        return fout;
    }

    void update(int bit) {
        const float err = ((float)bit - fout) * 0.01f;
        for (int q = 0; q < 4; q++) fw[fs + q] += err * fin[q];
        for (int q = 0; q < 2; q++) {
            float& p = hp[q][hi[q]];
            uint16_t& n = hn[q][hi[q]];
            p += ((float)bit - p) / (n + 1.5f);
            if (n < 4000) n++;
        }
        for (int j = 0; j < T; j++) {
            Cell& c = *cell[j];
            float p = c.p / 65536.0f;
            p += ((float)bit - p) / (c.n + 1.05f);
            c.p = (uint16_t)std::min(65535.0f, std::max(1.0f, p * 65536.0f));
            if (c.n < 60) c.n++;
        }
        if (width) {
            uint32_t src = 0;
            uint8_t len = 0;
            if (vexp >= 0 && vexp == bit) { src = (uint32_t)vcand + 1; len = (uint8_t)std::min(255, vl[col] + 1); }
            if (expected >= 0 && expected == bit && mlen > 4 && (!src || mlen > 32u + len)) { if (src != (uint32_t)mptr + 1) len = 1; src = (uint32_t)mptr + 1; }
            vp[col] = src;
            vl[col] = len;
        }
        if (vexp >= 0) {
            float& p = vpm[vq];
            uint16_t& n = vn[vq];
            p += ((float)bit - p) / (n + 1.5f);
            if (n < 1000) n++;
        }
        if (expected >= 0) {
            float& p = mp[mq];
            uint16_t& n = mn[mq];
            p += ((float)bit - p) / (n + 1.5f);
            if (n < 1000) n++;
            if (bit == expected) { mlen++; mptr++; } else mlen = 0;
        } else {
            mlen = 0;
        }
    }
};
