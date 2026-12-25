// Where a cell of a delimited table ends, decided from the bytes read so far.
//
// A newline ends a row; a comma, tab or semicolon ends a cell unless the cell starts with a quote (" or ', perhaps after
// spaces) that is still open. If the first row has none of the three, the table is delimited by | or, if there is none either, by spaces.
#pragma once
#include <cstdint>

struct Cells {
    bool first_row = true, usual = false, bar = false, space = false, start = true, open = false;
    uint8_t quote = 0;                                    // that this cell starts with
    uint8_t other = 0;                                    // the delimiter, if it is not one of the usual three

    bool ends(uint8_t byte) {                             // to be called once for every byte
        if (byte == '\n') {
            if (first_row && !usual) other = bar ? '|' : space ? ' ' : 0;
            first_row = false;
            start = true;
            open = false;
            quote = 0;
            return true;
        }
        if (first_row) { usual |= byte == ',' || byte == '\t' || byte == ';'; bar |= byte == '|'; space |= byte == ' '; }
        if (!open && (other ? byte == other : byte == ',' || byte == '\t' || byte == ';')) { start = true; quote = 0; return true; }
        if (start && (byte == '"' || byte == '\'')) quote = byte;
        if (quote && byte == quote) open = !open;
        start = start && byte == ' ';
        return false;
    }
};
