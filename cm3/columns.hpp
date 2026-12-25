#pragma once

#include <cstdint>
#include <string>
#include <vector>
#include "cells.hpp"

// Where the next byte sits in a delimited table, known from past bytes only: the field index in the row, the offset in
// the field, the same field of the previous row. Rows end at a newline, fields at , tab or ;. No cap on fields.
struct ColumnState {
    bool quotes = false;                              // cells.hpp decides where a field ends; if not, any , tab or ;
    Cells cells;
    size_t field = 0, offset = 0, start = 0;          // field index, offset in it, where it starts
    uint64_t prefix = 0, left = 0;                    // hash of this field so far; hash of the field to the left
    size_t row = 0, above_row = 0;                    // starts of this row and the previous one
    std::vector<size_t> fields{0}, above;             // field starts in this row and in the previous row
    std::vector<uint64_t> values, above_values;       // hashes of the finished fields
    size_t pos = 0, above_end = 0;                    // next byte's position; end of the previous row
    // Hints: up to two guesses of the field that is being read, given from outside (cm3.cpp, CM3_HINT). They are not in the bytes.
    std::vector<uint8_t> hint[2];
    int side[2] = {0, 0};                             // the field against each hint: 0 equal so far, 1 below, 2 above, 3 longer

    static uint64_t mixin(uint64_t h, uint64_t v) { h = (h ^ (v + 1)) * 0x9E3779B97F4A7C15ull; return h ^ (h >> 29); }

    void observe(uint8_t byte, size_t i) {
        pos = i + 1;
        if (quotes ? cells.ends(byte) : byte == '\n' || byte == ',' || byte == '\t' || byte == ';') {
            values.push_back(prefix);
            left = prefix;
            prefix = 0;
            offset = 0;
            start = pos;
            if (byte == '\n') {
                above.swap(fields);
                above_values.swap(values);
                fields.clear();
                values.clear();
                above_row = row;
                above_end = pos;
                row = pos;
                field = 0;
                left = 0;
            } else {
                field++;
            }
            fields.push_back(pos);
        } else {
            for (int h = 0; h < 2; h++)
                if (!side[h] && !hint[h].empty()) side[h] = offset >= hint[h].size() ? 3 : byte == hint[h][offset] ? 0 : byte < hint[h][offset] ? 1 : 2;
            prefix = mixin(prefix, byte);
            offset++;
        }
    }

    // byte of a hint at distance k after the aligned place (0: past its end, or no hint)
    uint64_t hint_byte(int h, size_t k) const { return offset + k < hint[h].size() ? hint[h][offset + k] + 1u : 0; }

    // byte at distance k after the aligned place in the previous row's same field (0: past its end)
    uint64_t above_byte(const uint8_t* x, size_t k) const {
        if (field >= above.size()) return 0;
        size_t p = above[field] + offset + k;
        size_t end = field + 1 < above.size() ? above[field + 1] : above_end;
        return p < end ? x[p] + 1u : 0;
    }

    enum { CF, CFP, CFA, CFL, CFN, CRA, H, HF, HO, HB, HBF, HBO };
    static int number_of(const std::string& name) {       // of a context, in the order above
        static const char* NAMES[] = {"cf", "cfp", "cfa", "cfl", "cfn", "cra", "h", "hf", "ho", "hb", "hbf", "hbo"};
        for (int q = 0; q <= HBO; q++) if (name == NAMES[q]) return q;
        return -1;
    }

    uint64_t context(int c, const uint8_t* x) const {
        const uint64_t f = mixin(field + 1, prefix), whole_above = field < above_values.size() ? above_values[field] : 0;
        switch (c) {
            case CF: return f;                                                       // field + its bytes so far
            case CFP: return mixin(f, left);                                         // + the field to the left
            case CFA: return mixin(f, above_byte(x, 0) << 9 | above_byte(x, 1));     // + the field above, aligned
            case CFL: return mixin(f, whole_above);                                  // + the whole field above
            case CFN: return mixin(mixin(f, left), whole_above);
            case CRA: {                                                              // raw column, byte above
                const size_t p = above_row + (pos - row);
                const uint64_t up = p < above_end ? x[p] + 1u : 0, up1 = p + 1 < above_end ? x[p + 1] + 1u : 0;
                return mixin(up << 9 | up1, pos > row ? x[pos - 1] : 0);
            }
        }
        const int h = c >= HB, kind = c - (h ? HB : H);                              // hints: h.. the first, hb.. the second
        const uint64_t two = hint_byte(h, 0) << 9 | hint_byte(h, 1), got = hint[h].empty() ? 0 : side[h] + 1;
        if (kind == 0) return mixin(mixin(field + 1, got), two);                     // followed so far or not + the next two hint bytes
        if (kind == 1) return mixin(mixin(f, got), two);                             // + the bytes of the field so far
        return mixin(mixin(field + 1, got * 64 + (offset < 63 ? offset : 63)), two << 9 | hint_byte(h, 2));   // "o": + the offset, three bytes
    }
};
