#!/usr/bin/env python3
"""Saving (src/save.s, src/files.s), played through the title and the file screen.

    python3 test/save.py [play] [cut] [damage] [files] [end]

play    new game, checkpoint, power off, CONTINUE: section, weapon, lives and score are back; also
        through the file screen, after a stage, after a game over, with two players and in the demo
cut     the power fails after every single write of a save: the new or the old file must be there
damage  every byte of the newest copy damaged: the older one is used; rubbish in the battery RAM: no file
files   copy, erase and options
end     both rounds finished: the file begins again and has its mark
"""
import ctypes as C
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compare import OUR, waiting
from nes import ULT, L, Nes, labels

LAB = labels()
Nes.look = None
Nes.files = False                                # here the file screen is what is tested
AC, AA, C5, LIVES, CAN = 0xAC, 0xAA, 0xC5, 0x715, 0xBB
SCORE, BONUS = [0x4E0 + 2 * i for i in range(6)], [0x70D + 2 * i for i in range(4)]
BOOT, AUTO, OVER, FILES, NEWEST, SCORE_, STAGE = range(7)
UI = OUR["part_of"] + 1
bad = []


def check(ok, what):
    if not ok:
        bad.append(what)
        print("      wrong:", what)
    return ok


def boot(sav=None, frames=330):
    g = Nes(ULT, sav=bytes(sav) if sav is not None else None)
    g.step(frames)
    return g


def tap(g, *b):
    for x in b:
        g.press(x, 4, 10)


def until_play(g, most=2500):
    for _ in range(most):
        g.step()
        if g.ram[0xCD] == 3 and g.ram[0x4F0] & 0x80 and waiting(g):
            return True
    return False


def new_game(g, file=0):
    tap(g, "start")
    g.step(60)
    tap(g, *["down"] * file)
    tap(g, "a")
    return until_play(g)


def rest(g):
    while not waiting(g):
        g.step()


def give(g, weapon=0x41, lives=5, score=(0, 1, 2, 3, 4, 5), bonus=(0, 2, 0, 1)):
    rest(g)
    r = g.ram
    r[C5] = r[0x53A] = weapon
    r[LIVES] = lives
    for a, v in zip(SCORE + BONUS, score + bonus):
        r[a] = v


def to_checkpoint(g, page=7):
    """Arthur and the camera past the end of section 0"""
    rest(g)
    r = g.ram
    r[0x583], r[0x5AF], r[0x65], r[0x64] = page, 0xA0, page, 0x20


def state(g):
    r = g.ram
    return r[AC], r[AA], r[C5], r[LIVES], [r[a] for a in SCORE + BONUS]


def newest(sav):
    """what the ROM itself finds in this battery RAM: (section, round, weapon, lives, file) or None"""
    g = boot(sav, 40)
    c = g.ram[CAN]
    assert L.nes_call(g.h, LAB["save_call"], 0, NEWEST, 0, 4, 200000) == 1
    r = g.ram
    return (r[AC], r[AA], r[C5], r[LIVES], r[OUR["cur_slot"]]) if c else None


