#!/usr/bin/env python3
"""Does the enhanced ROM sound like the original?

    python3 test/sound.py [--frames 1500] [--numbers 1,2,3]

1. Every piece of music and every effect (the numbers that the game hands to its sound driver) is started in both ROMs at the same
   moment of play, at 60 in the enhanced one. All writes to the sound chip must be the same, in the same frame, counted from the start.
   All enemies are taken away, so that nothing else can be heard.
2. The time the driver takes: cycles of a frame, on average and at most.
3. Real play from power-on without a button: title, music and the demo. The same writes in the same order.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arthur import ready
from compare import waiting
from nes import L, ROM, ROOT, ULT, Nes, labels

START, SILENCE = 0xED51, 0xED72


def numbers():
    """the numbers the game uses: LDA #n right before the call, and the music of the stages"""
    r = set()
    for b in (1, 4, 7):
        t = open(os.path.join(ROOT, f"build/disasm/bank{b}.s")).read()
        r |= {int(x, 16) for x in re.findall(r"lda #\$([0-9A-F]{2}) [^\n]*\n(?:[ \t]*\w+:[^\n]*\n)?\s+(?:jsr|jmp) LED51", t)}
    return sorted(r | set(range(1, 0x28)))


def alone(g):
    for i in range(1, 22):
        g.ram[0x4F0 + i] = 0
    if waiting(g):
        g.ram[0x4F0] = g.ram[0x4F0] & 0xFE | 0x40
        g.ram[0x647] = 0
        g.ram[0x6FA] = 5                         # the clock does not run out


def call(g, pc, a):
    """a routine of the game between two frames, everything else as before"""
    keep = [L.nes_get(g.h, k) for k in range(6)]
    assert L.nes_call(g.h, pc, a, 0, 0, 4, 100000) == 1
    for k, v in enumerate(keep):
        L.nes_set(g.h, k, v)


def play(g, n, frames):
    """number n from now on: {frame: writes}"""
    while not waiting(g):
        g.step()
    call(g, SILENCE, 0)
    call(g, START, n)
    g.apu()
    first = g.frame
    out = {}
    for _ in range(frames):
        alone(g)
        g.hold("")
        g.step()
        for f, a, v in g.apu():
            out.setdefault((f - first) & 0xFFFF, []).append((a, v))
    return out


def driver(g, frames=600):
    """cycles of the driver in each frame"""
    g.prof(True, True)
    r = []
    last = 0
    for _ in range(frames):
        alone(g)
        g.step()
        now = sum(g.pcyc[3 * 0x4000 + 0x383:3 * 0x4000 + 0x1FFF])
        r.append(now - last)
        last = now
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=900)
    ap.add_argument("--numbers")
    a = ap.parse_args()
    ok = True
    old, new = ready("0")
    use = [int(x, 0) for x in a.numbers.split(",")] if a.numbers else numbers()
    bad, silent, lengths, cost = [], [], [], []
    for n in use:
        x, y = play(old.clone(), n, a.frames), play(new.clone(), n, a.frames)
        if x != y:
            f = min(k for k in set(x) | set(y) if x.get(k) != y.get(k))
            bad.append(f"number {n:02X}: first at frame {f}: {x.get(f)} / {y.get(f)}")
        if not any(v for w in x.values() for r, v in w if r != 0x15):
            silent.append(f"{n:02X}")
        lengths.append(max(x, default=0))
    ok &= not bad
    print(f"{'FAIL' if bad else 'ok  '}  {len(use)} numbers of music and effects, {a.frames} frames each: {len(use) - len(bad)} with the same writes in the same frames"
          + (f"; no sound: {' '.join(silent)}" if silent else "") + "".join("\n      " + b for b in bad[:8]), flush=True)
    for name, g in (("original", old), ("enhanced", new)):
        c = driver(g.clone())
        print(f"      {name}: the driver takes {sum(c) // len(c)} cycles a frame on average, at most {max(c)}")
    # from power-on
    a_, b_ = Nes(ROM), Nes(ULT)
    seq = []
    for g in (a_, b_):
        w = []
        for _ in range(4200):
            g.step()
            w += g.apu()
        first = next(f for f, r, v in w if v and r < 0x14)
        seq.append([(f - first, r, v) for f, r, v in w if f >= first])
    n = next((i for i, (p, q) in enumerate(zip(*seq)) if p[1:] != q[1:]), min(map(len, seq)))
    late = max((abs(p[0] - q[0]) for p, q in zip(seq[0][:n], seq[1][:n])), default=0)
    same = n >= min(map(len, seq)) - 40 and n > 2000
    ok &= same
    print(f"{'ok  ' if same else 'FAIL'}  from power-on, title and demo: {n} of {min(map(len, seq))} writes equal and in the same order, at most {late} frames apart")
    print("PASSED" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
