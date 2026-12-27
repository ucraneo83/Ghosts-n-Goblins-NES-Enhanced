#!/bin/sh
# Disassemble the original ROM, assemble it again and compare. usage: tools/build.sh [ROM]
set -e
cd "$(dirname "$0")/.."
ROM=${1:-roms/original/gng-usa.nes}
CDL=; [ -f build/gng.cdl ] && CDL="--cdl build/gng.cdl"
python3 -I tools/disasm.py "$ROM" build/disasm $CDL
cd build/disasm
ca65 -g gng.s -o gng.o
ld65 -C gng.cfg gng.o -o ../gng-rebuilt.nes --dbgfile ../gng.dbg -Ln ../gng.lbl
cd ../..
if cmp "$ROM" build/gng-rebuilt.nes; then echo "IDENTICAL to $ROM"; else echo "DIFFERENT from $ROM"; exit 1; fi
