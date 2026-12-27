#!/usr/bin/env python3
"""The arcade look (src/look.s, tools/art.py) changes the picture and nothing else.

    python3 test/look.py [--sections 0,3,intro] [--frames N]
    python3 test/look.py --figures 0,1,2
    python3 test/look.py --stones

The same ROM runs twice with the same buttons, once with COLOURS: NES and once with COLOURS: ARCADE. In every frame the
state of the game, the background map and the places of all sprites must be equal; only colours and the
tiles that tools/art.py changed may differ. Then the option is changed in the middle of play.
"intro" plays from the title over PLAYER 1 READY, the intro and the map into the game. There, and in all sections, every
colour that the arcade look shows must come from its own tables: a scene that was forgotten shows up here.
--stones walks through the graveyard and back: every stone that stops Arthur is light, all that he walks past is dark, and
the mountains and the water have their colours whenever they are on the screen.
"""
import argparse
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arthur import ready
from compare import OUR, waiting
from nes import ROOT, ULT, L, Nes, labels

FLAG = OUR["save_flags"]
ATTR = range(0x53B, 0x554)
# not the state of the game: work space, the queues for the NMI, the sprite pages (compared below without colours), the stacks
FREE = set(range(0x22, 0x31)) | set(ATTR) | set(range(0x100, 0x400)) | set(range(0x720, 0x800)) | {FLAG, 0x01, 0x4DC, 0x4DD, 0x31, 0x46, 0x49, 0x4B, 0x4C, 0x4F, 0x50, 0x51, 0x52}
KEEP = [i for i in range(0x800) if i not in FREE]
rom = open(ULT, "rb").read()[16:]


def own():
    """all palettes of the arcade look, three colours each"""
    r = {(0x0F,) * 3, (0,) * 3}
    at = labels()
    for name, n in (("look_table", at["look_end"] - at["look_table"]), ("title_arcade", 32), ("map_arcade", 16), ("ready_arcade", 16)):
        a = 11 * 0x4000 + at[name] - 0x8000
        r |= {tuple(rom[a + i + 1:a + i + 4]) for i in range(0, n, 4)}
    return r


OWN = own()


def foreign(g):
    """palettes that are not from the arcade look"""
    p = bytes(g.pal)
    return [f"{'figures' if i >= 16 else 'background'} {i // 4 % 4 + 1}: " + p[i + 1:i + 4].hex(" ") for i in range(0, 32, 4) if tuple(p[i + 1:i + 4]) not in OWN]


def changed():
    """the changed tiles of figures: {tile: the palette it was made for}"""
    r = {}
    for bank, base, tiles, palette in ((5, 0x7900, range(0xA0, 0x100), 0), (5, 0x8200, range(0x70, 0x100), 0), (5, 0x8B00, range(0x70, 0x100), 0),
                                       (5, 0xAF00, range(0xC0, 0xFB), 2), (0, 0x9F00, range(0xCF, 0xFF), 0)):
        for t in tiles:
            i = base - 0x8000 + 16 * t
            a, b = rom[bank * 0x4000 + i:][:16], rom[(bank + 8 if bank else 12) * 0x4000 + i:][:16]
            if a != b:
                r[b] = palette
    return r


def reload(g):
    """the tiles of the arcade look for those that are loaded now"""
    n = 0
    for half, banks in ((0, (5, 0)), (0x1000, (6,))):
        for i in range(half, half + 0x1000, 16):
            c = bytes(g.chr[i:i + 16])
            for b in banks:
                if c in NEW[b]:
                    g.chr[i:i + 16] = NEW[b][c]
                    n += 1
                    break
    return n


NEW = {b: {rom[b * 0x4000 + i:][:16]: tuple(rom[(b + 8 if b else 12) * 0x4000 + i:][:16]) for i in range(0, 0x4000, 16)
           if rom[b * 0x4000 + i:][:16] != rom[(b + 8 if b else 12) * 0x4000 + i:][:16]} for b in (0, 5, 6)}


