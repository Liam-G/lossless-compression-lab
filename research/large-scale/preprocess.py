"""Expose the complete reversible representation before the chosen block compressor."""

import argparse
import struct
import subprocess
import sys
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import zlib

import zstandard as zstd
from bench import commands

# Each specification mirrors the original decoder's record header and stored mode.
# The last field in every record is the body length. Only backend frames are removed.
FORMATS = {
    b"SFF1": (">BBBI", 3, "shared-shared"),
    b"LTP1": (">BBBHI", 3, "lattice-joint"),
    b"MKR1": (">BBII", 5, "modular-joint"),
    b"TVW1": (">BBI", 3, "views-bwt"),
    b"F4D1": (">BBI", 3, "four-joint"),
    b"LCA1": (">BBI", 6, "learned-coupled"),
    b"CBO1": (">BHI", 3, "checker-joint"),
    b"TGF1": (">BBH", 6, "tensor-combined"),
    b"RWL1": (">BI", 3, "wavelet-joint"),
    b"MVR1": (">BI", 3, "motion-joint"),
}
HEAD = {b"LCA1": 16, b"MVR1": 12}  # header bytes after the magic (default 8)
ZLIB = {b"TGF1"}  # frames made by zlib.compress(x, level) instead of Zstandard
# Formats with no compressor at the end, and the profile whose decoder reads them.
PLAIN = {
    b"GFH1": "gfh-3-1",
    b"QW01": "quartic",
    b"QBT1": "repdigit-tree",
    b"FWF1": "forest-nested",
    b"QFE1": "integer-composite",
    b"QMS1": "integer-composite",
    b"QFC1": "integer-composite",
    b"QMA1": "integer-composite",
    b"QGS1": "sum-0",
    b"RPS1": "rps32",
    b"QFT1": "qft255",
}
# Numbered experiments (LCP1 byte 4) that serialize records without any compressor, and those whose
# records hold zlib frames (zlib.compress(x) at the default level). Study 18 is plain for its first three profiles.
LCP_PLAIN = (1, 2, 3, 4, 5, 6, 7, 10, 11, 15)
LCP_ZLIB = (8, 9, 13, 16)
PROFILES = (
    "gfh-3-1",
    "pilot02-first-exact",
    "pilot03-power-add-8",
    "pilot04-10-2-signed-checkpoints",
    "pilot05-local-bytes",
    "carry-joint",
    "repdigit-tree",
    "qft255",
    "sum-0",
    "integer-modular-adjusted",
    "integer-composite",
    "quartic",
    "checker-direct",
    "study18-direct-enumerative",
    "pilot08-search",
    "pilot09-direct",
    "pilot09-combined",
    "tensor-combined",
    "pilot13-direct-64",
    "pilot13-combined-64",
    "views-joint",
    "pilot15-combined",
    "pilot16-intervals-regions",
    "pilot16-fixed",
    "wavelet-color",
    "wavelet-joint",
    "motion-joint",
    "pilot01-fixed-direct",
    "pilot01-adaptive-ratios",
    "shared-shared",
    "shared-factor",
    "lattice-joint",
    *(
        "lattice-rows-" + mode
        for mode in (
            "literal",
            "framed",
            "above",
            "delta",
            "columns",
            "joint",
            "select",
            "fields",
            "positions",
            "field-positions",
            "route-select",
            "prefix",
            "field-prefix",
        )
    ),
    *(
        "checker-bitmap-" + name
        for name in (
            *(
                p + "-" + form
                for p in ("direct", "xor", "orbit")
                for form in ("flat", "tree", "book", "planes", "hot", "hotplanes")
            ),
            "rotated-book",
            "select",
        )
    ),
    "modular-joint",
    "modular-adaptive",
    "modular-direct",
    "views-bwt",
    "views-mtf",
    "four-direct",
    "four-rank",
    "four-equivalent",
    "four-orbit",
    "four-joint",
    "learned-coupled",
    "witness-joint",
    "pilot06-checker-3-fixed",
    "pilot07-pre-1",
    "pilot10-fixed",
    "pilot10-conditional",
    "pilot11-dag",
)


def take(source, size):
    data = source.read(size)
    if len(data) != size:
        raise ValueError("Truncated representation")
    return data


