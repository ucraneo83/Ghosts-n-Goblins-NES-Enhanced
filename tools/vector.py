#!/usr/bin/env python3
"""Tables for speed x direction, made from your ROM: build/ult/vector1.inc, vector2.inc.

    python3 -I tools/vector.py ROM OUTDIR

The original has 16 directions at $F2A3, for each a part up/down and a part left/right (-64 .. 64), and
multiplies them with the speed bit by bit. Only 4 numbers besides 0 occur, so their products with speeds
below 64 fit into two pages.
"""
import sys
import zlib

prg = open(sys.argv[1], "rb").read()[16:]
assert zlib.crc32(prg) == 0xB4E4879E, "not the ROM this was made for"
t = prg[0x1F2A3:0x1F2E3]
parts = [int.from_bytes(t[i:i + 2], "little", signed=True) for i in range(0, 64, 2)]
sizes = sorted({abs(v) for v in parts} - {0})
assert len(sizes) == 4 and sizes[-1] < 256
out = ["; made by tools/vector.py from your ROM"]


def table(name, v):
    out.append(name + ":")
    for i in range(0, len(v), 16):
        out.append("        .byte " + ",".join(str(x) for x in v[i:i + 16]))


for name, k in (("vec_y", 0), ("vec_x", 1)):
    p = parts[k::2]
    table(name + "_kind", [0 if v == 0 else 1 if v > 0 else 128 for v in p])
    table(name + "_row", [64 * sizes.index(abs(v)) if v else 0 for v in p])
table("mul_hi", [s * a >> 8 for s in sizes for a in range(64)])
open(sys.argv[2] + "/vector2.inc", "w", newline="\n").write("\n".join(out) + "\n")
out = out[:1]
table("mul_lo", [s * a & 255 for s in sizes for a in range(64)])
open(sys.argv[2] + "/vector1.inc", "w", newline="\n").write("\n".join(out) + "\n")
