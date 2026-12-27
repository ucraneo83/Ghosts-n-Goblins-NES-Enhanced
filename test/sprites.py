#!/usr/bin/env python3
"""The new sprite engine against the original one.

    python3 test/sprites.py [duel] [nmi] [N]
    python3 test/sprites.py play SECTIONS|demo|two|cross|lance|door [FRAMES]

duel  N random sets of objects: both engines must make the same two pages: the same visible
      sprites in the same order (a sprite with Y of $EF or more is not visible)
nmi   an NMI at random moments of the new engine: what it sends must be a finished page
play  the enhanced ROM alone, played through sections or a story: after every run of its
      engine the original engine draws the same objects, and both results are compared
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nes import ROM, ULT, L, Nes, labels

lab = labels()
FLAGS, Y, FRAME, ATTR, X = 0x4F0, 0x509, 0x522, 0x53B, 0x554
from compare import OUR, SCRATCH as WORK

SCRATCH = WORK | set(range(0x100, 0x400))


def visible(page):
    b = bytes(page)
    return [b[i:i + 4] for i in range(0, 256, 4) if b[i] < 0xEF]


def pages(g):
    return visible(g.ram[0x200:0x300]), visible(g.ram[0x300:0x400])


def cyc(g):
    return L.nes_get(g.h, 13) | L.nes_get(g.h, 22) << 32


def to_play(path):
    g = Nes(path)
    g.step(200), g.press("start", 6, 0)
    while not (g.ram[0xCD] == 3 and g.ram[0x4F0] & 0x80):
        g.step()
    g.step(60)
    while not 0xC39C <= g.pc < 0xC3A2:
        g.step()
    return g


def objects(r):
    """a set of objects; the kind decides what is unusual about it"""
    kind = r.choice(("play", "play", "edge", "many", "crowd", "any"))
    n = {"play": 10, "edge": 10, "many": 20, "crowd": 25, "any": r.randint(0, 25)}[kind]
    o = []
    for i in range(25):
        on = r.random() < n / 25
        if kind == "play":
            y, x = r.randint(40, 200), r.randint(40, 200)
        elif kind == "edge":
            y, x = r.choice((r.randint(0, 40), r.randint(200, 255))), r.choice((r.randint(0, 40), r.randint(200, 255)))
        else:
            y, x = r.randint(0, 255), r.randint(0, 255)
        fr = r.randint(180, 254) if kind == "crowd" else 255 if r.random() < 0.06 else r.randint(0, 254)
        at = 0xFF if r.random() < 0.004 else r.randint(0, 0x20)
        o.append((0x80 | r.randint(0, 127) if on else r.randint(0, 127), y, fr, at, x))
    if r.random() < 0.6:                         # the score where the game has it, mostly with the weapon after it
        o[22] = 0x80, 32, 255, 0x20, 48
        if r.random() < 0.7:
            o[23] = (0,) + o[23][1:]
            o[24] = 0x80, 212, 0x40, 0, 128
    return o


def text(r):
    """score and time ($06D6): 19 sprites of offset list 39, some of them empty"""
    e = r.choice((0, 0.3, 1))
    return bytes([19, 39] + [v for _ in range(19) for v in (0xFF if r.random() < e else r.randint(0, 254), r.choice((0, 0, 0x40, 0x80, 0xC0)))])


def put(g, o, hud):
    g.ram[OUR["phase"]] = 3                      # draw everything where it is, not part of a step behind
    g.ram[0x6D6:0x6FE] = hud
    for i, v in enumerate(o):
        for base, x in zip((FLAGS, Y, FRAME, ATTR, X), v):
            g.ram[base + i] = x


def duel(n):
    a, b, r = to_play(ROM), to_play(ULT), random.Random(5)
    L.nes_bankset(a.h, 4), L.nes_bankset(b.h, 8)
    bad, over, most, ca, cb, worst, one, single, odd = 0, 0, 0, 0, 0, (0, 0), 0, {}, 0
    for k in range(n):
        o = objects(r)
        h = text(r)
        put(a, o, h), put(b, o, h)
        before = bytes(b.ram)
        t = cyc(a), cyc(b)
        assert L.nes_call(a.h, 0x8000, 0, 0, 0, 4, 400000) == 1 and L.nes_call(b.h, lab["draw_sprites"], 0, 0, 0, 4, 400000) == 1
        t = cyc(a) - t[0], cyc(b) - t[1]
        many = a.ram[0x2C] > 2                   # 64 sprites or more
        ca, cb, worst = ca + t[0], cb + t[1], max(worst, (t[1], t[0]))
        p, q = pages(a), pages(b)
        # 60 ticks: each page alone, forwards and backwards. More than 64 sprites do not fit there: the page keeps
        # the first 64
        for name, bank, page, want in (("draw_forwards", 8, 0x200, p[0]), ("draw_backwards", 10, 0x300, p[1])):
            put(b, o, h)
            b.ram[OUR["phase"]] = 0
            for i in range(1, 22):               # nothing behind, the camera stands still
                b.ram[OUR["part_of"] + i] = 0
                b.ram[OUR["old_x"] + i], b.ram[OUR["old_y"] + i] = b.ram[X + i], b.ram[Y + i]
            b.ram[OUR["beat_t"]] = 2
            for k in range(3):
                b.ram[OUR["cam_px"] + k], b.ram[OUR["cam_py"] + k] = b.ram[0x3D], b.ram[0x3E]
                b.ram[OUR["step_px"] + k] = b.ram[OUR["step_py"] + k] = 15
            b.ram[OUR["oam_page"] if "oam_page" in OUR else 0xB1] = 5 - (page >> 8)
            L.nes_bankset(b.h, bank)
            t1 = cyc(b)
            assert L.nes_call(b.h, lab[name], 0, 0, 0, 4, 400000) == 1
            single[name] = single.get(name, 0) + cyc(b) - t1
            got = visible(b.ram[page:page + 0x100])
            if o[0][0] & 0x80 and not many:      # Arthur comes first in both (src/engine.s)
                p1, p2 = [(0,) + o[0][1:]] + o[1:], [o[0]] + [(0,) + x[1:] for x in o[1:]]
                want = []
                for part in (p2, p1):
                    put(a, part, h)
                    assert L.nes_call(a.h, 0x8000, 0, 0, 0, 4, 400000) == 1
                    want += pages(a)[(page >> 8) - 2]
                # his place is kept free for the whole frame; in the game he never has parts beyond the screen, and is never
                # the score (frame $FF)
                put(a, [(0x80, 100, o[0][2], o[0][3], 100)] + [(0,) + x[1:] for x in o[1:]], h)
                assert L.nes_call(a.h, 0x8000, 0, 0, 0, 4, 400000) == 1
                whole = len(pages(a)[0])
                if o[0][2] == 0xFF or whole + len(want) > 60 or o[0][3] == 0xFF or any(x[0] & 0x80 and x[3] == 0xFF for x in o) or sum(x[0] >> 7 for x in o) > 19 or len(want) > 60:
                    want = got                   # a list that ends early or is full: other rules, seen by the count below
                    odd += 1
            if not many and got != want or b.ram[0xB1] != page >> 8:
                one += 1
                if one < 4:
                    print(f"      case {k}, {name}: {len(want)} / {len(got)} sprites, first difference", next(((j, u.hex(), v.hex()) for j, (u, v) in enumerate(zip(want, got)) if u != v), "only the number"))
            L.nes_bankset(b.h, 8)
        put(b, o, h)
        most = max(most, len(p[0]))
        over += a.ram[0x2C] > 2 and a.ram[0x2B] != 0 or a.ram[0x2C] > 3
        after = bytes(b.ram)
        other = [i for i in range(0x800) if before[i] != after[i] and i not in SCRATCH]
        if p != q or other:
            bad += 1
            if bad < 4:
                i = 0 if p[0] != q[0] else 1
                print(f"      case {k}: page {2 + i}: {len(p[i])} / {len(q[i])} sprites, first difference",
                      next(((j, u.hex(), v.hex()) for j, (u, v) in enumerate(zip(p[i], q[i])) if u != v), "only the number"), "other RAM", other[:8])
    print(f"{'FAIL' if bad else 'ok  '}  {n} random sets of objects, {bad} drawn differently; {over} of them with more than 64 sprites")
    print(f"      cycles on average: original {ca // n}, new {cb // n}; slowest new {worst[0]} (original there {worst[1]})")
    print(f"{'FAIL' if one else 'ok  '}  one page alone, forwards and backwards: {one} different ({odd} of {2 * n} not compared: full or cut short); cycles on average "
          + ", ".join(f"{k} {v // n}" for k, v in single.items()))
    return bad == 0 and one == 0 and over > n // 50


def nmi(n):
    b, r = to_play(ULT), random.Random(6)
    L.nes_bankset(b.h, 8)
    b.ram[0xC7] = 8
    b.ram[0x4F] = 1                              # nothing for the PPU
    bad = torn = 0
    seen = [0, 0]
    for k in range(n):
        put(b, objects(r), text(r))
        old = pages(b)
        c = b.clone()
        t = cyc(c)
        L.nes_call(c.h, lab["draw_sprites"], 0, 0, 0, 4, 400000)
        t = cyc(c) - t
        new = pages(c)
        for _ in range(12):
            d = b.clone()
            at = r.randint(0, t)                 # let the NMI come after this many cycles
            ok = L.nes_call_nmi(d.h, lab["draw_sprites"], at, 400000)
            assert ok == 1
            shown = visible(d.oam)
            good = shown in (old[1], new[0], new[1]) or shown == old[0] and at < 30
            bad += not good
            seen[shown in (new[0], new[1])] += 1
            if not (pages(d) == new and d.ram[0x3A] == 1 and d.ram[0xB1] in (2, 3)):
                q = pages(d)
                raise RuntimeError(f"case {k}, NMI after {at} of {t}: pages {q[0] == new[0]} {q[1] == new[1]} flip {d.ram[0x3A]} page {d.ram[0xB1]} "
                                   f"shown {d.ram[0x3B]} bank {d.ram[0xC7]}/{d.bank} sprites {len(new[0])}/{len(q[0])}")
        L.nes_copy(b.h, c.h)
    print(f"{'FAIL' if bad else 'ok  '}  NMI inside the engine: {12 * n} cases, {bad} sent an unfinished page ({seen[0]} old, {seen[1]} new pages)")
    return bad == 0


class Referee:
    """steps the enhanced ROM like Nes.step, and checks every run of the sprite engine"""
    def __init__(s, path=ULT):
        s.g, s.o = Nes(path), Nes(ROM)
        s.o.step(30)
        L.nes_bankset(s.o.h, 4)
        s.end = lab["sprite_task"] + 8           # right after jsr draw_sprites
        L.nes_stop(s.g.h, s.end, -1)
        s.runs = s.bad = s.most = s.objects = 0
        s.cyc = [0, 0]
        s.frames, s.attrs = {}, set()

    def step(s, n=1, btn=""):
        g = s.g
        for _ in range(n):
            g.hold(btn)
            g.ram[OUR["classic"]] = 1                     # 20 pictures: everything is drawn where it is
            joy = g.buttons()
            while L.nes_frame(g.h, joy) == 1:    # 1 = stopped at the address
                s.check()
                L.nes_stop(g.h, -1, -1)
                L.nes_one(g.h)
                L.nes_stop(g.h, s.end, -1)

    def check(s):
        g, o = s.g, s.o
        o.ram[0x4F0:0x56D] = g.ram[0x4F0:0x56D]
        o.ram[0x6D6:0x6FE] = g.ram[0x6D6:0x6FE]          # score and time: a frame in RAM
        t = cyc(o)
        assert L.nes_call(o.h, 0x8000, 0, 0, 0, 4, 400000) == 1
        s.cyc[0] += cyc(o) - t
        p, q = pages(o), pages(g)
        on = [i for i in range(25) if g.ram[FLAGS + i] & 0x80]
        s.runs, s.most, s.objects = s.runs + 1, max(s.most, len(p[0])), max(s.objects, len(on))
        for i in on:
            f = g.ram[FRAME + i]
            s.frames[f] = s.frames.get(f, 0) + 1
        s.attrs |= {g.ram[ATTR + i] for i in on}
        if p != q:
            s.bad += 1
            if s.bad < 4:
                print(f"      frame {g.frame}: pages {p[0] == q[0]} {p[1] == q[1]}, {len(p[0])}/{len(q[0])} sprites")


def play(what, frames):
    """the same runs as test/compare.py"""
    import compare

    class One:                                   # stands in for compare.Pair
        def __init__(s):
            s.r, s.bad, s.t = Referee(), None, 0
            s.g = (s.r.g,)

        def step(s, n=1, btn=""):
            s.r.step(n, btn)
            s.t += n

        def poke(s, a, v):
            s.r.g.ram[a] = v

        def report(s, name):
            r = s.r
            print(f"{'FAIL' if r.bad else 'same'}  {name}: sprite engine ran {r.runs} times, {r.bad} different from the original engine; "
                  f"at most {r.objects} objects, {r.most} sprites; {len(r.frames)} different frames, highest attribute {max(r.attrs)}")
            return not r.bad

    compare.Pair = lambda *a: One()
    if what[0].isdigit():
        return all([compare.section(None, None, int(x), frames or 1500, 2, True) for x in what.split(",")])
    compare.STORY_ONLY_ONE = True
    return compare.story(None, None, what, 2, True)[0]


if __name__ == "__main__":
    if sys.argv[1:2] == ["play"]:
        ok = play(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 0)
        print("PASSED" if ok else "FAILED")
        sys.exit(0 if ok else 1)
    w = [x for x in sys.argv[1:] if not x.isdigit()] or ["duel", "nmi"]
    n = next((int(x) for x in sys.argv[1:] if x.isdigit()), 0)
    res = [duel(n or 3000) if x == "duel" else nmi(n or 150) for x in w]
    print("PASSED" if all(res) else "FAILED")
    sys.exit(0 if all(res) else 1)
