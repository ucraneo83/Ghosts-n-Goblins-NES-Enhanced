#!/usr/bin/env python3
"""The option DIFFICULTY: what EASY changes, measured, and that NORMAL is the original.

    python3 test/difficulty.py

Measured with both settings: lives of a new game and after a game over (going on at once, and from the file), frames for a second
of the clock, how long nothing can harm Arthur after a hit, his armour at a checkpoint. The option is chosen on the screen as a
player does, and must be kept without power. The demo must not depend on it. That NORMAL plays like the original in every
byte is the subject of test/compare.py.
"""
import sys

import save
from save import AC, AA, C5, LIVES, boot, check, newest, rest, tap, to_checkpoint, until_play, bad
from compare import OUR, waiting

FLAG, EASY = OUR["save_flags"], 0x10


def console(easy, speed=60):
    """a console with the option set by hand"""
    g = boot()
    tap(g, "start")
    g.step(60)
    tap(g, "down", "down", "down", "down", "down", "a")
    if speed == 20:
        tap(g, "down", "a", "up")
    if easy:
        tap(g, "up", "a")                        # from the first line to the last one
    tap(g, "b")
    g.step(20)
    check(bool(g.ram[FLAG] & EASY) == easy, "the option is not set")
    return g


def begin(g):
    """from the file screen into a game"""
    tap(g, "a")
    return until_play(g)


def clock(g):
    """frames for ten seconds of the clock"""
    r, t, last = g.ram, [], None
    for f in range(4000):
        if waiting(g):
            r[0x4F0] |= 0x40                     # nothing harms him, nothing counts
            r[0x647] = 0
        g.step()
        if r[0x6FC] != last:
            last = r[0x6FC]
            t.append(f)
        if len(t) == 12:
            break
    return t[11] - t[1]


def protection(g):
    """a hit: how many frames from the loss of the armour until he can be harmed again"""
    r = g.ram
    for f in range(3000):
        g.hold("right" if f % 90 < 60 else "")
        g.step()
        if r[0x4F0] & 0x40 and r[0x4F0] & 0x20 and r[0x647]:
            break
    else:
        return None
    g.hold("")
    for n in range(1000):
        g.step()
        if not r[0x4F0] & 0x40:
            return n
        for i in range(1, 22):                   # nobody else disturbs
            r[0x4F0 + i] = 0
    return None


def armour(g):
    """without armour to a checkpoint: has he got it afterwards?"""
    rest(g)
    g.ram[0x4F0] |= 0x20
    to_checkpoint(g)
    for _ in range(40):
        g.step()
        if g.ram[AC] == 1:
            break
    check(g.ram[AC] == 1, "no checkpoint")
    g.step(12)
    rest(g)
    return not g.ram[0x4F0] & 0x20


def after_game_over(g):
    """the last life ends -> lives in the file, lives after CONTINUE"""
    rest(g)
    g.ram[LIVES] = 1
    for f in range(6000):
        if waiting(g):
            g.ram[0x6F6] = g.ram[0x6FA] = 0      # the clock runs out
            g.ram[0x6FC] = min(g.ram[0x6FC], 1)
        g.step()
        if g.ram[0xCD] == 2 and g.ram[LIVES] == 0:
            break
    g.step(250)                                  # the title (not longer: then the demo begins)
    file = newest(g.wram)
    tap(g, "select", "select", "start")
    if not until_play(g):
        return file and file[3], None
    return file and file[3], g.ram[LIVES]


def demo(easy):
    g = console(easy)
    tap(g, "b")                                  # to the title
    out = []
    for _ in range(3600):
        g.step()
        if g.ram[0x94]:
            out.append((bytes(g.ram[0x4F0:0x506]), bytes(g.ram[0x5AF:0x5C5]), g.ram[LIVES], g.ram[0x6FC]))
    return out


got = {}
for easy in (False, True):
    g = console(easy)
    check(begin(g), "a new game does not begin")
    lives = g.ram[LIVES]
    sav = bytes(g.wram)
    h = boot(sav)
    check(bool(h.ram[FLAG] & EASY) == easy, "the option is not kept without power")
    m = [lives, clock(g)]
    for speed in (60, 20):
        g = console(easy, speed)
        begin(g)
        m.append(protection(g))
    g = console(easy)
    begin(g)
    m.append(armour(g))
    g = console(easy)
    begin(g)
    m += after_game_over(g)
    got[easy] = m
names = ["lives when a new game begins", "frames for ten seconds of the clock", "frames without harm after a hit, at 60", "the same at 20",
         "armour back at a checkpoint", "lives in the file after a game over", "lives after CONTINUE"]
for n, a, b in zip(names, got[False], got[True]):
    print(f"      {n:42} NORMAL {a!s:6} EASY {b}")
a, b = got[False], got[True]
check(a[0] == 3 and b[0] == 5, "lives of a new game")
check(abs(a[1] - 600) <= 3 and abs(b[1] - 1200) <= 3, "the clock")
for k in (2, 3):
    check(a[k] and b[k] and abs(a[k] - 87) <= 4 and abs(b[k] - 2 * a[k]) <= 8, "the time without harm")
check(a[4] is False and b[4] is True, "the armour")
check(a[5] == 3 and b[5] == 5, "lives in the file")
check(a[6] == 3 and b[6] == 5, "lives after CONTINUE")
x, y = demo(False), demo(True)
check(len(x) > 300 and x == y, f"the demo depends on the difficulty ({len(x)}, {len(y)} frames)")
print("FAILED" if bad else "PASSED")
sys.exit(1 if bad else 0)