# where changed figures live, and how many of their tiles must have been seen: zombies, knights, small devils, Satan, the final devil
LIVE = {0: 7, 1: 12, 4: 8, 7: 7, 11: 40, 12: 40, 13: 20}


def figures(sec, frames):
    """every kind of enemy in the list of the section: are the changed tiles drawn with the palette they were made for?"""
    made, bad, met, left_out = changed(), {}, set(), []
    g = ready(sec)[1]
    bank = g.ram[0xC8]
    at = bank * 0x4000 + (rom[bank * 0x4000 + 0x38 + 2 * sec] | rom[bank * 0x4000 + 0x39 + 2 * sec] << 8) - 0x8000
    kinds = {}
    for n in range(64):
        e = rom[at + 8 * n:][:8]
        if e[0] == 0xFF or e[2] > 0x40 or e[6] > 8:
            break
        kinds.setdefault(e[2], []).append(n)
    for kind, entries in [(-1, [None])] + list(kinds.items()):       # first from the beginning of the section
        for n in entries[:2] + entries[-1:]:
            try:
                g = ready(sec if n is None else f"{sec}:{n}")[1]
                break
            except RuntimeError:
                g = None
        if not g:
            left_out.append(f"{kind:02X}" if kind >= 0 else "the beginning")
            continue
        g.look = None
        g.ram[FLAG] &= ~0x20
        reload(g)
        for f in range(frames if kind >= 0 else 2 * frames):
            if waiting(g):
                g.ram[0x4F0] |= 0x40
                g.ram[0x647] = 0
            g.hold(("right", "right", "", "left", "")[f // 40 % 5] if kind >= 0 else "right" if f % 50 < 34 else "right+a" if f % 50 < 40 else "")
            g.step()
            if g.ram[0xCD] != 3 or g.ram[0xC2] != sec:
                break
            if f < 45:
                continue                         # until what was drawn before is gone
            for i in range(0, 256, 4):
                y, t, a = g.oam[i], g.oam[i + 1], g.oam[i + 2]
                if y < 0xEF:
                    c = bytes(g.chr[16 * t:16 * t + 16])
                    if c in made and any(c):
                        met.add(c)
                        if a & 3 != made[c]:
                            types = " ".join(sorted({"%02X" % g.ram[0x631 + k] for k in range(1, 22) if g.ram[0x4F0 + k] & 0x80}))
                            bad.setdefault((t, a & 3), f"kind {kind:02X}, frame {f}: tile {t:02X} with palette {(a & 3) + 1} instead of {made[c] + 1}; figures there: {types}")
            if f > 45 and foreign(g):
                bad.setdefault("colours", f"kind {kind:02X}: " + ", ".join(foreign(g)))
    if len(met) < LIVE.get(sec, 0):
        bad["few"] = f"only {len(met)} changed tiles seen, at least {LIVE[sec]} expected: this proves nothing"
    ok = not bad
    print(f"{'ok  ' if ok else 'FAIL'}  section {sec}: {len(kinds)} kinds of enemies" + (f", not reached: {' '.join(left_out)}" if left_out else "") + f"; {len(met)} changed tiles seen" + (", all with their palette" if ok else "")
          + ("" if ok else "\n      " + "\n      ".join(list(bad.values())[:6])), flush=True)
    return ok


ROUND, LEANING = range(0xE0, 0xE4), range(0xC4, 0xC8)            # the stones of the graveyard that stop Arthur
BEHIND = [*range(0x26, 0x2E), *range(0xC0, 0xC4), 0xF0, 0xF1]     # fence and crosses
MOUNTAIN, WATER, LIGHT, DARK = range(0x04, 0x1C), range(0x00, 0x04), 0x32, (0x0F, 0x2D, 0x0A)


def stones():
    g = Nes(ULT)
    g.look = None
    g.step(200)
    g.press("start", 6, 0)
    for _ in range(2500):
        g.step()
        if g.ram[0xCD] == 3 and g.ram[0x4F0] & 0x80:
            break
    r, bad, seen, stops = g.ram, {}, {}, {}

    def colours(tile, palette):
        c = g.chr[0x1000 + 16 * tile:0x1010 + 16 * tile]
        return {g.pal[4 * palette + v] if v else 0x0F for y in range(8) for x in range(8) for v in [c[y] >> x & 1 | (c[8 + y] >> x & 1) << 1]}

    def at(tx, ty):
        a = (tx >> 5 & 1) * 0x400
        return g.nt[a + ty * 32 + (tx & 31)], g.nt[a + 0x3C0 + (ty >> 2) * 8 + ((tx & 31) >> 2)] >> ((ty & 2) << 1 | tx & 2) & 3

    for way in ("right", "left"):
        still = jump = last = 0
        for f in range(2400):
            if waiting(g):
                r[0x4F0] |= 0x40
                r[0x647] = 0
                for k in range(1, 22):
                    r[0x4F0 + k] &= 0x7F                 # no enemies
            g.hold(way + "+a" if jump else way)
            jump = max(0, jump - 1)
            g.step()
            x, cam = r[0x583] * 256 + r[0x5AF], r[0x65] * 256 + r[0x64]
            if r[0xCD] != 3 or x > 1600 and way == "right" or x < 70 and way == "left":
                break
            still = still + 1 if x == last and f > 60 else 0      # (at first he may not walk yet)
            last = x
            if still == 12:
                jump = 40
                tx = (x + 10 if way == "right" else x - 10) // 8
                t, p = at(tx, 22)                        # the upper half of a stone on the ground
                stops[tx // 2] = t
                if t not in ROUND and t not in LEANING:
                    bad.setdefault("stop", f"Arthur is stopped at {x} by tile {t:02X}, which is not one of the light stones")
            if f % 6 or cam > 0x7000:
                continue
            for ty in range(30):
                for tx in range(cam // 8 + 1, cam // 8 + 32):
                    t, p = at(tx, ty)
                    kind = "stone" if t in ROUND or t in LEANING else "behind" if t in BEHIND else "mountain" if t in MOUNTAIN and ty < 14 else "water" if t in WATER else None
                    if not kind:
                        continue
                    c = colours(t, p)
                    seen.setdefault(kind, set()).add((tx, ty))
                    if not (LIGHT in c if kind == "stone" else c <= set(DARK) if kind == "behind" else c <= {0x0F, 0x2D, 0x00} if kind == "mountain" else 0x01 in c):
                        bad.setdefault(kind, f"going {way}, camera {cam}: {kind}, tile {t:02X} at {8 * tx}, shows " + " ".join("%02X" % v for v in sorted(c)))
    n = {k: len(v) for k, v in seen.items()}
    if len(stops) < 8 or any(n.get(k, 0) < m for k, m in (("stone", 40), ("behind", 300), ("mountain", 80), ("water", 12))):
        bad["few"] = f"only {len(stops)} stops and {n}: this proves nothing"
    print(f"{'FAIL' if bad else 'ok  '}  graveyard: stopped by {len(stops)} stones; places seen: " + ", ".join(f"{k} {v}" for k, v in sorted(n.items())) + "".join(f"\n      {b}" for b in bad.values()), flush=True)
    return not bad


def intro():
    a, b = Nes(ULT), Nes(ULT)
    a.look = b.look = None
    for g in (a, b):
        g.step(150)
    a.ram[FLAG] |= 0x20
    bad, seen, f = None, set(), 0
    for f in range(1500):
        for g in (a, b):
            g.hold("start" if 60 <= f < 66 else "")
            g.step()
        x, y = bytes(a.ram), bytes(b.ram)
        dif = [k for k in KEEP if x[k] != y[k]] if waiting(a) and waiting(b) else []
        if dif:
            bad = f"frame {f}: " + " ".join("%04X:%02X/%02X" % (k, x[k], y[k]) for k in dif[:10])
            break
        seen.add(bytes(b.pal))
        if f > 20 and foreign(b):
            bad = f"frame {f}: colours that are not from the arcade look: " + ", ".join(foreign(b))
            break
    if not bad and (a.ram[0xCD] != 3 or b.ram[0xCD] != 3):
        bad = "the game has not begun"
    print(f"{'FAIL' if bad else 'ok  '}  from the title into the game: {f + 1} frames, same game in both looks, {len(seen)} sets of colours, all from the arcade look" + (f"\n      {bad}" if bad else ""), flush=True)
    return not bad


def places(page):
    b = bytes(page)
    return [(b[i], b[i + 1], b[i + 3]) for i in range(0, 256, 4) if b[i] < 0xEF and b[i + 1] != 0x6F and not (b[i] == 214 and b[i + 3] in (20, 30))]
    # ($6F: the frame of the weapon; the others: the lives. Only the arcade look has them)


def section(sec, frames):
    a = ready(sec)[1]
    # the same moment twice; the tiles of the arcade look are what its banks hold for the tiles that are loaded now
    b = a.clone()
    a.look = b.look = None
    a.ram[FLAG] |= 0x20
    b.ram[FLAG] &= ~0x20
    late = b.badvram[0]
    r, left, bad, colours = random.Random(sum(map(ord, str(sec)))), 0, None, 0
    for f in range(frames):
        if left == 0:
            left, d = r.randint(6, 40), r.choice(("right", "right", "right", "left", "right+a", "right+b", "b", "down+b", "up", "a+b"))
        left -= 1
        for g in (a, b):
            if waiting(g):
                g.ram[0x4F0] |= 0x40
                g.ram[0x647] = 0
            g.hold("+".join(x for x in d.split("+") if x != "b" or f % 6 < 4))
            g.step()
        if waiting(a) != waiting(b):
            continue                             # one is a little earlier at the end of a frame
        x, y = bytes(a.ram), bytes(b.ram)
        dif = [k for k in KEEP if x[k] != y[k]] if waiting(a) else []
        k = x[0xB1]
        if dif or bytes(a.nt) != bytes(b.nt) or waiting(a) and places(a.ram[k << 8:(k << 8) + 256]) != places(b.ram[k << 8:(k << 8) + 256]):
            bad = f"frame {f}: " + " ".join("%04X:%02X/%02X" % (k, x[k], y[k]) for k in dif[:10]) + ("" if bytes(a.nt) == bytes(b.nt) else " background map")
            break
        colours += bytes(a.pal) != bytes(b.pal)
        if f > 30 and foreign(b):
            bad = f"frame {f}: colours that are not from the arcade look: " + ", ".join(foreign(b))
            break
        if a.ram[0xCD] != 3:
            break
    if not bad and b.badvram[0] != late:
        bad = f"{b.badvram[0] - late} writes to the picture memory while the picture is drawn, last at {b.badvram[2]}:{b.badvram[1]:04X}"
    # change it in play: within half a second both show the same colours again
    if not bad and a.ram[0xCD] == 3:
        a.ram[FLAG] &= ~0x20
        for _ in range(30):
            for g in (a, b):
                g.hold("")
                g.step()
        if bytes(a.pal) != bytes(b.pal):
            bad = "the colours do not change in play"
    ok = not bad and colours > f // 2
    print(f"{'ok  ' if ok else 'FAIL'}  section {sec}: {f + 1} frames, same game in both looks, other colours in {colours}" + (f"\n      {bad}" if bad else ""), flush=True)
    return ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sections", default="0,1,2,3,4,5,6,7,8,9,10,11,12,13")
    ap.add_argument("--frames", type=int, default=600)
    ap.add_argument("--figures", help="sections")
    ap.add_argument("--stones", action="store_true")
    a = ap.parse_args()
    if a.stones:
        ok = stones()
        print("PASSED" if ok else "FAILED")
        sys.exit(0 if ok else 1)
    if a.figures:
        ok = all([figures(int(s), min(a.frames, 300)) for s in a.figures.split(",")])
        print("PASSED" if ok else "FAILED")
        sys.exit(0 if ok else 1)
    ok = all([intro() if s == "intro" else section(s, a.frames) for s in a.sections.split(",")])
    print("PASSED" if ok else "FAILED")
    sys.exit(0 if ok else 1)
