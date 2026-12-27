#!/usr/bin/env python3
"""Is the memory that only the enhanced ROM uses really free?

    python3 test/memory.py [-v]

The other tests watch it while they play, but play does not reach every line of the original. This
follows the code itself: from the start, the NMI, the tasks and every kind of object, bosses
included, through every branch and call, and collects every address that an instruction can touch.
An index is taken as up to 24 for the object arrays and tables, 15 for the zero page; more if the
instruction is in a loop whose end can be seen (INY, CPY #n); less for the arrays in LAST, where the
code that sets the index was read.
Exit code 1 if one of them is ours. The original sprite engine is left out: it never runs any more.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nes import ROM, ROOT, ours

M = {}
for mode, codes in {
    "z": "24 05 06 25 26 45 46 65 66 84 85 86 A4 A5 A6 C4 C5 C6 E4 E5 E6", "zi": "15 16 35 36 55 56 75 76 94 95 96 B4 B5 B6 D5 D6 F5 F6",
    "a": "0D 0E 2C 2D 2E 4D 4E 6D 6E 8C 8D 8E AC AD AE CC CD CE EC ED EE", "ai": "19 1D 1E 39 3D 3E 59 5D 5E 79 7D 7E 99 9D B9 BC BD BE D9 DD DE F9 FD FE",
    "p": "01 11 21 31 41 51 61 71 81 91 A1 B1 C1 D1 E1 F1", "#": "09 29 49 69 A0 A2 A9 C0 C9 E0 E9", "r": "10 30 50 70 90 B0 D0 F0", "jsr": "20", "jmp": "4C", "ind": "6C",
    "end": "40 60 00", "1": "08 0A 18 28 2A 38 48 4A 58 68 6A 78 88 8A 98 9A A8 AA B8 BA C8 CA D8 E8 EA F8"}.items():
    for c in codes.split():
        M[int(c, 16)] = mode
SIZE = dict(z=2, zi=2, a=3, ai=3, p=2, r=2, jsr=3, jmp=3, ind=3, end=1)

# address: last index. Read in the code of the original, 2026-12-27
LAST = {
    0x89: 1, 0xAA: 1, 0xAC: 1, 0xC5: 1, 0x70D: 1, 0x70F: 1, 0x711: 1, 0x713: 1, 0x715: 1,         # by player ($BA)
    0xB3: 6,        # 7:$C749: loop up to CPX #7
    0x8D: 6,        # 7:$D969, $D98A: loop up to CPX #7
    0xD5: 9,        # 7:$CEBB, $D151, $E56D: loop down from 9
    0x6D0: 0,       # 7:$E029: only Arthur, object 0
    0x6FE: 8,       # 4:$B0E3 on: the nine objects of the dragon
    0x7A6: 49,      # rows for the NMI: up to 32 tiles in two pieces, 3 bytes before each and an end mark
    0x7D8: 36,      # columns, 30 tiles, the same way: 37 bytes, to $07FC
}
# address: first index. Task 0 does not exist, so its two bytes are never used
FIRST = {0x4D0: 2, 0x4D1: 2}
# calls out of the bank that is always mapped, and the bank they mean
BANKED = {0x84DB: 1, 0x8450: 1, 0x8545: 1, 0x8400: 2, 0x8383: 3, 0x8380: 3, 0x8000: 4, 0x9CC8: 4}
# places that may write over our bytes, and why that does no harm
ALLOWED = {(7, 0xD050): (0x440, 0x4BF)}      # clears up to $04BF when a life starts; the parts are set up after that (parts_begin)

prg = open(ROM, "rb").read()[16:]


def byte(bank, a):
    return prg[(7 if a >= 0xC000 else bank) * 0x4000 + (a & 0x3FFF)]


def word(bank, a):
    return byte(bank, a) | byte(bank, a + 1) << 8


def follow(entries):
    """{(bank, address): (mode, operand)} of every instruction that can run"""
    seen, todo, odd = {}, list(entries), []
    while todo:
        bank, a = todo.pop()
        while (bank, a) not in seen:
            if a < 0x8000:
                odd.append((bank, a))
                break
            m = M.get(byte(bank, a))
            if not m:
                odd.append((bank, a))
                break
            k = SIZE.get(m, 2 if m == "#" else 1)
            v = byte(bank, a + 1) if k == 2 else word(bank, a + 1) if k == 3 else 0
            seen[bank, a] = m, v
            to = BANKED.get(v, bank) if m in ("jsr", "jmp") and a >= 0xC000 else bank
            if m == "r":
                todo.append((bank, a + 2 + (v ^ 0x80) - 0x80))
            elif m == "jsr":
                todo.append((to, v))
            elif m == "jmp":
                bank, a = to, v
                continue
            elif m in ("ind", "end"):
                break
            a += k
    return seen, odd


BY_X = {int(c, 16) for c in "15 16 35 36 55 56 75 76 94 95 B4 B5 D5 D6 F5 F6 1D 1E 3D 3E 5D 5E 7D 7E 9D BC BD DD DE FD FE".split()}


def loop_end(seen, bank, a):
    """the highest index if this instruction is in a loop that counts up and shows its end, else 0"""
    inc, dec, cmp_ = (0xE8, 0xCA, 0xE0) if byte(bank, a) in BY_X else (0xC8, 0x88, 0xC0)
    up, last = False, None
    for _ in range(40):
        m, v = seen[bank, a]
        o = byte(bank, a)
        if o == inc:
            up = True
        elif o == cmp_ and up:
            return v - 1
        elif o == 0xD0 and up and last == inc:   # no comparison: goes round, 0 to 255
            return 255
        elif m in ("jmp", "ind", "end") or o == dec:
            return 0
        last = o
        a += SIZE.get(m, 2 if m == "#" else 1)
        if (bank, a) not in seen:
            return 0
    return 0


def entries():
    e = [(4, word(4, 0x9CED + 2 * i)) for i in range(0x39)]              # every kind of object (4:$9CED)
    e += [(4, word(7, 0xFFFA))]                                          # the NMI. Not the reset: it is ours
    e += [(4, word(7, 0xC3CC + 2 * i) + 1) for i in range(1, 8)]     # the tasks: title, game, camera ..
    # and everything that has run in the recordings of the original (build/gng.cdl; not the sprite engine)
    cdl = os.path.join(ROOT, "build/gng.cdl")
    if os.path.exists(cdl):
        d = open(cdl, "rb").read()
        for i, v in enumerate(d[:0x20000]):
            if v & 1:
                bank, a = i >> 14, (i & 0x3FFF) + (0xC000 if i >> 14 == 7 else 0x8000)
                e.append((bank if bank < 7 else 4, a))
    return e


def main():
    names, mine = ours()
    seen, odd = follow(entries())
    code = {k: v for k, v in seen.items() if not (k[0] == 4 and 0x8000 <= k[1] < 0x81EB)}
    hits = {}
    for (bank, at), (m, v) in code.items():
        if m in ("z", "zi", "a", "ai", "p"):
            far = loop_end(seen, bank, at) if m in ("zi", "ai") else 0
            for a in {"z": [v], "a": [v], "p": [v, v + 1], "zi": [(v + i) & 255 for i in range(LAST.get(v, max(far, 15)) + 1)], "ai": range(v + FIRST.get(v, 0), v + LAST.get(v, max(far, 24)) + 1)}[m]:
                lo, hi = ALLOWED.get((bank if at < 0xC000 else 7, at), (1, 0))
                if a in mine and a != 0x30 and not lo <= a <= hi:
                    hits.setdefault(a, set()).add((bank if at < 0xC000 else 7, at, m, v))
    print(f"{len(code)} instructions can be reached; {len(odd)} ends at something that is no code" + (f" {[f'{b}:{a:04X}' for b, a in odd[:12]]}" if "-v" in sys.argv else ""))
    who = {}
    for n, a in names.items():
        who[a] = n
    for a in sorted(hits):
        n = who.get(a) or next(who[k] for k in sorted(who, reverse=True) if k < a)
        print(f"  ${a:04X} ({n}): " + ", ".join(f"{b}:${at:04X} {'$%04X' % v}{',i' if m[-1] == 'i' else ''}" for b, at, m, v in sorted(hits[a])[:6]) + (" .." if len(hits[a]) > 6 else ""))
    # no byte of ours on a byte of the game that has a name (our reset uses some that the original only uses in its own)
    theirs = {}
    for l in open(os.path.join(ROOT, "tools/symbols.txt"), encoding="utf-8"):
        if l.startswith("ram") and "[ours]" not in l:
            _, a, n = l.split(";")[0].split()
            theirs[int(a, 16)] = n
    twice = [f"{names_} = {theirs[a]}" for names_, a in names.items() if a in theirs and a not in (0x4D0, 0x4D1, 0x30)]
    if twice:
        print("two names for one byte: " + ", ".join(twice))
        hits[0] = set()
    direct = [a for a in hits if any(m in ("z", "a", "p") for _, _, m, _ in hits[a])]
    print(f"touched directly: {len(direct)}; perhaps with an index: {len(hits) - len(direct)}")
    return not hits


if __name__ == "__main__":
    ok = main()
    print("PASSED" if ok else "FAILED")
    sys.exit(0 if ok else 1)
