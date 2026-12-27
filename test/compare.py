#!/usr/bin/env python3
"""Does the enhanced ROM play exactly like the original?

    python3 test/compare.py [--real] [--sections 0,3] [--frames N] [--seed S] [--a ROM] [--b ROM]

Both ROMs run side by side with the same buttons.

Without --real, bank switches of the new ROM are charged what they cost in the
original, and it starts from the exact state of the original after the reset. Then
RAM (but not the stacks), video memory and picture must be equal in EVERY frame.

This works only as long as nothing but the board differs (build 1).

With --real, both run at their true speed from power-on. Work that ends close to an
NMI may then reach the screen a frame earlier or later. Whenever both have finished their tick
the game state must be equal; what is on its way to the screen (LATE) may differ, but
must be equal again within 20 frames (the attribute refresh needs 8 for one round).
Menus and loading count frames, so a faster engine gets through them a little earlier. Where
the ROMs come out of step there, each goes on alone until play starts. There state and video
memory are compared without what counts frames (FRAMES), and the new ROM goes on from the
exact state of the original. The sprites of those screens are checked by test/sprites.py play.
The two sprite pages must hold the same visible sprites in the same order in every tick
(SCRATCH, the work space of the sprite engines, is not compared), and every page the
NMI sends must be a finished one.
Exit code 1 if anything else differs.
"""
import argparse
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nes import ROM, ROOT, ULT, L, Nes, labels, ours, with_ribbon

LAB = labels()

# not game state: stack page; $46 = stack pointer kept by the NMI
SKIP = set(range(0x100, 0x200)) | {0x46}
KEEP = [a for a in range(0x800) if a not in SKIP]
# on the way to the screen: written by the game, sent and cleared by the NMI
# runs with the frames, not with the ticks: counters, sleeping tasks, sound
FRAMES = {0x4D, 0x4E} | set(range(0x12, 0x22)) | set(range(0xF0, 0x100)) | set(range(0x680, 0x6D0))
# which of the 8 attribute rows the NMI sends next: goes round for ever, one skipped frame moves it for good
REFRESH = {0x56, 0x57, 0x58, 0x59}
# memory that only the enhanced ROM uses: the original must never touch it
OUR, OURS = ours()
OURS -= {0x30} | set(range(0x480, 0x4D0))                           # (work space of the original sprite engine, too)
SCRATCH = set(range(0x22, 0x31)) | {0x9F, 0xB1} | OURS | set(range(0x480, 0x4D0)) | {0x4DC, 0x4DD, 0x0B, 0xD4, 0x4D9, 0x4DB,
           0x48, 0x52, 0x75, 0x76, 0x79, 0x7A, 0x9D, 0x9E, 0xA0}   # the last nine: work space of the multiplication and of the place on the screen (src/move.s).
# 4DC, 4DD: X and Y of the sprite task while it waits;
# 4D9, 4DB: Y of Arthur and of the objects while they wait; 0B, D4: his stack pointer, and the bank a sound or a tile lookup gives back: his code has a bank of its own
LATE = {0x31, 0x34, 0x50, 0x51, 0x5A} | set(range(0x200, 0x400)) | set(range(0x720, 0x800))
# A tick that is finished sooner can ask for a sound effect before an NMI instead of after it: it is heard one frame
# earlier. It may differ for as long as such a sound takes, but not for good (music out of step would).
SOUND = set(range(0x680, 0x6D0)) | set(range(0xF0, 0x100))


def waiting(g):
    return 0xC39C <= g.pc < 0xC3A2


def visible(page):
    b = bytes(page)
    return [b[i:i + 4] for i in range(0, 256, 4) if b[i] < 0xEF]


def dead(g):
    """bytes of the three PPU queues that will not be sent any more: behind the end mark, or the whole queue"""
    r, d = g.ram, set()
    i = 0x720
    while i < 0x7A6 and r[i] != 0xFF:
        i += 3 + r[i + 2]
    d |= set(range(i + 1, 0x7A6))
    if not r[0x51]:
        d |= set(range(0x7A6, 0x7D8))
    if not r[0x50]:
        d |= set(range(0x7D8, 0x800))
    return d


