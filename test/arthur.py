#!/usr/bin/env python3
"""Arthur at 30 ticks a second against the Arthur of the original.

    python3 test/arthur.py [--sections 0,3] [--cycles N] [--seed S] [-v]
    python3 test/arthur.py --ladder 7,11,12
    python3 test/arthur.py --ride 5,9
    python3 test/arthur.py --times

Both ROMs start from the same state, without enemies, with the same random buttons, which change
only every 6 frames (2 ticks of the original, 3 of the enhanced ROM). After every 6 frames Arthur
should be at the same place. Where he lands or stops at a wall a tick can fall differently: that is
counted, not hidden. If he gets more than 12 pixels away, both go on from the original's place.

--ladder puts him on a ladder and climbs up and down: as fast as in the original?
--ride puts him on a moving platform: does it carry him to the same places, and evenly?
--times: how many frames do a jump, a throw, his invincibility and the steps of his walk take?
"""
import argparse
import collections
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compare
from compare import OUR, Pair, settle, waiting
from nes import ROM, ULT, L


PLATFORMS = 0x0C, 0x0D, 0x0E                      # up and down; to the sides (two looks)


def place(g):
    r = g.ram
    return r[0x583] * 256 + r[0x5AF], r[0x56D] * 240 + r[0x599]


def camera(g):
    r = g.ram
    return r[0x65] * 256 + r[0x64], r[0x68] * 240 + r[0x67]


BOSSES = "0:18,6:0,8:32,10:22,12:7,13:0"            # kinds 0E, 05, 15 (the dragon, twice), 05, 38 of the spawn lists


def where(sec):
    """"8:32" -> 8, 32: section 8 at entry 32 of its spawn list; "8" -> 8, None"""
    s, _, e = str(sec).partition(":")
    return int(s), int(e) if e else None


def ready(sec):
    """both at the last frame of a tick in the given section, the enhanced ROM from now on at 60.
    "8:32": and Arthur and the camera put where entry 32 of the section's spawn list appears next (the bosses:
    BOSSES below)"""
    sec, entry = where(sec)
    p = Pair(ROM, ULT, True)
    p.step(200)
    if sec:
        p.poke(0xA7, 0x0F)
    p.step(6, "start")
    if sec:
        p.step(240)
        for _ in range(sec):
            p.step(6, "a")
            p.step(12)
        p.step(6, "start")
    a, b = p.g
    for _ in range(1500):
        p.step()
        if p.bad or a.ram[0xCD] == 3 and a.ram[0x4F0] & 0x80 and p.loose is None and waiting(a):
            break
    p.step(30)
    for _ in range(30):
        if p.bad or waiting(a) and waiting(b) and a.ram[0x4E] == 2 == b.ram[0x4E]:
            break
        p.step()
    if p.bad or a.ram[0xC2] != sec or a.ram[0x4E] != 2:
        raise RuntimeError(f"section {sec}: not ready: {p.bad}, section {a.ram[0xC2]}")
    if entry is not None:
        rom = open(ROM, "rb").read()[16:]
        at = a.ram[0xC8] * 0x4000 + (rom[a.ram[0xC8] * 0x4000 + 0x38 + 2 * sec] | rom[a.ram[0xC8] * 0x4000 + 0x39 + 2 * sec] << 8) - 0x8000 + 8 * entry
        e = rom[at:at + 8]
        x = max(e[3] + 256 * e[4] - 0x50, 0x20)
        if sec < 11:
            x = max(x, 256 * e[0] + 8)
        y = e[6] * 240 + max(e[5] - 8, 0)
        cam = max(x - 128, 0), e[6] * 240       # where it comes to rest
        for g in (a, b):
            r = g.ram
            for i in range(1, 22):
                r[0x4F0 + i] = 0
            r[0xC1] = entry
            r[0x583], r[0x5AF], r[0x56D], r[0x599] = x >> 8, x & 255, y // 240, y % 240
            r[0x65], r[0x64], r[0x68], r[0x67] = cam[0] >> 8, cam[0] & 255, cam[1] // 240, cam[1] % 240
            r[0x554], r[0x509] = (x - cam[0]) & 255, (y - cam[1]) & 255
        rest, seen = 0, None
        for f in range(400):                     # both at 20 until Arthur and the camera are at rest
            for g in (a, b):
                if waiting(g):
                    g.ram[0x4F0] = g.ram[0x4F0] & 0xFE | 0x40
                    g.ram[0x647] = 0
                g.hold("")
                g.step()
            now = place(b), camera(b)
            rest, seen = rest + 1 if now == seen else 0, now
            if rest > 20 and f > 30 and waiting(a) and waiting(b) and a.ram[0x4E] == 2 == b.ram[0x4E]:
                break
        if place(a) != place(b) or camera(a) != camera(b) or a.ram[0xC2] != sec or a.ram[0xCD] != 3 or rest <= 20:
            raise RuntimeError(f"section {sec}, entry {entry}: not ready: {place(a)} {place(b)} {camera(a)} {camera(b)} section {a.ram[0xC2]} rest {rest}")
    b.ram[OUR["classic"]] = 0
    return a, b


