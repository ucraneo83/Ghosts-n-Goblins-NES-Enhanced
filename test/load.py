#!/usr/bin/env python3
"""Does the work of a tick fit into a frame at 60?

    python3 test/load.py [--sections 0,3] [--frames N] [--seeds 2,3] [-v]

Random buttons, Arthur invincible. For every tick: the cycles from the start of the NMI before it until
everything is done. A frame has 29,780. A tick that takes longer leaves out a picture (the next one
makes up for it). -v: what ran in the longest ticks.
"""
import argparse
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arthur import ready, where
from compare import OUR, waiting
from nes import L, labels

FRAME = 29780.5
ARCADE = "--arcade" in sys.argv                  # with the arcade look (more colours to send, the frame of the weapon)
LAB = labels()


def section(sec, frames, seed, verbose):
    g = ready(sec)[1]
    if ARCADE:
        g.look = None
        g.ram[OUR["save_flags"]] &= ~0x20
    r = random.Random(seed * 1000 + where(sec)[0])
    g.step(9)
    marks = [("start", 0xC3A2, -1), ("done", 0xC395, -1), ("task", 0xC3A9, -1), ("nmi", 0xC0F0, -1), ("nmi end", 0xC277, -1), ("parts", LAB["parts_run"], -1),
             ("view", LAB["parts_view"], -1), ("share", LAB["parts_share"], -1)]
    for n, a, k in marks:
        g.trap(a, k)
    home = g.clone()
    ticks, runs, n, left = [], 0, 0, 0
    while n < frames:
        L.nes_copy(g.h, home.h)
        runs += 1
        stage, log, m = (g.ram[0xC2], g.ram[0x715]), [], 0
        while n < frames:
            if left == 0:
                left, d = r.randint(6, 50), r.choice(("right", "right", "right", "left", "right+a", "right+b", "b", "down+b", "up", "a+b", "left+a"))
            left -= 1
            if waiting(g):
                g.ram[0x4F0] |= 0x40
                g.ram[0x647] = 0
            g.hold("+".join(x for x in d.split("+") if x != "b" or n % 6 < 4))
            g.step()
            n, m = n + 1, m + 1
            log += [(k, c, g.ram[OUR["beat_t"]], sum(1 for i in range(1, 22) if g.ram[0x4F0 + i])) for k, _, c in g.hits()]
            if g.ram[0xCD] != 3 or (g.ram[0xC2], g.ram[0x715]) != stage:
                log = log[:-40]
                break
        s = nmi = None
        for k, c, t, o in log:
            if k == 3 and s is None:
                nmi = c
            if k == 0 and nmi is not None:
                s, inside = nmi, [("start", c - nmi)]
            elif s is not None:
                inside.append((marks[k][0], c - s))
                if k == 1:
                    ticks.append((c - s, t, o, inside))
                    s = None
    v = sorted(x[0] for x in ticks)
    late = sum(x > FRAME for x in v)
    print(f"section {sec} seed {seed}: {len(v)} ticks in {n} frames; time of a tick mean {sum(v) // len(v)}, 95 % {v[int(len(v) * .95)]}, 99 % {v[int(len(v) * .99)]}, "
          f"most {v[-1]}; too long {late} ({100 * late / len(v):.1f} %); by part {[max([x[0] for x in ticks if x[1] == p] or [0]) for p in range(3)]}", flush=True)
    if verbose:
        for c, t, o, i in sorted(ticks, key=lambda x: -x[0])[:3]:
            print("     ", c, "part", t, "objects", o, " ".join(f"{a}@{b}" for a, b in i))
    return late, len(v)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sections", default=",".join(map(str, range(14))))
    ap.add_argument("--frames", type=int, default=1500)
    ap.add_argument("--seeds", default="2")
    ap.add_argument("-v", action="store_true")
    ap.add_argument("--arcade", action="store_true")
    a = ap.parse_args()
    res = [section(s, a.frames, int(q), a.v) for s in a.sections.split(",") for q in a.seeds.split(",")]
    late, n = sum(x[0] for x in res), sum(x[1] for x in res)
    print(f"{late} of {n} ticks too long: {100 * late / n:.2f} %")
