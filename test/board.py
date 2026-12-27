#!/usr/bin/env python3
"""The board side of the enhanced ROM: bank switches hit by an NMI, cold starts, stacks.

    python3 test/board.py [nmi] [cold] [rubbish] [stacks] [reset]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nes import ROM, ULT, L, Nes, labels, with_ribbon

lab = labels()
fails = 0


def check(ok, text):
    global fails
    fails += not ok
    print(("ok    " if ok else "FAIL  ") + text, flush=True)


def to_play(g, wait=True):
    if wait:
        g.step(200)
    g.press("start", 6, 0)
    for _ in range(3000):
        g.step()
        if g.ram[0xCD] == 3 and g.ram[0x4F0] & 0x80:
            return g
    raise RuntimeError("play did not start")


def nmi_everywhere(rom):
    """force an NMI before every instruction of set_bank, for many calls; what is mapped at the end must be right"""
    g = to_play(Nes(rom))
    g.step(100)
    bad, tried, calls = 0, 0, 0
    lo, hi = lab["set_bank"], lab["set_bank_end"]
    while calls < 40:
        for _ in range(200000):
            if g.pc == lo:
                break
            L.nes_one(g.h)
        else:
            raise RuntimeError("no more bank switches")
        calls += 1
        g.ram[0xC7] = (L.nes_get(g.h, 0) + 3) % 7   # the caller has not told the NMI yet: the worst case
        want, at, back = L.nes_get(g.h, 0), 0, (L.nes_get(g.h, 3) + 2) & 255
        while True:                              # at = how many instructions of set_bank come before the NMI
            c = g.clone()
            for _ in range(at):
                L.nes_one(c.h)
            if not lo <= c.pc < hi:
                break
            L.nes_nmi(c.h)
            for _ in range(20000):               # until set_bank has returned
                L.nes_one(c.h)
                if L.nes_get(c.h, 3) == back and not lo <= c.pc < hi:
                    break
            tried += 1
            regs = [L.nes_get(c.h, k) for k in range(3)]
            bad += L.nes_mm3(c.h, 6) != want * 2 or L.nes_mm3(c.h, 7) != want * 2 + 1 or c.ram[0xC7] != want or regs[0] != want
            at += 1
        for _ in range(at + 1):                  # go on as if nothing had been tried
            L.nes_one(g.h)
        g.ram[0xC7] = want
    return bad, tried


def part_nmi():
    rom = open(ULT, "rb").read()
    bad, n = nmi_everywhere(rom)
    check(bad == 0 and n > 400, f"NMI inside a bank switch: {n} cases, {bad} wrong")
    # the test must notice a kernel that tells the NMI too late, as some switches of the original did
    k = 16 + 0x3C000 + lab["set_bank"] - 0xC000
    assert rom[k:k + 2] == b"\x85\xC7"
    try:
        bad, n = nmi_everywhere(rom[:k] + b"\xEA\xEA" + rom[k + 2:])
        check(bad > 0, f"  the same without setting `bank` first is noticed: {bad} of {n} wrong")
    except RuntimeError as e:                    # Arthur's code relies on it: the game does not even start
        check(True, "  the same without setting `bank` first is noticed: the game crashes, " + str(e)[:40])


def part_cold():
    for name, path in (("original", ROM), ("enhanced", ULT)):
        ok, flag = 0, [0, 0]
        for seed in range(1, 41):
            g = Nes(path, power=seed)
            g.step(240)
            up = bool(g.ram[0x4F0] & 0x80 and g.ram[0x509] == 0x92 and g.ram[0xA3] == 0)
            ok += up
            flag[seed & 1] += up
        if name == "original":
            print(f"      original: {ok} of 40 cold starts reach the title: {flag[0]} of 20 when the vblank flag starts clear, {flag[1]} of 20 when it starts set")
        else:
            check(ok == 40, f"cold starts with rubbish in all memory and a PPU that is not ready: {ok} of 40 reach the title")


def part_rubbish():
    """the same game after a clean and after a rubbish start, scrolling to the right"""
    for seed in (7, 8):
        g, h = Nes(ULT, power=seed), Nes(ULT)
        for x in (g, h):
            while not (x.ram[0x4D] == 200 and x.ram[0x38] & 0x80 and x.frame > 200):
                x.step()
        to_play(g, False), to_play(h, False)
        pics = state = 0
        off = [k for k in range(0x800) if g.nt[k] != h.nt[k]]
        print(f"      {len(off)} bytes of the nametables still hold rubbish when play starts, columns", sorted({k & 31 for k in off if k & 0x3FF < 0x3C0}), "of screen", sorted({k >> 10 for k in off}))
        for i in range(900):
            for q in (g, h):
                q.ram[0x647] = 0
                q.hold("right+a" if i % 90 < 30 else "right")
                q.step()
            # the two starts are some cycles apart: a half built sprite page can differ by a sprite
            pics += bytes(g.fb) != bytes(h.fb) and bytes(g.oam) == bytes(h.oam)
            state += bytes(g.ram[0x400:0x480]) != bytes(h.ram[0x400:0x480])
            off = off and [k for k in off if g.nt[k] != h.nt[k]]
        check(pics == 0 and state == 0 and L.nes_mm3(g.h, 9) == 0,
              f"start with rubbish ({seed}): of 900 frames of play {pics} pictures and {state} attribute copies differ from a clean start; rubbish left at the end: {len(off)}")
    check(g.irqwr == 0 and h.irqwr == 0, "no write reaches the IRQ registers of the MMC3 (a bank switch left over would)")



def part_stacks():
    """7 tasks of 32 bytes, then the NMI's 16"""
    for name, path in (("original", ROM), ("enhanced", ULT)):
        low, idle = [32] * 7, 16
        for sec in (0, 3, 9, 12):
            g = Nes(path)
            for i in range(0x100, 0x200):
                g.ram[i] = 0xA5
            g.step(200)
            if sec:
                g.ram[0xA7] = 0x0F
            g.press("start", 6, 240 if sec else 0)
            for _ in range(sec):
                g.press("a", 6, 12)
            if sec:
                g.press("start", 6, 0)
            g.step(1200)
            for i in range(900):
                g.hold("right+a" if i % 90 < 30 else "right+b" if i % 9 < 5 else "right")
                g.step()
            for t in range(7):
                b = bytes(g.ram[0x100 + 32 * t:0x120 + 32 * t])
                low[t] = min(low[t], len(b) - len(b.lstrip(b"\xA5")))
            b = bytes(g.ram[0x1F0:0x200])        # waiting, and drawing without a beat
            idle = min(idle, len(b) - len(b.lstrip(b"\xA5")))
        if name == "original":
            print("      original: free bytes in the task stacks", low)
        else:
            check(min(low) >= 6 and idle >= 2, f"free bytes left in the task stacks: {low}, in the stack between the ticks: {idle}")