def alone(g, switch=1):
    g.ram[0xEB] = switch                         # the original's own switch: nothing new appears, no platforms either
    if waiting(g):                               # while it draws, the original has Arthur in slot 3
        for i in range(1, 17):
            if g.ram[0x631 + i] not in PLATFORMS:
                g.ram[0x4F0 + i] = 0


def run(sec, cycles, seed, verbose):
    a, b = ready(sec)
    for g in (a, b):
        alone(g)
    home = a.clone(), b.clone()
    r = random.Random(seed * 100 + sec)
    off, away, runs, n, fast = collections.Counter(), 0, 1, 0, 0
    d, left, worst, equal, ways = "", 0, [], 0, [0, 0]
    was = None
    while n < cycles:
        if left == 0:
            left, d = r.randint(2, 9), r.choice(("right", "right", "right", "left", "right+a", "left+a", "a", "down", "up", "up+right", "", "down+right"))
        left -= 1
        old = place(b)
        for f in range(6):
            for g in (a, b):
                alone(g)
                g.hold(d)
                g.step()
        n += 1
        if a.ram[0xCD] != 3 or b.ram[0xCD] != 3 or a.ram[0xC2] != sec or a.ram[0x81] or b.ram[0x81] or a.ram[0x509] >= 0xE0:
            a, b = home[0].clone(), home[1].clone()
            runs, left, was = runs + 1, 0, None
            continue
        (ax, ay), (bx, by) = place(a), place(b)
        far = max(abs(ax - bx), abs(ay - by))
        if was:                                  # the same movement in these 6 frames?
            m = (ax - was[0], ay - was[1]), (bx - was[2], by - was[3])
            equal += max(abs(m[0][0] - m[1][0]), abs(m[0][1] - m[1][1])) <= 1
            fast += 1
            ways = [ways[0] + abs(m[0][0]), ways[1] + abs(m[1][0])]
        was = ax, ay, bx, by
        off[far] += 1
        if verbose and far > 3:
            print(f"      cycle {n} {d or 'nothing'}: original {ax},{ay} here {bx},{by} pose {a.ram[0x522]:02X}/{b.ram[0x522]:02X}")
        if far > 12:
            away += 1
            worst.append((n, d, bx - ax, by - ay))
            L.nes_transplant(b.h, a.h)
            settle(b, a)
            b.ram[OUR["classic"]] = 0
            was = None
    t = sum(off.values())
    c = [sum(v for k, v in off.items() if k <= m) for m in (0, 1, 3, 12)]
    print(f"      section {sec}, seed {seed}: {t} x 6 frames in {runs} runs; the same movement in {100 * equal / fast:.0f} %, way {ways[0]} / {ways[1]} pixels; at the same place {100 * c[0] / t:.0f} %, within 1 pixel {100 * c[1] / t:.0f} %, "
          f"3 pixels {100 * c[2] / t:.0f} %; more than 12 away {away} times {worst[:5]}", flush=True)
    return [equal, fast] + ways, t, away


def together(a, b):
    """b goes on from a's state, at 30"""
    L.nes_transplant(b.h, a.h)
    settle(b, a)
    b.ram[OUR["classic"]] = 0


def end_of_tick(a):
    for _ in range(12):
        if waiting(a) and a.ram[0x4E] == 2:
            return True
        a.step()
    return False                                 # not in play any more


def cycle(a, b, btn, track=None, switch=1):
    for f in range(6):
        for g in (a, b):
            alone(g, switch)
            g.ram[0x647] = 0
            g.hold(btn)
            g.step()
        if track is not None:
            track.append(place(b))