def settle(b, a):
    """b has just got the state of the original a: give it what is its own. 20 ticks a second, nothing held
    back, and Arthur's code in its own bank: the return addresses on his stack are different ones"""
    r = b.ram
    for k in OURS | set(range(0x480, 0x4D0)):
        r[k] = 0
    for k, v in dict(oam_flip=1, oam_shown=a.ram[0xB1], tick_len=3, phase=3, shown_x=a.ram[0x3D], shown_y=a.ram[0x3E], shown_ctrl=a.ram[0x38] | 0x80,
                     classic=1, cam_max=7, cam_min=0xF8, thirds=3, a_wrap=1, a_tab=64, a_set=12, ride_part=0xFF).items():
        r[OUR[k]] = v
    if "a_yield_back" not in LAB or not r[0x0A] & 0x80:
        return
    s = 0x100 + r[0x0B]                     # task 8; its stack ends at $017F
    frame = bytes(r[s + 1:0x180])
    calls = [frame[i] | frame[i + 1] << 8 for i in range(2, len(frame) - 1, 2)]
    if calls[0] == 0xDA70:                  # not started yet
        return
    back = LAB["a_sleep_back" if r[0x0A] & 0x40 else "a_yield_back"] - 1
    moved = lambda c: c - 0x4000 if any(x <= c < y for x, y in ((0xDA71, 0xE079), (0xE0BE, 0xE166), (0xE171, 0xE317))) else c
    out = list(frame[:2]) + [back & 255, back >> 8] + [v for c in calls for v in (moved(c) & 255, moved(c) >> 8)]
    r[0x180 - len(out):0x180] = bytes(out)
    r[0x0B] = 0x7F - len(out)


