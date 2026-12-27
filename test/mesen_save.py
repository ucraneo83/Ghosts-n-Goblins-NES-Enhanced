#!/usr/bin/env python3
"""Does a file survive in another emulator? Mesen runs twice with the same home folder: the first run plays to
the first checkpoint, the second one starts again and takes CONTINUE. One emulator at a time.

    python3 test/mesen_save.py
"""
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesen import HERE, MESENH, WORK
from nes import ULT

d = os.path.join(WORK, "saving")
shutil.rmtree(d, ignore_errors=True)             # (ours: only this test writes there)
os.makedirs(os.path.join(d, "home"))
rom = os.path.join(d, "enhanced.nes")
shutil.copy(ULT, rom)
res = []
for step in ("1", "2"):
    p = subprocess.run([MESENH, os.path.join(d, "home"), rom, os.path.join(HERE, "mesen_save.lua"), "120"], env=dict(os.environ, OUT=d, STEP=step),
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    path = os.path.join(d, f"save{step}.txt")
    t = open(path).read() if os.path.exists(path) else ""
    print(f"      run {step}: " + t.replace("\n", "; ") + ("" if t else p.stderr.decode()[-300:]))
    res.append(t)
kept = [os.path.join(a, x) for a, _, fs in os.walk(os.path.join(d, "home")) for x in fs if x.endswith((".sav", ".srm"))]
print("      battery files:", [(k[len(d) + 1:], os.path.getsize(k)) for k in kept])
want = r"section 01 running 01 round 00 weapon 41 lives 05 score 012345"
ok = "title: continue 00" in res[0] and "title: continue 01" in res[1] and all(re.search(want, t) for t in res)
print("ok    Mesen keeps the file: CONTINUE after a new start, same section, weapon, lives and score" if ok else "FAIL  Mesen and the battery RAM")
sys.exit(0 if ok else 1)
