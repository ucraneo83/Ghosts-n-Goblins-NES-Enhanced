#!/usr/bin/env python3
"""Identify a Ghosts 'n Goblins (NES) ROM: header, checksums, vectors, bank fill.
usage: python3 -I tools/identify.py roms/original/gng-usa.nes"""
import hashlib, sys, zlib

def sums(b):
    return f"CRC32 {zlib.crc32(b):08X}  MD5 {hashlib.md5(b).hexdigest()}  SHA-1 {hashlib.sha1(b).hexdigest()}"

def main(path):
    rom = open(path, "rb").read()
    h, body = rom[:16], rom[16:]
    assert h[:4] == b"NES\x1a", "no iNES header"
    print("file  ", len(rom), sums(rom))
    print("body  ", len(body), sums(body))
    print("header", h.hex(" "))
    print(f"mapper {(h[6] >> 4) | (h[7] & 0xF0)}  PRG {h[4]}x16K  CHR {h[5]}x8K  "
          f"mirroring {'vertical' if h[6] & 1 else 'horizontal'}  battery {bool(h[6] & 2)}  "
          f"NES2.0 {(h[7] & 0x0C) == 8}")
    n = len(body) // 0x4000
    fixed = body[-0x4000:]
    vec = lambda o: fixed[o] | fixed[o + 1] << 8
    print(f"NMI ${vec(0x3FFA):04X}  RESET ${vec(0x3FFC):04X}  IRQ ${vec(0x3FFE):04X}")
    print("bank  crc32     longest run of one byte (value, length, cpu address)")
    for i in range(n):
        b = body[i * 0x4000:(i + 1) * 0x4000]
        best, s = (0, 0, 0), 0
        for k in range(1, len(b) + 1):
            if k == len(b) or b[k] != b[s]:
                if k - s > best[1]:
                    best = (b[s], k - s, s)
                s = k
        base = 0xC000 if i == n - 1 else 0x8000
        print(f"  {i}   {zlib.crc32(b):08X}  ${best[0]:02X} x {best[1]:5d} at ${base + best[2]:04X}")

main(sys.argv[1])
