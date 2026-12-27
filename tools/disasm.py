#!/usr/bin/env python3
"""Reproducible disassembly of Ghosts'n Goblins (USA, NES).

    python3 -I tools/disasm.py ROM OUTDIR [--cdl FILE] [--patch FILE]

Writes OUTDIR/bank0.s .. bank7.s, ram.inc, gng.s, gng.cfg (ca65/ld65) and
report.txt. The output holds the game's code and data: it is made from your own
ROM and must never be published. What the project publishes is this program and
tools/symbols.txt (names, comments, entry points).

Code is found by following it from the entry points (vectors, "code" lines in
symbols.txt) and, with --cdl, from a log of what really ran in the emulator
(test/profile.py). Everything else is written as .byte.

With --patch the source is made for the enhanced game: the listed places are left
out and our own source is assembled there instead. The patch file has lines
    call BANK:ADDR NAME            the 3-byte instruction there becomes jsr NAME
    asm BANK:ADDR TEXT             the instruction there becomes TEXT, which must be as long;
                                   | between several instructions
    replace BANK:FIRST-LAST FILE   FILE is included there; it must fit
    move BANK:FIRST-LAST FILE      the original code there goes to moved.s, for our own source to
                                   include; FILE (or - for nothing) is included in its place
"""
import os
import re
import sys
import zlib

MODES = {"imp": 1, "acc": 1, "imm": 2, "zp": 2, "zpx": 2, "zpy": 2, "izx": 2, "izy": 2, "rel": 2,
         "abs": 3, "abx": 3, "aby": 3, "ind": 3}
OPS = {}


def _ops():
    def add(n, **m):
        for k, v in m.items():
            OPS[v] = (n, k)
    for i, n in enumerate(("ora", "and", "eor", "adc", "sta", "lda", "cmp", "sbc")):
        b = i << 5
        m = dict(izx=b + 1, zp=b + 5, imm=b + 9, abs=b + 13, izy=b + 17, zpx=b + 21, aby=b + 25, abx=b + 29)
        if n == "sta":
            del m["imm"]
        add(n, **m)
    for n, b in (("asl", 0x06), ("rol", 0x26), ("lsr", 0x46), ("ror", 0x66), ("dec", 0xC6), ("inc", 0xE6)):
        add(n, zp=b, abs=b + 8, zpx=b + 16, abx=b + 24)
        if b < 0x80:
            add(n, acc=b + 4)
    add("stx", zp=0x86, abs=0x8E, zpy=0x96)
    add("ldx", imm=0xA2, zp=0xA6, abs=0xAE, zpy=0xB6, aby=0xBE)
    add("sty", zp=0x84, abs=0x8C, zpx=0x94)
    add("ldy", imm=0xA0, zp=0xA4, abs=0xAC, zpx=0xB4, abx=0xBC)
    add("cpx", imm=0xE0, zp=0xE4, abs=0xEC)
    add("cpy", imm=0xC0, zp=0xC4, abs=0xCC)
    add("bit", zp=0x24, abs=0x2C)
    add("jmp", abs=0x4C, ind=0x6C)
    add("jsr", abs=0x20)
    for n, b in zip("bpl bmi bvc bvs bcc bcs bne beq".split(), range(0x10, 0x100, 0x20)):
        add(n, rel=b)
    for n, b in dict(php=8, plp=0x28, pha=0x48, pla=0x68, dey=0x88, tay=0xA8, iny=0xC8, inx=0xE8, clc=0x18, sec=0x38,
                     cli=0x58, sei=0x78, tya=0x98, clv=0xB8, cld=0xD8, sed=0xF8, txa=0x8A, txs=0x9A, tax=0xAA,
                     tsx=0xBA, dex=0xCA, nop=0xEA, rti=0x40, rts=0x60).items():
        add(n, imp=b)


_ops()
IO = {0x2000: "PPUCTRL", 0x2001: "PPUMASK", 0x2002: "PPUSTATUS", 0x2003: "OAMADDR", 0x2004: "OAMDATA",
      0x2005: "PPUSCROLL", 0x2006: "PPUADDR", 0x2007: "PPUDATA", 0x4014: "OAMDMA", 0x4015: "SND_CHN",
      0x4016: "JOY1", 0x4017: "JOY2"}