def play():
    g = boot()
    check(g.ram[CAN] == 0, "CONTINUE without a file")
    check(new_game(g), "a new game does not begin")
    check(not any(g.wram[:192]), "something is saved before the first checkpoint")
    give(g)
    to_checkpoint(g)
    g.step(12)
    want = state(g)
    check(want[0] == 1, f"no checkpoint: {want}")
    check(newest(g.wram) == (1, 0, 0x41, 5, 0), f"saved: {newest(g.wram)}")
    print("ok    checkpoint saved")
    sav = bytes(g.wram)

    h = boot(sav)
    check(h.ram[CAN] == 1, "the title does not offer CONTINUE")
    h.shot("build/shots/continue.png")
    tap(h, "select", "select")
    h.press("start", 4, 0)
    check(until_play(h), "CONTINUE does not begin")
    got = state(h)
    check(got == want and h.ram[0xC2] == 1, f"CONTINUE: {got}, section {h.ram[0xC2]}, wanted {want}")
    h.step(30)
    h.shot("build/shots/continued.png")
    print("ok    power off, CONTINUE: section, weapon, lives, score and bonus are back" if got == want else "FAIL  CONTINUE")

    h = boot(sav)
    tap(h, "start")
    h.step(60)
    h.shot("build/shots/files_used.png")
    tap(h, "a")
    check(until_play(h) and state(h) == want, f"from the file screen: {state(h)}")
    # the stage is finished: the next one is saved
    rest(h)
    h.ram[AC] = h.ram[0xC2] = 2
    h.ram[0xBF] = 0xFF
    for _ in range(3000):
        h.step()
        if h.ram[AC] == 3 and h.ram[0xCD] == 2:
            break
    h.step(6)
    check(newest(h.wram)[:2] == (3, 0), f"after a stage: {newest(h.wram)}")
    print("ok    file screen; stage finished: saved")

    # game over: the same section, 3 lives, no score
    h = boot(sav)
    tap(h, "select", "select", "start")
    until_play(h)
    rest(h)
    h.ram[LIVES], h.ram[0x81] = 1, 0xFF
    for _ in range(4000):
        h.step()
        if h.ram[LIVES] == 0 and newest(h.wram)[3] == 3 if h.frame % 60 == 0 else False:
            break
    check(newest(h.wram) == (1, 0, 0x41, 3, 0), f"after a game over: {newest(h.wram)}")
    k = boot(h.wram)
    tap(k, "select", "select", "start")
    until_play(k)
    check(state(k)[3:] == (3, [0] * 6 + [0, 0, 5, 0]), f"continued after a game over: {state(k)}")
    # and without switching off: the CONTINUE of the original
    for _ in range(3000):
        h.step()
        if h.ram[0xA3] == 0 and h.ram[2 + 2] & 0x80 and not h.ram[2 + 4] and h.ram[0x4F0] == 0x80 and h.ram[0x522] == 0x1B:
            break
    h.step(60)
    tap(h, "select", "select", "start")
    check(until_play(h) and state(h)[0] == 1 and state(h)[3] == 3, f"CONTINUE of the original: {state(h)}")
    print("ok    game over: same section, 3 lives, score 0; CONTINUE with and without switching off")

    # two players: nothing is saved
    h = boot(sav)
    tap(h, "select", "start")
    check(until_play(h), "two players do not begin")
    to_checkpoint(h)
    h.step(12)
    check(h.ram[AC] == 1 and bytes(h.wram) == sav, "two players: the file has changed")
    # but their high score is kept
    rest(h)
    h.ram[0x8D:0x94] = (C.c_uint8 * 7)(0, 9, 8, 7, 6, 5, 0)
    h.ram[LIVES], h.ram[LIVES + 1], h.ram[0x81] = 1, 0, 0xFF
    for _ in range(900):
        h.step()
        if bytes(h.wram[:192]) != sav[:192] or bytes(h.wram) != sav:
            break
    h.step(5)
    k = boot(h.wram)
    check(bytes(h.wram[:192]) == sav[:192], "game over with two players: the file has changed")
    check(list(k.ram[0x8D:0x94]) == [0, 9, 8, 7, 6, 5, 0], f"high score of two players: {list(k.ram[0x8D:0x94])}")
    # the demo neither
    h = boot(sav, 2600)
    check(h.ram[0x94] != 0 and bytes(h.wram) == sav, f"demo: {h.ram[0x94]:02X}, file {'same' if bytes(h.wram) == sav else 'changed'}")
    print("ok    two players and the demo do not change the file; the high score is kept")
    return sav


def writes_of_save(g):
    """single steps through the next save: the battery RAM after every write"""
    shots, last = [], bytes(g.wram[:256])
    for _ in range(60000):
        L.nes_one(g.h)
        if g.bank == 11 or shots:
            now = bytes(g.wram[:256])
            if now != last:
                shots.append(bytes(g.wram))
                last = now
        if shots and waiting(g):
            break
    return shots


