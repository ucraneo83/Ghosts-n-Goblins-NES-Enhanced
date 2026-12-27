#!/usr/bin/env python3
"""Where the CPU time goes, measured tick by tick on the original engine.

    python3 test/profile.py [--rom ROM] [--frames N] [--sections 0,1,..] [--shots DIR]

Every section of the game is entered with the game's own stage select and played
with random input for N frames. When a run leaves play (death, end of the section)
it starts again from the beginning of the section, so that maps, loading and menus
are not counted. One tick = from the end of the scheduler's wait
($C3A2) to the moment all tasks are done ($C395). Writes build/profile.json and
adds what ran to build/gng.cdl, which tools/disasm.py uses to find code.
"""
import argparse
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nes import ROM, ROOT, ULT, Nes

FRAME = 29780.5
SIZE = 0x20000                       # PRG size of the ROM measured; the last 16 KB are always at $C000


def where(i):
    """bank (7 = the fixed one, as in the original) and address of an offset in PRG"""
    return (7, 0xC000 + (i & 0x3FFF)) if i >= SIZE - 0x4000 else (i >> 14 if i < 0x1C000 else f"n{i >> 14}", 0x8000 + (i & 0x3FFF))


def idle(i):
    return SIZE - 0x4000 + 0x39C <= i < SIZE - 0x4000 + 0x3A2


def enter(sec, rom):
    """power on, open the stage select, start in the given section"""
    g = Nes(rom)
    g.step(200)
    for _ in range(40):              # wait for the title (its cursor is drawn)
        if g.ram[0x4F0] & 0x80 and g.ram[0x509] in (0x92, 0xA2, 0xB2):
            break
        g.step(10)
    else:
        raise RuntimeError("no title screen")
    if sec == 0:
        g.press("start", 6, 6)       # the normal beginning
    else:
        g.ram[0xA7] = 0x0F           # the button sequence of the stage select counts as entered
        g.press("start", 6, 240)
        for _ in range(40):
            if g.ram[0xAC] == sec:
                break
            g.press("a", 6, 12)
        else:
            raise RuntimeError(f"stage select did not reach {sec}: {g.ram[0xAC]}")
        g.press("start", 6, 6)
    for i in range(3000):
        g.step()
        if g.ram[0xCD] == 3 and g.ram[0x4F0] & 0x80:
            break
    else:
        raise RuntimeError(f"section {sec}: play did not start")
    g.step(30)
    return g


same = [0, 0]                        # frames that sent the same sprite page as the one before
half = [0]                           # frames whose sprites were sent while the engine was building them


def play(start, frames, seed, alive=True):
    """random but lively input in runs from the same start; yields (core, trap hits) of each run"""
    r = random.Random(seed)
    done = 0
    while done < frames:
        g = start.clone()
        lives, sec, left, d, out, n = g.ram[0x715], g.ram[0xC2], 0, "right", [], 0
        while done < frames:
            if left == 0:
                left = r.randint(8, 40)
                d = r.choice(("right", "right", "right", "left", "right+a", "right+b", "b", "down+b", "up", "a+b"))
            fire = "b" in d.split("+") and done % 6 >= 4      # let go of B now and then: one throw per press
            g.hold("+".join(x for x in d.split("+") if x != "b" or not fire))
            left -= 1
            # a hit is ignored while Arthur flashes. Only while the game waits: the sprite
            # engine swaps objects 0 and 3 while it draws, and would hand the flag to another one
            if alive and 0xC39C <= g.pc < 0xC3A2:
                g.ram[0x4F0] |= 0x40
                g.ram[0x647] = 0
            g.step()
            page = g.ram[0x3B] if SIZE > 0x20000 else g.ram[0xB1]
            same[0] += page == same[1]
            same[1] = page
            if g.bank == 4 and 0x8000 <= g.pc < 0x8069 or 0x8089 <= g.pc < 0x81EB and g.bank == 4:
                half[0] += (g.ram[0xB1] + 1 & 1) == 0
            done, n = done + 1, n + 1
            if n % 200 == 0:
                out += g.hits()
            if g.ram[0xCD] != 3 or g.ram[0x715] != lives or g.ram[0xC2] != sec:
                break
        yield g, out + g.hits(), n


def ticks(hits, t_start, t_done, t_nmi, t_rti):
    """per tick: cycles of the tasks without NMI, cycles of its NMIs, frames from this start to the next"""
    rows, start, nmi_in, n0, nmis = [], None, 0, None, []
    done = None
    for k, _, c in hits:
        if k == t_nmi:
            n0 = c
        elif k == t_rti and n0 is not None:
            nmis.append(c - n0)
            if start is not None and done is None:
                nmi_in += c - n0
            n0 = None
        elif k == t_start:
            if start is not None and done is not None:
                rows.append((done - start - nmi_in, nmi_in, (c - start) / FRAME))
            start, done, nmi_in = c, None, 0
        elif k == t_done and start is not None and done is None:
            done = c
    return rows, nmis