STOP = {0x4C, 0x6C, 0x60, 0x40}
NORETURN = {0xC2FA}      # task_end: a JSR to it never comes back
# log flags (test/nes/core.cpp)
F_OP, F_ARG, F_DATA, F_JUMPED, F_SUB = 1, 2, 4, 8, 16


class Dis:
    def __init__(s, rom, cdl=None, symfile=None):
        assert len(rom) == 0x20010 and rom[:4] == b"NES\x1a", "not a 128 KB iNES file"
        s.head, s.prg, s.cdl = rom[:16], rom[16:], cdl
        s.op, s.arg = set(), set()          # offsets in prg: first byte / other bytes of an instruction
        s.names, s.ram, s.notes, s.seeds, s.words = {}, {}, {}, [], []
        s.refs, s.notes_out, s.unknown = {}, [], {}
        s.calls, s.repl = {}, {}            # offset: name; first offset: (end, file)
        s.asm, s.moves, s.moved = {}, {}, []
        if symfile:
            s.load(symfile)

    @staticmethod
    def off(bank, a):
        return bank * 0x4000 + (a & 0x3FFF)

    @staticmethod
    def where(o):
        return o >> 14, (o & 0x3FFF) | (0xC000 if o >= 0x1C000 else 0x8000)

    def load(s, path):
        """ram ADDR name [; note] | code BANK:ADDR [name] [; note] | data BANK:ADDR name [; note]
        | words BANK:ADDR COUNT [+1] [name] [; note]   (a table of code addresses; +1 = for RTS)"""
        for n, l in enumerate(open(path, encoding="utf-8"), 1):
            l, _, note = l.partition(";")
            f, note = l.split(), note.strip()
            if not f:
                continue
            try:
                if f[0] == "ram":
                    s.ram[int(f[1], 16)] = (f[2], note)
                    continue
                b, a = f[1].split(":")
                o = s.off(int(b), int(a, 16))
                name = None
                if f[0] == "code":
                    s.seeds.append(o)
                    name = f[2] if len(f) > 2 else None
                elif f[0] == "data":
                    name = f[2]
                elif f[0] == "words":
                    plus = "+1" in f[3:]
                    rest = [x for x in f[3:] if x != "+1"]
                    name = rest[0] if rest else None
                    s.words.append((o, int(f[2]), plus))
                else:
                    raise ValueError("unknown kind")
                if name:
                    s.names[o] = name
                if note:
                    s.notes[o] = note
            except (ValueError, IndexError) as e:
                sys.exit(f"{path}:{n}: {e}")

    def load_patch(s, path):
        assert zlib.crc32(s.prg) == 0xB4E4879E, "not the ROM the patches were made for"
        for n, l in enumerate(open(path, encoding="utf-8"), 1):
            f = l.partition(";")[0].split()
            if not f:
                continue
            b, _, a = f[1].partition(":")
            if f[0] == "call":
                s.calls[s.off(int(b), int(a, 16))] = f[2]
            elif f[0] == "replace":
                x, y = (s.off(int(b), int(v, 16)) for v in a.split("-"))
                assert not any(x <= e - 1 and o <= y for o, (e, _) in s.repl.items()), f"{path}:{n}: overlap"
                s.repl[x] = (y + 1, f[2])
            elif f[0] == "asm":
                s.asm[s.off(int(b), int(a, 16))] = " ".join(f[2:])
            elif f[0] == "move":
                x, y = (s.off(int(b), int(v, 16)) for v in a.split("-"))
                s.moves[x] = (y + 1, f[2])
            else:
                sys.exit(f"{path}:{n}: unknown kind {f[0]}")

    def check_patch(s):
        for o, n in s.calls.items():
            assert o in s.op and MODES[OPS[s.prg[o]][1]] == 3, f"no 3-byte instruction at {s.where(o)} for {n}"
        for o in s.asm:
            assert o in s.op and o not in s.calls, "no instruction to replace at %d:%04X" % s.where(o)
        for x, (e, f) in s.moves.items():
            assert x in s.op and e not in s.arg, "a moved block cuts an instruction"
            assert not any(r < e and x < z for r, (z, _) in s.repl.items()), "a replaced place inside of a moved block"
        # every bank switch of the original must be gone
        for o in s.op:
            nm, mode = OPS[s.prg[o]]
            if nm in ("sta", "stx", "sty") and MODES[mode] == 3 and s.prg[o + 2] >= 0x80:
                assert o in s.calls or any(x <= o < e for x, (e, _) in s.repl.items()), \
                    "bank switch left at %d:%04X" % s.where(o)
        for x, (e, f) in s.repl.items():
            assert x not in s.arg and (e >= 0x20000 or e not in s.arg), f"{f}: cuts an instruction"

    def target(s, bank, a):
        """prg offset of a cpu address seen from bank, or None if the bank is not known"""
        if a >= 0xC000:
            return s.off(7, a)
        if a >= 0x8000 and bank != 7:
            return s.off(bank, a)
        return None

    def trace(s, todo, why):
        todo = list(todo)
        while todo:
            o = todo.pop()
            bank, _ = s.where(o)
            while o not in s.op:
                if o in s.arg:
                    s.notes_out.append(f"{why}: jump into the middle of an instruction at {bank}:{s.where(o)[1]:04X}")
                    break
                b = s.prg[o]
                if b not in OPS or s.where(min(o + 2, 0x1FFFF))[0] != bank:
                    s.notes_out.append(f"{why}: ran into ${b:02X} at {bank}:{s.where(o)[1]:04X}")
                    break
                name, mode = OPS[b]
                n = MODES[mode]
                if any(o + k in s.op for k in range(1, n)):
                    s.notes_out.append(f"{why}: overlaps another instruction at {bank}:{s.where(o)[1]:04X}")
                    break
                s.op.add(o)
                s.arg.update(range(o + 1, o + n))
                a = s.prg[o + 1] | (s.prg[o + 2] << 8 if n == 3 else 0) if n > 1 else 0
                t = None
                if mode == "rel":
                    t = o + 2 + (a - 256 if a > 127 else a)
                elif name in ("jsr", "jmp") and mode == "abs":
                    t = s.target(bank, a)
                    if t is None and a >= 0x8000:
                        s.unknown.setdefault(a, set()).add(o)
                if t is not None:
                    todo.append(t)
                if b in STOP or (b == 0x20 and a in NORETURN):
                    break
                o += n

    def run(s):
        vec = [s.prg[i] | s.prg[i + 1] << 8 for i in (0x1FFFA, 0x1FFFC, 0x1FFFE)]
        for v, n in zip(vec, ("NMI", "RESET", "IRQ")):
            s.names.setdefault(s.off(7, v), n)
        s.trace([s.off(7, v) for v in vec], "vectors")
        s.trace(s.seeds, "symbols.txt")
        for o, n, plus in s.words:
            bank = o >> 14
            t = [s.target(bank, ((s.prg[o + 2 * i] | s.prg[o + 2 * i + 1] << 8) + plus) & 0xFFFF) for i in range(n)]
            s.trace([x for x in t if x is not None], "word table")
        s.static = len(s.op)
        if s.cdl:
            ran = [o for o in range(0x20000) if s.cdl[o] & F_OP]
            new = [o for o in ran if o not in s.op]
            s.ran, s.only_ran = len(ran), len(new)
            # entries first, so that labels fall on real entry points
            s.trace([o for o in new if s.cdl[o] & (F_JUMPED | F_SUB)], "log entry")
            s.trace([o for o in ran if o not in s.op], "log")
        s.label()

    def label(s):
        for o in sorted(s.op):
            name, mode = OPS[s.prg[o]]
            n = MODES[mode]
            if n == 1 or mode == "imm":
                continue
            bank, _ = s.where(o)
            a = s.prg[o + 1] | (s.prg[o + 2] << 8 if n == 3 else 0)
            t = o + 2 + (a - 256 if a > 127 else a) if mode == "rel" else s.target(bank, a) if n == 3 else None
            if t is not None:
                s.refs.setdefault(t, []).append(o)

    def name(s, o):
        if o in s.names:
            return s.names[o]
        b, a = s.where(o)
        return f"L{a:04X}" if b == 7 else f"B{b}_{a:04X}"

    def expr(s, o):
        """a label, or the instruction that holds the byte plus a distance"""
        k = 0
        while o - k in s.arg:
            k += 1
        return s.name(o - k) + (f"+{k}" if k else "")

    def ramname(s, a):
        return s.ram[a][0] if a in s.ram else IO.get(a)

    def operand(s, o):
        name, mode = OPS[s.prg[o]]
        n = MODES[mode]
        if mode == "imp":
            return ""
        if mode == "acc":
            return "a"
        bank, _ = s.where(o)
        a = s.prg[o + 1] | (s.prg[o + 2] << 8 if n == 3 else 0)
        if mode == "imm":
            return f"#${a:02X}"
        if mode == "rel":
            return s.expr(o + 2 + (a - 256 if a > 127 else a))
        if n == 2:
            e = s.ramname(a) or f"${a:02X}"
        else:
            t = s.target(bank, a)
            e = s.expr(t) if t is not None else s.ramname(a) or f"${a:04X}"
            if a < 0x100 and mode != "ind":
                e = "a:" + e
        return {"zp": "{}", "abs": "{}", "zpx": "{},x", "abx": "{},x", "zpy": "{},y", "aby": "{},y",
                "izx": "({},x)", "izy": "({}),y", "ind": "({})"}[mode].format(e)

    def bank_text(s, bank):
        lo, hi = bank * 0x4000, (bank + 1) * 0x4000
        out = [f"; bank {bank}, made by tools/disasm.py: holds game data, never publish", f'.segment "BANK{bank}"', ""]
        lab = set(s.refs) | set(s.names)
        # a reference into an instruction labels the start of that instruction
        for t in list(lab):
            while t in s.arg:
                t -= 1
            lab.add(t)
        o, home, end = lo, out, None
        while o < hi:
            if o == end:
                out, end = home, None
            if o in s.moves and end is None:
                e, f = s.moves[o]
                a = s.where(o)[1]
                t = f"M{bank}_{a:04X}"
                home += [f"; --- ${a:04X}-${a + e - o - 1:04X} has moved to moved.s", f"{t}:"]
                if f != "-":
                    home += [f'.include "{f}"', f'.assert * - {t} <= {e - o}, error, "{f} does not fit"']
                home += [f"        .res {e - o} - (* - {t}), $FF", ""]
                gap = (a & 0x3FFF) - s.moved_to if s.moved else a & 0x3FFF
                s.moved += [f"        .res ${gap:04X}, $FF", f"        ; from ${a:04X}: now ${0x8000 + (a & 0x3FFF):04X}"]
                s.moved_to = (a & 0x3FFF) + e - o
                out, end = s.moved, e
            if o in s.repl:
                e, f = s.repl[o]
                a = s.where(o)[1]
                t = f"P{bank}_{a:04X}"
                out += [f"; --- ours, instead of ${a:04X}-${a + e - o - 1:04X}", f"{t}:", f'.include "{f}"',
                        f'.assert * - {t} <= {e - o}, error, "{f} does not fit"', f"        .res {e - o} - (* - {t}), $FF", ""]
                o = e
                continue
            if o in s.notes:
                out.append(f"; {s.notes[o]}")
            if o in lab and o not in s.arg:
                x = s.refs.get(o, [])
                src = " ".join(f"{s.where(r)[0]}:{s.where(r)[1]:04X}" for r in x[:6]) + (" .." if len(x) > 6 else "")
                out.append(f"{s.name(o)}:" + (f"{'':<{max(1, 39 - len(s.name(o)))}}; from {src}" if x else ""))
            a = s.where(o)[1]
            if o in s.asm:
                n = MODES[OPS[s.prg[o]][1]]
                raw = " ".join(f"{b:02X}" for b in s.prg[o:o + n])
                out.append(f"@a{a:04X}: ; was {raw}")
                out += [f"        {x.strip()}" for x in s.asm[o].split("|")]
                out.append(f'        .assert * - @a{a:04X} = {n}, error, "not as long as the original at {a:04X}"')
                o += n
            elif o in s.calls:
                raw = " ".join(f"{b:02X}" for b in s.prg[o:o + 3])
                out.append(f"        jsr {s.calls[o]}".ljust(40) + f"; {a:04X} was {raw}")
                o += 3
            elif o in s.op:
                name, mode = OPS[s.prg[o]]
                n = MODES[mode]
                raw = " ".join(f"{b:02X}" for b in s.prg[o:o + n])
                out.append(f"        {name} {s.operand(o)}".ljust(40) + f"; {a:04X} {raw}")
                if s.prg[o] in STOP:
                    out.append("")
                o += n
            else:
                e = o + 1
                while e < hi and e != end and e not in s.op and e not in s.repl and e not in s.moves and e not in lab and e not in s.notes and e - o < 16 and (e & 15 or e - o == 0):
                    e += 1
                out.append(("        .byte " + ",".join(f"${b:02X}" for b in s.prg[o:e])).ljust(80) + f" ; {a:04X}")
                o = e
        return "\n".join(home) + "\n"

    def write(s, d):
        os.makedirs(d, exist_ok=True)

        def put(n, t):
            with open(os.path.join(d, n), "w", newline="\n", encoding="utf-8") as f:
                f.write(t)
        for b in range(8):
            put(f"bank{b}.s", s.bank_text(b))
        eq = [f"{n:<16} = ${a:04X}" for a, n in sorted(IO.items())]
        eq += [f"{n:<16} = ${a:0{2 if a < 256 else 4}X}" + (f"  ; {t}" if t else "") for a, (n, t) in sorted(s.ram.items())]
        put("ram.inc", "\n".join(eq) + "\n")
        put("gng.s", '.setcpu "6502"\n.include "ram.inc"\n.segment "HEADER"\n        .byte '
            + ",".join(f"${b:02X}" for b in s.head) + "\n" + "".join(f'.include "bank{b}.s"\n' for b in range(8)))
        mem = ["  HEAD:  start = $0000, size = $0010, file = %O, fill = yes;"]
        seg = ["  HEADER: load = HEAD, type = ro;"]
        for b in range(8):
            mem.append(f"  PRG{b}:  start = ${0xC000 if b == 7 else 0x8000:04X}, size = $4000, file = %O, fill = yes;")
            seg.append(f"  BANK{b}:  load = PRG{b}, type = ro;")
        put("gng.cfg", "MEMORY {\n" + "\n".join(mem) + "\n}\nSEGMENTS {\n" + "\n".join(seg) + "\n}\n")
        put("report.txt", s.report())
        if s.moved:
            put("moved.s", "\n".join(s.moved) + "\n")

    def report(s):
        out = ["bank  code bytes  logged data  other"]
        for b in range(8):
            r = range(b * 0x4000, (b + 1) * 0x4000)
            c = sum(o in s.op or o in s.arg for o in r)
            d = sum(1 for o in r if s.cdl and s.cdl[o] & F_DATA and o not in s.op and o not in s.arg)
            out.append(f"  {b}   {c:9d}  {d:11d}  {0x4000 - c - d:6d}")
        out.append(f"instructions: {len(s.op)}, found by following code alone: {s.static}")
        if s.cdl:
            out.append(f"instructions seen running: {s.ran}, of these not reachable from the known entry points: {s.only_ran}")
            ent = [o for o in range(0x20000) if s.cdl[o] & F_JUMPED]
            out.append("entered through a pointer: " + " ".join("%d:%04X" % s.where(o) for o in ent))
            mix = [o for o in sorted(s.op | s.arg) if s.cdl[o] & F_DATA]
            out.append(f"code bytes also read as data: {len(mix)}: " + " ".join("%d:%04X" % s.where(o) for o in mix[:60]))
        out.append("calls from the fixed bank into a switched bank (bank not known from the code alone):")
        for a, f in sorted(s.unknown.items()):
            got = [b for b in range(7) if s.cdl and s.cdl[s.off(b, a)] & F_OP]
            out.append(f"  ${a:04X} from " + " ".join(f"{s.where(o)[1]:04X}" for o in sorted(f)) + f"  ran in bank {got or '?'}")
        return "\n".join(out + ["notes:"] + ["  " + n for n in s.notes_out]) + "\n"


def main():
    a = sys.argv[1:]
    cdl = None
    if "--cdl" in a:
        i = a.index("--cdl")
        cdl = open(a[i + 1], "rb").read()
        assert len(cdl) == 0x20000, "the log must have one byte per PRG byte"
        del a[i:i + 2]
    patch = None
    if "--patch" in a:
        i = a.index("--patch")
        patch = a[i + 1]
        del a[i:i + 2]
    here = os.path.dirname(os.path.abspath(__file__))
    d = Dis(open(a[0], "rb").read(), cdl, os.path.join(here, "symbols.txt"))
    d.run()
    if patch:
        d.load_patch(patch)
        d.check_patch()
    d.write(a[1])
    if not patch:
        print(d.report(), end="")


if __name__ == "__main__":
    main()
