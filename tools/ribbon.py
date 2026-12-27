#!/usr/bin/env python3
"""ENHANCED on the title: src/title_ribbon.txt -> tiles, places in the logo's map.

    python3 -I tools/ribbon.py ROM OUTDIR [show]

The word stands in the lower line of the frame around the logo and looks like the logo: white to red, with a blue shadow.
104 x 16 dots. Only data changes, no code: the title draws it as a part of its logo.
- tiles: numbers from $CC on in the set of the title (bank 0, $9000). No screen that uses this set shows them (checked below
  for logo, small print and map; every stage loads a whole set of its own)
- map: 13 bytes in each of the last two lines of the logo (bank 3). The last one was empty
- colours: the upper half lies in the palette of the logo, the lower half in the palette of the menu below, whose colours 1 and 3
  the letters do not use: they become the red and the blue of the logo (src/look.s and 7:$C80C). So white ends in the upper half
"""
import sys

prg = open(sys.argv[1], "rb").read()[16:]
WIDE, FIRST, ROOM, SET = 13, 0xCC, 26, 0x9000
LINE, EMPTY = 0xC4, 0xFF                         # the lower line of the frame; the empty tile
BLACK, RED, BLUE, WHITE = range(4)               # as in the palette of the logo
TEXT, TOP = "ENHANCED", 2
ZIGZAG = (0, 0, 1, 2, 2, 1)                      # where white becomes red


def at(b, a, n):
    return prg[b * 0x4000 + a - 0x8000:][:n]


def word(b, a):
    return int.from_bytes(at(b, a, 2), "little")


def dot(tile, x, y):
    return tile[y] >> 7 - x & 1 | (tile[8 + y] >> 7 - x & 1) << 1


letters, name = {}, None
for l in open("src/title_ribbon.txt", encoding="utf-8"):
    l = l.rstrip()
    if len(l) == 1 and l.isalpha():
        name = l
        letters[name] = []
    elif l and l[0] in ".#":
        letters[name].append(l)
for n, g in letters.items():
    assert len(g) == 10 and len({len(l) for l in g}) == 1, f"letter {n}"

W, H = 8 * WIDE, 16
dots = [[BLACK] * W for _ in range(H)]
line = at(0, SET + 16 * LINE, 16)
for y in range(8):                               # the line of the frame goes on up to the word, with round ends
    for x in range(4 - y // 2):
        dots[y][x] = dots[y][W - 1 - x] = dot(line, x, y)
x0 = (W - sum(len(letters[c][0]) + 2 for c in TEXT) + 2) // 2
for shadow in (1, 0):
    x = x0
    for c in TEXT:
        for y, l in enumerate(letters[c], TOP):
            for i, v in enumerate(l, x):
                if v == "#":
                    dots[y + shadow][i + shadow] = BLUE if shadow else WHITE if y <= 5 + ZIGZAG[i % 6] else RED
        x += len(letters[c][0]) + 2

# red, blue, white -> the numbers of these colours in the two palettes
NUMBER = ({BLACK: 0, RED: 1, BLUE: 2, WHITE: 3}, {BLACK: 0, RED: 1, BLUE: 3})
tiles, rows = [], []
for r in (0, 1):
    rows.append([])
    for c in range(WIDE):
        t = bytearray(16)
        for y in range(8):
            for x in range(8):
                v = NUMBER[r][dots[8 * r + y][8 * c + x]]
                t[y] |= (v & 1) << 7 - x
                t[8 + y] |= (v >> 1) << 7 - x
        t = bytes(t)
        if any(t) and t not in tiles:
            tiles.append(t)
        rows[r].append(FIRST + tiles.index(t) if any(t) else EMPTY)

LOGO = word(3, 0x8054)
shown = set(at(3, LOGO, 160)) | set(at(3, word(3, 0x8056), 87)) | set(at(2, word(2, 0x8014), 0xC0)) | set(at(2, word(2, 0x8016), 99)) | set(range(0x40))
numbers = range(FIRST, FIRST + ROOM)
assert not shown & set(numbers) and len(tiles) <= ROOM, "a tile of the ribbon is in use"
assert not any(at(0, SET + 16 * EMPTY, 16)) and line[3:8] == bytes(5) and line[11:] == bytes(5), "other tiles than expected"
assert LOGO == 0x8288 and at(3, LOGO + 122, WIDE) == bytes([LINE]) * WIDE and at(3, LOGO + 140, 20) == b"\xFF" * 20, "the logo is not where it was"
assert SET + 16 * FIRST == 0x9CC0


def inc(name, data):
    with open(f"{sys.argv[2]}/{name}", "w") as f:
        for i in range(0, len(data), 16):
            f.write("        .byte " + ",".join("$%02X" % v for v in data[i:i + 16]) + "\n")


full = b"".join(tiles) + at(0, SET + 16 * (FIRST + len(tiles)), 16 * (ROOM - len(tiles)))      # the rest stays as it was
inc("ribbon_tiles.inc", full)
open(f"{sys.argv[2]}/ribbon.bin", "wb").write(full)              # for tools/art.py
inc("ribbon_row1.inc", bytes(rows[0]))
inc("ribbon_row2.inc", bytes(rows[1]))
print(f"ribbon: {len(tiles)} tiles from ${FIRST:02X} on")
if len(sys.argv) > 3:
    for l in dots:
        print("".join(" ro#"[v] for v in l))