def part_reset():
    """the reset button in the middle of play: both ROMs come back to the same title, with the high score kept"""
    a, b = to_play(Nes(with_ribbon())), to_play(Nes(ULT))          # (the ribbon on the title: test/title.py)
    for i in range(400):
        a.hold("right+b" if i % 9 < 5 else "right")
        a.step()
    for k in range(0x700, 0x716):                # marks where the RAM must survive
        a.ram[k] = k * 7 & 15
    kept = bytes(a.ram[0x700:0x716])
    L.nes_transplant(b.h, a.h)                   # both are reset in the same moment of the same game
    end = []
    for g in (a, b):
        g.hold("")
        L.nes_reset(g.h)
        g.step(5)                                # until the frame counter has been cleared
        for _ in range(400):
            g.step()
            if g.ram[0x4D] == 120 and g.ram[0x38] & 0x80:
                break
        end.append((bytes(g.ram), bytes(g.fb), kept))
    a, b = end
    from compare import SCRATCH, visible         # the work space of the sprite engines is their own
    d = [k for k in range(0x800) if not 0x100 <= k < 0x400 and k != 0x46 and k not in SCRATCH and a[0][k] != b[0][k]]
    check(all(visible(a[0][p:p + 256]) == visible(b[0][p:p + 256]) for p in (0x200, 0x300)), "  and have drawn the same sprites")
    check(a[0][0x4D] == b[0][0x4D] == 120 and a[1] == b[1], "reset button in play: both ROMs show the same title")
    check(not d, "  and hold the same RAM" + (": " + " ".join("%04X:%02X/%02X" % (k, a[0][k], b[0][k]) for k in d[:16]) if d else ""))
    same = sum(x == y for x, y in zip(b[2], b[0][0x700:0x716]))
    check(same >= 12, f"  {same} of 22 marked bytes outside of the cleared area are still there (the title writes the others)")


if __name__ == "__main__":
    for n in sys.argv[1:] or ("nmi", "cold", "rubbish", "stacks", "reset"):
        globals()["part_" + n]()
    print("FAILED" if fails else "PASSED")
    sys.exit(1 if fails else 0)
