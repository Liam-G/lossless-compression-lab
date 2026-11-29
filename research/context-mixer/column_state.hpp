#pragma once

#include <cstdint>
#include <string>
#include <vector>

// Where the next byte sits in a delimited table, known from past bytes only: the field index in the row, the offset in
// the field, the same field of the previous row. Rows end at a newline, fields at , tab or ;. No cap on fields.
struct ColumnState {
    size_t field = 0, offset = 0, start = 0;          // field index, offset in it, where it starts
    uint64_t prefix = 0, left = 0;                    // hash of this field so far; hash of the field to the left
    size_t row = 0, above_row = 0;                    // starts of this row and the previous one
    std::vector<size_t> fields{0}, above;             // field starts in this row and in the previous row
    std::vector<uint64_t> values, above_values;       // hashes of the finished fields
    size_t pos = 0, above_end = 0;                    // next byte's position; end of the previous row

    static uint64_t mixin(uint64_t h, uint64_t v) { h = (h ^ (v + 1)) * 0x9E3779B97F4A7C15ull; return h ^ (h >> 29); }

    void observe(uint8_t byte, size_t i) {
        pos = i + 1;
        if (byte == '\n' || byte == ',' || byte == '\t' || byte == ';') {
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
            prefix = mixin(prefix, byte);
            offset++;
        }
    }

    // byte at distance k after the aligned place in the previous row's same field (0: past its end)
    uint64_t above_byte(const uint8_t* x, size_t k) const {
        if (field >= above.size()) return 0;
        size_t p = above[field] + offset + k;
        size_t end = field + 1 < above.size() ? above[field + 1] : above_end;
        return p < end ? x[p] + 1u : 0;
    }

    uint64_t context(const std::string& c, const uint8_t* x) const {
        uint64_t f = mixin(field + 1, prefix);
        if (c == "cf") return f;                                                           // field + its bytes so far
        if (c == "cfp") return mixin(f, left);                                             // + the field to the left
        if (c == "cfa") return mixin(f, above_byte(x, 0) << 9 | above_byte(x, 1));         // + the field above, aligned
        if (c == "cfl") return mixin(f, field < above_values.size() ? above_values[field] : 0);   // + whole field above
        if (c == "cfn") return mixin(mixin(f, left), field < above_values.size() ? above_values[field] : 0);
        size_t p = above_row + (pos - row);                                                // cra: raw column, byte above
        uint64_t up = p < above_end ? x[p] + 1u : 0, up1 = p + 1 < above_end ? x[p + 1] + 1u : 0;
        return mixin(up << 9 | up1, pos > row ? x[pos - 1] : 0);
    }
};
