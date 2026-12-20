"""Fastest run-length encoder.

Reads the single input file in /input and writes the encoding to the
matching file in /output. The encoding is each maximal run of equal
lowercase letters as the letter followed by its decimal length.

Method, verified on the kit examples and random lines against a plain
groupby encoder: a whole-line big-integer xor against itself shifted
by one byte
marks every run start (nonzero) and every repeated letter (zero) in one
C-level pass. When repeats are rare, the answer is mostly the input
interleaved with "1" digits, with the few longer runs spliced in. When
repeats are dense, run letters come from itertools.compress over the
marks and run lengths from splitting the translated marks, both C-level,
then letters and single digits are interleaved by slice assignment and
the rare runs of ten or more are spliced in.
"""

import os
from itertools import compress

# diff byte 0 (a repeat) -> placeholder 1, nonzero (a run start) -> 0,
# so splitting the translated diff on 0 gives one segment per run whose
# length is the run length minus one (plus a leading empty segment).
_TO_SEGMENTS = bytes([1] + [0] * 255)
# Segment length v -> the digit byte for run length v + 1, capped at 255;
# values above "9" mark runs that need a multi-digit splice.
_TO_DIGIT = bytes(min(49 + i, 255) for i in range(256))
# Digit byte -> 1 when it marks a run of ten or more, else 0.
_LONG_MASK = bytes([0] * 58 + [1] * 198)


def encode(data):
    n = len(data)
    if n == 1:
        return data + b"1"
    sample = data[::997]
    if sample.count(data[:1]) == len(sample) and data.count(data[:1]) == n:
        return data[:1] + str(n).encode()

    x = int.from_bytes(data, "little")
    diff = (x ^ (x << 8)).to_bytes(n + 1, "little")[:n]
    repeats = diff.count(b"\0")

    if repeats * 8 < n:
        out = bytearray(2 * n)
        out[0::2] = data
        out[1::2] = b"1" * n
        if repeats == 0:
            return bytes(out)
        parts = []
        last = 0
        pos = diff.find(b"\0")
        while pos >= 0:
            start = pos - 1
            end = pos + 1
            while end < n and diff[end] == 0:
                end += 1
            parts.append(out[last:2 * start])
            parts.append(bytes((data[start],)) + str(end - start).encode())
            last = 2 * end
            pos = diff.find(b"\0", end)
        parts.append(out[last:])
        return b"".join(parts)

    letters = bytes(compress(data, diff))
    segments = diff.translate(_TO_SEGMENTS).split(b"\0")
    try:
        seg_lens = bytes(map(len, segments))
    except ValueError:
        # A run longer than 256 letters: keep exact lengths in an array
        # and splice those runs (and any run of ten or more) in below.
        from array import array

        exact = array("I", map(len, segments))
        raw = exact.tobytes()
        digits = raw[0::4][1:].translate(_TO_DIGIT)
        out = bytearray(2 * len(letters))
        out[0::2] = letters
        out[1::2] = digits
        mask = digits.translate(_LONG_MASK)
        high = raw[1::4][1:].translate(bytes([0] + [1] * 255))
        merged = (
            int.from_bytes(mask, "little") | int.from_bytes(high, "little")
        ).to_bytes(len(mask), "little")
        parts = []
        last = 0
        index = -1
        for gap in merged.split(b"\x01")[:-1]:
            index += len(gap) + 1
            parts.append(out[last:2 * index])
            parts.append(
                bytes((letters[index],)) + str(exact[index + 1] + 1).encode()
            )
            last = 2 * index + 2
        parts.append(out[last:])
        return b"".join(parts)

    digits = seg_lens[1:].translate(_TO_DIGIT)
    out = bytearray(2 * len(letters))
    out[0::2] = letters
    out[1::2] = digits
    mask = digits.translate(_LONG_MASK)
    if b"\x01" not in mask:
        return bytes(out)
    parts = []
    last = 0
    index = -1
    for gap in mask.split(b"\x01")[:-1]:
        index += len(gap) + 1
        parts.append(out[last:2 * index])
        parts.append(bytes((letters[index],)) + str(seg_lens[index + 1] + 1).encode())
        last = 2 * index + 2
    parts.append(out[last:])
    return b"".join(parts)


def main():
    name = os.listdir("/input")[0]
    with open("/input/" + name, "rb") as handle:
        data = handle.read()
    if data.endswith(b"\n"):
        data = data[:-1]
        if data.endswith(b"\r"):
            data = data[:-1]
    result = encode(data)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open("/output/" + out_name, "wb") as handle:
        handle.write(result + b"\n")


if __name__ == "__main__":
    main()
