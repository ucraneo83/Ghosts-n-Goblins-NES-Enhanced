#!/bin/sh
# Build the enhanced ROM. Its file name never changes from build to build. usage: tools/build-ult.sh [ROM]
set -e
cd "$(dirname "$0")/.."
ROM=${1:-roms/original/gng-usa.nes}
OUT=${OUT:-"build/Ghosts'n Goblins - Enhanced.nes"}      # (another name only for tests)
W=${W:-build/ult}
LBL=${LBL:-build/gng-ult}
python3 -I tools/disasm.py "$ROM" $W --patch src/patches.txt
python3 -I tools/sprites.py "$ROM" $W/sprites.inc
python3 -I tools/arthur.py "$ROM" $W/arthur.inc
python3 -I tools/vector.py "$ROM" $W
python3 -I tools/sprites.py "$ROM" $W/sprites_rev.inc --reversed > /dev/null
python3 -I tools/ribbon.py "$ROM" $W
python3 -I tools/art.py "$ROM" $W
ca65 -g -I src -I $W src/enhanced.s -o $W/gng-ult.o
ca65 -g -I src -I $W -D REV=0 src/engine.s -o $W/engine.o
ca65 -g -I src -I $W -D REV=1 src/engine.s -o $W/engine_rev.o
ca65 -g -I src -I $W --bin-include-dir $W src/save.s -o $W/save.o
ld65 -C src/mmc3.cfg $W/gng-ult.o $W/engine.o $W/engine_rev.o $W/save.o -o "$OUT" --dbgfile $LBL.dbg -Ln $LBL.lbl
python3 -I tools/identify.py "$OUT" | head -5
