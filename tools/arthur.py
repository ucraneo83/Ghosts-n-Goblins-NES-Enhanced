#!/usr/bin/env python3
"""Tables for Arthur's jump in thirds of a step, made from your ROM: build/ult/arthur.inc.

    python3 -I tools/arthur.py ROM OUTFILE

The original has 7 numbers at $DEFD: how far he moves up or down in one step of a jump. Here each step is
cut into thirds (rounded so that three thirds are the step again), and the thirds are added up for ticks
of 1, 2 and 3 thirds, starting at every third.
"""
import sys
import zlib

prg = open(sys.argv[1], "rb").read()[16:]
assert zlib.crc32(prg) == 0xB4E4879E, "not the ROM this was made for"
step = list(prg[0x1DEFD:0x1DF04])
thirds = lambda v: [(2 * v + 3) // 6, (4 * v + 3) // 6 - (2 * v + 3) // 6, v - (4 * v + 3) // 6]
rise = [t for n in range(6, 0, -1) for t in thirds(step[n])]        # counter 6 .. 1
fall = [t for v in step + [step[6]] * 3 for t in thirds(v)]         # counter 0 .. 6, then always the last
out = ["; made by tools/arthur.py from your ROM"]
for name, t in (("a_rise_sum", rise), ("a_fall_sum", fall)):
    out.append(name + ":")
    t = (t + [0] * 40)[:40] if name == "a_rise_sum" else t
    for k in (1, 2, 3):
        out.append("        .byte " + ",".join(str(sum(t[i:i + k])) if i + k <= len(t) else "0" for i in range(32)))
open(sys.argv[2], "w", newline="\n").write("\n".join(out) + "\n")
