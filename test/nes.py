"""Python side of the test core (core.cpp), compiled on first use into ~/gng-build.

    from nes import Nes
    g = Nes("roms/original/gng-usa.nes")
    g.press("start"); g.step(60); g.shot("build/x.png")
"""
import ctypes as C
import os
import subprocess
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ROM = os.path.join(ROOT, "roms/original/gng-usa.nes")
ULT = os.environ.get("GNG_ROM") or os.path.join(ROOT, "build/Ghosts'n Goblins - Enhanced.nes")      # the enhanced ROM
SO = os.path.expanduser("~/gng-build/core.so")
SRC = os.path.join(HERE, "core.cpp")
if not os.path.exists(SO) or os.path.getmtime(SO) < os.path.getmtime(SRC):
    os.makedirs(os.path.dirname(SO), exist_ok=True)
    tmp = f"{SO}.{os.getpid()}"
    subprocess.check_call(["g++", "-O2", "-shared", "-fPIC", "-o", tmp, SRC])
    os.replace(tmp, SO)
CORE = C.CDLL(SO)


class L:
    """the functions of the core. Only declared ones: without a declaration ctypes cuts the pointers in half, and a test
    may then pass without having tested anything"""


P, u8, u16, u32, u64, I = C.c_void_p, C.c_uint8, C.c_uint16, C.c_uint32, C.c_uint64, C.c_int
for n, r, a in (("new", P, [C.c_char_p, u32, C.c_char_p]), ("free", None, [P]), ("clone", P, [P]), ("copy", None, [P, P]),
                ("frame", I, [P, u8]), ("trap", I, [P, u16, I]), ("untrap", None, [P]), ("render", None, [P, I]),
                ("bank", I, [P]), ("ptr", P, [P, I]), ("get", u32, [P, I]), ("set", None, [P, I, u32]),
                ("prof", None, [P, I, I]), ("power", None, [P, u32]), ("reset", None, [P]), ("call", I, [P, u16, u8, u8, u8, u8, u64]), ("bankset", None, [P, I]), ("stop", None, [P, I, I]), ("call_nmi", I, [P, u16, u64, u64]), ("neutral", None, [P, I, I]), ("jcost", None, [P, I, I]), ("transplant", None, [P, P]), ("nmi", None, [P]), ("one", I, [P]), ("mm3", I, [P, I]), ("watch", None, [P, I]), ("diff", I, [P, P]), ("ramon", None, [P, I])):
    f = getattr(CORE, "nes_" + n)
    f.restype, f.argtypes = r, a
    setattr(L, "nes_" + n, f)
# the pad is read A first; the core shifts bit 0 out first
PAD = dict(a=1, b=2, select=4, start=8, up=16, down=32, left=64, right=128)
PALETTE = [0x666666, 0x002A88, 0x1412A7, 0x3B00A4, 0x5C007E, 0x6E0040, 0x6C0600, 0x561D00, 0x333500, 0x0B4800, 0x005200, 0x004F08, 0x00404D, 0, 0, 0,
           0xADADAD, 0x155FD9, 0x4240FF, 0x7527FE, 0xA01ACC, 0xB71E7B, 0xB53120, 0x994E00, 0x6B6D00, 0x388700, 0x0C9300, 0x008F32, 0x007C8D, 0, 0, 0,
           0xFFFEFF, 0x64B0FF, 0x9290FF, 0xC676FF, 0xF36AFF, 0xFE6ECC, 0xFE8170, 0xEA9E22, 0xBCBE00, 0x88D800, 0x5CE430, 0x45E082, 0x48CDDE, 0x4F4F4F, 0, 0,
           0xFFFEFF, 0xC0DFFF, 0xD3D2FF, 0xE8C8FF, 0xFBC2FF, 0xFEC4EA, 0xFEC8C5, 0xF7D8A5, 0xE4E594, 0xCFEF96, 0xBDF4AB, 0xB3F3CC, 0xB5EBF2, 0xB8B8B8, 0, 0]