def cut():
    g = boot()
    new_game(g)
    give(g)
    to_checkpoint(g)
    n = 0
    for old, new, page in ((None, (1, 0, 0x41, 5, 0), None), ((1, 0, 0x41, 5, 0), (3, 0, 0x42, 7, 0), 2), ((3, 0, 0x42, 7, 0), (8, 1, 0x43, 9, 0), 7)):
        if page is not None:                     # the next save, straight from the routine
            r = g.ram
            rest(g)
            r[AC], r[AA], r[C5], r[LIVES] = new[:4]
            r[0x8D] = (r[0x8D] + 1) % 10         # a new high score, too
            keep, shots, last = g.clone(), [], bytes(g.wram[:256])
            # enter the routine as a JSR would, and go through it in single steps
            stub = LAB["save_call"]
            L.nes_set(keep.h, 1, STAGE)
            sp = L.nes_get(keep.h, 3)
            back = 0xC39C - 1
            keep.ram[0x100 + sp], keep.ram[0xFF + sp] = back >> 8, back & 255
            L.nes_set(keep.h, 3, sp - 2)
            L.nes_set(keep.h, 5, stub)
            for _ in range(30000):
                L.nes_one(keep.h)
                now = bytes(keep.wram[:256])
                if now != last:
                    shots.append(bytes(keep.wram))
                    last = now
                if keep.pc == 0xC39C:
                    break
            g.wram[:] = keep.wram[:]
            g.ram[0x4D0:0x4D2] = keep.ram[0x4D0:0x4D2]                   # the serial number
        else:
            shots = writes_of_save(g)
        seen = [newest(s) for s in shots]
        check(all(x in (old, new) for x in seen) and seen[-1] == new, f"cut: {[x for x in seen if x not in (old, new)][:3]}, last {seen[-1]}")
        first = next(i for i, x in enumerate(seen) if x == new)
        check(all(x == new for x in seen[first:]), "cut: the new file is lost again")
        n += len(shots)
        print(f"      {len(shots)} writes: the old file up to write {first}, then the new one")
    print(f"ok    power cut after each of {n} writes: always a good file")
    return bytes(g.wram)


def damage():
    g = boot()
    new_game(g)
    give(g)
    to_checkpoint(g)
    g.step(12)
    one = bytes(g.wram)
    rest(g)
    g.ram[AC], g.ram[LIVES] = 3, 7
    assert L.nes_call(g.h, LAB["save_call"], 0, AUTO, 0, 4, 200000) == 1
    sav, new, old = bytes(g.wram), newest(g.wram), newest(one)
    check(new[3] == 7 and old[3] == 5, f"two saves: {old} {new}")
    where = [i for i in range(64) if sav[i] != one[i]]
    base = where[0] & 32
    r, n = random.Random(3), 0
    for i in range(32):
        s = bytearray(sav)
        s[base + i] ^= 1 << r.randrange(8)
        got = newest(s)
        n += 1
        check(got == old, f"byte {i} damaged: {got}")
    for seed in range(60):
        got = newest(bytes(r.randrange(256) for _ in range(8192)))
        check(got is None, f"rubbish {seed}: {got}")
    # an emulator that never switches the RAM off: the stray reads of the game (docs/MMC3.md) must find $78
    sav = bytes(r.randrange(256) for _ in range(8192))
    a, b = boot(sav), boot(None, 0)
    b = Nes(ULT, sav=sav)
    L.nes_ramon(b.h, 1)
    b.step(330)
    for g in (a, b):
        new_game(g)
    differ = 0
    for i in range(900):
        for g in (a, b):
            g.hold("right+a" if i % 90 < 30 else "right+b" if i % 9 < 5 else "right")
            g.step()
        differ += bytes(a.fb) != bytes(b.fb) or bytes(a.nt) != bytes(b.nt) or bytes(a.ram) != bytes(b.ram)
    check(not differ, f"battery RAM always on: {differ} of 900 frames differ")
    for fill in (0, 0xFF, 0x78):
        check(newest(bytes([fill]) * 8192) is None, f"battery RAM full of {fill:02X}")
    print(f"ok    {n} damaged copies: the older one is used; rubbish and empty battery RAM: no file; RAM never switched off: same game")


