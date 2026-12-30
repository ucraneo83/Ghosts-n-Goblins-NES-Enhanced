#!/usr/bin/env python3
"""Every weapon against every enemy: the same hits, the same strength, the same end as in the original?

    python3 test/weapons.py SECTION[:ENTRY] ..          (--list names the bosses, --fault must fail)

The original at 20 and the enhanced ROM at 60 stand at the same place with an Arthur who cannot be harmed. Whatever enemy appears
gets one weapon after the other laid upon it, made as the game makes it (E0BE), until it is gone. For each hit is noted what
happened to the enemy: how much it suffered, another kind, dead. The lists of both ROMs must be equal, for each kind and weapon.
Weapons that miss are only counted: laid upon the enemy, the weapon has flown on by a whole step of 14 dots when the enemy of the original
looks for it, and by a third or two of it in ours, so that one of them may miss once more than the other. For the same reason a difference counts only if it is there from three starts, each
a step later. If the enemy stays for the same number of weapons in both, however often it was touched, hits do nothing to it."""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arthur import BOSSES, PLATFORMS, ready
from compare import waiting

WEAPONS = [(0x40, 0x23, "lance"), (0x42, 0x24, "torch"), (0x44, 0x25, "axe"), (0x36, 0x26, "$36"), (0x48, 0x27, "$48"), (0x4F, 0x27, "cross")]
ARMS = range(0x23, 0x28)
FLYERS = (0x14, 0x2A)      # small and quick: a weapon may pass one of them by in one ROM only. Then nothing is said about that pair
FAULT = "--fault" in sys.argv                                 # the enhanced ROM gets the wrong weapon: this must be noticed


def tick(g, n=1):
    """until the game has finished its next n thirds of the original's tick (3 frames)"""
    for _ in range(3 * n):
        if waiting(g):
            g.ram[0x4F0] = g.ram[0x4F0] & 0xFE | 0x40
        g.hold("")
        g.step()


def foes(g):
    r = g.ram
    return [i for i in range(1, 22) if r[0x4F0 + i] & 0x80 and r[0x631 + i] not in ARMS and r[0x631 + i] not in PLATFORMS and r[0x509 + i] < 0xD0]


# how far behind the middle of the enemy (before it, in the weapon's direction) and how far above it: one after the other
WHERE = [(0, 0), (16, 0), (8, 8), (8, -8), (28, 0), (8, 16), (16, -16)]


def lay(g, i, frame, kind, way, where):
    """a weapon in a free place, on enemy i or just before it; it flies to the right (4) or to the left (8)"""
    r = g.ram
    y = next((k for k in (17, 18, 19) if not r[0x4F0 + k]), None)
    if y is None:
        return None
    for a in (0x56D, 0x599, 0x583, 0x5AF, 0x554, 0x509):
        r[a + y] = r[a + i]
    dx, dy = -where[0] if way == 4 else where[0], -where[1]
    x = r[0x583 + i] * 256 + r[0x5AF + i] + dx
    v = r[0x56D + i] * 240 + r[0x599 + i] + dy
    if x < 0 or v < 0:
        return None
    r[0x583 + y], r[0x5AF + y], r[0x56D + y], r[0x599 + y] = x >> 8, x & 255, v // 240, v % 240
    r[0x554 + y], r[0x509 + y] = r[0x554 + i] + dx & 255, r[0x509 + i] + dy & 255
    r[0x607 + y] = r[0x647 + y] = r[0x61D + y] = 0
    r[0x522 + y], r[0x631 + y], r[0x4F0 + y], r[0x5F1 + y] = frame, kind, 0x40, way
    return y


def fight(g, i, weapon, way, most=20):
    """[what each hit did], how many missed, how many weapons there were; the enemy keeps its place in the list. $0647 counts what an enemy has suffered"""
    r, out, kind, missed = g.ram, [], g.ram[0x631 + i], 0
    r[0xC5] = r[0x53A] = weapon[0]                            # the game looks at what Arthur holds
    for n in range(3 * most):
        y = lay(g, i, *weapon[:2], way, WHERE[n % len(WHERE)])
        if y is None:
            tick(g, 2)
            continue
        hurt = r[0x647 + i]
        steps = []
        for _ in range(6):
            tick(g)
            if not r[0x4F0 + i] & 0x80 or r[0x631 + i] != kind:
                break
            if r[0x647 + i] != hurt:
                steps.append("%+d" % (r[0x647 + i] - hurt))
                hurt = r[0x647 + i]
        out += steps
        if not r[0x4F0 + i] & 0x80 or r[0x631 + i] != kind:   # dead, or it has flown away without having been hit
            return out + ["gone" if out else "gone, no hit counted"], missed, n
        missed += not steps
        if len(out) >= most:
            break
    return out, missed, None


def main(places):
    bad = n = none = 0
    for sec in places:
        ab = ready(sec)
        seen = {}
        for _ in range(40):                                   # let come what comes; each kind once
            for g in ab:
                tick(g, 4)
            a, b = ab
            for i in foes(a):
                k = a.ram[0x631 + i]
                if k in seen or i not in foes(b) or b.ram[0x631 + i] != k:
                    continue
                res = seen[k] = {}
                for w in WEAPONS:
                    for way, name in ((4, ">"), (8, "<")):
                        v = WEAPONS[WEAPONS.index(w) - 1] if FAULT else w
                        for late in range(3):
                            c, d = a.clone(), b.clone()
                            for g in (c, d):
                                tick(g, late)
                            x, y = fight(c, i, w, way), fight(d, i, v, way)
                            if x[0] == y[0] or x[2] is not None and x[2] == y[2]:
                                break
                        res[w[2] + name] = x, y, late
        for k, res in sorted(seen.items()):
            for w, (x, y, late) in res.items():
                n += 1
                short = lambda v: " ".join(f"{c}x{t}" if c > 1 else t for t, c in collections.Counter(v).items())
                idle = x[0] != y[0] and x[2] is not None and x[2] == y[2]
                passed = k in FLYERS and x[0] != y[0] and "gone, no hit counted" in (x[0] + y[0])
                same = x[0] == y[0] or idle or passed
                none += passed
                bad += not same
                none += x[0] in ([], ["gone, no hit counted"])
                print(f"{sec:>5} kind {k:02X} {w:<6} {short(x[0]) or 'never hit':<30} {'the same' if x[0] == y[0] else 'hits do nothing to it' if idle else 'touched in one ROM only: says nothing' if passed else 'DIFFERS: ' + (short(y[0]) or 'never hit')}; missed {x[1]} and {y[1]}{f', start {late + 1}' * (late > 0)}", flush=True)
    print(f"{n} pairs of enemy and weapon, {bad} differ, {none} without any hit")
    return bad > 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--list"]:
        print(BOSSES)
    else:
        sys.exit(main([a for a in sys.argv[1:] if a != "--fault"]))
