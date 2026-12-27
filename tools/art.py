#!/usr/bin/env python3
"""The tiles of the arcade look: build/ult/art0.bin, art5.bin, art6.bin, made from your ROM.

    python3 -I tools/art.py ROM OUTDIR

They are whole copies of the banks 0 (Arthur, text), 5 (enemies) and 6 (backgrounds) with our changes. With
COLOURS: ARCADE the game reads its tiles from them (src/look.s), with COLOURS: NES from the original banks.
The output holds game data and must never be published.
"""
import sys
import zlib

prg = open(sys.argv[1], "rb").read()[16:]
assert zlib.crc32(prg) == 0xB4E4879E, "not the ROM this was made for"
bank = {b: bytearray(prg[b * 0x4000:(b + 1) * 0x4000]) for b in (0, 5, 6)}
done = {}


def exchange(tile, to):
    """colour numbers of a tile: to = (new number for 0, 1, 2, 3)"""
    out = bytearray(16)
    for y in range(8):
        for x in range(8):
            c = to[tile[y] >> x & 1 | (tile[8 + y] >> x & 1) << 1]
            out[y] |= (c & 1) << x
            out[8 + y] |= (c >> 1) << x
    return bytes(out)


def recolour(name, b, at, to):
    """the tile at address `at` of bank b, and every other copy of it"""
    t = prg[b * 0x4000 + at - 0x8000:][:16]
    n = 0
    for k, d in bank.items():
        for i in range(0, 0x4000, 16):
            if prg[k * 0x4000 + i:][:16] == t:
                d[i:i + 16] = exchange(t, to)
                n += 1
    assert n, f"{name}: no tile"
    done[name] = done.get(name, 0) + n


# The zombie: blue clothes and red hair, as in the arcade; on the NES it is the other way round.
# His head already has the colours red, white, blue: the hair takes the red of the eyes. His body has white, red,
# black and gets the colours of the head as well (attribute $21, tools/sprites.py): white, blue, and the folds open.
YARD = 0x8000 - 0x0700                           # the enemies of the graveyard: bank 5 $8000 goes to tile $70 on
recolour("zombie, head", 5, YARD + 0x0F40, (0, 1, 2, 1))
for n in (0xF3, 0xF5, 0xF6, 0xF7, 0xF8, 0xF9):
    recolour("zombie, body", 5, YARD + 16 * n, (0, 2, 3, 0))


def rock(b, tiles, base, a, c, line=None):
    """Rock in the arcade's dusty brown, which the NES does not have: a fine mix of its orange brown and its grey. Both are
    equally bright, so the mix is not seen as dots. Colour 2, the face of the stones, becomes a and c in turn;
    colour 1, the cracks, becomes `line`"""
    d = bank[b]
    for t in tiles:
        i = base + 16 * t
        out = bytearray(16)
        for y in range(8):
            for x in range(8):
                v = d[i + y] >> x & 1 | (d[i + 8 + y] >> x & 1) << 1
                if v == 2:
                    v = a if (x + y) & 1 else c
                elif v == 1 and line is not None:
                    v = line
                out[y] |= (v & 1) << x
                out[8 + y] |= (v >> 1) << x
        d[i:i + 16] = out
    done["rock"] = done.get("rock", 0) + len(tiles)


# background sets in bank 6: $8000 stage 1, $9000 stage 2, $A000 stages 3 and 4, $B000 stages 5 to 7
rock(6, [*range(0x90, 0x9A), 0xA6, 0xA7, *range(0xB0, 0xC9)], 0x2000, 1, 2, 0)           # caves: palette 3
rock(6, [*range(0xB0, 0xE4), 0xF0, 0xF1, 0xFC, 0xFD, 0xFE], 0x1000, 2, 3)              # the hill after the town: palette 1

def pattern(b, base, tiles, rule):
    """new colour numbers by a rule: rule(tile, number, x, y)"""
    d = bank[b]
    for t in tiles:
        i = base - 0x8000 + 16 * t
        out = bytearray(16)
        for y in range(8):
            for x in range(8):
                v = rule(t, d[i + y] >> 7 - x & 1 | (d[i + 8 + y] >> 7 - x & 1) << 1, x, y)
                out[y] |= (v & 1) << 7 - x
                out[8 + y] |= (v >> 1) << 7 - x
        d[i:i + 16] = out


