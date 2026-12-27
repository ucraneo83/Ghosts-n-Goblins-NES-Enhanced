#!/usr/bin/env python3
"""The original and the enhanced ROM side by side: how often a second does the game decide, in how many steps a second does Arthur walk?

    python3 test/benchmark.py [--places 0,1,8:32] [--frames 900]

Both begin at the same place with the same state and get the same buttons; nothing can harm Arthur. Counted is on a console of our own
(test/core.cpp, compared with Mesen), so a second is 60.1 frames as on an NTSC NES. The game is made for 20 decisions a second. Fewer: it slows down, or the counter of
the game rests, as at the beginning in the throne hall. The steps are counted while he moves.
"""
import argparse
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arthur import BOSSES, ready
from compare import waiting

RATE = 60.0988


def run(g, place, frames, seed, ours):
    r, left, d = random.Random(f"{place} {seed}"), 0, ""
    sec, last, decisions, n = g.ram[0xC2], g.ram[0x83], 0, 0
    place_ = lambda: (g.ram[0x583], g.ram[0x5AF], g.ram[0x56D], g.ram[0x599])
    seen, rest, moving, steps = place_(), 9, 0, 0
    for f in range(frames):
        if left == 0:
            left, d = r.randint(6, 50), r.choice(("right", "right", "right", "left", "right+b", "b", "down+b", "up", "right+a"))
        left -= 1
        g.hold("+".join(x for x in d.split("+") if x != "b" or f % 6 < 4))
        g.step()
        if waiting(g):
            g.ram[0x4F0] = g.ram[0x4F0] & 0xFE | 0x40
            g.ram[0x647] = 0
        if g.ram[0xCD] != 3 or g.ram[0xC2] != sec:
            break
        n += 1
        decisions += (g.ram[0x83] - last) & 0xFF
        last = g.ram[0x83]
        now = place_()
        if now != seen:
            if rest < 4:                         # (the first step after a rest has no time before it)
                moving += rest + 1
                steps += 1
            rest, seen = 0, now
        else:
            rest += 1
    return n, decisions, moving, steps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--places", default=",".join(map(str, range(14))) + "," + BOSSES)
    ap.add_argument("--frames", type=int, default=900)
    ap.add_argument("--seeds", default="1")
    a = ap.parse_args()
    total = [[0] * 4, [0] * 4]
    show = lambda x: f"{x[1] * RATE / max(x[0], 1):5.1f} {x[3] * RATE / max(x[2], 1):5.1f} ({x[0]} frames)"
    print("place      original: decisions, steps of Arthur a second    enhanced")
    for place in a.places.split(","):
        t = [[0] * 4, [0] * 4]
        for seed in a.seeds.split(","):
            for k, g in enumerate(ready(place)):
                for q, v in enumerate(run(g, place, a.frames, seed, k)):
                    t[k][q] += v
                    total[k][q] += v
        print(f"{place:10} {show(t[0]):48} {show(t[1])}", flush=True)
    print(f"{'all':10} {show(total[0]):48} {show(total[1])}")


if __name__ == "__main__":
    main()
