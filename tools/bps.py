#!/usr/bin/env python3
"""Patches in the BPS format (version 1, by byuu).

    python3 tools/bps.py make  ORIGINAL ENHANCED PATCH
    python3 tools/bps.py apply ORIGINAL PATCH OUT
    python3 tools/bps.py check ORIGINAL ENHANCED PATCH

A patch says how to put the new file together out of pieces of the old one, and holds only what is new. "make" searches for the old
pieces wherever they are, so that moved and copied banks are references, too. "check" applies the patch, compares, and looks for
pieces of the original in the bytes that the patch holds itself: there must be none that matter (docs/PATCH.md).

"apply" helps with one thing that other programs do not: if only the 16 bytes of the header differ (there are several headers for the same game),
it takes the right ones.
"""
import sys
import zlib

SHORT = 6                       # shorter pieces are not worth a reference
PRG_CRC, HEADER = 0xB4E4879E, None


def number(n):
    out = bytearray()
    while True:
        x = n & 0x7F
        n >>= 7
        if not n:
            out.append(0x80 | x)
            return bytes(out)
        out.append(x)
        n -= 1


def read_number(d, i):
    n, s = 0, 1
    while True:
        x = d[i]
        i += 1
        n += (x & 0x7F) * s
        if x & 0x80:
            return n, i
        s <<= 7
        n += s


def length(a, i, b, j, most=1 << 30):
    n, m = 0, min(len(a) - i, len(b) - j, most)
    while n + 64 <= m and a[i + n:i + n + 64] == b[j + n:j + n + 64]:
        n += 64
    while n < m and a[i + n] == b[j + n]:
        n += 1
    return n


def index(d, step=1):
    r = {}
    for i in range(0, len(d) - SHORT + 1, step):
        r.setdefault(d[i:i + SHORT], []).append(i)
    return r


def make(old, new):
    out = bytearray(b"BPS1" + number(len(old)) + number(len(new)) + number(0))
    where, mine = index(old), {}
    i = lit = src = tgt = 0
    done = 0                                     # places of `new` that are in `mine`

    def flush():
        nonlocal lit
        if i > lit:
            out.extend(number((i - lit - 1) << 2 | 1) + new[lit:i])

    while i < len(new):
        best = (0, None, 0)
        n = length(old, i, new, i) if i < len(old) else 0
        if n:
            best = (n, "same", 0)
        k = new[i:i + SHORT]
        for p in where.get(k, ())[:400]:
            if best[0] and new[i + best[0]:i + best[0] + 1] != old[p + best[0]:p + best[0] + 1]:
                continue
            n = length(old, p, new, i)
            if n > best[0] + 2:
                best = (n, "old", p)
        while done < i:
            mine.setdefault(new[done:done + SHORT], []).append(done)
            done += 1
        for p in mine.get(k, ())[-64:]:
            n = length(new, p, new, i)
            if n > best[0] + 2:
                best = (n, "new", p)
        n, kind, p = best
        if n < (SHORT if kind != "same" else 4):
            i += 1
            continue
        flush()
        if kind == "same":
            out.extend(number((n - 1) << 2))
        else:
            at = src if kind == "old" else tgt
            d = p - at
            out.extend(number((n - 1) << 2 | (2 if kind == "old" else 3)) + number(abs(d) << 1 | (d < 0)))
            if kind == "old":
                src = p + n
            else:
                tgt = p + n
        i += n
        lit = i
    flush()
    out.extend(zlib.crc32(old).to_bytes(4, "little") + zlib.crc32(new).to_bytes(4, "little"))
    return bytes(out + zlib.crc32(out).to_bytes(4, "little"))


def apply(old, patch, pieces=None):
    assert patch[:4] == b"BPS1", "no BPS patch"
    assert zlib.crc32(patch[:-4]) == int.from_bytes(patch[-4:], "little"), "the patch is damaged"
    crc = [int.from_bytes(patch[-12 + 4 * k:-8 + 4 * k or None], "little") for k in range(2)]
    n, i = read_number(patch, 4)
    size, i = read_number(patch, i)
    meta, i = read_number(patch, i)
    i += meta
    if zlib.crc32(old) != crc[0]:
        raise ValueError(f"this is not the file the patch was made for (CRC32 {zlib.crc32(old):08X} instead of {crc[0]:08X})")
    out, src, tgt = bytearray(), 0, 0
    while i < len(patch) - 12:
        x, i = read_number(patch, i)
        kind, k = x & 3, (x >> 2) + 1
        if kind == 0:
            out += old[len(out):len(out) + k]
        elif kind == 1:
            if pieces is not None:
                pieces.append((len(out), patch[i:i + k]))
            out += patch[i:i + k]
            i += k
        else:
            d, i = read_number(patch, i)
            d = -(d >> 1) if d & 1 else d >> 1
            if kind == 2:
                src += d
                out += old[src:src + k]
                src += k
            else:
                tgt += d
                for _ in range(k):
                    out.append(out[tgt])
                    tgt += 1
    assert len(out) == size and zlib.crc32(out) == crc[1], "the result is wrong"
    return bytes(out)


def main(what, *f):
    read = lambda p: open(p, "rb").read()
    if what == "make":
        old, new = read(f[0]), read(f[1])
        p = make(old, new)
        assert apply(old, p) == new
        open(f[2], "wb").write(p)
        print(f"{len(p)} bytes, CRC32 {zlib.crc32(p):08X}; for a file of {len(old)} bytes with CRC32 {zlib.crc32(old):08X}, gives {len(new)} bytes with CRC32 {zlib.crc32(new):08X}")
    elif what == "apply":
        old, p = read(f[0]), read(f[1])
        want = int.from_bytes(p[-12:-8], "little")
        if zlib.crc32(old) != want and old[:4] == b"NES\x1a" and zlib.crc32(old[16:]) == PRG_CRC:
            for h in HEADERS:
                if zlib.crc32(h + old[16:]) == want:
                    print("(the game is the right one, only its header is another one: corrected)")
                    old = h + old[16:]
        open(f[2], "wb").write(apply(old, p))
        print("done:", f[2])
    elif what == "check":
        old, new, p, pieces = read(f[0]), read(f[1]), read(f[2]), []
        ok = apply(old, p, pieces) == new
        known = {}
        for i in range(len(old) - 7):
            known.setdefault(old[i:i + 8], i)
        runs = []
        for at, d in pieces:
            i = 0
            while i + 8 <= len(d):
                q = known.get(d[i:i + 8])
                if q is None or len(set(d[i:i + 8])) < 3:
                    i += 1
                    continue
                n = length(old, q, d, i)
                runs.append((n, at + i))
                i += n
        print(f"{'ok  ' if ok else 'FAIL'}  {len(p)} bytes; {len(pieces)} pieces of its own, {sum(len(d) for _, d in pieces)} bytes; "
              f"of these also in the original, 8 bytes or more: {len(runs)} places, {sum(n for n, _ in runs)} bytes, longest {max(runs, default=(0, 0))[0]}")
        sys.exit(0 if ok else 1)
    else:
        sys.exit(__doc__)


HEADERS = [bytes.fromhex(h) for h in ("4e45531a08002000" + "00" * 8, "4e45531a0800200800000007" + "00" * 4, "4e45531a0800200800000007" + "00000001", "4e45531a08002100" + "00" * 8)]

if __name__ == "__main__":
    main(*sys.argv[1:]) if len(sys.argv) > 1 else sys.exit(__doc__)