# The floors of the castle in the arcade's soft mauve, which the NES does not have either: a red violet (1) and the
# grey (2), equally bright. One dot in four is violet on the face of a stone, one in two at its edge.
pattern(6, 0xB000, range(0x0A, 0x0E), lambda t, v, x, y: 1 + (x + y & 1) if v == 1 else (1 if (x + 2 * (y & 1)) % 4 == 0 else 2) if v == 2 else v)
done["castle floor"] = 4



# Surfaces, measured against the arcade's colours. h: one dot in two, q: one in four; the others keep their colour number
def surfaces(base, tiles, **new):
    def rule(t, v, x, y):
        m = new.get(f"c{v}", v)
        if isinstance(m, int):
            return m
        kind, a, b = m
        return (a if x + y & 1 else b) if kind == "h" else (b if (x + 2 * (y & 1)) % 4 == 0 else a)
    tiles = list(tiles)
    pattern(6, base, tiles, rule)
    done["surfaces"] = done.get("surfaces", 0) + len(tiles)


T = range
# stage 1, graveyard: the stones that stop Arthur are light, as in the arcade; for that the third and fourth palette have a light colour
# now. All that is only background gives it up: mountains (dark grey and grey as before, the castle grey with light windows), fence and
# crosses (dark grey)
surfaces(0x8000, T(0x04, 0x26), c1=2, c2=1, c3=2)
pattern(6, 0x8000, [0x21], lambda t, v, x, y: 3 if (x, y) in ((0, 2), (0, 4)) else v)
surfaces(0x8000, [*T(0x26, 0x2E), *T(0xC0, 0xC4), 0xF0, 0xF1], c1=2)
# stage 1: treetops mostly dark with light leaves, earth
surfaces(0x8000, [0x60, 0x61, *T(0x7C, 0x80)], c2=("h", 3, 1), c3=2)
surfaces(0x8000, T(0xB1, 0xB5), c2=("q", 2, 1))
# stage 2: the ice towers with dark edges, darker sides and a light middle, in blues that are mixed (single ones turn green on a television);
# window frames and edges of the brick house
surfaces(0x9000, [4, 5, 6, 9, 0x0A, 0x0B], c1=("h", 1, 2), c2=3, c3=2)
surfaces(0x9000, [7, 8, *T(0x11, 0x15), *T(0x5C, 0x60)], c2=("h", 2, 1))
surfaces(0x9000, T(0x1D, 0x35), c3=("h", 3, 2))
# stages 3 and 4: wall of the cave, teal rock in front and behind, ceiling over the bridge, bridge
surfaces(0xA000, [0x2E, 0x2F, *T(0xC8, 0xD0), *T(0xDA, 0xE0), 0xF0, 0xF1], c1=("q", 1, 0))
surfaces(0xA000, [*T(0x72, 0x8C), 0xFD, 0xFE], c2=("h", 2, 3))
surfaces(0xA000, T(0x50, 0x60), c1=("h", 1, 2))
surfaces(0xA000, T(0xD0, 0xD4), c2=("h", 2, 3))
surfaces(0xA000, T(0x38, 0x50), c2=("h", 2, 3), c3=("h", 2, 3))
pattern(6, 0xA000, T(0xAC, 0xB0), lambda t, v, x, y: 2 if v == 1 and y < 6 and x + y & 1 else v)   # the foot of the flames
surfaces(0xA000, T(0x00, 0x2E), c2=("h", 1, 2), c3=("q", 2, 3))     # the wall with the gate, behind the dragon
surfaces(0xA000, T(0xF2, 0xF8), c3=("h", 2, 3))                             # ladders
# castle: the rock at its left
surfaces(0xB000, T(0x0E, 0x60), c1=("h", 0, 1), c2=("q", 2, 1), c3=("q", 3, 1))

# The final devil's body gets the colours of skin (attribute, tools/sprites.py): cream, a red cape, brown lines
for n in (0xC3, 0xC7, 0xC8, *range(0xCB, 0xD7), 0xDF, 0xE3, 0xEC, 0xF0, 0xF1, *range(0xF5, 0xFB)):
    recolour("final devil", 5, 0xAF00 + 16 * n, (0, 2, 3, 1))

# The demon of the intro: red, with white horns, claws and teeth as before, and a purple cape. In these tiles the first rows
# are horns or claws, all other white is the cape. Lines and mouth, black before, get the dark violet as well: left open, they would show
# the wall behind Satan, who uses these tiles in the castle.



