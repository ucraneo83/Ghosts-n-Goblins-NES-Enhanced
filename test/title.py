#!/usr/bin/env python3
"""ENHANCED on the title (tools/ribbon.py) is there, can be read, has the colours of the logo, and changes nothing else.

"Ribbon" is the place of 104 x 16 dots in which it stands, in the lower line of the frame around the logo.

    python3 test/title.py [picture demo files two cross lance]      nothing named: all; cross:nes, cross:arcade: with one set of colours

picture  the untouched original beside the enhanced ROM: all dots of the title outside of the ribbon are equal, inside are the
         letters of src/title_ribbon.txt. With and without CONTINUE, in both looks. In the ROM only the ribbon's places differ
others   the enhanced ROM beside itself without the ribbon's data, from power-on, with the same buttons: in every frame the
         memory is equal and every dot on the screen too, except for the ribbon while the title is shown. "files" goes through
         the file screen and the options, the others are the stories of test/compare.py: demo, two players until both are out,
         all stages with both endings
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compare import story
from nes import ROM, ROOT, ULT, Nes, labels, ribbon

X, Y, W, H = 80, 120, 104, 16                                    # the ribbon on the screen
RECT = [256 * y + x for y in range(Y, Y + H) for x in range(X, X + W)]
OUTSIDE = sorted(set(range(256 * 240)) - set(RECT))
# (the ribbon as tiles, and the line of the logo above it: "GOBLINS", lower half)
CELLS = [(Y // 8 + r) * 32 + X // 8 + c for r in (0, 1) for c in range(W // 8)]
LOGO = range(14 * 32 + 8, 14 * 32 + 25)
data, orig = open(ULT, "rb").read(), open(ROM, "rb").read()
place = lambda bank, a: 16 + bank * 0x4000 + (a & 0x3FFF)
ROWS = b"".join(data[place(b, a):][:n] for b, a, n in ribbon() if b == 3)
LOGO_ROW = orig[place(3, 0x8288 + 5 * 20):][:17]
fails = []


def check(ok, text):
    print(("ok    " if ok else "FAIL  ") + text, flush=True)
    if not ok:
        fails.append(text)


def without():
    """the enhanced ROM without the data of the ribbon"""
    r = bytearray(data)
    for b, a, n in ribbon():
        old = orig[place(b, a):][:n]
        i = place(15 if b == 7 else b, a)
        r[i:i + n] = old
        if b == 0:                                               # the copy with the tiles of the arcade look
            i = place(12, a)
            r[i:i + n] = old
    i = place(11, labels()["title_arcade"])
    assert r[i:i + 4] == bytes((0x0F, 0x16, 0x2C, 0x11))
    r[i + 1] = r[i + 3] = 0
    return bytes(r)


def title(g):
    """the title is in the picture memory, with its logo"""
    return bytes(g.nt[k] for k in LOGO) == LOGO_ROW and g.ram[0xC8] == 3


def letters():
    """the lines of the drawing, as sets of white dots of each letter"""
    r, name = {}, None
    for l in open(os.path.join(ROOT, "src/title_ribbon.txt"), encoding="utf-8"):
        l = l.rstrip()
        if len(l) == 1 and l.isalpha():
            name = r.setdefault(l, [])
        elif l and l[0] in ".#":
            name.append(l)
    return r


def read(fb, face):
    """what is written there: from left to right the letter whose dots all have a colour of `face` and whose gaps have not"""
    at = lambda x, y: fb[256 * (Y + y) + X + x] in face
    glyphs, out, x = letters(), "", 1
    while x < W - 1:
        for n, g in glyphs.items():
            w = len(g[0])
            if x + w < W and all(at(x + i, 2 + y) == (g[y][i] == "#") for y in range(10) for i in range(w)):
                out, x = out + n, x + w
                break
        else:
            x += 1
    return out


def picture():
    # the ROM: in the banks of the original's tiles and maps nothing else is changed
    allowed = {place(15 if b == 7 else b, a) + i for b, a, n in ribbon() for i in range(n)}
    off = [i for b in (0, 3) for i in range(place(b, 0x8000), place(b, 0x8000) + 0x4000) if data[i] != orig[i] and i not in allowed]
    a = place(15, 0xC80C)
    check(not off and data[a:a + 32] == orig[place(7, 0xC80C):][:1] + b"\x25\x3C\x22" + orig[place(7, 0xC80C):][4:32],
          f"tiles, maps and colours of the title: {len(allowed)} bytes belong to the ribbon, {len(off)} others are changed")
    for more in (False, True):
        shots = []
        for rom, look in ((ROM, "nes"), (ULT, "nes"), (ULT, None)):
            g = Nes(rom)
            g.look = look
            for _ in range(250):
                if more:                                         # as after a game of two players: CONTINUE and the score of the second
                    g.ram[0xBB] = g.ram[0xA2] = 1
                g.step()
            assert title(g), "no title"
            assert (g.nt[22 * 32 + 13] == 0x0C) == more, "CONTINUE"
            shots.append((bytes(g.fb), bytes(g.pal), bytes(g.nt[:0x3C0])))
            g.shot(os.path.join(ROOT, f"build/shots/title_{'nes' if look else 'arcade'}{'_continue' if more else ''}.png"), 3) if rom is ULT else None
        o, n, c = shots
        dots = sum(o[0][k] != n[0][k] for k in OUTSIDE)
        cells = [k for k in range(0x3C0) if o[2][k] != n[2][k]]
        check(dots == 0 and cells == CELLS and o[1][16:] == n[1][16:] and {k for k in range(32) if o[1][k] != n[1][k]} == {1, 3},
              f"title{' with CONTINUE' * more}, original beside ours in the NES colours: {dots} dots differ outside of the ribbon; {len(cells)} places of the map")
        for s, red, blue, white, name in ((n, 0x25, 0x22, 0x31, "NES"), (c, 0x16, 0x11, 0x30, "ARCADE")):
            word = read(s[0], (red, white))
            dot = lambda x, y: s[0][256 * y + x]
            seen = {dot(x, y) for y in range(Y, Y + H) for x in range(X, X + W)}
            logo = {dot(x, y) for y in range(72, 119) for x in range(72, 192)}
            check(word == "ENHANCED" and seen == logo == {0x0F, red, blue, white},
                  f"title{' with CONTINUE' * more}, colours {name}: {word or 'nothing'} can be read, in the colours of the logo " + " ".join("%02X" % v for v in sorted(seen)))
            # white above, red below, in every column of dots; the frame goes on up to the word; nothing below touches the menu
            order = all(max([y for y in range(Y, Y + H) if dot(x, y) == white], default=0) < min([y for y in range(Y + 2, Y + H) if dot(x, y) == red], default=999) for x in range(X + 6, X + W - 6))
            frame = all(dot(x, y) == red for y in (Y, Y + 1) for x in (*range(X - 8, X + 4), *range(X + W - 4, X + W + 8)))
            clear = all(dot(x, y) == 0x0F for y in range(Y + 14, Y + H + 8) for x in range(X + 16, X + W + 24))
            check(order and frame and clear, "  white above red, the frame goes on up to the word, the line above the menu is empty")


class Same:
    """the ROM without the ribbon and the ROM with it: like Pair in compare.py, but equal to the last dot"""
    look = None

    def __init__(s, a, b, real):
        s.g = Nes(a), Nes(b)
        for g in s.g:
            g.look = s.look
        s.t, s.titles, s.on, s.bad = 0, 0, 0, None

    def poke(s, a, v):
        for g in s.g:
            g.ram[a] = v

    def ribbon(s, g):
        return title(g) and bytes(g.nt[k] for k in CELLS) == ROWS

    def step(s, n=1, btn=""):
        a, b = s.g
        for _ in range(n):
            if s.bad:
                return
            s.t += 1
            before = s.ribbon(b)
            for g in s.g:
                g.hold(btn)
                g.step()
            x, y = bytes(a.ram[:0x720]), bytes(b.ram[:0x720])        # (behind it lies what waits for the picture memory)
            if x != y or bytes(a.wram) != bytes(b.wram) or a.pc != b.pc or bytes(a.oam) != bytes(b.oam):
                d = [k for k in range(0x720) if x[k] != y[k]]
                s.bad = f"frame {s.t}: not the same game: " + " ".join("%04X:%02X/%02X" % (k, x[k], y[k]) for k in d[:8])
                return
            p, q = bytes(a.fb), bytes(b.fb)
            if p == q:
                s.on = s.on + 1 if title(b) and b.ram[0x39] & 8 else 0
                if s.on > 3:
                    s.bad = f"frame {s.t}: the title without its ribbon"
                continue
            s.titles += 1
            s.on = 0
            if not before and not s.ribbon(b):                   # (the frame shows what lay in the picture memory before it)
                s.bad = f"frame {s.t}: the picture differs, but this is not the title"
            else:
                row = lambda f, v: f[256 * v:256 * v + 256]
                off = [v for v in range(240) if row(p, v) != row(q, v) and (not Y <= v < Y + H or row(p, v)[:X] != row(q, v)[:X] or row(p, v)[X + W:] != row(q, v)[X + W:])]
                if off:
                    s.bad = f"frame {s.t}: the title differs outside of the ribbon, in line {off[0]}"

    def report(s, name):
        ok = not s.bad and s.titles > 100
        check(ok, f"{name}, colours {'NES' if s.look else 'ARCADE'}: {s.t} frames, same game and same picture; the ribbon was there in {s.titles}, always on the title"
              + (f"\n      {s.bad or 'the title was hardly there: this proves nothing'}" if not ok else ""))
        return ok


def files():
    """title, file screen, options (the colours are changed there), back to the title, a new game, its first steps"""
    p = Same(without(), data, True)
    for g in p.g:
        g.files = False
    p.step(200)

    def tap(*keys):
        for k in keys:
            p.step(5, k)
            p.step(8)
    tap("start")
    p.step(60)
    assert p.g[1].ram[0xC8] == 11, "no file screen"
    tap("up", "a", "down", "down", "a", "a", "a", "b", "b")      # OPTIONS, some switches
    p.step(200)
    if not p.bad and not title(p.g[1]):
        p.bad = "B does not go back to the title"
    tap("start")
    p.step(60)
    tap("a")
    p.step(2500)
    for g in p.g:
        g.shot(os.path.join(ROOT, "build/shots/title_play.png"))
    p.report("title, file screen, options, title, new game")


if __name__ == "__main__":
    parts = sys.argv[1:] or ["picture", "files", "demo", "two", "cross", "lance"]
    os.makedirs(os.path.join(ROOT, "build/shots"), exist_ok=True)
    for part in parts:
        if part == "picture":
            picture()
        elif part == "files":
            files()
        else:
            name, _, look = part.partition(":")
            for Same.look in {"": (None, "nes"), "arcade": (None,), "nes": ("nes",)}[look]:
                story(without(), data, name, 2, True, Same)
    print("PASSED" if not fails else "FAILED")
    sys.exit(1 if fails else 0)