class Pair:
    def __init__(s, a, b, real):
        s.g = Nes(with_ribbon() if (a, b) == (ROM, ULT) else a), Nes(b)      # (the title has a ribbon: test/title.py)
        s.real, s.late, s.lates, s.sounds, s.noisy = real, 0, 0, 0, False
        s.open, s.done, s.unfinished, s.most, s.syncs, s.loose, s.alone = [[], []], [[], []], [0, 0], 0, 0, None, 0
        for g in s.g:                       # the first NMI
            for _ in range(60):
                g.step()
                if g.ram[0x4D] == 1 and g.ram[0x38] & 0x80:
                    break
            else:
                raise RuntimeError("the NMI never started")
        s.offset = s.g[1].frame - s.g[0].frame
        L.nes_watch(s.g[0].h, 1)            # who writes where
        s.g[1].ram[OUR["classic"]] = 1               # classic (SELECT in play): 20 pictures a second as the original
        s.t = s.ticks = s.frames = s.unsure = s.pics = 0
        s.bad, s.firstpic = None, None
        if not real:
            x, y = s.g
            d = [k for k in KEEP if x.ram[k] != y.ram[k]]          # (both have the same number of NMIs behind them)
            assert not d, "RAM differs after the reset: " + " ".join("%04X" % k for k in d)
            lab, rom = labels(), open(a, "rb").read()[16:]
            L.nes_neutral(y.h, lab["set_bank"], lab["boot_tail"])
            for l in open(os.path.join(ROOT, "src/patches.txt")):
                f = l.split()
                if f and f[0] == "call" and f[2] in ("set_bank", "map_bank"):
                    k = int(f[1][2:], 16)
                    L.nes_jcost(y.h, k, 5 if rom[0x1C000 + (k & 0x3FFF)] == 0x99 else 4)
            L.nes_transplant(y.h, x.h)

    def poke(s, a, v):
        for g in s.g:
            g.ram[a] = v

    def step(s, n=1, btn=""):
        a, b = s.g
        for _ in range(n):
            if s.bad:
                return
            s.t += 1
            s.frames += 1
            if s.loose is not None:
                s.apart(btn)
                continue
            for g in s.g:
                g.hold(btn)
                g.step()
            s.diff = L.nes_diff(a.h, b.h)
            if s.diff & 2:
                s.pics += 1
                s.firstpic = s.firstpic or s.t
            if s.real:
                s.sent()
            s.compare(a, b)
            if s.bad and s.real and 2 in (a.ram[0xCD], b.ram[0xCD]):
                s.bad, s.loose, s.late, s.open = None, [False, False], 0, [[], []]

    def apart(s, btn):
        """each on its own until play starts; the first one there waits for the other"""
        s.alone += 1
        # the enhanced ROM shows the file screen and comes later: it gets the buttons with which the other one began
        btn = s.held if any(s.loose) else btn
        s.held = btn
        for i, g in enumerate(s.g):
            if not s.loose[i]:
                g.hold(btn)
                g.step()
                s.loose[i] = g.ram[0xCD] == 3 and waiting(g)
        if all(s.loose):
            s.loose = None
            s.sync(*s.g)
        elif s.alone > 1 and any(s.loose):
            s.wait = getattr(s, "wait", 0) + 1
            if s.wait > 900:
                s.bad = f"frame {s.t}: only {'the original' if s.loose[0] else 'the new ROM'} reached play"
        else:
            s.wait = 0

    def sent(s):
        """is what each NMI sent one of the pages finished in the last ticks, this one included?"""
        for i, g in enumerate(s.g):
            s.open[i].append(visible(g.oam))
            if waiting(g):                  # the engine is through: now its pages are known
                t = [visible(g.ram[0x200:0x300]), visible(g.ram[0x300:0x400])]
                if not s.done[i] or s.done[i][-1] != t:
                    s.done[i] = (s.done[i] + [t])[-3:]
                known = [x for t in s.done[i] for x in t]
                s.unfinished[i] += sum(o not in known for o in s.open[i]) if s.t > 30 else 0
                s.open[i] = []

    def compare(s, a, b):
        both = waiting(a) and waiting(b)
        if waiting(a) != waiting(b):
            s.unsure += 1                   # one of them is still working
            if not s.real:
                s.bad = f"frame {s.t}: one is busy, the other is not: pc {a.pc:04X}/{b.pc:04X}"
                return
        if s.real and not both:
            return
        if s.real and a.ram[0x4E] != b.ram[0x4E]:
            s.bad = f"frame {s.t}: out of step in play"
            return
        s.ticks += 1
        if not s.diff & ~2:
            s.late = 0
            return
        x, y = bytes(a.ram), bytes(b.ram)
        d = [k for k in KEEP if x[k] != y[k]] if s.diff & 1 else []
        if s.real:
            gone = dead(a) & dead(b) if d and d[-1] >= 0x720 else ()
            d = [k for k in d if k not in gone and k not in REFRESH and k not in SCRATCH and not 0x200 <= k < 0x400]
        hard = [k for k in d if not s.real or k not in LATE and k not in SOUND]
        s.sounds += s.real and any(k in SOUND for k in d) and not s.noisy
        s.noisy = s.real and any(k in SOUND for k in d)
        vid = [n for n, k in (("palette", 4), ("nametables", 8), ("patterns", 16), ("sprites", 0 if s.real else 32)) if s.diff & k]
        if s.real:
            p, q = ([visible(g.ram[0x200:0x300]), visible(g.ram[0x300:0x400])] for g in (a, b))
            s.most = max(s.most, len(p[0]))
            if p != q:
                i = 0 if p[0] != q[0] else 1
                s.bad = f"frame {s.t}: sprite page {2 + i}: {len(p[i])}/{len(q[i])} sprites"
                return
        soft = bool(vid or len(d) > len(hard))
        s.late = s.late + 1 if soft else 0
        s.lates += s.late == 1
        if hard or (vid and not s.real) or s.late > 20:
            d = hard or d
            s.bad = f"frame {s.t}: " + " ".join("%04X:%02X/%02X" % (k, x[k], y[k]) for k in d[:12]) + (f" .. {len(d)} bytes" if len(d) > 12 else "") + " ".join([""] + vid)

    def sync(s, a, b):
        """both have finished the first tick of play: compare, let the new ROM go on from the original's state"""
        for g in (a, b):                    # let the NMI send what is waiting
            while (g.ram[0x720] != 0xFF or g.ram[0x50] or g.ram[0x51]) and waiting(g) and g.ram[0x4E] < g.ram[0xCD] - 1:
                g.step()
        s.syncs += 1
        b.ram[0x4F0] |= a.ram[0x4F0] & 0x40      # the test has already made the waiting one invincible
        no = FRAMES | LATE | REFRESH | SCRATCH | {0x05, 0x4D2, 0x4D3}      # (the last three: where the title's task has ended)
        d = [k for k in KEEP if a.ram[k] != b.ram[k] and k not in no]
        sent = all(g.ram[0x720] == 0xFF and not g.ram[0x50] and not g.ram[0x51] for g in (a, b))
        nt = [k for k in range(0x800) if k & 0x3FF < 0x3C0 and a.nt[k] != b.nt[k]] if sent else []
        spr = [visible(g.ram[0x200:0x300]) + visible(g.ram[0x300:0x400]) for g in (a, b)]
        if d or nt or bytes(a.chr) != bytes(b.chr) or spr[0] != spr[1]:
            s.bad = (f"frame {s.t}, start of play: " + " ".join("%04X:%02X/%02X" % (k, a.ram[k], b.ram[k]) for k in d[:12])
                     + f" .. {len(d)} bytes, {len(nt)} of the nametables, patterns {'same' if bytes(a.chr) == bytes(b.chr) else 'differ'}, "
                     + f"sprites {'same' if spr[0] == spr[1] else 'differ'}")
            return
        L.nes_transplant(b.h, a.h)
        settle(b, a)
        s.done[1], s.open = [list(x) for x in s.done[0]], [[], []]
        s.late = 0

    def report(s, name):
        used = [k for k in OURS if s.g[0].wr[k] or s.g[0].rd[k]]
        if used and not s.bad:
            s.bad = "the original reads or writes " + " ".join("%02X" % k for k in used)
        print(f"{'FAIL' if s.bad or (s.unfinished[1] if s.real else s.pics) else 'same'}  {name}: {s.frames} frames, compared at {s.ticks}; one busy, one not {s.unsure}; "
              f"screen early or late {s.lates} times, a sound {s.sounds} times; "
              + (f"unfinished sprite pages shown {s.unfinished[0]} -> {s.unfinished[1]}; at most {s.most} sprites; {s.alone} frames apart, met again {s.syncs} times; " if s.real else "")
              + f"pictures that differ {s.pics}" + (f" (first {s.firstpic})" if s.pics else "") + (f"\n      {s.bad}" if s.bad else ""), flush=True)
        return s.bad is None and (not s.unfinished[1] if s.real else not s.pics)