def labels(path=None):
    """{name: address} of the enhanced ROM"""
    r = {}
    for l in open(path or os.environ.get("GNG_LBL") or os.path.join(ROOT, "build/gng-ult.lbl")):
        _, a, n = l.split()
        r[n.lstrip(".")] = int(a, 16) & 0xFFFF
    return r


def ours():
    """{name: address} and all addresses of the memory that only the enhanced ROM uses, from tools/symbols.txt"""
    names, all_ = {}, set()
    for l in open(os.path.join(ROOT, "tools/symbols.txt"), encoding="utf-8"):
        if l.startswith("ram") and "[ours]" in l:
            _, a, n = l.split(";")[0].split()
            a = int(a, 16)
            note = l.split("[ours]")[1].strip()
            k = int(note.split(" x")[0]) if note.split(" x")[0].isdigit() else 2 if n == "pad_seen" else 1
            names[n] = a
            all_ |= set(range(a + (k == 21), a + k + (k == 21)))
    return names, all_


def ribbon():
    """where the data of the ribbon on the title lies: (bank, address, length), from src/patches.txt"""
    r = []
    for l in open(os.path.join(ROOT, "src/patches.txt"), encoding="utf-8"):
        f = l.partition(";")[0].split()
        if f and f[0] == "replace" and (f[2].startswith("ribbon_") or f[2] == "title_text.s"):
            b, a = f[1].split(":")
            x, y = (int(v, 16) for v in a.split("-"))
            r.append((int(b), x, y - x + 1))
    assert len(r) == 4
    return r


def with_ribbon(rom=ROM, ult=ULT):
    """the original with the ribbon of the enhanced ROM on its title: four places of data, no code. For tests that compare the
    whole picture memory; test/title.py proves with the untouched original that these places change nothing else"""
    a, b = bytearray(open(rom, "rb").read()), open(ult, "rb").read()
    for bank, at, n in ribbon():
        i = at & 0x3FFF
        a[16 + bank * 0x4000 + i:16 + bank * 0x4000 + i + n] = b[16 + (15 if bank == 7 else bank) * 0x4000 + i:][:n]
    return bytes(a)


class Hit(C.Structure):
    _fields_ = [("trap", u32), ("frame", u32), ("cyc", u64), ("a", u8), ("x", u8), ("y", u8), ("p", u8), ("s", u8)]