def ladder(sec):
    a, b = ready(sec)
    for tries in range(60):                      # is there a ladder at his feet anywhere on the screen?
        end_of_tick(a)
        x0, y0 = place(a)
        cx = camera(a)[0]
        for x in range(cx + 24, cx + 232, 8):
            c = a.clone()
            c.ram[0x583], c.ram[0x5AF] = x >> 8, x & 255
            c.ram[0x599] = (c.ram[0x599] & 0xF0) | 8
            assert L.nes_call(c.h, 0xE9CE, 0, 0, 0, 4, 20000) == 1
            if 0xBA <= L.nes_get(c.h, 0) < 0xD0:
                break
        else:
            for _ in range(40):
                alone(a)
                a.ram[0x647] = 0
                a.hold("right")
                a.step()
            continue
        a.ram[0x583], a.ram[0x5AF] = x >> 8, x & 255
        a.hold(""), a.step(6), end_of_tick(a)
        together(a, b)
        off, ways, poses = 0, [0, 0], set()
        for btn, n in (("up", 9), ("down", 5), ("up", 4), ("", 3), ("down", 8)):
            y = place(a)[1], place(b)[1]
            for _ in range(n):
                cycle(a, b, btn)
                off = max(off, abs(place(a)[1] - place(b)[1]))
                poses.add(b.ram[0x522] & 0x1F)
            ways = [w + abs(place(g)[1] - q) for w, g, q in zip(ways, (a, b), y)]
        ok = off <= 6 and ways[0] > 40 and abs(ways[0] - ways[1]) <= 8 and poses & {0x14, 0x15}
        print(f"{'ok  ' if ok else 'FAIL'}  section {sec}, ladder at x {x}: climbed {ways[0]} pixels in the original, {ways[1]} here; never more than {off} apart")
        return bool(ok)
    print(f"FAIL  section {sec}: no ladder found")
    return False


def ride(sec):
    a, b = ready(sec)
    home, r = a.clone(), a.ram
    for tries in range(300):
        if not end_of_tick(a) or r[0xCD] != 3 or r[0xC2] != sec or r[0x509] > 200:
            L.nes_copy(a.h, home.h)              # he fell: again from the beginning
            a.step(6 * (tries % 7))
            continue
        for i in range(1, 17):
            if r[0x4F0 + i] & 0x80 and r[0x631 + i] in PLATFORMS and 40 < r[0x554 + i] < 215 and 60 < r[0x509 + i] < 200:
                break
        else:
            if any(r[0x4F0 + i] & 0x80 and r[0x631 + i] in PLATFORMS and 40 < r[0x554 + i] < 215 for i in range(1, 17)):
                for _ in range(12):              # one is coming: wait for it
                    alone(a, 0)
                    a.hold("")
                    a.step()
                continue
            for _ in range(10):
                alone(a, 0)
                r[0x647] = 0
                r[0x599] = 100                   # he hovers over water and holes
                a.hold("right")
                a.step()
            continue
        y = r[0x56D + i] * 240 + r[0x599 + i] - (20 if tries % 2 else 26)
        r[0x583], r[0x5AF], r[0x56D], r[0x599] = r[0x583 + i], r[0x5AF + i], y // 240, y % 240
        a.hold("")
        on = 0
        for _ in range(40):
            alone(a, 0)
            a.step()
            on += waiting(a) and bool(r[0x4F0] & 0x10)       # (while it draws, the original swaps him with object 3)
        if on < 12 or not end_of_tick(a):
            continue
        kind = r[0x631 + i]
        together(a, b)
        off, track, on = 0, [], [0, 0]
        start = place(a)
        for _ in range(40):
            cycle(a, b, "", track, 0)
            p, q = place(a), place(b)
            off = max(off, abs(p[0] - q[0]), abs(p[1] - q[1]))
            for k, g in enumerate((a, b)):
                on[k] += bool(g.ram[0x4F0] & 0x10)
        k = 1 if kind == 0x0C else 0
        steps = [q[k] - p[k] for p, q in zip(track, track[1:])]
        # even: three ticks after each other never differ by more than rounding, except where it turns round
        jerk = sum(max(steps[j:j + 3]) - min(steps[j:j + 3]) > 1 for j in range(len(steps) - 2))
        way = max(p[k] for p in track) - min(p[k] for p in track)
        ok = off <= 3 and on[1] >= on[0] - 1 and way > 10 and jerk <= 6
        print(f"{'ok  ' if ok else 'FAIL'}  section {sec}, platform {kind:02X}: carried over {way} pixels; on it in {on[0]} / {on[1]} of 40 cycles; at most {off} apart from the "
              f"original; uneven {jerk} of {len(steps)}; steps {steps[:18]}")
        return ok
    print(f"FAIL  section {sec}: never on a platform")
    return False


