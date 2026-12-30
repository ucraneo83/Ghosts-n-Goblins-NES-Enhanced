#!/usr/bin/env python3
"""Hit again and again while ducking: does the game go on?

    python3 test/stack.py [HITS]

Arthur ducks in the graveyard, is hit in armour, gets his armour back and is hit again. In the original, and in builds 1 to 14, every
such hit leaves two bytes on the stack of his task (JSR instead of JMP at $DD26), until it runs into the stack of the next one and the
program stops. Ours must lose nothing. The original is played beside it: it must show the fault, or this test proves nothing."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compare import waiting
from nes import ROM, ULT, Nes

TASK = 0x08                                                     # Arthur's: its stack pointer waits at $03 + 8


def hits(rom, n):
    """(stack pointer of his task before every hit, the hit with which the program stopped)"""
    g = Nes(rom)
    g.look = "nes"
    for i in range(6000):                                       # a new game, until he stands in the graveyard
        g.hold("start" if i % 40 < 5 and i > 200 and not (g.ram[0xCD] == 3) else "")
        g.step()
        if g.ram[0xCD] == 3 and g.ram[0x4F0] & 0x80 and waiting(g):
            break
    assert g.ram[0xCD] == 3, "not in play"
    out, r = [], g.ram
    try:
        for k in range(n):
            for i in range(400):                                # ducking and not hurt any more
                g.hold("down")
                g.step()
                for e in range(1, 22):
                    r[0x4F0 + e] = 0                            # nobody else is there
                r[0x6F6] = 2
                if i > 12 and waiting(g) and r[0x4F0] & 0xC3 == 0x82:
                    break
            else:
                return out, f"does not duck again: flags {r[0x4F0]:02X}"
            out.append(r[0x03 + TASK])
            r[0x4F0] = r[0x4F0] & 0xDF | 1                      # in armour, and touched
            g.hold("down")
            for _ in range(200):                                # thrown back; the armour is gone when he stands again
                g.step()
                if r[0x4F0] & 0x20:
                    break
            assert r[0x4F0] & 0x20, f"hit {k + 1}: the armour is still there ({r[0x4F0]:02X})"
    except RuntimeError as e:
        return out, str(e)[:60]
    return out, None


n = int(sys.argv[1]) if len(sys.argv) > 1 else 40
bad = False
for name, rom in (("original", ROM), ("enhanced", ULT)):
    sp, end = hits(rom, n)
    lost = sp[0] - sp[-1]
    print(f"{name}: {len(sp)} hits, stack " + " ".join("%02X" % v for v in sp[:14]) + f"{' ..' * (len(sp) > 14)}, {lost} bytes lost" + (f"; {end}" if end else ""))
    bad |= (lost != 0 or end is not None or len(sp) < n) if rom == ULT else (lost == 0)
print("FAILED" if bad else "PASSED")
sys.exit(bad)
