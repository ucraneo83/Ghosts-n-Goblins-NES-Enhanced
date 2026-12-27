#!/usr/bin/env python3
"""60 ticks a second (src/smooth.s, src/parts.s): are the pictures right, and do all others play as before?

    python3 test/smooth.py [--sections 0,3] [--frames N] [--seed S]
    python3 test/smooth.py --still [--sections 0,3] [--frames N]
    python3 test/smooth.py --story cross|two|demo|door|lance [--arcade]
    python3 test/smooth.py --taps
    python3 test/smooth.py --pause [--sections 0,9]

The first form plays the enhanced ROM with random buttons. In every frame this program works out where
each object belongs on the screen: it decided 0, 1 or 2 frames ago, so it is drawn 2/3, 1/3 or nothing of
its last step behind, moved with the camera since then. It lets the ORIGINAL sprite engine draw them
there and compares the page of this frame and the scroll position.

--still: Arthur stands still, both ROMs start from the same state. After every 3 frames everything
but Arthur himself must be the same as in the original: enemies, weapons, timers, random numbers.
(How Arthur moves: test/arthur.py.)

--story plays the enhanced ROM alone from power-on, as test/compare.py does with both: every
tick must end in time, the NMI must only send finished sprite pages, and outside of play
the scroll position on the screen must be the one of the game.
--arcade: the story in the arcade look, as the player has it (all other tests use the original colours).
--pause presses START for 1, 2 and 3 frames at every point of the 3 frames. The game must stop with a
perfectly still picture, and START must let it go on.
--taps presses B for 1, 2 and 3 frames at every point of the 3 frames: does it throw a weapon?
"""
import argparse
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compare
from compare import KEEP, OUR, REFRESH, SCRATCH, LATE, Pair, dead, visible, waiting
from nes import ROM, ULT, L, Nes

FLAGS, Y, FRAME, ATTR, X, TYPE = 0x4F0, 0x509, 0x522, 0x53B, 0x554, 0x631
FAR = 15


def part(step, thirds):
    """a third or two thirds of a step, rounded to the nearest, the same in both directions"""
    a = (abs(step) * thirds * 2 + 3) // 6
    return a if step >= 0 else -a


class Look:
    """what the enhanced ROM has at the end of a tick"""
    def __init__(s, g):
        r = s.ram = bytes(g.ram)
        s.cam = r[0x65] * 256 + r[0x64], r[0x68] * 240 + r[0x67]

    def on(s, i):
        return s.ram[FLAGS + i] & 0x80

    def world(s, i):
        r = s.ram
        return r[0x583 + i] * 256 + r[0x5AF + i], r[0x56D + i] * 240 + r[0x599 + i]


def settled(g):
    """video memory after the next NMI: with everything that is still waiting in the three queues. Without the
    attributes, which the NMI refreshes from $0400-$047F one row at a time"""
    r, chr_, nt, pal = g.ram, bytearray(g.chr), bytearray(g.nt[:0x800]), bytearray(g.pal)

    def put(at, step, end):
        while r[at] != end and at < 0x800:
            ad, n = (r[at] << 8 | r[at + 1]) & 0x3FFF, r[at + 2]
            for v in r[at + 3:at + 3 + n]:
                if ad < 0x2000:
                    chr_[ad] = v
                elif ad < 0x3F00:
                    nt[ad & 0x7FF] = v
                else:
                    k = ad & 31
                    pal[k & 15 if k & 0x13 == 0x10 else k] = v & 63
                ad += step
            at += 3 + n
    if r[0x51]:
        put(0x7A6, 1, 0)
    if r[0x50]:
        put(0x7D8, 32, 0)
    put(0x720, 1, 0xFF)
    return bytes(chr_), bytes(v for i, v in enumerate(nt) if i & 0x3FF < 0x3C0), bytes(pal)