def frame_offset(magic, fields):
    """Bytes preceding the frame, or None for a literal body."""
    if magic == b"SFF1" and fields[0] == 0:
        return None
    if magic == b"LTP1" and fields[1] == 255:
        return None
    if magic == b"MKR1" and fields[0] == 0:
        return None
    if magic == b"TVW1" and fields[1] == 3:
        return None
    if magic == b"F4D1" and fields[0] & 3 == 2:
        return None
    if magic == b"CBO1" and fields[0] == 3:
        return None
    if magic in (b"RWL1", b"MVR1") and fields[0] == 255:
        return None
    if magic == b"LCA1":
        if fields[0] == 255:
            return None
        return 32 * (fields[0] >= 2) + 8 * bool(fields[1] & 2)
    return 0


def witness_body(src, dst, transform):
    size_mode = take(src, 9)
    dst.write(size_mode)
    mode = size_mode[-1]
    if mode <= 1:
        body = src.read()
        dst.write(transform(body) if mode else body)
        return
    if mode not in (2, 3, 4):
        raise ValueError("Unknown witness mode")
    for columns in (6, 9):
        dst.write(take(src, 4))  # Number of witnesses in this group.
        for _ in range(1 if mode == 3 else columns):
            compressed = True
            if mode != 3:
                kind = take(src, 1)
                dst.write(kind)
                compressed = kind != b"\0"  # All-zero column has no body.
            length = int.from_bytes(take(src, 4), "big")
            data = take(src, length)
            if compressed:
                data = transform(data)
            dst.write(len(data).to_bytes(4, "big"))
            dst.write(data)
    if src.read(1):
        raise ValueError("Trailing witness data")


def var(n):
    out = bytearray()
    while True:
        out.append((n & 127) | (128 * (n > 127)))
        n >>= 7
        if not n:
            return bytes(out)


def read_var(src):
    n = shift = 0
    while True:
        b = take(src, 1)[0]
        n |= (b & 127) << shift
        if b < 128:
            return n
        shift += 7


def lcp_frames(data, restore):
    """Numbered experiments 8, 9, 13 and 16: replace every zlib frame by the bytes it holds.

    Where the frames sit is found by running the original decoder with zlib.decompress watched, so every block
    choice of the encoder is kept. Each 32 KiB record gets a small table (frame count, then the gap before each
    frame and its unpacked length); restore packs each piece again with zlib and checks nothing else moved."""
    src = BytesIO(data)
    head = take(src, 14)
    out = BytesIO()
    out.write((b"LCP1" if restore else b"LCZP") + head[4:])
    if restore:
        while header := src.read(4):
            chunk = BytesIO(take(src, int.from_bytes(header, "big")))
            pieces = [(read_var(chunk), read_var(chunk)) for _ in range(read_var(chunk))]
            native = BytesIO()
            for gap, size in pieces:
                native.write(take(chunk, gap))
                native.write(zlib.compress(take(chunk, size)))
            native.write(chunk.read())
            out.write(len(native.getvalue()).to_bytes(4, "big") + native.getvalue())
        return out.getvalue()
    import collection
    import wire

    module = collection.module_for(head[4])
    seen = []
    real = zlib.decompress

    def watch(frame, *args, **kwargs):
        frame = bytes(frame)
        result = real(frame, *args, **kwargs)
        seen.append((frame, result))
        return result

    while header := src.read(4):
        chunk = take(src, int.from_bytes(header, "big"))
        seen.clear()
        zlib.decompress = watch
        try:
            wire.decode(module, chunk)
        finally:
            zlib.decompress = real
        table, body, cursor = [var(len(seen))], bytearray(), 0
        for frame, raw in seen:
            at = chunk.find(frame, cursor)
            if at < 0 or zlib.compress(raw) != frame:
                raise ValueError("A zlib frame cannot be rebuilt exactly")
            table += [var(at - cursor), var(len(raw))]
            body += chunk[cursor:at] + raw
            cursor = at + len(frame)
        prepared = b"".join(table) + bytes(body) + chunk[cursor:]
        out.write(len(prepared).to_bytes(4, "big") + prepared)
    return out.getvalue()


def carry_tree(src, dst, size, restore, depth=0):
    """CRT1 node: the same tree, with every Zstandard leaf replaced by the bytes it holds (its size is known)."""
    if depth > 16:
        raise ValueError("Excessive tree depth")
    tag = take(src, 1)[0]
    dst.write(bytes([tag]))
    if tag == 0:
        dst.write(take(src, size))
    elif tag == 1:
        if restore:
            frame = zstd.ZstdCompressor(level=3).compress(take(src, size))
            dst.write(len(frame).to_bytes(4, "big") + frame)
        else:
            frame = take(src, int.from_bytes(take(src, 4), "big"))
            raw = zstd.ZstdDecompressor().decompress(frame, max_output_size=size)
            if len(raw) != size:
                raise ValueError("Incorrect carry-tree leaf size")
            dst.write(raw)
    elif tag == 2:
        half = size // 2
        carry_tree(src, dst, half, restore, depth + 1)
        carry_tree(src, dst, size - half, restore, depth + 1)
    elif tag == 3:
        dst.write(take(src, 1))
        carry_tree(src, dst, size, restore, depth + 1)
    else:
        raise ValueError("Invalid carry-tree opcode")


