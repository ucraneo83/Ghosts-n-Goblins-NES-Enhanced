#!/usr/bin/env python3
"""The enhanced ROM in the QuickNES core (RetroArch on telephones and handhelds) beside our own core, both with $FF in all
memory at power-on, played with the same buttons.

    python3 test/quicknes.py MOVIE [PICTURES]      a movie of test/player.cpp: one byte of buttons a frame, from power-on

Every tick is compared by the memory of the game at the moment it begins to wait for the next one. Needs QuickNES' libretro
core (QUICKNES=path) and the wrapper qnes.py of the FF1 project (QNES=its folder)."""
import ctypes as C
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.environ.get("QNES", os.path.expanduser("~/ff1/test/nes")))
from nes import PAD, ULT, L, Nes
from qnes import KEYS, QNes

Nes.look, Nes.files = None, False
BITS = [(PAD[k], KEYS[k]) for k in PAD]


def ours_ff():
    g = Nes(ULT, power=1)
    for m, v in ((g.ram, 255), (g.wram, 255), (g.chr, 255), (g.nt, 255), (g.oam, 255), (g.pal, 63)):
        C.memset(m, v, len(m))
    return g


def quick(sav=None):
    q = QNes(ULT, sav=sav)
    if sav is None:
        C.memset(q.wram, 255, len(q.wram))
    first = bytes(q.ram)
    return q, first


def frame(q, b):
    q.joy = {k for m, k in BITS if b & m}
    q.step()


STATE = [0xC2, 0xAA, 0xCD, 0x715, 0xC5, 0x583, 0x5AF, 0x56D, 0x599, 0x522, 0x4F0, 0x6F6, 0x6FA, 0x6FC, 0x64, 0x65, 0xC9, 0xBF]


def main(movie, pics=None):
    v = open(movie, "rb").read()
    g = ours_ff()
    L.nes_render(g.h, 0)
    states, rams = [], []
    for b in v:
        if L.nes_frame(g.h, b) == 2:
            print("our core: the program stopped"); return 1
        states.append(bytes(g.ram[a] for a in STATE)); rams.append(bytes(g.ram))
    print(f"our core, $FF in all memory: {len(v)} frames, section {g.ram[0xC2]}, x {g.ram[0x583] * 256 + g.ram[0x5AF]}, lives {g.ram[0x715]}")
    ok = False
    for off in (0, 1, 2, -1, -2, 3, -3):
        q, first = quick()
        if off == 0:
            print("QuickNES: memory at power-on", {x: first.count(x) for x in set(first)} if len(set(first)) < 5 else "mixed")
        for _ in range(max(off, 0)):
            frame(q, 0)
        same = n = 0
        worst = None
        for i, b in enumerate(v[max(-off, 0):], max(-off, 0)):
            frame(q, b)
            s = bytes(q.ram[a] for a in STATE)
            n += 1
            if s == states[i]:
                same += 1
            elif worst is None and i > 400:
                worst = i
            if i == 1500 and same < n * .5:
                break
        end = bytes(q.ram)
        d = [a for a in range(0x800) if end[a] != rams[-1][a]]
        print(f"QuickNES, {off:+d} frames: {same} of {n} frames equal, first other frame {worst}, section {q.ram[0xC2]}, x {q.ram[0x583] * 256 + q.ram[0x5AF]}, lives {q.ram[0x715]}, "
              f"{len(d)} bytes of 2048 differ at the end {['%03X' % a for a in d[:20]]}", flush=True)
        if n == len(v) - max(-off, 0) and q.ram[0xC2] == g.ram[0xC2] and same > n * .95:
            ok = True
            break
    if not ok:
        return 1
    if pics:
        os.makedirs(pics, exist_ok=True)
        q, _ = quick()
        for _ in range(max(off, 0)):
            frame(q, 0)
        for i, b in enumerate(v[max(-off, 0):]):
            frame(q, b)
            if i % 240 == 150 or i in (190, 230, 262):
                q.shot(f"{pics}/q{i:06d}.png")
    sav = bytes(q.wram)                                          # what the battery keeps: off, on again
    q, _ = quick(sav)
    for i in range(200): frame(q, 0)
    for i in range(6): frame(q, 8)
    for i in range(60): frame(q, 0)
    if pics: q.shot(f"{pics}/z_files.png")
    for i in range(5): frame(q, 1)
    for i in range(1500):
        frame(q, 8 if i % 40 < 5 and q.ram[0xCD] != 3 else 0)
        if q.ram[0xCD] == 3 and q.ram[0x4F0] & 0x80: break
    if pics: q.shot(f"{pics}/z_loaded.png")
    print(f"QuickNES, power off and on, file 1: section {q.ram[0xC2]}, lives {q.ram[0x715]} (saved in section {g.ram[0xC2]}, lives {g.ram[0x715]})")
    return 0


sys.exit(main(*sys.argv[1:]))