class Referee:
    def __init__(s):
        s.o = Nes(ROM)
        s.o.step(30)
        L.nes_bankset(s.o.h, 4)

    def draw(s, log):
        """both pages for the last tick in the log (one Look for every frame)"""
        o, now = s.o, log[-1]
        r = now.ram
        o.ram[0x4F0:0x56D] = r[0x4F0:0x56D]
        o.ram[0x6D6:0x6FE] = r[0x6D6:0x6FE]
        moved = 0
        for i in range(1, 22):
            if not now.on(i):
                continue
            part_ = r[OUR["part_of"] + i]
            age = (r[OUR["part_now"]] - part_) % 3
            u = len(log) - 1 - age                   # it decided in this frame, and 3 frames before
            at = log[u]
            dx = dy = 0
            if u >= 3:
                q, was = log[u - 1].ram, log[u - 3]
                if q[FLAGS + i] & 0x80 and q[TYPE + i] == at.ram[TYPE + i] and q[OUR["part_of"] + i] == part_:
                    sx, sy = ((at.ram[p + i] - q[p + i] + at.cam[k] - was.cam[k] + 128) % 256 - 128 for k, p in enumerate((X, Y)))
                    if abs(sy) <= FAR:
                        dy = part(sy, 2 - age)
                    if abs(sx) <= FAR:
                        dx = part(sx, 2 - age)
            dx, dy = dx + now.cam[0] - at.cam[0], dy + now.cam[1] - at.cam[1]
            moved += dx != 0 or dy != 0
            if not 0 <= r[X + i] - dx <= 255:
                o.ram[FLAGS + i] &= 0x7F             # beside the screen
            o.ram[X + i], o.ram[Y + i] = (r[X + i] - dx) & 255, (r[Y + i] - dy) & 255
        # Arthur first in both pages, the others in the order of the original (src/engine.s): the original engine draws twice
        taken = lambda: sum(bytes(o.ram[i:i + 4]) != b"\xff\xff\xff\xff" for i in range(0x200, 0x300, 4))      # also those below the picture
        him, his, flag = [[], []], 0, o.ram[FLAGS]
        if flag & 0x80:
            keep = bytes(o.ram[FLAGS:FLAGS + 25])
            for i in range(1, 25):
                o.ram[FLAGS + i] &= 0x7F
            assert L.nes_call(o.h, 0x8000, 0, 0, 0, 4, 400000) == 1
            him, his = [visible(o.ram[0x200:0x300]), visible(o.ram[0x300:0x400])], taken()
            o.ram[FLAGS:FLAGS + 25] = keep
            o.ram[FLAGS] &= 0x7F
        assert L.nes_call(o.h, 0x8000, 0, 0, 0, 4, 400000) == 1
        rest, many = [visible(o.ram[0x200:0x300]), visible(o.ram[0x300:0x400])], o.ram[0x2C] > 2
        o.ram[FLAGS] = flag
        # more than 64 places are not to be had: something is left out, as in the original, but not the same
        s.full = getattr(s, "full", 0) + (many or his + taken() > 64)
        return [him[k] + rest[k] for k in (0, 1)], moved, many or his + taken() > 64