class Nes:
    look = "nes"            # the enhanced ROM with the original colours and tiles (None: as the player has set it)
    files = True            # press A on the file screen (bank 11 as the bank of the stage), so that a test need not know it
    def __init__(s, rom=ROM, h=None, power=None, sav=None):
        """sav = 8 KB of battery RAM; power = a number: rubbish in all memory and a PPU that is not ready yet, as on a console"""
        if h is None:
            data = open(rom, "rb").read() if isinstance(rom, str) else rom
            h = L.nes_new(data, len(data), sav)
            if power is not None:
                L.nes_power(h, power)
        s.h = h
        s.ult = L.nes_get(h, 24) == 4
        ptr = lambda k, t, n: C.cast(L.nes_ptr(h, k), C.POINTER(t * n)).contents
        s.ram, s.chr, s.nt, s.pal, s.oam = ptr(0, u8, 0x800), ptr(2, u8, 0x2000), ptr(3, u8, 0x1000), ptr(4, u8, 32), ptr(5, u8, 256)
        s.fb, s._hits, s._ring = ptr(7, u8, 256 * 240), ptr(12, Hit, 65536), ptr(13, u16, 256)
        s.cdl, s.pcyc = ptr(14, u8, 0x80000), ptr(15, u64, 0x80000)
        s.wram, s.wr, s.rd = ptr(1, u8, 0x2000), ptr(9, u8, 0x10000), ptr(8, u8, 0x10000)
        s.joy = 0

    def __del__(s):
        if getattr(s, "h", None):
            L.nes_free(s.h)

    def clone(s):
        n = Nes(h=L.nes_clone(s.h))
        n.joy = s.joy
        n.look, n.files = s.look, s.files
        return n

    def buttons(s):
        """for a test that steps by itself: call this before every frame, and give the frame these buttons"""
        if s.ult and s.look == "nes":
            s.ram[0x7FF] |= 0x20
        if s.ult and s.files:
            if s.ram[0xC8] == 11:
                return PAD["a"] * (s.frame % 8 < 4)
            if s.ram[4] & 0x80:
                C.memset(s.wram, 0, 256)         # the title: no files, so that 1 PLAYER is a new game, as in the original
        return s.joy

    def step(s, n=1):
        for _ in range(n):
            if L.nes_frame(s.h, s.buttons()) == 2:
                ring = " ".join("%04X" % s._ring[(L.nes_get(s.h, 11) + i) & 255] for i in range(236, 256))
                raise RuntimeError(f"cpu stopped: pc={s.pc:04X} bank={s.bank} frame={s.frame} last: {ring}")

    def hold(s, b=""):
        s.joy = sum(PAD[x] for x in b.split("+")) if b else 0

    def press(s, b, hold=6, after=6):
        s.hold(b), s.step(hold), s.hold(""), s.step(after)

    def prof(s, on=True, clear=False):
        L.nes_prof(s.h, on, clear)

    def render(s, on):
        L.nes_render(s.h, on)

    def trap(s, a, bank=-1):
        return L.nes_trap(s.h, a, bank)

    def apu(s):
        """writes to the sound chip since the last call: (frame, register, value)"""
        n = L.nes_get(s.h, 40)
        assert n < 65536, "too many sound writes: read them more often"
        L.nes_set(s.h, 40, 0)
        return [(v >> 16, v >> 8 & 0xFF, v & 0xFF) for v in C.cast(L.nes_ptr(s.h, 16), C.POINTER(u32 * 65536)).contents[:n]]

    def hits(s):
        n = L.nes_get(s.h, 10)
        assert n < 65536, "too many trap hits: read them more often"
        r = [(h.trap, h.frame, h.cyc) for h in s._hits[:n]]
        L.nes_set(s.h, 10, 0)
        return r

    pc = property(lambda s: L.nes_get(s.h, 5))
    frame = property(lambda s: L.nes_get(s.h, 6))
    bank = property(lambda s: L.nes_bank(s.h))
    badvram = property(lambda s: tuple(L.nes_get(s.h, k) for k in (7, 8, 9)))
    conflicts = property(lambda s: L.nes_get(s.h, 14))
    wreads = property(lambda s: tuple(L.nes_get(s.h, k) for k in (18, 19, 21, 20)), lambda s, v: L.nes_set(s.h, 18, v))   # count, pc, bank, address
    irqwr = property(lambda s: L.nes_get(s.h, 17))
    sprdrop = property(lambda s: L.nes_get(s.h, 15), lambda s, v: L.nes_set(s.h, 15, v))
    sprmax = property(lambda s: L.nes_get(s.h, 16), lambda s, v: L.nes_set(s.h, 16, v))

    def shot(s, path, scale=1):
        rows = b"".join(b"\0" + b"".join(PALETTE[s.fb[y * 256 + x] & 63].to_bytes(3, "big") * scale for x in range(256))
                        for y in range(240) for _ in range(scale))
        ch = lambda t, d: len(d).to_bytes(4, "big") + t + d + zlib.crc32(t + d).to_bytes(4, "big")
        open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", (256 * scale).to_bytes(4, "big") + (240 * scale).to_bytes(4, "big") + b"\x08\x02\0\0\0")
                               + ch(b"IDAT", zlib.compress(rows, 6)) + ch(b"IEND", b""))
