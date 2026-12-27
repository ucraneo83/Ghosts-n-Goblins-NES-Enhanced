#!/usr/bin/env python3
"""Does Mesen, an emulator that is not ours, see the same as our core?

    python3 test/mesen.py [--frames N]

The original and the enhanced ROM run in Mesen and in our core with the same scripted buttons.
After every tick the game's RAM and the cycles the tick took must be equal. (That the two ROMs
play the same is shown by compare.py and sprites.py, which use our core.)
Starts two Mesen at once. Needs the headless Mesen runner; its path comes from MESENH.
"""
import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nes import ROM, ULT, L, Nes

Nes.look = None                                  # Mesen shows the arcade look
MESENH = os.path.expanduser(os.environ.get("MESENH", "~/ff1-work/harness/mesenh"))
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.expanduser("~/gng-build/mesen")
# the same lists as in mesen.lua
BUTTONS = (0x01, 0x01, 0x81, 0x41, 0x40, 0x02, 0x44, 0x01, 0x08, 0x81, 0xC0)
LATE = {0x31, 0x34, 0x46, 0x50, 0x51, 0x56, 0x57, 0x58, 0x59, 0x5A}
SUM = [a for a in range(0x720) if (a < 0x100 or a >= 0x400) and a not in LATE]
NAMES = {0x80: "a", 0x40: "b", 0x20: "select", 0x10: "start", 8: "up", 4: "down", 2: "left", 1: "right"}


def pad(n):
    if 200 < n <= 206:
        return 0x10
    if 280 < n <= 284:
        return 0x80                              # the file screen (test/mesen.lua does the same)
    if n < 1300:
        return 0
    b = BUTTONS[(n // 23 * 7 + n // 161) % len(BUTTONS)]
    return b & 0xBF if n % 6 > 3 else b


def start(name, rom, frames, reuse):
    d = os.path.join(WORK, name)
    if reuse:
        return d, subprocess.Popen(["true"], stderr=subprocess.PIPE)
    os.makedirs(os.path.join(d, "home"), exist_ok=True)
    if os.path.exists(os.path.join(d, "log.txt")):
        os.remove(os.path.join(d, "log.txt"))
    env = dict(os.environ, OUT=d, FRAMES=str(frames), PLAY="1")
    return d, subprocess.Popen([MESENH, os.path.join(d, "home"), rom, os.path.join(HERE, "mesen.lua"), "240"], env=env,
                               stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def log(d, p):
    err = p.communicate()[1].decode()[-400:]
    t = open(os.path.join(d, "log.txt")).read().split("\n") if os.path.exists(os.path.join(d, "log.txt")) else []
    if not any(x.startswith("end") for x in t):
        sys.exit(f"FAIL  Mesen run {d} did not finish: {err} {t[-3:]}")
    return [(int(b), int(c), h) for a, b, c, e, h in (x.split() for x in t if x and x[0] != "e")]


def ours(rom, frames):
    """the same from our core: (NMIs so far, cycles of the tasks without NMI, checksum) at the end of every tick"""
    g = Nes(rom)
    while g.ram[0x4D] != 1 or not g.ram[0x38] & 0x80:
        g.step()
    t = [g.trap(x) for x in (0xC3A2, 0xC0F0, 0xC277)]
    L.nes_stop(g.h, 0xC395, -1)
    out, st, nmi, n0 = [], None, 0, 0
    for n in range(2, frames + 1):
        b = pad(n)
        g.hold("+".join(v for k, v in NAMES.items() if b & k))
        while L.nes_frame(g.h, g.joy) == 1:
            now = L.nes_get(g.h, 13) | L.nes_get(g.h, 22) << 32
            for k, _, c in g.hits():
                if k == t[1]:
                    n0 = c
                elif k == t[2]:
                    nmi += c - n0 if st is not None else 0
                else:
                    st, nmi = c, 0
            if st is not None:
                h, r = 0, bytes(g.ram)
                for a in SUM:
                    h = (h * 31 + r[a]) & 0xFFFFFFFF
                out.append((n, now - st - nmi, "%08X" % h))
                st = None
            L.nes_stop(g.h, -1, -1)
            L.nes_one(g.h)
            L.nes_stop(g.h, 0xC395, -1)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=3000)
    ap.add_argument("--reuse", action="store_true", help="the logs of the last Mesen run")
    ap.add_argument("--only", choices=("original", "enhanced"), help="one ROM, one Mesen")
    a = ap.parse_args()
    # The original as its board is: no RAM at $6000. The old header leaves that open, and Mesen then adds 8 KB,
    # which the game reads by mistake while it loads the first section (docs/MMC3.md).
    os.makedirs(WORK, exist_ok=True)
    real = os.path.join(WORK, "original, NES 2.0 header.nes")
    data = open(ROM, "rb").read()
    open(real, "wb").write(data[:7] + bytes([8, 0, 0, 0, 7, 0, 0, 0, 0]) + data[16:])
    runs = [(name, rom, start(d, file, a.frames, a.reuse)) for name, rom, d, file in (("original", ROM, "orig", real), ("enhanced", ULT, "ult", ULT))
            if a.only in (None, name)]
    ok = True
    runs = [(name, rom, log(*r)) for name, rom, r in runs]      # our core starts when Mesen is through
    for name, rom, m in runs:
        o = ours(rom, a.frames)
        n = min(len(m), len(o))
        bad = [i for i in range(n) if m[i][0] != o[i][0] or m[i][2] != o[i][2]]
        # ticks of many frames wait for NMIs in loops: only what fits into three frames is counted exactly
        cyc = max(abs(m[i][1] - o[i][1]) for i in range(n) if o[i][1] < 90000)
        slow = [(m[i][1], o[i][1], m[i][0] - (m[i - 1][0] if i else 0)) for i in range(n) if o[i][1] >= 90000]
        good = n > 900 and not bad and cyc <= 8 and abs(len(m) - len(o)) <= 1
        ok &= good
        print(f"{'same' if good else 'FAIL'}  {name} ROM, Mesen against our core: {n} ticks, game state differs at {len(bad)}"
              + (f" (first at tick {bad[0]}: {m[bad[0]]} / {o[bad[0]]})" if bad else "") + f", cycles of a tick by at most {cyc}; {len(slow)} long ticks (Mesen, ours, frames): {slow[:3]}")
    os.remove(real)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