def times():
    a, b = ready(0)
    ok = True

    def both(what, btn, press, prepare, going, limit=4):
        """frames until it is over, from the same moment in both"""
        nonlocal ok
        end_of_tick(a)
        n = []
        for g in (a.clone(), b):
            if g is b:
                together(a, g)
            alone(g)
            prepare(g)
            k, last, seen = 0, 0, False
            while k < 400:
                g.hold(btn if k < press else "")
                alone(g)
                g.step()
                k += 1
                if waiting(g):
                    if going(g):
                        last, seen = k, True
                    elif seen:
                        break
            n.append(last)
        good = abs(n[0] - n[1]) <= limit and n[0] > 5
        ok &= good
        print(f"{'ok  ' if good else 'FAIL'}  {what}: {n[0]} frames in the original, {n[1]} here", flush=True)

    alone(a), a.hold(""), a.step(60)
    ground = place(a)[1]
    air = lambda g: place(g)[1] != ground
    both("jump on the spot", "a", 9, lambda g: None, air)
    both("jump to the right", "right+a", 9, lambda g: None, air)
    top = []
    end_of_tick(a)
    for g in (a.clone(), b):
        if g is b:
            together(a, g)
        ys = []
        for k in range(90):
            g.hold("a" if k < 9 else "")
            g.step()
            ys += [place(g)[1]] if waiting(g) else []
        top.append(ground - min(ys))
    ok &= top[0] == top[1]
    print(f"{'ok  ' if top[0] == top[1] else 'FAIL'}  height of a jump: {top[0]} pixels in the original, {top[1]} here")

    def hurt(g):
        g.ram[0x4F0] |= 0x40
        g.ram[0x647] = 0
    both("invincible after a hit", "", 0, hurt, lambda g: g.ram[0x4F0] & 0x40)
    both("throw", "b", 6, lambda g: None, lambda g: g.ram[0x61D] & 2)
    looks = []
    end_of_tick(a)
    for g in (a.clone(), b):
        if g is b:
            together(a, g)
        n, old = 0, None
        for k in range(360):
            alone(g)
            g.hold("right" if k % 120 < 60 else "left")
            g.step()
            if waiting(g):
                n += g.ram[0x522] != old
                old = g.ram[0x522]
        looks.append(n)
    good = abs(looks[0] - looks[1]) <= 6
    ok &= good
    print(f"{'ok  ' if good else 'FAIL'}  steps of his walk in 360 frames: {looks[0]} in the original, {looks[1]} here")
    return ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sections", default=",".join(map(str, range(14))))
    ap.add_argument("--cycles", type=int, default=250)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("-v", action="store_true")
    ap.add_argument("--ladder")
    ap.add_argument("--ride")
    ap.add_argument("--times", action="store_true")
    a = ap.parse_args()
    if a.times:
        sys.exit(0 if times() else 1)
    if a.ladder or a.ride:
        sys.exit(0 if all([ladder(int(x)) for x in (a.ladder or "").split(",") if x] + [ride(int(x)) for x in (a.ride or "").split(",") if x]) else 1)
    s, t, w = [0] * 4, 0, 0
    for x in a.sections.split(","):
        c, n, away = run(int(x), a.cycles, a.seed, a.v)
        s, t, w = [i + j for i, j in zip(s, c)], t + n, w + away
    ok = s[0] / s[1] > 0.9 and w <= t / 50 and abs(s[3] / s[2] - 1) < 0.02
    print(f"{'ok  ' if ok else 'FAIL'}  Arthur at 60 ticks: moves like the original in {100 * s[0] / s[1]:.0f} % of {s[1]} times 6 frames; way {s[2]} / {s[3]} pixels "
          f"({100 * (s[3] / s[2] - 1):+.1f} %); {w} times more than 12 pixels away")
    sys.exit(0 if ok else 1)
