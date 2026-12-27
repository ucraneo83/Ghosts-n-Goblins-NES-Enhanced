"""The arcade board as a reference for colours and scenes (board.cpp). Needs your own set as roms/arcade/gng.zip.

    from board import Board; b = Board(); b.frame(600); b.shot("x.png")
"""
import ctypes as C
import os
import subprocess
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ZIP = os.path.join(HERE, "../../roms/arcade/gng.zip")
SO, SRC = os.path.expanduser("~/gng-build/board.so"), os.path.join(HERE, "board.cpp")
if not os.path.exists(SO) or os.path.getmtime(SO) < os.path.getmtime(SRC):
    os.makedirs(os.path.dirname(SO), exist_ok=True)
    subprocess.check_call(["g++", "-O2", "-shared", "-fPIC", "-o", SO + ".new", SRC])
    os.replace(SO + ".new", SO)
L, P, I = C.CDLL(SO), C.c_void_p, C.c_int
for n, r, a in (("new", P, []), ("ptr", P, [P, I]), ("reset", None, [P]), ("frame", I, [P, I]), ("draw", None, [P, I]), ("get", I, [P, I]), ("clone", P, [P]), ("free", None, [P])):
    f = getattr(L, "b_" + n)
    f.restype, f.argtypes = r, a
# region, offset, file
LOAD = [(0, 0x8000, "gg3.bin"), (0, 0x4000, "gg4.bin"), (0, 0x10000, "gg5.bin"), (1, 0, "gg1.bin"),
        (2, 0, "gg11.bin"), (2, 0x4000, "gg10.bin"), (2, 0x8000, "gg9.bin"), (2, 0xC000, "gg8.bin"), (2, 0x10000, "gg7.bin"), (2, 0x14000, "gg6.bin"),
        (3, 0, "gg17.bin"), (3, 0x4000, "gg16.bin"), (3, 0x8000, "gg15.bin"), (3, 0x10000, "gg14.bin"), (3, 0x14000, "gg13.bin"), (3, 0x18000, "gg12.bin")]
SIZE = [0x18000, 0x4000, 0x18000, 0x20000, 0x4000, 0x200, 256 * 224 * 4, 5]
KEYS = dict(start=(0, 0x01), start2=(0, 0x02), coin=(0, 0x40), right=(1, 1), left=(1, 2), down=(1, 4), up=(1, 8), fire=(1, 16), jump=(1, 32))


class Board:
    def __init__(s, h=None):
        s.h = h or L.b_new()
        mem = lambda k: C.cast(L.b_ptr(s.h, k), C.POINTER(C.c_uint8 * SIZE[k])).contents
        s.main, s.gfx1, s.gfx2, s.gfx3, s.ram, s.spr, s.fb, s.inp = (mem(k) for k in range(8))
        if h is None:
            z = zipfile.ZipFile(ZIP)
            for k, o, name in LOAD:
                d = z.read(name)
                getattr(s, ("main", "gfx1", "gfx2", "gfx3")[k])[o:o + len(d)] = d
            L.b_reset(s.h)

    def hold(s, keys=""):
        for i in range(5):
            s.inp[i] = 0xFF
        for k in keys.split("+") if keys else []:
            i, m = KEYS[k]
            s.inp[i] &= ~m

    def frame(s, n=1):
        bad = L.b_frame(s.h, n)
        assert not bad, f"stopped near {bad:04X}"

    def clone(s):
        return Board(L.b_clone(s.h))

    def palette(s):
        """256 colours (r, g, b) of 4 bits: tiles 0-63 (8 x 8), sprites 64-127 (4 x 16), text 128-191 (16 x 4)"""
        return [(s.ram[0x3800 + i] >> 4, s.ram[0x3800 + i] & 15, s.ram[0x3900 + i] >> 4) for i in range(256)]

    def shot(s, path, layers=7):
        L.b_draw(s.h, layers)
        d = bytes(s.fb)
        rows = b"".join(b"\0" + b"".join(d[(y * 256 + x) * 4 + k:(y * 256 + x) * 4 + k + 1] for x in range(256) for k in (2, 1, 0)) for y in range(224))
        ch = lambda t, q: len(q).to_bytes(4, "big") + t + q + zlib.crc32(t + q).to_bytes(4, "big")
        open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", (256).to_bytes(4, "big") + (224).to_bytes(4, "big") + b"\x08\x02\0\0\0") + ch(b"IDAT", zlib.compress(rows)) + ch(b"IEND", b""))