def pct(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(len(v) * q))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default=ROM)
    ap.add_argument("--frames", type=int, default=3000)
    ap.add_argument("--sections", default=",".join(map(str, range(14))))
    ap.add_argument("--shots")
    ap.add_argument("--out", default="build/profile.json")
    ap.add_argument("--ult", action="store_true", help="the enhanced ROM")
    a = ap.parse_args()
    if a.ult:
        a.rom = ULT
    global SIZE
    SIZE = os.path.getsize(a.rom) - 16
    cdl, total, res = bytearray(SIZE), [0] * SIZE, []
    path = os.path.join(ROOT, "build/gng.cdl") if SIZE == 0x20000 else os.path.join(ROOT, "build/gng-ult.cdl")
    if os.path.exists(path):
        cdl = bytearray(open(path, "rb").read())
    print("sec stage ticks   work/tick: mean   p95    max  | NMI mean  max | frames/tick mean  late | over 1 frame | >8 spr lines/frame")
    for sec in map(int, a.sections.split(",")):
        try:
            g = enter(sec, a.rom)
        except RuntimeError as e:
            print(f"{sec:3d} {e}")
            continue
        t = [g.trap(x) for x in (0xC3A2, 0xC395, 0xC0F0, 0xC277)]
        g.hits()
        g.sprdrop = g.sprmax = 0
        g.prof(True, True)
        half[0] = same[0] = 0
        stage, rows, nmis, runs, drop, most, bad, conf = g.ram[0xCF], [], [], 0, 0, 0, 0, 0
        for e, hits, n in play(g, a.frames, 100 + sec):
            r, m = ticks(hits, *t)
            if e.ram[0xCD] != 3:
                r = r[:-3]               # the tick that left play
            rows += r
            nmis += m
            runs += 1
            drop, most, bad, conf = drop + e.sprdrop, max(most, e.sprmax), bad + e.badvram[0], conf + e.conflicts
            log, cyc = bytes(e.cdl[:SIZE]), e.pcyc[:SIZE]
            for i in range(SIZE):
                if log[i]:
                    cdl[i] |= log[i]
                    total[i] += cyc[i]
            g_last = e
            if a.shots and runs == 1:
                os.makedirs(a.shots, exist_ok=True)
        if a.shots:
            g_last.shot(os.path.join(a.shots, f"sec{sec:02d}.png"))
        w = [r[0] for r in rows]
        fr = [r[2] for r in rows]
        d = dict(section=sec, stage=stage, ticks=len(rows), mean=sum(w) / len(w), p95=pct(w, .95), max=max(w),
                 nmi_mean=sum(nmis) / len(nmis), nmi_max=max(nmis), frames=sum(fr) / len(fr),
                 late=sum(f > 3.5 for f in fr), sprdrop=drop / a.frames, sprmax=most, full=max((x + y) / (max(1, round(f)) * FRAME) for x, y, f in rows),
                 over1=sum(x + y > FRAME for x, y, _ in rows) / len(rows), half=half[0] / a.frames, runs=runs, badvram=bad, conflicts=conf)
        res.append(d)
        print(f"{sec:3d} {stage:5d} {len(rows):5d} {d['mean']:17.0f} {d['p95']:6d} {d['max']:6d}  | {d['nmi_mean']:7.0f} {d['nmi_max']:5d} |"
              f" {d['frames']:15.2f} {d['late']:5d} | {100 * d['over1']:10.1f} % | {d['sprdrop']:.1f} (most on a line {d['sprmax']}), unfinished sprites {100 * half[0] / a.frames:.1f} %, page repeated {100 * same[0] / a.frames:.1f} %, fullest tick {100 * d['full']:.0f} % of its frames, runs {runs}, bad PPU use {bad}, bus conflicts {conf}", flush=True)
    open(path, "wb").write(cdl)
    json.dump(dict(rom=a.rom, frames=a.frames, sections=res, cycles={str(i): c for i, c in enumerate(total) if c}),
              open(os.path.join(ROOT, a.out), "w"))
    allc = sum(total)
    wait = sum(c for i, c in enumerate(total) if idle(i))
    print(f"cycles counted {allc}, waiting {wait} ({100 * wait / allc:.1f} %)")
    groups(total)
    routines(total, cdl)


def group(i):
    b, a = where(i)
    if b == 7 and a < 0xC0C9 and SIZE > 0x20000:
        return "bank switching"
    if b == 3:
        return "sound driver"
    if b == 4 and a < 0x81EB or b == "n8":
        return "sprite engine"
    if b == 7 and 0xC0F0 <= a < 0xC278:
        return "NMI: OAM DMA, PPU writes, timers"
    if b == 7 and 0xC278 <= a < 0xC2BC:
        return "pads"
    if b == 7 and 0xC2BC <= a < 0xC3BC:
        return "scheduler"
    if b == 2:
        return "enemy generators"
    return "objects, player, scrolling, collisions"


def groups(total):
    out = {}
    for i, c in enumerate(total):
        if c and not idle(i):
            out[group(i)] = out.get(group(i), 0) + c
    busy = sum(out.values())
    print("time that is not waiting, by part:")
    for n, c in sorted(out.items(), key=lambda x: -x[1]):
        print(f"  {100 * c / busy:5.1f} %  {n}")


def routines(total, cdl):
    """cycles inside each routine (not its callees); a routine starts at an address reached by JSR or a pointer"""
    out, cur = {}, None
    for i in range(SIZE):
        if i % 0x4000 == 0 or cdl[i] & 24:
            cur = i
        if total[i] and not idle(i):
            out[cur] = out.get(cur, 0) + total[i]
    busy = sum(out.values())
    print("busiest routines, % of the time that is not waiting:")
    for o, c in sorted(out.items(), key=lambda x: -x[1])[:25]:
        print("  %s:%04X" % where(o), f" {100 * c / busy:5.1f} %")


if __name__ == "__main__":
    main()