def section(sec, frames, seed, ref):
    from arthur import ready, where
    g = ready(sec)[1]
    r = random.Random(seed * 100 + where(sec)[0])
    home = g.clone()
    ticks = moved = runs = skipped = 0
    bad = None
    even = [0, 0]
    full = getattr(ref, "full", 0)
    while ticks < frames and not bad:
        L.nes_copy(g.h, home.h)
        runs, left, log = runs + 1, 0, []
        stage = g.ram[0xC2], g.ram[0x715]
        while ticks < frames and not bad:
            if left == 0:
                left, d = r.randint(6, 40), r.choice(("right", "right", "right", "left", "right+a", "right+b", "b", "down+b", "up", "a+b", "down", "left+a", ""))
            left -= 1
            if seed % 2 == 0 and waiting(g):
                g.ram[0x4F0] |= 0x40
                g.ram[0x647] = 0
            g.hold("+".join(x for x in d.split("+") if x != "b" or ticks % 8 < 4))
            g.step()
            ticks += 1
            if g.ram[0xCD] != 3 or (g.ram[0xC2], g.ram[0x715]) != stage:
                break                            # the end of play: start again
            if not waiting(g) or g.ram[0x4E] != 0 or g.ram[OUR["thirds"]] != 1:
                skipped += 1                     # too much work for one frame
                log = []
                continue
            log.append(Look(g))
            if len(log) < 7:
                continue
            log = log[-7:]
            now, last = log[-1], log[-2]
            want, m, many = ref.draw(log)
            moved += m > 0
            k = g.ram[0xB1] - 2                  # the page of this frame
            got = visible(g.ram[0x200 + 256 * k:0x300 + 256 * k])
            at = g.ram[OUR["shown_x"]], g.ram[OUR["shown_y"]], g.ram[OUR["shown_ctrl"]] & 1
            live = now.cam[0] & 255, now.cam[1] % 240, now.cam[0] >> 8 & 1
            me = (now.world(0)[0] - now.cam[0]) & 255
            # when he falls into a pit, or lands after the last hit, his task stops or sleeps: he stays where he was
            # drawn last, as in the original
            alive = now.ram[2 + 8] == 0x80 and (now.world(0) != last.world(0) or now.ram[X] != last.ram[X])
            if not many and want[k] != got or at != live or alive and me != now.ram[X]:
                dif = next(((j, u.hex(), v.hex()) for j, (u, v) in enumerate(zip(want[k], got)) if u != v), "number")
                bad = (f"frame {ticks}, part {now.ram[OUR['beat_t']]}: scroll {at} / {live}, Arthur at {now.ram[X]} / {me}, page {2 + k}: {len(want[k])} / {len(got)} sprites, "
                       f"first difference {dif}")
            if d == "right" and left > 1:        # an even walk?
                step = now.world(0)[0] - last.world(0)[0]
                even[step == 1] += step != 0
    ok = not bad and skipped <= ticks / 200
    print(f"{'same' if ok else 'FAIL'}  section {sec}, seed {seed}: {ticks} frames in {runs} runs, {skipped} pictures left out, {moved} with objects drawn between two places, {getattr(ref, 'full', 0) - full} with more than 64 sprites not compared; "
          f"walking to the right 1 pixel in {even[1]} of {sum(even)} frames" + (f"\n      {bad}" if bad else ""), flush=True)
    return ok


# ($04DA, $04DB: X and Y of the sleeping object task, which does not use them when it wakes up)
def still(sec, frames):
    from arthur import ready
    a, b = ready(sec)
    # Arthur himself: flags, place on the screen, look, colours, counters (he flickers and is hit at other moments)
    me = {k for k in (FLAGS, Y, FRAME, ATTR, X, 0x607, 0x61D, 0x631, 0x647)} | {0xCC, 0x89, 0x8A, 0x4E, 0xD1, 0x84, 0x85, 0x5C, 0x5D, 0x5E, 0x5F, 0x60, 0x61}
    me |= {0x47, 0x48, 0x4A} | set(range(0x52, 0x56)) | set(range(0x69, 0x7D))      # what the last movement left in its work space
    n, bad = 0, None
    while n * 3 < frames and not bad:
        for f in range(3):
            for g in (a, b):
                if waiting(g):                   # nothing hurts him, and he stands
                    g.ram[0x4F0] = g.ram[0x4F0] & 0xFE | 0x40
                    g.ram[0x647] = 0
                g.hold("")
                g.step()
        n += 1
        if a.ram[0xCD] != 3 or b.ram[0xCD] != 3:
            break
        x, y = bytes(a.ram), bytes(b.ram)
        gone = dead(a) & dead(b)
        d = [k for k in KEEP if x[k] != y[k] and k not in (0x4DA, 0x4DB) and k not in me and k not in REFRESH and k not in SCRATCH and k not in LATE and k not in gone
             and not 0x200 <= k < 0x400 and not 0x680 <= k < 0x6D0 and not 0xF0 <= k < 0x100]
        video = [m for m, u, v in zip(("patterns", "nametables", "palette"), settled(a), settled(b)) if u != v]
        if d or video or not waiting(a) or not waiting(b):
            bad = f"after {n} x 3 frames: " + " ".join("%04X:%02X/%02X" % (k, x[k], y[k]) for k in d[:14]) + " " + " ".join(video)
    ok = not bad and n > 40
    print(f"{'same' if ok else 'FAIL'}  section {sec}, Arthur stands still: everything else as in the original for {n} x 3 frames" + (f"\n      {bad}" if bad else ""), flush=True)
    return ok


