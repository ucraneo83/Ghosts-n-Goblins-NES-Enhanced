# The patch

The project is passed on as a patch, never as a ROM. `patches/Ghosts'n Goblins - Enhanced.bps` turns your own Ghosts'n Goblins (USA) into the enhanced
game.

## How to use it
1. You need the file of your own cartridge: 131,088 bytes, CRC32 `87ED54AA`.
2. Apply the patch with any program for BPS patches, for example Flips, or with
   `python3 tools/bps.py apply YOUR.nes PATCH.bps "Ghosts'n Goblins - Enhanced.nes"`.
3. The result has 262,160 bytes and CRC32 `897F7479` (build 12).

If another program says that the file does not match, the game may be right and only its header another one (the first 16 bytes; the game without
them has CRC32 `B4E4879E`). `tools/bps.py` then takes the right header.

## What is in it
Our code, our tables, and the tiles we changed. Everything of the original game is only named by its place: "copy so many bytes from there". `tools/bps.py
check` applies the patch and looks for pieces of the original in the bytes that the patch holds itself. Build 12: 1,312 pieces of its own, 24,291 bytes, and
none of them has 8 or more bytes in a row that are also in the original.

The changed tiles are still made from those of the original by a rule (`tools/art.py`), colour numbers exchanged or mixed. They belong to a picture by Capcom.

## Proof
| Test | Result |
|---|---|
| Our patch applied by Flips | identical to build 12 |
| A patch made by Flips applied by our tool | identical |
| The same game with another header | corrected, identical |
| One wrong byte in the game; a damaged patch | refused |

## Making it
`python3 tools/bps.py make roms/original/gng-usa.nes "build/Ghosts'n Goblins - Enhanced.nes" "patches/Ghosts'n Goblins - Enhanced.bps"`, then `check` with the same three
files.