def transcode(data, restore=False):
    src = BytesIO(data)
    tag = take(src, 4)
    if tag == (b"CRTP" if restore else b"CRT1"):
        dst = BytesIO()
        size = int.from_bytes(take(src, 8), "big")
        dst.write((b"CRT1" if restore else b"CRTP") + size.to_bytes(8, "big"))
        while size:
            n = min(size, 4 << 20)
            carry_tree(src, dst, n, restore)
            size -= n
        if src.read(1):
            raise ValueError("Trailing carry-tree data")
        return dst.getvalue(), "carry-joint"
    if (tag == b"LCP1" and not restore and len(data) >= 14 and data[4] in LCP_ZLIB) or (
        tag == b"LCZP" and restore
    ):
        return lcp_frames(data, restore), "collection"
    for outer, prepared, decoder in (
        (b"RGR1", b"RGP1", "lattice-rows-select"),
        (b"CBZ1", b"CBP1", "checker-bitmap-select"),
    ):
        if tag == outer and not restore:
            stream = zstd.ZstdDecompressor().decompress(src.read())
            if not stream.startswith(prepared):
                raise ValueError("Invalid prepared representation")
            return stream, decoder
        if tag == prepared and restore:
            return outer + zstd.ZstdCompressor(level=3).compress(data), decoder
    if tag == b"LCP1" and len(data) >= 14 and (data[4] in LCP_PLAIN or (data[4] == 18 and data[5] <= 2)):
        # These formats serialize their records without a terminal general compressor.
        return data, "collection"
    if tag in PLAIN:
        # Written bit by bit with no compressor at the end: the archive is the transform's output.
        return data, PLAIN[tag]
    magic = tag[:3] + b"1" if restore and tag.endswith(b"P") else tag
    if magic not in FORMATS and magic != b"WFW1":
        raise ValueError(f"Unsupported format {tag!r}")
    if restore != (tag != magic):
        raise ValueError("Incorrect direction for this stream")
    dst = BytesIO()
    dst.write(magic if restore else magic[:3] + b"P")
    level = 9 if magic == b"WFW1" else FORMATS[magic][1]
    if magic in ZLIB:
        convert = (lambda x: zlib.compress(x, level)) if restore else zlib.decompress
    else:
        convert = (
            zstd.ZstdCompressor(level=level).compress
            if restore
            else zstd.ZstdDecompressor().decompress
        )
    if magic == b"WFW1":
        witness_body(src, dst, convert)
        return dst.getvalue(), "witness-joint"
    record_format, _, codec = FORMATS[magic]
    record = struct.Struct(record_format)
    dst.write(take(src, HEAD.get(magic, 8)))
    while header := src.read(record.size):
        *fields, length = record.unpack(header)
        body = take(src, length)
        offset = frame_offset(magic, fields)
        if offset is not None:
            body = body[:offset] + convert(body[offset:])
        dst.write(record.pack(*fields, len(body)))
        dst.write(body)
    return dst.getvalue(), codec


def prepare(source, profile, work):
    native = work / "selected"
    enc, _, env, _ = commands(profile, source, native, work / "unused", work)
    subprocess.run(enc, env=env, check=True, stdout=subprocess.DEVNULL)
    return transcode(native.read_bytes())[0]


def restore(data, output, work):
    native, codec = transcode(data, restore=True)
    archive = work / "selected"
    archive.write_bytes(native)
    if codec == "collection":
        dec = [
            sys.executable,
            Path(__file__).with_name("collection.py"),
            "decode",
            archive,
            output,
        ]
        env = None
    else:
        _, dec, env, _ = commands(codec, work / "unused", archive, output, work)
    subprocess.run(dec, env=env, check=True, stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    enc = sub.add_parser("prepare")
    enc.add_argument("profile", choices=PROFILES)
    for command in (enc, sub.add_parser("restore")):
        command.add_argument("source", type=Path)
        command.add_argument("output", type=Path)
    a = parser.parse_args()
    with TemporaryDirectory(dir=a.output.parent) as tmp:
        if a.action == "prepare":
            prepared = prepare(a.source, a.profile, Path(tmp))
            with a.output.open("xb") as dest:
                dest.write(prepared)
        else:
            restore(a.source.read_bytes(), a.output, Path(tmp))
