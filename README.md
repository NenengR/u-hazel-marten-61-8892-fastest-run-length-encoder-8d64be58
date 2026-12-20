# Fastest Run-Length Encoder

Entry for the make.fun bounty "Fastest Run-Length Encoder".

`main.py` (Python 3.13, standard library only) reads the single file in
`/input` and writes its run-length encoding to the matching file in
`/output`: each maximal run of equal lowercase letters becomes the letter
followed by its decimal length, so `aaabbc` becomes `a3b2c1`.

Method: a whole-line big-integer xor against itself shifted by one byte
marks run starts and repeated letters in one C-level pass. When repeats
are rare the answer is the input interleaved with `1` digits plus spliced
longer runs. When repeats are dense, run letters come from
`itertools.compress` over the marks and run lengths from splitting the
translated marks, then letters and digits are interleaved by slice
assignment with runs of ten or more spliced in.

Bounty: https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58
