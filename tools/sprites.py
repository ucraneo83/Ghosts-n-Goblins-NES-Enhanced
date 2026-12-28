#!/usr/bin/env python3
"""Sprite data for the new sprite engine, made from your ROM: build/ult/sprites.inc.

    python3 -I tools/sprites.py ROM OUTFILE [--reversed]

--reversed: every stream backwards, for the page that is filled from its end (src/engine.s).

The output holds game data and must never be published.

Original (bank 4): frame -> count, number of an offset list, count x (tile, flip bits); the
offset list has (dx, dy) for each sprite; obj_attr -> a list with the palette bits of each sprite.
Frame $FF is the score and time: its count, list number, tiles and flip bits are in RAM from
$06D6 on (copied from $CD16 when play starts); only the tiles change after that.
New: frame -> one stream, 4 bytes for each sprite in the order of the OAM: dy, tile, flip bits, dx.
The palette lists get a stride of 4 as well, so one index runs through everything.
"""
import sys
import zlib

HUD, HUD_ROM = 0x06D6, 0xCD16
HUD_X, HUD_Y, HUD_ATTR = 48, 32, 0x20           # where the game draws it
FRAMES, OFFSETS, PALETTES, NPAL = 0x81EB, 0x9491, 0x9AE7, 0x21


def w_(a, b):
    return b[a - 0x8000] | b[a - 0x7FFF] << 8