def alone(name):
    class One:                                   # stands in for compare.Pair
        def __init__(s):
            g = Nes(ULT)
            s.g, s.bad, s.t = (g,), None, 0
            s.trap = g.trap(0xC3A2)
            s.done, s.open = [], []
            s.ticks = s.smooth = s.late = s.torn = s.apart = 0
            s.loads, s.where, s.busy, s.run = 0, [], False, 0

        def step(s, n=1, btn=""):
            g = s.g[0]
            for _ in range(n):
                g.hold(btn)
                n0 = L.nes_get(g.h, 23)
                s.busy = not waiting(g) and (s.busy or 0xC0C9 <= g.pc < 0xC0F0)      # sends graphics, frame by frame
                s.was_busy = s.busy or getattr(s, "was_busy", False) and not waiting(g)
                s.run = 0 if waiting(g) else s.run + 1      # busy at the end of so many frames in a row
                before = g.ram[OUR["tick_len"]], g.ram[OUR["phase"]], g.ram[0x4E], waiting(g)
                g.step()
                s.t += 1
                if L.nes_get(g.h, 23) != n0:     # a tick began in this frame: was the one before in time?
                    s.ticks += 1
                    if before[1] < 3:
                        s.smooth += 1
                        if not before[3] or before[2] >= before[0]:
                            # the original has these long ticks too: the next screen or new graphics are loaded
                            # (between two sections there is no object at all; and the longest tick in play takes 0.96 of a
                            # frame, test/load.py, so 3 busy frames in a row are the game waiting in a loop of its own)
                            load = g.ram[0xCD] != 3 or s.was_busy or s.run >= 3 or not any(g.ram[0x4F0:0x509])
                            s.loads += load
                            s.late += not load
                            s.where += [] if load else [(g.ram[0xC2], before[2] + 1)]
                if g.ram[OUR["phase"]] == 3 and waiting(g) and g.ram[0x39] & 0x18:
                    s.apart += (g.ram[OUR["shown_x"]], g.ram[OUR["shown_y"]], g.ram[OUR["shown_ctrl"]] & 1) != (g.ram[0x3D], g.ram[0x3E], g.ram[0x38] & 1)
                s.open.append(visible(g.oam))
                if waiting(g):
                    t = [visible(g.ram[0x200:0x300]), visible(g.ram[0x300:0x400])]
                    s.done = (s.done + [t])[-4:]
                    s.torn += sum(o not in [x for t in s.done for x in t] for o in s.open) if s.t > 30 else 0
                    s.open = []

        def poke(s, a, v):
            s.g[0].ram[a] = v

        def report(s, what):
            ok = not s.bad and not s.late and not s.torn and not s.apart and (s.smooth > 50 or name == "demo" and not s.smooth)      # the demo runs as in the original
            print(f"{'ok  ' if ok else 'FAIL'}  {what} at 60: {s.t} frames, {s.smooth} ticks in play, {s.late} not in time"
                  + (f" (section, frames: {s.where[:8]})" if s.where else "") + f", {s.loads} loaded graphics; "
                  f"unfinished sprite pages {s.torn}; scroll position not the game's outside of play {s.apart}" + (f"\n      {s.bad}" if s.bad else ""))
            return ok

    compare.Pair = lambda *a: One()
    return compare.story(None, None, name, 2, True)[0]