def files():
    g = boot()
    new_game(g, 1)                               # file 2
    give(g)
    to_checkpoint(g)
    g.step(12)
    sav = bytes(g.wram)
    check(newest(sav) == (1, 0, 0x41, 5, 1), f"file 2: {newest(sav)}")
    h = boot(sav)
    tap(h, "start")
    h.step(60)
    used = lambda q: list(q.ram[UI + 9:UI + 12])
    check(used(h) == [0, 1, 0], f"files in use: {used(h)}")
    tap(h, "up", "up", "up", "a")                # round to OPTIONS, ERASE, COPY
    check(h.ram[UI] == 1, f"copy: mode {h.ram[UI]}")
    tap(h, "down", "a")                          # from file 2
    h.shot("build/shots/files_copy.png")
    tap(h, "down", "down", "a")                  # to file 3
    h.step(30)
    check(used(h) == [0, 1, 1], f"after the copy: {used(h)}")
    check(newest(h.wram) == (1, 0, 0x41, 5, 2), f"the copy: {newest(h.wram)}")
    tap(h, "down", "down", "down", "down", "a", "down", "a")     # ERASE, file 2
    h.step(10)
    h.shot("build/shots/files_sure.png")
    check(h.ram[UI] == 4, f"erase does not ask: mode {h.ram[UI]}")
    tap(h, "a")                                  # NO
    check(used(h) == [0, 1, 1], "NO has erased")
    tap(h, "down", "down", "down", "down", "a", "down", "a", "down", "a")      # YES
    h.step(30)
    check(used(h) == [0, 0, 1], f"after erasing: {used(h)}")
    # options: autosave off, 20 ticks; kept without power
    tap(h, "up", "a", "a", "down", "a")
    h.step(10)
    h.shot("build/shots/files_options.png")
    check(h.ram[OUR["save_flags"]] == 0xC0 and h.ram[OUR["classic"]] == 1, f"options: {h.ram[OUR['save_flags']]:02X}")
    k = boot(h.wram)
    check(k.ram[OUR["save_flags"]] == 0xC0 and k.ram[OUR["classic"]] == 1, "options are lost")
    sav = bytes(k.wram)
    tap(k, "start")
    k.step(60)
    tap(k, "a")
    until_play(k)
    to_checkpoint(k)
    k.step(12)
    check(k.ram[AC] == 1 and bytes(k.wram) == sav, "saved although autosave is off")
    tap(h, "b", "b")
    h.step(150)
    check(h.ram[0xC8] != 11 and h.ram[0x522] == 0x1B, "B does not go back to the title")
    print("ok    copy, erase (asks first), options (kept), B back to the title")


def end():
    g = boot()
    new_game(g)
    give(g)
    rest(g)
    g.ram[AC] = g.ram[0xC2] = 13
    g.ram[AA], g.ram[0xCF], g.ram[LIVES] = 1, 6, 1
    g.ram[0xBF] = 0xFF
    for _ in range(14000):
        g.step()
        if g.frame % 30 == 0 and any(g.wram[:64]):
            break
    g.step(10)
    got = newest(g.wram)
    flags = [g.wram[32 * i + 6] for i in range(2) if g.wram[32 * i] == 0x47]
    check(got and got[:2] == (0, 0) and got[3] == 3 and flags == [3], f"after the ending: {got}, marks {flags}")
    h = boot(g.wram)
    tap(h, "start")
    h.step(60)
    h.shot("build/shots/files_end.png")
    print("ok    after the ending the file begins again and has its mark")


if __name__ == "__main__":
    what = sys.argv[1:] or ["play", "cut", "damage", "files", "end"]
    for w in what:
        n = len(bad)
        {"play": play, "cut": cut, "damage": damage, "files": files, "end": end}[w]()
        if len(bad) > n:
            print(f"FAIL  {w}: {len(bad) - n} wrong")
    print("FAILED" if bad else "PASSED")
    sys.exit(1 if bad else 0)