def figure(base, frame, rule):
    """new colour numbers for a whole figure, so that the rule can look at the dots around: rule(at, x, y, number). The places of
    the tiles come from the game's own list of frames"""
    b4 = prg[0x10000:0x14000]
    word = lambda a: b4[a - 0x8000] | b4[a - 0x7FFF] << 8
    p = word(0x81EB + 2 * frame)
    q = word(0x9491 + 2 * b4[p + 1 - 0x8000])
    parts, dots = [], {}
    signed = lambda v: v - 256 if v > 127 else v
    for i in range(b4[p - 0x8000]):
        t, f = b4[p + 2 + 2 * i - 0x8000], b4[p + 3 + 2 * i - 0x8000]
        parts.append((base - 0x8000 + 16 * t, f, signed(b4[q + 2 * i - 0x8000]), signed(b4[q + 2 * i + 1 - 0x8000])))
    place = lambda f, x, y: (7 - x if f & 0x40 else x, 7 - y if f & 0x80 else y)
    old = prg[5 * 0x4000:6 * 0x4000]
    for i, f, dx, dy in reversed(parts):
        for y in range(8):
            for x in range(8):
                v = old[i + y] >> 7 - x & 1 | (old[i + 8 + y] >> 7 - x & 1) << 1
                X, Y = place(f, x, y)
                if v or (dx + X, dy + Y) not in dots:
                    dots[dx + X, dy + Y] = v
    for i, f, dx, dy in parts:
        out = bytearray(16)
        for y in range(8):
            for x in range(8):
                v = old[i + y] >> 7 - x & 1 | (old[i + 8 + y] >> 7 - x & 1) << 1
                X, Y = place(f, x, y)
                v = rule(lambda a, c: dots.get((a, c), 0), dx + X, dy + Y, v)
                out[y] |= (v & 1) << 7 - x
                out[8 + y] |= (v >> 1) << 7 - x
        bank[5][i:i + 16] = out


def knight(at, x, y, v):
    """violet armour with light on its upper edges, red belt, white shield with a violet cross"""
    if x <= -3:
        return (0, 2, 3, 0)[v]
    if v == 1:
        return 2 if at(x, y - 1) != 1 and at(x + 1, y) == 1 and x + y & 1 else 3
    return (0, 0, 1, 0)[v]


def imp(at, x, y, v):
    """a violet body with light from above, red wings"""
    if v == 3:
        around = [at(x, y - 1), at(x, y + 1), at(x - 1, y), at(x + 1, y)]
        return 1 if 1 in around and 2 not in around else 2 if at(x, y + 1) == 2 else 3
    return (0, 1, 3)[v]


# Flying knights (forest), small devils (town, the same tiles in two sets)
for f in (0x89, 0x8A):
    figure(0x7900, f, knight)
for f in (0x91, 0x92, 0x93, 0x94):
    figure(0x8200, f, imp)
    figure(0x8B00, f, imp)
done["knights and small devils"] = 36
HORNS = {0xD0: 5, 0xD1: 5, 0xD2: 5, 0xDC: 8, 0xDD: 8, 0xDF: 8, 0xE0: 8, 0xE9: 8, 0xEC: 8, 0xEF: 4, 0xFD: 3, 0xF4: 8}
pattern(0, 0x9F00, range(0xCF, 0xFF), lambda t, v, x, y: (0, 2 if y < HORNS.get(t, 0) else 3, 1, 3)[v])
done["demon"] = 48

# The logo of the title needs no other tiles: with red, blue and white its letters are those of the arcade, white to red with a
# blue shadow (src/look.s).

# The corner of the frame around the weapon (src/engine.s): tile $6F, which no figure uses
CORNER = ["22222222", "21111111", "21111111", "21100000", "21100000", "21100000", "21100000", "21100000"]
assert not any(bank[0][0x6F0:0x700]), "tile $6F is not free"
for y, l in enumerate(CORNER):
    bank[0][0x6F0 + y] = sum((int(c) & 1) << 7 - x for x, c in enumerate(l))
    bank[0][0x6F8 + y] = sum((int(c) >> 1) << 7 - x for x, c in enumerate(l))

# ENHANCED on the title (tools/ribbon.py), the same in both looks
ribbon = open(f"{sys.argv[2]}/ribbon.bin", "rb").read()
bank[0][0x1CC0:0x1CC0 + len(ribbon)] = ribbon

for b, d in bank.items():
    open(f"{sys.argv[2]}/art{b}.bin", "wb").write(d)
print("art: " + ", ".join(f"{k} {v} tiles" for k, v in done.items()))