def taps():
    """a weapon is thrown by a new press of B; Arthur has three at most on the screen"""
    def begin(rom):
        g = Nes(rom)
        g.step(200), g.press("start", 6, 0)
        while not (g.ram[0xCD] == 3 and g.ram[0x4F0] & 0x80):
            g.step()
        g.step(120)
        ult = rom == ULT
        while not (waiting(g) and (g.ram[OUR["beat_t"]] == 2 if ult else g.ram[0x4E] == 2)):
            g.step()
        return g

    def thrown(home, at, length):
        g = home.clone()
        g.step(at)
        g.hold("b"), g.step(length), g.hold("")
        n = 0
        for _ in range(12):
            g.step()
            n = max(n, sum(1 for i in (17, 18, 19) if g.ram[0x4F0 + i]))
        return n
    res = {}
    for name, rom, cycle in (("original", ROM, 3), ("enhanced", ULT, 3)):
        home = begin(rom)
        for length in (1, 2, 3):
            res[name, length] = sum(thrown(home, at, length) > 0 for at in range(cycle)), cycle
    print("      taps that throw:", "; ".join(f"{n} {k} frame{'s' * (k > 1)}: {a} of {b}" for (n, k), (a, b) in res.items()))
    ok = all(res["enhanced", k][0] >= res["original", k][0] for k in (1, 2, 3))
    print(f"{'ok  ' if ok else 'FAIL'}  short taps of B count at least as often as in the original")
    return ok


def pause(sec):
    from arthur import ready
    home, bad, n = ready(sec)[1], [], 0
    for walk in range(90):                       # until something is on its way
        if waiting(home):
            home.ram[0x4F0] |= 0x40
            home.ram[0x647] = 0
        home.hold("right")
        home.step()
    for at in range(3):
        for length in (1, 2, 3):
            g = home.clone()
            g.hold("right"), g.step(at + 1)
            g.hold("start"), g.step(length), g.hold(""), g.step(12)
            still, before = [], place_of(g)
            for _ in range(30):
                g.step()
                still.append((g.ram[0xB1], visible(g.oam)))
            stopped = place_of(g) == before
            pages = {k: {tuple(v) for q, v in still if q == k} for k in (2, 3)}
            shake = any(len(v) > 1 for v in pages.values())
            g.hold("start"), g.step(length), g.hold("right"), g.step(20)
            goes = place_of(g) != before
            n += 1
            if not stopped or shake or not goes:
                bad.append(f"START {length} frames at {at}: " + ("" if stopped else "did not stop; ") + ("the picture trembles; " if shake else "") + ("" if goes else "does not go on"))
    print(f"{'FAIL' if bad else 'ok  '}  section {sec}, pause: {n} cases, {len(bad)} wrong" + "".join("\n      " + x for x in bad[:4]), flush=True)
    return not bad


def place_of(g):
    return bytes(g.ram[0x56D:0x5F1]), bytes(g.ram[0x63:0x69])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sections", default=",".join(map(str, range(14))))
    ap.add_argument("--frames", type=int, default=900)
    ap.add_argument("--seed", type=int, default=2)
    ap.add_argument("--story")
    ap.add_argument("--taps", action="store_true")
    ap.add_argument("--still", action="store_true")
    ap.add_argument("--pause", action="store_true")
    ap.add_argument("--arcade", action="store_true")
    a = ap.parse_args()
    if a.arcade:
        Nes.look = None
    if a.story or a.taps:
        sys.exit(0 if (alone(a.story) if a.story else taps()) else 1)
    if a.pause:
        ok = all([pause(x) for x in a.sections.split(",")])
        print("PASSED" if ok else "FAILED")
        sys.exit(0 if ok else 1)
    if a.still:
        ok = all([still(x, a.frames) for x in a.sections.split(",")])
        print("PASSED" if ok else "FAILED")
        sys.exit(0 if ok else 1)
    ref = Referee()
    ok = all([section(x, a.frames, a.seed, ref) for x in a.sections.split(",")])
    print("PASSED" if ok else "FAILED")
    sys.exit(0 if ok else 1)