def main(rom, out, rev=None):
    prg = open(rom, "rb").read()[16:]
    assert zlib.crc32(prg) == 0xB4E4879E, "not the ROM this was made for"
    b, fixed = prg[0x10000:0x14000], prg[0x1C000:]
    assert w_(FRAMES + 510, b) == HUD, "frame $FF is not the score"

    def r(a):
        return b[a - 0x8000]

    def w(a):
        return r(a) | r(a + 1) << 8

    recs, info, most = {}, [], 0
    for f in range(256):
        p = w(FRAMES + 2 * f)
        if p == HUD:                             # the engine takes tiles and flip bits from RAM
            n, o = fixed[HUD_ROM - 0xC000], w(OFFSETS + 2 * fixed[HUD_ROM - 0xBFFF])
            s = [v for i in range(n) for v in (r(o + 2 * i + 1), 0, 0, r(o + 2 * i))]
            hud = 4 * n, max(x for x in s[3::4] if x < 128), max(x for x in s[0::4] if x < 128)
            hud_places = [(s[i], s[i + 3]) for i in range(0, 4 * n, 4)]
            if rev:
                s = [v for i in range(n - 1, -1, -1) for v in s[4 * i:4 * i + 4]]
            info.append((recs.setdefault(bytes(s), len(recs)), 4 * n, 255, 0, 4 * n, n))
            continue
        n, o = r(p), w(OFFSETS + 2 * r(p + 1))
        s, holes, mx, my = [], 0, 0, 0
        for i in range(n):
            tile, flip, dx, dy = r(p + 2 + 2 * i), r(p + 3 + 2 * i), r(o + 2 * i), r(o + 2 * i + 1)
            s += [dy, tile, flip, dx]
            if tile == 0xFF:
                holes += 1                       # left out when drawn
            else:
                mx, my = max(mx, dx if dx < 128 else 0), max(my, dy if dy < 128 else 0)
        most = max(most, n)
        assert 0 < n <= 32
        real = n - holes
        while s and s[-3] == 0xFF:               # empty ones at the end
            s = s[:-4]
        upto = len(s) // 4                       # (where the palette list of the reversed stream starts)
        if rev:
            while s and s[1] == 0xFF:            # and at the end of the reversed stream
                s = s[4:]
            s = [v for i in range(len(s) // 4 - 1, -1, -1) for v in s[4 * i:4 * i + 4]]
        # 255 sends the frame to the careful path at every position
        info.append((recs.setdefault(bytes(s), len(recs)), len(s), mx if real else 255, my, 4 * real, upto))
    pals, pinfo = {}, []
    for a in range(NPAL + 10):                    # the original has $21 of them; $FF ends the list of objects
        # ours, for the arcade look: $21 all in the first palette, $22 to $29 = $10 to $17, the final devil, with his body in the third;
        # $2A all in the fourth, what is violet
        q = w(PALETTES + 2 * (a if a < NPAL else 0 if a in (NPAL, NPAL + 9) else a - 0x12))
        l = tuple(r(q + i) for i in range(most)) if a != NPAL else (0,) * most
        if a == NPAL + 9:
            l = (3,) * most
        elif a > NPAL:
            l = tuple(x + 1 if x & 3 == 1 else x for x in l)
        l = l[::-1] if rev else l
        pinfo.append(pals.setdefault(l, len(pals)))

    t = ["; made by tools/sprites.py: holds game data, never publish", "HUD_N4 = %d\nHUD_MX = %d\nHUD_MY = %d" % hud]

    def table(name, v):
        t.append(name + ":")
        for i in range(0, len(v), 16):
            t.append("        .byte " + ",".join(v[i:i + 16]))

    table("rec_lo", ["0" if x[0] is None else f"<REC{x[0]}" for x in info])
    table("rec_hi", ["0" if x[0] is None else f">REC{x[0]}" for x in info])
    table("rec_n4", [str(x[1]) for x in info])
    table("rec_r4", [str(x[4]) for x in info])   # without the empty ones between
    table("rec_mx", [str(x[2]) for x in info])
    table("rec_my", [str(x[3]) for x in info])
    table("pal_lo", [f"<PAL{x}" for x in pinfo])
    table("pal_hi", [f">PAL{x}" for x in pinfo])
    if rev:                                      # the palette of a frame with n sprites starts most - n sprites later
        table("rec_po", [str(4 * (most - x[5])) for x in info])
    # The score at the place where the game always has it: one sprite after the other, only the text is read.
    pal = [r(w(PALETTES + 2 * HUD_ATTR) + i) for i in range(len(hud_places))]
    # X = the next place. An empty character takes none; when the page is full it goes on at hud_full.
    data, t = t, ["; made by tools/sprites.py: holds game data, never publish", ".macro hud_quick page"]
    for i, (dy, dx) in enumerate(hud_places):
        t += [f"        .local @n{i}, @p{i}", f"        lda hud_text+{2 * i}", "        cmp #$FF", f"        beq @n{i}"]
        if rev:
            t += ["        cpx spr_low", f"        bne @p{i}", "        jmp hud_full", f"@p{i}:"] + ["        dex"] * 4
        t += ["        sta page+1,x", f"        lda #{HUD_Y + dy & 255}", "        sta page,x", f"        lda hud_text+{2 * i + 1}", f"        ora #{pal[i]}", "        sta page+2,x",
              f"        lda #{HUD_X + dx & 255}", "        sta page+3,x"]
        if not rev:
            t += ["        inx"] * 4 + [f"        bne @n{i}", "        jmp hud_full"]
        t += [f"@n{i}:"]
    t.append(".endmacro")
    t.append(f"HUD_X = {HUD_X}\nHUD_Y = {HUD_Y}\nHUD_ATTR = {HUD_ATTR}")
    open(out.replace(".inc", "_hud.inc"), "w", newline="\n").write("\n".join(t) + "\n")
    t = data
    for s, k in recs.items():
        t.append(f"REC{k}:  .byte " + ",".join(f"${x:02X}" for x in s))
    # The engine counts by four and reads the third byte of each four: four lists are woven into one block.
    lists = list(pals)
    for k in range(0, len(lists), 4):
        four = (lists[k:k + 4] + [(0,) * most] * 3)[:4]
        t.append(f"PALS{k}:  .byte " + ",".join(f"${s[i]:02X}" for i in range(most) for s in four))
        t += [f"PAL{k + j} = PALS{k} + {j} - 2" for j in range(len(lists[k:k + 4]))]
    open(out, "w", newline="\n").write("\n".join(t) + "\n")
    print(f"sprites: {len(recs)} streams, {sum(len(s) for s in recs)} bytes; {len(pals)} palette lists, {4 * most * ((len(pals) + 3) // 4)} bytes; "
          f"at most {most} sprites in a frame")


main(*sys.argv[1:])
