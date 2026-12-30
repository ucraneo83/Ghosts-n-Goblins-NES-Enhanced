#!/usr/bin/env python3
"""The title is the original's own.

    python3 test/title.py

Tiles, maps and colours of the title are the original's in the ROM; in the NES colours the title is equal to the original's in every
dot, with and without CONTINUE; in the arcade look only the colours differ, and the logo is white and red with a blue shadow. (Builds
13 and 14 had the word ENHANCED in the frame of the logo: they must fail here.)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nes import ROM, ROOT, ULT, Nes

LOGO = range(14 * 32 + 8, 14 * 32 + 25)                         # "GOBLINS", lower half
data, orig = open(ULT, "rb").read(), open(ROM, "rb").read()
place = lambda bank, a: 16 + bank * 0x4000 + (a & 0x3FFF)
LOGO_ROW = orig[place(3, 0x8288 + 5 * 20):][:17]
fails = []


def check(ok, text):
    print(("ok    " if ok else "FAIL  ") + text, flush=True)
    if not ok:
        fails.append(text)


def title(rom, look, more):
    g = Nes(rom)
    g.look = look
    for _ in range(250):
        if more:                                                 # as after a game of two players: CONTINUE and the score of the second
            g.ram[0xBB] = g.ram[0xA2] = 1
        g.step()
    assert bytes(g.nt[k] for k in LOGO) == LOGO_ROW and g.ram[0xC8] == 3, "no title"
    assert (g.nt[22 * 32 + 13] == 0x0C) == more, "CONTINUE"
    if rom is ULT:
        g.shot(os.path.join(ROOT, f"build/shots/title_{'nes' if look else 'arcade'}{'_continue' if more else ''}.png"), 3)
    return bytes(g.fb), bytes(g.pal), bytes(g.nt[:0x400]), bytes(g.chr), bytes(g.oam)


os.makedirs(os.path.join(ROOT, "build/shots"), exist_ok=True)
off = [i for b in (0, 3) for i in range(place(b, 0x8000), place(b, 0x8000) + 0x4000) if data[i] != orig[i]]
check(not off and data[place(15, 0xC80C):][:32] == orig[place(7, 0xC80C):][:32], f"tiles, maps and colours of the title in the ROM: {len(off)} bytes are not the original's")
for more in (False, True):
    name = "title" + " with CONTINUE" * more
    o, n, c = title(ROM, "nes", more), title(ULT, "nes", more), title(ULT, None, more)
    dots = sum(x != y for x, y in zip(o[0], n[0]))
    check(dots == 0 and o[1] == n[1] and o[2] == n[2], f"{name}, NES colours: {dots} dots differ from the original's")
    logo = {c[0][256 * y + x] for y in range(72, 119) for x in range(72, 192)}
    check(o[2] == c[2] and logo == {0x0F, 0x16, 0x11, 0x30}, f"{name}, arcade colours: the original's map; the logo in " + " ".join("%02X" % v for v in sorted(logo)))
    figure = {(o[4][i + 3] + dx, o[4][i] + 1 + dy) for i in range(0, 256, 4) if o[4][i] < 0xEF for dx in range(8) for dy in range(16)}      # the lance has a grey outline
    check(all((x == 0x0F) == (y == 0x0F) for k, (x, y) in enumerate(zip(o[0], c[0])) if (k % 256, k // 256) not in figure) and len(figure) < 1000,
          f"{name}, arcade colours: every dot of the background is lit where the original's is")
print("PASSED" if not fails else "FAILED")
sys.exit(1 if fails else 0)