def play(p, frames, seed, alive):
    r, left, d = random.Random(seed), 0, "right"
    for i in range(frames):
        if left == 0:
            left = r.randint(8, 40)
            d = r.choice(("right", "right", "right", "left", "right+a", "right+b", "b", "down+b", "up", "a+b", "down", "up+right"))
        left -= 1
        if alive and all(waiting(g) for g in p.g):
            for g in p.g:
                g.ram[0x4F0] |= 0x40
                g.ram[0x647] = 0
        p.step(1, "+".join(x for x in d.split("+") if x != "b" or i % 6 < 4))
        if p.bad:
            break


def section(a, b, sec, frames, seed, real):
    p = Pair(a, b, real)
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
    for _ in range(1500):
        p.step()
        if p.bad or (p.g[0].ram[0xCD] == 3 and p.g[0].ram[0x4F0] & 0x80):
            break
    if not p.bad:
        assert p.g[0].ram[0xC2] == sec, f"in section {p.g[0].ram[0xC2]}, not {sec}"
    alive = seed % 2 == 0                   # odd seeds: Arthur can be hit and die: map, game over, title
    play(p, frames, seed * 100 + sec, alive)
    return p.report(f"section {sec}, seed {seed}{'' if alive else ', can die'}")


def story(a, b, name, seed, real, make=None):
    """long runs through the parts outside of normal play"""
    p = (make or Pair)(a, b, real)      # (looked up now: smooth.py and sprites.py put another class in the place of Pair)
    ram = p.g[0].ram
    for g in p.g:
        g.prof(True, True)

    def until(cond, n, btn=""):
        for i in range(n):
            if p.bad or cond():
                return True
            p.step(1, btn if i % 40 < 6 else "")
        p.bad = p.bad or f"frame {p.t}: story stuck"
    p.step(200)
    if name == "demo":                      # nothing is pressed: title, demo, title, ..
        p.step(9000)
    elif name == "two":                     # two players play until both are out, then the title again
        p.step(6, "select")
        p.step(20)
        p.step(6, "start")
        for i in range(60):
            until(lambda: ram[0xCD] == 3 and ram[0x4F0] & 0x80, 2500)
            play(p, 250, seed + i, False)
            if p.bad or (i > 5 and ram[0xCD] == 2 and ram[0x4F0] & 0x80 and ram[0x509] in (0x92, 0xA2, 0xB2)):
                break
    elif name == "door":                    # the key is taken: the door at the end of the stage opens
        p.step(6, "start")
        for i in range(4):
            until(lambda: ram[0xCD] == 3 and ram[0x4F0] & 0x80, 4000)
            play(p, 90, seed + i, True)
            p.step(30)
            p.poke(0xC9, 1)
            p.step(900)
    else:                                   # every section is won at once; "cross" holds the cross, "lance" does not
        p.step(6, "start")
        seen = []
        for i in range(34):
            until(lambda: ram[0xCD] == 3 and ram[0x4F0] & 0x80, 4000, "start")
            seen.append((ram[0xAA], ram[0xC2]))
            play(p, 60, seed + i, True)
            p.poke(0xC5, 0x4F if name == "cross" else 0x40)
            p.poke(0x53A, 0x4F if name == "cross" else 0x40)
            s0 = ram[0xC2], ram[0xAA]
            if name == "lance" and i == 0:
                p.poke(0xC2, 12)            # straight to stage 6
                p.poke(0xCF, 5)
            p.poke(0xBF, 0xFF)              # what a dead boss sets
            for k in range(6000):
                p.step(1, "start" if k % 90 < 4 and k > 3000 else "")
                if p.bad or ram[0xC2] != s0[0] or ram[0xAA] != s0[1] or ram[0xCD] == 2:
                    break
            if p.bad or (name == "lance" and i == 3):
                break
        print("      round, section:", " ".join("%d:%d" % x for x in seen))
    r = p.report(f"story {name}")
    return r, p.g[-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default=ROM)
    ap.add_argument("--b", default=ULT)
    ap.add_argument("--sections", default=",".join(map(str, range(14))))
    ap.add_argument("--frames", type=int, default=2000)
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--seed", type=int, default=2)
    ap.add_argument("--story", help="demo, two, cross, lance, door")
    a = ap.parse_args()
    if a.story:
        ok, g = story(a.a, a.b, a.story, a.seed, a.real)
        lab, used = labels(), []
        for l in open(os.path.join(ROOT, "src/patches.txt")):
            f = l.split()
            if f and f[0] == "call" and f[1].startswith("7:"):
                k = int(f[1][2:], 16)
                used += [f[1][2:]] if g.cdl[0x3C000 + (k & 0x3FFF)] & 1 else []
        if g.wreads[0]:
            print("      reads of $6000-$7FFF: %d, first by %04X in bank %d at $%04X" % g.wreads)
        print("      switches used:", " ".join(used))
        sys.exit(0 if ok else 1)
    ok = [section(a.a, a.b, int(x), a.frames, a.seed, a.real) for x in a.sections.split(",")]
    sys.exit(0 if all(ok) else 1)


if __name__ == "__main__":
    main()
